from test_real import live
from atlas.progress import *
from atlas.routes import summary
from atlas.catalog import fingerprint
from atlas.logical import fold
from atlas import routes
import pytest, io
from PIL import Image


def test_clean_transfer(live, tmp_path, monkeypatch):
    c = live
    pre = "/api/v1/"
    cid = c.post(
        pre + "characters", json={"name": "DEMO transfer", "notes": "DEMO note"}
    ).json()["id"]
    key = c.get(pre + "items", params={"character_id": cid}).json()["rows"][0]["id"]
    c.put(
        pre + "characters/" + cid + "/inventory/" + key,
        json={"quantity": 12, "revision": 0},
    ).raise_for_status()
    old = backup()
    saved = Bundle.model_validate_json((root() / "backups" / old["name"]).read_bytes())
    original = current()
    clean = tmp_path / "clean"
    monkeypatch.setenv("ATLAS_DATA", str(clean))
    monkeypatch.setattr("atlas.progress.current", lambda: original)
    monkeypatch.setattr(routes, "current", lambda: original)
    init()
    assert not routes.characters()
    r = restore(saved, True)
    assert summary(r["created"][0])["inventory"] == [1, 12]
    assert summary(r["created"][0])["character"]["notes"] == "DEMO note"
    saved.payload.snapshot = "old"
    saved.payload.profiles[0].rows[0].entity = "classic:demo.esp:removed"
    saved.sha256 = digest(saved.payload.model_dump())
    r = restore(saved, True)
    assert r["different_snapshot"] and r["orphans"] == 1
    result = summary(r["created"][0])
    assert result["orphans"] == 1 and result["grand"][0] == 0
    with connection() as db:
        assert state(db, r["created"][0], "classic:demo.esp:removed")[0].done


def test_wallpaper_and_request_boundaries(live):
    c = live
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    response = c.post("/api/v1/wallpapers", content=buf.getvalue())
    assert response.status_code == 200
    assert (
        c.get("/api/v1/wallpapers/" + response.json()).headers["content-type"]
        == "image/jpeg"
    )
    assert c.post("/api/v1/wallpapers", content=b"bad").status_code == 422
    assert (
        c.post("/api/v1/backups", headers={"Origin": "http://127.0.0.1:42"}).status_code
        == 403
    )
    assert (
        c.post("/api/v1/backups", headers={"x-atlas-token": "bad"}).status_code == 403
    )
    assert c.get("/api/v1/characters/foo/summary").status_code == 404


def test_hash_policy():
    m = {"edition": "classic", "load_order": ["a", "b"], "files": []}
    base = fingerprint(m)
    m["load_order"].reverse()
    assert fingerprint(m) != base
    assert digest({"name": "A"}) != digest({"name": "B"})
    assert digest({"b": 2, "a": 1}) == digest({"a": 1, "b": 2})
    assert fold("LÉVEL") == fold("level")
