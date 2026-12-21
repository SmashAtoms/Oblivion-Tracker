"""Open an extracted Windows package on its own port and check first-run state."""

import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import tempfile
import time
import urllib.request
import zipfile


def verify():
    version = (Path(__file__).resolve().parents[2] / "VERSION").read_text().strip()
    package = (
        Path(__file__).resolve().parents[2]
        / "dist"
        / f"Oblivion-Atlas-v{version}-Windows-x64.zip"
    )
    with tempfile.TemporaryDirectory(prefix="Atlas test ") as tmp:
        with zipfile.ZipFile(package) as z:
            z.extractall(tmp)
        app = Path(tmp) / "Oblivion Atlas"
        assert (app / "OblivionAtlas.exe").is_file()
        assert (app / "App/VERSION").read_text().strip() == version
        data = Path(tmp) / "new journal"
        python = str(app / "App/runtime/python.exe")
        env = dict(os.environ, ATLAS_DATA=str(data), ATLAS_TEST_MODE="1")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"

        def get(path):
            with urllib.request.urlopen(url + path, timeout=4) as response:
                return response.read()

        def api(route):
            return json.loads(get("api/v1/" + route))

        subprocess.run(
            [python, "-I", "-B", "-c", "from tools import community as c; assert c.sha(c.PROJECT / 'editorial/community-media.json') == c.MANIFEST_SHA"],
            cwd=app, env=env, check=True,
        )
        subprocess.run(
            [python, "-I", "-B", "-c", "import ssl; ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)"],
            cwd=app, env=env, check=True,
        )
        assert (app / "Build guides.cmd").is_file()
        assert not list((app / "App/frontend/dist").glob("atlas-*"))
        if os.environ.get("ATLAS_RELEASE_MEDIA"):
            media = app / "App/starter-media"
            assert len(list((media / "photos").glob("*.jpg"))) == 1143
            assert len(list((media / "cities").iterdir())) == 41
            assert len(list((media / "scenes").glob("*.jpg"))) == 9
            assert len(list((media / "scenes/journal").iterdir())) == 23
        cmd = [
            python,
            "-I",
            "-B",
            "-m",
            "atlas.desktop",
            "--port",
            str(port),
            "--no-browser",
        ]
        proc = subprocess.Popen(cmd, cwd=app, env=env)
        try:
            for attempt in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("The packaged launcher exited before startup.")
                try:
                    if b"Oblivion Atlas" in get(""):
                        break
                except OSError:
                    pass
                time.sleep(0.15)
            else:
                raise RuntimeError("Atlas did not serve the browser app.")
            health = api("health")
            assert health["test_mode"] and health["version"] == version
            assert api("sharing") == {"active": False}
            assert api("catalog/manifest") is None
            player = api("oate/position")
            assert player["connection"]["status"] in {"connected", "disconnected"}
            if player["connection"]["status"] == "connected":
                assert player["validation"]["position_valid"]
                assert player["player"]["position"] is not None
            if os.getenv("ATLAS_TEST_PHOTOS") == "1":
                assert get("api/v1/art/creature/OB-creature-Ancient%20Ghost.jpg").startswith(b"\xff\xd8")
                assert get("api/v1/art/creature/SI-npc-Dark%20Seducer%20Summon.jpg").startswith(b"\xff\xd8")
            for route in ("characters", "backups", "wallpapers"):
                assert api(route) == [], route
            assert (data / "user/progress.sqlite").is_file()
            db = sqlite3.connect(
                (data / "user/progress.sqlite").as_uri() + "?mode=ro", uri=True
            )
            try:
                for table in ("characters", "progress", "history"):
                    assert (
                        db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
                    )
            finally:
                db.close()
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
        print("Fresh Windows download verified. Empty journal and sharing off.")


if __name__ == "__main__":
    verify()
