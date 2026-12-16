"""Compile a read-only, snapshot-specific local loot supplement for interior cells."""

import json, struct, argparse
from collections import defaultdict
from contextlib import ExitStack, closing
from pathlib import Path
from atlas.fieldbook import (
    Records,
    check_sources,
    game,
    fieldbook,
    base_kind,
    val,
    SKILLS,
)
from atlas.tes4 import identity, u32
from atlas.config import PROJECT, canonical, sha
from atlas.catalog import current, verify, source_connection, read

TYPES = {
    "ALCH": "Potions & food",
    "INGR": "Ingredients",
    "MISC": "Treasure & supplies",
    "CLOT": "Jewelry & clothing",
    "ARMO": "Armor",
    "WEAP": "Weapons",
    "AMMO": "Arrows",
    "KEYM": "Keys",
    "SLGM": "Soul gems",
    "BOOK": "Books & scrolls",
    "APPA": "Apparatus",
    "SGST": "Sigil stones",
}


def entry(sig, fs, flags):
    f = dict(reversed(fs))
    name = val(f, b"FULL")
    if not name:
        return
    ed = val(f, b"EDID")
    kind = base_kind(sig, ed, name, f, flags)
    data = f.get(b"ENIT" if sig in ("INGR", "ALCH") else b"DATA", b"")
    offset = {"WEAP": 16, "ARMO": 2, "BOOK": 2, "AMMO": 8, "APPA": 1}.get(sig, 0)
    price = u32(data[offset:]) if len(data) >= offset + 4 else 0
    group = TYPES[sig]
    if kind == "Skill book":
        group = "Skill books"
        name += " · " + SKILLS[f[b"DATA"][1]]
    if b"ENAM" in f and sig in ("ARMO", "CLOT", "WEAP", "AMMO"):
        group = "Enchanted " + group.lower()
    return dict(name=name, group=group, price=price, kind=kind)


def sources(rec):
    items = {}
    boxes = {}
    lists = {}
    for sig, id, flags, _, _, names, fs in rec.rows("CONT LVLI " + " ".join(TYPES)):
        f = dict(reversed(fs))
        resolve = lambda data: identity(u32(data), names)
        if sig == "CONT":
            boxes[id] = dict(
                boss="boss" in val(f, b"EDID").lower(),
                name=val(f, b"FULL") or "Container",
                items=[
                    (resolve(v), struct.unpack_from("<i", v, 4)[0])
                    for k, v in fs
                    if k == b"CNTO" and u32(v) and struct.unpack_from("<i", v, 4)[0] > 0
                ],
            )
        elif sig == "LVLI":
            none = f.get(b"LVLD", b"\0")[0]
            all_levels = bool(f.get(b"LVLF", b"\0")[0] & 1 or none & 128)
            options = [
                (max(1, int.from_bytes(v[:2], "little")), resolve(v[4:]))
                for k, v in fs
                if k == b"LVLO" and u32(v[4:])
            ]
            lists[id] = (all_levels, [] if none & 127 >= 100 else options)
        else:
            item = entry(sig, fs, flags)
            if item:
                items[id] = item
    return items, boxes, lists


def walk(root, items, lists, low=1, high=65535, path=()):
    """Enumerate reachable item IDs with the minimum list threshold, never odds.
    For highest-tier lists, intersect child thresholds with the parent tier.
    """
    if root in items:
        yield root, low, high
        return
    if root in path:
        raise ValueError("Cycle in chest loot tables")
    if root not in lists:
        raise ValueError("Unexpected chest entry " + root)
    all_levels, options = lists[root]
    tiers = sorted({level for level, id in options})
    for level, id in options:
        start = max(level, low)
        end = high
        if not all_levels and level != tiers[-1]:
            end = min(end, tiers[tiers.index(level) + 1] - 1)
        if start <= end:
            yield from walk(id, items, lists, start, end, (*path, root))


def pool(box, items, lists):
    possible = {}
    windows = defaultdict(set)
    fixed = {}
    for target, count in box["items"]:
        if target in items:
            fixed[target] = fixed.get(target, 0) + count
        else:
            for id, level, end in walk(target, items, lists):
                possible[id] = min(level, possible.get(id, 65536))
                windows[id].add((level, end))
    # Most tables include all lower tiers. Keep intervals for the exceptions.
    limited = {}
    for id, spans in windows.items():
        merged = []
        for start, end in sorted(spans):
            if merged and start <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        if merged != [[possible[id], 65535]]:
            limited[id] = merged
    return dict(fixed=fixed, possible=possible, limited=limited)


def build(out):
    folder = current()
    stamp = verify(folder)["snapshot_id"]
    src = read(folder / "source-manifest.json")
    check_sources(game(), src)
    info = fieldbook()
    zones = {
        z["id"]: z for location in info["places"].values() for z in location["zones"]
    }
    refs = {}
    finds = defaultdict(list)
    pools = {}
    used = set()
    with ExitStack() as stack:
        rec = Records(folder, src, stack)
        items, boxes, lists = sources(rec)

        def notable(i):
            return i in items and (items[i]["kind"] or items[i]["price"] >= 100)

        candidates = [*boxes, *(id for id in items if notable(id))]
        rec.ids = {
            p: {
                (names.index(plug) << 24) + int(local, 16)
                for _, plug, local in (id.split(":") for id in candidates)
                if plug in names
            }
            for p, (_, names) in rec.files.items()
        }
        for _, ref, flags, _, cell, names, fs in rec.rows("REFR"):
            if cell not in zones:
                continue
            f = dict(fs)
            if not f.get(b"NAME") or not u32(f[b"NAME"]):
                continue
            id = identity(u32(f[b"NAME"]), names)
            if id in boxes and boxes[id]["boss"]:
                if id not in pools:
                    pools[id] = pool(boxes[id], items, lists)
                    used.update(pools[id]["possible"])
                    used.update(pools[id]["fixed"])
                refs[ref] = id
                continue
            if id in boxes:
                found = [(i, n) for i, n in boxes[id]["items"] if notable(i)]
            elif notable(id):
                found = [(id, max(1, u32(f[b"XCNT"])) if b"XCNT" in f else 1)]
            else:
                continue
            for i, n in found:
                finds[cell].append(
                    dict(
                        item=i,
                        count=n,
                        ref=ref,
                        box=boxes[id]["name"] if id in boxes else "",
                        conditional=bool(flags & 2048),
                    )
                )
                used.add(i)
        db = stack.enter_context(closing(source_connection(folder / "catalog.sqlite")))
        catalog = {}
        for id, payload in db.execute(
            "select id,payload from entities where type='items'"
        ):
            for variant in json.loads(payload).get("sources", []):
                catalog.setdefault(variant, id)
            catalog[id] = id
    missed = {
        p["id"]
        for z in zones.values()
        for p in z["points"]
        if p["kind"] == "Boss chest"
    } - refs.keys()
    if missed:
        raise ValueError(f"Missing {len(missed)} mapped chests")
    # Only list interior finds on the location index. Nearby outdoor markers
    # aren't evidence of loot inside the dungeon.
    directory = {}
    for key, location in info["places"].items():
        rooms = location["zones"]
        chests = [p for z in rooms for p in z["points"] if p["kind"] == "Boss chest"]
        interior = {items[x["item"]]["name"] for z in rooms for x in finds[z["id"]]}
        interior.update(
            p["name"] for z in rooms for p in z["points"] if p["kind"] == "Nirnroot"
        )
        directory[key] = dict(
            boss=len(chests),
            finds=sorted({"Boss " + p["name"].lower() for p in chests})
            + sorted(interior),
        )
    data = dict(
        schema=1,
        snapshot=stamp,
        directory=directory,
        refs=refs,
        finds=finds,
        pools=pools,
        items={id: dict(**items[id], link=catalog.get(id)) for id in sorted(used)},
    )
    out.mkdir(exist_ok=True, parents=True)
    (out / "index.json").write_bytes(canonical(data))
    (out / "sha256.txt").write_text(sha(out / "index.json"), encoding="ascii")
    print(
        len(refs),
        "boss containers,",
        len(pools),
        "tables,",
        len(used),
        "items,",
        sum(bool(v) for v in finds.values()),
        "zones with valuables",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=PROJECT / "frontend/public/atlas-loot"
    )
    build(parser.parse_args().out)
