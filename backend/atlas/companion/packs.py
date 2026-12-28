"""Small JSON reference packs. One version of rollback, no filesystem references."""
from typing import Literal
import sys
import json
from pathlib import Path
from pydantic import Field, model_validator
from .contracts import Contract
from .store import store
from ..config import digest


class Section(Contract):
    id:str=Field(pattern=r"^[a-z0-9-]{1,40}$")
    title:str=Field(min_length=1,max_length=90)
    text:str=Field(min_length=1,max_length=700)
    spoiler:Literal[True]


class Pack(Contract):
    id:str=Field(pattern=r"^[a-z0-9-]{1,40}$")
    edition:Literal["classic"]
    language:Literal["en"]
    attribution:str=Field(min_length=1,max_length=160)
    permissions:Literal["local-use"]
    dependencies:list[str]=Field(max_length=0)
    games:list[Literal["classic"]]=Field(min_length=1,max_length=1)
    review:Literal["unreviewed","DEMO"]
    cases:list[str]=Field(min_length=1,max_length=30)
    sections:list[Section]=Field(min_length=1,max_length=100)
    hash:str

    @model_validator(mode="after")
    def valid(self):
        if digest(self.model_dump(exclude={"hash"}))!=self.hash:
            raise ValueError("Pack hash mismatch")
        if len({x.id for x in self.sections})!=len(self.sections) or not set(self.cases)<={x.title for x in self.sections}:
            raise ValueError("Duplicate ID or failed validation case")
        raw=self.model_dump_json().lower()
        if any(x in raw for x in ("<",">","://","javascript:","data:","../","\\","file:","powershell","#!/")):
            raise ValueError("Expected plain text only")
        return self


def install(pack,apply=False):
    with store() as db:
        old=db.execute("select data from packs where id=?",(pack.id,)).fetchone()
        if apply:
            db.execute("replace into packs values(?,?,?)",(pack.id,pack.model_dump_json(),old[0] if old else None))
        return {"id":pack.id,"count":len(pack.sections),"replaces":bool(old),"hash":pack.hash}


def rollback(name):
    with store() as db:
        old=db.execute("select previous from packs where id=?",(name,)).fetchone()
        if old and old[0]:
            db.execute("update packs set data=previous,previous=null where id=?",(name,))
        else:
            db.execute("delete from packs where id=?",(name,))


if __name__=="__main__":
    path=Path(sys.argv[1])
    if path.is_symlink() or path.suffix.lower()!=".json" or path.stat().st_size>128000:
        raise ValueError("Expected a small JSON file")
    print(Pack.model_validate_json(path.read_bytes()).id,"valid")
