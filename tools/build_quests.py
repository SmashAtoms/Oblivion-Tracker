"""Compile the Classic quest atlas from pinned local references, never user state."""

import json
import re
from collections import defaultdict
from contextlib import closing
from urllib.parse import quote

from atlas.catalog import current, verify, read, source_connection
from atlas.config import PROJECT, canonical, sha, digest
from atlas.fieldbook import text_hash, book, pages, EXPECTED, fieldbook
from atlas.reading import reference
from .build_cities import CHECKS
from .quest_text import (
    articles,
    header,
    sections,
    quick,
    plain,
    journal,
    journal_section,
    chapter_refs,
    terms,
    norm,
)
from .quest_notes import (
    special,
    ROUTES,
    DIRECTIONS,
    HALL_CITIES,
    RANGES,
    TIPS,
    FIELD,
    STAGES,
    CHAPTERS,
)


def editorial():
    rows = {}
    for path in sorted((PROJECT / "editorial/quests").glob("*.tsv")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            ed, objective, steps, parts, notes, cues = line.split("\t")
            rows[ed] = dict(
                objective=objective,
                steps=steps.split("|"),
                parts=[p.split("~", 1) for p in parts.split("|")],
                notes=notes.split("|"),
                cues=cues.split("|"),
            )
    return rows


def city_graph(almanac, wiki, quests, titles):
    cities, halls = {}, {}
    by_title = {
        v: k
        for k, v in titles.items()
        if k not in ("FGC03Flagon", "MG05A") and not k.endswith("FIN")
    }
    for c in almanac["cities"]:
        city = c["name"]

        def ids(field):
            out = []
            for r in c[field]:
                if not r.get("id"):
                    continue  # Includes non-journal activities on the city page only.
                ed = r["ed"]
                if quests[ed]["id"] != r["id"]:
                    raise ValueError(f"{city}: {ed}")
                if ed not in out:
                    out.append(ed)
            return out

        starts = ids("starts")
        related = [ed for ed in ids("related") if ed not in starts]
        cities[city] = dict(starts=starts, related=related, halls=[])
        if city not in HALL_CITIES:
            continue
        for guild, locations in DIRECTIONS.items():
            name = f"{city} {guild}"
            place = next(p for p in c["places"] if p["title"] == "Oblivion:" + name)
            rev, body = wiki[place["title"]]
            listed = re.findall(r"(?i){{quest link\|([^|}]+)", body)
            jobs = [ed for ed in starts if quests[ed]["category"] == guild]
            others = [
                by_title["Oblivion:" + item]
                for item in listed
                if "Oblivion:" + item in by_title
            ]
            if guild == "Mages Guild":
                others.append("MG00Join")
                if city == "Chorrol":
                    others.append("MG05A")
            elif city in ("Anvil", "Cheydinhal", "Chorrol"):
                others.append("FGD00JoinFG")
            row = dict(
                name=name,
                guild=guild,
                city=city,
                people=place["people"],
                markers=place["markers"],
                directions=locations[HALL_CITIES.index(city)],
                starts=jobs,
                related=[ed for ed in dict.fromkeys(others) if ed not in jobs],
                revision=rev,
                articleHash=text_hash(body),
            )
            row["checksum"] = digest(row)
            halls[name] = row
            cities[city]["halls"].append(name)
    return cities, halls


def targets(people, almanac, cities, halls, quests, items, locations, reference_names):
    links = {}

    def add(k, kind, id, **extra):
        if not k or len(k) < 4 or not id:
            return
        links[k.replace("’", "'")] = dict(
            type=kind, id=id, href="#" + kind + "/" + quote(id, safe=""), **extra
        )

    for name, ids in items.items():
        if len(ids) == 1 and (" " in name or len(name) >= 7):
            add(name, "items", ids[0])
    add(
        "Akaviri Katana",
        "items",
        "classic:oblivion.esm:024DCA"
        if "classic:oblivion.esm:024DCA" in items["Akaviri Katana"]
        else None,
    )
    for ed, q in quests.items():
        add(q["name"], "quest", ed)
    for id, r in locations.items():
        add(r["name"], "places" if id.startswith("guide-") else "locations", id)
    # This title is also the name of a book. The story route refers to the artifact.
    links.pop("The Amulet of Kings", None)
    # Only link a building by its unqualified name when it has one destination.
    destinations = defaultdict(list)
    for c in [*almanac["cities"], {"places": almanac.get("settlements", [])}]:
        for p in c["places"]:
            if p.get("href") and (" " in p["name"] or p["group"]=="Inns & taverns"):
                destinations[p["name"]].append(p)
    for name, options in destinations.items():
        if len(options)!=1 or name in (*DIRECTIONS, "Other places", "Dark Brotherhood Sanctuary"):
            continue
        p=options[0]
        if name in links and (links[name]["type"]=="quest" or p["group"] not in ("Inns & taverns", "Shops & services", "Homes", "Farms")):
            continue
        entry=dict(type="cities", id=p["id"], href=p["href"])
        links[name]=entry
        if name.startswith("The ") and " " in name[4:]:
            links.setdefault(name[4:],entry)
    for name in cities:
        add(name, "cities", name)
    for name in halls:
        add(name, "halls", name)
    for name, target in reference_names.items():
        if (
            target.get("type") == "context"
            and name in links
            and links[name]["type"] in ("places", "cities")
        ):
            links[name]["mapHref"] = "#locations/" + quote(target["id"], safe="")
    names = defaultdict(set)
    for p in people["people"]:
        for k in p["aliases"] + [p["name"]]:
            names[k].add(p["id"])
    for k, ids in names.items():
        if len(ids) == 1 and k and k[0].isupper():
            add(k, "people", next(iter(ids)))
    for k in ["Brother Martin", "Norbert Lelles", "Uriel Septim VII"]:
        if k in links:
            links[
                {
                    "Brother Martin": "Martin",
                    "Norbert Lelles": "Lelles",
                    "Uriel Septim VII": "Emperor Uriel Septim VII",
                }[k]
            ] = links[k]
    for k in (
        "Light",
        "Time",
        "Book",
        "Arena",
        "Gate",
        "Guards",
        "Guard",
        "Master",
        "Order",
        "Battle",
        "House",
        "Secret",
        "Gold",
        "Castle",
        "Paradise",
        "Attack",
        "Bruma Guard",
        "Training",
        "Temple",
        "Imperial",
        "Blade",
        "Quest",
        "Champion",
        "Fighters Guild",
        "Mages Guild",
        "Mage",
        "Ghost",
        "Wrath",
        "Bandit",
        "Monk",
        "Priest",
        "Vampire",
        "Thief",
        "Witch",
        "Knight",
        "Necromancer",
    ):
        links.pop(k, None)
    pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(map(re.escape, sorted(links, key=lambda k: (-len(k), k))))
        + r")(?!\w)"
    )

    def match(text, ed):
        return {
            s: links[s]
            for s in sorted(set(pattern.findall(text.replace("’", "'"))))
            if links[s]["id"] != ed
        }

    return match


# Keep full passages available behind the short reading. Omit tables, image captions and spoilers from other articles.
bad = re.compile(
    r"[{}|\[\]]|https?://|^[:;=]|^thumb|^File:|^align=|<gallery|^OB-|^SI-|^\d+px|^style=",
    re.I,
)


def passages(text):
    for line in text.splitlines():
        if line.startswith(("|", "!", "{", "}", "[[Image:", "[[File:", "<!--")):
            continue
        line = plain(line.lstrip(":*# "))
        if (
            len(line) > 24
            and not bad.search(line)
            and line[0].isupper()
            and line[-1] in '.?!")”'
        ):
            yield line


def breakdown(raw, title, qs, printed):
    cuts = re.split(r"(?m)^={3,}([^=\n]+?)={3,}[ \t]*$", raw)
    groups = [(title, cuts[0])] + list(zip(cuts[1::2], cuts[2::2]))
    result = []
    for name, body in groups:
        paras = list(dict.fromkeys(passages(body)))
        if not paras:
            continue
        heading = plain(name)
        if not heading or bad.search(heading):
            heading = title
        # Keep contiguous context. A common term in the PDF is only a ranking signal.
        choices = [re.split(r"(?<=[.!?])\s+(?=[A-Z])", p) for p in paras]

        def score(i):
            ws = terms(" ".join(choices[i][:2]))
            return (
                2 * len(ws & qs)
                + len(ws & printed)
                - 0.5 * i
                - 4
                * bool(
                    re.match(
                        r"^(He|She|It|They|This|That|There|You can also) ", paras[i]
                    )
                )
            )

        i = max(range(len(choices)), key=score)
        excerpt = choices[i][0]
        for line in choices[i][1:]:
            if len(excerpt) + len(line) > 420:
                break
            excerpt += " " + line
        result.append(
            dict(
                heading=heading,
                text=excerpt,
                reading=paras if paras != [excerpt] else [],
            )
        )
    return result


def tips(raw, printed):
    candidates = []
    for p in passages(
        "\n".join(
            s for s in raw.splitlines() if s.startswith("*") and not s.startswith("**")
        )
    ):
        if (
            re.search(
                r"\b(mods?|patch|console|script|bug|glitch|remastered|unused|dialogue file|earlier version|xbox|ps3)\b",
                p,
                re.I,
            )
            or len(p) > 390
        ):
            continue
        value = 4 * bool(
            re.search(
                r"skill book|loot|treasure|chest|reward|unique|gold|collect|hidden|enchanted|miss|optional|before|permanent|disappear",
                p,
                re.I,
            )
        )
        candidates.append((value + len(terms(p) & printed), p))
    return [p for _, p in sorted(candidates, reverse=True)[:2]]


def best_parts(steps, parts):
    # Monotonic alignment. In a tie, spread the route across the available sections.
    m = len(parts)
    n = len(steps)
    scores = {0: (0, [])}
    for i, step in enumerate(steps):
        state = {}
        for j, p in enumerate(parts):
            best, path = max(
                (v for k, v in scores.items() if k <= j), key=lambda v: v[0]
            )
            distance = abs(j / max(1, m - 1) - i / max(1, n - 1))
            words = terms(step["text"])
            weight = 3 * len(words & terms(p["heading"])) + len(
                words & terms(p["text"])
            )
            state[j] = (best + weight - 3 * distance, path + [j + 1])
        scores = state
    return max(scores.values(), key=lambda v: v[0])[1]


def make_entry(q, article, record, extra, printed, match, cities, halls):
    ed, title = q["ed"], q["title"]
    rev, body = article
    sec = sections(body)
    h = {k: plain(v) for k, v in header(body).items()}
    stages = record["stages"]
    custom = {**extra, **special(ed, title)}
    first, last = RANGES.get(ed, (q["start"], q["end"]))
    pdf = {p: printed[p] for p in range(first, last + 1) if p in printed}
    pdf_words = terms(" ".join(pdf.values()))
    raw = sec.get("quick walkthrough", "")
    baseline = quick(raw)
    steps = (
        [dict(text=t, sub=False) for t in custom["quick"]]
        if "quick" in custom
        else baseline
    )
    if not steps:
        raise ValueError("Missing steps for " + ed)
    objective = custom.get("objective") or h.get("description") or q["steps"][0]
    giver = custom.get("giver") or h.get("giver") or "No giver listed"
    loc = custom.get("loc") or h.get("loc") or h.get("location") or "See walkthrough"
    reward = (
        custom.get("reward") or h.get("reward") or q.get("reward") or "No reward listed"
    )
    fame = custom.get("fame", h.get("fame", ""))
    level = h.get("reqlevel", "").replace(" (see below)", "")
    if level[:1].isdigit():
        level = "Level " + level
    item = h.get("reqitem", "").split("; see below")[0]
    requirements = " · ".join(x for x in (level, item) if x and x != "None")
    before, after = (
        ("", "") if "quick" in custom else (h.get("prev", ""), h.get("next", ""))
    )
    notes = custom.get("notes") or tips(sec.get("notes", ""), pdf_words)
    if ed in TIPS:
        notes = [TIPS[ed]]
    if not notes and ed.startswith("Training"):
        notes = [
            "Get a referral from an advanced trainer before visiting the master. Unlocking training still leaves the normal limit of five paid sessions per level."
        ]
    if not notes and ed.startswith("House"):
        notes = [
            "Set aside gold for furnishings as well as the deed. Buying the property and completing the upgrades are separate journal milestones."
        ]
    text = " ".join(x["text"] for x in steps)
    detail = sec.get("detailed walkthrough") or sec.get("walkthrough", "")
    parts = [dict(heading=k, text=v, reading=[]) for k, v in custom.get("parts", [])]
    if "quick" not in custom:
        sections_from_wiki = breakdown(detail, q["name"], terms(text), pdf_words)
        if not parts:
            parts = sections_from_wiki
        elif ed not in ROUTES:
            # Keep the original main-quest summaries, with longer, titled readings underneath.
            for i, segment in enumerate(sections_from_wiki):
                target = min(len(parts) - 1, i * len(parts) // len(sections_from_wiki))
                parts[target].setdefault("sections", []).append(
                    dict(
                        heading=segment["heading"],
                        paragraphs=segment["reading"] or [segment["text"]],
                    )
                )
    insight = FIELD.get(ed, "")
    if not parts:
        parts = [
            dict(
                heading=q["name"],
                text=insight or " ".join(q["steps"]) or objective,
                reading=[],
            )
        ]
        insight = ""
    if not insight and ed not in ROUTES and not custom and q["steps"]:
        insight = " ".join(q["steps"])
    if insight == parts[0]["text"]:
        insight = ""
    stage_map, part_map = ROUTES.get(ed, ((), CHAPTERS.get(ed)))
    if ed in STAGES:
        stage_map = [
            n if isinstance(n, list) else ([] if n is None else [n]) for n in STAGES[ed]
        ]
    if stage_map and len(stage_map) != len(steps):
        raise ValueError("Review journal pointers for " + ed)
    refs = chapter_refs([s["text"] for s in steps], stages, stage_map)
    if stage_map and refs != stage_map:
        raise ValueError("Missing journal number for " + ed)
    part_map = part_map or best_parts(steps, parts)
    if len(part_map) != len(steps):
        raise ValueError("Review route for " + ed)
    quick_rows = [
        dict(s, part=p, stages=nums) for s, p, nums in zip(steps, part_map, refs)
    ]
    raw_journal = journal_section(sec, ed, h.get("id", ""))
    checks = journal(raw_journal, stages)
    # Link the exact rendered strings, not the raw wiki markup. Keep the provenance of each edge.
    fields = dict(
        objective=objective,
        giver=giver,
        loc=loc,
        reward=reward,
        fame=fame,
        requirements=requirements,
        before=before,
        after=after,
        quick=text,
        notes=" ".join(notes),
        insight=insight,
        parts=" ".join(
            p["text"]
            + " "
            + " ".join(p["reading"])
            + " "
            + " ".join(v for s in p.get("sections", []) for v in s["paragraphs"])
            for p in parts
        ),
    )
    links = {}
    for field, s in fields.items():
        for name, link in match(s, ed).items():
            links.setdefault(name, dict(**link, fields=[]))["fields"].append(field)
    candidates = (
        custom.get("cues", [])
        + [s for s in links if len(s) > 4]
        + (["ingredient", "chest"] if ed == "MG19Alchemy" else [])
    )

    def contains(word, src):
        return " " + norm(word) + " " in " " + src + " "

    wiki_norm = norm(plain(body))
    cues = [x for x in dict.fromkeys(candidates) if contains(x, wiki_norm)]
    page_checks = [
        dict(
            page=p,
            checksum=text_hash(v),
            shared=[x for x in cues if contains(x, norm(v))],
        )
        for p, v in pdf.items()
    ]
    uesp = dict(
        title=title,
        revision=rev,
        checksum=text_hash(body),
        quickHash=text_hash(raw),
        steps=len(baseline),
        orderedHash=digest(baseline),
        detailHash=text_hash(detail),
        notesHash=text_hash(sec.get("notes", "")),
        journalHash=text_hash(raw_journal),
        hasJournal=bool(raw_journal),
    )
    prima = dict(start=first, end=last, related=q["related"], pages=page_checks)
    row = dict(
        ed=ed,
        id=q["id"],
        name=q["name"],
        category=q["category"],
        objective=objective,
        giver=giver,
        loc=loc,
        reward=reward,
        fame=fame,
        requirements=requirements,
        before=before,
        after=after,
        quick=quick_rows,
        parts=parts,
        insight=insight,
        notes=notes,
        links=links,
        starts=[k for k, v in cities.items() if ed in v["starts"]],
        related=[k for k, v in cities.items() if ed in v["related"]],
        halls=[k for k, v in halls.items() if ed in v["starts"] + v["related"]],
        uesp=uesp,
        prima=prima,
        journal=checks,
        alignment="editorial" if stage_map else "suggested",
        route="UESP" if steps == baseline else "Atlas",
        quickHash=digest(steps),
        linkHash=digest(links),
        stageHash=digest(checks),
    )
    row["checksum"] = digest(row)
    return row


def validate(index):
    rows = index["quests"]
    for ed, r in rows.items():
        if r["checksum"] != digest({k: v for k, v in r.items() if k != "checksum"}):
            raise ValueError(f"Bad checksum for {ed}")
        if not r["parts"] or not r["quick"]:
            raise ValueError(f"Missing route for {ed}")
        stripped = [dict(text=s["text"], sub=s["sub"]) for s in r["quick"]]
        if r["route"] == "UESP" and digest(stripped) != r["uesp"]["orderedHash"]:
            raise ValueError(f"Step drift in {ed}")
        for step in r["quick"]:
            if not 1 <= step["part"] <= len(r["parts"]) or set(step["stages"]) - {
                s["number"] for s in r["journal"]
            }:
                raise ValueError(f"Unresolved pointer for {ed}")
    for loc in [*index["cities"].values(), *index["halls"].values()]:
        linked = loc["starts"] + loc["related"]
        if len(set(linked)) != len(linked) or set(linked) - rows.keys():
            raise ValueError("Unresolved quest links")


def build(work, out, *, people_file=None, cities_file=None):
    folder = current()
    verify(folder)
    src = work / "places25.json"
    if sha(src) != CHECKS[src.name]:
        raise ValueError("Unexpected UESP archive")
    wiki = read(src)
    public = PROJECT / "frontend/public"
    people_file = people_file or public / "atlas-people/index.json"
    cities_file = cities_file or public / "atlas-almanac/index.json"
    almanac, people = read(cities_file), read(people_file)
    if almanac["directory"] != sha(people_file) or any(
        d["snapshot"] != folder.name for d in (almanac, people)
    ):
        raise ValueError("Rebuild people and cities for this catalog first")
    reference_index = reference(folder)
    qs = reference_index["articles"]
    titles = articles(wiki, qs)
    cities, halls = city_graph(almanac, wiki, qs, titles)
    items = defaultdict(list)
    with closing(source_connection(folder / "catalog.sqlite")) as db:
        records = {
            ed: json.loads(payload)
            for ed, payload in db.execute(
                "select editor,payload from entities where type='quests'"
            )
        }
        for name, id in db.execute("select name,id from entities where type='items'"):
            items[name].append(id)
    match = targets(
        people,
        almanac,
        cities,
        halls,
        qs,
        items,
        fieldbook()["places"],
        reference_index["names"],
    )
    edits = editorial()
    printed = pages(book())
    rows = {
        ed: make_entry(
            dict(q, title=titles[ed]),
            wiki[titles[ed]],
            records[ed],
            edits.get(ed, {}),
            printed,
            match,
            cities,
            halls,
        )
        for ed, q in qs.items()
    }
    stats = dict(
        quests=len(qs),
        halls=len(halls),
        ordered=sum(r["route"] == "UESP" for r in rows.values()),
        steps=sum(len(r["quick"]) for r in rows.values()),
        parts=sum(len(r["parts"]) for r in rows.values()),
        withTips=sum(bool(r["notes"]) for r in rows.values()),
        pages=sum(bool(r["prima"]["pages"]) for r in rows.values()),
        overlap=sum(
            any(p["shared"] for p in r["prima"]["pages"]) for r in rows.values()
        ),
        matches=sum(s["matched"] for r in rows.values() for s in r["journal"]),
        logs=sum(s["logs"] for r in rows.values() for s in r["journal"]),
    )
    data = dict(
        schema=1,
        snapshot=folder.name,
        archiveHash=sha(src),
        directory=sha(people_file),
        almanac=sha(cities_file),
        source="https://archive.org/details/wiki-en.uesp.net_w-20250225",
        credit="Checklists and walkthroughs adapted from UESPWiki contributors, CC BY-SA 2.5. See each uesp.revision at https://en.uesp.net/w/index.php?oldid= and https://creativecommons.org/licenses/by-sa/2.5/ .",
        guide=EXPECTED if printed else None,
        method="SHA-256 of UTF-8 source text or sorted compact UTF-8 JSON without the object's own checksum. Journal matches require stage number and normalized text. Page overlap and suggested stage links are reading aids, not verification of every claim.",
        quests=rows,
        cities=cities,
        halls=halls,
        stats=stats,
    )
    validate(data)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.json").write_bytes(canonical(data))
    (out / "sha256.txt").write_text(sha(out / "index.json"), encoding="ascii")
    print(stats)
