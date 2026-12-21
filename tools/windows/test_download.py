"""Open an extracted Windows package on its own port and check first-run state."""

import json
import hashlib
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
        if published := os.environ.get("ATLAS_AUDIT_ZIP"):
            package = Path(published).resolve(strict=True)
        with zipfile.ZipFile(package) as z:
            z.extractall(tmp)
        app = Path(tmp) / "Oblivion Atlas"
        assert (app / "OblivionAtlas.exe").is_file()
        assert (app / "App/VERSION").read_text().strip() == version
        data = Path(tmp) / "new journal"
        python = str(app / "App/runtime/python.exe")
        env = dict(os.environ, ATLAS_DATA=str(data), ATLAS_TEST_MODE="0")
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
        for directory in (
            "atlas-almanac",
            "atlas-creatures",
            "atlas-loot",
            "atlas-people",
            "atlas-personality",
            "atlas-quests",
        ):
            assert list((app / "App/frontend/dist" / directory).iterdir()), directory
        if os.environ.get("ATLAS_RELEASE_MEDIA"):
            media = app / "App/starter-media"
            assert len(list((media / "photos").glob("*.jpg"))) == 1143
            assert len(list((media / "cities").iterdir())) == 434
            assert len(list((media / "creatures").iterdir())) == 183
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
            assert not health["test_mode"] and health["version"] == version
            assert api("sharing") == {"active": False}
            assert api("catalog/manifest") is None
            categories = api("art/journal")
            assert len(categories) == 23, "Quest category artwork missing from package"
            for category in categories:
                from urllib.parse import quote
                picture = get("api/v1/art/journal/" + quote(category))
                assert picture.startswith((b"RIFF", b"\x89PNG")), category
            if os.environ.get("ATLAS_RELEASE_MEDIA"):
                assert len(api("art/scenes")) == 9
                names = json.loads((app / "App/editorial/creature-media.json").read_bytes())
                for name in names:
                    picture = get("api/v1/art/creature/" + quote(name))
                    assert picture.startswith((b"\xff\xd8", b"\x89PNG", b"RIFF")), name
            # Exercise the actual HTTP paths the detail pages load. A working
            # shell and catalog alone do not prove the guides survived packaging.
            for section in ("people", "personality", "almanac", "quests", "creatures", "loot"):
                raw = get(f"atlas-{section}/index.json")
                stamp = get(f"atlas-{section}/sha256.txt").decode().strip()
                assert hashlib.sha256(raw).hexdigest() == stamp, section
                guide = json.loads(raw)
                assert guide["schema"] == 1, section
                if section == "people":
                    people_checksum = stamp
                    photo = next(p["photo"] for p in guide["people"] if p.get("photo"))
                    assert get(f"atlas-people/{photo['sha']}.jpg").startswith(b"\xff\xd8")
                if section == "personality":
                    assert guide["directory"] == people_checksum
                    person_id, entry = next(iter(guide["people"].items()))
                    profile = get("api/v1/reference/personality/" + entry["file"])
                    assert hashlib.sha256(profile).hexdigest() + ".json" == entry["file"]
                    assert json.loads(profile)["id"] == person_id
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
