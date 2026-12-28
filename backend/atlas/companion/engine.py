import re
import time
import sqlite3
from ..skill_groups import grouping
from .contracts import Result, Provider, register
from .mechanics import mechanics
from .store import resolve


class Session:
    def __init__(self,t):
        self.turn=t
        self.character=resolve(t)
        self.save=self.character.get("steam") or {}
        self.query=t.question.lower().strip().rstrip("?.!")
        if t.previous and re.match(r"^(show (the )?(math|closest)|what (about my build|if i train heavy armor first)|exclude completed|which one is closer|what happens if (this npc|he|she)|where (does|is) (he|she|it)|what (is|are) (his|her))",self.query):
            self.query=t.previous.lower()[:500].rstrip("?.!")
        self.roles=(grouping(self.character) or {}).get("major") if self.save.get("skillClass") else None
        self.snapshot=t.snapshot

    def save_ref(self,r):
        r.cite("stats","Imported Classic save",self.save["saved"],"Last save","Bound journal import","#character")


class SearchAndCalculate:
    def __init__(self,*providers):
        self.registry={}
        register(self.registry,*providers)

    def answer(self,t):
        s=Session(t)
        r=Result(request=t.request,topic=s.query[:500])
        for p in self.registry.values():
            if t.edition not in p.editions or not p.match(s.query):
                continue
            start=time.monotonic()
            try:
                p.handler(s,r)
                if (time.monotonic()-start)*1000 > p.limit_ms:
                    return Result(request=t.request,answer="Lookup took too long. Try a narrower question.")
            except (OSError,ValueError,KeyError,IndexError,TypeError,sqlite3.Error,AttributeError):
                return Result(request=t.request,answer="That local source is unavailable. Try a different lookup.",missing=[p.id])
            if r.answer:
                break
        if not r.answer:
            r.answer="I can’t establish that from the local sources. Try a person, quest, item or location by name."
            r.missing=["matching record"]
        resolve(t)
        return r


from .providers import daedra,progress,records
from .trainers import trainers
from .attributes import attributes
engine=SearchAndCalculate(attributes,trainers,mechanics,daedra,progress,records)
