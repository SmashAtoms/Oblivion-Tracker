"""Classic skill roles. Never write inferred class data into a journal."""
from contextlib import closing
from functools import lru_cache
import hashlib
import json
import sqlite3
import struct
from . import classic_save as cs
from .catalog import current, source_connection
from .config import digest
from .reading import SKILLS


def signature(checksum, skills, name, majors):
    return digest([checksum, name, majors, [[k, skills[k]] for k in SKILLS]])


def read_class(actor, forms, player, checksum, skills):
    raw = player.encode("cp1252") + bytes(1)
    tag = bytes([len(raw)]) + raw
    offset = actor.rfind(tag)
    if offset < 21 or set(skills) != set(SKILLS):
        return
    try:
        r = cs.Reader(actor, offset + len(tag))
        form = forms[r.num()]
        if form == 0x22843:  # Player-created class, embedded CLAS data
            data = r.take(52)
            name = r.text()
            r.text()  # icon
            if len(actor) - r.pos != 4:
                return
        else:
            folder = current()
            if not folder or form >> 24 or len(actor) - r.pos != 4:
                return
            with closing(source_connection(folder / "raw.sqlite")) as db:
                row = db.execute(
                    "select fields from raw join winners using(id) join detail using(id) "
                    "where sig='CLAS' and form=? and plugin='Oblivion.esm' collate nocase",
                    (f"classic:oblivion.esm:{form:06X}",)
                ).fetchone()
            if not row:
                return
            fields = dict(json.loads(row[0]))
            data = bytes.fromhex(fields["DATA"])
            name = bytes.fromhex(fields["FULL"]).rstrip(bytes(1)).decode("cp1252").strip()
        # CLAS uses actor values 12..32. NPC change records store the same 21 skills at 0..20.
        values = struct.unpack_from("<7I", data, 12)
        if not name or len(name) > 80 or len(set(values)) != 7 or not all(12 <= n <= 32 for n in values):
            return
        majors = [SKILLS[n - 12] for n in values]
        return dict(name=name, majors=majors, digest=signature(checksum, skills, name, majors))
    except (IndexError, KeyError, ValueError, struct.error, OSError, sqlite3.Error):
        return


@lru_cache(maxsize=16)
def sample(path, size, stamp):
    if size > cs.LIMIT or path.is_symlink():
        return None
    with path.open("rb") as f:
        data = f.read(cs.LIMIT + 1)
    if len(data) != size or path.stat().st_mtime_ns != stamp:
        return None
    return dict(cs.parse(data)[0], checksum=hashlib.sha256(data).hexdigest())


def legacy(s, job, skills):
    # Use only the nearest two slots bracketing an overwritten sync, with no value substitution.
    slots = sorted((i["saved"], p) for i,p in cs.saves()
                   if i["name"] == s["name"] and i["level"] == s["level"])
    before, after = [], []
    for date, path in slots:
        if date == s["saved"]:
            stat = path.stat()
            exact = sample(path, stat.st_size, stat.st_mtime_ns)
            if exact and exact["checksum"] == s["checksum"] and exact["magic"]["skills"] == skills:
                return exact.get("skillClass"), [s["checksum"]]
        (before if date < s["saved"] else after).append(path)
    if not before or not after or not job or not s["race"] or not s["sign"]:
        return None, []
    pair = []
    for path in (before[-1], after[0]):
        stat = path.stat()
        item = sample(path, stat.st_size, stat.st_mtime_ns)
        if not item or any(item[k] != s[k] for k in ("name","level","race","sign")):
            return None, []
        if item.get("skillClass", {}).get("name","").casefold() != job.strip().casefold():
            return None, []
        pair.append(item)
    a, b = pair
    if a["skillClass"]["majors"] != b["skillClass"]["majors"] or a["checksum"] == b["checksum"]:
        return None, []
    if not all(a["magic"]["skills"][k] <= skills[k] <= b["magic"]["skills"][k] for k in SKILLS):
        return None, []
    return a["skillClass"], [a["checksum"], b["checksum"]]


def grouping(char):
    s = char.get("steam") or {}
    skills = (s.get("magic") or {}).get("skills") or {}
    if set(skills) != set(SKILLS):
        return
    try:
        record = s.get("skillClass")
        sources = [s["checksum"]]
        if record is None:
            record, sources = legacy(s, char.get("job"), skills)
        if not record:
            return
        major = record["majors"]
        if len(major) != 7 or len(set(major)) != 7 or not set(major) <= set(SKILLS):
            return
        check = signature(s["checksum"], skills, record["name"], major)
        if len(sources) == 1 and check != record["digest"]:
            return
        return dict(name=record["name"], major=major, minor=[k for k in SKILLS if k not in major],
                    checksum=s["checksum"], digest=check, sources=sources)
    except (KeyError, TypeError, ValueError, OSError, IndexError, struct.error, OverflowError):
        return
