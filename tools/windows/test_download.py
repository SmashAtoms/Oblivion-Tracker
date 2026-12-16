"""Open an extracted V2 on its own port and check first-run state."""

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
    package = (
        Path(__file__).resolve().parents[2]
        / "dist"
        / "Oblivion-Atlas-v2.0.0-Windows-x64.zip"
    )
    with tempfile.TemporaryDirectory(prefix="Atlas test ") as tmp:
        with zipfile.ZipFile(package) as z:
            z.extractall(tmp)
        app = Path(tmp) / "Oblivion Atlas"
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
            assert health["test_mode"] and health["version"] == "2.0.0"
            assert api("sharing") == {"active": False}
            assert api("catalog/manifest") is None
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
