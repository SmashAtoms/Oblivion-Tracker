"""DEMO Classic actors and UESP table fragments."""

import hashlib

from atlas.config import digest
from tools.essential import EssentialIndex, is_essential


TABLE = """{|class="wikitable"
|-
| [[Oblivion:DEMO alias|{{Anchor|DEMO alias}}]]
| [[Oblivion:DEMO Town|Town]]
| During [[Oblivion:DEMO Quest|DEMO Quest]]
|-
| [[Oblivion:DEMO Guard]]
| [[Oblivion:DEMO Town|Town]]
| ''never''
|}
==Creatures==
|-
| [[Oblivion:DEMO Creature]]
| Town
| ''never''
|}"""


def test_starting_status_and_checksum_are_specific_to_the_record():
    assert is_essential(0x83)
    assert not is_essential(0x81)
    wiki = {
        "Oblivion:Essential NPCs": [123, TABLE],
        "Oblivion:DEMO alias": [234, "#REDIRECT [[Oblivion:DEMO Actor]]"],
    }
    index = EssentialIndex(wiki)
    actor = (
        "Oblivion:DEMO Actor",
        345,
        {"essential": "Until [[Oblivion:DEMO Quest|DEMO Quest]]"},
        "DEMO biography",
    )
    status = index.status("classic:oblivion.esm:000000", True, actor)
    assert status["listed"] and not status["review"]
    assert status["label"] == "Essential"
    assert status["condition"] == "Essential until DEMO Quest"
    assert status["sourceHash"] == hashlib.sha256(TABLE.encode()).hexdigest()
    assert status["revision"] == 123
    checksum = status.pop("checksum")
    assert checksum == digest(status)
    assert (
        index.status("classic:knights.esp:000000", True, actor)["checksum"] != checksum
    )
    conflict = index.status("classic:oblivion.esm:000000", False, actor)
    assert conflict["review"] and conflict["label"] == "Nonessential"
    assert conflict["checksum"] != checksum


def test_only_the_named_individual_in_the_correct_namespace_matches():
    index = EssentialIndex(
        {
            "Oblivion:Essential NPCs": [5, TABLE],
            "Oblivion:DEMO Guard": [6, "#REDIRECT [[Oblivion:Guards#DEMO]]"],
            "Shivering:Essential NPCs": [7, TABLE.replace("Oblivion:", "Shivering:")],
        }
    )
    for article in ("DEMO Town", "DEMO Quest", "Guards", "DEMO Creature"):
        record = ("Oblivion:" + article, 2, {}, "DEMO")
        assert not index.status("DEMO", False, record)["listed"]
    actor = ("Shivering:DEMO alias", 3, {"essential": "During DEMO Quest"}, "DEMO")
    result = index.status("DEMO", False, actor)
    assert result["source"] == "Shivering:Essential NPCs" and result["revision"] == 7
    assert result["listed"] and not result["review"]
    assert result["condition"] == "Essential during DEMO Quest"
    assert result["label"] == "Nonessential"
    assert index.status("DEMO", True, None)["review"]
