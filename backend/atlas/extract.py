from .tes4 import *
from .steam import *
import sqlite3, tempfile, os

ITEMS = dict(
    zip(
        "WEAP ARMO CLOT AMMO BOOK ALCH INGR APPA MISC KEYM SLGM SGST LIGH".split(),
        "Weapons|Armor|Apparel|Ammunition|Books|Potions|Ingredients|Apparatus|Miscellaneous|Keys|Soul gems|Sigil stones|Lights".split(
            "|"
        ),
    )
)
DETAIL = set(ITEMS) | set(
    "QUST NPC_ FACT RACE CLAS CELL WRLD ACHR LVLI ENCH MGEF".split()
)


def stage(d, m, folder, progress=print):
    if m["edition"] != "classic":
        raise ValueError("Remastered export is unverified")
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "source-manifest.json", m)
    db = sqlite3.connect(folder / "raw.sqlite")
    db.executescript("""PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY;
    CREATE TABLE raw(id INTEGER PRIMARY KEY,form TEXT,sig TEXT,plugin TEXT,local TEXT,flags INT,offset INT,length INT,world TEXT,cell TEXT);
    CREATE TABLE detail(id INTEGER PRIMARY KEY,fields TEXT);
    """)
    stats = {}
    h = hashlib.sha256()
    n = 0
    bytype = Counter()
    try:
        for p in m["files"]:
            if not p["selected"]:
                continue
            plugin = p["name"]
            progress(plugin)
            batch = []
            fields_batch = []
            for sig, key, form, flags, start, stop, parents, names, fields in records(
                d, p, stats
            ):
                n += 1
                if n % 50000 == 0:
                    progress(f"{plugin} · {n:,} records")
                world = cell = None
                if sig in ("ACHR", "ACRE", "REFR", "CELL"):
                    for kind, idx in parents:
                        if kind == 1:
                            world = identity(idx, names)
                        elif kind == 6:
                            cell = identity(idx, names)
                batch.append(
                    (
                        n,
                        key,
                        sig,
                        plugin,
                        f"{form:08X}",
                        flags,
                        start,
                        stop - start,
                        world,
                        cell,
                    )
                )
                h.update(
                    f"{plugin}|{key}|{sig}|{flags}|{start}|{stop}|{parents}\n".encode()
                )
                bytype[sig] += 1
                if (
                    sig in DETAIL
                    or sig == "REFR"
                    and (flags & 0x400 or any(k == b"XMRK" for k, v in fields))
                ):
                    values = [
                        (k.decode("ascii"), v.hex())
                        for k, v in fields
                        if k
                        in (
                            b"EDID",
                            b"FULL",
                            b"INDX",
                            b"CNAM",
                            b"QSDT",
                            b"QSTA",
                            b"CTDA",
                            b"CTDT",
                            b"NAME",
                            b"DATA",
                            b"BMDT",
                            b"RNAM",
                            b"SNAM",
                            b"XMRK",
                            b"TNAM",
                            b"FNAM",
                            b"ACBS",
                            b"LVLO",
                            b"ENAM",
                            b"ANAM",
                            b"ENIT",
                            b"EFID",
                            b"EFIT",
                            b"XCLC",
                        )
                    ]
                    raw = canonical(values)
                    h.update(raw)
                    fields_batch.append((n, raw.decode()))
                if len(batch) >= 10000:
                    db.executemany("INSERT INTO raw VALUES(?,?,?,?,?,?,?,?,?,?)", batch)
                    batch = []
                    db.executemany("INSERT INTO detail VALUES(?,?)", fields_batch)
                    fields_batch = []
            db.executemany("INSERT INTO raw VALUES(?,?,?,?,?,?,?,?,?,?)", batch)
            db.executemany("INSERT INTO detail VALUES(?,?)", fields_batch)
            if stats[plugin]["difference"]:
                raise ValueError(f"Header mismatch in {plugin}")
        progress("Resolving overrides")
        db.executescript("""CREATE INDEX source_form ON raw(form,id);
        CREATE TABLE winners(id INTEGER PRIMARY KEY); INSERT INTO winners SELECT max(id) FROM raw GROUP BY form;
        CREATE UNIQUE INDEX winner ON winners(id);
        CREATE VIEW resolved AS SELECT raw.* FROM raw JOIN winners ON winners.id=+raw.id;
        """)
        conflicts = db.execute(
            "SELECT form FROM raw GROUP BY form HAVING count(distinct sig)>1 OR count(*)>count(distinct plugin) LIMIT 10"
        ).fetchall()
        if conflicts:
            raise ValueError(f"Ambiguous forms {conflicts}")
        win = dict(db.execute("SELECT sig,count(*) FROM resolved GROUP BY sig"))
        db.commit()
    finally:
        db.close()
    check_sources(d, m)
    result = dict(
        raw=dict(bytype),
        winners=win,
        stats=stats,
        raw_sha256=digest(
            [h.hexdigest(), [p["sha256"] for p in m["files"] if p["selected"]]]
        ),
    )
    write(folder / "extraction.json", result)
    return result


def decoded(folder, m):
    maps = {
        p["name"]: [n.lower() for n in p["masters"] + [p["name"]]] for p in m["files"]
    }
    db = sqlite3.connect((folder / "raw.sqlite").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        for row in db.execute(
            "SELECT raw.*,detail.fields FROM detail CROSS JOIN raw USING(id) JOIN winners ON winners.id=+raw.id"
        ):
            r = dict(row)
            fields = [(k, bytes.fromhex(v)) for k, v in json.loads(r.pop("fields"))]
            f = dict(reversed(fields))
            r.update(
                name=string(f.get("FULL", b"")),
                ed=string(f.get("EDID", b"")),
                masters=maps[r["plugin"]],
            )
            yield r, fields, f
    finally:
        db.close()


if __name__ == "__main__":
    d, b = locate()
    m = scan("classic", d, b)
    tmp = Path(tempfile.mkdtemp(dir=root() / "staging"))
    print(tmp, flush=True)
    x = stage(d, m, tmp, lambda s: print(s, flush=True))
    print(sum(x["raw"].values()), sum(x["winners"].values()))
