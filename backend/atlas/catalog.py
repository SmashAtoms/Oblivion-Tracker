from .logical import *
import csv, uuid, shutil


def fingerprint(m):
    return digest(
        dict(
            edition=m["edition"],
            order=m["load_order"],
            files=[
                {k: r[k] for k in ("name", "sha256", "masters", "format")}
                for r in m["files"]
                if r["selected"]
            ],
        )
    )


def source_connection(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)


def current():
    pointer = root() / "current.json"
    if not pointer.exists():
        return None
    tag = read(pointer)["snapshot"]
    if not re.fullmatch("[0-9a-f]{64}", tag):
        raise ValueError("Bad snapshot pointer")
    return root() / "catalogs/classic" / tag


def verify(folder):
    seen = set()
    for line in (folder / "hashes.sha256").read_text().splitlines():
        checksum, name = line.split("  ")
        seen.add(name)
        if (
            safe(folder, name).parent != folder.resolve()
            or sha(folder / name) != checksum
        ):
            raise ValueError("Integrity failure for " + name)
    if not {
        "counts.json",
        "raw.sqlite",
        "catalog.sqlite",
        "issues.json",
        "manifest.json",
        "source-manifest.json",
    }.issubset(seen):
        raise ValueError("Missing snapshot checksums")
    manifest = read(folder / "manifest.json")
    if digest(manifest["hashes"]) != manifest["snapshot_id"]:
        raise ValueError("Snapshot hash mismatch")
    db = source_connection(folder / "catalog.sqlite")
    try:
        if db.execute("pragma integrity_check").fetchone() != ("ok",):
            raise ValueError("Damaged catalog")
        rows = [
            json.loads(x[0])
            for x in db.execute("SELECT payload FROM entities ORDER BY id")
        ]
        if digest(rows) != manifest["hashes"]["logical"]:
            raise ValueError("Logical digest mismatch")
        if len(rows) != manifest["counts"]["tracked_objectives"]:
            raise ValueError("Count mismatch")
    finally:
        db.close()
    return manifest


def build(folder):
    m = read(folder / "source-manifest.json")
    raw = read(folder / "extraction.json")
    rules = read(PROJECT / "editorial/classic.json")
    policy = read(PROJECT / "editorial/policy.json")
    entities, excluded, bad = candidates(folder, m, rules)
    rows = [entities[k] for k in sorted(entities)]
    hashes = dict(
        source=fingerprint(m),
        raw=raw["raw_sha256"],
        logical=digest(rows),
        editorial=digest(rules),
        policy=digest(policy),
        parser=digest(VERSION),
    )
    tag = digest(hashes)
    categories = {
        t: dict(sorted(Counter(v["category"] for v in rows if v["type"] == t).items()))
        for t in policy["domains"]
    }
    totals = {t: sum(c.values()) for t, c in categories.items()}
    totals["tracked_objectives"] = sum(totals.values())
    totals["item_records"] = sum(
        len(v["sources"]) for v in rows if v["type"] == "items"
    )
    included = {s: v["id"] for v in rows for s in v["sources"]}
    if len(included) != sum(len(v["sources"]) for v in rows) or set(included) & set(
        excluded
    ):
        raise ValueError("Duplicate accounting")
    if totals["tracked_objectives"] != len(rows) or not totals["quests"]:
        raise ValueError("Catalog incomplete")
    sqlitefile = folder / "catalog.sqlite"
    db = sqlite3.connect(sqlitefile)
    db.executescript("""CREATE TABLE entities(id TEXT PRIMARY KEY,type TEXT,name TEXT,category TEXT,editor TEXT,origin TEXT,ord INTEGER,search TEXT,payload TEXT);
    CREATE INDEX by_type ON entities(type,category,ord,name);
    CREATE TABLE dispositions(form TEXT PRIMARY KEY,entity TEXT REFERENCES entities,reason TEXT);
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);""")
    db.execute("PRAGMA foreign_keys=ON")
    ids = {}
    for v in rows:
        searchable = [
            v["name"],
            v["ed"],
            v["form"],
            v["category"],
            v["id"],
            v["plugin"],
            *v["tags"],
            *v["sources"],
            *map(str, v["info"].values()),
        ]
        for variant in v.get("variants", []):
            searchable.extend([variant["ed"], variant["form"]])
        db.execute(
            "INSERT INTO entities VALUES (?,?,?,?,?,?,?,?,?)",
            (
                v["id"],
                v["type"],
                v["name"],
                v["category"],
                v["ed"],
                v["sources"][0].split(":")[1],
                v["order"],
                fold(" ".join(searchable)),
                canonical(v).decode(),
            ),
        )
        ids[v["id"]] = digest(v)
    try:
        db.execute(
            "CREATE VIRTUAL TABLE names USING fts5(search,tokenize='unicode61 remove_diacritics 2')"
        )
        db.execute("INSERT INTO names(rowid,search) SELECT rowid,search FROM entities")
        fts = True
    except sqlite3.OperationalError:
        fts = False
    db.execute("INSERT INTO meta VALUES('snapshot',?)", (tag,))
    db.executemany(
        "INSERT INTO dispositions VALUES(?,?,?)",
        [(k, v, None) for k, v in included.items()]
        + [(k, None, v) for k, v in excluded.items()],
    )
    db.commit()
    db.close()
    index = source_connection(folder / "raw.sqlite")
    unknown = [
        x[0]
        for x in index.execute("SELECT form FROM raw WHERE form LIKE 'unresolved:%'")
    ]
    outside = []
    for quest, target in bad:
        row = index.execute(
            "select sig from raw where form=? order by id desc limit 1", (target,)
        ).fetchone()
        if row and row[0] == "ACRE":
            outside.append([quest, target, "ACRE"])
    bad = [pair for pair in bad if pair + ["ACRE"] not in outside]
    with (folder / "by-plugin.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["plugin", "signature", "occurrences", "winners", "superseded"])
        for plugin, sig, n, win in index.execute(
            "SELECT r.plugin,r.sig,count(*),count(w.id) FROM raw r LEFT JOIN winners w ON w.id=+r.id GROUP BY r.plugin,r.sig ORDER BY r.plugin,r.sig"
        ):
            if n != raw["stats"][plugin]["counts"][sig]:
                raise ValueError("Physical count mismatch")
            writer.writerow([plugin, sig, n, win, n - win])
    index.close()
    counts = dict(
        totals=totals,
        categories=categories,
        raw=raw["raw"],
        winners=raw["winners"],
        excluded=dict(Counter(excluded.values())),
        origins=dict(Counter(v["sources"][0].split(":")[1] for v in rows)),
    )
    if sum(counts["origins"].values()) != len(rows):
        raise ValueError("Origin count mismatch")
    issues = dict(
        unresolved_origins=unknown,
        unlinked_targets=bad,
        excluded_creature_targets=outside,
        warnings=m["warnings"]
        + [
            "UESP reconciliation pending. No wiki data was imported.",
            "Eligibility is provisional. Generic NPCs and unobtainable items may remain.",
        ],
    )
    report = dict(
        edition="classic",
        build=m["build"],
        snapshot_id=tag,
        hashes=hashes,
        counts=totals,
        coverage="provisional",
        scope=m["profile"],
        load_order=m["load_order"],
        parser=VERSION,
        schema_version=1,
        policy_version=policy["version"],
        fts=fts,
        created=now(),
        unresolved=len(unknown) + len(bad),
        source_files=m["files"],
    )
    write(folder / "counts.json", counts)
    write(folder / "issues.json", issues)
    write(folder / "manifest.json", report)
    write(folder / "entities.sha.json", ids)
    with (folder / "reconciliation.csv").open("w", newline="", encoding="utf8") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "signature",
                "occurrences",
                "superseded",
                "winners",
                "linked_records",
                "excluded_or_out_of_scope",
                "unresolved",
            ]
        )
        linked = Counter(v["sig"] for v in rows for _ in v["sources"])
        for sig, n in sorted(raw["raw"].items()):
            win = raw["winners"][sig]
            invalid = len(unknown) if sig == "REFR" else 0
            if not n >= win >= linked[sig] + invalid:
                raise ValueError("Broken record accounting")
            out.writerow(
                [
                    sig,
                    n,
                    n - win,
                    win,
                    linked[sig],
                    win - linked[sig] - invalid,
                    invalid,
                ]
            )
    with (folder / "editorial.csv").open("w", newline="", encoding="utf8") as f:
        out = csv.writer(f)
        out.writerow(["source", "status", "evidence"])
        for v in rows:
            out.writerow([v["id"], "game-only", v["category"]])
        for k, v in excluded.items():
            out.writerow([k, "excluded", v])
        for page in rules["links"].values():
            out.writerow(
                [
                    "https://en.uesp.net/wiki/" + page,
                    "access unverified",
                    "licensing review unavailable",
                ]
            )
    (folder / "validation-report.md").write_text(
        f"# Classic · provisional\n\n{sum(raw['raw'].values()):,} occurrences across {len(m['load_order'])} selected plugins. Headers balance. {len(rows):,} objectives. {len(unknown)} invalid origin keys and {len(bad)} unlinked targets. {len(outside)} creature targets outside the NPC checklist. See issues.json. External reconciliation pending.\n\nSnapshot {tag}\n"
    )
    (folder / "hashes.sha256").write_text(
        "".join(
            sha(p) + "  " + p.name + "\n"
            for p in sorted(folder.iterdir())
            if p.is_file() and p.name != "hashes.sha256"
        )
    )
    return verify(folder)


def publish(folder):
    manifest = verify(folder)
    tag = manifest["snapshot_id"]
    dest = root() / "catalogs/classic" / tag
    before = current()
    if before == dest:
        verify(dest)
        return tag
    dest.parent.mkdir(parents=True, exist_ok=True)
    if before:
        if (root() / "user/progress.sqlite").exists():
            from .progress import backup

            backup()
        old = read(before / "entities.sha.json")
        new = read(folder / "entities.sha.json")
        write(
            root() / "changes" / (tag + ".json"),
            dict(
                added=sorted(new.keys() - old.keys()),
                removed=sorted(old.keys() - new.keys()),
                changed=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
            ),
        )
    if not dest.exists():
        folder.rename(dest)
    else:
        verify(dest)
    pointer = root() / ("activate-" + uuid.uuid4().hex + ".tmp")
    write(pointer, {"snapshot": tag})
    os.replace(pointer, root() / "current.json")
    return tag


def rebuild(progress=print, profile="official", directory=None):
    d, b = locate("classic", directory)
    m = scan("classic", d, b, profile == "base")
    staging = root() / "staging"
    staging.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=staging))
    try:
        stage(d, m, tmp, progress)
        progress("Building journal and verifying checksums")
        build(tmp)
        check_sources(d, m)
        progress("Activating catalog")
        return publish(tmp)
    finally:
        if tmp.exists() and tmp.parent == staging:
            shutil.rmtree(tmp)
