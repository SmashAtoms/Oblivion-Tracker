"""Classic topic projections. Only scoped local IDs are offered to the UI."""
import re,json
from .. import routes,fieldbook
from . import intelligence as ai
from .contracts import Card
from .graph3 import walk,truth
from .knowledge import source,guides
from .trainers import trainer


def frost(d):
    f,q=d.f,d.q
    if "ice thing" in q or "drained" in q or "bandit" in q:
        f["unknown_enemy"]=True
        return d.reply("I can’t identify an attacker or a trap from a health or Fatigue change. What name appears in game?")
    if "summon" in q or "tome" in q or "spell book" in q:
        return d.reply("Summoned variants and spell books are separate records. Which exact summon or creature do you see?")
    row=d.node("creatures","Frost Atronach")
    if not row:return d.reply("I can’t verify that creature on this snapshot.")
    x=next(x for x in source(d.s.snapshot,"creatures")["creatures"] if (x.get("actor") or {}).get("id")==row["id"])
    effects={e["code"]:e["amount"] for a in x["actor"]["abilities"] for e in a["effects"]}
    if effects.get("RSFR")!=100 or effects.get("WKFI")!=50:return d.reply("The local effects differ from the reviewed variant.")
    d.offer(row,"View creature","Standard variant · frost resistance 100% · fire weakness 50%",True)
    d.r.fact("Resist Frost",100,"%")
    d.r.fact("Weakness to Fire",50,"%")
    d.cite("Daedra","Level disputed between guide and wiki")
    d.r.warnings.append("Encounter level omitted because the sources disagree.")
    return d.reply("Use fire against the standard Frost Atronach. It resists frost completely. I can’t identify a live attacker.","What if it’s a summon?")


def ruin(d):
    f,q=d.f,d.q
    place=d.node("locations","Vilverin")
    d.offer(place,"" if "statue" in q else "Show entrance","Ayleid ruin · exterior marker",True)
    d.cite("Vilverin")
    if not d.level or "without revealing" in q:
        return d.reply("Vilverin is an Ayleid ruin. The map can show its entrance without revealing the treasure.")
    if "statue" in q:
        if not d.full:return d.reply("The statue has a quest connection. Full knowledge reveals the recipient.")
        d.offer(d.node("quests","The Collector"),"Open The Collector","Collect Ayleid statues",True)
        d.offer(d.node("people","Umbacano"),"View Umbacano")
        d.cite("The Collector")
        return d.reply("Umbacano wants the Ayleid statues for The Collector.")
    if re.search("section|room|wendesel|route|key",q):
        return d.reply("I need a matched interior cell and a verified door or key. The exterior marker alone can’t establish your route.")
    if "stone" in q or "left" in q or "loot" in q or "after my last" in q:
        counts=dict(d.db.execute("select item,sum(count) from placements group by item"))
        if counts!={"0x191":20,"0x194":1}:return d.reply("The four-cell audit needs a new check.")
        d.r.cite("REFR","Vilverin • four cells",d.s.snapshot,"Winning Classic placements","1,393 references inspected")
        d.r.fact("Welkynd",20,"placed")
        d.r.fact("Varla",1,"placed")
        d.cite("P5","Published guide totals")
        return d.reply("I can’t tell how many remain in your save. Four cells contain 20 placed Welkynd Stones for Magicka and one Varla Stone for enchanted weapons. The guide reports 21 and two across its walkthrough. The scopes differ.","Who wants the statue?" if d.full else "Show Vilverin’s entrance")
    return d.reply("Vilverin is worth exploring for recharge stones. I can show the ruin’s entrance or check the documented placements.","How many stones are there?","Which stone recharges a weapon?")


def swords(d):
    q=d.q
    f=d.f
    light="light" in q or "weighs 5" in q
    arena="arena" in q and "not arena" not in q
    if not (arena or light or "standard" in q or "normal" in q) and not f.get("pair"):
        f["pair"]=["iron","steel"]
        return d.reply("Which longswords do you mean? There are two iron and three steel records, including Arena versions and a light steel one.","Compare standard longswords","Compare the light steel one")
    ids=(["0977D1","0977C3"] if arena else ["000C0C","18ABF7" if light else "0229BA"])
    if not re.search("standard|normal|light|arena|weighs 5",q) and len(f.get("pair",[""])[0])==6:ids=f["pair"]
    f["pair"]=ids
    with routes.catalog() as db:
        for i in ids:
            row=d.get("classic:oblivion.esm:"+i)
            obj=json.loads(db.execute("select payload from entities where id=?",(row["id"],)).fetchone()[0])
            v=obj["info"]
            d.offer(row,"View "+row["title"])
            d.r.fact("Base damage",v["Damage"],"points")
            d.r.fact("Weight",v["Weight"],"weight")
            d.r.comparison.append(dict(Weapon=row["title"],Form=i,Damage=str(v["Damage"]),Weight=str(v["Weight"]),Reach=str(v["Reach"])))
    a,b=d.r.comparison
    delta=lambda k:float(b[k])-float(a[k])
    d.r.cards.append(Card(kind="comparison",subject=" / ".join(ids),title="Iron vs steel",detail="Base values · condition and enchantments excluded",source=d.r.evidence[0].id))
    return d.reply(f"Steel changes base damage by {delta('Damage'):+g} and weight by {delta('Weight'):+g}. This steel variant weighs {b['Weight']}. Actual hit damage and the item you wield are unknown.")


def leveling(d):
    q=d.q
    skill=ai.skill_in(q) or d.f.get("skill","")
    if skill:d.f["skill"]=skill
    d.cite("Leveling","Classic")
    if "remaster" in q:return d.reply("These are Classic rules. I can’t transfer a Remastered leveling plan without checking the edition.")
    role="Your saved role is unknown."
    if "minor" in q:
        role=f"If {skill or 'that skill'} is minor as you say, those gains don’t advance your level."
        d.f["role"]="minor"
    elif skill and d.s.roles:
        d.s.save_ref(d.r)
        role=skill+" is "+("major" if skill in d.s.roles else "minor")+" in the save."
    d.f["leveling"]=True
    if "nine" in q or "9 major" in q:
        role="If nine gains were major in this interval, you need one more."
    return d.reply("In Classic, raise major skills ten times in total, then sleep. Waiting won’t count. "+role+" Minor gains can affect attribute bonuses. Current ranks don’t reveal your gain history.","What are my major skills?")


def service(d,live):
    q,f=d.q,d.f
    f["skill"]="Conjuration"
    d.cite("Conjuration Training")
    if re.search("merchant|buy|purchase|spells|seller",q) and "master" not in q:
        f["service"]="merchant"
        d.s.query="learn conjuration spells"
        ai.spells(d.s,d.r,f)
        return d.r,f
    if re.search("who teaches|teaches it|who can teach|how do i learn|^conjuration$",q) and "trainer" not in q:
        f["service"]="choice"
        return d.reply("Are you looking for a Conjuration skill trainer, a spell merchant, or an altar for making spells?","Find a Conjuration trainer","Find a spell merchant")
    f["service"]="training"
    match=re.search(r"\b(100|\d{1,2})\b",q)
    if match and not re.search("lessons|level ",q):f["training_rank"]=int(match[0])
    rank=f.get("training_rank",(d.s.save.get("magic") or {}).get("skills",{}).get("Conjuration"))
    if re.search("master|referr|proof|cast.*70|olyn",q):
        if not d.level:return d.reply("Ask a senior trainer about a referral. Master training has a separate demonstration.")
        d.offer(d.node("people","Olyn Seran"),"" if "cast" in q else "View Olyn Seran","Master training · referral required",True)
        d.offer(d.node("spells","Summon Faded Wraith"),"View spell","Expert · spell rank 75")
        return d.reply("At Conjuration 70 ask an advanced trainer for a referral to Olyn Seran. He needs a Faded Wraith demonstration. The ordinary Expert spell requires 75. A suitable scroll is an alternative.")
    if re.search("five|lessons|train again|before sleep",q):
        d.cite("Trainers")
        return d.reply("Five paid lessons per level are shared across all skills. I can’t verify how many you’ve already used.")
    if "alberic" in q and rank is not None:
        d.offer(d.node("people","Alberic Litte"),"View Alberic","Advanced · standard cap 70",True)
        return d.reply(("Alberic can train you up to 70." if rank<70 else "You’re at or above Alberic’s standard cap of 70.")+" Remaining lessons and access are unconfirmed.","What about master training?")
    city=re.search(r"\b(chorrol|bruma|bravil|leyawiin|anvil|skingrad|cheydinhal|imperial city)\b",q)
    if city:f["origin"]=city[0]
    if "show" in q or "on the map" in q:
        if f.get("trainer_id"):
            row=d.get(f["trainer_id"])
            d.offer(row,"","Documented training service",True)
            for path,_ in walk(d.db,row["id"],{"entrance"},d.level,{}):d.offer(d.get(path[0]["dst"]),"Show on map","Exterior entrance")
            return d.reply(row["title"]+" • "+guides(d.s.snapshot)[row["id"]]["site"]+". This is a documented location.")
    d.s.query="conjuration trainer "+("rank "+str(rank) if "training_rank" in f else "")+" "+f.get("origin","")
    nearest=bool(re.search("closest|closer|nearest|instead",q))
    if nearest and not f.get("origin"):
        return d.reply("Which city should I measure from? The position feed isn’t bound to this character.","From Chorrol instead","From Bruma instead")
    if nearest:d.s.turn=d.t.model_copy(update={"question":"closest"})
    trainer(d.s,d.r)
    ids=[x.id for x in d.r.evidence if x.provenance=="People guide"]
    f.pop("trainer_id",None)
    if len(ids)==1:f["trainer_id"]=ids[0]
    if ids:d.offer(d.get(ids[0]),"",guides(d.s.snapshot)[ids[0]].get("site") or "Scheduled service")
    d.r.suggestions=["Who is closest?","What about master training?"] if not nearest else ["Show that one on the map","What about master training?"]
    if "guild" in q or "join" in q:
        d.r.answer="The service record doesn’t establish a guild membership requirement."
        d.r.missing=["guild access"]
    return d.r,d.f


def branches(d):
    q,f=d.q,d.f
    if re.search("odiil|killing field|chillrend",q) or f.get("branch")=="sons" and re.search("lose|lost|reward|son|both|neither|one|save|fail",q):
        f["branch"]="sons"
        d.cite("The Killing Field")
        d.offer(d.node("quests","The Killing Field"),"Open quest","Outcome depends on survivors",True)
        result="A changed reward alone doesn’t establish quest failure."
        if d.full:
            d.offer(d.node("items","Chillrend"),"" if "save" in q else "View Chillrend","Conditional on both sons surviving")
            result+=" Normally both surviving earns Chillrend, one earns 150 gold and neither earns no reward. Reanimation is a separate exception."
        if not re.search("one|both|neither|two",q):result+=" How many sons survived?"
        return d.reply(result)
    if re.search("fingers of the mountain|teekeeus|earana|book.*chorrol|gave.*book|marker.*book",q) or f.get('branch')=='book' and re.search("arrow|marker|second|book",q):
        f["branch"]="book"
        d.cite("Fingers of the Mountain")
        d.offer(d.node("quests","Fingers of the Mountain"),"Open quest","Chorrol recommendation",True)
        if not d.level:return d.reply("Check who received the book before following the arrow.")
        if "second" in q:
            return d.reply("The second Fingers of the Mountain task is optional for the recommendation. Check the book recipient and journal first.")
        if "teekeeus" in q:
            d.offer(d.node("people","Teekeeus"),"View Teekeeus","Chorrol Mages Guild",True)
            return d.reply("After giving Teekeeus the book, the marker can persist even with the recommendation. The second task is optional. What does your journal say?")
        if "earana" in q:
            d.offer(d.node("people","Earana"),"View Earana","Alternative recipient",True)
            return d.reply("Earana’s route needs a separate journal check. Has Teekeeus asked you to recover the book?")
        return d.reply("Who received the book in Chorrol? The marker alone can’t verify your recommendation.","Teekeeus","Earana")
    if re.search("fenced|50 gold|special job|ongar|thieves guild|independent thievery",q) or f.get("branch")=="fence" and "bruma" in q:
        f["branch"]="fence"
        d.cite("Independent Thievery")
        d.offer(d.node("quests","Independent Thievery"),"" if "bruma" in q else "Open quest","Fenced value differs from carried gold",True)
        if not d.level:return d.reply("Check the fenced value in your journal. Gold in your pockets doesn’t show what you’ve fenced.")
        d.offer(d.node("people","Ongar the World-Weary"),"View Ongar","Fence in Bruma")
        return d.reply("The first target is 50 gold in stolen goods sold to a fence, not 50 carried gold. Try Ongar in Bruma, then report to Armand. What fenced total does your journal show?")
    if re.search("frostcrag|wizard.s tower|spell making|make.*spell|craft.*altar",q) or f.get("branch")=="tower" and re.search("altar|university|dlc|quest|tower|entrance|location|outside",q):
        f["branch"]="tower"
        d.cite("Frostcrag Spire")
        if "dlcfrostcrag.esp" not in d.plugins or "without dlc" in q:
            return d.reply("Without Wizard’s Tower, the Spire route is unavailable. Check Arcane University access through the Mages Guild recommendations.")
        if "quest" in q:
            d.offer(d.node("quests","Frostcrag Spire"),"Open quest","Wizard’s Tower • installed snapshot",True)
            return d.reply("The Frostcrag Spire quest is in this catalog."+(" Open Full knowledge to read its stages." if not d.full else ""))
        if re.search("altar|book|make|university|tower|dlc",q):
            return d.reply("Wizard’s Tower is enabled in this snapshot. The Arcane University and Frostcrag are separate spell-making paths."+(" Check the Memoirs and altar upgrades. I can’t verify activation." if d.level else " Check access first."),"Show Frostcrag entrance")
        if re.search("entrance|marker|location",q):
            kind="door" if "entrance" in q else "locations"
            d.offer(d.node(kind,"Frostcrag Spire"),"Show on map","Documented "+kind,True)
            return d.reply("Use the recorded "+("exterior entrance." if kind=="door" else "map marker."))
        return d.reply("Do you mean the Frostcrag Spire quest, the map marker, or the entrance?","Show Frostcrag entrance","I meant the quest")



def contextual(d,session,live):
    """Resolve ambiguous state and service requests before common NPC names."""
    q,f=d.q,d.f
    has=lambda pattern:re.search(pattern,q)
    if has("who works at|who runs the|shopkeeper (?:at|in|for)"):
        from .graph3 import rank
        choices=rank(d.db,q,d.level)
        for key in choices:
            row=d.get(key)
            if not row or row["kind"]!="people":continue
            for path,_ in walk(d.db,key,{"entrance"},d.level,{}):
                shop=d.get(path[-1]["dst"])
                if shop and shop["title"].lower() in q:
                    d.offer(row,"View "+row["title"],"Documented workplace",True)
                    d.offer(shop,"Show entrance","Exterior entrance")
                    return d.reply(row["title"]+" is listed at "+shop["title"]+". I can’t confirm their current position.")
        return d.reply("Which shop do you mean? I need a documented workplace and matching entrance.")
    if has("enchant.*again|refill.*bow|recharge.*weapon|soul fit|power up my sword|soul gem"):
        d.cite("Enchanting","Charge and capacity")
        if "soul" in q:return d.reply("Which soul size and gem capacity do you have? I can’t verify either from an item name alone.")
        return d.reply("You can recharge an enchanted weapon with a filled soul gem. Recharging restores charges without replacing the enchantment.")
    if has("how much.*left.*cast|cost.*heal|summon and heal|magicka.*enough"):
        d.cite("Magicka")
        vals={}
        for key,num in re.findall(r"\b(magicka|summon|heal)(?: costs?)?\s+(\d{1,5})\b",q):vals[key]=int(num)
        if len(vals)==3:
            result=vals["magicka"]-vals["summon"]-vals["heal"]
            d.r.cite("inputs","Stated costs","1","Player statement")
            d.r.fact("Balance",result,"Magicka",True)
            d.r.steps=[f"{vals['magicka']} − {vals['summon']} − {vals['heal']} = {result}"]
            return d.reply(f"Using those costs, you’d have {result} Magicka left." if result>=0 else f"You’re short by {-result} Magicka before regeneration.")
        return d.reply("What are your current Magicka and both displayed costs? I’ll subtract the summon and heal costs. Saved maximum Magicka doesn’t establish either cost.")
    if has("do i know.*fire spell|fire spells.*know"):
        owned=(d.s.save.get("magic") or {}).get("spells")
        if owned is None:
            d.r.missing=["imported spells"]
            return d.reply("I don’t have a saved spell list to check.")
        d.s.save_ref(d.r)
        hits=[x for x in fieldbook.spells() if x["id"] in owned and any(e.get("code")=="FIDG" for e in x.get("effects",[]))]
        for x in hits[:2]:d.offer(d.get(x["id"]),"View "+x["name"],x["rank"]+" · saved spell")
        return d.reply(("Saved fire spells include "+", ".join(x["name"] for x in hits[:3])+". Current castability is unknown.") if hits else "No matching fire spells appear in your last imported list.")
    if has("wisp") and has("weapon|sword|hurt"):
        d.cite("Will-o-the-Wisp")
        d.offer(d.node("creatures","Will-o-the-Wisp"),"View creature","Resists normal weapons",True)
        return d.reply("Will-o-the-Wisps resist normal weapons. Check your weapon type or use a damaging spell.")
    if has("vampire.*gutted mine|catch.*vampire"):
        d.cite("Vampirism")
        return d.reply("Vampires can transmit Porphyric Hemophilia. Check your active effects. I can’t confirm an infection from a location.")
    if has("this creature.s loot|that creature.s loot") and f.get("creature"):
        row=d.get(f["creature"])
        x=next((x for x in source(d.s.snapshot,"creatures")["creatures"] if (x.get("actor") or {}).get("id")==row["id"]),None)
        if x and x.get("wikiDrops"):
            d.cite("Creatures")
            return d.reply("Documented possible drops include "+", ".join(x["wikiDrops"][:3])+". Actual contents are unknown.")
    if has("my majors|my minor skills|my major skills|my birthsign|mage sign|my class"):
        d.s.query="my major skills" if "major" in q else q
        ai.character(d.s,d.r)
        return d.r,f
    if has("which guild|sneaky mage"):
        d.r.kind="Recommendation"
        d.cite("Mages Guild")
        d.cite("Thieves Guild")
        return d.reply("For spell access, start with the Mages Guild. For stealth jobs, consider the Thieves Guild. Which matters more to your build?")
    if has("city recommendation|recommendations.*miss|go straight to the arcane university"):
        d.cite("Join the Mages Guild")
        with routes.catalog() as db:
            rows=db.execute("select e.name,"+routes.DONE+routes.JOIN+"where e.type='quests' and (e.name like '% Recommendation' or e.editor='MG05Fingers')",(d.t.cid,)).fetchall()
        d.r.cite("journal","Recommendations",d.s.snapshot,"Journal")
        unknown=[name for name,done in rows if not done]
        return d.reply("Arcane University access depends on recommendations. Unconfirmed in the journal: "+(", ".join(unknown) or "none listed")+". This doesn’t confirm guild rank.")
    if has("finding the thieves guild|find the thieves guild"):
        d.cite("Thieves Guild")
        d.offer(d.node("quests","Finding the Thieves Guild"),"View quest","Joining the guild",True)
        return d.reply("Ask around the Imperial City Waterfront. The journal can help you check whether you’ve started the introduction.")
    if has("armand") and has("where|midnight"):
        actor=d.node("people","Armand Christophe")
        d.offer(actor,"View Armand","Schedule is not a live observation",True)
        p=guides(d.s.snapshot)[actor["id"]]
        return d.reply("The People guide lists "+p["site"]+". "+(p.get("hours") or "I can’t verify his midnight schedule."))
    if has("lockpick") and has("how many|left"):
        row=d.node("items","Lockpick")
        with routes.catalog() as db:
            unit=db.execute("select "+routes.UNITS+routes.JOIN+"where e.id=? and p.state is not null",(d.t.cid,row["id"])).fetchone()
        d.r.cite("journal","Lockpick quantity",d.s.snapshot,"Journal")
        d.r.fact("Lockpicks",unit[0] if unit else None)
        return d.reply(("Tracked quantity: "+str(unit[0])+"." if unit else "No quantity is recorded.")+" I can’t verify the current number in your pockets.")
    if has("chest|safe storage"):
        d.cite("Containers")
        return d.reply("Which container and location? Without an exact match I can’t establish whether it resets. Keep valuables elsewhere until confirmed.")
    if has("mix with|mixture|ingredient effect|sell cheap potions"):
        d.cite("Alchemy")
        if "sell" in q:return d.reply("Selling potions can fund training, but I can’t verify a buyer’s offer or your remaining lessons.")
        return d.reply("Ingredients need a matching usable effect. Which ingredients and effects does your Alchemy screen show? I won’t infer a recipe from a hidden effect.")
    if has("night eye|dark without a torch"):
        d.cite("Khajiit")
        return d.reply("Khajiit can use Eye of Night. I can’t confirm your active effects.")
    if has("wolves.*sleep|plus five|plus 5|athletics.*minor"):
        d.cite("Leveling")
        if "wolves" in q:return d.reply("Sleeping can take a pending level. Encounters can scale, but I can’t identify the exact wolf from the level change.")
        return d.reply("Minor skills can contribute to the governing attribute bonus. Ten relevant gains in the interval give +5. Current ranks alone don’t show which gains counted.")
    if has("map jump|far.*inside|last exterior|knights of the nine"):
        d.cite("Official Plug-ins" if "knights" in q else "Places")
        if "knights" in q:return d.reply("Which location? I need the marker’s source plugin before attributing it to Knights of the Nine.")
        return d.reply("An interior or another worldspace can’t be compared to Cyrodiil’s map coordinates. Give me a known exterior starting point.")
    if has("across the lake|is this ruin|i.m at the shrine|painter.s quest|entry optional|one hint"):
        return d.reply("Which place or quest is on your screen? I need the name and current journal entry to avoid guessing.")
    if has("just the house|show just|shorter version|previous hint") and f.get("actor"):
        actor=d.get(f["actor"])
        for path,_ in walk(d.db,actor["id"],{"entrance"},d.level,{}):
            row=d.get(path[-1]["dst"])
            d.offer(row,"Show on map","Documented entrance")
            return d.reply(row["title"]+" • documented entrance.")
