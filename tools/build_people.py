"""Build the private Classic NPC reference, without touching any character files.
Use the Feb 2025 UESP text snapshot and original OB/SI portrait archive indexes.
Run with PYTHONPATH=backend. See docs/PEOPLE.md for the input contract.
"""

import argparse
import html
import json
import re
import struct
import zlib
from collections import defaultdict, Counter
from contextlib import ExitStack, closing
from pathlib import Path
from PIL import Image
from atlas.catalog import current, verify, read, source_connection
from atlas.config import digest, canonical, sha, PROJECT
from atlas.fieldbook import (
    Records,
    game,
    book,
    fieldbook,
    pages,
    EXPECTED,
    text_hash,
    check_sources,
    val,
)
from atlas.tes4 import u32, identity

if __package__:
    from .essential import EssentialIndex, is_essential
    from .people_stories import sentences, story
    from .place_facts import place_facts
    from .story_checks import check_stories
else:
    from essential import EssentialIndex, is_essential
    from people_stories import sentences, story
    from place_facts import place_facts
    from story_checks import check_stories

SOURCE = {
    "npc25.json": "982bc8c5c690536bf052ad2606c605d844b51cbcccf36b547779436237ac05ec",
    "images18.json": "4933c9dae1bafa2badd38b5f44b9f4068934b61886db89796eec13cda07ee778",
    "images14.json": "38cb2c1d2722e1826bcfa5a128f21264ce4405ccedfa692b432ac827ed1650e2",
}
PLUGINS = {
    "knightsofthenine": "knights",
    "fightersstronghold": "dlcbattlehorncastle",
    "thievesden": "dlcthievesden",
    "mehrunesrazor": "dlcmehrunesrazor",
    "vilelair": "dlcvilelair",
    "wizardstower": "dlcfrostcrag",
}
ALT_IMAGES = {
    "Oblivion:Agronak gro-Malog": "OB-npc-Gray Prince.jpg",
    "Oblivion:Grantham Blakeley": "OB-npc-Grantham Blakeley 2.jpg",
    "Shivering:Dylora": "SI-npc-Dylora.jpg",
}
EXTRA = {
    "Oblivion:Brother Martin": ["Martin Septim"],
    "Oblivion:Uriel Septim VII": ["Emperor Uriel Septim VII", "Uriel Septim"],
    "Oblivion:Agronak gro-Malog": ["The Gray Prince", "Gray Prince"],
    "Oblivion:Hieronymus Lex": ["Captain Lex"],
    "Oblivion:The Gray Fox": ["Gray Fox"],
}
# Never infer a specific person from a common noun in the guide or journal.
GENERIC = set(
    "stranger|a stranger|the stranger|test subject|adventurer|ghost|refugee|prisoner|victim|bandit|vampire|necromancer|forester|guard|battlemage|captain|pirate|mage apprentice|mage scholar|conjurer|hunter|fighter|dark brotherhood murderer|imperial legion soldier|imperial watch|marauder|heretic|zealot|priest of order|knight of order|assassin|beggar|merchant|maniac|town guard|orc|redguard|high elf|dark elf|nord|wood elf|knight|imperial|kill me|scout|mage|witch|knight of the nine|courier|monk|herald|knight of the thorn|archer|dead body|test|the prophet|prophet|the messenger|speaker|jailer|messenger|dead guard|vampire hunter|black bow bandit|blackwood company guard|dark seducer|golden saint|dremora|mythic dawn agent|necromancer adept|murderer|arena spectator|royal guard|arena combatant|gatekeeper|the gatekeeper|shivering isles|madman|the gray cowl|knight of the white stallion|shepherd|bouncer|guard captain|the listener|dark guardian|the count|city guard|yellow arena combatant|arena combatant|imperial legion battlemage".split(
        "|"
    )
)


def key(v):
    return re.sub("[^a-z0-9]", "", v.casefold())


def clean(v):
    v = html.unescape(v).replace("_", " ").replace("’", "'")
    v = re.sub(
        r"<!--.*?-->|<ref.*?</ref>|<ref[^>]*/>|[{][{][^{}]*[}][}]", "", v, flags=re.I
    )
    v = re.sub(
        r"\[\[([^]|]+)(?:\|([^]]+))?\]\]", lambda m: m[2] or m[1].split(":")[-1], v
    )
    v = re.sub(r"<br\s*/?>", " · ", v, flags=re.I).replace("''", "")
    v = " ".join(v.split()).strip(" ·,;")
    return v if not re.search(r"[<>{}\[\]|=]", v) and len(v) < 140 else ""


def fields(text):
    part = re.split(r"\{\{NPC Summary", text, flags=re.I)
    if len(part) < 2:
        return {}
    return {
        k.lower(): v.strip()
        for k, v in re.findall(
            r"(?m)^[ \t]*\|[ \t]*([a-z0-9]+)[ \t]*=[ \t]*([^\n]*)",
            part[1].split("\n}}")[0],
            re.I,
        )
    }


def formids(raw, mod):
    for prefix, digits in re.findall(r"(?i)\b(00|xx)([a-f0-9]{6})\b", raw):
        if prefix == "00":
            plugin = "oblivion.esm"
        elif key(mod) in PLUGINS:
            plugin = PLUGINS[key(mod)] + ".esp"
        else:
            continue
        yield "classic:" + plugin + ":" + digits.upper()


def read_game(folder, src):
    actors, labels, placed = {}, {}, defaultdict(set)
    with ExitStack() as stack:
        rec = Records(folder, src, stack)
        for sig, id, _, _, _, names, fs in rec.rows("NPC_ RACE CLAS"):
            f = dict(reversed(fs))
            if sig != "NPC_":
                labels[id] = val(f, b"FULL") or val(f, b"EDID")
                continue
            acbs = f.get(b"ACBS", b"")
            if len(acbs) < 12 or not val(f, b"FULL"):
                continue
            flags = u32(acbs)
            aid = f.get(b"AIDT", b"")
            services = u32(aid[4:]) if len(aid) >= 8 else 0
            actors[id] = dict(
                name=val(f, b"FULL"),
                race=identity(u32(f[b"RNAM"]), names),
                job=identity(u32(f[b"CNAM"]), names),
                gender="Female" if flags & 1 else "Male",
                essential=is_essential(flags),
                level=None if flags & 128 else struct.unpack_from("<h", acbs, 10)[0],
                magic=bool(services & 0x800),
                recharge=bool(services & 0x10000),
                recordHash=digest([(k.decode("ascii"), v.hex()) for k, v in fs]),
            )
        for ref, plugin, detail in rec.raw.execute(
            "select form,plugin,fields from raw join winners using(id) join detail using(id) where sig='ACHR'"
        ):
            target = dict(json.loads(detail)).get("NAME")
            if target:
                placed[identity(u32(bytes.fromhex(target)), rec.files[plugin][1])].add(
                    ref
                )
    for a in actors.values():
        for tag in ("job", "race"):
            a[tag] = labels.get(a[tag], "")
    return actors, placed


def resolve(wiki, actors):
    result = {}
    for title, (rev, body) in wiki.items():
        if title.partition(":")[0] not in ("Oblivion", "Shivering"):
            continue
        for block in re.split(r"\{\{NPC Summary(?! Multi)", body, flags=re.I)[1:]:
            w = fields("{{NPC Summary" + block)
            if not w:
                continue
            mod = {
                "Oblivion:Pelinal Whitestrake": "Knights of the Nine",
                "Oblivion:Drothmeri Steward": "Mehrunes' Razor",
                "Oblivion:Knight of the Nine": "Knights of the Nine",
                "Oblivion:Battlehorn Castle Men-At-Arms": "Fighter's Stronghold",
            }.get(title, clean(w.get("mod", "")))
            w["mod"] = mod
            for id in formids(w.get("baseid", ""), mod):
                if id not in actors:
                    continue
                if id in result and result[id][0] != title:
                    raise ValueError((title, id, result[id][0]))
                result.setdefault(id, (title, rev, w, body))
    return result


def portrait(work, out, files, filename):
    if not filename:
        return None
    photo, index = files[key(filename)]
    data = photo.read_bytes()
    if zlib.crc32(data) != index[-1] or len(data) != index[-2]:
        raise ValueError(photo.name)
    id = sha(photo)
    with Image.open(photo) as im:
        im.load()
        if im.format != "JPEG":
            raise ValueError(photo.name)
        thumb = out / (id + "-sm.jpg")
        if not thumb.exists():
            im.thumbnail((240, 300), Image.Resampling.LANCZOS)
            im.convert("RGB").save(thumb, "JPEG", quality=89)
    if not (out / (id + ".jpg")).exists():
        (out / (id + ".jpg")).write_bytes(data)
    if sha(out / (id + ".jpg")) != id:
        raise ValueError("Image verification failed")
    return dict(file=photo.name, sha=id, smallSha=sha(thumb))


def facts(id, a, record, e, placed, quests):
    title, rev, w, body = record or ("", 0, {}, "")
    mod = clean(w.get("mod", ""))

    def get(k):
        return clean(w.get(k, ""))

    info = e.get("info", {})
    name = e.get("name") or a["name"]
    refs = set(formids(w.get("refid", ""), mod))
    match = []
    different = []
    if record:
        match.append("Base ID")
        if refs:
            (match if placed[id] & refs else different).append("Reference ID")
        for label, gameValue, wikiValue in [
            ("Name", a["name"], re.sub(r" \([^)]*\)$", "", title.split(":", 1)[1])),
            ("Race", a["race"], get("race")),
            ("Class", a["job"], get("class")),
            ("Gender", a["gender"], get("gender")),
            (
                "Level",
                str(a["level"] or ""),
                get("level") if get("level").isdigit() else "",
            ),
        ]:
            if gameValue and wikiValue:
                if key(gameValue) == key(wikiValue):
                    match.append(label)
                else:
                    different.append(f"{label} · {gameValue} / {wikiValue}")
        for label, flag, field in [
            ("Sells spells", "magic", "spell"),
            ("Recharges", "recharge", "recharge"),
        ]:
            if w.get(field) and get(field).lower() != "no":
                (match if a[flag] else different).append(label)
    services = []
    if a["magic"]:
        services.append("Sells spells")
    if a["recharge"]:
        services.append("Recharges")
    if get("train"):
        services.append("Trains " + get("train").replace(", ", " · "))
    for k, label in [
        ("sells", "Merchant"),
        ("repair", "Repairs"),
        ("rent", "Rooms"),
        ("horse", "Horses"),
    ]:
        if w.get(k) and get(k).lower() != "no":
            services.append(label)
    factions = []
    for faction, rank in re.findall(
        r"\{\{Faction\|([^}|]+)(?:\|([^}|]+))?", w.get("faction", ""), re.I
    ):
        if (
            "faction" in faction.lower()
            or not clean(faction)
            or "citizen" in faction.lower()
        ):
            continue
        if re.search(r"\d|Eight Cities Couriers Customers|Horse$|Used for ", faction):
            continue
        factions.append(
            clean(faction)
            + (
                " · " + clean(rank)
                if clean(rank) and not re.search(r"\d", rank)
                else ""
            )
        )
    city = get("city") or get("town")
    site = (
        get("store") or get("loc") or get("house") or info.get("Recorded placement", "")
    )
    names = [name, get("altname"), *EXTRA.get(title, [])]
    if title == "Oblivion:Emperor Uriel Septim":
        names.extend([*EXTRA["Oblivion:Uriel Septim VII"], "Uriel Septim VII"])
    related = {r["id"]: r["name"] for r in e.get("links", []) if r["type"] == "quests"}
    for link in re.findall(r"\{\{Quest Link\|(?:quest=)?([^}|]+)", body, re.I):
        quest = quests.get(key(re.sub(r" \(quest\)$", "", clean(link), flags=re.I)))
        if quest:
            related[quest["id"]] = quest["name"]
    return dict(
        id=id,
        type="people",
        name=name,
        tracked=bool(e),
        race=info.get("Race") or a["race"] or get("race"),
        job=info.get("Class") or a["job"] or get("class"),
        gender=a["gender"],
        level=a["level"],
        city=city,
        site=site,
        realm="Shivering Isles"
        if title.startswith("Shivering:")
        else mod
        if mod and not mod.startswith("Changed")
        else "Cyrodiil",
        affiliations=list(dict.fromkeys(factions))[:3],
        hours=get("avail"),
        services=services,
        quests=[dict(id=q, name=n, type="quests") for q, n in related.items()],
        title=title,
        rev=rev,
        wikiHash=text_hash(body) if body else "",
        recordHash=a["recordHash"],
        matched=match,
        different=different,
        aliases=list(dict.fromkeys(n for n in names if n)),
        mentions=[],
    )


def index_guide(rows, texts):
    aliases = defaultdict(set)
    for i, r in enumerate(rows):
        for n in r["aliases"]:
            if n.lower() not in GENERIC and len(n) >= 3:
                aliases[n.lower()].add(i)
    unique = {k: next(iter(v)) for k, v in aliases.items() if len(v) == 1}
    pattern = re.compile(
        r"(?<![\w-])(?:"
        + "|".join(map(re.escape, sorted(unique, key=len, reverse=True)))
        + r")(?![\w-])"
    )
    for r in rows:
        r["links"] = [a for a in r["aliases"] if a.lower() in unique]
    for page, text in texts.items():
        s = " ".join(text.replace("\u00ad", "").split()).lower()
        seen = set()
        for m in pattern.finditer(s):
            i = unique[m[0]]
            if i in seen:
                continue
            r = rows[i]
            # Exact context on the same PDF page is evidence of co-occurrence only.
            clues = list(
                dict.fromkeys(
                    [q["name"] for q in r["quests"]]
                    + [
                        r["city"],
                        *r["site"].split(" · "),
                        *[a.split(" · ")[0] for a in r["affiliations"]],
                    ]
                )
            )
            context = next(
                (
                    v
                    for v in clues
                    if len(v) > 4
                    and v.lower() not in unique
                    and re.search(r"(?<!\w)" + re.escape(v.lower()) + r"(?!\w)", s)
                ),
                "",
            )
            r["mentions"].append([page, context])
            seen.add(i)


def build(work, out, *, media=None):
    # build_cities imports the NPC field parsers in this module.
    if __package__:
        from .build_cities import CHECKS
    else:
        from build_cities import CHECKS

    public = media is not None
    inputs = {"places25.json": CHECKS["places25.json"]}
    if not public:
        inputs.update(SOURCE)
    for name, expected in inputs.items():
        if sha(work / name) != expected:
            raise ValueError("Source digest mismatch for " + name)
    wiki_all = read(work / "places25.json")
    wiki = wiki_all if public else read(work / "npc25.json")
    essential = EssentialIndex(wiki_all)
    folder = current()
    manifest = verify(folder)
    src = read(folder / "source-manifest.json")
    check_sources(game(), src)
    actors, placed = read_game(folder, src)
    byId = resolve(wiki, actors)
    with closing(source_connection(folder / "catalog.sqlite")) as db:
        entries = {
            i: json.loads(payload)
            for i, payload in db.execute(
                "select id,payload from entities where type='people'"
            )
        }
        qlist = [
            dict(id=i, name=n)
            for i, n in db.execute("select id,name from entities where type='quests'")
        ]
    counts = Counter(key(q["name"]) for q in qlist)
    quests = {key(q["name"]): q for q in qlist if counts[key(q["name"])] == 1}
    files = {}
    indexes = (
        {"OB": media, "SI": media}
        if public
        else {
            prefix: read(work / file)
            for prefix, file in [("OB", "images18.json"), ("SI", "images14.json")]
        }
    )
    for p in (work / "photos").glob("*.jpg"):
        index = indexes[p.name[:2]].get(p.name)
        if index:
            files[key(p.name)] = (p, index)
    ALT_IMAGES["Oblivion:Valen Dreth"] = "OB-npc-Valen Dreth.jpg"
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    seen = set()
    # Prefer the native catalog entry, then the first placed version for a quest actor.
    ids = [
        *entries,
        *sorted(byId.keys() - entries.keys(), key=lambda k: (not bool(placed[k]), k)),
    ]
    for id in ids:
        a = actors[id]
        record = byId.get(id)
        e = entries.get(id, {})
        title, rev, w, body = record or ("", 0, {}, "")
        if not e and (
            (title, a["name"]) in seen or a["name"] in {"Bendu Olo", "Lynda Carter"}
        ):
            continue
        seen.add((title, a["name"]))
        r = facts(id, a, record, e, placed, quests)
        r["essential"] = essential.status(id, a["essential"], record)
        filename = ALT_IMAGES.get(title, w.get("image", ""))
        if key(filename) not in files:
            filename = ""
        if (
            not filename
            and title == "Oblivion:Mage Scholar"
            and r["race"] == "Dark Elf"
        ):
            filename = "OB-npc-Dunmer Mage Scholar.jpg"
        r["photo"] = portrait(work, out, files, filename)
        rows.append(r)
    guide = book()
    texts = pages(guide) if guide and sha(guide) == EXPECTED else {}
    index_guide(rows, texts)
    page_hashes = {str(n): text_hash(t) for n, t in texts.items()}
    guide_sentences = sentences(texts)
    by_title = {r["title"]: r["name"] for r in rows if r["title"]}
    for row in rows:
        body = wiki.get(row["title"], (0, ""))[1]
        row["story"] = story(row, body, guide_sentences, by_title, page_hashes)
    places = fieldbook()["places"]
    stories = place_facts(places, wiki_all, texts)
    # Short forms used in quest text and named possessions. Do not use these as
    # additional Prima evidence, and do not infer arbitrary partial-name links.
    firsts = set(
        "Aelwin Agnar Agnete Agronak Algot Andre Arnora Astia Borba Bradon Burz Edgar Graman Grommok Heinrich Kiliban Luronk Mirili Newheim Ongar Raynil Relmyna Rythe Slythe Vicente".split()
    )
    counts = Counter(p["name"].split()[0] for p in rows)
    for p in rows:
        short = p["name"].split()[0]
        if short in firsts and counts[short] == 1 and short not in p["links"]:
            p["links"].append(short)
        if p["name"] in ("Frathen Drothan", "Sickly Bernice"):
            p["links"].append(p["name"].split()[1])
    rows.sort(key=lambda row: row["name"].lower())
    for row in rows:
        row["checksum"] = digest(row)
    coverage = check_stories(rows, actors, places, stories, wiki_all, page_hashes)
    stats = dict(
        total=len(rows),
        catalog=len(entries),
        portraits=sum(bool(r["photo"]) for r in rows),
        uesp=sum(bool(r["matched"]) for r in rows),
        both=sum(bool(r["matched"] and r["mentions"]) for r in rows),
        prima=sum(bool(r["mentions"]) for r in rows),
        context=sum(any(m[1] for m in r["mentions"]) for r in rows),
    )
    dataset = dict(
        schema=1,
        snapshot=manifest["snapshot_id"],
        people=rows,
        placeStories=stories,
        coverage=coverage,
        stats=stats,
        guide=EXPECTED if texts else "",
        pages=page_hashes,
        referenceArchive=inputs["places25.json"],
        indexRev=wiki["Oblivion:NPCs"][0],
        archive=inputs["places25.json" if public else "npc25.json"],
    )
    data = canonical(dataset)
    index = out / "index.json"
    index.write_bytes(data)
    if digest(dataset) != sha(index):
        raise ValueError("Directory checksum mismatch")
    (out / "sha256.txt").write_text(sha(index), encoding="ascii")
    print(stats, coverage, sha(index))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument(
        "--out", type=Path, default=PROJECT / "frontend/public/atlas-people"
    )
    args = parser.parse_args()
    build(args.sources, args.out)
