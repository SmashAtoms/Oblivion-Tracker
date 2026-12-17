"""Read Classic creature stats and resolve Conjuration effects through their actual game IDs."""

from contextlib import ExitStack, closing
import struct
from atlas.catalog import current, read, verify, source_connection
from atlas.config import digest
from atlas.fieldbook import Records, val, check_sources, game
from atlas.tes4 import identity, u32

SOUL = ("None", "Petty", "Lesser", "Common", "Greater", "Grand")
TYPES = ("Creature", "Daedra", "Undead", "Humanoid", "Horse", "Giant")


def base(sig, f):
    flags, mp, fp, _, level, lo, hi = struct.unpack("<IHHHhHH", f[b"ACBS"])
    data = f[b"DATA"]
    npc = sig == "NPC_"
    auto = npc and bool(flags & 16)
    return dict(
        level=level,
        scaled=bool(flags & 128),
        auto=auto,
        minLevel=lo,
        maxLevel=hi,
        kind="Humanoid" if npc else TYPES[data[0]],
        soul="Black" if npc else SOUL[data[4]],
        health=None if auto else struct.unpack_from("<I", data, 21 if npc else 6)[0],
        magicka=None if auto else mp,
        fatigue=None if auto else fp,
        damage=None if npc else struct.unpack_from("<H", data, 10)[0],
    )


def records():
    folder = current()
    verify(folder)
    src = read(folder / "source-manifest.json")
    check_sources(game(), src)
    with ExitStack() as stack:
        reader = Records(folder, src, stack)
        db = stack.enter_context(closing(source_connection(folder / "catalog.sqlite")))
        items = {
            k: (name, category)
            for k, name, category in db.execute(
                "select id,name,category from entities where type='items'"
            )
        }
        lists = {}
        spells = {}
        effects = {}
        summons = {}
        actors = {}
        for sig, key, _, _, _, names, fields in reader.rows(
            "MGEF LVSP SPEL LVLI LVLC CREA NPC_ INGR"
        ):
            f = dict(reversed(fields))
            ed, name = val(f, b"EDID"), val(f, b"FULL")

            def ref(v):
                return identity(u32(v[:4]), names)

            if sig == "MGEF":
                effects[ed] = name
                if ed.startswith("Z") and len(f[b"DATA"]) >= 12:
                    summons[ed] = ref(f[b"DATA"][8:12])
            elif sig.startswith("LV"):
                rows = [
                    (ref(v[4:8]), int.from_bytes(v[:2], "little"))
                    for k, v in fields
                    if k == b"LVLO" and len(v) >= 8
                ]
                lists[key] = (ed, 100 - f.get(b"LVLD", b"\0")[0], rows)
            elif sig == "SPEL":
                spells[key] = (
                    name,
                    u32(f[b"SPIT"][:4]),
                    [
                        (v[:4].decode("ascii", "replace"), u32(v[4:8]))
                        for k, v in fields
                        if k == b"EFIT"
                    ],
                )
            elif sig == "INGR":
                items.setdefault(key, (name, "Ingredient"))
            elif name:
                actors[key] = dict(
                    id=key,
                    editor=ed,
                    name=name,
                    **base(sig, f),
                    stock=[
                        (ref(v), int.from_bytes(v[4:8], "little", signed=True))
                        for k, v in fields
                        if k == b"CNTO"
                    ],
                    magic=[ref(v) for k, v in fields if k == b"SPLO"],
                )
        by_level = {
            code: lists[target][2]
            for code, target in summons.items()
            if target in lists
        }
        target_ids = set(summons.values()) | {
            id for vs in by_level.values() for id, _ in vs
        }
        output = {}
        for key, a in actors.items():
            if (
                a["kind"] == "Humanoid"
                and key not in target_ids
                and not a["name"].startswith("Dremora")
                and not a["editor"].startswith("Creature")
            ):
                continue
            stock = []
            for target, count in a.pop("stock"):
                if target in items:
                    label, group = items[target]
                    stock.append(
                        dict(name=label, id=target, category=group, count=count)
                    )
                if target in lists:
                    table, chance, rows = lists[target]
                    if "LootMicroTreasure" in table:
                        stock.append(dict(name="Minor loot", chance=chance))
            a["drops"] = stock
            traits = []
            for target in a.pop("magic"):
                _, chance, rows = lists.get(target, ("", 100, [(target, 0)]))
                for spell, lvl in rows:
                    if spell not in spells:
                        continue
                    label, kind, codes = spells[spell]
                    if kind not in (1, 4) and target in lists:
                        continue
                    traits.append(
                        dict(
                            name=label,
                            id=spell,
                            kind=kind,
                            chance=chance,
                            group=target,
                            level=lvl,
                            effects=[
                                dict(code=c, name=effects.get(c, c), amount=n)
                                for c, n in codes
                            ],
                        )
                    )
            a["abilities"] = traits
            a["checksum"] = digest(a)
            output[key] = a
        return dict(
            snapshot=folder.name,
            creatures=output,
            summons={k: v for k, v in summons.items() if v in output},
            summonLists=by_level,
        )
