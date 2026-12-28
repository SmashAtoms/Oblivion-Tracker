"""Optional CPU adapter. No model/runtime import on the Atlas server."""
import json
import os
import sys
import subprocess
import threading
import time
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from pydantic import Field
from ..config import sha, PROJECT
from .contracts import Contract
from .store import folder

PIN="0.3.16"
slot=threading.Lock()
jobs={}
checked={}


class Profile(Contract):
    sha256:str=Field(pattern="^[0-9a-f]{64}$")
    source:str=Field(min_length=3)
    license:str=Field(min_length=2)
    architecture:str=Field(pattern="^(llama|qwen2|qwen3)$")
    template_sha256:str=Field(pattern="^[0-9a-f]{64}$")


def directory():
    d=folder()/"models"
    if d.resolve()!=d:raise ValueError("Unexpected model directory")
    return d


def runtime():
    try:return version("llama-cpp-python")==PIN
    except PackageNotFoundError:return False


def verify(file,profile):
    if file.is_symlink() or file.resolve()!=file or file.suffix.lower()!=".gguf":
        raise ValueError("Use a regular GGUF file.")
    with file.open("rb") as f:
        if f.read(8)!=b"GGUF\x03\x00\x00\x00" or not 50_000_000<=file.stat().st_size<=5_000_000_000:
            raise ValueError("Expected a GGUF v3 model up to 5 GB.")
    stamp=(file.stat().st_size,file.stat().st_mtime_ns)
    if checked.get(file)!=(stamp,profile.sha256):
        if sha(file)!=profile.sha256:raise ValueError("Model checksum mismatch.")
        checked[file]=(stamp,profile.sha256)


def available():
    d=directory()
    return {"runtime":runtime(),"pin":PIN,"models":[f.stem for f in d.glob("*.json")
        if len(f.stem)==64 and f.with_suffix(".gguf").is_file()]}


def install():
    import tkinter as tk
    from tkinter import filedialog
    import shutil
    window=tk.Tk()
    window.withdraw()
    raw=filedialog.askopenfilename(title="Choose local GGUF",filetypes=[("GGUF","*.gguf")])
    meta=filedialog.askopenfilename(title="Choose trusted model profile",filetypes=[("JSON","*.json")])
    if not raw or not meta:return
    profile=Profile.model_validate_json(Path(meta).read_bytes())
    source=Path(raw)
    if str(source).startswith("\\\\"):raise ValueError("Choose local storage")
    verify(source,profile)
    d=directory()
    d.mkdir(parents=True,exist_ok=True)
    target=d/(profile.sha256+".gguf")
    if not target.exists():
        temp=target.with_suffix(".partial")
        with temp.open("xb") as out,source.open("rb") as src:
            shutil.copyfileobj(src,out,1024*1024)
        if sha(temp)!=profile.sha256:raise ValueError("Copy failed validation")
        temp.replace(target)
    verify(target,profile)
    target.with_suffix(".json").write_text(profile.model_dump_json(),encoding="utf8")
    print("Installed",profile.sha256)


def validate(answer,result):
    if not isinstance(answer,dict) or set(answer)!={"evidence","action"}:raise ValueError()
    source=next((e for e in result.evidence if e.id==answer["evidence"]),None)
    action=next((a for a in result.actions if a.target==answer["action"]),None)
    if not source or (answer["action"]!="" and not action):raise ValueError()
    result.evidence.remove(source)
    result.evidence.insert(0,source)
    if action:
        result.actions.remove(action)
        result.actions.insert(0,action)
    result.mode="Local model · source selection"


class LocalModel:
    def rank(self,t,result,model,canceled=None):
        if not model or not result.evidence:return
        if not runtime() or not slot.acquire(False):
            result.warnings.append("Model unavailable or busy. Using offline results.")
            return
        job=(t.cid,t.request)
        process=None
        try:
            file=directory()/(model+".gguf")
            meta=Profile.model_validate_json(file.with_suffix(".json").read_bytes())
            if meta.sha256!=model:raise ValueError()
            verify(file,meta)
            data=dict(question=t.question,evidence=[dict(id=e.id,title=e.title,section=e.section) for e in result.evidence[:12]],
                      actions=[a.target for a in result.actions[:8]])
            if canceled and canceled.is_set():return
            process=subprocess.Popen([sys.executable,"-m","atlas.companion.worker",model],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            jobs[job]=process
            if canceled and canceled.is_set():return
            out=process.communicate(json.dumps(data).encode(),timeout=35)[0]
            if process.returncode:raise ValueError()
            validate(json.loads(out),result)
        except (StopIteration,ValueError,OSError,TypeError,subprocess.SubprocessError):
            result.warnings.append("Model output unavailable or invalid. Using offline results.")
        finally:
            jobs.pop(job,None)
            if process and process.poll() is None:
                process.kill()
                process.wait()
            slot.release()


if __name__=="__main__":
    install()
