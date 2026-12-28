"""Run with PYTHONPATH=backend from the DEV checkout. Temporary companion data only."""
import sys
import os
import tempfile
from pathlib import Path

attempts=[]
def deny(event,args):
    if event=="socket.connect" and args[1][0] in ("127.0.0.1","::1"):return
    if event in {"socket.getaddrinfo","socket.gethostbyname","socket.gethostbyaddr","socket.connect","socket.sendto"}:
        attempts.append(event)
        raise PermissionError("Networking disabled for this test")
sys.addaudithook(deny)

from atlas.companion import preview,knowledge,store,models
from atlas import routes
from fastapi.testclient import TestClient
from time import perf_counter
from statistics import median
import json

with tempfile.TemporaryDirectory(dir=store.folder(),prefix="DEMO-") as tmp:
    for mod in (knowledge,store,models):
        mod.folder=lambda:Path(tmp)
    from demo_preview import configure
    configure(Path(tmp))
    c=routes.characters()[0]
    assert c["id"]=="DEMO1"
    req=dict(cid=c["id"],edition=c["edition"],save=(c.get("steam") or {}).get("checksum",""),
             snapshot=routes.snap().name,request="DEMO",conversation="DEMO")
    root="/api/v1/companion/"
    for run in range(2):
        with TestClient(preview.app,client=("127.0.0.1",50000),base_url=preview.origin) as client:
            assert client.get("/").status_code==200
            headers={"origin":preview.origin,"x-atlas-token":client.get("/api/v1/health").json()["token"]}
            def post(path,data):
                resp=client.post(root+path,json=data,headers=headers)
                assert resp.status_code==200,(path,resp.status_code)
                return resp.json()
            assert client.post(root+"ask",json={},headers={**headers,"origin":"http://other"}).status_code==403
            assert client.post(root+"ask",json={},headers={**headers,"x-forwarded-for":"192.168.1.2"}).status_code==403
            assert client.post(root+"ask",json={}).status_code==403
            assert client.post("/api/v1/characters",json={},headers=headers).status_code==403
            data=post("state",dict(context=req))
            if run:assert data["prefs"]["theme"]=="watcher"
            prefs=data["prefs"]
            replies=[]
            for name in ["scroll","prince","watcher"]:
                post("state",dict(context=req,prefs=dict(prefs,theme=name,remember=True)))
                result=post("ask",dict(req,question="Can I raise Endurance without leveling?",demo=True))
                replies.append([result["answer"],result["actions"],result["evidence"],[f["value"] for f in result["facts"]]])
            assert replies[0]==replies[1]==replies[2]
            result=post("ask",dict(req,question="Show the math",demo=True,previous=result["topic"]))
            assert result["steps"] and "+5" in result["answer"]
            times=[]
            for i in range(12):
                start=perf_counter()
                answer=post("ask",dict(req,question="Who is Jauffre?"))
                times.append(round((perf_counter()-start)*1000,1))
                assert "Breton" in answer["answer"]
            assert len(post("state",dict(context=req))["history"])==12
            post("state",dict(context=req,prefs=dict(prefs,theme="watcher",remember=True,mode="classic")))
            for q in ("Who is A Stranger?","Where can I find him?"):
                stream=client.post(root+"chat",json=dict(req,question=q,disclosure="hints"),headers=headers)
                packets=[json.loads(line) for line in stream.text.splitlines()]
                assert packets[0]["status"]=="Checking Atlas"
                answer=packets[-1]["result"]
                assert "Anvil" in answer["answer"] and answer["evidence"][0]["title"]=="A Stranger"
                assert "Gray Fox" not in stream.text
            assert len(post("session",req))==2
            assert post("sessions",req)[0]["count"]==2
            post("delete",req)
            assert not post("sessions",req)
            if "ATLAS_PHASE3" in os.environ:
                assert bool(data.get("phase3")) == (os.environ["ATLAS_PHASE3"] == "1")
            print("Phase 3",bool(data.get("phase3")))
            if data.get("phase3"):
                for q,expected in [("Why is Azura ignoring me?","Glow Dust"),("Can I buy it instead?","Ogier")]:
                    packet=client.post(root+"chat",json=dict(req,request=q,question=q,phase3=True,disclosure="full",hints=False),headers=headers)
                    events=[json.loads(line) for line in packet.text.splitlines()]
                    result=events[-1]["result"]
                    assert expected in result["answer"] and result["engine"]=="0.3.0-pre"
                    assert "".join(x.get("delta","") for x in events)==result["answer"]
                ctx=dict(req,request=q,phase3=True,disclosure="full",hints=False)
                report=dict(context=ctx,issue="unclear",correction="DEMO note",consent=False)
                assert client.post(root+"report",json=report,headers=headers).status_code==422
                assert not post("feedback",ctx)
                rid=post("report",dict(report,consent=True))
                items=post("feedback",ctx)
                assert len(items)==1 and items[0]["id"]==rid and items[0]["proposed"]=="DEMO note"
                assert not post("feedback",dict(ctx,disclosure="hints",hints=True))
                assert client.post(root+"withdraw/"+rid,json=ctx,headers=headers).status_code==409
                post("withdraw/"+rid+"?confirm=true",ctx)
                assert not post("feedback",ctx)
                post("delete",ctx)
            post("clear",req)
            assert not post("state",dict(context=req))["history"]
            print("DEMO",run+1,"first / median ms",times[0],median(times))
    print("DNS or outbound attempts",len(attempts))
    assert not attempts
