"""Bounded v2 sessions. Never read another profile's last message."""
from collections import OrderedDict
from threading import RLock
import json
import time
from .store import store,resolve,key,settings
from ..config import digest

mutex=RLock()
recent=OrderedDict()
MAX_TURNS=40


def scope(t):
    parts=[key(t),t.snapshot,t.save,t.disclosure or ("hints" if t.hints else "full")]
    if t.phase3:parts.append("phase3")
    return digest(parts)


def open_table(db):
    db.execute("""CREATE TABLE IF NOT EXISTS conversations_v2(
        owner TEXT, scope TEXT, id TEXT, updated REAL, data TEXT,
        PRIMARY KEY(owner,scope,id))""")


def empty():
    return {"focus":{},"messages":[],"updated":0}


def read_session(t):
    resolve(t)
    k=(key(t),scope(t),t.conversation)
    with mutex,store() as db:
        open_table(db)
        if k in recent:
            recent.move_to_end(k)
            return json.loads(recent[k])
        if settings(db,t).remember:
            item=db.execute("select data from conversations_v2 where owner=? and scope=? and id=?",k).fetchone()
            if item:return json.loads(item[0])
    return empty()


def commit(t,r,session,focus):
    resolve(t)
    k=(key(t),scope(t),t.conversation)
    messages=session["messages"][:]
    if t.regenerate and messages and messages[-1]["q"]==t.question:
        messages.pop()
    messages.append({"q":t.question,"r":r.model_dump(),"before":session["focus"]})
    data=json.dumps(dict(messages=messages[-MAX_TURNS:],focus=focus,updated=time.time()))
    with mutex,store() as db:
        open_table(db)
        recent[k]=data
        recent.move_to_end(k)
        if len(recent)>32:recent.popitem(last=False)
        if settings(db,t).remember:
            db.execute("replace into conversations_v2 values(?,?,?,?,?)",(*k,time.time(),data))


def sessions(t):
    resolve(t)
    prefix=(key(t),scope(t))
    with mutex,store() as db:
        open_table(db)
        rows={k[2]:v for k,v in recent.items() if k[:2]==prefix}
        if settings(db,t).remember:
            for name,data in db.execute("select id,data from conversations_v2 where owner=? and scope=? order by updated desc limit 50",prefix):
                rows.setdefault(name,data)
    result=[]
    for name,raw in rows.items():
        data=json.loads(raw)
        messages=data["messages"]
        result.append({"id":name,"title":messages[0]["q"][:68],"summary":messages[-1]["r"].get("summary",""),
                       "count":len(messages),"updated":data["updated"]})
    return sorted(result,key=lambda x:-x["updated"])


def forget(t,all_sessions=False):
    resolve(t)
    k=(key(t),scope(t),t.conversation)
    with mutex,store() as db:
        open_table(db)
        for name in list(recent):
            if name==k or (all_sessions and name[0]==k[0]):recent.pop(name)
        if all_sessions:
            db.execute("delete from conversations_v2 where owner=?",(k[0],))
        else:
            db.execute("delete from conversations_v2 where owner=? and scope=? and id=?",k)


def display(session):
    return [{"q":m["q"],"r":m["r"]} for m in session["messages"]]
