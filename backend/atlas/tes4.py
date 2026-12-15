"""Classic only. Walk TES4 20-byte groups without evaluating scripts."""

import struct, mmap, zlib
from collections import Counter
from .steam import subrecords, safe


def u32(buf):
    return int.from_bytes(buf[:4], "little")


def string(buf):
    return buf.split(b"\0", 1)[0].decode("cp1252", errors="replace").strip()


def payload(buf, flags):
    if not flags & 0x40000:
        return buf
    n = u32(buf)
    if n > 64 * 1024**2:
        raise ValueError("Oversized compressed record")
    dec = zlib.decompressobj()
    out = dec.decompress(buf[4:], n + 1)
    if not dec.eof or dec.unused_data or len(out) != n:
        raise ValueError("Compressed length mismatch")
    return out


def walk(buf, start, end, parents=(), groups=None):
    if len(parents) > 20:
        raise ValueError("Excess group depth")
    while start < end:
        if end - start < 20:
            raise ValueError("Short record header")
        sig, size, flags, form = struct.unpack_from("<4sIII", buf, start)
        if sig == b"GRUP":
            stop = start + size
            if size < 20 or stop > end:
                raise ValueError("Group overflow")
            if groups is not None:
                groups[0] += 1
            yield from walk(buf, start + 20, stop, parents + ((form, flags),), groups)
        else:
            stop = start + 20 + size
            if stop > end:
                raise ValueError("Record overflow")
            yield sig, form, flags, start, stop, parents
        start = stop


def identity(form, names):
    idx = form >> 24
    if idx >= len(names):
        raise ValueError(f"Invalid master index {form:08X} in {names}")
    return "classic:" + names[idx] + f":{form & 0xFFFFFF:06X}"


def records(d, p, stats=None, proof=False):
    names = [m.lower() for m in p["masters"] + [p["name"]]]
    groups = [0]
    counts = Counter()
    with (
        safe(d, p["name"]).open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as buf,
    ):
        for sig, form, flags, start, stop, parents in walk(
            buf, 0, len(buf), groups=groups
        ):
            if sig == b"TES4":
                continue
            counts[sig.decode("ascii")] += 1
            if proof and sig not in (b"QUST", b"WEAP", b"ARMO", b"NPC_", b"REFR"):
                continue
            if (
                proof
                and sig == b"REFR"
                and not flags & 0x40000
                and buf.find(b"XMRK", start + 20, stop) < 0
            ):
                continue
            fields = list(subrecords(payload(buf[start + 20 : stop], flags)))
            key = (
                identity(form, names)
                if form >> 24 < len(names)
                else f"unresolved:{names[-1]}:{form:08X}"
            )
            yield (
                sig.decode("ascii"),
                key,
                form,
                flags,
                start,
                stop,
                parents,
                names,
                fields,
            )
    if stats is not None:
        stats[p["name"]] = dict(
            counts=dict(counts),
            groups=groups[0],
            header=p["header_count"],
            difference=p["header_count"] - groups[0] - sum(counts.values()),
        )
