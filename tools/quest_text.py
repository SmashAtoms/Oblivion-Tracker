"""Extract the attributed UESP checklist, guide facts and journal evidence."""

import html
import re
from collections import Counter, defaultdict

from atlas.config import digest

# Quest records that share an article, point at a redirect, or lack their own header.
SPECIAL = {
    "FGD00JoinFG": "Oblivion:Fighters Guild",
    "FGC03Flagon": "Oblivion:Den of Thieves",
    "TGDirections": "Oblivion:Independent Thievery",
    "TG04BloodPrice": "Oblivion:Cast out of the Thieves Guild",
    "ArenaDialogue": "Oblivion:Arena (faction)",
    "SE11a": "Shivering:Symbols of Office",
    "HouseBruma": "Oblivion:Bruma House for Sale",
    "HouseChorrol": "Oblivion:Arborwatch",
    "DLCHorseArmor": "Oblivion:Horse Armor (quest)",
}
LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
HEADER = re.compile(r"{{Quest Header\b(.*?)\n\s*}}", re.I | re.S)


def header(body):
    m = HEADER.search(body)
    return (
        {
            k.strip().lower(): v.strip()
            for k, v in re.findall(r"(?m)^\|\s*([^=|\n]+)=(.*)", m[1])
        }
        if m
        else {}
    )


def articles(wiki, quests):
    by_id = defaultdict(set)
    for t, (_, body) in wiki.items():
        if not t.startswith(("Oblivion:", "Shivering:")):
            continue
        h = header(body)
        if h:
            for field in re.findall(r"(?im)^\|\s*id\d*\s*=\s*(.+)", body):
                for ed in re.findall(r"\w+", field):
                    by_id[ed.lower()].add(t)
    titles = {}
    for ed, q in quests.items():
        namespace = "Shivering:" if q["category"] == "Shivering Isles" else "Oblivion:"
        names = by_id[ed.lower()]
        exact = namespace + q["name"]
        t = SPECIAL.get(ed) or (next(iter(names)) if len(names) == 1 else exact)
        if t not in wiki or not t.startswith(namespace):
            raise ValueError(f"Missing article for {ed} · {t}")
        titles[ed] = t
    return titles


def template(m):
    cmd, *args = m[1].split("|")
    k = cmd.lower().strip()
    if k in (
        "sic",
        "nowrap",
        "small",
        "hover",
        "hovertext",
        "quest link",
        "item link",
        "color",
        "note",
        "anchor",
        "quest comment",
        "good",
        "bad",
        "sup",
        "linkable entry",
        "level",
        "nowraplinks",
        "nonumber",
    ):
        return (
            (args[-1] if k == "color" else args[0])
            if args and k not in ("quest comment", "anchor")
            else ""
        )
    if k.startswith(("oblivion:", "shivering:")):
        return cmd.split(":")[-1]
    return ""


def plain(raw):
    s = html.unescape(raw).replace("_", " ").replace("\xa0", " ")
    s = re.sub(r"<!--.*?-->|<ref\b[^>]*?/>|<ref\b.*?</ref>", "", s, flags=re.S | re.I)
    s = re.sub(r"\[\[(?:File|Image):.*?\]\]", "", s, flags=re.I)
    s = LINK.sub(lambda m: m[2] or m[1].split(":")[-1].partition("#")[0], s)
    for _ in range(3):
        s = re.sub(r"{{([^{}]+)}}", template, s)
    s = re.sub(r"<br\s*/?>", " · ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[https?://[^ ]+\s+([^]]*)\]", r"\1", s)
    s = re.sub(r"'{2,5}", "", s)
    s = re.sub(r"\s+([.,)])", r"\1", s)
    return " ".join(s.split()).strip(" ·")


def sections(body):
    current = ""
    parts = defaultdict(list)
    for line in body.splitlines():
        m = re.match(r"^==\s*([^=].*?)\s*==\s*$", line)
        if m:
            current = m[1].strip().lower()
        elif current:
            parts[current].append(line)
    return {k: "\n".join(v).strip() for k, v in parts.items()}


def quick(raw):
    result = []
    for line in raw.splitlines():
        if not line.startswith(("#", "*")):
            continue
        prefix, content = re.match(r"^([#*:]+)\s*(.*)", line).groups()
        value = plain(content)
        if value:
            result.append(dict(text=value, sub=len(prefix) > 1))
    return result


def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", s.lower().replace("\xad", "")))


def journal_section(sec, ed, primary):
    raw = sec.get("journal entries") or sec.get("quest stages", "")
    if (
        ed == "SE46"
    ):  # Split's two mutually exclusive columns in the original wikitable.
        lines = []
        for row in raw.split("|-"):
            m = re.match(r"\s*\|(\d+)\|\|[^|]*\|(.*)", row, re.S)
            if m:
                values = re.sub(r"^colspan=2 {{Al\|C}}\|", "", m[2])
                for value in values.strip().split("\n|"):
                    lines.append("|" + m[1] + "||" + value)
        return "\n".join(lines)
    first, *more = re.split(r"(?m)^\|!\|[^\n|]*\|([^\n]+)", raw)
    id_match = re.search(r"(?im)^\|id\s*=\s*(\w+)", first)
    sections = {id_match[1] if id_match else primary.split(" ")[0].strip(","): first}
    sections.update({k.strip(): v for k, v in zip(more[::2], more[1::2])})
    return next(
        (v for k, v in sections.items() if k.lower() == ed.lower()),
        "" if more or ed in SPECIAL else raw,
    )


def journal(body, stages):
    # Match by stage number and normalized text independently. Never mark alternatives complete.
    entries = defaultdict(set)
    # Both |10||text and three-line rows occur in the dump. A stage can
    # contain multiple mutually exclusive logs separated by a bold 'or'.
    rows = re.split(r"(?m)^\|\s*(\d+)\s*\|[^|\n]*\s*\|", body)
    for n, line in zip(rows[1::2], rows[2::2]):
        line = re.split(r"(?m)^}}", line)[0]
        for option in re.split(r"(?i)\s*'{2,5}or'{2,5}\s*|<br\s*/?>", line):
            s = norm(plain(option))
            if s:
                entries[int(n)].add(s)
    output = []
    for st in stages:
        logs = [log["text"] for log in st["logs"] if log["text"].strip()]
        matches = sum(norm(log) in entries.get(st["number"], set()) for log in logs)
        output.append(
            dict(
                key=st["key"],
                number=st["number"],
                matched=matches,
                logs=len(logs),
                finish=any(log["end"] for log in st["logs"]),
                checksum=digest(st),
            )
        )
    return output


def terms(s):
    return {v for v in norm(s).split() if len(v) > 3 and v not in STOP}


STOP = set(
    "they that what which only find will have then after from with when your their this before speak talk some these there once them into about back give need take must through return guild should time inside other quest kill where another around level make help here meet head while over first item told bring reach next going just walk leave enter following follow again also during most report until upon done many room more went still agree reward place tell been door want certain either along people".split()
)


def chapter_refs(paragraphs, stages, overrides=()):
    # Shared, discriminating terms give optional reading pointers, not completion rules.
    candidates = [
        (st["number"], terms(" ".join(log["text"] for log in st["logs"])))
        for st in stages
    ]
    freq = Counter(v for n, ws in candidates for v in ws)
    out = []
    for i, paragraph in enumerate(paragraphs):
        if overrides and i < len(overrides):
            out.append(
                [n for n in overrides[i] if any(num == n for num, _ in candidates)]
            )
            continue
        tokens = terms(paragraph)
        scores = [
            (sum(1 / freq[w] for w in ws & tokens), n)
            for n, ws in candidates
            if len(ws & tokens) >= 2
        ]
        score, n = max(scores, default=(0, 0))
        out.append(
            [n] if score >= 1.25 and sum(v == score for v, _ in scores) == 1 else []
        )
    return out
