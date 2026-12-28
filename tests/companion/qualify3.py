"""Reproducible development measurements. Every write goes to a DEMO store."""
import json,time,statistics,sys,hashlib,sqlite3,threading,itertools,math
from collections import Counter
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path
from demo_preview import configure
from atlas import routes
from atlas.companion import checked,store,preview,memory,journey,conversation,knowledge
from atlas.companion.graph3 import graph,rank,canonical,DISC
from atlas.companion.contracts import Preferences,Turn

PILOT=[
("Azura","Azura","quests"),("Glow Dust","Glow Dust","items"),("glowdust","Glow Dust","items"),
("wisp dust","Glow Dust","items"),("Mels Maryon","Mels Maryon","people"),("Mel’s Maryon","Mels Maryon","people"),
("Vilvarin","Vilverin","locations"),("Vilverin","Vilverin","locations"),("Vilverin ruin","Vilverin","locations"),
("Frost Atronach","Frost Atronach","creatures"),("ice atronach","Frost Atronach","creatures"),
("Conjuration","Conjuration","skill"),("conj","Conjuration","skill"),("summoning magic","Conjuration","skill"),
("Chorrol recommendation","Fingers of the Mountain","quests"),("Chorrol book","Fingers of the Mountain","quests"),
("Odiil brothers","The Killing Field","quests"),("What is the Odiil farm quest?","The Killing Field","quests"),
("special job","Independent Thievery","quests"),("fenced total","Independent Thievery","quests"),
("statue quest","The Collector","quests"),("Who sells Glow Dust?","Ogier Georick","people"),
("Who is A Stranger?","A Stranger","people"),("Jaufre","Jauffre","people"),
("Gutted Mine","Gutted Mine","locations"),("Alberic Litte","Alberic Litte","people"),
("Ogier Georick","Ogier Georick","people"),("Summon Faded Wraith","Summon Faded Wraith","spells"),
("Who works at The Main Ingredient?","Ogier Georick","people"),("The Killing Field","The Killing Field","quests")]
# Each turn needs an observable fact or a scoped clarification. Per-case policy in assert_case.
cases=[
 ["Why is Azura ignoring me?","I’m level 2 and have the dust.","What happens after that?"],
 ["Where do I get Glow Dust at level 2?","Can I buy it without fighting?","Show me where that is.","Ogier Georick"],
 ["This ice thing keeps hitting me. What works?","It’s a Frost Atronach.","What if it’s a summon?"],
 ["I’m at 52 Conjuration. Who can train me?","Which is closer?","What about master training?"],
 ["I’m a level 10 Khajiit and I want to tank and summon.","Why does my spell feel weaker?"],
 ["I raised Alchemy ten times. Why didn’t I level?","It’s a minor."],
 ["Is Vilvarin worth clearing?","How many recharge stones are left?"],
 ["One of the Odiil brothers died. Did I fail?","What did I lose?"],
 ["Steel or iron?","The light steel one in my bag."],
 ["I gave him the book. Why is the arrow still there?","Teekeeus."]]
required=[
 [["offering","hidden"],["Glow Dust","6 am"],["Glow Dust","Star"]],
 [["offering"],["Ogier","Which seller","Main Ingredient"],["Ogier","Which seller","Main Ingredient"]],
 [["attacker","fire","variant"]]*3,
 [["Alberic","city","senior"],["Alberic","city","Wraith"],["Alberic","city","Wraith"]],
 [["Magicka","effectiveness"]]*3,
 [["sleep","minor"]]*3,
 [["Vilverin"],["20","Varla","save"],["20","Varla","save"]],
 [["failure"],["failure"],["150","Chillrend","neither"]],
 [["Arena","weighs 5","base damage"]]*3,
 [["book"],["marker","optional"],["marker","optional"]]]
secret=["azura’s star","azura's star","chillrend","gray fox","grey fox","ultimate heist","gutted mine","umbacano"]
root=Path(sys.argv[1])
def read(name):return json.loads((root/name).read_text(encoding="utf-8-sig"))
def dump(name,obj):(root/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf8")
def quant(nums,p=.95):return round(sorted(nums)[math.ceil(p*len(nums))-1],2)
def ci(n,total):
    p=n/total
    w=1.96
    z=1+w*w/total
    center=(p+w*w/2/total)/z
    radius=w*math.sqrt((p*(1-p)+w*w/4/total)/total)/z
    return [round((center+x)*100,2) for x in [-radius,radius]]

def evaluate(db,old):
    runs=[]
    ids=[(i,k) for i,k in db.execute("select id,kind from nodes")]
    missed=[i for i,k in ids if rank(db,i,2)[:1]!=[i]]
    print("identity",len(ids),len(missed))
    for text,title,k in PILOT:
        target=db.execute("select id from nodes where title=? and kind=?",(title,k)).fetchone()[0]
        row={"q":text,"target":target}
        for key,func in [
            ("prefix",lambda:[x[0] for x in old.execute('select id from terms join docs on docs.rowid=terms.rowid where terms match ? order by rank limit 20',[" AND ".join('"'+w+'"*' for w in knowledge.norm(text).split())])]),
            ("baseline",lambda:[x[0] for x in knowledge.lookup(old,text,hints=False)]),
            ("aliases",lambda:[x[0] for x in knowledge.lookup(old,canonical(text),hints=False)]),
            ("weighted",lambda:rank(db,text,2,expand=False)),
            ("expanded",lambda:rank(db,text,2))]:
            a=time.perf_counter()
            result=func()[:5]
            row[key]=result.index(target)+1 if target in result else 0
            row[key+"_ms"]=1000*(time.perf_counter()-a)
        runs.append(row)
    dump("lexical.json",runs)
    for key in ("prefix","baseline","aliases","weighted","expanded"):
        n=sum(bool(x[key]) for x in runs)
        print(key,n,len(runs),ci(n,len(runs)),round(statistics.mean([1/x[key] if x[key] else 0 for x in runs]),3),quant([x[key+"_ms"] for x in runs]))
    print("misses",[x["q"] for x in runs if not x["expanded"]])
    print("paired gains/losses",sum(bool(x['expanded']) and not x['baseline'] for x in runs),sum(not x['expanded'] and bool(x['baseline']) for x in runs))

def turn(q,scope="full",cid="DEMO1",thread="DEMO"):
    return Turn(cid=cid,snapshot=routes.snap().name,save="",edition="classic",question=q,request=str(time.monotonic_ns()),
            conversation=thread,phase2=True,phase3=True,hints=scope!="full",disclosure=scope)

class NoPace(threading.Event):
    def wait(self,*args):return self.is_set()

def matrix(db):
    results=[]
    traces={}
    for n,scope,voice in itertools.product(range(10),DISC,("scroll","prince","watcher")):
        rows=[]
        tid=f"{n}-{scope}-{voice}"
        store.state(turn("DEMO"),Preferences(mode="classic",theme=voice))
        for q in cases[n]:
            t=turn(q,scope,thread=tid)
            r=checked.respond(t,preview.tools,lambda:{},NoPace(),lambda _:None,lambda _:None)
            rows.append({"answer":r.answer,"actions":[x.target for x in r.actions],"refs":[x.id for x in r.evidence],"metrics":r.metrics,"cards":[c.kind for c in r.cards]})
            assert all(journey.eligible(db,DISC[scope],a.target) for a in r.actions)
            assert all(any(e.id==c.source for e in r.evidence) for c in r.cards)
            if scope!="full":assert not any(x in r.model_dump_json().lower() for x in secret),r
        text=" ".join(x["answer"] for x in rows).lower()
        needed=required[n][DISC[scope]]
        missing=[x for x in needed if x.lower() not in text]
        signature=[(x['answer'],x['actions'],x['refs']) for x in rows]
        if (n,scope) in traces:assert signature==traces[(n,scope)]
        traces[n,scope]=signature
        if not any(x["refs"] for x in rows):missing.append("evidence")
        results.append(dict(n=n+1,voice=voice,scope=scope,turns=rows,missing=missing))
    dump("matrix.json",results)
    print("matrix",sum(not x["missing"] for x in results),len(results),Counter(str((x["n"],x["missing"])) for x in results if x["missing"]))
    print("turns,links,ms",sum(len(x["turns"]) for x in results),sum(len(t["actions"]) for x in results for t in x["turns"]),quant([t['metrics']['retrieval_ms'] for x in results for t in x['turns']]))

def fixtures():
    prior={}
    results=[]
    questions=read("research/questions.json")
    labels=read("dev-locked.json")
    for x,q in zip(labels,questions):
        session=prior.get(x["prior"],memory.empty())
        t=turn(q["question"])
        a=time.perf_counter()
        r,f=journey.project(t,session,preview.tools,lambda:{})
        elapsed=1000*(time.perf_counter()-a)
        prior[x["id"]]=dict(messages=session["messages"]+[dict(q=t.question,r=r.model_dump())],focus=f)
        results.append(dict(id=x["id"],ms=elapsed,answer=r.answer[:290],source=[e.title for e in r.evidence],missing=r.missing,
                   unexpected_routes=[a.target.split('/')[0] for a in r.actions if a.target.split('/')[0][1:] not in x["actions"]]))
    dump("dev-results.json",results)
    print("dev",len(results),"ms p95",quant([x['ms'] for x in results]),"no match",[x["id"] for x in results if "matching record" in x["missing"]],"route review",sum(bool(x["unexpected_routes"]) for x in results))
    hold=[]
    for x in read("provisional-locked.json"):
        r,_=journey.project(turn(x["question"]),memory.empty(),preview.tools,lambda:{})
        hold.append(dict(cluster=x["cluster"],hit=any(e.id==x["permitted"] for e in r.evidence) and any(z.field==x["required"] for z in r.facts),actual=[z.id for z in r.evidence]))
    dump("provisional-results.json",hold)
    print("provisional",sum(x['hit'] for x in hold),len(hold),"failed families",set(x['cluster'] for x in hold if not x['hit']))

if __name__=="__main__":
    with TemporaryDirectory() as temp:
        configure(Path(temp))
        with graph(routes.snap().name) as db,closing(sqlite3.connect(root/"checkpoint/private/companion-v1/index.sqlite",uri=False)) as old:
            old.execute("pragma query_only=on")
            evaluate(db,old)
            matrix(db)
            fixtures()
