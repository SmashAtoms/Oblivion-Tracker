"""Local reading order, article links and supplementary game data."""

import json
import struct
from contextlib import closing
from functools import lru_cache

from .catalog import read, source_connection
from .config import PROJECT
from .tes4 import string

CITY_ANCHORS = {
    "ChorrolCharGenMapMarker": "Chorrol",
    "BrumaMapMarkerNEW": "Bruma",
    "AnvilMapMarkerNEW": "Anvil",
    "SkingradWestGateMapMarker": "Skingrad",
    "LeyawiinWestGateMapMarker": "Leyawiin",
    "CheydinhalWestGateMapMarker": "Cheydinhal",
    "ICPalaceMapMarker": "Imperial City",
    "BravilMapMarker": "Bravil",
}
ED = PROJECT / "editorial"
ART = read(ED / "illustrations.json")
SHRINES = read(ED / "shrines.json")


def reading_order():
    guide = {}
    for line in (ED / "reading.tsv").read_text("utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        ed, span, steps = line.split(" ", 2)
        pages = span.strip("~").split("-") if span != "-" else ["0"]
        guide[ed] = dict(
            order=len(guide),
            start=int(pages[0]),
            end=int(pages[-1]),
            related=span.startswith("~"),
            steps=steps.split("|"),
            **SHRINES.get(ed, {}),
        )
    return guide


GUIDE = reading_order()


@lru_cache(2)
def supplement(folder):
    """Read only winning records. Preserve curated entities and the immutable audit."""
    dbfile = folder / "raw.sqlite"
    extra, points, names, ench = {}, {}, {}, {}
    if not dbfile.is_file():
        return extra, points, names, ench
    with closing(source_connection(dbfile)) as db:
        for (
            sig,
            form,
            world,
            s,
        ) in db.execute("""SELECT sig,form,world,fields FROM raw JOIN winners USING(id) JOIN detail USING(id)
           WHERE sig IN ('APPA','LIGH','SGST','MGEF','ENCH','ALCH','INGR')
           OR (sig='REFR' AND instr(fields,'XMRK')>0)"""):
            fields = [(k, bytes.fromhex(v)) for k, v in json.loads(s)]
            f = dict(reversed(fields))
            data = f.get("DATA", b"")
            name = string(f.get("FULL", b""))
            ed = string(f.get("EDID", b""))
            if sig == "REFR":
                if (
                    (world == "classic:oblivion.esm:00003C" or ed in CITY_ANCHORS)
                    and name
                    and len(data) >= 8
                    and ed
                    and f.get("FNAM", b"\0")[0] & 1
                ):
                    x, y = struct.unpack_from("<ff", data)
                    points[form] = dict(
                        id=ed,
                        name=name,
                        x=x,
                        y=y,
                        category="City"
                        if ed in CITY_ANCHORS or name == "Kvatch"
                        else "Waypoint",
                        type="context",
                        world="Cyrodiil",
                        state={},
                    )
                continue
            if sig == "MGEF":
                if ed and name:
                    names[ed] = name
                continue
            stats = {}
            if sig == "APPA" and len(data) == 13:
                _, value, weight, quality = struct.unpack("<BIff", data)
                stats.update(
                    Weight=round(weight, 2), Value=value, Quality=round(quality, 2)
                )
            elif sig == "LIGH" and len(data) >= 32:
                value, weight = struct.unpack_from("<If", data, 24)
                stats.update(Weight=round(weight, 2), Value=value)
            elif sig == "SGST" and len(data) == 9:
                _, value, weight = struct.unpack("<BIf", data)
                stats.update(Weight=round(weight, 2), Value=value)
            effects = []
            for k, v in fields:
                if k == "EFIT" and len(v) >= 24:
                    code, amount, area, seconds, _, actor = struct.unpack_from(
                        "<4s5I", v
                    )
                    effects.append((string(code), amount, area, seconds, actor))
            if effects:
                ench[form] = effects
            if stats:
                extra[form] = stats
    with closing(source_connection(folder / "catalog.sqlite")) as db:
        for (k,) in db.execute("SELECT id FROM entities WHERE type='locations'"):
            points.pop(k, None)
    return extra, points, names, ench


SKILLS = (
    "Armorer",
    "Athletics",
    "Blade",
    "Block",
    "Blunt",
    "Hand to Hand",
    "Heavy Armor",
    "Alchemy",
    "Alteration",
    "Conjuration",
    "Destruction",
    "Illusion",
    "Mysticism",
    "Restoration",
    "Acrobatics",
    "Light Armor",
    "Marksman",
    "Mercantile",
    "Security",
    "Sneak",
    "Speechcraft",
)


def item_facts(e, folder):
    extra, _, names, ench = supplement(folder)
    info = e["info"]
    key = e.get("sources", [e["id"]])[0]
    info.update(extra.get(key, {}))
    rows = []
    for code, n, area, secs, actor in ench.get(e.get("enchantment") or key, []):
        title = names.get(code, code)
        if code.endswith("AT") and actor < 8:
            title += (
                " · "
                + (
                    "Strength",
                    "Intelligence",
                    "Willpower",
                    "Agility",
                    "Speed",
                    "Endurance",
                    "Personality",
                    "Luck",
                )[actor]
            )
        if code.endswith("SK") and 12 <= actor < 12 + len(SKILLS):
            title = title.replace("Skill", SKILLS[actor - 12])
        if n:
            title += f" {n}"
        if secs:
            title += f" for {secs}s"
        if area:
            title += f" in {area} ft"
        rows.append(title)
    if rows:
        info["Effects"] = " · ".join(rows)
        info.pop("Effect codes", None)
    if e.get("variants"):
        for v in e["variants"]:
            item_facts(v, folder)
    return info


@lru_cache(2)
def reference(folder):
    articles = {}
    names = {}
    by_ed = {}
    with closing(source_connection(folder / "catalog.sqlite")) as db:
        for key, typ, ed, name, cat in db.execute(
            "SELECT id,type,editor,name,category FROM entities WHERE type IN ('quests','people','locations') OR editor IN ('AmuletofKings','SKLxBlock5','RepairHammer')"
        ):
            row = dict(id=key, type=typ, name=name)
            if typ == "quests":
                articles[ed] = dict(
                    **row,
                    ed=ed,
                    category=cat,
                    **GUIDE.get(ed, dict(order=10000, start=0, end=0, steps=[])),
                )
            else:
                by_ed[ed] = row
                names[name] = row if name not in names else None
    for x in supplement(folder)[1].values():
        names.setdefault(x["name"], x)
        if x["id"] in CITY_ANCHORS:
            names[CITY_ANCHORS[x["id"]]] = x
    for alias, ed in [
        ("Martin", "Martin"),
        ("the Gray Fox", "GrayFox"),
        ("Uriel Septim VII", "UrielSeptim"),
        ("Emperor Uriel Septim VII", "UrielSeptim"),
        ("the Emperor", "UrielSeptim"),
        ("Uriel Septim", "UrielSeptim"),
        ("Amulet of Kings", "AmuletofKings"),
    ]:
        if ed in by_ed:
            names[alias] = by_ed[ed]
    return dict(
        articles=articles,
        names={k: v for k, v in names.items() if v},
        illustrations={k: v[2] for k, v in ART.items()},
    )
