"""Standalone loopback test host. Use the running DEV snapshot producer."""
import json
import http.client
import os
import asyncio
from fastapi.responses import StreamingResponse
from . import memory, inference, conversation, checked, feedback
phase2=os.getenv("ATLAS_CONVERSATION","1")!="0"
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from .. import api
from ..config import PROJECT,root
from ..telemetry_service import disconnected_snapshot
from .contracts import Context, Preferences, Turn, Result
from .store import key, folder, state, remember, resolve, store, settings
from .engine import engine
from .packs import Pack,install,rollback
from .models import LocalModel,available,jobs
from .knowledge import lock,build,documents,fingerprint
import sqlite3
from contextlib import closing
import threading

origin="http://127.0.0.1:5183"
assets=PROJECT/".local/ai-dist"
app=FastAPI(docs_url=None,redoc_url=None)
app.add_middleware(api.SelectiveGZipMiddleware)
app.middleware("http")(api.guard)



def local(req):
    return (req.client and req.client.host=="127.0.0.1"
            and req.headers.get("host")=="127.0.0.1:5183"
            and req.headers.get("origin",origin)==origin
            and not any(h in req.headers for h in ("forwarded","x-forwarded-for","x-real-ip"))
            and "atlas_pairing" not in req.scope)


transport=threading.local()


def live():
    # Reuse one loopback connection per calling thread. The DEV process owns capture.
    if not hasattr(transport,"conn"):
        transport.conn=http.client.HTTPConnection("127.0.0.1",8767,timeout=.6)
    conn=transport.conn
    try:
        conn.request("GET","/api/v1/oate/position")
        response=conn.getresponse()
        if response.status==200:
            return json.loads(response.read(65536))
    except (ValueError,OSError,http.client.HTTPException):
        pass
    conn.close()
    return disconnected_snapshot()


from functools import lru_cache
from .. import routes


@lru_cache(maxsize=128)
def cell_name(snapshot,cell):
    # Match the exact winning Classic CELL form. Interior coordinates never
    # identify a map marker or a city by themselves.
    try:
        with closing(routes.source_connection(snapshot/"raw.sqlite")) as db:
            row=db.execute("SELECT fields FROM raw JOIN winners USING(id) JOIN detail USING(id) "
                           "WHERE sig='CELL' AND form=?",(cell,)).fetchone()
            if row:
                raw=dict(json.loads(row[0])).get("FULL","")
                return bytes.fromhex(raw).split(bytes(1))[0].decode("cp1252").strip()[:100]
    except (sqlite3.Error,OSError,ValueError,TypeError):
        pass
    return ""


@app.get("/api/v1/companion/position")
def observed():
    data=live()
    player=data.get("player") or {}
    if player.get("cell") and data.get("validation",{}).get("context_valid") and not data["validation"].get("stale"):
        snapshot=routes.current()
        if snapshot:
            data["cell_name"]=cell_name(snapshot,player["cell"])
    return data


def position(s,r):
    data=observed()
    v=data.get("validation",{})
    p=data.get("player",{})
    stamp=data.get("timestamp")
    if not (stamp and data.get("connection",{}).get("status")=="connected" and
            v.get("executable_verified") and v.get("context_valid") and v.get("position_valid")
            and not v.get("stale") and p.get("cell") and (data.get("snapshot_age") or 0)<=1):
        r.answer="There’s no fresh position in the local feed. I can look up a named starting place."
        r.missing=["fresh position"]
        return
    r.cite("live","Shared position feed",str(data.get("sequence")),"Live","Identity unconfirmed")
    label=data.get("cell_name") or (p.get("worldspace") if not p.get("interior") else None) or str(p["cell"])
    r.answer="Unconfirmed position · "+label+". This feed has no verified link to the selected character."
    if p.get("interior"):r.answer+=" Interior coordinates cannot be compared to exterior markers."
    r.fact("Cell",str(p["cell"]),timestamp=str(stamp))
    if data.get("cell_name"):
        r.cite(str(p["cell"]),label,s.snapshot,"Classic catalog","CELL name")
        r.fact("Place",label)


from .contracts import Provider
from .engine import SearchAndCalculate
tools=SearchAndCalculate(Provider("position","Shared position",lambda q:q in ("where am i","my location","live position","my position"),position),*engine.registry.values())


@app.middleware("http")
async def preview(request: Request, call_next):
    path=request.url.path
    if not local(request):
        return JSONResponse({"detail":"Use the local preview."},403)
    if request.method not in ("GET","HEAD"):
        if not path.startswith("/api/v1/companion/") or request.headers.get("origin")!=origin:
            return JSONResponse({"detail":"AI preview is read-only. Edit journals on port 5173."},403)
    if path=="/api/v1/oate/position":
        return JSONResponse(await run_in_threadpool(live),headers={"Cache-Control":"no-store"})
    if path=="/api/v1/health":
        journal=root()/"user/progress.sqlite"
        files=(journal,journal.with_name(journal.name+"-wal"))
        revision="-".join(str(p.stat().st_mtime_ns) for p in files if p.exists())
        return JSONResponse(dict(api.health(request),companion=True,revision=revision),headers={"Cache-Control":"no-store"})
    return await call_next(request)


@app.post("/api/v1/companion/state")
def get_state(context:Context, prefs:Preferences|None=None, forget:bool=False):
    data=state(context,prefs,forget)
    if forget:memory.forget(context,True)
    return dict(data,phase2=phase2,phase3=phase2 and checked.enabled,models=inference.status() if phase2 else available())


@app.post("/api/v1/companion/pack")
def pack(context:Context,pack:Pack,apply:bool=False):
    resolve(context)
    return install(pack,apply)


@app.post("/api/v1/companion/rollback")
def undo(context:Context,name:str):
    resolve(context)
    rollback(name)
    return True


@app.post("/api/v1/companion/rebuild")
def rebuild(t:Context):
    resolve(t)
    with lock, closing(sqlite3.connect(folder()/"index.sqlite")) as db:
        build(db,documents(t.snapshot),fingerprint(t.snapshot))
        return db.execute("select count(*) from docs").fetchone()[0]


inflight={}


@app.post("/api/v1/companion/cancel")
def cancel(t:Context):
    job=(t.cid,t.request)
    event=inflight.get(job)
    if event:event.set()
    process=jobs.get(job)
    if process:process.kill()
    return True


@app.post("/api/v1/companion/clear")
def clear(t:Context):
    resolve(t)
    with store() as db:
        db.execute("DELETE FROM history WHERE scope=?",(key(t),))
    return True


@app.post("/api/v1/companion/ask",response_model=Result)
def ask(turn:Turn):
    job=(turn.cid,turn.request)
    if job in inflight:raise HTTPException(409,"Duplicate request")
    event=inflight[job]=threading.Event()
    try:
        result=tools.answer(turn)
        with store() as db:
            model=settings(db,turn).model
        if model and not event.is_set():
            LocalModel().rank(turn,result,model,event)
        if event.is_set():raise HTTPException(409,"Canceled")
        remember(turn,result)
        return result
    finally:
        inflight.pop(job,None)


@app.post("/api/v1/companion/sessions")
def sessions(t:Context):
    return memory.sessions(t)


@app.post("/api/v1/companion/session")
def session(t:Context):
    return memory.display(memory.read_session(t))


@app.post("/api/v1/companion/delete")
def delete(t:Context,all_sessions:bool=False):
    memory.forget(t,all_sessions)
    return True


@app.post("/api/v1/companion/models")
def models(t:Context):
    resolve(t)
    data=inference.status()
    if data["runtime"]:
        for checksum,(_,path) in inference.installed().items():
            try:
                st=path.stat()
                inference.verified(path,st.st_size,st.st_mtime_ns,checksum)
            except (inference.Unavailable,OSError):
                data["models"].remove(checksum)
                data["names"].pop(checksum)
                data["error"]="Model verification failed."
    if not data["models"]:data["status"]="unavailable"
    return data


if checked.enabled:
    app.post("/api/v1/companion/report")(feedback.submit)
    app.post("/api/v1/companion/feedback")(feedback.records)
    app.post("/api/v1/companion/withdraw/{report_id}")(feedback.withdraw)


@app.post("/api/v1/companion/action/{index}")
def action(t:Context,index:int):
    return checked.destination(t,index)


@app.post("/api/v1/companion/chat")
async def chat(t:Turn):
    if not phase2:raise HTTPException(404,"Conversation disabled")
    await run_in_threadpool(resolve,t)
    job=(t.cid,t.request)
    if job in inflight:raise HTTPException(409,"Duplicate request")
    event=inflight[job]=threading.Event()
    loop=asyncio.get_running_loop()
    out=asyncio.Queue()
    def push(**packet):
        loop.call_soon_threadsafe(out.put_nowait,packet)
    def generate():
        try:
            dispatch=checked.respond if checked.enabled and t.phase3 else conversation.respond
            result=dispatch(t,tools,observed,event,lambda x:push(status=x),lambda x:push(delta=x))
            push(result=result.model_dump())
        except inference.Stopped:push(error="Canceled.")
        except HTTPException as e:push(error=e.detail)
        except Exception:
            import logging
            logging.exception("Companion generation failed")
            push(error="Could not verify this response. Refresh Atlas or try Classic.")
        finally:
            inflight.pop(job,None)
            push()
    async def packets():
        worker=asyncio.create_task(asyncio.to_thread(generate))
        try:
            while packet:=await out.get():
                yield json.dumps(packet)+"\n"
        finally:
            event.set()
            await asyncio.shield(worker)
    return StreamingResponse(packets(),media_type="application/x-ndjson",
            headers={"Cache-Control":"no-store","Content-Encoding":"identity"})


@app.get("/")
def home():
    html=(assets/"index.html").read_text(encoding="utf8")
    return HTMLResponse(html.replace("<title>","<title>DEV | AI preview · "))


# Match companion routes before the Atlas /{domain}/{key} catch-all.
app.router.routes.extend(api.app.router.routes[:-1])
app.mount("/",StaticFiles(directory=assets,html=True,check_dir=False))

if __name__=="__main__":
    import uvicorn
    folder()
    signal=PROJECT/".local/ai-stop"
    signal.unlink(missing_ok=True)
    server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=5183,proxy_headers=False,access_log=False,
                lifespan="off",ws="none"))
    def monitor():
        import time
        while not server.should_exit:
            if signal.exists():
                for event in list(inflight.values()):event.set()
                inference.stop_all()
                for worker in list(jobs.values()):worker.kill()
                server.should_exit=True
                break
            time.sleep(.5)
    threading.Thread(target=monitor,daemon=True).start()
    server.run()
