"""Scoped projections from Atlas guide IDs. No unfiltered record enters generation."""
from functools import lru_cache
from urllib.parse import quote
import re
import json
from .. import routes
from .knowledge import source,guides,norm,search


def route(k,key):
    return "#"+k+"/"+quote(key,safe="")


@lru_cache(maxsize=3)
def names(snapshot,revision):
    aliases={}
    def add(label,k,i):
        name=norm(label)
        if len(name)>2:aliases.setdefault(name,set()).add((k,i))
    for i,p in guides(snapshot).items():
        for label in [p["name"],*p.get("aliases",[])]:add(label,"people",i)
    with routes.catalog() as db:
        for key,title,k in db.execute("select id,name,type from entities where type in ('quests','locations','items')"):
            add(title,k,key)
    return aliases


def entities(s,q):
    from .knowledge import fingerprint
    index=names(s.snapshot,fingerprint(s.snapshot))
    words=norm(q).split()
    matches=[]
    for n in range(min(len(words),9),0,-1):
        for start in range(len(words)-n+1):
            phrase=" ".join(words[start:start+n])
            if phrase in {"you","the","me","my character","where","what","i am","a","him","her","it","this","that","cave","person","someone","stranger's"}:continue
            if phrase in index:
                choices=sorted(index[phrase])
                if any(t in q for t in ("npc","person","dies","who is","him","his ","her ")):
                    choices=[x for x in choices if x[0]=="people"] or choices
                if "quest" in q:choices=[x for x in choices if x[0]=="quests"] or choices
                if "weapon" in q:choices=[x for x in choices if x[0]=="items"] or choices
                if len(choices)>1 and len({x[0] for x in choices})==1 and choices[0][0]=="items":
                    choices=[x for x in choices if x[1].startswith("classic:oblivion.esm:")] or choices
                return phrase,choices
    return "",[]


def person(s,r,key,q,focus):
    p=guides(s.snapshot).get(key)
    if not p:return False
    full=s.turn.disclosure=="full"
    guided=s.turn.disclosure=="guided"
    name=p["name"]
    focus.update(entity=key,entity_kind="people",label=name)
    r.cite(key,name,str(p["rev"]),"Local People guide","Documented profile")
    place=p.get("site") or ""
    city=p.get("city") or ""
    address=", ".join(x for x in [place,city] if x)
    r.fact("Documented location",address or None)
    death=bool(re.search(r"\b(dies?|dead|death|kill(?:ed)?|essential|mortal)\b",q))
    location=bool(re.search(r"\b(where|map|locate|home|find|meet|location|show|lives?|work|schedule|hours)\b",q))
    if death:
        e=p.get("essential") or {}
        r.cite(key+"-essential",name+" · essential status",str(e.get("revision") or p["rev"]),"People guide","Base record and documented conditions")
        r.fact("Base essential flag",e.get("base"))
        if e.get("base") is True:
            r.answer=name+" starts as essential. While that protection applies, lethal damage knocks the NPC unconscious."
            if e.get("condition"):
                r.answer+=" "+(e["condition"].rstrip(".")+"." if full else "That protection can change as the story progresses.")
        elif e.get("base") is False:r.answer=name+" has no base essential flag. Quest conditions can still matter."
        else:r.answer="I can’t verify whether "+name+" is protected from death."
        r.answer+=" I can’t verify a specific quest failure from these records."
        r.missing=["documented death consequence"]
    elif location:
        r.answer=(f"Look for {name} at {address}. This is a documented location, not a live sighting." if address else f"I don’t have a confirmed address for {name}.")
        if not p.get("hours"):r.answer+=" No reliable hours are listed."
        else:r.answer+=" Listed hours · "+p["hours"]+"."
    else:
        facts=[p.get("race"),p.get("job") if full else None]
        r.answer=name+" is listed in the local People guide"+(" as "+" · ".join(x for x in facts if x) if any(facts) else "")+"."
        if address:r.answer+=" The guide places this character at "+address+"."
    if not death and p.get("services"):
        r.answer+=" Services include "+", ".join(p["services"])+"."
        r.fact("Services",", ".join(p["services"]))
    if full:
        r.link("View person",route("people",key))
        if p.get("affiliations"):
            r.answer+="\nAffiliations · "+", ".join(p["affiliations"])
            r.fact("Affiliations",", ".join(p["affiliations"]))
        links=p.get("quests",[])[:6]
        if links:
            r.answer+="\nAssociated quests · "+", ".join(x["name"] for x in links)
            for x in links:
                r.cite(x["id"],x["name"],str(p["rev"]),"People guide","Association only")
                r.link("Open "+x["name"],route("quest",x["id"]))
        if not death and not location:
            r.answer+="\n"+((p.get("story") or {}).get("blurb") or "")[:340]
    elif guided and p.get("quests"):
        r.answer+=" There are documented quest connections. Full knowledge reveals the titles."
    def clean(n):return norm(n).removeprefix("the ")
    doors=[x for x in source(s.snapshot,"doors").get("places",{}).values()
           if x.get("pair") and x.get("city")==city and place and clean(x["name"])==clean(place)
           and x.get("world")=="Cyrodiil"]
    if len(doors)==1:
        door=doors[0]
        r.cite(door["id"],door["name"],s.snapshot,"Map","Exterior entrance")
        r.link("Show on map",route("locations",door["id"]))
    elif location:r.warnings.append("No unique exterior entrance was verified.")
    r.suggestions=[x for x in ["Where can I find them?","What happens if they die?","Show me their location"] if x.lower().rstrip("?")!=q]
    return True


def quest(s,r,key,focus):
    with routes.catalog() as db:
        x=db.execute("select e.name,e.editor,p.state"+routes.JOIN+"where e.id=? and e.type='quests'",(s.turn.cid,key)).fetchone()
    if not x:return False
    title,ed,data=x
    focus.update(entity=key,entity_kind="quests",label=title)
    r.cite(key,title,s.snapshot,"Quest catalog")
    status=(json.loads(data) if data else {}).get("status")
    from .providers import journal_ref
    journal_ref(s,r)
    r.fact("Journal status",status)
    r.answer=title+" · "+(status or "journal status unknown").replace("_"," ")+"."
    if s.turn.disclosure=="hints":
        r.answer+=" Guided mode can show where to start without revealing later events."
        return True
    entry=source(s.snapshot,"quests").get("quests",{}).get(ed,{})
    if entry.get("id")!=key:
        r.missing=["matched quest guide"]
        return True
    r.cite(key+"-guide",title,entry["checksum"],"Quest guide")
    fields=[("giver","Start")]
    if s.turn.disclosure=="full":
        fields+=[("requirements","Requirements"),("before","Previous quest"),("after","Next quest"),("loc","Location"),("objective","Objective"),("reward","Reward")]
        r.link("Open quest",route("quest",ed))
        if not entry.get("requirements"):r.missing.append("explicit prerequisites")
    for k,label in fields:
        value=entry.get(k)
        if isinstance(value,str) and value:
            r.answer+="\n"+label+" · "+value[:280]
            r.fact(label,value[:280])
    if s.turn.disclosure=="full":
        for name,link in entry.get("links",{}).items():
            if len(r.actions)>=5:break
            ref=link.get("id")
            if ref and ref in guides(s.snapshot) and name in str(entry.get("giver","")):
                r.link("View "+name,route("people",ref))
                r.cite(ref,name,entry["checksum"],"Quest guide","Named giver, dependency unconfirmed")
        if "required" in s.query:r.warnings.append("A named giver alone does not establish that an NPC must survive.")
    r.suggestions=["What reward does it give?","What are the prerequisites?"]
    return True


def compare(s,r,q):
    parts=re.split(r"\s+(?:vs\.?|versus|or|and|with)\s+",q,maxsplit=1)
    if len(parts)!=2:return False
    for phrase in parts:
        name,choices=entities(s,phrase+" weapon")
        ids=[i for kind,i in choices if kind=="items"]
        if not ids:return False
        with routes.catalog() as db:
            rows=[json.loads(db.execute("select payload from entities where id=?",(i,)).fetchone()[0]) for i in ids]
        rows=[x for x in rows if x["category"]=="Weapons" and "Damage" in x["info"]]
        if not rows:return False
        if len({(x["info"]["Damage"],x["info"].get("Speed")) for x in rows})>1:
            r.answer="Which variant of "+name+" do you mean? The base ratings differ."
            r.suggestions=ids[:4]
            return True
        x=rows[0]
        info=x["info"]
        r.cite(x["id"],x["name"],s.snapshot,"Classic weapon record")
        r.fact("Base damage",info["Damage"])
        r.link("View "+x["name"],route("items",x["id"]))
        r.comparison.append({"Weapon":x["name"],**{field:str(info.get(field,"—")) for field in ["Damage","Speed","Weight","Reach","Type"]}})
    a,b=r.comparison
    best=max([a,b],key=lambda x:float(x["Damage"]))
    r.answer=(best["Weapon"]+" has higher base damage." if a["Damage"]!=b["Damage"] else "These weapons have equal base damage.")+" Speed and reach also matter. This comparison excludes condition, enchantments and defenses."
    skills=(s.save.get("magic") or {}).get("skills",{})
    groups={next((k for k in ("Blade","Blunt","Marksman") if k.lower() in row["Type"].lower() or k=="Marksman" and "bow" in row["Type"].lower()),None) for row in r.comparison}
    if groups and None not in groups and all(k in skills for k in groups):
        s.save_ref(r)
        for k in sorted(groups):
            r.fact(k,skills[k],"rank",timestamp=s.save["saved"])
            r.answer+=f" Saved {k} rank · {skills[k]}."
        if len(groups)==1 and a["Speed"]==b["Speed"] and a["Damage"]!=b["Damage"]:
            r.kind="Recommendation"
            r.answer+=" For equal condition and no enchantments, I’d choose "+best["Weapon"]+" for damage."
    r.suggestions=["What are my skills?"]
    return True
