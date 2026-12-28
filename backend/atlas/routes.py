from .progress import *
from .reading import GUIDE, item_facts, supplement
from .equipment import EQUIPMENT
from .catalog import verify, rebuild, fold
from .steam import classic_directory, locate, scan, discover
from .guide_setup import status as guide_status
from fastapi import APIRouter, Query, Request, Body
from fastapi.responses import FileResponse, Response
from contextlib import closing
import csv, io
from PIL import Image, ImageOps

router = APIRouter()
Domain = Literal["quests", "items", "people", "locations"]


def snap():
    f = current()
    if not f:
        raise HTTPException(409, "Import a catalog in Settings.")
    return f


@contextmanager
def catalog():
    with closing(source_connection(snap() / "catalog.sqlite")) as db:
        db.row_factory = sqlite3.Row
        db.execute("ATTACH DATABASE ? AS userdb", (path().as_uri() + "?mode=ro",))
        yield db


@router.get("/catalog/manifest")
def manifest():
    return read(current() / "manifest.json") if current() else None


@router.get("/catalog/counts")
def counts():
    return read(snap() / "counts.json")


@router.get("/catalog/issues")
def issues():
    return read(snap() / "issues.json")


@router.get("/catalog/verify")
def check():
    try:
        return verify(snap())["snapshot_id"]
    except (OSError, ValueError, sqlite3.Error):
        raise HTTPException(
            409, "Failed integrity check. Restore the previous catalog."
        )


@router.get("/catalog/report")
def report():
    return FileResponse(
        snap() / "validation-report.md", filename="validation-report.md"
    )


@router.get("/characters")
def characters():
    with connection() as db:
        return [
            profile(db, r[0])
            for r in db.execute("SELECT id FROM characters ORDER BY created,rowid")
        ]


@router.post("/characters")
def new(p: Profile):
    snap()
    p.steam = None
    with lock, connection(True) as db:
        return create(db, p)


@router.delete("/characters/{cid}")
def delete_character(cid: str, confirm_name: str = Body(embed=True)):
    return remove_profile(cid, confirm_name)


@router.patch("/characters/{cid}")
def change(cid: str, p: Profile):
    with lock, connection(True) as db:
        existing = profile(db, cid)
        # Only the local, reviewed Steam import can set the snapshot.
        p.steam = Profile(**{k: v for k, v in existing.items() if k != "id"}).steam
        if "notes" not in p.model_fields_set:
            p.notes = existing["notes"]
        db.execute(
            "UPDATE characters SET profile=?,updated=? WHERE id=?",
            (p.model_dump_json(), now(), cid),
        )
        return profile(db, cid)


@router.patch("/characters/{cid}/notes")
def character_notes(
    cid: str,
    previous: str = Body(max_length=30000),
    notes: str = Body(max_length=30000),
):
    with lock, connection(True) as db:
        selected = profile(db, cid)
        if selected["notes"] != previous:
            raise HTTPException(
                409,
                "Notes changed on another screen. Review the latest notes before saving.",
            )
        selected.pop("id")
        selected["notes"] = notes
        db.execute(
            "UPDATE characters SET profile=?,updated=? WHERE id=?",
            (Profile(**selected).model_dump_json(), now(), cid),
        )
        return profile(db, cid)


JOIN = (
    " FROM entities e LEFT JOIN userdb.progress p ON p.entity=e.id AND p.character=? "
)
DONE = "coalesce(json_extract(p.state,'$.done'),0)"
UNITS = "coalesce((select sum(value) from json_each(p.state,'$.quantities')),0)"


def summary_row(row):
    x = dict(row)
    x["state"] = json.loads(x["state"]) if x.get("state") else {}
    return x


CARD = "e.id,e.name,e.type,e.category,e.editor,e.origin,e.ord,json_extract(e.payload,'$.form') AS form,json_array_length(e.payload,'$.sources') as variants,json_extract(e.payload,'$.world') AS world,p.state,coalesce(p.rev,0) as revision"


@router.get("/characters/{cid}/summary")
def summary(cid: str):
    from .skill_groups import grouping
    with catalog() as db:
        char = profile(db, cid)
        groups = {}
        totals = {}
        for row in db.execute(
            "SELECT e.type,e.category,count(*) n,sum("
            + DONE
            + ") d"
            + JOIN
            + "GROUP BY e.type,e.category ORDER BY e.category",
            (cid,),
        ):
            typ, cat, n, d = row
            groups.setdefault(typ, []).append(dict(name=cat, total=n, done=d))
            bucket = totals.setdefault(typ, [0, 0])
            bucket[0] += d
            bucket[1] += n
        recent = [
            summary_row(r)
            for r in db.execute(
                "SELECT "
                + CARD
                + JOIN
                + "WHERE e.type!='people' AND p.rev>0 ORDER BY p.updated DESC,p.rowid DESC LIMIT 6",
                (cid,),
            )
        ]
        active = [
            summary_row(r)
            for r in db.execute(
                "SELECT "
                + CARD
                + JOIN
                + "WHERE e.type='quests' AND json_extract(p.state,'$.status') IN ('in_progress','repeatable_active') ORDER BY p.updated DESC LIMIT 5",
                (cid,),
            )
        ]
        nextq = [
            summary_row(r)
            for r in db.execute(
                "SELECT "
                + CARD
                + JOIN
                + "WHERE e.category='Main Quest' AND "
                + DONE
                + "=0 AND coalesce(json_extract(p.state,'$.status'),'not_started')='not_started' ORDER BY ord LIMIT 4",
                (cid,),
            )
        ]
        inv = db.execute(
            "SELECT count(*),coalesce(sum("
            + UNITS
            + "),0)"
            + JOIN
            + "WHERE e.type='items' AND "
            + UNITS
            + ">0",
            (cid,),
        ).fetchone()
        variants = db.execute(
            "SELECT count(*)"
            + JOIN
            + "JOIN json_each(p.state,'$.acquired') a WHERE e.type='items' AND a.value=1",
            (cid,),
        ).fetchone()[0]
        cleared = db.execute(
            "SELECT count(*)"
            + JOIN
            + "WHERE e.type='locations' AND json_extract(p.state,'$.cleared')=1",
            (cid,),
        ).fetchone()[0]
        lost = db.execute(
            "SELECT count(*) FROM userdb.progress p WHERE character=? AND NOT EXISTS(SELECT 1 FROM entities WHERE id=p.entity)",
            (cid,),
        ).fetchone()[0]
        return dict(
            character=char,
            skillGroups=grouping(char),
            groups=groups,
            totals=totals,
            grand=[
                sum(totals.get(k, [0, 0])[i] for k in ("quests", "locations"))
                for i in (0, 1)
            ],
            recent=recent,
            active=active,
            suggested=nextq,
            inventory=list(inv),
            variants=variants,
            cleared=cleared,
            orphans=lost,
        )


def conditions(status, q, category, kind, world, source):
    terms = []
    params = []
    for col, arg in [
        ("e.type", kind),
        ("e.category", category),
        ("json_extract(e.payload,'$.world')", world),
        ("e.origin", source),
    ]:
        if arg:
            terms.append(col + "=?")
            params.append(arg)
    filters = {
        "completed": DONE + "=1",
        "remaining": DONE + "=0",
        "owned": UNITS + ">0",
        "favorite": "json_extract(p.state,'$.favorite')=1",
        "notes": "length(json_extract(p.state,'$.notes'))>0",
        "cleared": "json_extract(p.state,'$.cleared')=1",
        "leveled": "json_array_length(e.payload,'$.sources')>1",
        "enchanted": "json_extract(e.payload,'$.enchantment') IS NOT NULL",
    }
    if status in filters:
        terms.append(filters[status])
    elif status and status != "all":
        terms.append("coalesce(json_extract(p.state,'$.status'),'not_started')=?")
        params.append(status)
    if q and q.strip():
        query = fold(q.strip())
        parts = re.findall(r"\w+", query)
        if parts and manifest()["fts"]:
            terms.append(
                "(instr(e.search,?)>0 OR e.rowid IN (SELECT rowid FROM names WHERE names MATCH ?))"
            )
            params.extend([query, " AND ".join('"' + s + '"*' for s in parts)])
        else:
            terms.append("instr(e.search,?)>0")
            params.append(query)
    return " WHERE " + (" AND ".join(terms) or "1"), params


@router.get("/reference/equipment")
def guide_equipment(character_id: str):
    with catalog() as db:
        profile(db, character_id)
        params = [character_id, *EQUIPMENT]
        fields = ",".join("?" for k in EQUIPMENT)
        rows = db.execute(
            "SELECT "
            + CARD
            + ",e.payload"
            + JOIN
            + f"WHERE e.type='items' AND e.origin='oblivion.esm' AND lower(e.editor) IN ({fields})",
            params,
        )
        result = []
        for row in rows:
            item = summary_row(row)
            item["info"] = json.loads(item.pop("payload"))["info"]
            item.update(EQUIPMENT[item["editor"].casefold()])
            result.append(item)
        return sorted(result, key=lambda r: r["position"])


@router.get("/search")
@router.get("/quests")
@router.get("/items")
@router.get("/people")
@router.get("/locations")
def listing(
    request: Request,
    character_id: str,
    q: str = Query("", max_length=150),
    type: Domain | None = None,
    category: str = "",
    status: str = "",
    world: str = "",
    source: str = "",
    cursor: int = Query(0, ge=0, le=1000000),
    limit: int = Query(45, ge=1, le=100),
    sort: Literal[
        "journal",
        "name",
        "Damage",
        "Armor",
        "Value",
        "Health",
        "Weight",
        "Speed",
        "Reach",
        "Quality",
    ] = "journal",
    descending: bool = False,
    browse: bool = False,
):
    resource = request.url.path.split("/")[-1]
    clause, params = conditions(
        status, q, category, type if resource == "search" else resource, world, source
    )
    if resource == "search" and browse:
        clause += " AND e.type!='people'"
    sql = JOIN + clause
    params = [character_id] + params
    with catalog() as db:
        profile(db, character_id)
        total = db.execute("SELECT count(*)" + sql, params).fetchone()[0]
        order = "e.ord," if sort == "journal" and not q else ""
        if q:
            order = "CASE WHEN lower(e.name)=lower(?) THEN 0 WHEN lower(e.name) LIKE lower(?) THEN 1 ELSE 2 END,"
            params.extend([q, q + "%"])
        if resource == "quests" and sort == "journal" and not q:
            db.create_function(
                "reading", 1, lambda ed: GUIDE.get(ed, {}).get("order", 10000)
            )
            order = "reading(e.editor),"
        if resource == "items" and sort == "name" and descending:
            order += "e.name COLLATE NOCASE DESC,"
        if resource == "items" and sort not in ("journal", "name"):
            more = supplement(snap())[0]
            db.create_function(
                "stat",
                2,
                lambda key, n: more.get(key, {}).get(sort, n),
                deterministic=True,
            )
            field = f"json_extract(e.payload,'$.info.{sort}')"
            if sort == "Value":
                field = f"""coalesce({field},json_extract(e.payload,'$.info."Base value"'))"""
            field = f"stat(e.id,{field})"
            order = f"({field} IS NULL),{field} " + ("DESC," if descending else "ASC,")
        rows = db.execute(
            "SELECT "
            + CARD
            + (",e.payload" if resource == "items" else "")
            + sql
            + " ORDER BY "
            + order
            + "e.name COLLATE NOCASE,e.id LIMIT ? OFFSET ?",
            params + [limit, cursor],
        )
        result = [summary_row(r) for r in rows]
        if resource == "items":
            folder = snap()
            for row in result:
                entity = json.loads(row.pop("payload"))
                row["info"] = item_facts(entity, folder)
                row["level"] = entity.get("level")
        return dict(total=total, rows=result)


@router.get("/maps/{world}/markers")
def markers(
    world: str,
    character_id: str,
    status: str = "",
    category: str = "",
    q: str = Query("", max_length=150),
    source: str = "",
):
    clause, params = conditions(status, q, category, "locations", world, source)
    with catalog() as db:
        profile(db, character_id)
        rows = db.execute(
            "SELECT "
            + CARD
            + ",json_extract(e.payload,'$.x') x,json_extract(e.payload,'$.y') y"
            + JOIN
            + clause,
            [character_id] + params,
        )
        return [summary_row(r) for r in rows]


def get_entity(db, key, domain):
    rec = db.execute(
        "SELECT payload FROM entities WHERE id=? AND type=?", (key, domain)
    ).fetchone()
    if not rec:
        raise HTTPException(404, "No matching entry in this catalog.")
    return json.loads(rec[0])


@router.get("/{domain}/{key}/detail")
def details(domain: Domain, key: str, character_id: str):
    with catalog() as db:
        profile(db, character_id)
        e = get_entity(db, key, domain)
        s, rev = state(db, character_id, key)
        if domain == "items":
            item_facts(e, snap())
        return dict(**e, state=s.model_dump(), revision=rev)


@router.put("/characters/{cid}/quests/{key}/stages/{stage}")
def set_stage(cid: str, key: str, stage: str, c: Change):
    c.stage = stage
    return apply(cid, "quests", key, c)


@router.put("/characters/{cid}/quests/{key}/progress")
def quest(cid: str, key: str, c: Change):
    return apply(cid, "quests", key, c)


@router.put("/characters/{cid}/{domain}/{key}")
def apply(
    cid: str,
    domain: Literal[
        "quests", "people", "items", "locations", "collection", "inventory"
    ],
    key: str,
    c: Change,
):
    if domain in ("collection", "inventory"):
        domain = "items"
    if domain == "locations" and c.stage is not None:
        from .fieldbook import detail

        place = detail(key)
        if not any(
            c.stage == "find:" + p["id"]
            for zone in [*place["zones"], {"points": place["near"]}]
            for p in zone["points"]
        ):
            raise HTTPException(422, "Unknown location marker")
    with lock, catalog() as db:
        return mutate(cid, key, c, get_entity(db, key, domain))


@router.get("/characters/{cid}/export.csv")
def export(cid: str):
    with catalog() as db:
        profile(db, cid)
        s = io.StringIO()
        out = csv.writer(s)
        out.writerow(
            ["type", "entity", "name", "category", "done", "status", "units", "notes"]
        )
        for row in db.execute(
            "SELECT e.type,e.id,e.name,e.category,"
            + DONE
            + ",json_extract(p.state,'$.status'),"
            + UNITS
            + ",json_extract(p.state,'$.notes')"
            + JOIN
            + "ORDER BY e.type,e.name",
            (cid,),
        ):
            out.writerow(
                [
                    "'" + x
                    if isinstance(x, str)
                    and x.lstrip().startswith(("=", "+", "-", "@"))
                    else x
                    for x in row
                ]
            )
        return Response(
            "\ufeff" + s.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=atlas.csv"},
        )


@router.get("/backups")
def backups():
    return sorted(
        [p.name for p in (root() / "backups").glob("atlas-*.json")], reverse=True
    )


@router.post("/backups")
def save():
    return backup()


@router.get("/backups/{filename}")
def download(filename: str):
    p = root() / "backups" / filename
    if filename not in backups() or p.resolve().parent != root() / "backups":
        raise HTTPException(404)
    return FileResponse(p, filename=filename)


@router.post("/backups/restore-preview")
def preview(b: Bundle):
    return restore(b)


@router.post("/backups/restore")
def load_backup(b: Bundle, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Confirm restore first.")
    return restore(b, True)


@router.post("/imports/scan")
def inspect():
    results = [scan(e, d, b) for e, d, b in discover()]
    if not any(result["edition"] == "classic" for result in results):
        try:
            directory, build = locate()
            results.append(scan("classic", directory, build))
        except (OSError, ValueError):
            pass
    return results


@router.post("/imports/scan-folder")
def inspect_folder(directory: str):
    try:
        return [scan("classic", classic_directory(directory))]
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error)) from error


job = {"status": "idle", "step": ""}
joblock = threading.Lock()
cancel = threading.Event()


@router.post("/imports/run")
def run(profile: Literal["official", "base"] = "official", directory: str = ""):
    try:
        selected = classic_directory(directory) if directory else None
    except (ValueError, OSError) as error:
        raise HTTPException(400, str(error)) from error
    if not joblock.acquire(False):
        raise HTTPException(409, "An import is already running.")
    cancel.clear()
    job.update(status="running", step="Scanning plugins")

    def step(s):
        if cancel.is_set():
            raise InterruptedError()
        job.update(step=s)

    def work():
        try:
            tag = rebuild(step, profile, directory=selected)
            if selected:
                setting = root() / "classic-data-path"
                pending = setting.with_suffix(".tmp")
                pending.write_text(str(selected), encoding="utf8")
                pending.replace(setting)
            job.update(status="ready", step=tag)
        except InterruptedError:
            job.update(status="cancelled", step="No catalog changes.")
        except Exception as ex:
            job.update(
                status="failed",
                step=type(ex).__name__
                + " during "
                + job["step"]
                + ". Verify the game files and retry.",
            )
        finally:
            joblock.release()

    threading.Thread(target=work, daemon=True).start()
    return job


@router.get("/imports/current")
def getjob():
    return job


guide_job = {"status": "idle", "step": ""}
guide_lock = threading.Lock()


@router.get("/guides/status")
def guides_status():
    return {**guide_status(), "job": dict(guide_job)}


@router.post("/guides/build")
def build_guides(request: Request):
    if "atlas_pairing" in request.scope:
        raise HTTPException(403, "Build guides on the gaming PC.")
    if not current():
        raise HTTPException(409, "Build the Classic catalog first.")
    if guide_status()["status"] == "ready":
        return {"status": "ready", "step": "All guides are current."}
    if not guide_lock.acquire(False):
        raise HTTPException(409, "Guide build is already running.")
    guide_job.update(status="running", step="Preparing guide sources")

    def work():
        try:
            from tools.community import main

            main(lambda message: guide_job.update(step=message))
            result = guide_status()
            if result["status"] != "ready":
                raise ValueError("One or more guide indexes did not match the catalog")
            guide_job.update(status="ready", step="All six guides are ready.")
        except Exception as error:
            guide_job.update(status="failed", step=f"{type(error).__name__}: {error}")
        finally:
            guide_lock.release()

    threading.Thread(target=work, daemon=True).start()
    return dict(guide_job)


@router.post("/imports/cancel")
def stop():
    cancel.set()
    return job


@router.get("/wallpapers")
def wallpapers():
    return [
        p.name
        for p in (root() / "assets/wallpapers").glob("*.jpg")
        if re.fullmatch(r"[0-9a-f]{64}.jpg", p.name)
    ]


@router.get("/wallpapers/{name}")
def wallpaper(name: str):
    p = root() / "assets/wallpapers" / name
    if name not in wallpapers() or p.resolve().parent != root() / "assets/wallpapers":
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg")


@router.post("/wallpapers")
async def add_wallpaper(req: Request):
    buf = await req.body()
    if len(buf) > 16000000:
        raise HTTPException(413, "Choose a smaller image.")
    try:
        with Image.open(io.BytesIO(buf), formats=["JPEG", "PNG", "WEBP"]) as im:
            if im.width * im.height > 32000000:
                raise ValueError()
            im.thumbnail((2560, 1440))
            image = ImageOps.exif_transpose(im).convert("RGB")
            name = hashlib.sha256(buf).hexdigest() + ".jpg"
            folder = root() / "assets/wallpapers"
            folder.mkdir(parents=True, exist_ok=True)
            if folder.resolve() != folder or (folder / name).is_symlink():
                raise ValueError()
            image.save(folder / name, quality=90)
            return name
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "Use a valid JPEG, PNG or WebP under 32 megapixels.")


@router.get("/{domain}/{key}")
def item_detail(domain: Domain, key: str, character_id: str):
    return details(domain, key, character_id)
