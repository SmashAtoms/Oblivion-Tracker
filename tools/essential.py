"""Classic NPC starting flags and quest-dependent exceptions from UESP."""

import hashlib
import html
import re

from atlas.config import digest


def is_essential(flags: int) -> bool:
    # TES4 NPC_ / ACBS flags. Other bits include gender and level scaling.
    return bool(flags & 0x00000002)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _plain(value):
    value = re.sub(r"\{\{Ref\b.*?\}\}", "", value, flags=re.I)
    value = re.sub(
        r"\[\[([^]|]+)(?:\|([^]]+))?]]",
        lambda m: m[2] or m[1].split(":")[-1].split("#")[0],
        value,
    )
    value = html.unescape(value).replace("_", " ").replace("''", "")
    return " ".join(value.split()).rstrip(".")


def _rows(wiki, text):
    """Match only the first column's article, never links under Found or quests."""
    npc_section = text.partition("==Creatures==")[0]
    for row in re.split(r"(?m)^\|-[^\n]*\n", npc_section)[1:]:
        row = row.partition("\n|}")[0]
        fields = re.split(r"(?m)^\||\|\|", row)[1:]
        if len(fields) != 3:
            raise ValueError("Unexpected UESP Essential NPCs table format")
        link = re.search(r"\[\[((?:Oblivion|Shivering):[^]|]+)", fields[0])
        if not link:
            raise ValueError("Missing UESP Essential NPCs article link")
        title = link[1].replace("_", " ")
        redirect = re.match(
            r"#redirect\s*\[\[([^]|]+)", wiki.get(title, [0, ""])[1], re.I
        )
        if redirect:
            title = redirect[1].replace("_", " ")
        # A page section can describe one special guard among many actors.
        # Preserve its fragment so a generic page match cannot authorize it.
        yield title, (_plain(fields[2]), _sha(row))


# Short qualifications where the list and individual biographies give
# different detail, or a script grants protection only for part of a quest.
_QUALIFICATIONS = {
    "Oblivion:Brother Martin": "Exceptions during Defense of Bruma and Light the Dragonfires",
    "Oblivion:Lucien Lachance": "Protection changes during A Knife in the Dark and Following a Lead",
    "Oblivion:Yellow Team Champion": "The arena opponent uses a different record",
    "Oblivion:Vlarimil Orius": "UESP differs on protection after Sanguine",
    "Oblivion:Glarthir": "UESP differs on protection during Paranoia",
    "Oblivion:Valen Dreth": "Check protection during Scheduled for Execution",
    "Oblivion:Irlav Jarol": "UESP reports protection until The Bloodworm Helm",
    "Shivering:Dylora": "UESP differs on protection during The Helpless Army",
    "Shivering:Shelden": "Loses protection if left to escape alone in Retaking the Fringe",
    "Shivering:Staada": "Protection can change during The Helpless Army",
    "Shivering:Syl": "Protection depends on the path through the ducal rituals",
    "Shivering:Thadon": "Protection depends on the path through the ducal rituals",
    "Shivering:Wide-Eye": "Loses protection when opening the silo in Ritual of Mania",
}


def _condition(title, summary, release):
    if title in _QUALIFICATIONS:
        return _QUALIFICATIONS[title]
    if summary.lower() in ("", "yes", "always", "no", "never"):
        return ""
    if summary.endswith("joins the Knights of the Nine"):
        # Some UESP summaries give the event, while the list names the quest.
        quest = re.search(r"completion of (?:the quest )?(.+)", release)
        if quest:
            return "Essential until joining the Knights after " + quest[1]
    summary = re.sub(r" \(see (?:notes|bugs)\)$", "", summary, flags=re.I)
    return "Essential " + summary[0].lower() + summary[1:]


class EssentialIndex:
    """Use the already resolved NPC Summary for the actor's precise base ID."""

    def __init__(self, wiki):
        self.pages = {}
        for namespace in ("Oblivion", "Shivering"):
            title = namespace + ":Essential NPCs"
            if title not in wiki:
                continue
            revision, body = wiki[title]
            rows = dict(_rows(wiki, body))
            self.pages[title] = revision, _sha(body), rows

    def status(self, actor_id, base, record):
        title, _, metadata, body = record or ("", 0, {}, "")
        source = "Shivering" if title.startswith("Shivering:") else "Oblivion"
        source += ":Essential NPCs"
        revision, source_hash, rows = self.pages.get(source, (0, "", {}))
        release, row_hash = rows.get(title, ("", ""))
        summary = _plain(metadata.get("essential", ""))
        listed = bool(row_hash)
        # A positive starting flag and a conditional end date can both be
        # correct. Conversely, no listing alone does not confirm nonessential.
        temporary = summary.lower().startswith(("during ", "while "))
        negative = summary.lower() in {"no", "never"}
        review = (
            not title
            or not revision
            or (base and not (summary or listed))
            or ((base or listed) and negative)
            or (not base and bool(summary or listed) and not temporary and not negative)
            or title
            in {
                "Oblivion:Vlarimil Orius",
                "Oblivion:Lucien Lachance",
                "Shivering:Dylora",
                "Shivering:Syl",
                "Shivering:Thadon",
            }
        )
        result = dict(
            actor=actor_id,
            base=base,
            label="Essential" if base else "Nonessential",
            condition=_condition(title, summary, release),
            source=source,
            revision=revision,
            sourceHash=source_hash,
            listed=listed,
            rowHash=row_hash,
            summary=summary,
            articleHash=_sha(body) if body else "",
            review=review,
        )
        result["checksum"] = digest(result)
        return result
