"""Opt-in, revocable review queue. No automatic application or training."""
from typing import Literal
from uuid import uuid4
import json,re
from pydantic import Field
from fastapi import HTTPException
from .contracts import Contract,Context
from .store import store,key,resolve
from . import checked
from ..config import now


class Report(Contract):
    context: Context
    issue:Literal["incorrect","wrong subject","spoiler","bad link","unclear","missing source"]
    correction:str=Field(default="",max_length=320)
    consent:Literal[True]


def init(db):
    db.execute("""create table if not exists companion_review_v3(
        owner text, id text primary key, body text not null)""")


def submit(report: Report):
    t=report.context
    r=checked.prior(t)
    value=report.correction.strip()
    if re.search(r"(?i)(?:[a-z]:\\|https?://|@|token=|\\\\|/users/|/home/)",value):
        raise HTTPException(422,"Remove addresses, file paths and credentials before saving.")
    item=dict(id=uuid4().hex,submitted=now(),issue=report.issue,proposed=value,status="pending review",
              basis=t.snapshot,edition=t.edition,disclosure=t.disclosure,reason=r.diagnostic,
              references=[dict(id=e.id,source=e.provenance,revision=e.revision) for e in r.evidence[:12]
                          if e.provenance not in ("Journal","User supplied","Player statement","Last save","Live","Unconfirmed live observation")])
    with store() as db:
        init(db)
        db.execute("insert into companion_review_v3 values(?,?,?)",(key(t),item["id"],json.dumps(item)))
    return item["id"]


def records(t:Context):
    resolve(t)
    with store() as db:
        init(db)
        return [json.loads(x[0]) for x in db.execute("select body from companion_review_v3 where owner=? order by rowid desc",(key(t),))
                if json.loads(x[0])["disclosure"]==t.disclosure]


def withdraw(t:Context,report_id:str,confirm:bool=False):
    resolve(t)
    if not confirm:raise HTTPException(409,"Confirm feedback deletion")
    with store() as db:
        init(db)
        if report_id=="all":db.execute("delete from companion_review_v3 where owner=?",(key(t),))
        else:db.execute("delete from companion_review_v3 where owner=? and id=?",(key(t),report_id))
    return True
