import sqlite3
import json
import os
from contextlib import contextmanager, closing
from pathlib import Path
from fastapi import HTTPException
from ..config import root, digest
from .. import routes
from .contracts import Preferences


def folder():
    if os.getenv("ATLAS_COMPANION_PRODUCTION")=="1":
        path=root()/"companion-v1"
        if path.resolve()!=path:raise RuntimeError("Unexpected companion storage")
        return path
    sandbox=Path(os.environ["LOCALAPPDATA"])/"OblivionAtlasSandbox"
    path=sandbox/"companion-v1"
    if os.getenv("ATLAS_TEST_MODE")!="1" or root()!=sandbox or path.resolve()!=path:
        raise RuntimeError("Companion needs a local sandbox")
    return path


@contextmanager
def store():
    path=folder()
    path.mkdir(exist_ok=True)
    file=path/"memory.sqlite"
    if file.resolve()!=file:
        raise RuntimeError("Invalid memory path")
    with closing(sqlite3.connect(file)) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS prefs(scope TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE IF NOT EXISTS history(scope TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE IF NOT EXISTS packs(id TEXT PRIMARY KEY, data TEXT, previous TEXT);
        PRAGMA user_version=1;
        """)
        yield db


def resolve(t):
    with routes.catalog() as db:
        db.execute("PRAGMA query_only=ON")
        c=routes.profile(db,t.cid)
    saved=(c.get("steam") or {}).get("checksum","")
    if c["edition"]!=t.edition or t.snapshot!=routes.snap().name or saved!=t.save:
        raise HTTPException(409,"Character or catalog changed. Refresh Atlas.")
    return c


def key(t):
    return digest([t.edition,t.cid])


def thread(t):
    return digest([key(t),t.snapshot,t.save,t.hints])


def settings(db,t):
    row=db.execute("SELECT data FROM prefs WHERE scope=?",(key(t),)).fetchone()
    return Preferences.model_validate_json(row[0]) if row else Preferences()


def state(t, update=None, erase=False):
    resolve(t)
    with store() as db:
        k=key(t)
        if erase:
            db.execute("DELETE FROM prefs WHERE scope=?",(k,))
        if update:
            db.execute("REPLACE INTO prefs VALUES(?,?)",(k,update.model_dump_json()))
        p=settings(db,t)
        if erase:
            db.execute("DELETE FROM history WHERE scope=?",(k,))
        old=db.execute("SELECT data FROM history WHERE scope=?",(k,)).fetchone()
        data=json.loads(old[0]) if old else {}
        return dict(prefs=p,history=data.get(thread(t),[]),packs=[i[0] for i in db.execute("select id from packs")])


def remember(t,r):
    resolve(t)
    with store() as db:
        if settings(db,t).remember:
            row=db.execute("SELECT data FROM history WHERE scope=?",(key(t),)).fetchone()
            data=json.loads(row[0]) if row else {}
            messages=data.get(thread(t),[])[-11:]+[dict(q=t.question,r=r.model_dump())]
            db.execute("REPLACE INTO history VALUES(?,?)",(key(t),json.dumps({thread(t):messages})))
