"""DEMO story evidence. No game files needed."""

import pytest
from atlas.config import digest
from atlas.fieldbook import text_hash
from tools.essential import EssentialIndex
from tools.story_checks import check_stories


def signed(**fields):
    return {**fields, "checksum": digest(fields)}


def demo():
    wiki = {
        "Oblivion:Essential NPCs": (1, "DEMO list"),
        "Oblivion:Actor": (2, "DEMO actor"),
        "Oblivion:Town": (3, "DEMO place"),
    }
    pages = {"1": text_hash("DEMO text")}
    profile = signed(
        id="a",
        blurb="DEMO person",
        title="Oblivion:Actor",
        rev=2,
        wikiHash=text_hash("DEMO actor"),
        matched=[{"page": 1, "value": "Town"}],
        prima=True,
        pageHashes=pages.copy(),
    )
    status = EssentialIndex(wiki).status(
        "a", False, ("Oblivion:Actor", 2, {}, "DEMO actor")
    )
    row = signed(
        id="a",
        story=profile,
        essential=status,
        title=profile["title"],
        wikiHash=profile["wikiHash"],
        mentions=[[1, "Town"]],
    )
    place = signed(
        id="b",
        blurb="DEMO town",
        title="Oblivion:Town",
        rev=3,
        wikiHash=text_hash("DEMO place"),
        matched=[],
        prima=True,
        pages=[1],
        pageHashes=pages.copy(),
    )
    return [row], {"a": {"essential": False}}, {"b": {}}, {"b": place}, wiki, pages


def test_context_and_name_only_are_counted_separately():
    report = check_stories(*demo())
    assert report["people"]["shared"] == 1
    assert report["places"]["shared"] == 0
    assert report["places"]["both"] == 1
    assert not report["essential"]


def test_reject_changed_input_or_output_and_missing_records():
    rows, actors, places, stories, wiki, pages = demo()

    def rejects():
        with pytest.raises(ValueError):
            check_stories(rows, actors, places, stories, wiki, pages)

    actors["a"]["essential"] = True
    rejects()
    actors["a"]["essential"] = False
    pages["1"] = "wrong"
    rejects()
    pages["1"] = text_hash("DEMO text")
    wiki["Oblivion:Town"] = (4, "DEMO edited")
    rejects()
    wiki["Oblivion:Town"] = (3, "DEMO place")
    rows[0]["story"]["blurb"] = "DEMO edited"
    rejects()
    rows[0]["story"]["blurb"] = "DEMO person"
    stories["b"]["blurb"] = "DEMO edited"
    rejects()
    stories.clear()
    rejects()
