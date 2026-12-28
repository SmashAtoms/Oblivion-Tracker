import re
import json
from urllib.parse import quote
from .contracts import Provider
from .knowledge import source,search,norm
from .. import routes
from ..config import now


def journal_ref(s,r):
    r.cite("journal","Character journal",now(),"Journal","Recorded progress","#character")


def journal(s,r):
    q=s.query
    journal_ref(s,r)
    r.link("View character","#character")
    if "quest" in q or "inventory" in q or "collection" in q:
        items="inventory" in q or "collection" in q
        condition=routes.UNITS+">0" if items else "json_extract(p.state,'$.status') IN ('in_progress','repeatable_active')"
        with routes.catalog() as db:
            rows=db.execute("SELECT e.id,e.name,e.editor,"+routes.UNITS+routes.JOIN+
                "WHERE e.type=? AND "+condition+" ORDER BY p.updated DESC",(s.turn.cid,"items" if items else "quests")).fetchall()
        label="item records with quantities" if items else "active quests"
        r.answer=f"Your journal lists {len(rows)} {label}."+"".join("\n• "+x[1]+(f" × {x[3]}" if items else "") for x in rows[:12])
        r.fact(label,len(rows),"records")
        if not items and not s.turn.hints:
            for x in rows[:4]:r.link("Open quest · "+x[1],"#quest/"+quote(x[2],safe=""))
        if not rows:r.answer+=" Actual game progress is unknown."
        return
    level=s.character.get("level")
    r.answer=f"Journal level {level if level is not None else 'unknown'}."
    r.fact("Level",level)
    if s.save:
        s.save_ref(r)
        r.answer+=" Last imported maxima"
        for k,title in [("health","Health"),("magicka","Magicka"),("stamina","Fatigue")]:
            v=s.save.get(k)
            r.fact(title,v,"points",timestamp=s.save["saved"])
            r.answer+=f"\n• {title} {v if v is not None else 'unknown'}"
        r.answer+="\nThese values can differ from live combat values."
        for name,value in (s.save.get("magic") or {}).get("skills",{}).items():
            if name.lower() in q or "skills" in q:
                r.answer+=f"\n{name} {value}"
                r.fact(name,value,timestamp=s.save["saved"])
    else:r.answer+=" No save is linked."


def shrines(s,r):
    level=s.character.get("level")
    journal_ref(s,r)
    r.fact("Level",level)
    if level is None:
        r.answer="I need a journal level to check shrines."
        r.missing=["level"]
        return
    guide=source(s.snapshot,"quests").get("quests",{})
    with routes.catalog() as db:
        rows=db.execute("select e.id,e.name,e.editor,json_extract(p.state,'$.done')"+routes.JOIN+
            "where e.category='Daedric Quests' and e.type='quests' order by e.name",(s.turn.cid,)).fetchall()
    found=[]
    exclude="exclude completed" in (s.turn.question.lower()+" "+s.query)
    for key,name,ed,done in rows:
        g=guide.get(ed,{})
        check=re.match(r"Level (\d+)\b",g.get("requirements",""))
        if not check or g.get("id")!=key:
            r.missing.append(name+" level")
            continue
        gate=int(check[1])
        if gate>level or (exclude and done):continue
        found.append(f"• {name} · {gate}"+(" · recorded complete" if done else " · status unknown" if done is None else ""))
        r.cite(key,name,g["checksum"],"Local quest guide","Level requirement")
        r.fact("Minimum level",gate,"level")
        if not s.turn.hints:r.link("Open quest · "+name,"#quest/"+ed)
    r.answer=f"At journal level {level}, {len(found)} shrines meet the listed level requirement. Offerings, quest conditions and exceptions still apply.\n"+"\n".join(found)
    if r.missing:r.warnings.append("Missing requirements for "+str(len(r.missing))+" shrines.")
    if not exclude:r.suggestions=["Exclude completed quests"]


def find(s,r):
    q=s.query
    if re.search(r"\b(dies?|killed|death|kill)\b",s.turn.question.lower()):
        r.answer="I can’t confirm the consequences of this death. Essential status alone does not establish quest dependencies."
        r.missing=["documented dependency"]
        return
    if re.search(r"\b(enchanting|alchemy|spell effectiveness|fatigue penalty|leveled reward)\b",q) and re.search(r"\b(calculate|formula|how much|damage|effectiveness|penalty)\b",q):
        r.answer="I don’t have a reviewed Classic formula for this calculation. I can look up the relevant item or quest by name."
        r.missing=["reviewed mechanic"]
        return
    if "better reward" in q or "should i wait" in q:
        r.answer="Which quest do you mean? I need its reward tiers and your level to compare them. Hints keep outcomes hidden."
        r.missing=["quest","reward tiers"]
        return
    kind=next((k for word,k in [("quest","quests"),("npc","people"),("person","people"),("item","items"),("location","locations")] if q.startswith(word+" ")),"")
    text=re.sub(r"^(?:(?:please |can you |tell me about |what is |where is |who is |where can i find |find |show me |look up |search for |quest |npc |person |item |location |the quest |the location |what are )+)", "",q)
    text=re.sub(r"['’]s (?:schedule|hours|services|home|race|class|factions?)$","",text)
    if not text:return
    rows=search(s,r,text,kind)
    if not rows:return
    if len(rows)>1 or (norm(rows[0][1])!=norm(text) and rows[0][0].lower()!=text and norm(text) not in rows[0][3]):
        r.answer="Which record do you mean?\n"+"\n".join(f"{title} · {k} · {key}" for key,title,k,*_ in rows)
        r.suggestions=[x[0] for x in rows]
        for key,title,k,*_ in rows:r.cite(key,title,s.snapshot,"Index",k)
        return
    key,title,k,_,raw=rows[0]
    d=json.loads(raw)
    target=""
    if k=="pack":
        r.cite(key,title,d["revision"],"Imported reference",d["credit"])
        r.answer="Unverified excerpt · "+d["text"]
        return
    guide=k=="people" and "services" in d
    r.cite(key,title,str(d.get("rev") or s.snapshot),"Local People guide" if guide else "Atlas catalog",k)
    r.answer=title
    if k in ("locations","door"):
        r.answer+=" · "+" · ".join(str(d[x]) for x in ["category","city","world"] if d.get(x))
        if d.get("x") is not None and d.get("y") is not None:
            r.answer+=f"\n{'Entrance' if k=='door' else 'Marker'} at {d['x']}, {d['y']} in world coordinates."
            r.fact("X",d["x"],"world units");r.fact("Y",d["y"],"world units")
            if d.get("world")=="Cyrodiil":r.link("Show on map","#locations/"+quote(key,safe=""))
    elif k=="city":
        r.answer+=" · "+d["region"]
        r.link("Explore "+title,"#cities/"+quote(key,safe=""))
    elif k=="people":
        for name,value in [("Race",d.get("race")),("Class",d.get("job")),("City",d.get("city")),("Services",d.get("services")),("Affiliations",d.get("affiliations")),("Guide location",d.get("site")),("Hours",d.get("hours"))]:
            if s.turn.hints and name in ("Class","Affiliations"):continue
            if value:
                value=", ".join(value) if isinstance(value,list) else value
                r.answer+=f"\n{name} · {value}"
                r.fact(name,value)
        r.warnings.append("Guide locations and hours are not live observations.")
        if not d.get("hours"):r.missing.append("hours");r.answer+="\nSchedule unknown."
        if not s.turn.hints:
            if d.get("quests"):
                related=d["quests"][:8]
                r.answer+="\nQuest associations · "+", ".join(x["name"] for x in related)
                for x in related:
                    r.cite(x["id"],x["name"],str(d.get("rev")),"Local People guide","Association only")
            if d.get("story",{}).get("blurb"):
                r.answer+="\n"+d["story"]["blurb"][:490]
            e=d.get("essential",{})
            if e.get("label"):r.answer+="\n"+e["label"]+" "+(e.get("condition") or "")
            r.link("View person","#people/"+quote(key,safe=""))
        else:
            r.suggestions=["What happens if this NPC dies?"]
            r.warnings.append("Turn off Hints only to see quest associations and the full profile.")
        site=norm(d.get("site") or "").removeprefix("the ")
        matches=[place for place in source(s.snapshot,"doors").get("places",{}).values()
                 if place.get("pair") and place.get("city")==d.get("city")
                 and norm(place["name"]).removeprefix("the ")==site and place["world"]=="Cyrodiil"]
        if len(matches)==1:
            anchor=matches[0]
            r.cite(anchor["id"],anchor["name"],s.snapshot,"Atlas map","Guide location entrance")
            r.link("Show on map","#locations/"+quote(anchor["id"],safe=""))
    elif k=="quests":
        with routes.catalog() as db:
            row=db.execute("select state from userdb.progress where entity=? and character=?",(key,s.turn.cid)).fetchone()
        journal_ref(s,r)
        status=json.loads(row[0]).get("status") if row else None
        r.answer+=" · "+d["category"]+"\nJournal status · "+(status or "unknown").replace("_"," ")
        r.fact("Status",status)
        if not s.turn.hints:
            if row:
                recorded=json.loads(row[0])
                if recorded.get("stages"):
                    r.answer+="\nRecorded stages · "+", ".join(str(x) for x in list(recorded["stages"])[:12])
            g=source(s.snapshot,"quests").get("quests",{}).get(d["ed"],{})
            if g.get("id")==key:
                r.cite(key+"-guide",title,g["checksum"],"Local quest guide")
                for field in ("requirements","giver","objective","reward"):
                    if g.get(field):r.answer+="\n"+field.title()+" · "+g[field][:350]
            r.link("Open quest","#quest/"+quote(d["ed"],safe=""))
        else:r.warnings.append("Turn off Hints only and ask again for quest details.")
    else:
        r.answer+=" · "+d["category"]
        for name,value in d["info"].items():
            if isinstance(value,(float,int,str)) and len(str(value))<95:
                r.fact(name,value)
                r.answer+=f"\n{name} · {value}"


records=Provider("records","Catalog and guides",lambda q: True,find,("catalog",),limit_ms=8000)
progress=Provider("journal","Imported maxima and recorded progress",lambda q:bool(re.search(r"my (active |current |tracked )?(quests?|inventory|stats|level|health|magicka|fatigue|skills|collection)|^active quests|^inventory|my .+ skill$",q)),journal)
daedra=Provider("shrines","Daedric level gates",lambda q:"shrines" in q and ("level" in q or "daedric" in q),shrines)
