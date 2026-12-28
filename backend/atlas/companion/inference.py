"""Private llama.cpp child adapter. One process and no listening inference port."""
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import queue
import re
import subprocess
import tempfile
import threading
import time

from ..config import PROJECT,sha
from .models import directory, Profile
from .store import folder

BUILD="b13724"
BINARY=PROJECT/".local"/("llama-"+BUILD)/"llama-completion.exe"
QWEN="7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
KNOWN={QWEN:("Qwen3-4B-Q4_K_M.gguf","Qwen3 4B · Q4_K_M","Apache-2.0")}
profiles={"low":(2,2048,96,10),"balanced":(3,4096,170,99),"high":(4,8192,280,99)}
slot=threading.Lock()
active={}
state="unloaded"
last_error=""
clock=time.perf_counter


class Unavailable(Exception):pass
class Stopped(Exception):pass


def installed():
    d=directory()
    result={}
    for hash_id,(name,title,license) in KNOWN.items():
        path=d/name
        if path.is_file() and path.resolve()==path and path.stat().st_size==2497280256:
            result[hash_id]=(title,path)
    # Optional locally registered Qwen chat-format GGUFs. Metadata is data-only.
    for meta in d.glob("*.json"):
        if not re.fullmatch("[a-f0-9]{64}",meta.stem) or meta.stem in result:continue
        path=meta.with_suffix(".gguf")
        try:
            if meta.resolve()!=meta or meta.stat().st_size>8192 or path.resolve()!=path:continue
            profile=Profile.model_validate_json(meta.read_bytes())
            if profile.sha256!=meta.stem or profile.architecture!="qwen3":continue
            if not 50_000_000<=path.stat().st_size<=5_000_000_000:continue
            with path.open("rb") as f:
                if f.read(8)!=b"GGUF\x03\x00\x00\x00":continue
            result[meta.stem]=("Qwen3 · "+meta.stem[:12],path)
        except (OSError,ValueError):continue
    return result


@lru_cache(maxsize=4)
def verified(path,size,stamp,expected):
    if sha(path)!=expected:raise Unavailable("Model checksum mismatch")
    return path


def status():
    choices=installed()
    available=bool(BINARY.is_file() and choices)
    return dict(runtime=BINARY.is_file(),pin=BUILD,models=list(choices),
        names={k:v[0] for k,v in choices.items()},status=state if available else "unavailable",
        error=last_error,engine="0.2.0-pre",gpu=gpu_ok() if available else False)


def gpu_ok():
    return (BINARY.parent/"vulkan-tested").is_file()


def stop_all():
    for proc in list(active.values()):
        if proc.poll() is None:proc.kill()


def clean(s):
    return s.replace("<","‹").replace(">","›").replace("\x00","")[:4200]


def prompt(system,question):
    return ("<|im_start|>system\n"+clean(system)+"<|im_end|>\n<|im_start|>user\n"+
            clean(question)+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")


@contextmanager
def private_input(data):
    with tempfile.NamedTemporaryFile(mode="w",dir=folder(),prefix="turn-",suffix=".tmp",
                                     encoding="utf8",delete=False) as f:
        f.write(data)
    try:yield f.name
    finally:Path(f.name).unlink(missing_ok=True)


def reader(stream,out):
    try:
        while part:=stream.read(128):
            out.put(part)
    finally:out.put(None)


class LlamaCpp:
    """Implement generate(system, question, prefs, event, metrics, progress)."""
    def generate(self,system,question,prefs,event,metrics,progress,limit=None,stream=None):
        global state,last_error
        if not slot.acquire(False):raise Unavailable("Local model is busy")
        try:
            state="loading"
            last_error=""
            choices=installed()
            selected=prefs.model or next(iter(choices),QWEN)
            if not BINARY.is_file() or selected not in choices:
                raise Unavailable("Local model is unavailable")
            path=choices[selected][1]
            try:
                stat=path.stat()
                verified(path,stat.st_size,stat.st_mtime_ns,selected)
            except OSError as exc:raise Unavailable("Model file inaccessible") from exc
            want_gpu=prefs.device=="gpu" or (prefs.device=="auto" and gpu_ok())
            for gpu in ([True,False] if want_gpu else [False]):
                if event.is_set():raise Stopped()
                try:
                    return self._run(path,prompt(system,question),prefs,event,metrics,progress,gpu,limit,stream)
                except (OSError,Unavailable,subprocess.TimeoutExpired) as exc:
                    if not gpu or event.is_set():raise Unavailable("Local generation failed") from exc
                    metrics["cpu_fallback"]=1
                    progress("Retrying on CPU")
        except Unavailable as exc:
            last_error=str(exc)
            raise
        finally:
            state="unloaded"
            slot.release()

    def _run(self,path,text,prefs,event,metrics,progress,gpu,limit,stream):
        global state
        threads,ctx,tokens,layers=profiles[prefs.resource]
        start=clock()
        with private_input(text) as file:
            args=[str(BINARY),"-m",str(path),"-f",file,"--offline","--no-conversation",
                  "--no-display-prompt","--no-escape","--no-warmup","--simple-io","--color","off",
                  "-c",str(min(ctx,prefs.context_size)),"-t",str(threads),"-tb",str(threads),
                  "-n",str(limit or tokens),"-ngl",str(layers if gpu else 0),
                  "--device","Vulkan0" if gpu else "none","--fit","off","--temp","0.18","--seed","41"]
            if not gpu:args+=["--no-op-offload"]
            with tempfile.TemporaryFile(dir=folder()) as errors:
                proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                         stderr=errors,bufsize=0,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                active[proc.pid]=proc
                parts=queue.Queue()
                threading.Thread(target=reader,args=(proc.stdout,parts),daemon=True).start()
                response=bytearray()
                try:
                    while True:
                        if event.is_set():raise Stopped()
                        if clock()-start>100:raise Unavailable("Generation timed out")
                        try:part=parts.get(timeout=.08)
                        except queue.Empty:continue
                        if part is None:break
                        if not response:
                            state="active"
                            progress("Generating on "+("GPU" if gpu else "CPU"))
                            metrics["first_token_ms"]=round((clock()-start)*1000,1)
                        response.extend(part)
                        if stream:stream(response.decode(errors='ignore').split('[end of text]')[0])
                        if len(response)>16000:raise Unavailable("Output too long")
                    if proc.wait(timeout=3) or not response:raise Unavailable("Worker stopped")
                    errors.seek(0)
                    log=errors.read(200000).decode(errors="ignore")
                    for name,pattern in [("load_ms",r"load time\s*=\s*([\d.]+)"),("tokens_s",r"\beval time[^\n]*?\s([\d.]+) tokens per second"),("offloaded",r"offloaded (\d+)/")]:
                        hits=re.findall(pattern,log)
                        if hits:metrics[name]=float(hits[-1])
                    metrics.update(gpu=int(gpu),generation_ms=round((clock()-start)*1000,1))
                    return response.decode(errors="replace").split("<|im_end|>")[0].split("[end of text]")[0].strip()
                finally:
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    proc.stdout.close()
                    active.pop(proc.pid,None)


adapter=LlamaCpp()
