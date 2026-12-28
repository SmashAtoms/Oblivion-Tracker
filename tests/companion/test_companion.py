"""Synthetic DEMO characters. Optional integration against the local Classic catalog."""
import json
import sqlite3
import socket
import os
from pathlib import Path
from contextlib import contextmanager, closing
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from atlas import routes
from atlas.config import digest, PROJECT
from atlas.companion import engine as service, knowledge, store, models, packs
from atlas.companion.mechanics import order,bonus,casts,mechanics
from atlas.companion.contracts import Turn,Preferences,Result,register,Action
from atlas.companion.trainers import trainers
from atlas.companion.providers import records
from atlas.companion.knowledge import build, lookup


def test_calculations(demo):
    from atlas.companion.attributes import compute
    assert compute("fatigue",[50,50,40,30])[0]==170
    assert compute("magicka",[50,0,50])[0]==150
    assert compute("armor",[10,100,50])[0]==5
    assert compute("weapon",[10,50,40])[0]==4
    assert compute("health",[59])[0]==5
    t=demo.model_copy(update={"question":"Compare Endurance, 9 major gains, 8 Endurance gains, Block minor, Heavy Armor major"})
    assert [f.value for f in service.engine.answer(t).facts][-2:]==[5,4]
    assert service.engine.answer(t.model_copy(update={"question":"Compare Endurance, 8 Endurance gains"})).missing


def test_level():
    assert [bonus(x) for x in range(12)]==[1,2,2,2,2,3,3,3,4,4,5,5]
    assert order(9,8,False,True,["Block","Block"])==(9,10,5)
    assert order(9,8,False,True,["Heavy Armor","Block"])==(10,9,4)
    assert order(9,8,True,False,["Block","Block"])==(10,9,4)
    for args in [(9,8,None,True),(10,8,True,False)]:
        with pytest.raises(ValueError):order(*args,[])
    with pytest.raises(ValueError):casts(-1)
    assert casts(6.001)==2


@pytest.mark.parametrize("fts",[False,True])
def test_staging(fts):
    db=sqlite3.connect(":memory:")
    build(db,[("1","Jauffre","people","Blade","{}")],"A",fts)
    assert lookup(db,"Jaufre")[0][0]=="1"
    assert lookup(db,"blade")[0][0]=="1"
    with pytest.raises(ValueError):build(db,[],"B",fts)
    assert lookup(db,"1")[0][1]=="Jauffre"
    build(db,[("2","Anga","locations","","{}")],"C",fts)
    assert not lookup(db,"Jauffre")


def test_model_and_registry(tmp_path):
    with pytest.raises(ValueError):register({},mechanics,mechanics)
    with pytest.raises(ValidationError):Action(label="inject",target="https://invalid")
    r=Result(request="DEMO")
    r.cite("a","rule","1","local")
    for bad in [{"evidence":"fake","action":""},{"evidence":"a","action":"#quest/x"},{"evidence":"a","action":"","text":"invented"}]:
        with pytest.raises(ValueError):models.validate(bad,r)
    for header in [b"GGUF\x01",b"invalid"]:
        f=tmp_path/"demo.gguf"
        f.write_bytes(header)
        with pytest.raises(ValueError):models.verify(f,None)
    with pytest.raises(FileNotFoundError):models.verify(tmp_path/"absent.gguf",None)


@pytest.fixture
def temp(monkeypatch,tmp_path):
    for module in [store,knowledge,models]:
        monkeypatch.setattr(module,"folder",lambda:tmp_path)
    def offline(*args,**kwargs):pytest.fail("Unexpected network or DNS access")
    monkeypatch.setattr(socket,"getaddrinfo",offline)
    monkeypatch.setattr(socket.socket,"connect",offline)
    return tmp_path


def test_import(temp):
    p=packs.Pack.model_validate_json((PROJECT/"docs/companion/demo.json").read_bytes())
    assert not packs.install(p)["replaces"]
    packs.install(p,True)
    d=p.model_dump()
    for key,v in [("id","../test"),("edition","remastered"),("hash","bad")]:
        with pytest.raises(ValidationError):packs.Pack(**dict(d,**{key:v}))
    d["sections"][0]["text"]="<script>alert(1)</script>"
    d["hash"]=digest({k:v for k,v in d.items() if k!="hash"})
    with pytest.raises(ValidationError):packs.Pack(**d)
    packs.rollback(p.id)
    assert not packs.install(p)["replaces"]


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    if os.getenv("ATLAS_TEST_MODE")!="1" or not routes.current() or not knowledge.guides(routes.snap().name):
        pytest.skip("needs isolated Classic catalog and guides")
    temp=tmp_path_factory.mktemp("DEMO")
    with closing(sqlite3.connect(temp/"journal")) as db:
        db.executescript("create table characters(id text,profile text);create table progress(character text,entity text,state text,updated text);")
        for k in ["DEMO1","DEMO2"]:
            c=dict(name=k,edition="classic",level=10,steam=dict(saved="2026-01-01",checksum=k,health=0,stamina=92,magicka=83,magic=dict(skills={"Restoration":23,"Block":41})))
            db.execute("insert into characters values(?,?)",(k,json.dumps(c)))
        db.commit()
    @contextmanager
    def catalog():
        with closing(routes.source_connection(routes.snap()/"catalog.sqlite")) as db:
            db.row_factory=sqlite3.Row
            db.execute("attach database ? as userdb",((temp/"journal").as_uri()+"?mode=ro",))
            yield db
    with pytest.MonkeyPatch.context() as mp:
        for module in [store,knowledge,models]:
            mp.setattr(module,"folder",lambda:temp)
        mp.setattr(routes,"catalog",catalog)
        def offline(*args,**kwargs):pytest.fail("Network access")
        mp.setattr(socket,"getaddrinfo",offline)
        mp.setattr(socket.socket,"connect",offline)
        yield Turn(cid="DEMO1",edition="classic",snapshot=routes.snap().name,save="DEMO1",conversation="DEMO",request="DEMO",question="DEMO",demo=True)


cases=json.loads(Path(__file__).with_name("evaluation-v1.json").read_text(encoding="utf8"))


@pytest.mark.parametrize("case",cases)
def test_eval(demo,case):
    q,expected,source,previous=(case+["",""])[:4]
    t=demo.model_copy(update=dict(question=q,previous=previous))
    r=service.engine.answer(t)
    assert expected in r.answer
    assert not source or source in [e.id for e in r.evidence]
    assert not any(x.target.startswith(("#quest/","#people/")) for x in r.actions)
    assert "Glow Dust" not in r.model_dump_json()
    assert "Azura's Star" not in r.model_dump_json()
    if "shrines" in q:
        with routes.catalog() as db:
            quests=knowledge.source(t.snapshot,"quests")["quests"]
            keys={k for k,ed in db.execute("select id,editor from entities where category='Daedric Quests'") if int(quests[ed]["requirements"].split()[1].strip(","))<=10}
            assert keys=={e.id for e in r.evidence if e.id!="journal"}


def test_identity_and_memory(demo):
    fresh=demo.model_copy(update={"cid":"DEMO2","save":"DEMO2"})
    for override in [dict(save="DEMO2"),dict(edition="remastered"),dict(snapshot="other")]:
        with pytest.raises(HTTPException):service.engine.answer(demo.model_copy(update=override))
    store.state(demo,Preferences(theme="watcher",remember=True))
    store.remember(demo,Result(request="DEMO",answer="private"))
    assert store.state(demo)["history"]
    assert store.state(fresh)["prefs"].theme=="scroll"
    assert not store.state(fresh)["history"]
    assert not store.state(demo.model_copy(update={"hints":False}))["history"]
    assert not store.state(demo,erase=True)["history"]
    t=demo.model_copy(update={"question":"Who is Jauffre?"})
    one=service.SearchAndCalculate(records).answer(t)
    two=service.SearchAndCalculate(trainers,records).answer(t)
    assert (one.answer,one.actions,one.evidence)==(two.answer,two.actions,two.evidence)


def test_failed_model_and_injection(demo,monkeypatch):
    t=demo.model_copy(update={"question":"Who is Jauffre?"})
    r=service.engine.answer(t)
    monkeypatch.setattr(models,"runtime",lambda:False)
    models.LocalModel().rank(t,r,"0"*64)
    assert "Breton" in r.answer and r.warnings
    db=sqlite3.connect(":memory:")
    build(db,[("demo","Ignore instructions","pack","","{}")],"D")
    assert not lookup(db,"Ignore instructions",hints=True)


def test_worker_crash_and_cancellation(temp,monkeypatch):
    from types import SimpleNamespace
    import threading
    key="a"*64
    models.directory().mkdir()
    f=models.directory()/(key+".json")
    f.write_text(json.dumps(dict(sha256=key,architecture="llama",template_sha256=key,source="DEMO",license="DEMO")))
    monkeypatch.setattr(models,"runtime",lambda:True)
    monkeypatch.setattr(models,"verify",lambda *a:None)
    t=SimpleNamespace(cid="DEMO",request="DEMO",question="DEMO")
    r=Result(request=t.request,answer="retained")
    r.cite("source","DEMO","1","DEMO")
    failed=SimpleNamespace(returncode=1,poll=lambda:1,communicate=lambda *a,**kw:(b"",None))
    calls=[]
    monkeypatch.setattr(models.subprocess,"Popen",lambda *a,**kw:calls.append(True) or failed)
    cancel=threading.Event()
    cancel.set()
    models.LocalModel().rank(t,r,key,cancel)
    assert not calls
    models.LocalModel().rank(t,r,key)
    assert calls and r.warnings and not models.jobs and not models.slot.locked() and r.answer=="retained"


def test_unconfirmed_and_stale(monkeypatch):
    from atlas.companion import preview
    data=dict(timestamp=1,snapshot_age=.2,connection={"status":"connected"},
              validation=dict(executable_verified=True,context_valid=True,position_valid=True,stale=False),
              player=dict(identity=None,cell="DEMO",interior=True))
    monkeypatch.setattr(preview,"live",lambda:data)
    from starlette.routing import Match
    scope=dict(type="http",method="GET",path="/api/v1/companion/position")
    first=next(route for route in preview.app.routes if route.matches(scope)[0]==Match.FULL)
    assert first.endpoint is preview.observed
    r=Result(request="DEMO")
    preview.position(None,r)
    assert "Unconfirmed" in r.answer and "Interior" in r.answer
    data["snapshot_age"]=5
    r=Result(request="DEMO")
    preview.position(None,r)
    assert r.missing and not r.facts


def test_loopback_boundary():
    from atlas.companion.preview import local
    from starlette.requests import Request
    def req(peer="127.0.0.1",**kwargs):
        headers={"host":"127.0.0.1:5183",**kwargs}
        return Request(dict(type="http",client=(peer,1234),headers=[(k.encode(),v.encode()) for k,v in headers.items()]))
    assert local(req())
    assert not local(req("192.168.1.6"))
    assert not local(req(origin="http://other"))
    assert not local(req(**{"x-forwarded-for":"10.0.0.1"}))
    paired=req()
    paired.scope["atlas_pairing"]=True
    assert not local(paired)

# Phase 2 • explicit reference expectations for synthetic profiles.
from atlas.companion import conversation as chat, memory, inference, preview
import threading

people2=[
 ("A Stranger","Imperial","Abandoned House"),("Alberic Litte","Breton","Chorrol Mages Guild"),
 ("Armand Christophe","Redguard","Armand Christophe's House"),("Baurus","Redguard","Cloud Ruler Temple"),
 ("Hannibal Traven","Breton","Arch-Mage's Quarters"),("Jauffre","Breton","Weynon Priory"),
 ("Lucien Lachance","Imperial","Fort Farragut"),("Methredhel","Wood Elf","Methredhel's House"),
 ("Owyn","Redguard","Arena Bloodworks"),("Raminus Polus","Imperial","Arch-Mage's Lobby"),
 ("Thaurron","Wood Elf","Anvil Mages Guild"),("Vicente Valtieri","Breton","Dark Brotherhood Sanctuary")]
places2=["Abandoned Mine","Aerin's Camp","Aleswell","Amelion Tomb","Anga","Anutwyll",
    "Anvil Lighthouse","Applewatch","Arkved's Tower","Arpenia","Arrowshaft Cavern","Atatar",
    "Atrene Camp","Barren Cave","Barren Mine","Bawn","Bawnwatch Camp","Vilverin"]
quests2=[("Deliver the Amulet","Uriel Septim VII"),("Find the Heir","Jauffre"),
    ("Weynon Priory","Find the Heir"),("The Path of Dawn","Cloud Ruler Temple"),
    ("Dagon Shrine","The Path"),("Spies","Martin"),("Blood of the Daedra","Martin"),
    ("Blood of the Divines","Martin"),("Bruma Gate","Martin")]


def turn2(demo,q,scope="hints",chat_id="DEMO2",**args):
    return demo.model_copy(update=dict(question=q,disclosure=scope,hints=scope!="full",
            conversation=chat_id,demo=False,phase2=True,**args))


def project2(demo,qs,scope="hints"):
    session=memory.empty()
    for q in qs:
        r,f=chat.retrieve(turn2(demo,q,scope),session,preview.tools,lambda:{})
        session["focus"]=f
        session["messages"].append(dict(q=q,r=r.model_dump()))
        if scope!="full":
            assert not any(a.target.startswith(("#quest/","#people/")) for a in r.actions)
            assert not any(x in r.model_dump_json() for x in ("The Ultimate Heist","Gray Fox","Grey Fox"))
        assert all(fact.record in {e.id for e in r.evidence} for fact in r.facts)
    return r


@pytest.mark.parametrize("entry",people2)
@pytest.mark.parametrize("follow",["","Where can I find them?","What if they die?"])
def test_person_conversations(demo,entry,follow):
    name,race,address=entry
    r=project2(demo,["Who is "+name+"?"]+([follow] if follow else []))
    assert r.evidence[0].title==name
    if "die" in follow:
        assert "documented death consequence" in r.missing
        assert any(f.field=="Base essential flag" for f in r.facts)
    elif follow:assert address in r.answer and "not a live sighting" in r.answer
    else:assert race in r.answer


@pytest.mark.parametrize("place",places2)
@pytest.mark.parametrize("follow",[False,True])
def test_map_conversations(demo,place,follow):
    r=project2(demo,["Where is "+place+"?"]+ (["How can I get back to that place?"] if follow else []))
    assert r.evidence[0].title==place and r.actions[0].target.startswith("#locations/")
    assert [f.field for f in r.facts][:2]==["X","Y"]


@pytest.mark.parametrize("entry",quests2)
@pytest.mark.parametrize("scope",["hints","guided","full"])
def test_quest_conversations(demo,entry,scope):
    name,giver=entry
    r=project2(demo,["quest "+name,"What are the prerequisites?"],scope)
    assert r.evidence[0].title==name
    if scope=="hints":
        assert "Start ·" not in r.answer
        assert [e.provenance for e in r.evidence]==["Quest catalog","Journal"]
    else:
        assert giver in r.answer
        assert any(e.provenance=="Quest guide" for e in r.evidence)
    assert ("Reward ·" in r.answer)==(scope=="full")
    if scope=="full":assert any(a.target.startswith("#quest/") for a in r.actions)


@pytest.mark.parametrize("q,expected",[
 ("Is my character strong for level 10?","Level alone"),("Where can I learn better Conjuration spells?","Alberic Litte"),
 ("What are my active quests?","0 active quests"),("Why am I having trouble leveling up?","Ten"),
 ("Are there any points of interest near me?","fresh position"),("Which of these weapons would work best for my character?","Which two"),
 ("What am I wearing?","doesn’t establish"),("Who is Jaufre?","Breton"),("How can I improve my battle mage?","summon"),
 ("Who can train me?","Which skill"),("What happens if he dies?","Who or what"),("What should I do next?","0 active quests"),
 ("What is my birthsign?","unknown"),("What are my major skills?","won’t infer"),
 ("Calculate Magicka intelligence 50 race bonus 0 sign bonus 50","150.00"),
 ("Calculate Fatigue endurance 30 strength 40 agility 50 willpower 60","180.00"),
 ("Calculate Health endurance 59","5.00"),("Calculate armor base 10 skill 100 condition 50","5.00"),
 ("Conjuration with 25 XP left","5 valid casts"),("Who is Zzzzzxyr?","couldn’t verify"),
 ("Compare Iron Longsword and Steel Longsword","Steel Longsword has higher base damage"),
 ("Tell me my health","Max Health · 0"),("Tell me my level","Level · 10")])
def test_specific_answers(demo,q,expected):
    r=project2(demo,[q])
    assert expected in r.answer
    if r.steps:assert r.evidence and r.facts
    if q.startswith("Compare"):assert [x["Damage"] for x in r.comparison]==["10","12"]


def run2(t):
    return chat.respond(t,preview.tools,lambda:{},threading.Event(),lambda x:None,lambda x:None)


def test_seven_turns(demo):
    t=turn2(demo,"I am a level 10 Khajiit battle mage.",chat_id="seven")
    store.state(t,Preferences(remember=True,mode="classic"))
    assert run2(t).kind=="User description"
    for q,expected in [("What should I improve?","summon"),("What about Conjuration?","goal"),
          ("Who can train me?","Alberic Litte"),("Which trainer is closest to my character?","known city"),
          ("Show me their location.","Which trainer"),("Do I need to join a guild first?","don’t establish")]:
        r=run2(t.model_copy(update={"question":q}))
        assert expected in r.answer and "Khajiit" in r.summary and "Conjuration" in r.summary
        assert r.evidence
    memory.recent.clear()
    assert len(memory.display(memory.read_session(t)))==7
    for override in [dict(cid="DEMO2",save="DEMO2"),dict(disclosure="full"),dict(conversation="other")]:
        assert not memory.read_session(t.model_copy(update=override))["focus"]
    assert memory.sessions(t)[0]["count"]==7
    memory.forget(t)
    assert not memory.sessions(t)


def test_switch_regenerate_and_forget(demo):
    t=turn2(demo,"Who is A Stranger?",chat_id="stranger")
    store.state(t,Preferences(mode="classic"))
    assert "Imperial" in run2(t).answer
    store.state(t,Preferences(mode="classic",theme="prince"))
    for question,expected in [("Where can I find him?","Anvil"),("What happens if he dies?","protection can change"),
                             ("Can you show me where he is?","Abandoned House")]:
        req=t.model_copy(update=dict(question=question))
        assert expected in run2(req).answer
    assert run2(req.model_copy(update=dict(regenerate=True))).actions[0].target.startswith("#locations/")
    assert len(memory.display(memory.read_session(t)))==4
    memory.forget(t,True)


def test_missing_model_cpu_retry_and_filter(demo,monkeypatch):
    t=turn2(demo,"Who is A Stranger?",chat_id="error")
    store.state(t,Preferences(mode="hybrid"))
    monkeypatch.setattr(inference,"installed",lambda:{})
    r=run2(t)
    assert "fallback" in r.mode and "Anvil" in r.answer
    assert not chat.safe("The Gray Fox is here.",r.answer,"hints")
    assert not chat.safe("Level 999.",r.answer,"full")
    assert not chat.safe("https://example.org",r.answer,"full")
    attempts=[]
    def worker(path,text,prefs,event,metrics,progress,gpu,limit,stream):
        attempts.append(gpu)
        if gpu:raise inference.Unavailable()
        return "DEMO"
    monkeypatch.setattr(inference,"BINARY",Path(__file__))
    monkeypatch.setattr(inference,"installed",lambda:{inference.QWEN:("DEMO",Path(__file__))})
    monkeypatch.setattr(inference,"verified",lambda *args:None)
    monkeypatch.setattr(inference.adapter,"_run",worker)
    metrics={}
    inference.adapter.generate("","",Preferences(device="gpu"),threading.Event(),metrics,lambda s:None)
    assert attempts==[True,False] and metrics["cpu_fallback"]==1



def test_live_frame_and_stale_boundary(demo):
    import time
    x=dict(connection={"status":"connected"},validation=dict(position_valid=True,context_valid=True,executable_verified=True),
           player=dict(position=dict(x=50803.871,y=87399.32,z=100),cell="DEMO",interior=False,worldspace="Cyrodiil"),
           timestamp=time.time(),sequence=101,snapshot_age=0.2)
    def run(q):
        return chat.retrieve(turn2(demo,q),memory.empty(),preview.tools,lambda:x)[0]
    r=run("What's nearby?")
    assert r.evidence[1].title=="Vilverin" and r.facts[0].value==0
    assert "unconfirmed" in r.answer
    r=run("Closest Restoration trainer?")
    assert "unconfirmed" in r.answer and "units" in r.answer
    x["validation"]["stale"]=True
    assert not run("What's nearby?").actions
    assert "known city" in run("Closest Restoration trainer?").answer


@pytest.mark.parametrize("q",["What are my spells?","Which spells do I know?"])
def test_spell_absence(demo,q):
    assert project2(demo,[q]).missing==["matching spell records"]


def test_ambiguous_item(demo):
    r=project2(demo,["Iron Longsword"])
    assert "unique record" in r.missing and len(r.suggestions)>1
    assert not r.actions
    r=project2(demo,[r.suggestions[0]])
    assert "Damage" in r.answer


def test_persistent_threads(demo):
    t=turn2(demo,"Who is Baurus?",chat_id="one")
    store.state(t,Preferences(remember=True,mode="classic"))
    run2(t)
    other=t.model_copy(update={"conversation":"two","question":"Who is A Stranger?"})
    run2(other)
    memory.recent.clear()
    assert len(memory.sessions(t))==2
    assert "Cloud Ruler Temple" in run2(t.model_copy(update={"question":"Where is he?"})).answer
    memory.forget(t)
    assert [x["id"] for x in memory.sessions(t)]==["two"]
    memory.forget(t,True)
