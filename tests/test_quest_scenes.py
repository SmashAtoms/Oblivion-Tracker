from atlas import quest_scenes
from atlas.reading import ART


def test_gallery_rechecks_after_artwork_is_restored(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from atlas.api import app

    monkeypatch.setenv("ATLAS_SCENES", str(tmp_path))
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path / "data"))
    monkeypatch.setattr(quest_scenes, "PROJECT", tmp_path)
    with TestClient(app, base_url="http://127.0.0.1:8765") as client:
        gallery = client.get("/api/v1/art/journal")
        assert gallery.json() == []
        assert gallery.headers["cache-control"] == "no-store"
        missing = client.get("/api/v1/art/journal/Arena")
        assert missing.status_code == 404
        assert "max-age" not in missing.headers["cache-control"]
        folder = tmp_path / "journal"
        folder.mkdir()
        (folder / quest_scenes.FILES["Arena"]).with_suffix(".webp").write_bytes(b"DEMO")
        assert client.get("/api/v1/art/journal").json() == ["Arena"]


def test_journal_covers_each_category_with_a_different_community_file():
    assert set(quest_scenes.FILES) == set(ART)
    assert len(set(quest_scenes.FILES.values())) == len(ART)
    for name in ART:
        source, image = quest_scenes.links(name)
        assert source.startswith("https://elderscrolls.fandom.com/wiki/File:")
        assert image.startswith("https://static.wikia.nocookie.net/elderscrolls/images/")
        assert ("scale-to-width-down/1280" in image) == (name != "Main Quest")


def test_empty_or_partial_gallery_never_downloads(monkeypatch, tmp_path):
    monkeypatch.setenv("ATLAS_SCENES", str(tmp_path))

    def offline(*args, **kwargs):
        raise AssertionError("Browsing must not contact the wiki")

    monkeypatch.setattr(quest_scenes, "urlopen", offline)
    assert quest_scenes.local("Arena") is None
    folder = tmp_path / "journal"
    folder.mkdir()
    scene = (folder / quest_scenes.FILES["Arena"]).with_suffix(".webp")
    scene.touch()
    (folder / "other.webp").touch()
    assert quest_scenes.local("Arena") == scene
    assert quest_scenes.local("Main Quest") is None
    assert quest_scenes.local("other") is None
    assert quest_scenes.local("../other") is None
