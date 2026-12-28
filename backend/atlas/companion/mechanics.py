"""Classic rules v1. Source revisions from the local February 2025 UESP archive."""
import math
import re
from .contracts import Provider


def bonus(n):
    if type(n) is not int or n < 0:
        raise ValueError("Expected a nonnegative gain count")
    return 1 + sum(n >= threshold for threshold in (1, 5, 8, 10))


def order(major, endurance, block_major, armor_major, sequence):
    if not 0 <= major < 10 or endurance < 0 or None in (block_major, armor_major):
        raise ValueError("Need both skill roles and an open interval")
    for skill in sequence:
        if major == 10:
            break
        major += {"Block":block_major, "Heavy Armor":armor_major}[skill]
        endurance += 1
    return major, endurance, bonus(endurance)


def casts(remaining):
    if not math.isfinite(remaining) or not 0 <= remaining <= 1000:
        raise ValueError("Check remaining XP")
    return math.ceil(remaining / 6)


def calculate(s, r):
    q = s.query
    if "conjuration" in q:
        r.cite("xp","Conjuration","3127180","Local UESP","Experience per valid cast")
        m = re.search(r"(?<![\d.-])(\d{1,3}(?:\.\d+)?) xp (?:left|remaining|to go)",q)
        r.fact("XP per valid cast",6,"XP",True)
        if not m:
            r.answer="Each successful Conjuration cast on a valid target gives 6 XP. How much XP is left until the next rank? The saved rank alone cannot tell me."
            r.missing=["remaining XP"]
            r.suggestions=["Conjuration with 25 XP left"]
        else:
            xp=float(m[1])
            n=casts(xp)
            r.answer=f"With {xp:g} XP remaining, you need {n} valid casts."
            r.steps=[f"Round {xp:g} ÷ 6 up to the next whole cast = {n}."]
            r.fact("Casts",n,"casts",True)
        return
    r.cite("level","Classic leveling","3159726","Local UESP","Attribute bonuses and the tenth major gain")
    if re.search(r"training (?:limit|sessions)|times can i train",q):
        r.answer="You can buy five training sessions per character level. I don’t know how many you’ve used."
        r.fact("Training limit",5,"sessions per level",True)
        return
    r.link("View skills","#character")
    r.fact("Eligibility",10,"major gains",True)
    r.suggestions=["Show the math","What if I train Heavy Armor first?","What about my build?"]
    if q.startswith("compare endurance"):
        major=re.search(r"\b(\d+) major gains",q)
        gains=re.search(r"\b(\d+) endurance gains",q)
        roles=[re.search(name+r" (major|minor)",q) for name in ("block","heavy armor")]
        r.missing=[name for name,match in zip(["major gains","Endurance gains","Block role","Heavy Armor role"],[major,gains,*roles]) if not match]
        if r.missing:
            r.answer="Please include "+", ".join(r.missing)+"."
            return
        m,e=int(major[1]),int(gains[1])
        if m>=10 or e>300:
            r.answer="Use an open interval with 0–9 major gains and 0–300 Endurance gains."
            return
        r.cite("inputs","Training scenario","1","User supplied")
        r.answer="Projected Endurance bonus for the gains you supplied. The tenth major gain closes this interval."
        for sequence in [["Block","Block","Heavy Armor"],["Heavy Armor","Block","Block"]]:
            x,y,z=order(m,e,roles[0][1]=="major",roles[1][1]=="major",sequence)
            line=f"{sequence[0]} first → +{z}, {x}/10 major, {y} Endurance gains."
            r.answer+="\n"+line
            r.steps.append(" → ".join(sequence)+" (stop at eligibility). "+line)
            r.fact(sequence[0]+" first",z,"bonus")
        return
    if not s.turn.demo or "my build" in s.turn.question.lower():
        roles=s.roles
        if roles:
            minor=[x for x in ("Block","Armorer","Heavy Armor") if x not in roles]
            r.answer=("Work on "+", ".join(minor)+" to build an Endurance bonus without advancing your major count. " if minor else "All three Endurance skills are major in this save. ")
            s.save_ref(r)
            r.fact("Major skills",", ".join(roles), timestamp=s.save["saved"])
        else:
            r.answer="Minor Endurance skills can build the bonus without advancing your level. Is Block major or minor for this character? I also need Heavy Armor’s role. "
            r.missing=["Block classification","Heavy Armor classification"]
        r.answer+="The bonus locks at ten major gains. Sleep to level up. To compare orders, enter your own values in this format.\nExample · Compare Endurance, 9 major gains, 8 Endurance gains, Block minor, Heavy Armor major."
        r.missing+=["major gains","Endurance gains"]
        r.suggestions=["Try the DEMO comparison","Find a Block trainer"]
        return
    a=order(9,8,False,True,["Block","Block"])
    b=order(9,8,False,True,["Heavy Armor","Block","Block"])
    r.cite("demo","DEMO training order","1","Example","9 major gains, 8 Endurance gains. Block minor, Heavy Armor major.")
    r.answer=(f"DEMO · Heavy Armor first locks in +{b[2]}. Two Block gains first secure +{a[2]}." if "heavy" in s.turn.question.lower() else
              f"DEMO · Raise Block twice first for +{a[2]} Endurance. Heavy Armor first would lock in +{b[2]}.")
    r.answer+=" Block is minor here. Heavy Armor is major. The tenth major gain locks the bonus. Sleep to take the level."
    r.steps=[f"Block twice → 8 + 2 = {a[1]} Endurance gains (+{a[2]}). Major progress stays at {a[0]}/10.",
             f"Heavy Armor first → 8 + 1 = {b[1]} (+{b[2]}), {b[0]}/10 major. Later gains count toward the next interval."]
    for name,v in [("Block first",a),("Heavy Armor first",b)]:
        r.fact(name,v[2],"bonus",True)


mechanics=Provider("classic","Leveling, training and spell XP",
    lambda q: bool(re.search(r"endurance|heavy armor first|demo comparison|level up|leveling|training (limit|sessions)|times can i train|conjuration.*(casts?|xp)|casts?.*conjuration",q)),calculate)
