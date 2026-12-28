"""Expand the allowlisted portable package into an installer input tree."""

import re
import shutil
import os
import stat
import zipfile
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[2]
VERSION = (PROJECT / "VERSION").read_text(encoding="ascii").strip()
assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", VERSION)
DIST = PROJECT / "dist"
PACKAGE = DIST / f"Oblivion-Atlas-v{VERSION}-Windows-x64.zip"
STAGE = DIST / "stage"


def stage():
    if STAGE.resolve().parent != DIST.resolve():
        raise RuntimeError("Installer staging must stay under dist.")
    with zipfile.ZipFile(PACKAGE) as archive:
        entries = archive.infolist()
        for entry in entries:
            path = Path(entry.filename)
            if (
                path.is_absolute()
                or ".." in path.parts
                or not entry.filename.startswith("Oblivion Atlas/")
            ):
                raise ValueError(f"Unsafe package path: {entry.filename}")
        if STAGE.exists():
            def writable_then_retry(action, path, _error):
                os.chmod(path, stat.S_IWRITE)
                action(path)

            shutil.rmtree(STAGE, onexc=writable_then_retry)
        STAGE.mkdir()
        archive.extractall(STAGE)
    root = STAGE / "Oblivion Atlas"
    if not (root / "OblivionAtlas.exe").is_file():
        raise RuntimeError("Desktop executable missing from installer input.")
    if (root / "App/VERSION").read_text().strip() != VERSION:
        raise RuntimeError("Installer version mismatch.")
    print(root)


if __name__ == "__main__":
    stage()
