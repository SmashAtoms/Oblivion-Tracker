from .extract import *
from collections import defaultdict
import re, unicodedata


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def fold(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(c)
    )


def ref(r, v):
    if not v or not u32(v):
        return None
    try:
        return identity(u32(v), r["masters"])
    except ValueError:
        return "unresolved:" + r["plugin"] + ":" + v[:4].hex()


def category(ed, rules):
    for city, ids in rules["cities"].items():
        if ed in ids.split():
            return city
    return next(
        (cat for cat, pattern in rules["groups"].items() if re.search(pattern, ed)),
        "Other",
    )


def stages(fields):
    result = []
    entry = None
    for k, v in fields:
        if k == "INDX":
            level = int.from_bytes(v, "little", signed=True)
            result.append(dict(number=level, logs=[]))
            entry = None
        elif k == "QSDT" and result:
            entry = dict(text="", end=bool(v[0]), conditional=False)
            result[-1]["logs"].append(entry)
        elif k in ("CTDA", "CTDT") and entry:
            entry["conditional"] = True
        elif k == "CNAM" and entry:
            s = string(v)
            if not re.search(r"&s\w+;|\ufffd", s):
                entry["text"] = s
    return [s for s in result if any(l["text"] for l in s["logs"])]


def item_info(sig, f):
    buf = f.get("DATA", b"")
    info = {}
    formats = {
        "WEAP": ("IffIII fH", "Type Speed Reach _ Value Health Weight Damage"),
        "ARMO": ("HIIf", "Armor Value Health Weight"),
        "AMMO": ("f4xIfH", "Speed Value Weight Damage"),
        "BOOK": ("2xIf", "Value Weight"),
        "MISC": ("If", "Value Weight"),
        "CLOT": ("If", "Value Weight"),
        "KEYM": ("If", "Value Weight"),
        "SLGM": ("If", "Value Weight"),
        "INGR": ("f", "Weight"),
        "ALCH": ("f", "Weight"),
    }
    if sig in formats:
        fmt, names = formats[sig]
        if len(buf) >= struct.calcsize("<" + fmt):
            info = {
                k: round(v, 2)
                for k, v in zip(names.split(), struct.unpack_from("<" + fmt, buf))
                if k != "_"
            }
    if "Type" in info:
        info["Type"] = dict(
            enumerate(
                [
                    "One-handed blade",
                    "Two-handed blade",
                    "One-handed blunt",
                    "Two-handed blunt",
                    "Staff",
                    "Bow",
                ]
            )
        ).get(info["Type"], "Unknown")
    if sig == "ARMO":
        info.update(
            Armor=info.get("Armor", 0) / 100,
            Type="Heavy" if u32(f.get("BMDT", b"")) & 0x800000 else "Light",
        )
    if sig == "BOOK" and u32(buf) & 1:
        info["Type"] = "Scroll"
    if sig in ("ALCH", "INGR") and "ENIT" in f:
        info["Base value"] = u32(f["ENIT"])
    return info


MARKERS = [
    "Other",
    "Camp",
    "Cave",
    "City",
    "Ayleid ruin",
    "Fort",
    "Mine",
    "Landmark",
    "Tavern",
    "Settlement",
    "Daedric shrine",
    "Oblivion gate",
    "Door",
]
WORLD = {
    "Tamriel": "Cyrodiil",
    "SEWorld": "Shivering Isles",
    "SETheFringe": "The Fringe",
}


def exclude(r, f):
    if r["form"].startswith("unresolved:"):
        return "Invalid origin"
    if r["flags"] & 0x1020:
        return "Deleted or ignored"
    if not r["name"] or "\ufffd" in r["name"]:
        return "No resolved title"
    if re.search(
        r"^(zz|test|aaa(test)?|dummy|temp\b|placeholder)|testcell|donotuse",
        r["ed"],
        re.I,
    ):
        return "Test or placeholder ID"
    if r["sig"] in ("ARMO", "CLOT") and u32(f.get("BMDT", b"")) & 0x400000:
        return "Non-playable"
    if r["sig"] == "LIGH" and not u32(f.get("DATA", b"")[12:]) & 2:
        return "Fixed light"
    if r["sig"] == "BOOK" and u32(f.get("DATA", b"")) & 2:
        return "Cannot be taken"
    if r["sig"] == "NPC_" and (u32(f.get("ACBS", b"")) & 8 or r["flags"] & 0x80000):
        return "Respawning or starts dead"
    if r["sig"] == "REFR" and r["flags"] & 0x800:
        return "Disabled marker"


def candidates(folder, m, rules):
    meta = {}
    names = Counter()
    placed = defaultdict(list)
    base = {}
    lists = []
    candidates = {}
    excluded = {}
    bad = []
    for r, fields, f in decoded(folder, m):
        sig = r["sig"]
        key = r["form"]
        ed = r["ed"]
        if sig in ("WRLD", "CLAS", "RACE", "FACT", "ENCH", "CELL", "MGEF"):
            meta[key] = ed if sig == "WRLD" else r["name"] or ed
            continue
        if sig == "LVLI":
            tiers = [
                (int.from_bytes(v[:2], "little"), ref(r, v[4:8]))
                for k, v in fields
                if k == "LVLO"
            ]
            lists.append((key, ed, tiers))
            continue
        if sig in ("ACHR", "REFR"):
            target = ref(r, f.get("NAME"))
            if not r["flags"] & 0x1020:
                base[key] = target
                if sig == "ACHR":
                    placed[target].append(r["cell"])
            if "XMRK" not in f:
                continue
        if sig == "NPC_":
            names[fold(r["name"])] += 1
        reason = exclude(r, f)
        if reason:
            excluded[key] = reason
            continue
        info = {}
        category_name = ""
        extra = {}
        tags = []
        links = []
        order = 1000
        if sig == "QUST":
            typ = "quests"
            logs = stages(fields)
            if ed in rules["exclude"] or not logs:
                excluded[key] = rules["exclude"].get(ed, "No readable journal entries")
                continue
            category_name = category(ed, rules)
            if category_name == "Main Quest":
                order = int(ed[2:]) if ed[2:].isdigit() else 17
            extra.update(stages=logs)
            if ed in rules["branches"]:
                tags.append("Alternative path")
            if ed in rules["repeat"] or re.match(rules["merge"], ed):
                tags.append("Counts once")
            links = [ref(r, v) for k, v in fields if k == "QSTA"]
        elif sig in ITEMS:
            typ = "items"
            category_name = ITEMS[sig]
            info = item_info(sig, f)
            if r["flags"] & 0x400:
                tags.append("Quest item")
            if "ENAM" in f and sig in ("WEAP", "ARMO", "CLOT", "BOOK", "AMMO"):
                tags.append("Enchanted")
                extra["enchantment"] = ref(r, f["ENAM"])
            effects = [string(v) for k, v in fields if k == "EFID"]
            if effects:
                info["Effect codes"] = ", ".join(effects)
        elif sig == "NPC_":
            typ = "people"
            extra.update(
                race=ref(r, f.get("RNAM")),
                job=ref(r, f.get("CNAM")),
                factions=[ref(r, v) for k, v in fields if k == "SNAM"],
            )
        elif sig == "REFR":
            typ = "locations"
            marker = u32(f.get("TNAM", b"")) & 255
            category_name = MARKERS[marker] if marker < len(MARKERS) else "Other"
            if marker == 11 or not r["world"] or len(f.get("DATA", b"")) < 12:
                excluded[key] = "Gate or no exterior coordinates"
                continue
            x, y, z = struct.unpack_from("<fff", f["DATA"])
            extra.update(x=round(x, 3), y=round(y, 3), world=r["world"])
            info = {"World X": round(x), "World Y": round(y), "Elevation": round(z)}
        else:
            continue
        candidates[key] = dict(
            id=key,
            name=r["name"],
            ed=ed,
            form=r["local"],
            plugin=r["plugin"],
            sig=sig,
            offset=r["offset"],
            type=typ,
            category=category_name,
            info=info,
            tags=tags,
            order=order,
            targets=links,
            **extra,
        )
    for key, v in list(candidates.items()):
        info = v["info"]
        if v["type"] == "people":
            if (
                names[fold(v["name"])] != 1
                or not placed.get(key)
                or re.search(
                    r" (Soldier|Hunter|Messenger|NPC|Guard|Guard Captain|Minion|Prisoner|Assassin)$|^((Zealot|Dremora|Orc Adventurer|Black Rock) (Arbiter|Scout|Sigil Keeper|Captain)|Fanatic|Juggler|Devoted Ghost Fanatic)$",
                    v["name"],
                )
            ):
                excluded[key] = "Generic role, repeated title or no placement"
                del candidates[key]
                continue
            for k, label in [("job", "Class"), ("race", "Race")]:
                if meta.get(v[k]):
                    info[label] = meta[v[k]]
            factions = [meta[k] for k in v["factions"] if meta.get(k)]
            if factions:
                info["Affiliations"] = ", ".join(factions)
            cells = sorted(set(meta[k] for k in placed[key] if meta.get(k)))
            if cells:
                info["Recorded placement"] = ", ".join(cells)
            v["category"] = info.get("Class", "Other")
        elif v["type"] == "locations":
            world = WORLD.get(meta.get(v["world"]))
            if not world:
                excluded[key] = "Other worldspace"
                del candidates[key]
                continue
            v["world"] = world
        elif v.get("enchantment") in meta:
            info["Enchantment"] = meta[v["enchantment"]]
    # A leveled list is evidence of tiers only if its members are unambiguous.
    possible = {}
    usage = Counter()
    for key, ed, tiers in lists:
        ids = [i for _, i in tiers]
        if (
            len(tiers) < 2
            or not all(i in candidates for i in ids)
            or len(set(ids)) != len(ids)
            or len(set(l for l, i in tiers)) != len(ids)
        ):
            continue
        if len({(candidates[i]["sig"], candidates[i]["name"]) for i in ids}) != 1:
            continue
        if not all(candidates[i]["type"] == "items" for i in ids):
            continue
        possible[key] = (ed, tiers)
        usage.update(ids)
    for key, (ed, tiers) in possible.items():
        if any(usage[i] != 1 for _, i in tiers):
            continue
        for lvl, i in tiers:
            candidates[i].update(family="family:" + key, level=lvl, list_id=ed)
    group = defaultdict(list)
    for key, v in candidates.items():
        if v["type"] == "quests" and re.match(rules["merge"], v["ed"]):
            v["family"] = "classic:journal:blood-price"
        elif v["type"] == "quests":
            v["family"] = "journal:" + key
        group[v.get("family", key)].append(v)
    mapping = {r["id"]: key for key, rows in group.items() for r in rows}
    editors = {
        r["ed"]: key
        for key, rows in group.items()
        for r in rows
        if r["type"] == "quests"
    }
    entities = {}
    for key, rows in group.items():
        rows.sort(key=lambda v: (v.get("level", 0), v["id"]))
        e = rows[0].copy()
        e.update(id=key, links=[], sources=[r["id"] for r in rows])
        if len(rows) > 1 and e["type"] == "items":
            e.update(variants=rows)
            e["tags"] = ["Leveled"] + e["tags"]
        if e["type"] == "quests":
            e["stages"] = [
                dict(s, key=r["id"] + "-" + str(s["number"]), source=r["ed"])
                for r in rows
                for s in r["stages"]
            ]
            if len({s["key"] for s in e["stages"]}) != len(e["stages"]):
                raise ValueError("Duplicate quest stage key")
        entities[key] = e
    for key, v in candidates.items():
        if v["type"] != "quests":
            continue
        a = mapping[key]
        e = entities[a]
        ids = [
            (mapping.get(i) or mapping.get(base.get(i)), "Journal target")
            for i in v["targets"]
        ]
        if v["ed"] in rules["branches"]:
            ids.append((editors.get(rules["branches"][v["ed"]]), "Alternative path"))
        for b, relation in ids:
            if not b or b == a:
                continue
            for src, dst in [(a, b), (b, a)]:
                target = entities[dst]
                link = dict(
                    id=dst, name=target["name"], type=target["type"], relation=relation
                )
                if link not in entities[src]["links"]:
                    entities[src]["links"].append(link)
        for target in v["targets"]:
            if target and target not in base and target not in mapping:
                bad.append([key, target])
    return entities, excluded, bad
