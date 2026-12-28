"""Version 1. Input never carries authoritative answers or arbitrary tool names."""
from dataclasses import dataclass
from typing import Callable, Literal
from pydantic import BaseModel, ConfigDict, Field
from ..config import now


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=1200, strict=True)
    version: Literal[1] = 1


class Context(Contract):
    cid: str = Field(pattern="^[a-zA-Z0-9_-]{1,64}$")
    edition: Literal["classic"]
    snapshot: str
    save: str
    conversation: str
    request: str
    route: str = ""
    selected: str = ""
    world: str = ""
    cell: str = ""
    hints: bool = True
    disclosure: Literal["hints","guided","full"] | None = None
    phase2: bool = False
    phase3: bool = False


class Preferences(Contract):
    theme: Literal["scroll", "prince", "watcher"] = "scroll"
    serious: bool = False
    remember: bool = False
    shortcut: Literal["i","j","u","off"] = "i"
    mode: Literal["classic","hybrid","neural"] = "hybrid"
    resource: Literal["low","balanced","high"] = "balanced"
    device: Literal["auto","cpu","gpu"] = "auto"
    context_size: Literal[2048,4096,8192] = 4096
    model: str = Field(default="", pattern=r"^([0-9a-f]{64})?$")


class Turn(Context):
    question: str = Field(min_length=1, max_length=500)
    previous: str = Field(default="", max_length=500)
    demo: bool = False
    regenerate: bool = False


class Evidence(Contract):
    id: str
    title: str
    section: str = ""
    revision: str
    provenance: str
    excerpt: str = ""
    target: str = ""


class Fact(Contract):
    field: str
    value: str | int | float | bool | None
    unit: str = ""
    record: str
    source: str
    edition: Literal["classic"] = "classic"
    timestamp: str = Field(default_factory=now)
    verified: bool = False
    available: bool = True


class Action(Contract):
    label: str
    target: str = Field(pattern=r"^#(character|people|locations|quest|skills|cities|spells|items|creatures)(/[a-zA-Z0-9:%_.~-]+){0,2}$")


class Card(Contract):
    kind: Literal["npc","quest","creature","item","location","spell","comparison"]
    subject: str
    title: str
    detail: str
    source: str


class Result(Contract):
    selected_mode: str = ""
    diagnostic: str = ""
    cards: list[Card] = []
    scope: str = ""
    persona: str = ""
    request: str
    answer: str = ""
    topic: str = ""
    basis: str = ""
    summary: str = ""
    kind: str = "Atlas records"
    metrics: dict[str,float] = {}
    comparison: list[dict[str,str]] = []
    engine: str = "0.2.0-pre"
    mode: str = "Offline search & calculations"
    facts: list[Fact] = []
    steps: list[str] = []
    missing: list[str] = []
    evidence: list[Evidence] = []
    actions: list[Action] = []
    warnings: list[str] = []
    suggestions: list[str] = []

    def cite(self, key, title, revision, source, section="", target=""):
        self.evidence.append(Evidence(id=key,title=title,revision=revision,
            provenance=source,section=section,target=target))

    def link(self, label, target):
        if not any(a.target==target for a in self.actions):
            self.actions.append(Action(label=label,target=target))

    def fact(self, field, value, unit="", verified=False, timestamp=None):
        ref = self.evidence[-1]
        self.facts.append(Fact(field=field,value=value,unit=unit,record=ref.id,
            source=ref.provenance,verified=verified,available=value is not None,
            timestamp=timestamp or now()))


@dataclass(frozen=True)
class Provider:
    id: str
    capability: str
    match: Callable
    handler: Callable
    requires: tuple[str,...] = ()
    version: int = 1
    editions: tuple = ("classic",)
    input_schema: type = Turn
    output_schema: type = Result
    freshness: str = "per turn"
    limit_ms: int = 2500


def register(registry, *providers):
    for p in providers:
        if p.id in registry or p.version != 1 or p.input_schema != Turn or p.output_schema != Result:
            raise ValueError("Duplicate or incompatible provider")
        registry[p.id] = p
