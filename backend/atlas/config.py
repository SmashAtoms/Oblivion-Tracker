from pathlib import Path
import os, sys, json, hashlib, datetime

PROJECT = Path(__file__).resolve().parents[2]


def root():
    base = (
        os.getenv("LOCALAPPDATA" if sys.platform == "win32" else "XDG_DATA_HOME")
        or Path.home() / ".local/share"
    )
    return Path(os.environ.get("ATLAS_DATA", Path(base) / "OblivionAtlas")).resolve()


def now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def canonical(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True
    ).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf8"
    )
