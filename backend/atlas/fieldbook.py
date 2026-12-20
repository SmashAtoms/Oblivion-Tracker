"""Local-only field guide. The verified catalog and the source plugins remain read-only."""

from collections import defaultdict
from contextlib import ExitStack, closing
from functools import lru_cache
from pathlib import Path
import struct, mmap, re, hashlib, json, threading, gzip, os

from fastapi import APIRouter, HTTPException, Response
from .art import game, book, EXPECTED, pdf_lock, pdf, texture, archive_index, encode
from .catalog import current, verify, read, source_connection
from .config import digest, canonical, root, sha
from .steam import check_sources, safe, subrecords
from .tes4 import payload, string, u32, identity
from .wiki import key, SOURCES, PLACES, TOMB, TIPS
from .reading import SKILLS
from .magic import effect_base, player_source, spell_cost
from math import floor

router = APIRouter()
lock = threading.Lock()
PICTURE = "271eef7ea7c5b9b42ecc3b08fed1b9341a48570f2859af20007b7ca9b28969b4"


def picture():
    path = root() / "assets/amelion.png"
    if path.is_file() and sha(path) == PICTURE:
        return path


def text_hash(s):
    return hashlib.sha256(s.encode()).hexdigest()


def pages(path):
    if not path:
        return {}
    with pdf_lock, pdf.PdfDocument(path) as doc:
        texts = {}
        for n in range(1, len(doc) + 1):
            with closing(doc[n - 1]) as page:
                with closing(page.get_textpage()) as layer:
                    texts[n] = (
                        layer.get_text_bounded()
                        .replace("\x02", "")
                        .replace("’", "'")
                        .replace("\r", "")
                    )
        return texts


def notes(texts):
    index = {}
    for n, p in texts.items():
        if not 498 <= n <= 517:
            continue
        # Stop even at unlabeled gate numbers. Only join reviewed continuations.
        lines = re.split(r"(?m)^[ \t]*(\d{1,2})\.\s+", p)
        for number, body in zip(lines[1::2], lines[2::2]):
            body = re.split(
                r"(?m)^(?:\d{3}\s*$|Shivering Isles|World Maps|HOME ADVENTURE|Gold Coast|Colovian Highlands|West Weald|Great Forest|Heartlands|Nibenay|Blackwood|Jerall and Valus Mountains)\s*$",
                body,
            )[0]
            title, colon, text = " ".join(body.split()).partition(":")
            text = re.split(r"(?:\s+\d+){4,}", text)[0].strip()
            if not colon or len(title) > 64 or not text:
                continue
            end = n
            if (n, key(title)) in {
                (498, "fortsutch"),
                (506, "crumblingmine"),
                (510, "forturasek"),
            } and n + 1 in texts:
                extension = re.split(r"(?m)^[ \t]*\d{1,2}\.\s+", texts[n + 1])[0]
                extension = re.sub(r"^\d+ World Maps ", "", " ".join(extension.split()))
                text += " " + extension
                end = n + 1
            index[key(title)] = dict(
                name=title,
                page=n,
                end=end,
                number=int(number),
                text=text,
                sha=text_hash(text),
            )
    return index


def graph(fields, road=False):
    points = list(struct.iter_unpack("<3fB3x", fields.get(b"PGRP", b"")))
    links = fields.get(b"PGRR", b"")
    if road:
        lookup = {p[:3]: i for i, p in enumerate(points)}
        targets = [lookup[xyz] for xyz in struct.iter_unpack("<3f", links)]
    else:
        targets = [x[0] for x in struct.iter_unpack("<h", links)]
    edges = set()
    k = 0
    for i, p in enumerate(points):
        for j in targets[k : k + p[3]]:
            if 0 <= j < len(points) and i != j:
                edges.add((min(i, j), max(i, j)))
        k += p[3]
    if k != len(targets):
        raise ValueError("Unexpected path link count")
    return dict(
        nodes=[[round(y), round(x)] for x, y, z, count in points],
        edges=[list(e) for e in sorted(edges)],
    )


class Records:
    def __init__(self, folder, src, stack):
        self.raw = stack.enter_context(
            closing(source_connection(folder / "raw.sqlite"))
        )
        self.files = {}
        for plugin in src["files"]:
            if not plugin["selected"]:
                continue
            f = stack.enter_context(safe(game(), plugin["name"]).open("rb"))
            names = [a.lower() for a in plugin["masters"] + [plugin["name"]]]
            self.files[plugin["name"]] = (
                stack.enter_context(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)),
                names,
            )

    def rows(self, kinds, context=False):
        sql = (
            "SELECT sig,form,flags,plugin,offset,length,world,cell,"
            + ("winners.id" if context else "raw.id")
            + " FROM raw "
            + ("LEFT " if context else "")
            + "JOIN winners USING(id) WHERE sig in ("
            + ",".join("?" for a in kinds.split())
            + ") ORDER BY raw.id"
        )
        for sig, id, flags, plugin, start, n, world, cell, winner in self.raw.execute(
            sql, kinds.split()
        ):
            if not winner and sig != "CELL" or flags & 32:
                continue
            buf, names = self.files[plugin]
            if sig in ("REFR", "ACRE", "ACHR") and not flags & 0x40000:
                # Skip static scenery and actors without a useful reference type.
                if (
                    buf[start + 20 : start + 24] == b"NAME"
                    and u32(buf[start + 26 : start + 30]) not in self.ids[plugin]
                ):
                    continue
            yield (
                sig,
                id,
                flags,
                world,
                cell,
                names,
                list(subrecords(payload(buf[start + 20 : start + n], flags))),
            )


def val(f, k):
    return string(f.get(k, b""))


SCHOOLS = [
    "Alteration",
    "Conjuration",
    "Destruction",
    "Illusion",
    "Mysticism",
    "Restoration",
]
RANKS = ["Novice", "Apprentice", "Journeyman", "Expert", "Master"]
RACES = dict(
    Khajiit="NEYE",
    Argonian="WABR",
    Imperial="CHRM",
    Breton="SHLD",
    Redguard="FOHE",
    DarkElf="Z002",
    HighElf="FOSP",
    Orc="RSMA",
    Nord="FRDG",
    WoodElf="COCR",
)


def magic(records, texts):
    options = dict(job=[], race=[], birthsign=[])
    icons = {}
    effects = {}
    vendors = defaultdict(set)

    def icon(name, path):
        if path:
            icons[name] = "textures/" + path.replace("\\", "/").lower()
            return name

    for school in SCHOOLS:
        icon(school, "menus/class/attributes/load_image_" + school + ".dds")
    for sig, id, flags, world, cell, names, fs in records.rows(
        "MGEF CLAS RACE BSGN NPC_"
    ):
        f = dict(reversed(fs))
        ed = val(f, b"EDID")
        name = val(f, b"FULL")
        data = f.get(b"DATA", b"")
        path = val(f, b"ICON")
        if sig == "MGEF":
            school = u32(data[12:16])
            effects[ed] = (
                name,
                SCHOOLS[school] if school < 6 else "",
                icon(ed, "menus/icons/" + path) if path else None,
                struct.unpack_from("<f", data, 4)[0],
            )
        elif sig == "NPC_":
            ai = f.get(b"AIDT", b"")
            if name and len(ai) > 5 and ai[5] & 8:
                for t, v in fs:
                    if t == b"SPLO" and u32(v):
                        vendors[identity(u32(v), names)].add(name)
        elif (
            sig == "BSGN"
            or sig == "CLAS"
            and data[40] & 1
            or sig == "RACE"
            and data[32] & 1
        ):
            field = dict(BSGN="birthsign", CLAS="job", RACE="race")[sig]
            options[field].append(
                dict(
                    name=name,
                    description=val(f, b"DESC"),
                    icon=RACES.get(ed) if field == "race" else icon(field + ed, path),
                )
            )
    for rows in options.values():
        rows.sort(key=lambda r: r["name"])
    spells = []
    guide = {}
    for n, p in texts.items():
        if n in (494, 495):
            for title, school, rank, target in re.findall(
                r"(?im)^(.+?) (Alteration|Conjuration|Destruction|Illusion|Mysticism|Restoration) (Novice|Apprentice|Journeyman|Expert|Master) [^\n]*?\bon (Touch|Target|Self)\b",
                p,
            ):
                guide[key(title)] = (n, rank.title(), target.title(), school.title())
        if n not in range(25, 31):
            continue
        sections = re.split(r"([A-Z]+) SPELLS", p)
        for school, section in zip(sections[1::2], sections[2::2]):
            for title, rank, target in re.findall(
                r"(?im)^([^\n]{2,55}?)\s+(Novice|Apprentice|Journeyman|Expert|Master)\s+(Touch|Target|Self)\b",
                section,
            ):
                guide[key(title)] = (n, rank.title(), target.title(), school.title())
    for sig, id, flags, world, cell, names, fs in records.rows("SPEL"):
        f = dict(reversed(fs))
        ed = val(f, b"EDID")
        name = val(f, b"FULL")
        typ, cost, level, bits = struct.unpack_from("<B3xIB3xB", f[b"SPIT"])
        rows = []
        for t, v in fs:
            if t == b"EFIT":
                code, amount, area, seconds, target, actor = struct.unpack_from(
                    "<4s5I", v
                )
                code = string(code)
                label, school, img, unit = effects.get(code, (code, "", None, None))
                if code.endswith("AT") and actor < 8:
                    label = label.replace(
                        "Attribute",
                        [
                            "Strength",
                            "Intelligence",
                            "Willpower",
                            "Agility",
                            "Speed",
                            "Endurance",
                            "Personality",
                            "Luck",
                        ][actor],
                    )
                if code.endswith("SK") and 12 <= actor < 33:
                    label = label.replace("Skill", SKILLS[actor - 12])
                target_name = ["Self", "Touch", "Target"][target] if target < 3 else "Other"
                weight = effect_base(unit, amount, seconds, area, target_name) if unit is not None else None
                rows.append(
                    dict(
                        code=code,
                        name=label or code,
                        school=school,
                        icon=img,
                        amount=amount,
                        area=area,
                        seconds=seconds,
                        target=target_name,
                        baseCost=weight,
                        weight=weight,
                    )
                )
            elif t == b"SCIT" and rows and len(v) >= 8 and u32(v[4:8]) < 6:
                rows[-1]["school"] = SCHOOLS[u32(v[4:8])]
            elif t == b"FULL" and rows and rows[-1]["code"] == "SEFF":
                rows[-1]["name"] = string(v)
        major = max(rows, key=lambda a: a["weight"] or 0, default={})
        for r in rows:
            del r["weight"]
        rank = RANKS[level] if level < 5 else None
        hit = guide.get(key(name)) if typ == 0 else None
        school = major.get("school", "")
        mixed = len(set(a["school"] for a in rows)) > 1
        checked = bool(
            hit
            and hit[1] == rank
            and any(a["target"] == hit[2] and a["school"] == hit[3] for a in rows)
        )
        spells.append(
            dict(
                id=id,
                editor=ed,
                name=name or ed or id,
                standard=ed.startswith("Standard") and typ == 0,
                playerSource=player_source(ed, name, typ, vendors[id], bits),
                kind=["Spell", "Disease", "Power", "Lesser power", "Ability", "Poison"][
                    typ
                ],
                cost=cost,
                auto=not bits & 1,
                calculatedBase=sum(max(1, floor(e["baseCost"])) for e in rows)
                if not bits & 1 and rows and all(e["baseCost"] is not None for e in rows) else None,
                rank=rank,
                school=school,
                mixed=mixed,
                effects=rows,
                vendors=sorted(vendors[id]),
                page=hit[0] if hit else None,
                guide=hit,
                checked=checked,
            )
        )
    return options, icons, sorted(spells, key=lambda s: s["name"].lower()), guide


def base_kind(sig, ed, name, f, flags):
    lower = ed.lower()
    if sig == "DOOR":
        return "Door"
    if sig == "CONT":
        if "boss" in lower:
            return "Boss chest"
        if re.search(
            "chest|loot|coffin|sarcoph|treasure|strongbox|cask|hollow|reliquary", lower
        ):
            return "Container"
    if sig == "BOOK" and len(f.get(b"DATA", b"")) > 1 and f[b"DATA"][1] < 21:
        return "Skill book"
    if sig == "FLOR" and "nirnroot" in lower:
        return "Nirnroot"
    if sig == "FLOR" and "wisp" in lower:
        return "Ingredient"
    if sig in ("MISC", "SLGM", "KEYM", "ARMO", "WEAP", "BOOK", "CLOT", "ALCH"):
        if re.search(
            "^gem[0-6]|welkynd|varla|ayleidstatue|greatstone|madnessore|ambermatrix|madnessmatrix|shadowbanish|bezoar",
            lower,
        ):
            return "Treasure"
        if "amelion" in lower:
            return "Heirloom"
        if flags & 1024 and name:
            return "Quest item"
        if sig == "KEYM" and name:
            return "Key"
        if b"ENAM" in f and sig in ("ARMO", "WEAP", "CLOT"):
            return "Enchanted"
    if sig == "ACTI":
        if re.search(
            "secret|hidden|pullrope|roperock|lever|switch|pushblock|pullchain|movablewall|button|pushstone",
            lower,
        ):
            return "Mechanism"
        if (
            re.search(
                "trap|cavein|tripwire|swingmace|fallingrock|spikepit|swinglog", lower
            )
            and "dummy" not in lower
        ):
            return "Hazard"
    if sig in ("LVLC", "NPC_", "CREA") and "boss" in lower:
        return "Boss"


WORLDS = {
    "classic:oblivion.esm:00003C": "Cyrodiil",
    "classic:oblivion.esm:009F18": "Shivering Isles",
}


def interiors(records):
    bases = {}
    containers = {}
    for sig, id, flags, world, cell, names, fs in records.rows(
        "DOOR ACTI CONT CREA LVLC NPC_ ARMO WEAP CLOT BOOK ALCH KEYM MISC SLGM FLOR"
    ):
        f = dict(reversed(fs))
        name = val(f, b"FULL")
        ed = val(f, b"EDID")
        kind = base_kind(sig, ed, name, f, flags)
        if sig == "CONT":
            containers[id] = (
                name,
                ed,
                [
                    identity(u32(v), names)
                    for t, v in fs
                    if t == b"CNTO"
                    and u32(v)
                    and int.from_bytes(v[4:8], "little", signed=True) > 0
                ],
            )
        if kind:
            if kind == "Skill book":
                name += " · " + SKILLS[f[b"DATA"][1]]
            bases[id] = (kind, name or re.sub("(?<=[a-z])(?=[A-Z])", " ", ed), ed)
    contents = {}
    for id, (name, ed, items) in containers.items():
        # Leveled lists and scripted additions cannot be guaranteed.
        fixed = sorted(
            {
                bases[item][1]
                for item in items
                if item in bases
                and bases[item][0]
                in {
                    "Quest item",
                    "Skill book",
                    "Key",
                    "Treasure",
                    "Enchanted",
                    "Heirloom",
                }
            }
        )
        if fixed:
            contents[id] = fixed
            bases.setdefault(id, ("Container", name or "Container", ed))
    records.ids = {
        p: {
            (names.index(plug) << 24) + int(local, 16)
            for _, plug, local in (id.split(":") for id in bases)
            if plug in names
        }
        for p, (_, names) in records.files.items()
    }
    zones = {}
    lookup = defaultdict(list)
    doors = {}
    links = defaultdict(set)
    exterior = defaultdict(list)
    for sig, id, flags, world, cell, names, fs in records.rows("CELL PGRD", True):
        f = dict(reversed(fs))
        if sig == "CELL":
            last = id
            if world is None and f.get(b"DATA", b"\0")[0] & 1:
                name = val(f, b"FULL")
                zones[id] = dict(
                    id=id,
                    name=name or val(f, b"EDID"),
                    editor=val(f, b"EDID"),
                    points=[],
                    nodes=[],
                    edges=[],
                    plants=0,
                )
        elif last in zones:
            zones[last].update(graph(f))
    for id, z in zones.items():
        if "duplicate" not in z["editor"].lower():
            lookup[key(z["name"])].append(id)
    for sig, id, flags, world, cell, names, fs in records.rows("REFR ACRE ACHR"):
        if cell not in zones and world not in WORLDS:
            continue
        f = dict(fs)
        if not f.get(b"NAME") or len(f.get(b"DATA", b"")) < 12:
            continue
        base = identity(u32(f[b"NAME"]), names)
        if base not in bases:
            continue
        kind, name, ed = bases[base]
        x, y, z = struct.unpack_from("<3f", f[b"DATA"])
        if kind == "Ingredient":
            if cell in zones:
                zones[cell]["plants"] += 1
            continue
        if kind == "Door" and b"XTEL" not in f:
            continue
        p = dict(id=id, name=name, kind=kind, x=round(x), y=round(y), z=round(z))
        if base in contents:
            p["contents"] = contents[base]
            p["hint"] = "Listed contents · " + ", ".join(contents[base])
            p["priority"] = 40
        if flags & 2048:
            p["conditional"] = True
        if b"XLOC" in f:
            p["locked"] = True
        if kind == "Door":
            doors[id] = (cell, identity(u32(f[b"XTEL"]), names), p)
        if cell in zones:
            zones[cell]["points"].append(p)
        elif world in WORLDS:
            exterior[WORLDS[world]].append(p)
    for id, (a, target, p) in doors.items():
        if target not in doors:
            continue
        b = doors[target][0]
        if a in zones and b in zones:
            links[a].add(b)
            links[b].add(a)
            p.update(name=zones[b]["name"], to=b)
        elif a in zones:
            p.update(name="Outside", exit=True)
        elif b in zones:
            p.update(name=zones[b]["name"], to=b)
    return zones, lookup, links, exterior


ALIASES = {
    "whitmondfarm": "whitmond",
    "shrineofsanguine": "sanguineshrine",
    "faregylinn": "faregyl",
    "nocturnalshrine": "nocturnalsshrine",
    "veyondcave": "veyondscave",
    "fathisarenstower": "fathisarenstowerakatempleoftheemperorzero",
    "mouthofthepanther": "themouthofthepanther",
    "thedrunkendragoninn": "drunkendragoninn",
    "fortontus": "fortontu",
    "sundercliffwatch": "sundercliffkeep",
    "fatrampcamp": "fatratcamp",
}
WIKI_KEYS = {
    "imperialcitysewersnorthexit": "imperialsewersnorthexit",
    "imperialsewersoutheastexit": "imperialsewerssoutheastexit",
    "knightsofthethornlodge": "knightsofthethornheadquarters",
}


def compare(wiki, prima, zones):
    checks = []

    def check(what, a, b):
        checks.append(dict(field=what, expected=a, actual=b, match=a == b))

    count = len(zones)
    if wiki and wiki["size"] != "-":
        check(
            "UESP · size",
            {"S": "1", "M": "2–3", "L": "4+"}[wiki["size"]],
            ("1" if count == 1 else "2–3" if count <= 3 else "4+")
            if count
            else "Unmapped",
        )
    if prima:
        text = prima["text"].lower()
        n = re.search(
            r"(?<!top )(?<!bottom )\b(one|two|three|four|five|single|[1-5])[ -](?:level|zone)s?\b",
            text,
        )
        if n:
            word = n[1].replace("single", "one")
            expected = (
                int(word)
                if word.isdigit()
                else ["", "one", "two", "three", "four", "five"].index(word)
            )
            check("Prima · levels", str(expected), str(count) if count else "Unmapped")
        kinds = {p["kind"] for z in zones for p in z["points"]}
        for pattern, kind in [
            ("boss (?:treasure )?(?:chest|coffin)", "Boss chest"),
            ("cave-in|trap", "Hazard"),
            ("skill book", "Skill book"),
        ]:
            if re.search(pattern, text) and not re.search(
                r"\b(?:no|without) (?:a )?(?:" + pattern + ")", text
            ):
                check(
                    "Prima · " + kind,
                    "Mentioned",
                    "Mentioned" if kind in kinds else "Unresolved",
                )
        if wiki:
            for tag in wiki["tags"]:
                if tag != "Quest site" and re.search(
                    r"\b" + re.escape(tag.rstrip("s").lower()) + r"s?\b", text
                ):
                    check("UESP + Prima · inhabitants", tag, tag)
    return checks


def place(r, zones, lookup, links, exterior, index):
    name = key(r["name"])
    wiki = PLACES.get(WIKI_KEYS.get(name, name))
    entry = index.get(ALIASES.get(name, name))
    near = sorted(
        ((p["x"] - r["x"]) ** 2 + (p["y"] - r["y"]) ** 2, p["id"], p)
        for p in exterior[r["world"]]
        if abs(p["x"] - r["x"]) < 2200 and abs(p["y"] - r["y"]) < 2200
    )
    near = [p for dist, _, p in near if dist < 2200**2]
    related = {
        "fortgrief": ["thehuntersrun", "thehuntersabyss"],
        "fathisarenstower": ["bravilwizardslair", "bravilwizardsgrotto"],
        "cann": [
            "cannthegreathall",
            "cannamphitheater",
            "cannhallsoftranquility",
            "cannarena",
            "cannarenasubstratum",
        ],
    }
    start = sorted(lookup.get(name, []), key=lambda id: -len(zones[id]["nodes"]))
    if name == "dunbarrowcove":
        start = [id for id, z in zones.items() if z["editor"] == "DLDunbarrowHaven"]
    if name == "templeoftheancestormoths":
        start = [id for id, z in zones.items() if z["editor"] == "TempleMothCatacombs"]
    entrance = next((p for p in near if p.get("to") in start), None)
    via = "Name"
    if not start and r["category"] in ("Ayleid ruin", "Cave", "Fort", "Mine"):
        entrance = next((p for p in near if p.get("to")), None)
        if entrance:
            start = [entrance["to"]]
            via = "Nearby door · check entrance"
    ids = start[:1] if not entrance else [entrance["to"]]
    if (
        r["category"] in ("Ayleid ruin", "Cave", "Fort", "Mine")
        or wiki
        and wiki["size"] != "-"
    ):
        for a in ids:
            for b in sorted(links[a]):
                editor = zones[b]["editor"]
                bounds = {
                    "smugglerscave": "AnvilCastleSmugglersCave",
                    "dunbarrowcove": "DLDunbarrow",
                    "templeoftheancestormoths": "TempleMothCatacombs",
                    "brumacaverns": "BrumaCaverns",
                    "imperialcitysewersnorthexit": "ImperialSewerSystemN",
                    "imperialsewersoutheastexit": "ImperialSewerSystemSE",
                    "theoldway": "ImperialSewerSystemTG11",
                }
                if name in bounds and not editor.startswith(bounds[name]):
                    continue
                if b not in ids and len(ids) < 24:
                    ids.append(b)
    if name == "dunbarrowcove":
        ids = [
            id for id, z in zones.items() if z["editor"].startswith("DLDunbarrowHaven")
        ]
    if name in related:
        via = "Related interiors"
        ids = [id for alias in related[name] for id in lookup[alias]]
    section = [zones[a] for a in ids if zones[a]["points"] or zones[a]["nodes"]]
    if r["id"] == TOMB:
        for zone in section:
            for point in zone["points"]:
                short = point["id"].split(":")[-1]
                if short in TIPS:
                    point["letter"], point["hint"] = TIPS[short]
                    point["priority"] = list(TIPS).index(short)
                    point["kind"] = {
                        "016E48": "Mechanism",
                        "016E46": "Mechanism",
                        "016E4F": "Hazard",
                        "090CC0": "Boss chest",
                        "090CC6": "Boss",
                    }.get(short, point["kind"])
        via = "Entrance and linked doors"
    checks = compare(wiki, entry, section)
    if r["id"] == TOMB:
        for level, expected in enumerate((10, 7)):
            actual = (
                sum("letter" in p for p in section[level]["points"])
                if len(section) > level
                else 0
            )
            checks.append(
                dict(
                    field=f"UESP · zone {level + 1} highlighted placements",
                    expected=str(expected),
                    actual=str(actual),
                    match=expected == actual,
                )
            )
        count = sum(p["kind"] == "Heirloom" for z in section for p in z["points"])
        checks.append(
            dict(
                field="UESP · Brusef's equipment",
                expected="7",
                actual=str(count),
                match=count == 7,
            )
        )
    return dict(
        id=r["id"],
        name=r["name"],
        world=r["world"],
        zones=section,
        near=near,
        via=via,
        wiki=wiki,
        prima=entry,
        alias=bool(entry and name in ALIASES),
        checks=checks,
        mapHash=digest(
            dict(
                id=r["id"],
                world=r["world"],
                x=r["x"],
                y=r["y"],
                zones=section,
                near=near,
            )
        ),
        notesHash=digest(
            dict(wiki=wiki, prima=entry, tips=TIPS if r["id"] == TOMB else {})
        ),
    )


def assemble(folder, path):
    verify(folder)
    src = read(folder / "source-manifest.json")
    check_sources(game(), src)
    texts = pages(path)
    index = notes(texts)
    with ExitStack() as stack:
        records = Records(folder, src, stack)
        db = stack.enter_context(closing(source_connection(folder / "catalog.sqlite")))
        locations = [
            json.loads(p)
            for (p,) in db.execute(
                "select payload from entities where type='locations' order by id"
            )
        ]
        roads = {}
        for _, id, _, _, _, _, fs in records.rows("ROAD"):
            if id.endswith((":068BC3", ":080EEC")):
                roads["Cyrodiil" if id.endswith(":068BC3") else "Shivering Isles"] = (
                    graph(dict(fs), True)
                )
        options, icons, spells, table = magic(records, texts)
        zones, lookup, links, exterior = interiors(records)
        for item in PLACES.values():
            if key(item["name"]) not in {
                WIKI_KEYS.get(key(r["name"]), key(r["name"])) for r in locations
            }:
                locations.append(
                    dict(
                        name=item["name"],
                        category="Interior",
                        id="guide-" + key(item["name"]),
                        world="Interior",
                        x=0,
                        y=0,
                    )
                )
        matched_notes = {ALIASES.get(key(r["name"]), key(r["name"])) for r in locations}
        for item_id, entry in index.items():
            if item_id not in matched_notes:
                locations.append(
                    dict(
                        name=entry["name"],
                        category="Prima reference",
                        id="guide-prima-" + item_id,
                        world="Interior",
                        x=0,
                        y=0,
                    )
                )
        places = {
            r["id"]: place(r, zones, lookup, links, exterior, index) for r in locations
        }
    # Index exact name mentions separately from numbered map descriptions.
    phrases = {
        re.sub("[^a-z0-9]+", " ", v["name"].lower()).strip(): v["id"]
        for v in places.values()
    }
    if TOMB in places:
        phrases["amelion s tomb"] = TOMB
    lookup_re = re.compile(
        r"\b(?:" + "|".join(sorted(phrases, key=len, reverse=True)) + r")\b"
    )
    for n, text in texts.items():
        for phrase in set(
            lookup_re.findall(
                re.sub("[^a-z0-9]+", " ", text.lower().replace("\x02", ""))
            )
        ):
            places[phrases[phrase]].setdefault("mentions", []).append(n)
    if TOMB in places and 141 in texts:
        quest = " ".join(texts[141].lower().split())
        costs = "1,000 gold" in quest
        items = all(
            w in quest
            and any(
                w in p["name"].lower() and p["kind"] == "Heirloom"
                for z in places[TOMB]["zones"]
                for p in z["points"]
            )
            for w in ["sword", "cuirass"]
        )
        for label, ok in (
            ("UESP + Prima p. 141 · debt", costs),
            ("Prima p. 141 · quest items", items),
        ):
            places[TOMB]["checks"].append(
                dict(
                    field=label,
                    expected="1,000 gold"
                    if label.endswith("debt")
                    else "Sword and cuirass",
                    actual=(
                        "1,000 gold" if label.endswith("debt") else "Sword and cuirass"
                    )
                    if ok
                    else "Unresolved",
                    match=ok,
                )
            )
    for v in places.values():
        v["notesHash"] = digest([v["notesHash"], v.get("mentions", [])])
    check_sources(game(), src)
    rows = list(places.values())
    reports = {
        v["id"]: dict(
            name=v["name"],
            zones=len(v["zones"]),
            zoneHashes={z["id"]: digest(z) for z in v["zones"]},
            wikiHash=digest(v["wiki"]) if v["wiki"] else None,
            markerCounts={z["id"]: len(z["points"]) for z in v["zones"]},
            via=v["via"] if v["zones"] else None,
            wiki=v["wiki"] and v["wiki"]["name"],
            page=v["prima"] and v["prima"]["page"],
            mentions=v.get("mentions", []),
            primaHash=v["prima"] and v["prima"]["sha"],
            alias=v["alias"],
            mapHash=v["mapHash"],
            notesHash=v["notesHash"],
            checks=v["checks"],
        )
        for v in rows
    }
    totals = dict(
        supplemental=sum(x["id"].startswith("guide-") for x in rows),
        places=len(rows),
        interiors=sum(bool(x["zones"]) for x in rows),
        zones=len(set(z["id"] for x in rows for z in x["zones"])),
        wiki=sum(bool(x["wiki"]) for x in rows),
        prima=sum(bool(x["prima"]) for x in rows),
        both=sum(bool(x["wiki"] and x["prima"]) for x in rows),
        agree=sum(c["match"] for x in rows for c in x["checks"]),
        review=sum(not c["match"] for x in rows for c in x["checks"]),
        magic=len(spells),
        standard=sum(s["standard"] for s in spells),
        playerSpells=sum(bool(s["playerSource"]) for s in spells),
        spellRows=len(table),
        spellMatches=sum(s["checked"] for s in spells),
        spellNames=sum(bool(s["guide"]) for s in spells),
    )
    report = dict(
        snapshot=folder.name,
        terrain={
            a["name"]: sha(safe(game(), a["name"]))
            for a in src["archives"]
            if "textures" in a["name"].lower()
        },
        hashMethod="SHA-256. Structured data uses compact UTF-8 JSON with sorted object keys. UESP text uses reviewed innerText. PDF text normalizes soft breaks, carriage returns and curly apostrophes.",
        localMaps={z["id"]: digest(z) for z in zones.values()},
        locationsWithPins=sum(not x["id"].startswith("guide-") for x in rows),
        guide=EXPECTED if path else None,
        plugins={p["name"]: p["sha256"] for p in src["files"] if p["selected"]},
        uesp=SOURCES,
        totals=totals,
        locations=reports,
        roads={world: digest(data) for world, data in roads.items()},
        magic=digest(spells),
        pages={str(n): text_hash(s) for n, s in texts.items()},
        spellChecks={
            s["id"]: dict(
                name=s["name"], guide=s["guide"], checked=s["checked"], sha=digest(s)
            )
            for s in spells
        },
        unmatchedSpellRows=[
            dict(nameKey=k, page=v[0])
            for k, v in table.items()
            if not any(key(s["name"]) == k and s["guide"] for s in spells)
        ],
        unmatchedWiki=[
            v["name"]
            for k, v in PLACES.items()
            if v["name"] not in {r["wiki"] for r in reports.values()}
        ],
        unmatchedGuide=[
            (v["page"], v["number"])
            for v in index.values()
            if v not in [r["prima"] for r in rows]
        ],
    )
    return dict(
        options=options,
        icons=icons,
        spells=spells,
        places=places,
        roads=roads,
        report=report,
    )


@lru_cache(1)
def cached(folder, path, version):
    directory = root() / "field-guide"
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / (version + ".json.gz")
    stamp = file.with_suffix(".sha256")
    if file.exists() and stamp.exists() and stamp.read_text() == sha(file):
        return json.loads(gzip.decompress(file.read_bytes()))
    data = assemble(folder, path)
    tmp = file.with_suffix("." + str(os.getpid()) + ".tmp")
    tmp.write_bytes(gzip.compress(canonical(data), compresslevel=5, mtime=0))
    tmp.replace(file)
    stamp.write_text(sha(file))
    return data


def fieldbook():
    folder = current()
    if not folder:
        raise HTTPException(409, "Import a Classic catalog first.")
    try:
        with lock:
            path = book()
            version = digest(
                [
                    folder.name,
                    sha(Path(__file__)),
                    sha(Path(__file__).with_name("wiki.py")),
                    sha(Path(__file__).with_name("magic.py")),
                    EXPECTED if path else None,
                ]
            )
            return cached(folder, path, version)
    except (OSError, ValueError, KeyError, struct.error) as e:
        raise HTTPException(
            409,
            "Field guide unavailable. Verify the local catalog and Classic game files.",
        ) from e


@router.get("/reference/fieldbook")
def summary():
    data = fieldbook()
    return dict(
        **data["report"]["totals"],
        options=data["options"],
        guide=bool(data["report"]["guide"]),
    )


@router.get("/reference/audit")
def audit():
    report = dict(fieldbook()["report"], amelionImage=PICTURE if picture() else None)
    return Response(
        canonical(dict(report=report, sha256=digest(report))),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="atlas-field-checks.json"'
        },
    )


@router.get("/reference/spells")
def spells():
    return fieldbook()["spells"]


@router.get("/characters/{cid}/spell-costs")
def character_spell_costs(cid: str):
    from .progress import connection, profile

    with connection() as db:
        magic = profile(db, cid).get("steam", {}).get("magic") or {}
    skills, luck = magic.get("skills"), magic.get("luck")
    return {s["id"]: spell_cost(s, skills, luck) for s in fieldbook()["spells"]}


@router.get("/reference/directory")
def directory():
    return [
        dict(
            id=id,
            name=x["name"],
            world=x.get("world"),
            zones=len(x["zones"]),
            wiki=bool(x["wiki"]),
            page=x["prima"] and x["prima"]["page"],
            alias=x["alias"],
            review=any(not c["match"] for c in x["checks"]),
            finds=sorted(
                {
                    item
                    for p in [*x["near"], *(p for z in x["zones"] for p in z["points"])]
                    for item in [
                        *p.get("contents", []),
                        ("Boss " + p["name"].lower())
                        if p["kind"] == "Boss chest"
                        else p["name"]
                        if p["kind"]
                        not in ("Door", "Container", "Hazard", "Boss", "Mechanism")
                        else "",
                    ]
                    if item
                }
            ),
        )
        for id, x in fieldbook()["places"].items()
    ]


@router.get("/reference/roads")
def roads():
    return fieldbook()["roads"]


@router.get("/reference/places/{key}")
def detail(key: str):
    info = fieldbook()["places"].get(key)
    if not info:
        raise HTTPException(404, "Unknown place")
    return dict(
        **info,
        image=bool(key == TOMB and picture()),
        sources=SOURCES,
        zoneHashes=fieldbook()["report"]["locations"][key]["zoneHashes"],
        wikiHash=fieldbook()["report"]["locations"][key]["wikiHash"],
    )


@router.get("/art/amelion")
def drawing():
    path = picture()
    if not path:
        raise HTTPException(404, "Local image unavailable")
    return Response(path.read_bytes(), media_type="image/png")


@router.get("/art/field/{icon}")
def portrait(icon: str):
    name = fieldbook()["icons"].get(icon)
    record = archive_index(game()).get(name)
    if not record and icon == "BW07":
        record = archive_index(game()).get(fieldbook()["icons"]["Conjuration"])
    if not record:
        raise HTTPException(404, "Icon unavailable")
    im = texture(record)
    im = im.crop(im.getbbox())
    im.thumbnail((384, 384))
    return Response(encode(im, "PNG"), media_type="image/png")


verify_lock = threading.Lock()


@router.post("/reference/verify")
def recheck():
    """Rebuild in memory from local sources and compare to the indexed snapshot."""
    if not verify_lock.acquire(blocking=False):
        raise HTTPException(409, "A field guide check is already running.")
    try:
        original = fieldbook()["report"]
        folder = current()
        if folder is None or folder.name != original["snapshot"]:
            raise HTTPException(409, "Catalog changed. Reload before checking.")
        path = book()
        if path and sha(path) != EXPECTED:
            raise HTTPException(409, "The guide file changed. Check your copy.")
        fresh = assemble(folder, path)["report"]
        mismatches = [
            key
            for key, value in fresh.items()
            if digest(value) != digest(original.get(key))
        ]
        return dict(
            ok=not mismatches,
            changed=mismatches,
            sha256=digest(fresh),
            guide=bool(path),
            zones=len(fresh["localMaps"]),
            places=len(fresh["locations"]),
            picture=bool(picture()),
        )
    except (OSError, ValueError, KeyError, struct.error) as err:
        raise HTTPException(
            409,
            "Source verification failed. Check the game files, guide and catalog before reimporting.",
        ) from err
    finally:
        verify_lock.release()
