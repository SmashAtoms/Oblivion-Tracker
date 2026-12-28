"""Version-checked, read-only Classic player position reader.

The address and layout are source references, not a game modification. They are
accepted only when the executable Adler-32 matches the supported Steam build.
"""

from __future__ import annotations

import json
import math
import struct
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

from discovery.process_reader import ReadOnlyProcess, module_base

SUPPORTED_ADLER32 = 0xA2408F04
PLAYER_GLOBAL_VA = 0x00B333C4
IMAGE_BASE = 0x00400000
PLAYER_POS_OFFSET = 0x2C

# Classic WRLD form IDs checked against the shipped catalog. These city
# worldspaces use the same exterior X/Y coordinates as the Cyrodiil map.
CYRODIIL_CITY_WORLDS = {
    0x01C318,  # Bruma
    0x01C319,  # Bravil
    0x01C31A,  # Anvil
    0x01C31B,  # Leyawiin
    0x01C31C,  # Cheydinhal
    0x01C31D,  # Skingrad
    0x03633E,  # Chorrol
    0x02C107, 0x02C108, 0x02C109, 0x02C10A, 0x02C10B,
    0x02C10C, 0x02C10D, 0x02C10E, 0x02C10F,  # Imperial City
    0x04A250, 0x04A251,  # Main-quest Imperial City variants
}


@dataclass(frozen=True)
class Position:
    x: float
    y: float
    z: float
    timestamp: float
    pid: int
    source: str = "oblivion_classic_external_read"
    cell: str | None = None
    interior: bool | None = None
    worldspace: str | None = None


@dataclass(frozen=True)
class ExecutableIdentity:
    """The verified file identity used for one running-process session.

    The checksum is deliberately kept with the file metadata.  Callers may
    reuse this object only while the path metadata is unchanged; a replacement
    file or a new process session must be validated again.
    """

    path: str
    size: int
    mtime_ns: int
    inode: int
    adler32: int

    @classmethod
    def metadata(cls, path: Path) -> tuple[str, int, int, int]:
        stat = path.stat()
        return str(path), stat.st_size, stat.st_mtime_ns, getattr(stat, "st_ino", 0)

    def matches(self, path: Path) -> bool:
        try:
            return self.metadata(path) == (self.path, self.size, self.mtime_ns, self.inode)
        except OSError:
            return False


def executable_adler32(path: Path) -> int:
    value = 1
    b_value = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(5550), b""):
            for byte in block:
                value += byte
                b_value += value
            value = (value & 0xFFFF) + (value >> 16) * 15
            b_value = (b_value & 0xFFFF) + (b_value >> 16) * 15
    value = (value & 0xFFFF) + (value >> 16) * 15
    b_value = (b_value & 0xFFFF) + (b_value >> 16) * 15
    return ((b_value % 65521) << 16) | (value % 65521)


def validate_executable(path: Path) -> ExecutableIdentity:
    """Hash and validate an executable once, returning its reusable identity."""

    path = Path(path)
    file_path, size, mtime_ns, inode = ExecutableIdentity.metadata(path)
    adler32 = executable_adler32(path)
    if adler32 != SUPPORTED_ADLER32:
        raise RuntimeError("unsupported Oblivion executable checksum")
    return ExecutableIdentity(file_path, size, mtime_ns, inode, adler32)


# Classic 1.2.0.416 xOBSE GameObjects.h / GameForms.h / GameData.h.
# Use only the supported player's parent cell, never proximity to a door.
def _u32(data, offset=0):
    return struct.unpack_from("<I", data, offset)[0]


def _pointer(value):
    if not 0x10000 <= value < 0xFFFFF000 or value % 4:
        raise ValueError("invalid context")
    return value


def _cell_key(proc, base, form):
    if not form or form >> 24 == 255:
        return None
    slot = form >> 24
    plugin = "oblivion.esm"
    if slot:
        handler = _pointer(_u32(proc.read(base + (0x00B33A98 - IMAGE_BASE), 4)))
        if not slot < _u32(proc.read(handler + 0x8D0, 4)) <= 255:
            return None
        mod = _pointer(_u32(proc.read(handler + 0x8D4 + slot * 4, 4)))
        plugin = proc.read(mod + 0x1C, 0x104).split(b"\0", 1)[0].decode("ascii").lower()
        if plugin not in {"knights.esp", "dlcmehrunesrazor.esp", "dlcbattlehorncastle.esp", "dlcvilelair.esp"}:
            return None
    return f"classic:{plugin}:{form & 0xffffff:06X}"


def _context(proc, base, parent):
    cell = proc.read(_pointer(parent), 0x54)
    if cell[4] != 0x30:
        return None, None, None
    key = _cell_key(proc, base, _u32(cell, 12))
    interior = bool(cell[0x24] & 1)
    world_ptr = _u32(cell, 0x50)
    if interior:
        return (key, True, None) if not world_ptr else (None, None, None)
    world = proc.read(_pointer(world_ptr), 16)
    if world[4] != 0x35:
        return None, None, None
    world_id = _u32(world, 12)
    space = ({0x3C: "Cyrodiil", 0x9F18: "Shivering Isles", 0x11F7B: "The Fringe"}.get(world_id)
             or ("Cyrodiil" if world_id in CYRODIIL_CITY_WORLDS else None))
    return key, False, space


def read_position(
    pid: int,
    executable: Path,
    identity: ExecutableIdentity | None = None,
) -> Position:
    if identity is None:
        identity = validate_executable(executable)
    elif not identity.matches(Path(executable)):
        raise RuntimeError("Oblivion executable identity changed")
    if identity.adler32 != SUPPORTED_ADLER32:
        raise RuntimeError("unsupported Oblivion executable checksum")
    with ReadOnlyProcess.open(pid) as proc:
        base = module_base(pid)
        if base is None:
            raise RuntimeError("Oblivion module base is unavailable")
        global_address = base + (PLAYER_GLOBAL_VA - IMAGE_BASE)
        player = struct.unpack("<I", proc.read(global_address, 4))[0]
        if not 0x10000 <= player < 0x100000000 or player % 4:
            raise RuntimeError("player reference pointer is invalid")
        block = proc.read(player + PLAYER_POS_OFFSET, 24)
        values = struct.unpack_from("<fff", block)
        parent = _u32(block, 20)
        try:
            cell, interior, world = _context(proc, base, parent)
            if _u32(proc.read(player + 0x40, 4)) != parent or _u32(proc.read(global_address, 4)) != player:
                cell, interior, world = None, None, None
        except (OSError, RuntimeError, ValueError, struct.error):
            cell, interior, world = None, None, None
    if not all(math.isfinite(v) and abs(v) <= 200000 for v in values):
        raise RuntimeError("player position is non-finite or out of range")
    return Position(*values, timestamp=time.time(), pid=pid, cell=cell, interior=interior, worldspace=world)


def as_dict(position: Position) -> dict:
    cell = getattr(position, "cell", None)
    interior = getattr(position, "interior", None)
    worldspace = getattr(position, "worldspace", None)
    return {
        "schema_version": "0.1.0",
        "source": position.source,
        "sequence": None,
        "timestamp": position.timestamp,
        "connection": {"status": "connected", "executable_version": "1.2.0.416-steam"},
        "player": {
            "identity": None,
            "position": {"x": position.x, "y": position.y, "z": position.z},
            "orientation": None,
            "worldspace": worldspace,
            "cell": cell,
            "interior": interior,
        },
        "validation": {
            "position_valid": True,
            "context_valid": bool(cell and (interior is True or (interior is False and worldspace))),
            "stale": False,
        },
    }
