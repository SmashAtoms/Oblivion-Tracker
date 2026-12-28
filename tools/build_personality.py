"""Build private, attributable routines and dialogue from read-only Classic inputs."""
import argparse
import json
import re
import struct
import mmap
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

from atlas.catalog import current, read, verify
from atlas.config import PROJECT, canonical, digest, sha
from atlas.fieldbook import Records, game, check_sources
from atlas.tes4 import identity, u32, walk
from tools.people_stories import plain
from tools.build_cities import CHECKS

FUNCTIONS = {14: "GetActorValue", 50: "GetTalkedToPC", 58: "GetStage",
             59: "GetStageDone", 67: "GetInCell", 71: "GetInFaction",
             72: "GetIsID", 76: "GetDisposition", 79: "GetQuestVariable"}
ACTIONS = ["Find", "Follow", "Escort", "Eat", "Sleep", "Wander", "Travel",
           "Accompany", "Use an object", "Ambush", "Flee", "Cast a spell"]
OCHEEVA = "classic:oblivion.esm:0224EC"
OCHEEVA_ROUTINE = {
    "058667": (4, 4, "Sleep", "Private quarters"),
    "06F869": (8, 1, "Quiet reflection", "Sitting in a pew in the training room"),
    "026F67": (9, 6, "Practice sneak attacks", "Sanctuary training room"),
    "058672": (15, 4, "Evening meal", "Private quarters"),
    "058673": (19, 5, "Read The Lusty Argonian Maid", "Private quarters"),
    "026F65": (0, 4, "Stroll through the Sanctuary", "Dark Brotherhood Sanctuary"),
}


def conditions(fields, masters):
    result = []
    for tag, data in fields:
        if tag != b"CTDA":
            continue
        row = {"raw": data.hex(), "decoded": False}
        if len(data) == 24:
            flags = data[0]
            value = struct.unpack_from("<f", data, 4)[0]
            function, p1, p2 = struct.unpack_from("<III", data, 8)
            row.update(decoded=True, flags=flags, function=function,
                       name=FUNCTIONS.get(function, f"Function {function}"),
                       operator={0: "=", 32: "!=", 64: ">", 96: ">=", 128: "<", 160: "<="}.get(flags & 224, "?"),
                       value=value, p1=p1, p2=p2, target=bool(flags & 2),
                       orNext=bool(flags & 1))
            if function in (58, 59, 67, 71, 72, 76, 79) and p1:
                row["reference"] = identity(p1, masters)
        result.append(row)
    return result


def speakers(rows):
    # An isolated mandatory subject GetIsID == 1 is sufficient for attribution.
    # OR chains, target checks and global comparisons cannot establish a speaker.
    return {c["reference"] for i, c in enumerate(rows)
            if c.get("decoded") and c["function"] == 72 and c["flags"] == 0
            and c["value"] == 1 and c.get("reference")
            and (i == 0 or not rows[i - 1].get("orNext"))}


def schedule(data):
    if len(data) != 8:
        return None
    month, day, date, hour, duration = struct.unpack("<bbbbI", data)
    return dict(month=month, day=day, date=date, hour=hour, duration=duration,
                daily=month == -1 and day == -1 and date in (0, -1))


def signature(fields):
    return digest([(tag.decode("ascii"), value.hex()) for tag, value in fields])


def article_details(text):
    """Retain attributed observations, with no inferred personality diagnosis."""
    observations = []
    for paragraph in text.split("\n\n"):
        if any(mark in paragraph for mark in ('{{', '}}', '"', '==', '*', '{|')):
            continue
        cleaned = plain(paragraph)
        if not 45 < len(cleaned) < 1600:
            continue
        if re.search(r"\b(reading|reads|collects|enjoys|prefers|afraid|bedroom|private quarters|decorat|bookshelf|hobby|hobbies)\b", cleaned, re.I):
            observations.append(dict(title="Daily life & surroundings", text=cleaned))
    return observations


def build(archive, *, people_file=None, out=None):
    if sha(archive) != CHECKS["places25.json"]:
        raise ValueError("UESP archive checksum mismatch")
    wiki = read(archive)
    folder = current()
    manifest = verify(folder)
    source = read(folder / "source-manifest.json")
    check_sources(game(), source)
    directory_path = people_file or PROJECT / "frontend/dist/atlas-people/index.json"
    directory_hash = sha(directory_path)
    if directory_hash != directory_path.with_name("sha256.txt").read_text().strip():
        raise ValueError("People directory checksum mismatch")
    directory = read(directory_path)
    if directory["snapshot"] != manifest["snapshot_id"]:
        raise ValueError("People directory snapshot mismatch")
    people = {p["id"]: p for p in directory["people"]}
    names, packages, actors, dialogues = {}, {}, {}, defaultdict(list)
    books = set()
    counts = Counter()
    with ExitStack() as stack:
        records = Records(folder, source, stack)
        for kind_name, key, _, _, _, masters, fields in records.rows("NPC_ PACK QUST BOOK CELL"):
            if kind_name == "BOOK":
                books.add(key)
            data = dict(fields)
            name = data.get(b"FULL", data.get(b"EDID", b"")).rstrip(b"\0").decode("cp1252")
            names[key] = name
            if key in people:
                actors[key] = dict(hash=signature(fields), packages=[
                    identity(u32(v), masters) for t, v in fields if t == b"PKID"])
            if b"PSDT" in data:
                general = data.get(b"PKDT", b"")
                kind = general[4 if len(general) == 8 else 2] if len(general) in (4, 8) else -1
                packages[key] = dict(id=key, editor=data.get(b"EDID", b"").rstrip(b"\0").decode("cp1252"),
                                     action=ACTIONS[kind] if 0 <= kind < len(ACTIONS) else "Other activity",
                                     schedule=schedule(data[b"PSDT"]), conditions=conditions(fields, masters),
                                     hash=signature(fields))
                target = data.get(b"PTDT", b"")
                if len(target) == 12 and u32(target) == 1:
                    packages[key]["targetObject"] = identity(u32(target[4:]), masters)
                location = data.get(b"PLDT", b"")
                if len(location) == 12 and u32(location) in (0, 1, 4):
                    packages[key]["locationReference"] = identity(u32(location[4:]), masters)
        # Static furniture and markers are not all retained in the catalog.
        # Read only the referenced records' group headers to identify their cells.
        wanted = {p.get("locationReference") for p in packages.values()}
        location_cells = {}
        for plugin in source["files"]:
            if not plugin["selected"]:
                continue
            masters = [n.lower() for n in plugin["masters"] + [plugin["name"]]]
            with (game() / plugin["name"]).open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as buf:
                for sig, form, flags, start, stop, parents in walk(buf, 0, len(buf)):
                    if sig not in (b"REFR", b"ACHR", b"ACRE") or form >> 24 >= len(masters):
                        continue
                    key = identity(form, masters)
                    if key not in wanted:
                        continue
                    if flags & 32:
                        location_cells.pop(key, None)
                        continue
                    cell = next((identity(label, masters) for kind, label in reversed(parents) if kind == 6), "")
                    location_cells[key] = cell
        for package in packages.values():
            target = package.get("targetObject")
            if target in books and package["action"] == "Use an object":
                package["action"] = "Read " + names[target]
            location = package.get("locationReference")
            if location in names:
                package["place"] = names[location]
            elif names.get(location_cells.get(location)):
                package["place"] = names[location_cells[location]]
        for _, key, _, _, _, masters, fields in records.rows("INFO"):
            counts["infoScanned"] += 1
            clauses = conditions(fields, masters)
            matches = speakers(clauses) & people.keys()
            lines = [v.rstrip(b"\0").decode("cp1252") for t, v in fields if t == b"NAM1"]
            if not matches or not lines:
                counts["infoOutsideAttribution"] += 1
                continue
            quest = next((identity(u32(v), masters) for t, v in fields if t == b"QSTI"), "")
            row = dict(id=key, quest=quest, questName=names.get(quest, "Other conversation"),
                       lines=lines, conditions=clauses, hash=signature(fields))
            for actor in matches:
                dialogues[actor].append(row)
            counts["infoAttributed"] += 1
    result = {}
    for key, person in people.items():
        rev, text = wiki.get(person["title"], (0, ""))
        if rev != person.get("rev", 0) or (text and digest_text(text) != person["wikiHash"]):
            raise ValueError("Profile article mismatch " + key)
        routine = []
        for priority, package_id in enumerate(actors.get(key, {}).get("packages", [])):
            if package_id not in packages:
                counts["missingPackages"] += 1
                continue
            package = dict(packages[package_id], priority=priority)
            if key == OCHEEVA and package_id.split(":")[-1] in OCHEEVA_ROUTINE:
                hour, duration, action, place = OCHEEVA_ROUTINE[package_id.split(":")[-1]]
                if (package["schedule"]["hour"], package["schedule"]["duration"]) != (hour, duration):
                    raise ValueError("Ocheeva schedule differs from reviewed article")
                package.update(action=action, place=place, articleReviewed=True)
            routine.append(package)
        observations = article_details(text)
        if key == OCHEEVA:
            observations = [
                dict(title="A private reading ritual", text="After her evening meal, Ocheeva spends five hours reading The Lusty Argonian Maid in her quarters. She also carries a copy of the book."),
                dict(title="Her personal space", text="Her private quarters are where she eats, reads and sleeps. The training room and the rest of the Sanctuary form the other stops in her daily routine."),
                dict(title="Family and loyalty", text="Teinaava is her twin brother. Both served Argonia as Shadowscales before joining the Sanctuary. Her dialogue about Scar-Tail expresses loyalty to her brother and their shared past."),
                dict(title="Warmth or contempt", text="Her attitude changes with disposition. Contract advice can become hostile, while greetings and farewells also vary. The dialogue records below preserve the individual conditions."),
            ]
        entry = dict(id=key, routine=routine, observations=observations,
                     dialogue=dialogues[key], article=dict(title=person["title"], revision=rev,
                     hash=digest_text(text) if text else ""), actorHash=actors.get(key, {}).get("hash"),
                     availability=person.get("hours", ""))
        refs = {c.get("reference") for row in routine + dialogues[key] for c in row["conditions"]}
        entry["names"] = {ref: names[ref] for ref in refs if ref in names}
        entry["checksum"] = digest(entry)
        result[key] = entry
    counts.update(profiles=len(result), withRoutine=sum(bool(p["routine"]) for p in result.values()),
                  withObservations=sum(bool(p["observations"]) for p in result.values()),
                  withDialogue=sum(bool(p["dialogue"]) for p in result.values()))
    output = dict(schema=1, snapshot=manifest["snapshot_id"], directory=directory_hash,
                  archive=sha(archive), people=result, coverage=dict(counts),
                  limitations=["Only mandatory subject GetIsID dialogue is attributed. Shared OR, faction, race and script-only attribution is excluded.",
                               "Package order and conditions are retained. Schedules are possible routines, not live NPC positions.",
                               "INFO conditions are not the complete dialogue engine. Quest-level conditions, topic selection, previous responses and scripts can further restrict availability.",
                               "Article observations are selected source excerpts. Ocheeva has reviewed editorial summaries. Other profiles have not received that individual editorial review."])
    validate(output)
    out = out or PROJECT / "frontend/dist/atlas-personality"
    out.mkdir(parents=True, exist_ok=True)
    # Validate the complete payload before replacing either published file.
    for key, entry in result.items():
        payload = canonical(entry)
        checksum = digest_text(payload.decode("utf8"))
        (out / (checksum + ".json")).write_bytes(payload)
    output["people"] = {key: {"file": digest(entry) + ".json"} for key, entry in result.items()}
    payload = canonical(output)
    temporary = out / "index.json.tmp"
    temporary.write_bytes(payload)
    temporary.replace(out / "index.json")
    (out / "sha256.txt").write_text(sha(out / "index.json"), encoding="utf8")
    print(json.dumps(dict(counts), indent=2))
    return output


def digest_text(text):
    import hashlib
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def validate(output):
    for key, entry in output["people"].items():
        if key != entry["id"] or digest({k: v for k, v in entry.items() if k != "checksum"}) != entry["checksum"]:
            raise ValueError("Invalid personality checksum")
        for row in entry["dialogue"]:
            if key not in speakers(row["conditions"]):
                raise ValueError("Unproven dialogue attribution")
        if len({p["id"] for p in entry["routine"]}) != len(entry["routine"]):
            raise ValueError("Duplicate AI package")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    build(parser.parse_args().archive)
