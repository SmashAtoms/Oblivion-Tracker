from atlas.tes4 import *
import pytest


def test_records():
    data = b"XXXX\x04\0" + struct.pack("<I", 65537) + b"ZZZZ\0\0" + b"x" * 65537
    buf = struct.pack("<I", len(data)) + zlib.compress(data)
    assert len(dict(subrecords(payload(buf, 0x40000)))[b"ZZZZ"]) == 65537
    r = struct.pack("<4sIIII", b"ABCD", len(buf), 0x40000, 1, 0) + buf
    group = lambda r: struct.pack("<4sIIII", b"GRUP", 20 + len(r), 2, 1, 0) + r
    both = group(group(r))
    assert next(walk(both, 0, len(both)))[-1] == ((1, 2), (1, 2))
    for bad in [r[:7], r[:-1], both[:-1]]:
        with pytest.raises(ValueError):
            list(walk(bad, 0, len(bad)))
    with pytest.raises(ValueError):
        list(subrecords(data[:-1]))
    with pytest.raises(ValueError):
        payload(buf[:-1], 0x40000)
    assert identity(100, ["master", "mod"]) == "classic:master:000064"
    assert identity(0x1000064, ["master", "mod"]) == "classic:mod:000064"
    with pytest.raises(ValueError):
        identity(0x2000064, ["master", "mod"])
    assert "\ufffd" in string(b"\x81")
