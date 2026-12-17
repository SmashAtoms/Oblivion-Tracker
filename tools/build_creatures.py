"""Rebuild a private, snapshot-bound illustrated bestiary and its evidence index."""

import re
import shutil
from contextlib import closing
from PIL import Image
from atlas.catalog import current, read, source_connection
from atlas.config import PROJECT, canonical, digest, sha
from atlas.fieldbook import EXPECTED, book, pages, text_hash
from .build_cities import CHECKS
from .creature_guide import BLURBS
from .creature_records import records
from .quest_text import plain

MEDIA_HASH = "e773d4f766162f348b28fcd26be17187f024c04bded3fafed29a15a24d88a794"
STATS = {
    "Level": "level",
    "Health": "health",
    "Magicka": "magicka",
    "Fatigue": "fatigue",
    "Soul": "soul",
    "Attack Damage": "damage",
    "Ingredient": "ingredient",
}


def guide_stats(printed):
    """The Classic table prints the title first. Isles captions follow the statistics."""
    found = {}

    def capture(n, name, part):
        name = name.replace("Mudcrab", "Mud Crab").replace("Venomous", "Venemous")
        if ", " in name:
            name = " ".join(reversed(name.split(", ")))
        stats = {
            STATS[k]: v.strip()
            for k, v in re.findall(r"(?m)^([\w ]+): (.+)$", part)
            if k in STATS
        }
        if name in found or "health" not in stats:
            raise ValueError(f"Unexpected Prima table {name}, p. {n}")
        found[name] = dict(page=n, sha256=text_hash(printed[n]), stats=stats)

    for n in range(45, 57):
        parts = re.split(r"(?m)^([^\n]+)\nType:", printed.get(n, ""))
        for name, part in zip(parts[1::2], parts[2::2]):
            capture(n, name, part)
    for n in range(330, 338):
        for part in printed.get(n, "").split("Type: ")[1:]:
            title = re.search(
                r"(?m)^(?:[A-Z][a-z]+ ){0,2}(?:Baliwog|Elytra|Shambles|Hound|Gnarl|Scalon|Grummite|Hunger|Atronach)(?: [A-Z][a-z]+)?$",
                part,
            )
            if title:
                capture(n, title[0], part[: title.start()])
    if printed and len(found) != 96:
        raise ValueError("Prima bestiary layout changed")
    return found


def lineage(name):
    for family in (
        "Skeleton",
        "Zombie",
        "Ghost",
        "Wraith",
        "Lich",
        "Goblin",
        "Bear",
        "Atronach",
        "Minotaur",
        "Wolf",
        "Clannfear",
        "Scamp",
        "Horse",
    ):
        if family in name:
            return family
    return name


def cyrodiil(x, wiki):
    """Use the first regular encounter per rank, never the summon, test or quest clone."""
    actors = x["creatures"]
    by_editor = {a["editor"]: a for a in actors.values()}

    def row(a, group, title, **kw):
        name = a["name"]
        return dict(
            name=name,
            group=group,
            family=lineage(name),
            actor=a,
            photo="OB-creature-" + name + ".jpg",
            title="Oblivion:" + title,
            **kw,
        )

    seen = set()
    for group in ("Animals", "Monsters", "Goblins", "Undead", "Daedra"):
        body = wiki["Oblivion:" + group][1].split("==Standard==")[1].split("\n==")[0]
        for part in re.split(r"(?m)^\|-.*\n", body):
            match = re.search(r"{{IDs?\|00([0-9A-Fa-f]{6})", part)
            if not match:
                continue
            a = actors["classic:oblivion.esm:" + match[1].upper()]
            if a["name"] in seen:
                continue
            seen.add(a["name"])
            fields = next(
                line.strip("|").split("||")
                for line in part.splitlines()
                if "||" in line
            )
            loot = [
                plain(s).replace("*", "").strip()
                for s in re.split(r"<br\s*/?>", fields[1])
            ]
            hp = int(fields[2]) if fields[2].isdigit() else None
            yield row(
                a,
                group,
                group,
                encounter=int(fields[0]),
                wikiHealth=hp,
                wikiDrops=loot,
                referenceHash=text_hash(part),
            )
    if len(seen) != 49:
        raise ValueError("Unexpected standard UESP creature count")
    for color in ("Bay", "Black", "White", "Paint", "Chestnut"):
        a = by_editor["Horse" + color]
        ref = wiki["Oblivion:Horses"][1].split("00" + a["id"][-6:])[1].splitlines()
        yield row(a, "Animals", "Horses", wikiHealth=int(ref[3].strip("| ")))
    for a in actors.values():
        if not re.fullmatch(r"Dremora\d\w+Melee1", a["editor"]):
            continue
        rank = a["name"].split()[1]
        part = (
            wiki["Oblivion:Dremora"][1].split("===" + rank + "===")[1].split("===")[0]
        )
        lvl = re.search(r"(?:player )?level (\d+)", part[:545])
        ref = part.split("00" + a["id"][-6:])[1].split("\n|-")[0]
        hp = re.search(
            r"(?m)^\| ([0-9]+(?:-[0-9]+)?(?: \+ .+)?)\s*$",
            ref.split("Daedra Heart")[-1],
        )
        data = row(
            a,
            "Daedra",
            "Dremora",
            encounter=int(lvl[1]) if lvl else None,
            referenceHash=text_hash(ref),
        )
        data.update(
            family="Dremora",
            photo="OB-NPC-" + a["name"] + " Melee.jpg",
            wikiHpLabel=hp[1].strip() if hp else None,
            wikiDrops=["Daedra Heart"] if "Daedra Heart" in ref else [],
        )
        yield data
    for name, group in [
        ("Giant Slaughterfish", "Animals"),
        ("Painted Troll", "Monsters"),
        ("Shadowmere", "Animals"),
        ("Unicorn", "Animals"),
        ("King of Miscarcand", "Undead"),
        ("Spiderling", "Daedra"),
        ("Everscamp", "Daedra"),
    ]:
        (a,) = [v for v in actors.values() if v["name"] == name]
        yield row(a, group, name)
    yield row(by_editor["CreatureMehrunesDagon"], "Daedra", "Mehrunes Dagon")
    if "NDAuroran1" in by_editor:
        yield row(
            by_editor["NDAuroran1"],
            "Daedra",
            "Auroran",
            encounter=1,
            variant="Knights of the Nine · first tier, player levels 1–5",
            wikiDrops=["Daedra Heart", "Ayleid battle axe"],
        )


def compare(actor, source, stats):
    matches = []
    for k, v in stats.items():
        if k == "ingredient":
            if v.casefold() in ("none", "n/a") or not actor["drops"]:
                continue
            names = [
                d["name"]
                for d in actor["drops"]
                if d.get("category") in ("Ingredient", "Ingredients")
            ]
            if not names:
                continue

            def norm(s):
                return s.casefold().replace(" ", "")

            matches.append(
                dict(
                    source=source,
                    field=k,
                    reference=v,
                    game=", ".join(names),
                    match=any(norm(n) == norm(v) for n in names),
                )
            )
            continue
        if actor.get(k) is None or (
            actor["scaled"] and k in ("level", "health", "fatigue", "magicka")
        ):
            continue
        if k != "soul" and not str(v).isdigit():
            continue
        if k == "soul" and v == "NPC":
            continue
        actual = actor[k]
        matches.append(
            dict(
                source=source,
                field=k,
                reference=v,
                game=actual,
                match=str(actual).casefold() == str(v).casefold(),
            )
        )
    return matches


def evidence(title, wiki):
    revision, body = wiki[title]
    return dict(title=title, revision=revision, sha256=text_hash(body))


def item_index():
    with closing(source_connection(current() / "catalog.sqlite")) as db:
        rows = db.execute("select id,name from entities where type='items'").fetchall()
    by_name = {}
    for key, label in rows:
        by_name.setdefault(label.lower(), []).append(key)
    return dict(rows), {
        label: ids[0] for label, ids in by_name.items() if len(ids) == 1
    }


def drops(row, items):
    ids, by_name = items
    data = {}
    for d in row["actor"]["drops"]:
        if d.get("category") not in (
            None,
            "Ingredient",
            "Ingredients",
            "Miscellaneous",
            "Keys",
        ):
            continue
        item = d.copy()
        if item.get("id") not in ids:
            item.pop("id", None)
        data[item["name"].lower()] = item
    for label in row.get("wikiDrops", []):
        if label.lower().startswith("minor loot") and "minor loot" in data:
            continue
        if label.lower() == "scales" and any("scale" in k for k in data):
            continue
        if label and label not in ("—", "-"):
            data.setdefault(
                label.lower(),
                dict(name=label, id=by_name.get(label.lower()), source="UESP"),
            )
    return sorted(data.values(), key=lambda d: "minor loot" in d["name"].lower())


def checksum(row):
    return digest({k: v for k, v in row.items() if k != "checksum"})


def validate(data, out):
    entries = data["creatures"]
    by_name = {r["name"]: r for r in entries}
    if len(entries) != len(by_name) or not entries:
        raise ValueError("Duplicate or missing bestiary entry")
    for row in entries:
        actor = row["actor"]
        if (
            not actor["id"].startswith("classic:")
            or not row["blurb"]
            or not row["uesp"]["revision"]
        ):
            raise ValueError("Incomplete creature " + row["name"])
        if actor["checksum"] != checksum(actor) or row["checksum"] != checksum(row):
            raise ValueError("Creature checksum mismatch")
        photo = row["image"]
        if photo and (
            not re.fullmatch("[a-f0-9]{64}.jpg", photo)
            or sha(out / photo) != photo[:-4]
        ):
            raise ValueError("Creature portrait checksum mismatch")
    for s in data["summons"]:
        if (
            not s["actors"]
            or s["checksum"] != checksum(s)
            or not s["id"].startswith("classic:")
        ):
            raise ValueError("Invalid summon " + s["name"])
        for target in s["actors"]:
            a = target["actor"]
            if a["checksum"] != checksum(a) or target["entry"] not in by_name:
                raise ValueError("Unlinked summon " + s["name"])
    if not any(
        s["code"] == "ZSKE" and s["actors"][0]["entry"] == "Skeleton"
        for s in data["summons"]
    ):
        raise ValueError("Summon Skeleton missing")


def build(work, out, *, media_dir=None):
    from .community import pictures
    from .creature_isles import isles
    from .creature_spells import summons

    src = work / "places25.json"
    manifest = PROJECT / "editorial/creature-media.json"
    if sha(src) != CHECKS[src.name] or sha(manifest) != MEDIA_HASH:
        raise ValueError("Unexpected UESP creature sources")
    wiki = read(src)
    media = read(manifest)
    folder = media_dir or work / "creatures"
    available = pictures(folder, media)
    path = book()
    if path and sha(path) != EXPECTED:
        raise ValueError("Unexpected Prima edition")
    printed = pages(path)
    guide = guide_stats(printed)
    x = records()
    items = item_index()
    out.mkdir(parents=True, exist_ok=True)
    entries = list(cyrodiil(x, wiki))
    for row in isles(x, wiki, media):
        row["group"] = "Shivering Isles"
        if row["family"] == "Shambles":
            row["wikiDrops"] = ["Bone Marrow or Bone Shard"]
        entries.append(row)
    for row in entries:
        name, actor = row["name"], row["actor"]
        row["blurb"] = BLURBS.get(name) or BLURBS[row["family"]]
        photo = row["photo"]
        row["image"] = None
        if photo not in media:
            raise ValueError("Unknown image " + photo)
        if photo in available:
            original = folder / photo
            with Image.open(original) as img:
                if img.format != "JPEG":
                    raise ValueError("Unexpected image format")
                img.verify()
            row["image"] = sha(original) + ".jpg"
            shutil.copyfile(original, out / row["image"])
        title = row["title"]
        row["uesp"] = evidence(title, wiki)
        article = (
            "Oblivion:" + name
            if row["group"] != "Shivering Isles"
            else "Shivering:" + name
        )
        target = article if article in wiki else title
        redirect = re.match(r"#redirect\s*\[\[([^\]]+)", wiki[target][1], re.I)
        if redirect:
            target = redirect[1]
        row["article"] = target
        row["uesp"]["idFound"] = actor["id"][-6:] in wiki[title][1].upper()
        row["drops"] = drops(row, items)
        row["prima"] = guide.get(
            {"Scalon Brute": "Scalon"}.get(name, name.replace("Venomous", "Venemous"))
        )
        if not row["prima"] and printed:
            # A name hit elsewhere is useful for navigation only.
            for n, body in printed.items():
                if len(name) >= 6 and re.search(
                    r"\b" + re.escape(name) + r"\b", body, re.I
                ):
                    row["prima"] = dict(page=n, sha256=text_hash(body), stats={})
                    break
        row["checks"] = compare(actor, "UESP", {"health": row.get("wikiHealth")})
        if row["prima"]:
            row["checks"] += compare(actor, "Prima", row["prima"]["stats"])
        row["checksum"] = checksum(row)
    entries.sort(key=lambda r: r["name"])
    spells = summons(x, wiki, printed)
    names = {r["name"] for r in entries}
    for s in spells:
        for target in s["actors"]:
            name = target["actor"]["name"]
            target["entry"] = s["creature"] if s["creature"] in names else name
        s["checksum"] = checksum(s)
    checks = [check for r in entries for check in r["checks"]]
    stats = dict(
        entries=len(entries),
        images=sum(bool(r["image"]) for r in entries),
        photos=len({r["image"] for r in entries if r["image"]}),
        summons=len(spells),
        primaTables=sum(bool((r["prima"] or {}).get("stats")) for r in entries),
        primaMentions=sum(
            bool(r["prima"]) and not r["prima"]["stats"] for r in entries
        ),
        compared=len(checks),
        matched=sum(c["match"] for c in checks),
        both=sum(
            {c["source"] for c in r["checks"]} == {"UESP", "Prima"} for r in entries
        ),
    )
    data = dict(
        schema=1,
        snapshot=x["snapshot"],
        archiveHash=sha(src),
        mediaHash=MEDIA_HASH,
        guide=EXPECTED if printed else None,
        source="https://archive.org/details/wiki-en.uesp.net_w-20250225",
        index=evidence("Oblivion:Creatures", wiki),
        summoning=evidence("Oblivion:Summon", wiki),
        credit="Creature references adapted from UESPWiki contributors, CC BY-SA 2.5. https://creativecommons.org/licenses/by-sa/2.5/ . Original game pictures via UESP, copyright Bethesda Softworks.",
        method="SHA-256 of source bytes, UTF-8 text or canonical UTF-8 JSON without the object's own checksum. Source checks compare individual fields against the representative Classic actor. A reference, name hit or file digest alone does not verify a fact.",
        creatures=entries,
        summons=spells,
        stats=stats,
    )
    validate(data, out)
    (out / "index.json").write_bytes(canonical(data))
    (out / "sha256.txt").write_text(sha(out / "index.json"), encoding="ascii")
    print(stats)
