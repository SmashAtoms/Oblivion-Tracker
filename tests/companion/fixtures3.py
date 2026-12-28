"""Freeze development labels and a separate provisional transfer set before scoring.
Raw research prompts remain in the verified private package."""
import sys,json,hashlib
from pathlib import Path
from atlas import routes
from atlas.companion.knowledge import source

# Each line is aligned with a block of ten numbered development prompts.
# Fields: expected intent / permitted subject or clarification / required proof / possible destinations.
labels="""
requirements/Azura/Azura/quest people items
level/Azura/Azura/items
time/Azura/Azura/items
offering/Glow Dust/Azura/items
seller/Glow Dust/Glow Dust/items people
stage/Mels Maryon/Azura/people quest
dlc/Azura/Azura/quest
seller/Glow Dust/Glow Dust/people items
objective/Azura/Azura/quest locations
artifact/Azura's Star/Blood of the Daedra/items
recipient/Fingers of the Mountain/Fingers of the Mountain/quest people
marker/Teekeeus/Fingers of the Mountain/quest people
branch/Earana/Fingers of the Mountain/quest people
optional/Fingers of the Mountain/Fingers of the Mountain/quest
survivors/The Killing Field/The Killing Field/quest items
reward/Chillrend/The Killing Field/quest items
failure/The Killing Field/The Killing Field/quest
clarify/A Brush with Death/quest/
clarify/quest/stage/
hint/quest/quest/
membership/Thieves Guild/Thieves Guild/quest
hours/Armand Christophe/People/people locations
fenced/Independent Thievery/Independent Thievery/quest people
fenced/Ongar/Independent Thievery/quest people
location/Ongar/People/people locations
mortality/A Stranger/essential/people locations
schedule/A Stranger/People/locations
advice/build/user/character
membership/Mages Guild/Mages Guild/quest
progress/recommendations/Journal/quest character
difficulty/leveling/Leveling/
major gains/Blade/Leveling/skills
minor/Athletics/Leveling/skills
attribute/Alchemy/Leveling/skills
bonus/attribute/Leveling/skills
level/major skills/Leveling/character
sleep/level/Leveling/
sleep/level/Leveling/
edition/Classic/Leveling/
roles/major skills/Last save/character
build/Conjuration/Magic Overview/character spells
armor/summon/Magic Overview/character
armor/Restoration/Magic Overview/character
race/Khajiit/Khajiit/character
cost/Magicka/inputs/spells
calculate/cost/inputs/
saved/Magicka/Last save/character
birthsign/Mage/Journal/character
advice/Restoration/user/character
armor/robes/Magic Overview/character
service/Conjuration/Trainers/people spells
cap/Alberic Litte/Conjuration Training/people
lessons/Conjuration/Trainers/
lessons/Blade/Trainers/
distance/trainer/origin/locations
distance/Bruma/People guide/locations people
map/trainer/entrance/locations
referral/Olyn Seran/Conjuration Training/people spells
cast/Faded Wraith/Conjuration Training/spells
seller/Conjuration/Atlas spells/spells
counter/Frost Atronach/Daedra/creatures
resistance/Frost Atronach/Daedra/creatures
variant/summon/variant/
known/fire spell/Last save/spells
weapon/Will-o-the-Wisp/Will-o-the-Wisp/creatures
disease/vampire/Vampirism/
unknown/attacker/live/
unknown/Fatigue/live/
loot/Frost Atronach/creature/creatures
variant/tome/variant/
clarify/ruin/marker/
explore/Vilverin/Vilverin/locations
zone/Vilverin/cell/locations
door/Wendesel/key/locations
placement/Welkynd/REFR/locations
remaining/Vilverin/REFR/locations
recharge/Varla/REFR/locations
statue/The Collector/The Collector/quest people
map/Vilverin/Vilverin/locations
route/Vilverin/cell/locations
trade/potions/Merchants/
alchemy/grapes/Alchemy/
alchemy/poison/Alchemy/
alchemy/effect/Alchemy/
recharge/bow/Enchanting/
reuse/Azura's Star/Azura's Star/items
capacity/soul/Enchanting/
recharge/blade/Enchanting/
craft/Spell Making/Spell Making/locations
craft/Frostcrag Spire/Frostcrag Spire/locations
inventory/character/Journal/character
equipment/weapon/equipped/character
variant/longswords/variant/items
weight/longswords/variant/items
arena/longswords/WEAP/items
reach/longswords/WEAP/items
estimate/Blade/Last save/items
encumbrance/capacity/inputs/
storage/chest/Containers/
quantity/lockpicks/Journal/character
ambiguity/Frostcrag Spire/Frostcrag Spire/
quest/Frostcrag Spire/Frostcrag Spire/quest
book/Frostcrag Spire/Frostcrag Spire/quest
altar/Frostcrag Spire/Frostcrag Spire/locations
dlc/Frostcrag Spire/plugin/
alternative/Mages Guild/Mages Guild/
dlc/Knights of the Nine/plugin/
world/Shivering Isles/worldspace/
distance/Bruma/worldspace/
return/entrance/entrance/locations
identity/A Stranger/People/locations
location/A Stranger/People/locations
source/A Stranger/People/
live/A Stranger/fresh/
map/A Stranger/entrance/locations
shorten/A Stranger/People/locations
diagnostic/turn/validator/
source/turn/evidence/
scope/character/Journal/
scope/session/memory/
""".strip().splitlines()

def freeze(d):
    qs=json.loads((d/"research/questions.json").read_bytes())
    assert len(labels)==len(qs)==120
    prior=[None,0,0,0,0,0,0,0,0,0,None,10,10,10,None,14,14,None,None,18,
           None,20,20,22,23,None,25,None,None,28,None,None,31,32,31,None,35,35,None,None,
           None,40,40,None,40,44,44,40,40,40,None,50,50,52,51,54,55,51,57,50,
           None,60,60,60,None,None,None,None,60,60,None,None,71,71,71,74,74,71,71,71,
           None,None,81,81,None,None,84,84,None,88,None,None,None,92,92,94,94,None,None,90,
           None,100,101,101,100,104,None,None,None,108,None,110,111,111,111,111,111,111,None,110]
    rows=[]
    for i,q in enumerate(qs):
        intent,subject,proof,allowed=labels[i].split("/")
        rows.append(dict(id=q["id"],intent=intent,permitted=subject,acceptable="clarify missing "+proof,required=proof,
                    forbidden=["unverified live identity","forced stage","guaranteed stock","assumed equipped","remaining loot inferred", "spoilers outside Full"],
                    prior=qs[prior[i]]["id"] if prior[i]!=None else None,context=q["scope"],actions=allowed.split(),review="provisional"))
    cases=[]
    for x in source(routes.snap().name,"quests")["quests"].values():
        if not (x['ed'].startswith(("Dark","FG","DB","MS","MQ")) and x.get("giver") and x.get("name") and x['name'].isascii() and len(x["name"])>8):continue
        if any(k in x['name'] for k in ("Killing Field","Collector","Fingers","Brush with Death")):continue
        cases.append(x)
    if len(cases)<50:raise ValueError(len(cases))
    hold=[]
    for i,x in enumerate(cases[:50]):
        for frame in [("Could you check the starting contact for {}?","giver"),("I’m trying to track down the quest {}. Where do I begin?","start")]:
            hold.append(dict(question=frame[0].format(x["name"]),cluster=x["ed"],intent=frame[1],permitted=x["id"],
                            required="Start",disclosure="full",actions=["quest","people"],forbidden=["auto-completion"]))
    for name,arr in (("dev",rows),("provisional",hold)):
        path=d/(name+"-locked.json")
        buf=json.dumps(arr,indent=2,ensure_ascii=False).encode()
        with path.open('xb') as out:out.write(buf)
        print(name,len(arr),hashlib.sha256(buf).hexdigest())

if __name__=="__main__":freeze(Path(sys.argv[1]))
