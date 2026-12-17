"""DEMO data for the offline checklist and stage comparison."""

from copy import deepcopy
import pytest

from atlas.config import digest
from tools.build_quests import validate, best_parts, editorial
from tools.quest_text import quick, journal, journal_section, sections
from tools.quest_notes import STAGES, ROUTES, CHAPTERS


def test_quest_extraction_keeps_sequence_and_substeps():
    article = """== Quick Walkthrough ==
# Go to [[Oblivion:DEMO|DEMO]].
# Decide.
#* Route A.
#* Route B.
# Check back.
==Detailed Walkthrough==
# This should never count.
"""
    steps = quick(sections(article)["quick walkthrough"])
    assert [s["text"] for s in steps] == [
        "Go to DEMO.",
        "Decide.",
        "Route A.",
        "Route B.",
        "Check back.",
    ]
    assert [s["sub"] for s in steps] == [False, False, True, True, False]
    pointers = best_parts(
        steps,
        [
            dict(heading="DEMO", text="Start in DEMO."),
            dict(heading="Finish", text="Check back."),
        ],
    )
    assert (
        len(pointers) == 5 and pointers == sorted(pointers) and set(pointers) == {1, 2}
    )


def test_shared_article_isolates_journal_and_keeps_alternative_logs():
    article = """==Journal Entries==
{{Journal Entries
|id=First
|10||First only
|!|DEMO|Second
| 10
|
| Conditional A {{Quest Comment|if A}} '''or'''<br>
Conditional B
|20|fin|Finish
}}
"""
    raw = journal_section(sections(article), "Second", "First")
    logs = [
        {"text": v, "end": False}
        for v in ["First only", "Conditional A", "Conditional B", "Finish"]
    ]
    stage = dict(key="DEMO", number=10, logs=logs)
    assert journal(raw, [stage])[0]["matched"] == 2
    assert journal(raw, [stage])[0]["checksum"] == digest(stage)
    assert "First only" not in raw


def test_changed_order_and_broken_links_fail_independently():
    steps = quick("# Arrive.\n# Speak.")
    row = dict(
        route="UESP",
        uesp=dict(orderedHash=digest(steps)),
        parts=[{}],
        journal=[dict(number=20)],
        quick=[dict(s, part=1, stages=[20]) for s in steps],
    )
    row["checksum"] = digest(row)
    data = dict(
        quests={"DEMO": row},
        cities={"DEMO": dict(starts=["DEMO"], related=[])},
        halls={},
    )
    validate(data)
    changed = deepcopy(data)
    changed["cities"]["DEMO"]["related"].append("DEMO")
    with pytest.raises(ValueError, match="Unresolved quest"):
        validate(changed)
    row["quick"].reverse()
    with pytest.raises(ValueError, match="Bad checksum"):
        validate(data)
    row.pop("checksum")
    row["checksum"] = digest(row)
    with pytest.raises(ValueError, match="Step drift"):
        validate(data)


def test_editorial_route_bounds():
    rows = editorial()
    assert len(rows) == 17
    for ed, parts in CHAPTERS.items():
        assert len(parts) == len(STAGES[ed])
        if ed in rows:
            assert max(parts) <= len(rows[ed]["parts"])
    for ed in ["MQ04", "FGC02Protect"]:
        stages, chapters = ROUTES[ed]
        assert len(stages) == len(chapters) == 5
