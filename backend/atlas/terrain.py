"""World-space tiles from the installed game's landscape textures and height records."""

from functools import lru_cache
from contextlib import ExitStack
import struct, threading
from fastapi import APIRouter, HTTPException, Response
from PIL import Image
from .fieldbook import (
    Records,
    fieldbook,
    current,
    read,
    game,
    archive_index,
    texture,
    encode,
)

router = APIRouter()
lock = threading.Lock()


def heights(raw):
    base = struct.unpack_from("<f", raw)[0]
    for row in range(32):
        delta = struct.unpack_from("<32b", raw, 4 + row * 33)
        base += delta[0]
        height = base
        yield height * 8
        for change in delta[1:]:
            height += change
            yield height * 8


@lru_cache(1)
def water(folder):
    # Only ocean-level water. Interior pools and local water planes can differ.
    tiles = {}
    with ExitStack() as stack:
        records = Records(folder, read(folder / "source-manifest.json"), stack)
        cell = None
        for sig, id, flags, world, _, names, fs in records.rows("CELL LAND", True):
            f = dict(fs)
            if sig == "CELL":
                world_id = {
                    "classic:oblivion.esm:00003C": 60,
                    "classic:oblivion.esm:009F18": 40728,
                }.get(world)
                cell = (
                    struct.unpack_from("<ii", f[b"XCLC"])
                    if world_id and b"XCLC" in f
                    else None
                )
            elif cell and b"VHGT" in f:
                x, y = cell
                tx, ty = x // 32 * 32, y // 32 * 32
                if not (-64 <= tx <= 32 and -64 <= ty <= 32):
                    continue
                data = f[b"VHGT"]
                if struct.unpack_from("<f", data)[0] > 1024:
                    continue
                dst = tiles.setdefault((world_id, tx, ty), bytearray(1024 * 1024))
                start = (1023 - (y - ty) * 32) * 1024 + (x - tx) * 32
                pixels = bytes(
                    165 if h < -128 else 123 if h < 0 else 0 for h in heights(data)
                )
                for j in range(32):
                    off = start - 1024 * j
                    dst[off : off + 32] = pixels[j * 32 : j * 32 + 32]
    return tiles


@lru_cache(20)
def tile(folder, world, x, y):
    key = f"textures/landscapelod/generated/{world}.{x:02}.{y:02}.32.dds"
    rec = archive_index(game()).get(key)
    if not rec:
        raise HTTPException(404, "Terrain unavailable")
    im = texture(rec).convert("RGB")
    mask = water(folder).get((world, x, y))
    if mask:
        im.paste(
            (49, 93, 103),
            mask=Image.frombytes("L", (1024, 1024), bytes(mask)).resize(im.size),
        )
    return encode(im)


@router.get("/art/terrain/{world}/{x}/{y}")
def terrain(world: int, x: int, y: int):
    if world not in (60, 40728) or any(i not in (-64, -32, 0, 32) for i in (x, y)):
        raise HTTPException(404, "Unknown tile")
    fieldbook()
    with lock:
        return Response(tile(current(), world, x, y), media_type="image/jpeg")
