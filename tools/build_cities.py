"""Build private city guides and the extended people index, independent of saves.
Run with PYTHONPATH=backend and the checked UESP archive directory as input.
"""

import argparse
import json
from collections import defaultdict
from contextlib import ExitStack, closing
from pathlib import Path
import re
import zlib

from PIL import Image
from atlas.catalog import current, verify, read, source_connection
from atlas.config import PROJECT, canonical, sha, digest
from atlas.fieldbook import (
    Records,
    check_sources,
    game,
    fieldbook,
    book,
    pages as guide_pages,
    text_hash,
    EXPECTED,
)
from atlas.tes4 import identity, u32

if __package__:
    from .build_people import clean, fields, formids
else:
    from build_people import clean, fields, formids

CHECKS = {
    "places25.json": "fe574dd9f5271ed887b5607841fb205e55722697a727b8b6bef4abca6bcbe58b",
    "images18.json": "4933c9dae1bafa2badd38b5f44b9f4068934b61886db89796eec13cda07ee778",
    "cityimgs14.json": "bbb1f9737c0e2ccc786ae0190e941bdf1404517fca0c7d603690ede5878bc21f",
}
TOWNS = {
    "Anvil": (
        "Gold Coast",
        "Explore the harbor south of the walls. The guild halls are in town, while the castle sits across the water.",
        "Look underwater off the western coast near the small island for Fin Gleam.",
    ),
    "Bravil": (
        "Nibenay Valley",
        "Wooden walkways connect the neighborhoods along the river. Visit the castle across the water or ask at the Mages Guild about Illusion.",
        "The Lucky Old Lady statue near the north gate offers a blessing.",
    ),
    "Bruma": (
        "Jerall Mountains",
        "Snow covers this northern city below the Skyrim border. The chapel and guilds are inside the walls, with Cloud Ruler Temple farther north.",
        "Find the Fighters Guild for training and the Hammer and Axe for equipment.",
    ),
    "Cheydinhal": (
        "Valus Mountains",
        "Cross the river between the western shops and the eastern residential streets. Look north for the castle.",
        "Ask around the inns about a missing painter. The abandoned house is tied to the Dark Brotherhood.",
    ),
    "Chorrol": (
        "Great Forest",
        "The Great Oak is the center of town. The guild halls and Castle Chorrol are a short walk from the square.",
        "Weynon Priory sits just outside town. Look for the paths around the oak to reach both guilds.",
    ),
    "Imperial City": (
        "Heartlands",
        "The capital fills City Isle on Lake Rumare. Choose a district to see its businesses, residents and local map.",
        "Start in the Market District for shopping, the Arena for matches or the Waterfront for the Thieves Guild.",
    ),
    "Kvatch": (
        "Gold Coast",
        "The city has fallen under attack. Survivors gather at the camp below the road to the main gate.",
        "Look for services among the refugees. Access to the chapel and castle changes during the rescue.",
    ),
    "Leyawiin": (
        "Blackwood",
        "This southern city stands at the mouth of the Niben. The castle, two guild halls and chapel are all within the walls.",
        "Visit the Mages Guild for the recommendation. Ask at the castle about Mazoga the Orc.",
    ),
    "Skingrad": (
        "West Weald",
        "Two neighborhoods flank the road through this wine country city. A bridge connects the town to the castle.",
        "Check the inns and wineries, and speak with the castle staff about Rosethorn Hall.",
    ),
    "New Sheoth": (
        "Shivering Isles",
        "Bliss and Crucible form the two sides of the Isles’ capital. The palace grounds connect the two districts.",
        "Visit the Missing Pauldron in Bliss or Cutter’s Weapons in Crucible for specialized smithing.",
    ),
}
DISTRICTS = "Arboretum|Arcane University|Arena District|Elven Gardens District|Green Emperor Way|Imperial City Prison|Market District|Talos Plaza District|Temple District|Waterfront District".split(
    "|"
)
ISLES = ["Bliss", "Crucible", "New Sheoth Palace"]
MAPS = {
    "Anvil": "AnvilA",
    "Bravil": "BravilA",
    "Bruma": "Bruma-ann",
    "Cheydinhal": "Cheydinhal-ann",
    "Chorrol": "ChorrolA",
    "Leyawiin": "LeyawiinA",
    "Skingrad": "SkingradA",
    "Kvatch": "Kvatch",
}
SERVICES = {
    "General": "General goods",
    "Spells": "Spells",
    "Repair": "Repairs",
    "Innkeeper": "Rooms",
    "Blacksmith": "Smith",
    "Hostler": "Horses",
    "House": "Home sales",
    "Recharge": "Recharging",
    "Upgrades": "Home upgrades",
}
SECTIONS = {
    "government": "Government",
    "inns": "Inns & taverns",
    "shops": "Shops & services",
    "guilds/temples": "Guilds & temples",
    "temples": "Guilds & temples",
    "houses": "Homes",
    "other": "Landmarks",
}


def key(s):
    return re.sub(
        "[^a-z0-9]", "", s.lower().replace(" (quest)", "").removeprefix("the ")
    )


def plain(v):
    return clean(re.sub(r"<!--.*?-->|<[^>]*>", "", v)).strip("' ")


def section(t, n):
    return re.split(r"(?m)^==[^=]", t.partition("==" + n + "==")[2])[0]


def label(v):
    m = re.search(r"\[\[(?:Oblivion|OB|Shivering|SI):([^]|]+)", v, re.I)
    return m[1].strip().replace("_", " ") if m else ""


def strip_title(s):
    return re.sub(
        r"^(?:countess|count|captain|brother|sir|lady|lord)\s+", "", s, flags=re.I
    )


def residents(text):
    for line in text.splitlines():
        if not line.strip().startswith("{{People|") or "title=" not in line:
            continue
        # Protect separators inside link labels, service templates and notes.
        line = re.sub(
            r"\[\[.*?\]\]|\{\{(?:Service Icon|intnote|Intnote|Mod Link|Mod Header|Note|Link)\|.*?\}\}",
            lambda m: m[0].replace("|", "\x1f"),
            line,
            flags=re.I,
        )
        line = (
            re.sub(r"\}\}\s*\{\{intnote.*$", "}}", line)
            if "}} {{intnote" in line and line.count("{{") == 2
            else line
        )
        parts = [
            s.replace("\x1f", "|").strip()
            for s in line.split("title=", 1)[1].strip().removesuffix("}}").split("|")
        ]
        yield parts[0], parts[1:]


def category(name, district):
    s = name.lower()
    if (
        "temple" in s
        or "guild" in s
        or "chapel" in s
        or "sacellum" in s
        or district == "Arcane University"
    ):
        return "Guilds & temples"
    if re.search(
        r"\b(inn|tavern|hotel|foaming flask|boarding house|feed bag|choosy beggar|sickly bernice)\b",
        s,
    ):
        return "Inns & taverns"
    if (
        "office of imperial commerce" in s
        or "prison" in s
        or "palace" in s
        or "castle" in s
    ):
        return "Government"
    if re.search(r"\b(shack|house|home|manor)\b", s):
        return "Homes"
    if (
        "stables" in s
        or (district == "Market District" and s not in ("warehouse", "other"))
        or s
        in (
            "cutter's weapons",
            "earil's mysteries",
            "things found",
            "the missing pauldron",
            "books of bliss",
            "common treasures",
        )
    ):
        return "Shops & services"
    if s in ("other", "guards", "crucible", "bliss"):
        return "Other residents"
    return "Landmarks"


# The numbered map notes in Prima have their own numbering, independent of UESP.
CITY_PAGES = {
    "Imperial City": (519, 527),
    "Anvil": (528, 529),
    "Bravil": (530, 531),
    "Bruma": (532, 533),
    "Cheydinhal": (534, 536),
    "Chorrol": (536, 537),
    "Leyawiin": (538, 540),
    "Skingrad": (541, 543),
    "New Sheoth": (498, 505),
}
TYPES = {
    "Store": "Shops & services",
    "Stable": "Shops & services",
    "Inn": "Inns & taverns",
    "Home": "Homes",
    "House": "Homes",
    "Chapel": "Guilds & temples",
    "Guild Hall": "Guilds & temples",
    "Building": "Landmarks",
    "Settlement": "Settlements",
}
INDEXES = [
    "Buildings",
    "Homes",
    "Guild Halls",
    "Inns",
    "Settlements",
    "Chapels",
    "Stables",
]
STORIES = {
    "Arena District": "Enter the Arena to watch matches or bet on a team. Head down to the Bloodworks to join the Blue Team and speak to Owyn.",
    "Imperial Watchtowers": "These towers punctuate the walls of the Imperial City. The Watch uses the upper floors as barracks between patrols.",
    "Imperial City Prison": "The prison lies across the water from the Market District. Here you will find the Bastion, the Legion offices and the armory.",
    "Green Emperor Way": "The road circles the Imperial Palace through the city’s burial grounds. The tomb of Prince Camarril is a landmark in the search for the Mythic Dawn.",
    "Mages Guild Well": "Behind the Cheydinhal guild hall, this locked well holds the Ring of Burden. Prepare for a heavy load and arrange a way to breathe underwater before diving in.",
    "Weynon Priory (chapel)": "Brother Piner and Prior Maborel pray in this small chapel. When the Mythic Dawn attacks the priory, look inside for Jauffre.",
    "Weye": "The settlement at the western end of the Imperial Bridge is home to Aelwin Merowald. Ask him about fishing, or stop at Wawnet Inn to meet Nerussa.",
    "Horse Whisperer Stables": "North of Anvil, Clesa breeds white horses. This is the only stable in Cyrodiil where you can buy one.",
    "Harborside Warehouse": "The warehouse stores goods on Anvil’s docks, between Lelles’ shop and the Fo’c’s’le. Wilhelm the Worm shelters here.",
    "The Flowing Bowl": "Twins Maenlorn and Caenlorn run this tavern on Anvil’s waterfront, opposite the Serpent’s Wake. Only Maenlorn trades. He sells the Fists of the Drunkard. There are no beds for rent.",
    "Mystic Emporium": "Across from Edgar’s Discount Spells, Calindil sells soul gems, scrolls and spells. Look for the Hands of the Atronach. With Wizard’s Tower installed, Aurelinwae supplies upgrades for Frostcrag Spire here.",
    "Wawnet Inn": "Nerussa runs this roadside inn in Weye, across the bridge west of the Imperial City. Ask her about wine to start A Venerable Vintage. With The Vile Lair installed, Rowley Eardwulf sells upgrades for Deepscorn Hollow here.",
    "Odiil Farm": "Goblins drove the Odiil family from their farm southeast of Chorrol. During The Killing Field, help Valus Odiil’s sons Antus and Rallus reclaim the fields. The garden is rich in carrots and lettuce.",
    "Anvil Fighters Guild": "Azzan hands out contracts in the hall beside the Mages Guild. Start with Arvena Thelas’s rat problem, then investigate the break-ins at Lelles’ shop on the docks.",
    "Anvil Mages Guild": "Carahil leads this chapter near the Fighters Guild. Ask for her recommendation to investigate the deaths of merchants along the Gold Road.",
    "Chapel of Dibella": "Near the castle gate, this chapel specializes in Luck and Personality. The attack on its clergy sets the Knights of the Nine story in motion. Look for the Prophet outside.",
    "The Count's Arms": "Wilbur rents rooms inside the city walls. This is where Velwyn Benirus offers a suspiciously cheap manor and where you’ll return to ask about its haunting.",
    "The Fo'c's'le": "Mirabelle Monet runs this sailors’ inn by the Sea Tub Clarabella. She reserves the rooms for sailors. Visitors looking for a bed should head into Anvil.",
    "Morvayn's Peacemakers": "Visit Varel Morvayn for weapons, armor and repairs. His smithy stands between the homes of Arvena Thelas and Jesan Sextius.",
    "Lelles' Quality Merchandise": "Norbert Lelles keeps a general store on the docks next to the Flowing Bowl. A string of nighttime burglaries brings the Fighters Guild to his door.",
    "Anvil Lighthouse": "The beacon stands on the island west of Anvil Castle. Its keeper, Ulfgar Fog-Eye, has rented out the cellar. Investigate it during Following a Lead.",
    "Arch-Mage's Tower": "The tower at the center of the Arcane University contains the Council Chambers and the Arch-Mage’s quarters.",
    "Arboretum": "The Arboretum is the Imperial City’s garden district. Statues of the Nine Divines line the paths leading toward the Arcane University.",
    "New Sheoth Palace": "The palace grounds join Bliss and Crucible. Enter the court of Sheogorath or seek out the rulers of Mania and Dementia.",
    "Deepwallow": "This village sits in the swamps of Heretic’s Horn, south of New Sheoth. Beelei lives at the northern end and Erver Devani to the south.",
    "Kvatch Gate": "The Oblivion Gate outside the city cuts off the survivors. Speak to Savlian Matius about breaking the siege.",
    "Refugee Camp": "The survivors of Kvatch have taken shelter beside the road below the ruined city. Ask about Martin before climbing toward the gate.",
    "Guard Barracks": "The city watch sleeps and changes shifts here. Guards on patrol may be away from their bunks.",
    "City Watch Barracks": "The watch uses these quarters between patrols. Look here for off-duty guards.",
    "Chironasium": "At the Arcane University, the enchanting altars turn filled soul gems into enchantments for your gear.",
    "Lustratorium": "The Arcane University’s alchemy department provides a place to study ingredients and potion making.",
    "Mystic Archives": "The university library holds books on magic and the history of Tamriel. Consult Tar-Meena about the Mythic Dawn.",
    "Practice Rooms": "Members of the Mages Guild use this part of the university to practice their spells.",
    "Praxographical Center": "Use the university’s spellmaking altars to combine magical effects you already know.",
}


def article_fields(body):
    part = re.split(r"{{Place Summary", body, flags=re.I)
    if len(part) < 2:
        return {}
    return {
        k.lower(): v.strip()
        for k, v in re.findall(
            r"(?mi)^\|\s*([a-z0-9]+)\s*=\s*([^\n]*)", part[1].split("\n}}")[0]
        )
    }


def readable(s):
    s = re.sub(r"{{#ifeq:{{BASEPAGENAME}}\|[^|]*\|([^|]*)\|.*?}}", r"\1", s)
    s = re.sub(r"\s*\([^()]*quest[- ]?related[^()]*\)", "", s, flags=re.I)
    s = re.sub(r"\[\[(?:File|Image):.*?]]|<ref.*?</ref>|<[^>]+>", "", s, flags=re.I)
    s = re.sub(
        r"\[\[([^]|]+)(?:\|([^]]+))?]]", lambda m: m[2] or m[1].split(":")[-1], s
    )
    s = re.sub(r"{{[^{}]+}}", "", s).replace("''", "").replace("_", " ")
    s = re.sub(
        r"\s*\(quest.related\)", "", " ".join(s.split()).strip(" ,"), flags=re.I
    ).removesuffix("}}")
    return "" if re.search(r"[{}|\[\]=]|^[:*!#]", s) else s.replace(" .", ".")


def guide_index(printed):
    pages = {n: " ".join(t.split()) for n, t in printed.items()}
    entries = defaultdict(list)
    for n, t in printed.items():
        if n < 498:
            continue
        for part in re.split(r"(?m)(?=^\d{1,3}\.\s+)", t):
            hit = re.match(r"(\d+)\. ([^:\n]{2,80}):\s*(.*)", part, re.S)
            if hit:
                name = key(hit[2].replace("s's ", "s' "))
                entries[name].append((n, int(hit[1]), " ".join(hit[3].split())))
    return entries, pages


def guide_details(p, printed, index):
    entries, pages = index
    name = p["name"]
    lo, hi = CITY_PAGES.get(p["city"], (1, 545))
    short = name.removeprefix("The ")
    ambiguous = short in (
        "Fighters Guild",
        "Mages Guild",
        "Abandoned House",
        "Guard House",
        "House for Sale",
        "Guard Barracks",
        "City Watch Barracks",
        "Armory",
    )
    variants = {
        key(name),
        key(name.replace("s's ", "s' ")),
        key(p["title"].split(":")[-1]),
    }
    if name.endswith(" Castle"):
        variants.add(key("Castle " + name[:-7]))
    hits = [
        v
        for k in variants
        for v in entries.get(k, [])
        if not ambiguous or lo <= v[0] <= hi
    ]
    hits.sort(key=lambda v: (not lo <= v[0] <= hi, v[0], v[1]))
    refs = {}
    for n, num, note in hits:
        refs[n] = dict(page=n, number=num, sha256=text_hash(printed[n]))
    if (
        len(short) >= 5
        and not ambiguous
        and short
        not in (
            "Arena",
            "Bliss",
            "Crucible",
            "House for Sale",
            "Imperial City Prison",
            "The Castle",
        )
    ):
        pattern = re.compile(r"(?<!\w)" + re.escape(short) + r"(?!\w)", re.I)
        for n, t in sorted(
            pages.items(), key=lambda x: (not lo <= x[0] <= hi, x[0] < 498, x[0])
        ):
            if len(refs) >= 4:
                break
            if n not in refs and pattern.search(t):
                refs[n] = dict(page=n, sha256=text_hash(printed[n]))
    return list(refs.values()), hits[0][2] if hits else ""


def inn_fact(fields):
    room = readable(fields.get("roomcost", ""))
    if room.isdigit():
        return room + " gold per night"
    if room.lower() in ("not available", "none"):
        return "No beds for rent"
    return room


def blurb(p, fields, body):
    title = p["title"].partition(":")[2]
    name = p["name"]
    if title in STORIES or name in STORIES:
        return STORIES.get(title) or STORIES[name]
    bits = []
    desc = readable(fields.get("description", ""))
    if len(desc) >= 240:
        desc = desc.split(". ")[0]
    if desc and len(desc) < 240:
        if re.match(
            r"(?i)^(a |an |the |in |on |at |near |located |home |one |found |just |between |north|south|west |east )",
            desc,
        ):
            desc = desc[0].lower() + desc[1:]
            desc = name + " is " + desc
        bits.append(desc[0].upper() + desc[1:].rstrip(".") + ".")
    extra = readable(fields.get("addbelow", ""))
    if extra and len(extra) < 195 and extra.endswith("."):
        bits.append(extra)
    if len(bits) < 2:
        for line in body.partition("\n}}")[2].splitlines():
            if line.startswith("=="):
                break
            intro = readable(line)
            first = re.split(r"(?<!St)\. ", intro)[0].rstrip(".")
            if (
                40 < len(first) < 180
                and first[0].isupper()
                and not first.startswith(
                    (
                        "The building is divided",
                        "This article",
                        "This page",
                        "The following",
                        "There are currently",
                    )
                )
            ):
                bits.append(first + ".")
                break
    if len(bits) < 2 and p["quests"]:
        bits.append("You’ll visit during " + p["quests"][0]["name"] + ".")
    if len(bits) < 2 and p["people"]:
        contacts = [r["name"] for r in p["people"] if r["name"] not in " ".join(bits)]
        if contacts:
            bits.append("Look for " + " and ".join(contacts[:2]) + " here.")
    return " ".join(bits) or (name + " · " + (p["district"] or p["city"]))


def enrich_places(sites, wiki, printed, person, quests, image):
    outside = dict(name="Settlements", region="Cyrodiil", places=[], maps=[], art="")
    cities = {c["name"]: c for c in sites}
    seen = {p["title"].partition("#")[0] for c in sites for p in c["places"]}
    wanted = {}
    for group in INDEXES:
        page = wiki["Oblivion:" + group][1]
        for raw in re.findall(r"{{(?:Place Link\||Oblivion:)([^}|]+)", page):
            wanted["Oblivion:" + raw] = group
    farms = set(
        re.findall(
            r"{{Place Link\|([^}|]+)",
            wiki["Oblivion:Settlements"][1]
            .partition("===Farms===")[2]
            .partition("===")[0],
        )
    )
    for title, (_, body) in wiki.items():
        if title.startswith(("Oblivion:", "Shivering:")) and re.search(
            r"(?im)^\|type=(?:Store|Inn|Home|Guild Hall|Chapel|Building|Stable|Settlement)$",
            body,
        ):
            wanted.setdefault(title, "")
    for title, group in wanted.items():
        if (
            title in seen
            or title not in wiki
            or (title.startswith("Shivering:") and "New Sheoth" not in cities)
        ):
            continue
        fields = article_fields(wiki[title][1])
        raw = title.split(":", 1)[1]
        name = re.sub(r" \((?:place|settlement|building)\)$", "", raw)
        site = cities.get(
            readable(fields.get("city", "")).removeprefix("The "), outside
        )
        district = readable(fields.get("district", ""))
        if site is outside:
            district = readable(fields.get("town", "") or fields.get("region", ""))
        elif site["name"] == "Imperial City":
            district = next(
                (m["name"] for m in site["maps"] if name in m["points"]), district
            )
        group = (
            "Farms"
            if raw in farms
            else "Homes"
            if raw.endswith(" (place)") and group == "Settlements"
            else TYPES.get(fields.get("type"), "Landmarks")
        )
        if group == "Settlements" and re.search(
            r"Temple|Priory|Headquarters|Lodge", name
        ):
            group = "Guilds & temples"
        site["places"].append(
            dict(
                name=name,
                title=title,
                group=group,
                district=district,
                people=[],
                markers=[],
                sale=False,
            )
        )
    guide = guide_index(printed)
    urls = set()
    for city in [*sites, outside]:
        for p in city["places"]:
            name = p["name"]
            p["city"] = city["name"]
            p["directoryOnly"] = name in ("Guards", "Other")
            if p["directoryOnly"]:
                p["group"] = "Other residents"
                continue
            title = p["title"].partition("#")[0]
            rev, body = wiki.get(title, ("", ""))
            redir = re.match(r"#redirect\s*\[\[([^]#|]+)", body, re.I)
            if redir:
                title = redir[1]
                rev, body = wiki.get(title, ("", ""))
            f = article_fields(body)
            if (
                f.get("type")
                in ("Inn", "Store", "Chapel", "Guild Hall", "Stable", "Home", "House")
                and not redir
                and "#" not in p["title"]
            ):
                p["group"] = TYPES[f["type"]]
            if name in ("Bliss", "Crucible", "Harborside Warehouse", "Refugee Camp"):
                p["group"] = "Landmarks"
            if name in ("Moslin's Inn", "Moslin's Dry Goods", "Chapel of the Brethren"):
                p["district"] = "Hackdirt"
            slug = key(name)
            p["href"] = "#cities/" + city["name"].replace(" ", "%20") + "/" + slug
            if p["href"] in urls:
                raise ValueError("Ambiguous place " + p["href"])
            urls.add(p["href"])
            p["id"] = "place:" + key(city["name"]) + ":" + slug
            if city is outside:
                p["realm"] = (
                    "Shivering Isles" if title.startswith("Shivering:") else "Cyrodiil"
                )
                if name == "Wawnet Inn":
                    p["district"] = "Weye"
            else:
                for m in city["maps"]:
                    if m["name"] != (p["district"] or city["name"]):
                        continue
                    for i, point in enumerate(m["points"], 1):
                        target = point.split(" - House for Sale")[0]
                        if key(target) == slug and i not in p["markers"]:
                            p["markers"].append(i)
            owners = []
            for field in ("prop", "job1", "job2", "job3"):
                for value in re.findall(
                    r"\[\[(?:Shivering|Oblivion):([^]|]+)", f.get(field, "")
                ):
                    owners.append(value)
            related = re.findall(r"{{Quest Link\|(?:quest=)?([^}|]+)", body)
            # Redirects point at a subsection, not every quest in the parent city.
            if redir or "#" in p["title"]:
                related = {"Mages Guild Well": ["Cheydinhal Recommendation"]}.get(
                    name, []
                )
            if name in ("Mystic Emporium", "Frostcrag Spire"):
                related.append("Frostcrag Spire")
            p["quests"] = list(
                {q["id"]: q for x in related if (q := quests.get(key(x)))}.values()
            )
            if city is outside or not p["people"]:
                table = wiki.get(title + " People", ("", ""))[1]
                for _, values in residents(table):
                    owners.extend(plain(v) for v in values[::2])
                if f.get("type") in (
                    "Home",
                    "Settlement",
                    "Inn",
                    "Store",
                    "Building",
                    "Chapel",
                ):
                    intro = body.split("==", 1)[0]
                    if f["type"] == "Inn":
                        intro += body.partition("<includeonly>")[2].partition(
                            "</includeonly>"
                        )[0]
                    owners.extend(
                        re.findall(r"\[\[(?:Oblivion|Shivering|SI|OB):([^]|#]+)", intro)
                    )
            for candidate in owners:
                r = person(candidate.replace("_", " "))
                if not r or any(a["id"] == r["id"] for a in p["people"]):
                    continue
                if (r["realm"] == "Shivering Isles") != title.startswith("Shivering:"):
                    continue
                p["people"].append(dict(id=r["id"], name=r["name"], services=[]))
            p["room"] = inn_fact(f)
            if name == "The Fo'c's'le":
                p["room"] = "Sailors only"
            if name == "Wawnet Inn":
                for a in p["people"]:
                    if a["name"] == "Nerussa":
                        a["services"] = ["Food", "Rooms"]
            p["proprietor"] = readable(f.get("prop", ""))
            p["tradeGold"] = f.get("gold", "") if f.get("gold", "").isdigit() else ""
            if name == "Mystic Emporium":
                p["tradeGold"] = "1000"
            if name == "Aleswell Inn":
                p["room"] = "Free after Zero Visibility"
            p["art"] = ""
            prefix = "SI" if title.startswith("Shivering:") else "OB"
            special = {
                "Arch-Mage's Tower": "OB-interior-Arcane University Arch-Mage's Quarters.jpg",
                "Imperial Palace": "OB-interior-Imperial Palace, Elder Council Chambers.jpg",
                "Arboretum": "OB-place-Imperial City Arboretum.jpg",
                "Imperial City Prison": "OB-place-Imperial City Prison District.jpg",
            }
            for fn in [
                f.get("image", "").replace("_", " ") if not redir else "",
                special.get(name, ""),
                prefix + "-place-" + name + ".jpg",
                prefix + "-interior-Arcane University " + name + ".jpg",
                prefix + "-interior-" + name + ".jpg",
                prefix + "-interior-" + name.removeprefix("The ") + ".jpg",
            ]:
                if fn and image(fn):
                    p["art"] = fn
                    break
            p["imageSha256"] = image(p["art"], checksum=True) if p["art"] else ""
            p["guide"], note = guide_details(p, printed, guide)
            p["lore"] = (
                blurb(p, f, body).replace(" (see bugs)", "").replace(" (see notes)", "")
            )
            if name == "House for Sale":
                p["lore"] = (
                    p["lore"]
                    .replace("House for Sale is a house for sale", "This property is")
                    .replace("House for Sale is a", "This is a")
                )
            p["neighbors"] = []
            if not redir and "#" not in p["title"]:
                lead = body.split("==", 1)[0][:2400]
                for target in re.findall(r"\[\[((?:Oblivion|Shivering):[^]|#]+)", lead):
                    if (
                        target != title
                        and target not in p["neighbors"]
                        and (target in wanted or target in seen)
                    ):
                        p["neighbors"].append(target)
            if name == "The Flowing Bowl":
                p["neighbors"] = [
                    "Oblivion:Lelles' Quality Merchandise",
                    "Oblivion:The Serpent's Wake",
                ]
            if name == "Wawnet Inn":
                p["neighbors"] = ["Oblivion:Weye", "Oblivion:Deepscorn Hollow (place)"]
            p["sources"] = dict(
                uesp=dict(
                    title=title, revision=rev, sha256=text_hash(body) if body else ""
                ),
                prima=p["guide"],
            )
            checks = []

            def compare(label, uesp, prima):
                checks.append(
                    dict(field=label, expected=uesp, actual=prima, match=uesp == prima)
                )

            if note and body:
                for r in p["people"]:
                    if r["name"] in body and re.search(
                        r"(?<!\w)" + re.escape(r["name"]) + r"(?!\w)", note
                    ):
                        compare("Person · " + r["name"], r["name"], r["name"])
                if p["room"]:
                    price = re.search(
                        r"(?:room|bed)[^.!?]{0,55}?\b(\d+) gold", note, re.I
                    )
                    if re.search(r"\bno (?:beds|rooms)\b|tavern only", note, re.I):
                        compare("Lodging", p["room"], "No beds for rent")
                    elif price:
                        compare("Lodging", p["room"], price[1] + " gold per night")
                for q in p["quests"]:
                    if q["name"].lower() in note.lower():
                        compare("Quest · " + q["name"], q["name"], q["name"])
                # Compare independently extracted map details when both sources list them.
                for skill in (
                    "Alchemy",
                    "Blade",
                    "Blunt",
                    "Security",
                    "Speechcraft",
                    "Alteration",
                    "Restoration",
                    "Mysticism",
                    "Armorer",
                    "Destruction",
                    "Block",
                    "Marksman",
                    "Illusion",
                    "Conjuration",
                ):
                    if re.search(r"\b" + skill + r" trainer\b", note, re.I) and any(
                        "Training · " + skill in service
                        for a in p["people"]
                        for service in a["services"]
                    ):
                        compare("Training · " + skill, skill, skill)
            p["checks"] = checks
            p["note"] = ""
            if note and body:
                if name == "Mystic Emporium":
                    p["note"] = (
                        "Prima lists trading hours of 8 am to 8 pm and identifies this as a stop for Frostcrag Spire upgrades."
                    )
                elif name == "The Flowing Bowl":
                    p["note"] = (
                        "The twins can be hard to tell apart. Maenlorn wears brown and Caenlorn wears blue."
                    )
                elif name == "Wawnet Inn":
                    p["note"] = (
                        "Ask about the wine collection or shop for Deepscorn Hollow furnishings."
                    )
                elif name == "Odiil Farm":
                    p["note"] = (
                        "The map identifies this as the site of the Odiil family’s defense against goblins."
                    )
                else:
                    hours = re.search(
                        r"(\d{1,2} [ap]\.m\.) to (\d{1,2} [ap]\.m\.)", note
                    )
                    if hours and f.get("type") == "Store":
                        p["note"] = (
                            "Trading hours in Prima run from "
                            + hours[1]
                            + " to "
                            + hours[2]
                        )
                    else:
                        skills = re.findall(
                            r"\b(Blade|Blunt|Athletics|Acrobatics|Mercantile|Alteration|Block|Conjuration|Destruction|Armorer|Restoration|Illusion|Alchemy|Marksman|Security|Sneak|Speechcraft|Light Armor|Heavy Armor|Mysticism|Hand to Hand) trainer",
                            note,
                            re.I,
                        )
                        if skills:
                            p["note"] = (
                                "Prima lists training in "
                                + ", ".join(dict.fromkeys(skills))
                                + "."
                            )
                        elif tasks := [
                            q["name"]
                            for q in quests.values()
                            if len(q["name"]) > 5 and "“" + q["name"] + "”" in note
                        ]:
                            p["note"] = (
                                "Prima connects this stop with "
                                + ", ".join(tasks[:3])
                                + "."
                            )
                        elif checks:
                            p["note"] = (
                                "In the Prima map entry — "
                                + ", ".join(c["actual"] for c in checks)
                                + "."
                            )
            p["checksum"] = digest(p)
    return outside


def place_media():
    path = PROJECT / "editorial/place-media.json"
    if sha(path) != "abb63c8d9c41d4eceeeb0620a91ff95f17e7120d0374fffdf7ea8000ba1e35ba":
        raise ValueError("Unexpected location image manifest")
    return read(path)


def build(work, out, *, media=None, people_file=None):
    inputs = CHECKS if media is None else {"places25.json": CHECKS["places25.json"]}
    for file, h in inputs.items():
        if sha(work / file) != h:
            raise ValueError("Unexpected source " + file)
    folder = current()
    stamp = verify(folder)["snapshot_id"]
    src = read(folder / "source-manifest.json")
    check_sources(game(), src)
    wiki = read(work / "places25.json")
    index = (
        media
        if media is not None
        else {
            **read(work / "images18.json"),
            **place_media(),
            **{
                k: v
                for k, v in read(work / "cityimgs14.json").items()
                if k.startswith("SI-")
            },
        }
    )
    people_file = people_file or PROJECT / "frontend/public/atlas-people/index.json"
    people = read(people_file)
    if (
        people["snapshot"] != stamp
        or sha(people_file) != people_file.with_name("sha256.txt").read_text()
    ):
        raise ValueError("Stale directory")
    out.mkdir(parents=True, exist_ok=True)
    images = {}

    def image(name, checksum=False):
        if checksum:
            return images[name].split(".")[0]
        if name in images:
            return name
        path = work / "cities" / name
        if name not in index or not path.is_file():
            return ""
        data = path.read_bytes()
        if len(data) != index[name][2] or zlib.crc32(data) != index[name][3]:
            raise ValueError(name)
        with Image.open(path) as im:
            im.verify()
        new = sha(path) + path.suffix
        (out / new).write_bytes(data)
        images[name] = new
        return name

    with closing(source_connection(folder / "catalog.sqlite")) as db:
        quests = {
            key(name): dict(id=qid, name=name, ed=ed, category=cat)
            for qid, name, ed, cat in db.execute(
                "select id,name,editor,category from entities where type='quests'"
            )
        }
        items = {}
        for id, payload in db.execute(
            "select id,payload from entities where type='items'"
        ):
            x = json.loads(payload)
            entry = dict(id=id, name=x["name"])
            for variant in [id, *x["sources"]]:
                items[variant] = entry
            if id.startswith("family:"):
                items[id.removeprefix("family:")] = entry
    bytitle = {p["title"]: p for p in people["people"] if p["title"]}
    aliases = defaultdict(set)
    people_by_id = {p["id"]: p for p in people["people"]}
    for p in people["people"]:
        for n in [*p["aliases"], strip_title(p["name"])]:
            aliases[key(n)].add(p["id"])

    def person(v):
        if key(v) in aliases and len(aliases[key(v)]) == 1:
            return people_by_id[next(iter(aliases[key(v)]))]

    missing = set()
    sites = []
    for city, (region, summary, tip) in TOWNS.items():
        si = city == "New Sheoth"
        if (
            media is not None
            and si
            and not any(p["realm"] == "Shivering Isles" for p in people_by_id.values())
        ):
            continue
        ic = city == "Imperial City"
        ns = "Shivering:" if si else "Oblivion:"
        title = "The Imperial City" if ic else city
        revisions = {}

        def article(n):
            rev, txt = wiki[ns + n]
            revisions[ns + n] = rev
            return txt

        s = article(title)
        places = {}
        starts = {}
        related = {}
        maps = []

        def add_quests(t, district=""):
            for heading, target in [
                ("Quests Starting Here", starts),
                ("Related Quests", related),
            ]:
                block = section(t, heading)
                names = re.findall(r"\{\{Quest Link\|(?:quest=)?([^}|]+)", block, re.I)
                if "Arena (faction)" in block:
                    names.append("The Arena")
                for name in names:
                    q = quests.get(key(name))
                    if not q:
                        side = name in ["Illegal Cargo", "Bittneld and Emfrid"]
                        if not side and media is None:
                            raise ValueError(("Unmatched quest", name))
                        q = dict(
                            name=name,
                            category="Non-journal" if side else "UESP",
                            title=ns + name,
                        )
                    target[key(name)] = dict(**q, district=district)

        def add_map(d, t, image_name):
            points = []
            for v in re.findall(r"(?m)^[ \t]*:?(?:#|\d+\.)(.*)$", t):
                pt = plain(v)
                if not pt:
                    raise ValueError((city, d, v))
                points.append(pt)
            maps.append(dict(name=d, image=image(image_name), points=points))

        def add_place(n, dist="", target="", group="", sale=False):
            name = plain(n)
            if not name:
                return None
            name = name.removesuffix(" (Anvil)")
            if target == "Dark Brotherhood Sanctuary":
                name = target
            if name == "Refugee Camp":
                group = "Shops & services"
            if name == "House for Sale":
                sale = True
            id = (dist, key(name))
            if id not in places:
                places[id] = dict(
                    name=name,
                    district=dist,
                    group=group or category(name, dist),
                    sale=sale,
                    title=ns + target if target else "",
                    people=[],
                )
            return places[id]

        def populate(text, dist=""):
            for h, entries in residents(text):
                n = plain(h)
                if ic and not dist and n in DISTRICTS:
                    continue
                loc = add_place(h, dist, label(h))
                if not loc:
                    continue
                for j in range(0, len(entries), 2):
                    raw = entries[j]
                    name = plain(raw)
                    if not name:
                        continue
                    p = person(label(raw)) or person(name) or person(strip_title(name))
                    if si and name == "Syl":
                        p = bytitle.get("Shivering:Syl")
                    serv = entries[j + 1] if j + 1 < len(entries) else ""
                    services = []
                    dest = loc
                    for value in re.findall(r"\{\{Service Icon\|([^}]+)", serv, re.I):
                        k, *args = value.strip().split("|")
                        if k == "Trainer" and args:
                            services.append("Training · " + " · ".join(args))
                        else:
                            services.append(SERVICES.get(k, k))
                            if (
                                si
                                and args
                                and k
                                in (
                                    "Alchemist",
                                    "Blacksmith",
                                    "Books",
                                    "General",
                                    "Innkeeper",
                                )
                            ):
                                dest = add_place(args[0], dist, args[0]) or loc
                    if name == "Hauls-Ropes-Faster":
                        services = ["Training unavailable in Classic"]
                    if not p:
                        missing.add((city, name))
                        if media is not None:
                            continue
                    dest["people"].append(
                        dict(
                            name=p["name"] if p else name,
                            id=p["id"] if p else "",
                            services=services,
                        )
                    )

        add_quests(s)
        if not ic and not si:
            for field, body in re.findall(r"(?ms)^\|([a-z/]+)=\n(.*?)(?=^\||^\}\})", s):
                if field not in SECTIONS:
                    continue
                for link in re.findall(r"(?m)^\*\s*(\[\[.*?\]\])([^\n]*)", body):
                    add_place(
                        link[0],
                        target=label(link[0]),
                        group=SECTIONS[field],
                        sale="for sale" in link[1],
                    )
            populate(article(city + " People"))
            add_map(
                city,
                article(city + " Map") if city != "Kvatch" else "",
                "OB-Map-" + MAPS[city] + ".jpg",
            )
        if ic:
            add_map(city, "", "OB-map-Imperial City.png")
            for dist in DISTRICTS:
                t = article(dist)
                populate(t, dist)
                add_quests(t, dist)
                file = {
                    "Arcane University": "OB-map-Arcane University.jpg",
                    "Green Emperor Way": "OB-Map-Green Emperor Way.jpg",
                    "Imperial City Prison": "OB-map-Prison District.jpg",
                    "Waterfront District": "OB-Map-WaterfrontA.jpg",
                }.get(dist, "OB-Map-IC-" + dist + ".jpg")
                add_map(dist, section(t, "Maps"), file)
            populate(article("Imperial City People"))
            add_place(
                "My Imperial City House",
                "Waterfront District",
                "My Imperial City House",
                "Homes",
                True,
            )
        if si:
            for dist, file in zip(
                ISLES, ["SI-Bliss.png", "SI-Crucible.png", "SI-map-Palace Grounds.jpg"]
            ):
                t = article(dist)
                populate(article(dist + " People"), dist)
                add_quests(t, dist)
                add_map(
                    dist,
                    article(dist + " Map") if dist == ISLES[-1] else section(t, "Maps"),
                    file,
                )
        for place in places.values():
            if (
                not place["title"]
                and ns + place["name"] in wiki
                and place["name"] != "Other"
            ):
                place["title"] = ns + place["name"]
            place["markers"] = [
                i + 1
                for m in maps
                if m["name"] == (place["district"] or city)
                for i, point in enumerate(m["points"])
                if key(point)
                in (key(place["name"]), key(place["title"].removeprefix(ns)))
            ]
        sites.append(
            dict(
                name=city,
                region=region,
                summary=summary,
                tip=tip,
                title=ns + title,
                revisions=revisions,
                maps=maps,
                places=list(places.values()),
                starts=list(starts.values()),
                related=[v for k, v in related.items() if k not in starts],
                art=image(("SI" if si else "OB") + "-place-" + city + ".jpg"),
                crest=""
                if si
                else image(
                    "OB-icon-armor-ImperialWatchShield.png"
                    if ic
                    else "OB-" + city + "Shield.png"
                ),
            )
        )
    printed = {}
    guide_file = book()
    if guide_file:
        if sha(guide_file) != EXPECTED:
            raise ValueError("Unexpected Prima guide edition")
        printed = guide_pages(guide_file)
    settlement_site = enrich_places(sites, wiki, printed, person, quests, image)
    settlements = settlement_site["places"]
    locations = [
        p
        for c in [*sites, settlement_site]
        for p in c["places"]
        if not p["directoryOnly"]
    ]
    print("Resident names for review", sorted(missing))
    for x in sites:
        print(
            x["name"],
            len(x["places"]),
            sum(len(s["people"]) for s in x["places"]),
            len(x["starts"]),
            len(x["related"]),
            sum(len(m["points"]) for m in x["maps"]),
        )
    extra = profiles(folder, src, people_by_id, bytitle, wiki, items)
    dataset = dict(
        schema=1,
        snapshot=stamp,
        images=images,
        cities=sites,
        settlements=settlements,
        settlementSite={k: v for k, v in settlement_site.items() if k != "places"},
        profiles=extra,
        directory=sha(people_file),
        index=wiki["Oblivion:Cities"][0],
        placeStats=dict(
            places=len(locations),
            withUesp=sum(bool(p["sources"]["uesp"]["sha256"]) for p in locations),
            withPrima=sum(bool(p["guide"]) for p in locations),
            portraits=sum(bool(p["art"]) for p in locations),
            peopleLinks=sum(len(p["people"]) for p in locations),
            comparisons=sum(len(p["checks"]) for p in locations),
            matches=sum(c["match"] for p in locations for c in p["checks"]),
        ),
        guideSha256=EXPECTED if printed else "",
        archiveSha256=CHECKS["places25.json"],
    )
    (out / "index.json").write_bytes(canonical(dataset))
    (out / "sha256.txt").write_text(sha(out / "index.json"), encoding="ascii")


def profiles(folder, src, people, bytitle, wiki, items):
    spells = {s["id"]: s for s in fieldbook()["spells"]}
    profiles = {}
    with ExitStack() as stack:
        records = Records(folder, src, stack)
        for _, id, _, _, _, masters, fs in records.rows("NPC_"):
            if id not in people:
                continue
            p = people[id]

            def resolve(v):
                return identity(u32(v), masters)

            gear = []
            magic = []
            for tag, v in fs:
                if tag == b"CNTO" and u32(v) and resolve(v) in items:
                    n = int.from_bytes(v[4:8], "little", signed=True)
                    if n > 0:
                        gear.append(dict(**items[resolve(v)], count=n))
                if tag == b"SPLO" and u32(v) and resolve(v) in spells:
                    spell = spells[resolve(v)]
                    magic.append(
                        dict(
                            id=spell["id"],
                            name=spell["name"],
                            kind=spell["kind"],
                            school=spell["school"],
                            rank=spell["rank"],
                        )
                    )
            text = wiki[p["title"]][1] if p["title"] else ""
            w = {}
            for block in re.split(r"\{\{NPC Summary(?! Multi)", text, flags=re.I)[1:]:
                meta = fields("{{NPC Summary" + block)
                if id in formids(meta.get("baseid", ""), p["realm"]):
                    w = meta
                    break
            # Only link people explicitly referenced in the introductory section.
            links = []
            intro = text.partition("\n}}\n")[2].split("\n==")[0]
            for ns, name in re.findall(
                r"\[\[(Oblivion|Shivering|OB|SI):([^]|#]+)", intro
            ):
                linked = bytitle.get(
                    ("Oblivion:" if ns in ("Oblivion", "OB") else "Shivering:")
                    + name.replace("_", " ")
                )
                if linked and linked["id"] != id and linked["id"] not in links:
                    links.append(linked["id"])
            facts = {}
            for code in (
                "health",
                "magicka",
                "level",
                "essential",
                "gold",
                "house",
                "store",
                "buys",
                "sells",
            ):
                raw = w.get(code, "")
                data = clean(raw).replace(", · ", " · ")
                if code in ("health", "magicka", "level") and re.fullmatch(
                    r"[\d+\- ().=xPC,ma]+", raw
                ):
                    data = raw
                if (
                    data
                    and data.lower() not in ("n/a", "none", "no", "-")
                    and len(data) < 105
                ):
                    facts[code] = data
            # Preserve exact case for article fragments. Do not copy article prose.
            topics = []
            for heading in re.findall(r"(?m)^==([^=\n]+)==\s*$", text):
                name = heading.strip()
                if (
                    name.lower()
                    in {
                        "notes",
                        "bugs",
                        "rumors",
                        "dialogue",
                        "spells",
                        "schedule",
                        "quest-related events",
                        "quest-related dialogue",
                        "stage-dependent dialogue",
                        "unused dialogue",
                    }
                    and name not in topics
                ):
                    topics.append(name)
            profiles[id] = dict(
                equipment=gear,
                spells=magic,
                connections=links[:8],
                facts=facts,
                topics=topics,
            )
    if set(people) != set(profiles):
        raise ValueError("Incomplete people coverage")
    return profiles


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument(
        "--out", type=Path, default=PROJECT / "frontend/public/atlas-almanac"
    )
    args = parser.parse_args()
    build(args.sources, args.out)
