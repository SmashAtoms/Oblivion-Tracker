from atlas.steam import *
import pytest


def test_library(tmp_path):
    import vdf

    steam = tmp_path / "steamapps"
    steam.mkdir()
    lib = tmp_path / "another"
    writev = lambda f, x: f.write_text(vdf.dumps(x))
    writev(steam / "libraryfolders.vdf", {"libraryfolders": {"1": {"path": str(lib)}}})
    d = lib / "steamapps/common/DEMO/Data"
    d.mkdir(parents=True)
    writev(
        lib / "steamapps/appmanifest_22330.acf",
        {"AppState": {"appid": "22330", "installdir": "DEMO"}},
    )
    assert not list(discover([tmp_path]))
    p = d / "Oblivion.esm"
    body = struct.pack("<4sHfII", b"HEDR", 12, 1.0, 0, 0)
    put = lambda f, b: f.write_bytes(struct.pack("<4sI12x", b"TES4", len(b)) + b)
    put(p, body)
    put(d / "Mod.esp", body)
    assert list(discover([tmp_path])) == [("classic", d, None)]
    m = scan("classic", d)
    assert m["load_order"] == ["oblivion.esm"]
    check_sources(d, m)
    put(d / "Knights.esp", body + b"MAST\x04\x00foo\x00")
    with pytest.raises(ValueError):
        scan("classic", d)
    p.write_bytes(b"bad")
    with pytest.raises(ValueError):
        check_sources(d, m)
    with pytest.raises(ValueError):
        scan("classic", d)
    with pytest.raises((OSError, ValueError)):
        safe(d, "../Oblivion.esm")
