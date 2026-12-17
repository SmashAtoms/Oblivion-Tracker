"""Small synthetic location fixture. No local catalog or PDF required."""

from atlas.config import digest
from atlas.fieldbook import text_hash
from tools.place_facts import place_facts


def test_map_note_isolated_from_other_entries_and_hash_bound():
    page = "1. DEMO Fort: Conjurers.\n2. DEMO Mine: Trolls."
    wiki = "{{Place Summary\n|description=A fort containing [[Oblivion:Conjurer|conjurers]].\n}}\nTrolls are absent."
    sites = {
        "fixture": {
            "name": "DEMO Fort",
            "world": "Cyrodiil",
            "prima": {"page": 499, "text": "Conjurers."},
        }
    }
    articles = {"Oblivion:DEMO Fort": [12, wiki]}
    row = place_facts(sites, articles, {499: page})["fixture"]
    assert row["matched"] == ["conjurer"]
    assert row["wikiHash"] == text_hash(wiki)
    assert row["rev"] == 12
    assert row["pages"] == [499]
    assert row["pageHashes"] == {"499": text_hash(page)}
    assert row["prima"]
    assert "[[" not in row["blurb"]
    assert row.pop("checksum") == digest(row)
    missing = place_facts(sites, articles, {})["fixture"]
    assert missing["matched"] == [] and not missing["prima"]
    assert missing["pageHashes"] == {}
    updated = place_facts(sites, articles, {499: page + " "})["fixture"]
    assert digest(row) != updated["checksum"]


def test_isles_specific_note_and_reviewed_alias():
    sites = {
        "demo": {"name": "Longtooth Camp", "world": "Shivering Isles"},
        "other": {"name": "Isolated House", "world": "Interior", "mentions": [514]},
    }
    articles = {
        "Shivering:Longtooth Camp": [
            2,
            "|description=A campsite north of town containing Heretics.\n{{Quest Link|The Fork of Horripilation}}",
        ],
        "Oblivion:Longtooth Camp": [3, "Wrong world"],
    }
    guides = {
        435: "20. Long Tooth Camp: The Fork of Horripilation.\n21. DEMO: Heretics.",
        514: "1. Drakelowe: Isolated house.",
    }
    data = place_facts(sites, articles, guides)
    assert data["demo"]["rev"] == 2
    assert data["demo"]["matched"] == ["The Fork of Horripilation"]
    assert data["demo"]["pages"] == [435]
    assert data["other"]["wikiHash"] == ""
    assert not data["other"]["prima"]
    assert data["other"]["matched"] == []
