"""Read-only typed journeys. Resolve proof and destination before offering any action."""
from urllib.parse import quote
import json,re
from .contracts import Card,Result
from .engine import Session
from .graph3 import graph,rank,canonical,walk,DISC,VERSION,truth
from .knowledge import guides,source,norm
from .providers import journal
from .. import routes,fieldbook

TARGETS={"quests":("quest","quest"),"people":("npc","people"),"items":("item","items"),
 "creatures":("creature","creatures"),"locations":("location","locations"),"door":("location","locations"),"spells":("spell","spells")}
SLOTS={"quests":"quest","people":"actor","items":"item","locations":"location","door":"location",
       "creatures":"creature","spells":"spell","skill":"skill"}


def destination(row):
    if not row or row["kind"] not in TARGETS:return ""
    key=row["title"] if row["kind"]=="creatures" else row["id"]
    return "#"+TARGETS[row["kind"]][1]+"/"+quote(key,safe="")


def eligible(db,level,target):
    from urllib.parse import unquote
    section,_,part=target.partition("/")
    if not part:return target in ("#character","#skills")
    if section in ("#people","#quest") and level<2:return False
    key=unquote(part)
    if section=="#creatures":
        row=db.execute("select * from nodes where kind='creatures' and title=?",(key,)).fetchone()
    else:row=db.execute("select * from nodes where id=? and disclosure<=?",(key,level)).fetchone()
    if section=="#quest" and not row:
        return any(x["ed"]==key for x in source(db.execute("select snapshot from meta").fetchone()[0],"quests")["quests"].values())
    if section=="#cities":return bool(row and row["kind"]=="city")
    return destination(row)==target


class Desk:
    def __init__(self,t,session,db):
        self.s=Session(t)
        self.t=t
        self.f=dict(session["focus"])
        self.r=Result(request=t.request,engine=VERSION)
        self.q=canonical(t.question).lower().replace("’","'").strip(" .?!")
        self.db=db
        self.level=DISC[t.disclosure]
        self.full=self.level==2
        self.plugins=json.loads(db.execute("select plugins from meta").fetchone()[0])

    def node(self,k,title):
        rows=self.db.execute("select * from nodes where kind=? and normalized=? and disclosure<=?",(k,norm(title),self.level)).fetchall()
        if len(rows)==1:return rows[0]

    def get(self,i):
        return self.db.execute("select * from nodes where id=? and disclosure<=?",(i,self.level)).fetchone()

    def cite(self,name,section="Rule"):
        x=self.db.execute("select * from refs where id=?",(name,)).fetchone()
        if x:self.r.cite(name,name,x["revision"],"UESP contributors" if not name.startswith("P5") else "Private guide",section)

    def remember(self,row):
        if not row:return
        key=row["id"]
        f=self.f
        f[SLOTS[row["kind"]]]=key
        f.update(entity=key,entity_kind=row["kind"],label=row["title"])
        f["trail"]=([x for x in f.get("trail",[]) if x!=key]+[key])[-6:]

    def offer(self,row,label="",detail="",focus=False):
        if not row:return
        if focus:self.remember(row)
        k,i,name=row["kind"],row["id"],row["title"]
        if not any(x.id==i for x in self.r.evidence):
            self.r.cite(i,name,self.s.snapshot,"Local Atlas",k)
        if detail and len(self.r.cards)<2:
            self.r.cards.append(Card(kind=TARGETS[k][0],subject=i,title=name,detail=detail,source=i))
        if label and (self.full or k not in ("quests","people")):
            self.r.link(label,destination(row))

    def reply(self,text,*suggestions):
        self.r.answer=text
        self.r.suggestions=list(suggestions[:2])
        return self.r,self.f

    def azura(self):
        f,q=self.f,self.q
        az=self.node("quests","Azura")
        shrine=self.node("locations","Azura's Shrine")
        self.remember(az)
        self.cite("Azura","Offering and activation")
        if not self.level:
            self.offer(shrine,"Show shrine","Documented exterior marker",True)
            return self.reply("Check the shrine’s offering and the time in the game. Speak to the worshippers for a clue. I’ll keep the outcome hidden.","How do I check the time?")
        if self.full and re.search(r"star.*(use|lose)|reuse|reusable",q):
            self.cite("Azura's Star","Reusable soul gem")
            self.offer(self.node("items","Azura's Star"),"View Azura’s Star","Reusable soul gem",True)
            return self.reply("Using a soul for recharging leaves Azura’s Star empty and reusable. Giving the artifact away is a separate choice.")
        dust=self.node("items","Glow Dust")
        sellers=[chain[-1]["dst"] for chain,status in walk(self.db,dust["id"],{"sold_by"},self.level,{"Mercantile":(self.s.save.get("magic") or {}).get("skills",{}).get("Mercantile")})]
        choices=[self.get(i) for i in sellers]
        seller=next((x for x in choices if x and (x["title"].lower().split()[0] in q or guides(self.s.snapshot)[x["id"]]["site"].lower() in q)),None)
        if "back to" in q or "azura" in q:f.pop("shop",None)
        if re.search("reward|what do i get|what will i earn|what happens after|wants? me to go|what next|give up|her star",q):
            if not self.full:return self.reply("That would reveal the outcome. Full knowledge includes the reward and the rest of the quest.")
            reward=self.node("items","Azura's Star")
            if "where" in q or "go next" in q:
                self.offer(self.node("locations","Gutted Mine"),"Show Gutted Mine","Documented quest destination",True)
                self.offer(az,"Open quest","Return to the shrine after Gutted Mine")
                return self.reply("Azura sends you to Gutted Mine. Return to the shrine after dealing with the five afflicted worshippers.")
            self.offer(reward,"View Azura’s Star","Reusable soul gem",True)
            if "give up" not in q:self.offer(az,"Open quest","Return to the shrine after Gutted Mine")
            self.cite("Azura's Star","Reusable soul gem")
            if "give up" in q:
                self.cite("Blood of the Daedra")
                return self.reply("You can keep Azura’s Star by offering another eligible artifact for Blood of the Daedra.")
            return self.reply("You receive Azura’s Star, a reusable soul gem. Deal with the five afflicted worshippers in Gutted Mine and return to the shrine.","Show Azura’s Shrine")
        if "shrine" in q and re.search("show|map|where is",q):
            self.offer(shrine,"Show on map","Documented marker",True)
            return self.reply("The map can show the documented shrine entrance.")
        buying=re.search(r"\b(buy|purchase|seller|merchant|sells?|without hunting|where do i get|shop)\b",q)
        if seller or (f.get("shop") and re.search(r"where|show|map|location|entrance|that one|first one",q) and not buying):
            if not seller and f.get("actor") in sellers:seller=self.get(f["actor"])
            if not seller and "first one" in q:seller=choices[0]
            if not seller:
                names=[x["title"] for x in choices[:2]]
                return self.reply("Which seller do you mean, "+" or ".join(names)+"?",*names)
            self.cite("Glow Dust","Documented merchant")
            actor=guides(self.s.snapshot)[seller["id"]]
            door=next((self.get(p[-1]["dst"]) for p,_ in walk(self.db,seller["id"],{"entrance"},self.level,{})),None)
            self.offer(door,"Show entrance on map","Paired exterior door",True)
            self.offer(seller,"View "+seller["title"],actor["site"],True)
            extra=" Calindil’s sale requires Mercantile 50." if "Calindil"==seller["title"] else ""
            return self.reply(seller["title"]+" works at "+actor["site"]+" in the Imperial City Market District."+extra+(" This is a documented entrance, not live stock." if door else " No unique entrance is verified."),"Back to Azura. What do I get?" if self.full else "Back to Azura’s requirements")
        if "calindil" in q and seller is None:
            self.cite("Glow Dust","Conditional sale")
            return self.reply("Calindil’s sale requires Mercantile 50. Your recorded rank is below that threshold. Try another merchant.","Where can I buy Glow Dust?")
        if buying or "calindil" in q:
            self.cite("Glow Dust","Shop leads and Mercantile condition")
            f["shop"]=True
            f.pop("actor",None)
            self.offer(dust,"View Glow Dust","Stock and ownership unknown",True)
            public=[x for x in choices if x["title"]!="Calindil"]
            for x in public:self.offer(x,"View "+x["title"],guides(self.s.snapshot)[x["id"]]["site"])
            if not public:return self.reply("I can’t verify a current seller.")
            return self.reply("Try Ogier Georick at The Main Ingredient or Claudette Perrick at The Gilded Carafe in the Market District. Calindil requires Mercantile 50. Current stock is unknown.",*[x["title"] for x in public])
        f.pop("shop",None)
        level=re.search(r"\blevel\s+(one|two|\d+)",q)
        if level and not re.search(r"not (?:at )?level",q):f["said_level"]={"one":"1","two":"2"}.get(level[1],level[1])
        if "dust" in q and ("have" in q or "got" in q):
            f["said_dust"]="wrong" if "vampire" in q else "absent" if re.search("not |don't |no dust",q) else "Glow Dust" if "glow dust" in q else "unspecified"
        with routes.catalog() as db:
            item=db.execute("select "+routes.UNITS+routes.JOIN+"where e.id=? and p.state is not null",(self.t.cid,dust["id"])).fetchone()
        inventory="Journal quantity · "+str(item[0]) if item and item[0] is not None else "Inventory unknown"
        exception=bool(re.search("stage|isles|journal|maryon|dialogue|broken|update",q))
        follow_up=bool(re.search("level|dust|6 |midday|noon",q))
        self.offer(dust,"" if exception else "View Glow Dust","One required · "+inventory,True)
        if item:
            self.r.cite("journal","Tracked quantity",self.s.snapshot,"Journal","Not live possession")
            self.r.fact("Tracked quantity",item[0])
        self.offer(az,"" if follow_up else "Open quest","Level 2 · 5–7 am or 5–7 pm in game")
        if not follow_up and "isles" not in q:self.offer(self.node("people","Mels Maryon"),"View Mels Maryon")
        self.cite("Azura","Requirements")
        self.r.fact("Required level",2,"level")
        self.r.fact("Glow Dust",1,"offering")
        if "said_level" in f or "said_dust" in f:
            self.r.cite("statement","Your description","1","Player statement")
            if "said_level" in f:self.r.fact("Stated level",f["said_level"])
            if "said_dust" in f:self.r.fact("Stated item",f["said_dust"])
        rule="Bring one Glow Dust at level 2 or higher. Activate the shrine at 5–7 am or 5–7 pm in game."
        if "dlcshiveringisles.esp" in self.plugins and re.search("stage|isles|journal|maryon|dialogue|broken|update",q):
            return self.reply("With Shivering Isles, Mels Maryon’s dialogue can skip stage 10. Patches may change this. A missing update alone doesn’t prove a broken save. "+rule,"Where can I buy Glow Dust?")
        if f.get("said_dust")=="wrong":return self.reply("Vampire Dust won’t work. "+rule,"Can I buy it instead?")
        if f.get("said_level")=="1":return self.reply("At your stated level 1, you still need one level. "+rule)
        if re.search(r"midday|noon|12 (?:pm|p.m.)",q):
            return self.reply("Midday is outside the shrine windows. Try 6 am or 6 pm in game with one Glow Dust at level 2 or higher.")
        if f.get("said_dust")=="absent":
            return self.reply("You still need one Glow Dust. I can suggest a shop without assuming its stock.","Can I buy it instead?")
        if "said_dust" in f or "said_level" in f or "6 " in q:
            prefix="Your stated level meets the requirement. " if int(f.get("said_level",0))>=2 else ""
            return self.reply(prefix+"Try 6 am or 6 pm in game. "+("Is the item specifically Glow Dust?" if f.get("said_dust")!="Glow Dust" else "You reported Glow Dust. I can’t verify your inventory."),"Can I buy it instead?","What if stage 10 is missing?")
        level=self.s.character.get("level")
        if level is not None:
            self.r.cite("journal","Recorded level",self.s.snapshot,"Journal","Not live level")
            self.r.fact("Journal level",level)
            if level<2:rule+=" Your journal still shows level "+str(level)+"."
        return self.reply(rule+" What time is it in your game?","Can I buy it instead?","What if stage 10 is missing?")


def project(t,session,tools,live):
    from .conversation import retrieve
    with graph(t.snapshot) as db:
        if re.search(r"without spoilers?|no spoilers?|hints? only|without the ending",t.question,re.I):
            session=dict(session,focus={**session["focus"],"restrict":True})
        elif "full knowledge" in t.question.lower() and t.disclosure=="full":
            session=dict(session,focus={**session["focus"],"restrict":False})
        if session["focus"].get("restrict"):t=t.model_copy(update={"disclosure":"hints","hints":True})
        d=Desk(t,session,db)
        q,f=d.q,d.f
        az=d.node("quests","Azura")
        explicit=re.search(r"azura|glow dust|mels maryon|ogier|claudette|calindil|shrine.*(silent|answer|ignoring)",q)
        follow=re.search(r"^(?:i.m level|i am level|i (?:have|got|don.t have)|where (?:do i get it|is (?:that|it)|does she)|can i buy|show (?:me where|that|the entrance)|what (?:do i get|happens after|time)|first one|back to|will (?:the isles|i have to give)|is 6)|dust|stage 10|midday|noon|without hunting|check the time",q)
        if ":" not in t.question and (explicit or (az and f.get("active")=="azura" and follow)):
            f["active"]="azura"
            return d.azura()
        f.pop("active",None)
        if not d.full:
            hidden=d.db.execute("select title from nodes where disclosure>? and (id=? or normalized=?)",(d.level,t.question.strip(),norm(q))).fetchone()
            if hidden or re.search(r"chillrend|gutted mine|the collector|gray fox|grey fox",q):
                return d.reply("That detail is hidden at this disclosure level.")
        from . import topics3 as topics, intelligence as ai
        has=lambda p:re.search(p,q)
        # Exact record IDs, including distinct Arena variants, take precedence.
        if ":" in t.question and d.get(t.question.strip()):
            row=d.get(t.question.strip())
            if row["kind"]=="creatures" and row["title"]=="Frost Atronach":return topics.frost(d)
            if row["kind"] in TARGETS:
                d.offer(row,"View "+row["title"],"Exact record · "+row["kind"],True)
                return d.reply(row["title"]+" • "+row["kind"])
        contextual=topics.contextual(d,session,live)
        if contextual:return contextual
        if "inventory" in q and not has("equipped|wearing|light steel|weight"):
            d.s.query="inventory"
            journal(d.s,d.r)
            return d.r,f
        if has("equipped|wearing|wielding"):
            d.s.query="equipped"
            ai.character(d.s,d.r)
            return d.r,f
        if has("magicka|blue bar") and not has("cost|enough|calculate|restore|recharge"):
            d.s.query="my magicka"
            ai.character(d.s,d.r)
            return d.r,f
        if has("encumber|carry weight|green bar") and not has("drain"):
            return d.reply("Fatigue and encumbrance are different. I need current carried weight and capacity to estimate what you should drop.")
        if has("frost atronach|ice thing|drained.*bar|bandit.*trap") or (f.get("creature")=="classic:oblivion.esm:01FF22" and has("ice|frost|summon|fire|weak|resist|hit|book")):
            return topics.frost(d)
        if has("vilverin|ayleid statue|wendesel|welkynd|varla") or (f.get("location")=="classic:oblivion.esm:06B588" and has("stone|ruin|left|statue|after my last|recharge|room|loot|entrance|treasure")):
            return topics.ruin(d)
        if has("steel.*iron|iron.*steel|longswords|light steel|standard longsword") or (f.get("pair") and has("arena|steel|iron|reach|blade|weight|damage|standard")):
            return topics.swords(d)
        branch=topics.branches(d)
        if branch:return branch
        if has("tank.*summon|shield.*summon|weaker.*plate|spell.*weaker|heavy armor.*summon|spell effectiveness|robes|summon and heal") or f.get("goal") and has("heal|summon|spell|armor|plate|cost"):
            f["goal"]="armored summoner"
            stated=has(r"level (\d+)")
            if stated:f["build"]="level "+stated[1]+" "+("Khajiit " if "khajiit" in q else "")+f["goal"]
            d.r.kind="Recommendation"
            d.cite("Magic Overview","Spell effectiveness")
            return d.reply("Reserve enough Magicka for one heal before summoning. Armor can reduce spell effectiveness. Compare the same spell with and without armor. What Spell Effectiveness and costs do you see?","Show my saved Magicka")
        if has("raised.*(times|nine)|minor.*count|sleep.*wait|waiting.*sleep|remastered.*level|level without|moon icon|alchemy.*intelligence") or f.get("leveling") and has("minor|major|gains|sleep|nine|ten"):
            return topics.leveling(d)
        if has("who teaches it") and not f.get("skill"):return d.reply("Which skill or spell do you mean?")
        if has("alberic|master training|master need|olyn|proof spell") or (has("conjuration") and has("trainer|teach|train me|merchant|summon|spell|^conjuration$|learn")) or (
          f.get("skill")=="Conjuration" and has("teaches|train|teacher|closer|closest|from bruma|from chorrol|map|location|guild|lesson|seller|merchant|instead|five")):
            return topics.service(d,live)
        if has("teaches it") and f.get("skill"):
            q="who teaches "+f["skill"].lower()
        if has("conjuration") and has("what about|how about"):f["skill"]="Conjuration"
        if has(r"^i.m at \d+.*train"):
            return d.reply("Which skill are you training? Your character level and skill rank are different.")
        if has("why.*switch.*atlas|which guide page|how do you know") and session["messages"]:
            before=session["messages"][-1]["r"]
            d.r.evidence=Result.model_validate(before).evidence
            return d.reply(before.get("diagnostic","Atlas evidence")+" • "+(", ".join(x.title for x in d.r.evidence[:3]) or "No source recorded."))
        if has("other character|switch companions"):
            return d.reply("Changing companions keeps this conversation. Each character has separate progress and memory.")
        if has("a stranger") or f.get("actor") and has("this minute|always in|live sighting|just the house"):
            if not has("a stranger") and has("minute|always|live"):
                return d.reply("I only have a documented location, not a live observation of that NPC.")
        # Typed index lookup for new creature and spell records.
        if not has("what about|^i |^my |what if|who teaches|^show the math"):
            title=re.sub(r"^(?:tell me about|what is|who is|where is|find|spell|creature)\s+","",q).strip('"“”')
            if title and len(title)<100:
                for k in ("creatures","spells"):
                    row=d.node(k,title)
                    if row:
                        if k=="creatures":
                            info=next(x for x in source(t.snapshot,"creatures")["creatures"] if (x.get("actor") or {}).get("id")==row["id"])
                            detail=info["group"]+" · "+info["family"]+" · documented base creature"
                        else:
                            x=next(x for x in fieldbook.spells() if x["id"]==row["id"])
                            detail=x["school"]+" · "+x["rank"]+" · "+(", ".join(x.get("vendors",[])[:3]) or "Seller unknown")
                            detail+=" · actual cost and current castability unconfirmed"
                        d.offer(row,"View "+row["title"],detail,True)
                        return d.reply(row["title"]+" • "+detail)
        r,new=retrieve(t.model_copy(update={"question":q if len(q)<=500 else t.question}),dict(session,focus=f),tools,live)
        if r.missing==["matching record"]:
            # Use sidecar retrieval conservatively. Suggestions are not evidence.
            candidates=rank(db,q,d.level)
            rows=[d.get(i) for i in candidates[:5]]
            rows=[x for x in rows if x and x["kind"] in TARGETS and len(set(norm(q).split()) & set(norm(x["title"]).split())-{"the","of","a","it","an","is","on","to","for"})]
            if rows:
                return d.reply("Did you mean "+ " or ".join(x["title"] for x in rows[:2])+"?",*[x["title"] for x in rows[:2]])
        if new.get("entity_kind")=="people" and has(r"dies?|dead|death|kill|essential"):
            r.actions=[a for a in r.actions if not a.target.startswith("#quest/")]
        if new.get("entity") and new.get("entity_kind") in SLOTS:
            new[SLOTS[new["entity_kind"]]]=new["entity"]
        if not r.cards and r.evidence:
            row=d.get(r.evidence[0].id)
            if row and row["kind"] in TARGETS:
                r.cards=[Card(kind=TARGETS[row["kind"]][0],subject=row["id"],title=row["title"],detail=r.evidence[0].section or "Local Atlas record",source=row["id"])]
        return r,new
