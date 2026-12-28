from .catalog import current, read, source_connection
from .config import *
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from fastapi import HTTPException
from typing import Annotated, Literal
from contextlib import contextmanager
import sqlite3, uuid, threading, re

lock = threading.RLock()
Status = Literal[
    "not_started",
    "in_progress",
    "completed",
    "failed",
    "blocked",
    "unavailable",
    "repeatable_active",
]
Label = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]
Quantity = Annotated[int, Field(ge=0, le=9999999, strict=True)]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class MagicSnapshot(Model):
    skills: dict[str, Annotated[int, Field(ge=0, le=255)]] | None = None
    luck: Annotated[int, Field(ge=0, le=255)] | None = None
    spells: list[Annotated[str, StringConstraints(pattern=r"^classic:[a-z0-9_. -]+:[0-9A-F]{6}$")]] | None = Field(default=None, max_length=10000)


class SkillClass(Model):
    name: Label
    majors: list[Label] = Field(min_length=7, max_length=7)
    digest: str = Field(pattern="^[0-9a-f]{64}$")


class SteamSnapshot(Model):
    skillClass: SkillClass | None = Field(default=None, exclude_if=lambda v: v is None)
    name: str = Field(min_length=1, max_length=128)
    level: int = Field(ge=1, le=9999)
    race: Label
    sign: Label
    health: Quantity
    magicka: Quantity
    stamina: Quantity
    gates: Quantity | None
    explored: Quantity | None
    saved: str = Field(max_length=48)
    checksum: str = Field(pattern="^[0-9a-f]{64}$")
    # Classic weapon damage needs the current Strength attribute. Older syncs
    # may omit it and are shown as needing a fresh sync in the weapon guide.
    strength: int | None = Field(default=None, ge=0, le=255)
    magic: MagicSnapshot | None = Field(default=None, exclude_if=lambda v: v is None)


class Profile(Model):
    # Omit an absent snapshot to preserve the hashes of pre-sync backups.
    steam: SteamSnapshot | None = Field(default=None, exclude_if=lambda v: v is None)
    name: Label = Field(min_length=1)
    race: Label = ""
    birthsign: Label = ""
    job: Label = ""
    level: int = Field(default=1, ge=1, le=9999)
    notes: str = Field(default="", max_length=30000)
    edition: Literal["classic"] = "classic"


class State(Model):
    status: Status = "not_started"
    prior: Status = "not_started"
    done: bool = False
    cleared: bool = False
    favorite: bool = False
    notes: str = Field(default="", max_length=12000)
    stages: dict[str, bool] = Field(default_factory=dict, max_length=2000)
    acquired: dict[str, bool] = Field(default_factory=dict, max_length=500)
    quantities: dict[str, Quantity] = Field(default_factory=dict, max_length=500)


class Change(Model):
    revision: int = Field(ge=0)
    done: bool | None = None
    status: Status | None = None
    cleared: bool | None = None
    favorite: bool | None = None
    notes: str | None = Field(default=None, max_length=12000)
    stage: str | None = None
    checked: bool | None = None
    variant: str | None = None
    quantity: Quantity | None = None
    undo: bool = False


def path():
    return root() / "user/progress.sqlite"


@contextmanager
def connection(write_mode=False):
    db = sqlite3.connect(path(), timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        if write_mode:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init():
    with lock:
        path().parent.mkdir(parents=True, exist_ok=True)
        with connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            v = db.execute("PRAGMA user_version").fetchone()[0]
            if v not in (0, 1):
                raise RuntimeError("Unsupported progress schema")
            if v == 0:
                if db.execute(
                    "select count(*) from sqlite_master where type='table'"
                ).fetchone()[0]:
                    raise RuntimeError(
                        "Unrecognized database, back up before migrating."
                    )
                db.executescript((PROJECT / "backend/migrations/001.sql").read_text())


def profile(db, cid):
    row = db.execute("select * from characters where id=?", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Character not found")
    return dict(id=cid, **json.loads(row["profile"]))


def create(db, p):
    cid = uuid.uuid4().hex
    db.execute(
        "INSERT INTO characters VALUES(?,?,?,?)",
        (cid, p.model_dump_json(), now(), now()),
    )
    return profile(db, cid)


def state(db, cid, key):
    p = db.execute(
        "select * from progress where character=? and entity=?", (cid, key)
    ).fetchone()
    return (State.model_validate_json(p["state"]), p["rev"]) if p else (State(), 0)


def update(s, c, e):
    typ = e["type"]
    if (
        typ == "locations"
        and c.stage is not None
        and c.stage.startswith("find:")
        and c.checked is not None
        and c.status is None
    ):
        if c.checked:
            if len(s.stages) >= 2000 and c.stage not in s.stages:
                raise HTTPException(422, "Location marker limit reached")
            s.stages[c.stage] = True
        else:
            s.stages.pop(c.stage, None)
    elif any(a is not None for a in (c.stage, c.status, c.checked)) and typ != "quests":
        raise HTTPException(422, "Choose a quest")
    if c.cleared is not None and typ != "locations":
        raise HTTPException(422, "Choose a location")
    if (c.variant is not None or c.quantity is not None) and typ != "items":
        raise HTTPException(422, "Choose an item")
    if c.notes is not None:
        s.notes = c.notes
    if c.favorite is not None:
        s.favorite = c.favorite
    if c.cleared is not None:
        s.cleared = c.cleared
    if c.done is not None and typ != "items":
        s.done = c.done
    if typ == "quests":
        if c.stage is not None:
            if c.checked is None or c.stage not in {a["key"] for a in e["stages"]}:
                raise HTTPException(422, "Unknown stage")
            s.stages[c.stage] = c.checked
        nxt = c.status or (
            (
                "completed"
                if c.done
                else (s.prior if s.status == "completed" else s.status)
            )
            if c.done is not None
            else s.status
        )
        if nxt == "completed" and s.status != "completed":
            s.prior = s.status
        s.status = nxt
        s.done = nxt == "completed"
    elif typ == "items" and (c.done is not None or c.quantity is not None):
        key = c.variant or e["sources"][0]
        if key not in e["sources"]:
            raise HTTPException(422, "Unknown variant")
        if c.quantity is not None:
            s.quantities[key] = c.quantity
            if c.quantity:
                s.acquired[key] = True
        if c.done is not None:
            if not c.done and s.quantities.get(key):
                raise HTTPException(409, "Set owned quantity to zero first.")
            s.acquired[key] = c.done
        s.done = any(s.acquired.values())
    return s


def mutate(cid, key, c, e):
    with lock, connection(True) as db:
        profile(db, cid)
        s, rev = state(db, cid, key)
        if rev != c.revision:
            raise HTTPException(
                409, "Changed elsewhere. Reopen this entry and try again."
            )
        old = s.model_dump_json()
        if c.undo:
            row = db.execute(
                "select before_state from history where character=? and entity=? and rev=?",
                (cid, key, rev),
            ).fetchone()
            if not row:
                raise HTTPException(409, "Nothing to undo")
            s = State.model_validate_json(row[0])
        else:
            s = update(s, c, e)
        rev = record_change(db, cid, key, rev, old, s, "undo" if c.undo else "manual")
        return dict(**s.model_dump(), revision=rev)


def record_change(db, cid, key, rev, old, s, action):
    new = s.model_dump_json()
    if new != old:
        rev += 1
        db.execute(
            "INSERT INTO progress VALUES(?,?,?,?,?) ON CONFLICT(character,entity) DO UPDATE SET state=excluded.state,rev=excluded.rev,updated=excluded.updated",
            (cid, key, new, rev, now()),
        )
        db.execute(
            "INSERT INTO history VALUES(NULL,?,?,?,?,?,?,?)",
            (cid, key, old, new, rev, now(), action),
        )
    return rev


class Saved(Model):
    entity: str = Field(pattern=r"^[a-zA-Z0-9:._-]{1,220}$")
    state: State


class SavedProfile(Model):
    profile: Profile
    rows: list[Saved] = Field(max_length=100000)


class Payload(Model):
    version: Literal[1]
    snapshot: str | None
    created: str
    profiles: list[SavedProfile] = Field(max_length=1000)


class Bundle(Model):
    payload: Payload
    sha256: str = Field(pattern="^[a-f0-9]{64}$")


def backup():
    with lock, connection() as db:
        db.execute("BEGIN")
        snap = current()
        payload = Payload(
            version=1, created=now(), snapshot=snap.name if snap else None, profiles=[]
        )
        for p in db.execute("select * from characters order by created"):
            records = [
                Saved(entity=r[0], state=State.model_validate_json(r[1]))
                for r in db.execute(
                    "select entity,state from progress where character=? order by entity",
                    (p["id"],),
                )
            ]
            payload.profiles.append(
                SavedProfile(
                    profile=Profile.model_validate_json(p["profile"]), rows=records
                )
            )
        bundle = Bundle(payload=payload, sha256=digest(payload.model_dump()))
        name = (
            "atlas-"
            + payload.created[:19].replace(":", "")
            + "-"
            + uuid.uuid4().hex[:8]
            + ".json"
        )
        folder = root() / "backups"
        folder.mkdir(exist_ok=True)
        tmp = folder / (name + ".tmp")
        write(tmp, bundle.model_dump())
        os.replace(tmp, folder / name)
        return dict(name=name, sha256=bundle.sha256)


def remove_profile(cid, confirm_name):
    # Hold the write transaction while the backup reads the committed state.
    with lock, connection(True) as db:
        selected = profile(db, cid)
        if selected["name"] != confirm_name:
            raise HTTPException(409, "The name changed. Reopen the character first.")
        saved = backup()
        archive = Bundle.model_validate_json(
            (root() / "backups" / saved["name"]).read_bytes()
        )
        if (
            digest(archive.payload.model_dump()) != archive.sha256
            or archive.sha256 != saved["sha256"]
        ):
            raise HTTPException(500, "Could not verify the backup. Character kept.")
        db.execute("DELETE FROM history WHERE character=?", (cid,))
        db.execute("DELETE FROM progress WHERE character=?", (cid,))
        db.execute("DELETE FROM characters WHERE id=?", (cid,))
        return dict(removed=cid, backup=saved["name"])


def restore(bundle, confirm=False):
    if digest(bundle.payload.model_dump()) != bundle.sha256:
        raise HTTPException(422, "Backup checksum mismatch")
    snap = current()
    if not snap:
        raise HTTPException(409, "Activate a catalog first")
    cat = source_connection(snap / "catalog.sqlite")
    try:
        known = {r[0] for r in cat.execute("SELECT id FROM entities")}
        profiles = bundle.payload.profiles
        ids = []
        for p in profiles:
            if len({r.entity for r in p.rows}) != len(p.rows):
                raise HTTPException(422, "Duplicate progress")
            for r in p.rows:
                if r.entity not in known:
                    continue
                e = json.loads(
                    cat.execute(
                        "SELECT payload FROM entities WHERE id=?", (r.entity,)
                    ).fetchone()[0]
                )
                s = r.state
                if e["type"] == "quests" and (
                    s.done != (s.status == "completed")
                    or set(s.stages) - {t["key"] for t in e["stages"]}
                ):
                    raise HTTPException(422, "Quest mapping conflict")
                if e["type"] == "items" and (
                    s.done != any(s.acquired.values())
                    or (set(s.quantities) | set(s.acquired)) - set(e["sources"])
                    or any(q and not s.acquired.get(k) for k, q in s.quantities.items())
                ):
                    raise HTTPException(422, "Item mapping conflict")
        if confirm:
            with lock:
                backup()
                with connection(True) as db:
                    for p in profiles:
                        cid = create(db, p.profile)["id"]
                        ids.append(cid)
                        db.executemany(
                            "INSERT INTO progress VALUES(?,?,?,?,?)",
                            [
                                (cid, r.entity, r.state.model_dump_json(), 1, now())
                                for r in p.rows
                            ],
                        )
        return dict(
            profiles=[p.profile.name for p in profiles],
            rows=sum(len(p.rows) for p in profiles),
            orphans=sum(r.entity not in known for p in profiles for r in p.rows),
            different_snapshot=bundle.payload.snapshot != snap.name,
            created=ids,
            sha256=bundle.sha256,
        )
    finally:
        cat.close()
