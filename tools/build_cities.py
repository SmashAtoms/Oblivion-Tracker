"""Build private city guides and the extended people index, independent of saves.
Run with PYTHONPATH=backend and the checked UESP archive directory as input.
"""

import argparse, json
from collections import defaultdict
from contextlib import ExitStack, closing
from pathlib import Path
import re
import zlib

from PIL import Image
from atlas.catalog import current, verify, read, source_connection
from atlas.config import PROJECT, canonical, sha, digest
from atlas.fieldbook import Records, check_sources, game, fieldbook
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
    index = media if media is not None else {
        **read(work / "images18.json"),
        **{
            k: v
            for k, v in read(work / "cityimgs14.json").items()
            if k.startswith("SI-")
        },
    }
    people_file = people_file or PROJECT / "frontend/public/atlas-people/index.json"
    people = read(people_file)
    if (
        people["snapshot"] != stamp
        or sha(people_file) != people_file.with_name("sha256.txt").read_text()
    ):
        raise ValueError("Stale directory")
    out.mkdir(parents=True, exist_ok=True)
    images = {}

    def image(name):
        if name in images:
            return name
        path = work / "cities" / name
        if media is not None and name not in media:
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
        if media is not None and si and not any(p["realm"] == "Shivering Isles" for p in people_by_id.values()):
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
                        q = dict(name=name, category="Non-journal" if side else "UESP", title=ns + name)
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
        profiles=extra,
        directory=sha(people_file),
        index=wiki["Oblivion:Cities"][0],
    )
    (out / "index.json").write_bytes(canonical(dataset))
    (out / "sha256.txt").write_text(digest(dataset), encoding="ascii")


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
