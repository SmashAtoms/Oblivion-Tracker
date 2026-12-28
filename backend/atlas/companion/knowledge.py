"""Local immutable generation of the shared search table, independent of profiles."""
from contextlib import closing
from functools import lru_cache
import json
import re
import sqlite3
import threading
import difflib
import unicodedata
from ..config import PROJECT,root,digest
from .. import routes
from .store import folder,store

lock=threading.Lock()
building=PROJECT/"frontend/src/BuildingIndex.ts"


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",text.lower())))


@lru_cache(maxsize=6)
def read(path,stamp):
    raw=path.read_text(encoding="utf8")
    if path==building:
        raw=raw.split(" = ",1)[1].strip().rstrip(";")
    return json.loads(raw)


def source(snapshot,name):
    path=building if name=="doors" else root()/f"guides/atlas-{name}/index.json"
    try:
        data=read(path,path.stat().st_mtime_ns)
        if data.get("snapshot")==snapshot:
            return data
    except (ValueError,IndexError,OSError):
        pass
    return {}


@lru_cache(maxsize=2)
def people(snapshot,stamp):
    return {x["id"]:x for x in source(snapshot,"people").get("people",[])}


def guides(snapshot):
    path=root()/"guides/atlas-people/index.json"
    return people(snapshot,path.stat().st_mtime_ns) if path.exists() else {}


def documents(snapshot):
    with routes.catalog() as db:
        for k,name,kind,ed,payload in db.execute("SELECT id,name,type,editor,payload FROM entities"):
            yield k,name,kind,ed,payload
    for k,p in guides(snapshot).items():
        yield k,p["name"],"people"," ".join(p.get("aliases",[])),json.dumps(p)
    for k,p in source(snapshot,"doors").get("places",{}).items():
        yield k,p["name"],"door",p["city"]+" "+p["name"],json.dumps(p)
    for p in source(snapshot,"almanac").get("cities",[]):
        yield p["name"],p["name"],"city","",json.dumps({"region":p["region"]})
    with store() as db:
        for data, in db.execute("select data from packs"):
            pack=json.loads(data)
            for section in pack["sections"]:
                yield pack["id"]+"/"+section["id"],section["title"],"pack",section["text"],json.dumps(dict(section,credit=pack["attribution"],revision=pack["hash"]))


def fingerprint(snapshot):
    files=[building]+[root()/f"guides/atlas-{x}/index.json" for x in ("people","almanac","quests")]
    with store() as db:
        return digest([5,snapshot,[p.stat().st_mtime_ns if p.exists() else 0 for p in files],
                       db.execute("select id,data from packs order by id").fetchall()])


def build(db,rows,revision,fts=True):
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute("drop table if exists docs")
        db.execute("drop table if exists terms")
        db.execute("create table docs(id text primary key,title text,kind text,words text,payload text)")
        db.executemany("insert or replace into docs values(?,?,?,?,?)",
                       ((k,title,kind,norm(title+" "+(alias or "")),payload) for k,title,kind,alias,payload in rows))
        if not db.execute("select 1 from docs limit 1").fetchone():
            raise ValueError("Empty index")
        if fts:
            try:
                db.execute("create virtual table terms using fts5(words)")
                db.execute("insert into terms(rowid,words) select rowid,words from docs")
            except sqlite3.OperationalError as exc:
                if "no such module" not in str(exc): raise
        db.execute("create table if not exists meta(revision text)")
        db.execute("delete from meta")
        db.execute("insert into meta values(?)",(revision,))
        db.commit()
    except BaseException:
        db.rollback()
        raise


def lookup(db,text,kind="",hints=True):
    exact=db.execute("select * from docs where id=? collate nocase",(text,)).fetchall()
    words=norm(text)
    if not words:return []
    tokens=words.split()[:12]
    filt=" and kind=?" if kind else ""
    args=[kind] if kind else []
    if hints:filt+=" and kind!='pack'"
    if exact:
        rows=[r for r in exact if (not kind or r[2]==kind) and (not hints or r[2]!="pack")]
    elif db.execute("select 1 from sqlite_master where name='terms'").fetchone():
        rows=db.execute("select docs.* from terms join docs on docs.rowid=terms.rowid where terms match ?"+filt+" order by rank limit 40",
                       [" AND ".join('"'+w+'"*' for w in tokens)]+args).fetchall()
    else:
        rows=db.execute("select * from docs where "+" and ".join("words like ?" for _ in tokens)+filt+" limit 40",
                        ["%"+w+"%" for w in tokens]+args).fetchall()
    if not rows and len(words)>=5:
        names={norm(x):x for x, in db.execute("select title from docs where 1"+filt,args)}
        near=difflib.get_close_matches(words,names,n=3,cutoff=.81)
        for name in near:
            rows.extend(db.execute("select * from docs where title=?"+filt,[names[name]]+args).fetchall())
    best=[r for r in rows if norm(r[1])==words]
    return (best or rows)[:5]


def search(s,r,text,kind=""):
    revision=fingerprint(s.snapshot)
    with lock, closing(sqlite3.connect(folder()/"index.sqlite")) as db:
        old=db.execute("select 1 from sqlite_master where name='meta'").fetchone()
        if not old or db.execute("select revision from meta").fetchone()!=(revision,):
            try:
                build(db,documents(s.snapshot),revision)
            except (OSError,ValueError,sqlite3.Error,KeyError):
                r.warnings.append("Index refresh failed. Previous entries retained and hidden until refreshed.")
                return []
        return lookup(db,text,kind,s.turn.hints)
