"""DEMO records for the local companion guides."""

import pytest
from tools.build_people import fields, formids, index_guide, resolve
from tools.build_loot import pool


def test_same_number_in_another_plugin_is_not_a_match():
    assert list(formids("xx00000A", "")) == []
    assert list(formids("xx00000A", "Knights of the Nine")) == [
        "classic:knights.esp:00000A"
    ]
    raw = "{{NPC Summary\n|baseid=0000000A\n|city=\n|loc=DEMO\n}}"
    assert fields(raw)["city"] == ""
    assert (
        resolve({"Oblivion:DEMO": [12, raw]}, {"classic:knights.esp:00000A": {}}) == {}
    )
    assert (
        resolve({"Oblivion Mod:DEMO": [12, raw]}, {"classic:oblivion.esm:00000A": {}})
        == {}
    )


def test_guide_mentions_are_unambiguous_and_contextual():
    rows = [
        dict(
            aliases=[name, "Shared"],
            quests=[],
            city="Leyawiin",
            site="",
            affiliations=[],
            mentions=[],
        )
        for name in ("Agata", "Agatha")
    ]
    index_guide(rows, {1: "Shared. Agataville.", 2: "Agata. Leyawiin.", 3: "AGATHA"})
    assert rows[0]["mentions"] == [[2, "Leyawiin"]]
    assert rows[1]["mentions"] == [[3, ""]]
    assert rows[0]["links"] == ["Agata"]


def test_nested_chest_tiers_keep_fixed_items_separate():
    box = {"items": [("root", 1), ("gem", 2)]}
    items = {key: {} for key in ["gem", "book", "ring", "coin", "impossible"]}
    lists = {
        "root": (False, [(1, "early"), (8, "late")]),
        "early": (True, [(2, "book"), (9, "impossible")]),
        "late": (True, [(3, "coin"), (10, "ring")]),
    }
    assert pool(box, items, lists) == dict(
        fixed={"gem": 2},
        possible={"book": 2, "ring": 10, "coin": 8},
        limited={"book": [[2, 7]]},
    )
    with pytest.raises(ValueError, match="Cycle"):
        pool(box, items, {"root": (True, [(1, "root")])})
