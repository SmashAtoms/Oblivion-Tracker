"""Join player-accessible summon spells to their actual Classic actors."""

import re

from atlas.fieldbook import fieldbook, spells, text_hash


# Merchant lists miss powers and the Spell Tomes exclusive. Other unsold
# effects include NPC practice spells and the 60-second PwSummonSkeleton
# (00000EA8), which is assigned only to skeletons and Bregor the Cremator.
_SOURCES = {
    "PwRaceDarkElfGuardian": "Dark Elves start with this racial power.",
    "DLCTomeSpellPrideOfHirstaang4Expert": "Read the Pride of Hirstaang Tome from the Spell Tomes add-on.",
    "SE07SeducerSpell": "Choose the Ritual of Dementia during Ritual of Accession.",
    "SE07SaintSpell": "Choose the Ritual of Mania during Ritual of Accession.",
    "SEPwSummonDarkSeducer": "Complete The Helpless Army as ruler of Mania.",
    "SEPwSummonGoldenSaint": "Complete The Helpless Army as ruler of Dementia.",
    "SEPwSummonFleshAtronach": "Complete Rebuilding the Gatekeeper.",
}


def _proof(wiki, title, row):
    return {
        "title": title,
        "revision": wiki[title][0],
        "sha": text_hash(row.strip()),
    }


def _spell_check(wiki, spell, seconds):
    """Check the spell ID and duration separately from the actor's HP."""
    if spell["editor"].startswith("SE"):
        title = "Shivering:Magic"
    elif spell["kind"] == "Power":
        title = "Oblivion:Powers"
    elif spell["vendors"]:
        title = "Oblivion:Conjuration Spells"
    else:
        title = "Oblivion:Spell Tomes"
    if title not in wiki:
        return None
    rid = spell["id"].split(":")[-1]
    for row in re.split(r"\|-|(?=\{\{OB Spell\b)", wiki[title][1]):
        if not re.search(r"(?:spellid=|\{\{ID\|)(?:00|xx)" + rid + r"\b", row, re.I):
            continue
        duration = re.search(r"Summon[^\n]*?\b(\d+) secs?\b", row)
        return {
            **_proof(wiki, title, row),
            "seconds": int(duration[1]) if duration else None,
            "match": int(duration[1]) == seconds if duration else None,
        }
    return None


def _scaled_check(wiki, actor):
    # The Summon overview uses actor level. The individual actor tables
    # express HP relative to the player and give the Scamp's +1 offset.
    title = "Oblivion:" + actor["kind"]
    if title not in wiki:
        return None
    actor_id = "00" + actor["id"].split(":")[-1]
    for row in wiki[title][1].split("\n|-"):
        if actor_id not in row:
            continue
        hp = re.search(
            r"(\d+)×\(?lvl([+-]\d+)?\)?\{\{Small\|Max:(\d+)\}\}",
            row.replace("<br>", ""),
        )
        if hp:
            offset = int(hp[2] or 0)
            return {
                **_proof(wiki, title, row),
                "offset": offset,
                "health": int(hp[1]),
                "maxHealth": int(hp[3]),
                "match": (
                    int(hp[1]) == actor["health"]
                    and offset == actor["level"]
                    and int(hp[3]) == actor["health"] * actor["maxLevel"]
                ),
            }
    return None


def _health_check(wiki, code, actors):
    title = "Oblivion:Summon"
    if title not in wiki:
        return None
    rows = wiki[title][1].split("|-")
    if code == "Z004":
        # The first tier's HP shares a cell with the header in this table.
        start = next((i for i, row in enumerate(rows) if "|Z004<br>" in row), None)
        if start is None:
            return None
        block = rows[start : start + 1 + len(actors)]
        if len(block) != 1 + len(actors):
            return None
        tiers = []
        for i, (entry, row) in enumerate(zip(actors, block[1:])):
            actor = entry["actor"]
            threshold = re.search(r"Level (\d+)", row)
            hp = re.search(
                r"\|(\d+)(?:×(?:\(\{\{Lvl\}\}-(\d+)\)|\{\{Lvl\}\}))?\s*$",
                block[0] if i == 0 else row,
                re.M,
            )
            if not threshold or not hp:
                return None
            tiers.append(
                {
                    "min": int(threshold[1]),
                    "health": int(hp[1]),
                    "scaled": "×" in hp[0],
                    "match": (
                        int(threshold[1]) == entry["min"]
                        and actor["name"] in row
                        and int(hp[1]) == actor["health"]
                        and ("×" in hp[0]) == actor["scaled"]
                        and (not actor["scaled"] or actor["level"] == -int(hp[2] or 0))
                    ),
                }
            )
        return {
            **_proof(wiki, title, "|-".join(block)),
            "tiers": tiers,
            "match": all(t["match"] for t in tiers),
        }
    actor = actors[0]["actor"]
    for row in rows:
        if not re.search(r"\|\s*" + re.escape(code) + r"\s*\|", row):
            continue
        raw = row.partition("||")[2].strip().split("\n", 1)[0].strip()
        hp = re.fullmatch(r"(\d+)(?:\s*×lvl<br>Max:\s*(\d+))?", raw)
        check = _proof(wiki, title, row)
        if hp is None:
            return {**check, "match": None}
        health = int(hp[1])
        cap = int(hp[2]) if hp[2] else None
        # NPC_ actors (e.g. Dremora) have auto-calculated stats. Preserve the
        # listed value for reference without claiming an independent match.
        match = None
        if actor["health"] is not None:
            match = health == actor["health"] and (
                (cap is None and not actor["scaled"])
                or (actor["scaled"] and cap == health * actor["maxLevel"])
            )
            if actor["scaled"]:
                check["scaling"] = scaling = _scaled_check(wiki, actor)
                match = match and (scaling["match"] if scaling else None)
        return {**check, "health": health, "maxHealth": cap, "match": match}
    return None


def _prima_check(report, printed, spell, seconds):
    """Verify duration separately from the fieldbook's name and rank match."""
    proof = dict(report["spellChecks"][spell["id"]])
    if spell["kind"] != "Spell":
        return proof

    # In the Isles table the first column repeats the family name. The
    # effect column identifies the actual summoned variant. Its four 25s
    # Flesh Atronach rows are for Zealots, distinct from the 120s power.
    name = re.escape(spell["name"].replace("~", ""))
    if spell["editor"].startswith("SE"):
        page = 328
        pattern = rf"^Summon (?:Hunger|Shambles) (\w+) Self {name} \((\d+) seconds\)"
    elif spell["editor"] == "DLCTomeSpellPrideOfHirstaang4Expert":
        page = 494
        pattern = rf"^{name} Conjuration (\w+) .*\n.*\nSummon Bear for (\d+)sec on Self"
    else:
        page = spell["page"]
        pattern = rf"^{name} (\w+) Self Summons .*? for (\d+) seconds"
    if not page:
        return proof
    expected = report["pages"].get(str(page))
    if spell["page"]:
        proof.update(page=page, pageSha=expected)
    if not printed or page not in printed:
        return proof
    if text_hash(printed[page]) != expected:
        raise ValueError(f"Prima spell table changed on page {page}")
    row = re.search(pattern, printed[page], re.M)
    if row:
        proof.update(
            page=page,
            pageSha=expected,
            rowSha=text_hash(row[0]),
            rank=row[1],
            seconds=int(row[2]),
            checked=row[1] == spell["rank"],
            match=row[1] == spell["rank"] and int(row[2]) == seconds,
        )
    return proof


def summons(x, wiki, printed=None):
    """Use the magic effect's target, never a name match to a wild creature."""
    report = fieldbook()["report"]
    result = []
    for spell in spells():
        source = _SOURCES.get(spell["editor"], "")
        if not spell["vendors"] and not source:
            continue
        for effect in spell["effects"]:
            code = effect["code"]
            if code in x["summons"]:
                targets = [(x["summons"][code], 1)]
            elif code in x["summonLists"]:
                targets = sorted(x["summonLists"][code], key=lambda pair: pair[1])
            else:
                continue
            actors = [
                {"min": level, "actor": x["creatures"][rid]} for rid, level in targets
            ]
            creature = {"Z002": "Ghost", "Z004": "Flesh Atronach"}.get(
                code, actors[0]["actor"]["name"]
            )
            if code == "ZSKE":
                source = "Starting spell if Conjuration is a major skill."
            prima = _prima_check(report, printed, spell, effect["seconds"])
            result.append(
                {
                    **{
                        key: spell[key]
                        for key in (
                            "id",
                            "kind",
                            "rank",
                            "cost",
                            "auto",
                            "vendors",
                        )
                    },
                    "name": spell["name"].replace("~", ""),
                    "page": prima.get("page"),
                    "code": code,
                    "seconds": effect["seconds"],
                    "creature": creature,
                    "actors": actors,
                    "source": source,
                    "checks": {
                        "uesp": _health_check(wiki, code, actors),
                        "spell": _spell_check(wiki, spell, effect["seconds"]),
                        "prima": prima,
                    },
                }
            )
    return result
