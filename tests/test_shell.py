from fastapi.testclient import TestClient
from atlas.api import app
from atlas import __version__
from atlas.progress import connection


def test_shell(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        assert c.get("/api/v1/health").json()["ok"]
        assert "Oblivion Atlas" in c.get("/").text
        assert c.get("/", headers={"host": "invalid"}).status_code == 403
        assert c.post("/api/v1/backups").status_code == 403
        assert c.get("/", headers={"origin": "http://other"}).status_code == 403


def test_fresh_install_is_empty_and_private(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        def read(route):
            return c.get("/api/v1/" + route).raise_for_status().json()

        assert read("health")["version"] == __version__
        assert read("characters") == []
        assert read("backups") == []
        assert read("wallpapers") == []
        assert read("catalog/manifest") is None
        assert read("sharing") == {"active": False}
        with connection() as db:
            for table in ("characters", "progress", "history"):
                assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
