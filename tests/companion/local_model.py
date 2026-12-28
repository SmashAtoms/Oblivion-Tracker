"""Optional hardware validation using a temporary DEMO journal and installed Qwen. No downloads."""
import json
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
import test_companion as tc
from atlas.companion import conversation as cv,preview,store,memory
from atlas.companion.contracts import Preferences

questions=[
    "I am a level 10 Khajiit battle mage.",
    "What should I improve?",
    "What about Conjuration?",
    "Who can train me?",
    "Which trainer is closest to my character?",
    "Show me their location.",
    "Do I need to join a guild first?"
]


def validate(demo):
    def ask(q):
        t=demo.model_copy(update=dict(question=q))
        chunks=[]
        r=cv.respond(t,preview.tools,lambda:{},threading.Event(),lambda s:None,chunks.append)
        if r.basis:
            assert chunks and r.answer.startswith("".join(chunks))
        print(json.dumps(dict(question=q,mode=r.mode,reply=r.answer[:220],metrics=r.metrics)),flush=True)
        return r

    for i in range(40):
        t=demo.model_copy(update=dict(question="Who is A Stranger?"))
        session=memory.read_session(t)
        r,f=cv.retrieve(t,session,preview.tools,lambda:{})
        memory.commit(t,r,session,f)
    for i,q in enumerate(questions):
        r=ask(q)
        assert "Khajiit" in r.summary
        if i:assert "Conjuration" in r.summary
        if i>=3:assert "Alberic Litte" in (r.basis or r.answer)
        if i==4:assert "confirmed starting city" in r.missing
        if i==6:assert "guild access condition" in r.missing
    assert len(memory.read_session(demo)["messages"])==40
    r=ask("Who is A Stranger?")
    assert "Imperial" in (r.basis or r.answer) and "Gray Fox" not in r.model_dump_json()
    r=ask("Where can I find him?")
    assert r.basis and "Anvil" in r.answer and r.actions[0].target.startswith("#locations/")
    assert "protection can change" in ask("What happens if he dies?").answer
    assert ask("Can you show me where he is?").actions[0].target.startswith("#locations/")
    r=ask("What stuff am I carrying around in my pockets?")
    assert "intent_generation_ms" in r.metrics and "item records" in (r.basis or r.answer)
    store.state(demo,Preferences(mode="neural",theme="watcher"))
    r=ask("Where is A Stranger?")
    assert r.metrics.get("generation_ms") and r.evidence[0].title=="A Stranger"
    store.state(demo,Preferences(mode="hybrid",theme="prince",device="cpu"))
    r=ask("Where is A Stranger?")
    assert r.metrics["gpu"]==0 and "Anvil" in (r.basis or r.answer)


if __name__=="__main__":
    model_dir=cv.inference.directory()
    with TemporaryDirectory(dir=store.folder(),prefix="DEMO-") as tmp:
        class Fixture:
            def mktemp(self,name):return Path(tmp)
        gen=tc.demo.__wrapped__(Fixture())
        demo=next(gen).model_copy(update=dict(demo=False,phase2=True,disclosure="hints"))
        try:
            cv.inference.directory=lambda:model_dir
            validate(demo)
        finally:gen.close()
