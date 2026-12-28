"""Journal and save facts are separate from user descriptions and advice."""
from functools import lru_cache
import re
import math
from .. import fieldbook,routes
from ..reading import SKILLS
from .providers import journal_ref
from .relationships import route
from .knowledge import source


def skill_in(text):
    return next((k for k in SKILLS if re.search(r"\b"+re.escape(k.lower())+r"\b",text)),None)


def build_advice(s,r,focus):
    c=s.character
    journal_ref(s,r)
    r.kind="Recommendation"
    level=c.get("level")
    r.fact("Level",level)
    r.answer=f"Your journal lists level {level}. " if level is not None else "Your journal level is unknown. "
    declared=focus.get("build")
    if declared:
        r.answer+="I’ll treat your description as a goal, separate from the save. "
    if "strong" in s.query:r.answer+="Level alone doesn’t tell me how fights are going. "
    if "level" in s.query and re.search("trouble|stuck|why|slow",s.query):
        r.cite("level","Classic leveling","3159726","Local UESP")
        r.answer+="Only major skill gains advance the level counter. Ten make you eligible, then sleep to level up. I can’t see the gains in this interval."
        r.suggestions=["What are my major skills?","Can I raise Endurance without leveling?"]
    else:
        skill=focus.get("skill") or ("Conjuration" if re.search(r"mage|magic|conjuration",s.query+" "+(declared or "").lower()+" "+str(c.get("job") or "").lower()) else None)
        if not skill:
            r.answer+="What would you like to improve first? I can check a particular skill or suggest spell training."
            r.suggestions=["What about Conjuration?","What are my major skills?","What are my skills?"]
            return
        value=(s.save.get("magic") or {}).get("skills",{}).get(skill)
        if value is not None:
            s.save_ref(r)
            r.fact(skill,value,"rank",timestamp=s.save["saved"])
            r.answer+=f"Your last save puts {skill} at {value}. "
        if skill=="Conjuration":
            r.cite("conjuration","Conjuration","3127180","Local UESP")
            r.answer+="For a battle mage, try a summon before closing to melee. That can take pressure off while you attack. If you’re running out of Magicka, start with a cheaper spell."
        else:r.answer+=f"Compare your {skill} rank with a trainer’s limit before spending a session."
        if s.roles:
            s.save_ref(r)
            r.answer+=f" {skill} is a "+("major" if skill in s.roles else "minor")+" skill in this save."
        focus["skill"]=skill
        r.suggestions=["Who can train me?",f"Where can I learn {skill} spells?","What are my major skills?"]
    r.link("Character sheet","#character")


def character(s,r):
    q=s.query
    c=s.character
    journal_ref(s,r)
    r.link("Character sheet","#character")
    r.kind="Character record"
    if "equip" in q or "wearing" in q:
        r.answer="I can check your recorded inventory. It doesn’t establish what you’re wearing or wielding."
        r.missing=["equipped slots"]
        r.suggestions=["What is in my inventory?"]
    elif "major" in q or "minor" in q:
        if not s.roles:
            r.answer="Your save doesn’t give me a verified major skill list. I won’t infer it from the class name."
            r.missing=["bound skill class"]
        else:
            s.save_ref(r)
            r.answer="Major skills · "+", ".join(s.roles)+"\nMinor skills · "+", ".join(k for k in SKILLS if k not in s.roles)
            r.fact("Major skills",", ".join(s.roles),timestamp=s.save["saved"])
    elif re.search("completed|finished|guild progress|discovered|visited",q):
        locations=bool(re.search("discovered|visited",q))
        with routes.catalog() as db:
            rows=db.execute("select e.name,e.category"+routes.JOIN+"where e.type=? and "+routes.DONE+"=1 order by p.updated desc",
                            (s.turn.cid,"locations" if locations else "quests")).fetchall()
        if "guild" in q:rows=[x for x in rows if "guild" in x[1].lower()]
        title="discovered locations" if locations else "completed quests"
        r.fact(title,len(rows))
        r.answer=f"Your journal records {len(rows)} {title}. "+(", ".join(x[0] for x in rows[:8]) if rows else "Other progress is unknown.")
        if "guild" in q:r.answer+=" This doesn’t confirm your guild rank."
    else:
        parts=[]
        for k in ("level","race","job","birthsign"):
            label="Class" if k=="job" else k.title()
            r.fact(label,c.get(k))
            parts.append(label+" · "+str(c.get(k) or "unknown"))
        r.answer="Journal\n"+"\n".join(parts)
        if s.save:
            s.save_ref(r)
            r.answer+="\nLast save"
            for k in ("health","magicka","stamina","strength"):
                value=s.save.get(k)
                label={"health":"Max Health","magicka":"Max Magicka","stamina":"Max Fatigue"}.get(k,k.title())
                r.fact(label,value,timestamp=s.save["saved"])
                r.answer+=f"\n{label} · {value if value is not None else 'unknown'}"
            luck=(s.save.get("magic") or {}).get("luck")
            if luck is not None:
                r.fact("Luck",luck,timestamp=s.save["saved"])
                r.answer+=f"\nLuck · {luck}"
            if "attributes" in q:r.missing.append("other saved attributes")
            r.answer+="\nThese are saved values. Live combat values are unavailable."
    r.suggestions=r.suggestions or ["What should I improve?","What are my active quests?"]


def spells(s,r,focus):
    skill=skill_in(s.query) or focus.get("skill")
    known=set((s.save.get("magic") or {}).get("spells",[]))
    owned=bool(re.search(r"\b(my spells|know|learned|spellbook)\b",s.query))
    rows=[x for x in fieldbook.spells() if x.get("kind")=="Spell" and (not skill or x.get("school")==skill)]
    exact=[x for x in rows if len(x["name"])>4 and x["name"].lower() in s.query]
    if exact:rows=[x for x in exact if not owned or x['id'] in known]
    elif owned:rows=[x for x in rows if x["id"] in known]
    else:rows=[x for x in rows if x.get("vendors") and x.get("playerSource") and x["id"] not in known]
    ranks=["Novice","Apprentice","Journeyman","Expert","Master"]
    level=(s.save.get("magic") or {}).get("skills",{}).get(skill)
    target=min(4,(level or 0)//25)
    rows.sort(key=lambda x:abs((ranks.index(x["rank"]) if x.get("rank") in ranks else 0)-target))
    if skill:focus["skill"]=skill
    if not rows:
        r.answer="I can’t verify matching spells from that source."
        r.missing=["matching spell records"]
        return
    r.answer="Recorded in the last save" if owned else "Here are local spell records. Seller access may depend on guild membership."
    if owned:s.save_ref(r)
    for x in rows[:4]:
        r.cite(x["id"],x["name"],s.snapshot,"Atlas spells","Spell record")
        vendors=", ".join(x.get("vendors",[])[:3])
        r.answer+="\n• "+x["name"]+" · "+x.get("rank","unknown")+(" · "+vendors if vendors else "")
        if vendors:r.fact("Potential sellers",vendors)
        r.link(x["name"],route("spells",x["id"]))
    if skill:r.suggestions=[f"Who teaches {skill}?","How can I improve my build?"]


def exterior(x):
    import time
    p=x.get("player") or {}
    v=x.get("validation",{})
    if not (x.get("connection",{}).get("status")=="connected" and v.get("position_valid") and
            v.get("context_valid") and v.get("executable_verified") and not v.get("stale") and
            p.get("cell") and p.get("interior") is False and p.get("worldspace")=="Cyrodiil" and
            x.get("timestamp") and abs(time.time()-x["timestamp"])<=3 and (x.get("snapshot_age") or 0)<=1):
        return
    pos=[(p.get("position") or {}).get(k) for k in ("x","y","z")]
    if all(isinstance(n,(int,float)) and math.isfinite(n) for n in pos):
        return pos[:2],str(x.get("sequence"))


def nearby(s,r,live):
    x=live()
    p=x.get("player") or {}
    v=x.get("validation",{})
    if (x.get("connection",{}).get("status")!="connected" or not v.get("position_valid") or not v.get("context_valid")
        or not v.get("executable_verified") or v.get("stale") or (x.get("snapshot_age") or 0)>1 or not x.get('timestamp') or not p.get('cell') or not p.get('position')):
        r.answer="I need a fresh position or a named starting place."
        r.missing=["fresh position"]
        return
    r.cite("live","Position feed",str(x.get("sequence")),"Unconfirmed live observation")
    if not exterior(x):
        r.answer="I can’t compare this interior or world to exterior markers. Give me a city or step outside in Cyrodiil."
        r.missing=["compatible exterior position"]
        return
    pos=[p["position"].get(k) for k in ("x","y")]
    if not all(isinstance(n,(int,float)) and math.isfinite(n) for n in pos):
        r.answer="Coordinates unavailable."
        return
    with routes.catalog() as db:
        rows=db.execute("select id,name,json_extract(payload,'$.x'),json_extract(payload,'$.y') from entities where type='locations' and json_extract(payload,'$.world')='Cyrodiil'").fetchall()
    points=sorted((math.dist(pos,[a,b]),i,n) for i,n,a,b in rows if a!=None and b!=None)
    if not points:
        r.answer="No comparable markers are available."
        r.missing=["exterior markers"]
        return
    r.answer="Near the unconfirmed live position, by straight-line distance in world units"
    for dist,i,n in points[:3]:
        r.cite(i,n,s.snapshot,"Map marker")
        r.fact("Distance",round(dist),"world units")
        r.answer+=f"\n• {n} · {round(dist):,}"
        r.link("Show "+n,route("locations",i))
    r.warnings.append("Identity is unconfirmed. These are not walking directions.")
