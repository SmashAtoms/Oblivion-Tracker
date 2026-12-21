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


@dataclass(frozen=True)
class Position:
    x: float
    y: float
    z: float
    timestamp: float
    pid: int
    source: str = "oblivion_classic_external_read"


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
        values = tuple(proc.read_float32(player + offset) for offset in (0x2C, 0x30, 0x34))
    if not all(math.isfinite(v) and abs(v) <= 200000 for v in values):
        raise RuntimeError("player position is non-finite or out of range")
    return Position(*values, timestamp=time.time(), pid=pid)


def as_dict(position: Position) -> dict:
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
            "worldspace": None,
            "cell": None,
            "interior": None,
        },
        "validation": {
            "position_valid": True,
            "context_valid": False,
            "stale": False,
        },
    }
