"""Classic spell costs using the default Oblivion game settings.

https://cs.uesp.net/wiki/Category:Spell_Cost
https://cs.uesp.net/wiki/Effective_Skill_Level
"""

import math


def player_source(editor, name, kind, vendors, flags=0):
    """Return positive evidence of player availability, or leave it unverified."""
    if kind != 0 or not name or any(t in editor.lower() for t in ("test", "deleted")):
        return None
    if "blessing" in name.lower() or editor.lower().startswith("altar"):
        return None
    if flags & 4:
        return "Starting spell"
    if vendors:
        return "Spell seller"
    if editor.startswith("DefaultPlayerSpell"):
        return "Starting spell"
    if editor.startswith("DLCTomeSpell"):
        return "Spell tome"
    if editor.lower().startswith(("mg05shockspell", "mg05fingerspell", "mg14rewardwizardsfury")):
        return "Quest reward"
    return None


def effect_base(unit, amount, seconds, area, target):
    if not math.isfinite(unit) or unit < 0:
        raise ValueError("Invalid effect cost")
    return (unit * 0.1 * max(1, amount ** 1.28) * max(1, seconds)
            * max(1, area * 0.15) * (1.5 if target == "Target" else 1))


def skill_factor(skill, luck):
    effective = min(100, max(0, skill - 20 + 0.4 * luck))
    return 0.2 + 1.2 * (1 - effective / 100)


def spell_cost(spell, skills, luck):
    """Return the scaled cost, or None when inputs are missing."""
    if luck is None or not skills or spell["kind"] != "Spell":
        return None
    if not spell["auto"]:
        skill = skills.get(spell["school"])
        return None if skill is None else math.floor(spell["cost"] * skill_factor(skill, luck))
    if not spell["effects"]:
        return None
    total = 0
    for effect in spell["effects"]:
        skill = skills.get(effect["school"])
        if skill is None or effect.get("baseCost") is None:
            return None
        total += max(1, math.floor(effect["baseCost"] * skill_factor(skill, luck)))
    return total
