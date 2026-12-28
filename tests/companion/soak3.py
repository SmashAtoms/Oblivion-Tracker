"""30-minute DEMO scope soak. No real profile writes or running the game."""
from demo_preview import configure
from atlas.companion import checked,store,preview,models,memory
from atlas.companion.contracts import Turn,Preferences
from atlas import routes
from tempfile import TemporaryDirectory
from pathlib import Path
import sys,time,threading,json
start=time.monotonic()
minutes=int(sys.argv[1]) if len(sys.argv)>1 else 30
with TemporaryDirectory() as d:
    weights=models.directory()
    configure(Path(d))
    models.directory=lambda:weights
    t=Turn(cid="DEMO1",edition="classic",save="",snapshot=routes.snap().name,conversation="soak",request="DEMO",question="start",phase3=True,disclosure="full",hints=False)
    n=0
    while time.monotonic()-start < 60*minutes:
        q=["Why is Azura ignoring me?","I am level 2 and have the dust.","Can I buy it instead?","Show me where that is.","Ogier Georick","Back to Azura. What do I get?"][n%6]
        t=t.model_copy(update=dict(question=q,request=str(n)))
        store.state(t,Preferences(mode="hybrid" if n%12==0 else "classic",remember=True))
        r=checked.respond(t,preview.tools,lambda:{},threading.Event(),lambda s:None,lambda s:None)
        expected=["Glow Dust","6 am","Ogier","Which","Main Ingredient","Star"][n%6]
        x=preview.live()
        print(json.dumps(dict(n=n,ok=expected.lower() in r.answer.lower(),elapsed=time.monotonic()-start,mode=r.mode,metrics=r.metrics,turns=len(memory.display(memory.read_session(t))),age=x.get("snapshot_age"))),flush=True)
        n+=1
        time.sleep(min(12,max(0,start+60*minutes-time.monotonic())))
    print(json.dumps(dict(end=time.monotonic()-start,n=n)))
