import hashlib
import json

from atlas import guide_setup


def test_guide_status_rejects_other_catalog_and_broken_directory(tmp_path, monkeypatch):
    catalog = tmp_path / "catalog"
    catalog.mkdir()
    monkeypatch.setattr(guide_setup, "current", lambda: catalog)
    monkeypatch.setattr(guide_setup, "verify", lambda _: {"snapshot_id": "target"})
    monkeypatch.setattr(guide_setup, "root", lambda: tmp_path)
    monkeypatch.setattr(guide_setup, "PROJECT", tmp_path)
    for section in guide_setup.SECTIONS:
        folder = tmp_path / "frontend/dist" / ("atlas-" + section)
        folder.mkdir(parents=True)
        data = {"schema": 1, "snapshot": "target"}
        if section in ("personality", "almanac", "quests"):
            data["directory"] = "bad-directory"
        raw = json.dumps(data).encode()
        (folder / "index.json").write_bytes(raw)
        (folder / "sha256.txt").write_text(hashlib.sha256(raw).hexdigest())
    result = guide_setup.status()
    assert result["status"] == "needs_build"
    assert result["sections"]["people"] == "ready"
    assert result["sections"]["personality"] == "incompatible"
    assert result["fingerprint"] == "target"
