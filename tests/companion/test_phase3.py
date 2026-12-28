"""Phase 3 DEMO tests. Projection assertions use the installed local sidecar."""
import json,threading,sqlite3,os
from pathlib import Path
from types import SimpleNamespace
from contextlib import closing
from tempfile import TemporaryDirectory
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from atlas import routes
from atlas.companion import checked,journey,preview,store,memory,feedback,inference,knowledge,graph3
from atlas.companion.contracts import Turn,Preferences,Context
from atlas.companion.graph3 import graph,walk,truth,DISC,canonical
from atlas import progress

@pytest.fixture
def demo3(tmp_path,monkeypatch):
    if os.getenv("ATLAS_TEST_MODE")!="1" or not graph3.HOME.joinpath("current.json").exists():pytest.skip("requires local Phase 3 sidecar")
    for module in (store,knowledge):monkeypatch.setattr(module,"folder",lambda:tmp_path)
    for mod in (progress,routes):monkeypatch.setattr(mod,"path",lambda:tmp_path/"journal")
    progress.init()
    with progress.connection(True) as db:
        for n in ("DEMO-01","DEMO-02"):
            db.execute("insert into characters values(?,?,?,?)",(n,json.dumps(dict(edition="classic",name=n,level=1)),"DEMO","DEMO"))
    t=Turn(cid="DEMO-01",snapshot=routes.snap().name,edition="classic",conversation=tmp_path.name,save="",request="DEMO",
           question="Why is Azura ignoring me?",phase2=True,phase3=True,hints=False,disclosure="full")
    store.state(t,Preferences(mode="classic"))
    yield t
    memory.recent.clear()

class Instant(threading.Event):
    def wait(self,*args):return self.is_set()


def respond(t,emit=lambda s:None,event=None):
    return checked.respond(t,preview.tools,lambda:{},event or Instant(),lambda _:None,emit)


def run(t,*qs):
    for n,q in enumerate(qs):
        r=respond(t.model_copy(update=dict(question=q,request=t.request+str(n))))
    return r


def test_conditions_and_graph(demo3):
    assert [truth("Mercantile >= 50",x) for x in [{},{"Mercantile":49},{"Mercantile":50}]]==[None,False,True]
    with graph(demo3.snapshot) as db:
        edge=lambda name,k:db.execute("select id from nodes where title=? and kind=?",(name,k)).fetchone()[0]
        for name,k,rels,target in [
          ("Azura","quests",["requires","sold_by"],"Ogier Georick"),
          ("Azura","quests",["destination","reward"],"Azura's Star"),
          ("Independent Thievery","quests",["fence","report"],"Armand Christophe"),
          ("Fingers of the Mountain","quests",["recipient"],"Teekeeus"),
          ("Frostcrag Spire","quests",["destination"],"Frostcrag Spire"),
          ("Alberic Litte","people",["referral","demonstrate"],"Summon Faded Wraith"),
          ("Vilverin","locations",["contains","objective"],"The Collector")]:
            found=[c[-1]['dst'] for c,status in walk(db,edge(name,k),rels,2,dict(level=2,tower=1,fenced=50,rank=70),2) if status]
            assert target in [db.execute("select title from nodes where id=?",(key,)).fetchone()[0] for key in found]
        assert not list(walk(db,edge("Frostcrag Spire","quests"),["destination"],2,{"tower":0}))
        assert not list(walk(db,edge("Azura","quests"),["reward","requires"],0,{"level":2}))
        assert not list(walk(db,edge("Azura","quests"),["requires"],2,{"level":1}))
        assert not list(walk(db,edge("A Stranger","people"),["requires_alive"],2,{}))


@pytest.mark.parametrize("question,expected",[
 ("I'm level 1","one level"),("I have vampire dust","won’t work"),("I don't have the dust","still need"),
 ("Why is stage 10 missing?","Patches"),("It's midday","outside"),("I have Glow Dust","reported Glow Dust")])
def test_azura_details(demo3,question,expected):
    result=run(demo3,demo3.question,question)
    assert expected in result.answer
    assert "inventory unknown" in result.cards[0].detail.lower()


def test_negation_and_quotes():
    assert canonical('not "Vilvarin" or conj')=='not "Vilvarin" or Conjuration'
    assert canonical("Frostcraig Spire")=="Frostcrag Spire"
    assert canonical("classic:oblivion.esm:ABC123")=="classic:oblivion.esm:ABC123"


@pytest.mark.parametrize("raw",[
 '{"intent":"answer","facts":[0],"cards":[],"actions":[99]}',
 '{"intent":"answer","facts":[0],"cards":[-1],"actions":[]}',
 '{"intent":"answer","facts":[true],"cards":[],"actions":[]}',
 '{"intent":"answer","facts":[0],"cards":[],"actions":[],"url":"#quest/x"}',
 '{"intent":"answer","facts":[0],"cards":[],"actions":[0,0]}',
 'No need for an offering at level 1'])
def test_rejected_plan_keeps_links(demo3,monkeypatch,raw):
    store.state(demo3,Preferences(mode="hybrid"))
    monkeypatch.setattr(inference.adapter,"generate",lambda *a,**k:raw)
    stream=[]
    r=respond(demo3,stream.append)
    assert "checked fallback" in r.mode and "Glow Dust" in r.answer and len(stream)>8
    assert "".join(stream).strip()==r.answer and raw not in "".join(stream)
    assert checked.destination(demo3,0).startswith("#items/")
    with pytest.raises(HTTPException):checked.destination(demo3,100)
    for override in [dict(cid="DEMO-02"),dict(disclosure="hints"),dict(conversation="other"),dict(request="absent")]:
        with pytest.raises(HTTPException):checked.destination(demo3.model_copy(update=override),0)


@pytest.mark.parametrize("field",["quantity","condition","slot","disclosure","subject","polarity","action"])
def test_semantic_seal(demo3,field):
    r=respond(demo3)
    _,seal=checked.slots(demo3,r)
    if field=="quantity":r.facts[0].value=200
    if field=="condition":r.answer+=" No conditions."
    if field=="slot":r.cards[0].kind="creature"
    if field=="subject":r.cards[0].subject="other"
    if field=="disclosure":demo3=demo3.model_copy(update={"disclosure":"guided"})
    if field=="polarity":r.answer="Do not "+r.answer
    if field=="action":r.actions[0].target="#character"
    with pytest.raises(ValueError):checked.accept('{"intent":"answer","facts":[0],"actions":[],"cards":[]}',demo3,r,seal)


def test_missing_and_canceled(demo3,monkeypatch):
    store.state(demo3,Preferences(mode="hybrid"))
    monkeypatch.setattr(inference,"installed",lambda:{})
    r=respond(demo3)
    assert "unavailable" in r.diagnostic and r.actions
    t=demo3.model_copy(update={"question":"Can I buy it instead?","request":"two"})
    event=Instant()
    with pytest.raises(inference.Stopped):respond(t,lambda _:event.set(),event)
    assert len(memory.read_session(t)["messages"])==1


def test_regeneration_scope_and_deletion(demo3):
    store.state(demo3,Preferences(mode="classic",remember=True))
    r=run(demo3,demo3.question,"What do I get?")
    assert "Star" in r.answer
    hints=demo3.model_copy(update={"disclosure":"hints","hints":True})
    assert memory.sessions(hints)==[]
    for q in ["Back to Azura. What do I get?","journal:classic:oblivion.esm:0146A2","classic:oblivion.esm:000193"]:
        t=hints.model_copy(update=dict(question=q))
        run(t,q)
        r=respond(t.model_copy(update={"regenerate":True}))
        assert "Star" not in r.model_dump_json() and "Mine" not in r.model_dump_json()
        assert all(not a.target.startswith("#quest/") for a in r.actions)
    assert len(memory.display(memory.read_session(hints)))==3
    memory.forget(hints)
    assert not memory.sessions(hints) and memory.sessions(demo3)


def test_feedback(demo3):
    respond(demo3)
    ctx=Context.model_validate({k:getattr(demo3,k) for k in Context.model_fields})
    report=dict(context=ctx,issue="unclear",correction="Check the dawn wording.")
    with pytest.raises(ValidationError):feedback.Report(**report,consent=False)
    i=feedback.submit(feedback.Report(**report,consent=True))
    rows=feedback.records(ctx)
    assert rows[0]["id"]==i and rows[0]["status"]=="pending review"
    assert demo3.question not in json.dumps(rows) and demo3.cid not in json.dumps(rows)
    assert feedback.records(ctx.model_copy(update={"cid":"DEMO-02"}))==[]
    assert feedback.records(ctx.model_copy(update={"disclosure":"hints"}))==[]
    with pytest.raises(HTTPException):feedback.withdraw(ctx,i)
    feedback.withdraw(ctx,i,True)
    assert not feedback.records(ctx)


@pytest.mark.parametrize("rank,can",[(39,True),(40,True),(69,True),(70,False),(75,False)])
def test_trainer_boundary(demo3,rank,can):
    assert ("can train you" in run(demo3,f"Can Alberic help at {rank}?").answer)==can


def test_ambiguous_service_and_slots(demo3):
    r=run(demo3,"What about summoning magic?","Who teaches it?")
    assert all(x in r.answer for x in ("merchant","trainer","altar"))
    r=run(demo3,"Where is Frostcraig Spire?")
    assert "quest" in r.answer and "marker" in r.answer and not r.actions
    r=run(demo3,"Show Frostcrag entrance")
    assert r.actions[0].target.startswith("#locations/place")
    assert "frostcrag" in memory.read_session(demo3)["focus"]["location"]


def test_shivering_isles_disabled(demo3):
    with graph(demo3.snapshot) as db:
        d=journey.Desk(demo3.model_copy(update={"question":"Stage 10 missing?"}),memory.empty(),db)
        d.plugins=[]
        assert "Shivering Isles" not in d.azura()[0].answer
        d.q="frostcrag spire"
        from atlas.companion import topics3
        assert "unavailable" in topics3.branches(d)[0].answer


@pytest.mark.parametrize("question,expected,route", [
    ("Jaufre","Jauffre","#people/"),
    ("Who works at The Main Ingredient?","Ogier Georick","#locations/"),
    ("Who starts The Unfortunate Shopkeeper?","Azzan","#quest/"),
])
def test_corrected_turns(demo3,question,expected,route):
    r=run(demo3,question)
    assert expected in r.answer and r.evidence
    assert any(a.target.startswith(route) for a in r.actions)
    if "works" in question:
        assert "can’t confirm" in r.answer


@pytest.mark.parametrize("question,required", [
    ("Frostcraig", ("quest","marker","entrance")),
    ("Who teaches it?", ("skill","spell")),
    ("Steel or iron?", ("Arena","light steel")),
    ("Take me to the cave", ("Cave"," or ")),
    ("Show me where he is", ("name","place")),
    ("Which trainer is closest?", ("skill",)),
])
def test_ambiguous_no_destination(demo3,question,required):
    r=run(demo3,question)
    assert "?" in r.answer and all(word in r.answer for word in required)
    assert not r.actions


def test_followup_indexes_and_bounds(demo3,monkeypatch):
    t=demo3.model_copy(update=dict(hints=True,disclosure="hints"))
    run(t,"Who is A Stranger?")
    store.state(t,Preferences(mode="hybrid"))
    def select(system,prompt,*args,**kwargs):
        options=json.loads(prompt)
        assert options["cards"]=={"0":"A Stranger"}
        assert options["actions"]=={"0":"Show on map"}
        return '{"intent":"answer","facts":[0],"cards":[1],"actions":[0]}'
    monkeypatch.setattr(inference.adapter,"generate",select)
    r=respond(t.model_copy(update=dict(question="Where can I find him?",request="follow")))
    assert "checked fallback" in r.mode
    assert "Abandoned House" in r.answer and r.actions[0].target.startswith("#locations/")
