"""Validate each biography, location note and protection flag before publication."""

from atlas.config import digest
from atlas.fieldbook import text_hash


def _signed(row):
    return digest({k: v for k, v in row.items() if k != "checksum"}) == row["checksum"]


def _article(wiki, title):
    if not title:
        return 0, ""
    revision, text = wiki[title]
    return revision, text_hash(text)


def _check_entry(key, note, wiki, pages):
    if not _signed(note) or note["id"] != key or not note["blurb"].strip():
        raise ValueError(f"Invalid summary or checksum for {key}")
    if _article(wiki, note["title"]) != (note["rev"], note["wikiHash"]):
        raise ValueError(f"UESP revision mismatch for {key}")
    cited = note["pageHashes"]
    if bool(cited) != note["prima"] or any(
        n not in pages or h != pages[n] for n, h in cited.items()
    ):
        raise ValueError(f"Prima page mismatch for {key}")
    if note["matched"] and not (note["rev"] and cited):
        raise ValueError(f"Missing evidence for shared references on {key}")


def _coverage(notes):
    return dict(
        total=len(notes),
        wiki=sum(bool(n["rev"]) for n in notes),
        prima=sum(n["prima"] for n in notes),
        both=sum(bool(n["rev"] and n["prima"]) for n in notes),
        shared=sum(bool(n["matched"]) for n in notes),
    )


def check_stories(rows, actors, places, stories, wiki, pages):
    if set(stories) != set(places):
        raise ValueError("Location summary coverage mismatch")
    if len({p["id"] for p in rows}) != len(rows):
        raise ValueError("Duplicate NPC profile")
    for key, note in stories.items():
        _check_entry(key, note, wiki, pages)
        if set(map(str, note["pages"])) != set(note["pageHashes"]):
            raise ValueError(f"Missing location page reference for {key}")
    for row in rows:
        key = row["id"]
        note, status = row["story"], row["essential"]
        _check_entry(key, note, wiki, pages)
        if (
            not _signed(row)
            or note["title"] != row["title"]
            or note["wikiHash"] != row["wikiHash"]
            or {str(n) for n, _ in row["mentions"]} != set(note["pageHashes"])
            or any(
                str(cue["page"]) not in note["pageHashes"] for cue in note["matched"]
            )
        ):
            raise ValueError(f"Profile evidence mismatch for {key}")
        if (
            not _signed(status)
            or status["actor"] != key
            or status["base"] != actors[key]["essential"]
            or status["label"] != ("Essential" if status["base"] else "Nonessential")
            or status["articleHash"] != row["wikiHash"]
            or not status["revision"]
            or _article(wiki, status["source"])
            != (status["revision"], status["sourceHash"])
        ):
            raise ValueError(f"Invalid essential status for {key}")
    flags = [r["essential"] for r in rows]
    return dict(
        people=_coverage([r["story"] for r in rows]),
        places=_coverage(list(stories.values())),
        essential=sum(f["base"] for f in flags),
        conditional=sum(bool(f["condition"]) for f in flags),
        review=sum(f["review"] for f in flags),
    )
