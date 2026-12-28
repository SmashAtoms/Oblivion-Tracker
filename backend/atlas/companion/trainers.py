"""Optional provider using Atlas guide services and exterior door anchors."""
import math
import re
from urllib.parse import quote
from statistics import median
from ..reading import SKILLS
from .contracts import Provider
from .knowledge import guides,source,norm


def trainer(s,r):
    skill=next((x for x in SKILLS if x.lower() in s.query),None)
    if not skill:
        r.answer="Which skill do you want to train?"
        r.missing=["skill"]
        return
    rank=(s.save.get("magic") or {}).get("skills",{}).get(skill)
    explicit=re.search(r"\b(?:rank|skill|level|"+skill.lower()+r")\s+(\d{1,3})\b",s.query)
    if explicit:
        rank=int(explicit[1])
        if rank>100:
            r.answer="Enter a Classic skill rank between 0 and 100."
            return
        r.cite("input","Supplied "+skill+" rank","1","User supplied")
    elif rank is not None:s.save_ref(r)
    else:
        r.cite("rank",skill,"1","Unknown")
        r.missing.append("current skill rank")
    r.fact(skill,rank,"rank")
    places=list(source(s.snapshot,"doors").get("places",{}).values())
    valid=[p for p in places if p.get("world")=="Cyrodiil" and p.get("pair") and p.get("x")!=None and p.get("y")!=None]
    city=next((p["city"] for p in valid if p.get("city") and re.search(r"\b"+re.escape(p["city"].lower())+r"\b",s.query)),None)
    start=[p for p in valid if city and p["city"]==city]
    origin=[median(p[k] for p in start) for k in ("x","y")] if start else None
    observation=getattr(s,"observation",None)
    if observation and not city:
        origin,seq=observation
        r.cite("live","Shared position",seq,"Unconfirmed live observation")
    clean=lambda t:norm(t).removeprefix("the ")
    options=[]
    for p in guides(s.snapshot).values():
        for service in p.get("services",[]):
            if not service.startswith("Trains "+skill+" ·"):continue
            tier=service.split("· ")[-1]
            cap={"Basic":40,"Advanced":70,"Master":100}.get(tier) if p["id"].startswith("classic:oblivion.esm:") else None
            if rank is not None and cap is not None and (rank>=cap or (cap==100 and rank<70)):continue
            doors=[x for x in valid if x["city"]==p.get("city") and clean(x["name"])==clean(p.get("site") or "")]
            door=doors[0] if len(doors)==1 else None
            dist=math.dist(origin,[door["x"],door["y"]]) if origin and door else math.inf
            options.append((dist,p,cap,door))
    r.cite("training","Trainers","3247024","Local UESP","Standard tier caps, exceptions possible")
    r.answer=skill+" · "+("rank unknown" if rank is None else f"rank {rank}")+". Check availability and master prerequisites in game."
    if observation and not city:r.answer+=" Straight-line estimates from the unconfirmed live position, in world units. Character identity is unknown."
    elif origin:r.answer+=f" Straight-line estimates from {city}’s median city entrance, in world units."
    elif "closest" in s.turn.question.lower() or "near" in s.query:
        r.missing.append("confirmed starting city")
        r.answer+=" I need a known city to compare distances."
    if not options:r.answer+=" No matching guide candidates with a higher or unknown cap."
    closest=bool(re.search("closest|closer|nearest",s.turn.question.lower()))
    eligible=[o for o in options if o[2] and rank is not None and math.isfinite(o[0])]
    if closest and eligible:
        options=[min(eligible,key=lambda x:x[0])]
    elif closest:r.answer+=" I cannot determine the closest eligible trainer with these inputs."
    for dist,p,cap,door in sorted(options,key=lambda o:o[0])[:9]:
        name=p["name"]
        r.cite(p["id"],name,str(p["rev"]),"People guide","Scheduled service")
        r.fact("Standard training cap",cap,"rank")
        r.answer+="\n• "+name+" · "+(p.get("site") or "site unknown")+" · "+(p.get("city") or "city unknown")+" · cap "+str(cap or "unknown")
        if math.isfinite(dist):
            r.answer+=f" · ≈{round(dist):,} units"
            r.cite(door["id"],door["name"],s.snapshot,"Atlas map","Exterior entrance")
            r.fact("Straight-line distance",round(dist),"world units")
        if door:r.link("Show on map · "+door["name"],"#locations/"+quote(door["id"],safe=""))
        if not s.turn.hints:r.link("View person · "+name,"#people/"+quote(p["id"],safe=""))
    if eligible and not closest:r.suggestions=["Show the closest eligible one."]


trainers=Provider("trainers","Skill training by rank and city",
    lambda q:bool(re.search(r"\b(trainers?|teaches|teach|trains|can train me)\b",q)),trainer,("people","doors"))
