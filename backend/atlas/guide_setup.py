"""Status and writable output for snapshot-bound public guide indexes."""
import hashlib
import json
from pathlib import Path

from .catalog import current, verify
from .config import PROJECT, root

SECTIONS = ("people", "personality", "almanac", "quests", "creatures", "loot")


def guide_dir(section: str) -> Path:
    if section not in SECTIONS:
        raise ValueError("Unknown guide section")
    generated = root() / "guides" / ("atlas-" + section)
    return generated if generated.is_dir() else PROJECT / "frontend/dist" / ("atlas-" + section)


def status():
    folder = current()
    if folder is None:
        return {"status": "waiting_for_catalog", "sections": {}, "fingerprint": None}
    manifest = verify(folder)
    snapshot = manifest["snapshot_id"]
    sections = {}
    checksums = {}
    indexes = {}
    for section in SECTIONS:
        location = guide_dir(section)
        try:
            raw = (location / "index.json").read_bytes()
            stamp = (location / "sha256.txt").read_text(encoding="ascii").strip()
            data = json.loads(raw)
            valid = (hashlib.sha256(raw).hexdigest() == stamp
                     and data.get("schema") == 1
                     and data.get("snapshot") == snapshot)
            sections[section] = "ready" if valid else "incompatible"
            if valid:
                checksums[section] = stamp
                indexes[section] = data
        except (OSError, ValueError, KeyError, TypeError):
            sections[section] = "missing"
    for section in ("personality", "almanac", "quests"):
        if sections[section] == "ready" and indexes[section].get("directory") != checksums.get("people"):
            sections[section] = "incompatible"
    return {
        "status": "ready" if all(value == "ready" for value in sections.values()) else "needs_build",
        "sections": sections,
        # The catalog already fingerprints selected plugin records, parsed
        # entities, and editorial policy deterministically.
        "fingerprint": snapshot,
    }
