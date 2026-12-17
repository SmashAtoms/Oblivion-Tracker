"""DEMO records for local cross-reference and attribution checks."""

from atlas.config import digest
from tools.people_stories import evidence, role_sentence, sentences, story, variant


def actor():
    return dict(
        id="demo:101",
        name="Ava Reed",
        title="Oblivion:Ava Reed",
        rev=99,
        aliases=["Ava Reed"],
        links=["Ava Reed", "Ava"],
        wikiHash="abc",
        race="Breton",
        job="Commoner",
        city="Anvil",
        site="Ava Reed's House",
        services=[],
        affiliations=[],
        mentions=[[6, "Anvil"]],
        quests=[{"name": "The Missing Letter"}],
    )


def test_nearby_guide_mentions_need_the_correct_actor_and_uesp_cue():
    row = actor()
    body = "Ava Reed lives in Anvil and appears in The Missing Letter."
    options = [("City", "Anvil"), ("Quest", "The Missing Letter"), ("Person", "Rollo")]
    for text in (
        "Ava goes to Anvil.",
        "Meet Ava Reed-Smith in Anvil.",
        "Ava Reed waits here. In Anvil you meet Rollo.",
        "1. Ava Reed 2. Anvil",
        "Ava Reed works with Rollo.",
        "Ava Reed " + "some text " * 20 + "in Anvil.",
    ):
        assert not evidence(row, body, sentences({6: text}), options)
    guide = sentences({6: "Find Ava Reed in Anvil during The Missing Letter."})
    assert evidence(row, body, guide, options) == [
        dict(kind="Quest", value="The Missing Letter", page=6),
        dict(kind="City", value="Anvil", page=6),
    ]
    assert not evidence(row, "", guide, options)
    assert not evidence(row | {"links": []}, body, guide, options)


def test_summary_hash_includes_page_when_only_the_name_matches():
    row = actor()
    guide = sentences({6: "Ava Reed is nearby."})
    body = "'''Ava Reed''' is a Breton commoner who runs an inn in [[Oblivion:Anvil|Anvil]]."
    a = story(row, body, guide, {}, {"6": "hash-a"})
    b = story(row, body, guide, {}, {"6": "hash-b"})
    assert a["blurb"] == "Ava Reed runs an inn in Anvil."
    assert a["prima"] is True and a["matched"] == []
    assert a["checksum"] != b["checksum"]
    assert a.pop("checksum") == digest(a)
    row["mentions"] = []
    single = story(row, body, {}, {}, {})
    assert single["prima"] is False and not single["pageHashes"]


def test_separate_quest_doubles_and_reject_invalid_wiki_clauses():
    row = actor()
    assert not role_sentence(row, "'''Ava Reed''' is the owner of [[Unfinished.")
    assert not role_sentence(row, "'''Ava Reed''' is a young trainer of.")
    assert not role_sentence(row, "'''Ava Reed-Smith''' is the town's baker.")
    syl = row | dict(name="Syl", title="Shivering:Syl")
    assert "Duchess" in variant(syl)
    assert "decoy" in variant(syl | dict(title="Shivering:Syl (double)"))
    for side in ("Mania", "Dementia"):
        twin = row | dict(name="Atrabhi", title=f"Shivering:Atrabhi ({side})")
        assert side in variant(twin)
