"""Bounded answer plans. Only host-created clauses, routes and cards cross the stream."""
import json,time,threading,os
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field
from fastapi import HTTPException
from ..config import digest
from . import inference,memory,journey
from .contracts import Context,Result,Card
from .store import settings,store,resolve
from .graph3 import VERSION,graph,DISC,HOME
from .journey import eligible

enabled=os.getenv("ATLAS_PHASE3","1")=="1" and (HOME/"current.json").is_file()
jobs={}
guard=threading.RLock()


class Selection(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    intent:Literal["answer","clarify","unknown"]
    facts:list[int]=Field(max_length=6)
    cards:list[int]=Field(max_length=2)
    actions:list[int]=Field(max_length=2)


def stamp(t):
    return digest([memory.scope(t),t.conversation,t.request,VERSION])


def slots(t,r):
    # Every slot carries a complete host claim (including polarity, qualifiers and units).
    claims=[r.answer]
    if ". " in r.answer and "\n" not in r.answer:
        first,rest=r.answer.split(". ",1)
        if not rest.endswith("?") and len(first)>10 and not r.missing and not any(w in r.answer.lower() for w in ("unless","unknown","exception","if ","only","requires","not ","missing","may ")):
            claims.append(rest+" "+first+".")
    seal=digest([stamp(t),r.model_dump(exclude={"metrics","diagnostic","mode"})])
    return claims,seal


def accept(raw,t,r,seal):
    plan=Selection.model_validate_json(raw)
    variants,actual=slots(t,r)
    if actual!=seal or r.scope!=stamp(t):raise ValueError("scope or claim changed")
    if plan.intent!="answer" or len(plan.facts)!=1:raise ValueError("answer plan")
    for refs,pool in [(plan.facts,variants),(plan.cards,r.cards),(plan.actions,r.actions)]:
        if len(refs)!=len(set(refs)) or any(i<0 or i>=min(16,len(pool)) for i in refs):raise ValueError("slot outside permitted collection")
    # Ranking never removes a valid host control.
    for refs,pool in [(plan.cards,r.cards),(plan.actions,r.actions)]:
        pool[:]=[pool[i] for i in refs]+[x for i,x in enumerate(pool) if i not in refs]
    return variants[plan.facts[0]]


def style(p):
    return "" if p.serious else {"scroll":"From the archives","prince":"A remarkably sensible lead","watcher":"Observed"}[p.theme]


def respond(t,tools,live,event,progress,emit):
    start=time.perf_counter()
    t=t.model_copy(update=dict(previous="",hints=t.disclosure!="full",disclosure=t.disclosure or "hints"))
    key=(memory.scope(t),t.conversation)
    with guard:
        prior=jobs.get(key)
        if prior:prior.set()
        jobs[key]=event
    try:
        session=memory.read_session(t)
        if t.regenerate:
            if not session["messages"] or session["messages"][-1]["q"]!=t.question:raise HTTPException(409,"This turn has changed.")
            session["focus"]=session["messages"].pop()["before"]
        with store() as db:p=settings(db,t)
        progress("Checking Atlas")
        r,f=journey.project(t,session,tools,live)
        r.metrics["retrieval_ms"]=round((time.perf_counter()-start)*1000,2)
        r.mode="Classic"
        if p.mode!="classic" and r.missing==["matching record"]:
            from .conversation import rewrite
            progress("Resolving the question")
            try:
                query=rewrite(t,session,p,event,r,progress)
                if query:
                    timing=r.metrics.copy()
                    r,f=journey.project(t.model_copy(update={"question":query}),session,tools,live)
                    r.metrics.update({"intent_"+k:v for k,v in timing.items()})
                    r.mode=p.mode.title()+" · interpreted, Atlas answer"
            except inference.Unavailable:
                r.mode="Classic · fallback"
        r.scope=stamp(t)
        r.engine=VERSION
        r.persona=style(p)
        r.selected_mode=p.mode
        r.diagnostic="Direct Atlas answer" if r.mode=="Classic" else r.mode
        with graph(t.snapshot) as db:
            r.actions=[a for a in r.actions if eligible(db,DISC[t.disclosure],a.target)]
        if p.mode!="classic" and r.evidence and r.kind!="Character record" and not r.steps and not r.comparison and not r.missing and not any(e.provenance in ("Imported reference","Live","Unconfirmed live observation") for e in r.evidence):
            progress("Loading local model")
            claims,seal=slots(t,r)
            options=dict(choices=claims,actions=[x.label for x in r.actions[:16]],cards=[x.title for x in r.cards[:16]])
            # A follow-up can refer to earlier cards. Only this turn's indexes are valid.
            if session["messages"]:
                options={key:dict(enumerate(labels)) for key,labels in options.items()}
            prompt=json.dumps(dict(question=t.question,**options),ensure_ascii=False)
            try:
                raw=inference.adapter.generate('Rank the supplied answers for the question. Choose the best one. Return only JSON like {"intent":"answer","facts":[0],"cards":[],"actions":[]}. Use zero-based indexes. Choose one fact. Optionally rank up to two relevant actions and cards. Never add text.',prompt,p,event,r.metrics,progress,limit=70)
                r.answer=accept(raw,t,r,seal)
                r.mode=p.mode.title()+" · "+("Vulkan" if r.metrics.get("gpu") else "CPU")+" · plan"
                r.diagnostic="Qwen selected validated host wording and control order"
            except (ValueError,inference.Unavailable) as exc:
                r.mode="Classic · checked fallback"
                r.diagnostic="Runtime unavailable" if isinstance(exc,inference.Unavailable) else "Rejected selection. Invalid schema, reference or scope."
        if event.is_set():raise inference.Stopped()
        f["summary"]=" · ".join(str(v) for v in (f.get("build"),f.get("label"),f.get("skill"),f.get("intent")) if v)[:250]
        r.summary=f["summary"]
        resolve(t)
        r.metrics["validated_ms"]=round((time.perf_counter()-start)*1000,1)
        import re
        for part in re.findall(r"\S+\s*",r.answer):
            if event.is_set():raise inference.Stopped()
            emit(part)
            if event.wait(.026):raise inference.Stopped()
        with guard:
            if event.is_set() or jobs.get(key)!=event:raise inference.Stopped()
            r.metrics["total_ms"]=round((time.perf_counter()-start)*1000,1)
            memory.commit(t,r,session,f)
        return r
    finally:
        with guard:
            if jobs.get(key)==event:jobs.pop(key,None)


def prior(t):
    if not enabled or not t.phase3:raise HTTPException(404,"Phase 3 is disabled")
    session=memory.read_session(t)
    for m in reversed(session["messages"]):
        if m["r"]["request"]==t.request and m["r"].get("scope")==stamp(t):
            return Result.model_validate(m["r"])
    raise HTTPException(409,"This answer has expired. Ask again.")


def destination(t,index):
    r=prior(t)
    if index<0 or index>=len(r.actions):raise HTTPException(404,"No such control")
    target=r.actions[index].target
    with graph(t.snapshot) as db:
        if eligible(db,DISC[t.disclosure or "hints"],target):return target
    raise HTTPException(409,"Destination no longer available")
