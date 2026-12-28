"""Disposable profile host for Playwright. Never points a write at an existing profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,runpy,json
from atlas import routes,progress
from atlas.companion import knowledge,store
from atlas.config import PROJECT

def configure(path):
    assert path.is_dir() and not (path/"journal").exists()
    progress.path=routes.path=lambda:path/"journal"
    knowledge.folder=store.folder=lambda:path
    progress.init()
    with progress.connection(True) as db:
        for n in range(1,3):
            name="DEMO"+str(n)
            profile=dict(name=name,level=n,edition="classic",race="Khajiit",birthsign="",job="",notes="",steam=None)
            db.execute("INSERT INTO characters VALUES (?,?,?,?)",(name,json.dumps(profile),"2026","2026"))


if __name__=="__main__":
    assert os.environ["ATLAS_TEST_MODE"]=="1"
    from atlas.companion import models
    installed=models.directory()
    with TemporaryDirectory(prefix="DEMO-",dir=PROJECT/".local") as temp:
        configure(Path(temp))
        models.directory=lambda:installed
        runpy.run_module("atlas.companion.preview",run_name="__main__")
