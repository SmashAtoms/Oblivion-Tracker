"""Version and checksum identity for the local map experience."""

from hashlib import sha256
from pathlib import Path

from .config import PROJECT

MAP_VERSION = "0.8.2"
MAP_FILES = (
    PROJECT / "frontend/src/MapPage.tsx",
    PROJECT / "frontend/src/Roads.tsx",
    PROJECT / "frontend/src/UespTiles.ts",
    PROJECT / "frontend/src/PlayerHeading.ts",
    PROJECT / "frontend/src/MapLayers.ts",
    PROJECT / "frontend/src/guide.css",
)


def manifest() -> dict:
    digest = sha256()
    included = []
    for path in MAP_FILES:
        if path.is_file():
            digest.update(path.name.encode("utf8"))
            digest.update(path.read_bytes())
            included.append(path.name)
    build_files = [PROJECT / "frontend" / "dist" / "index.html"]
    build_files += sorted((PROJECT / "frontend" / "dist" / "assets").glob("*"))
    build_digest = sha256()
    for path in build_files:
        if path.is_file():
            build_digest.update(path.relative_to(PROJECT).as_posix().encode("utf8"))
            build_digest.update(path.read_bytes())
    people_files = [
        PROJECT / "backend/atlas/api.py",
        PROJECT / "frontend/src/PersonLife.tsx",
        PROJECT / "frontend/src/People.tsx",
        PROJECT / "frontend/dist/atlas-personality/index.json",
        PROJECT / "frontend/dist/atlas-personality/sha256.txt",
    ]
    people_digest = sha256()
    for path in people_files:
        if path.is_file():
            people_digest.update(path.relative_to(PROJECT).as_posix().encode("utf8"))
            people_digest.update(path.read_bytes())
    return {
        "map_version": MAP_VERSION,
        "checksum": digest.hexdigest(),
        "algorithm": "sha256",
        "files": included,
        "live_player": {"schema_version": "0.1.0", "feature_version": "1.0.0"},
        "build_checksum": build_digest.hexdigest(),
        "people_routines_checksum": people_digest.hexdigest(),
    }
