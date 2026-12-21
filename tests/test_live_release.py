"""DEMO checks for the packaged read-only player feed."""

from types import SimpleNamespace

from atlas.api import CREATURE_PHOTOS, app, creature_art
from atlas import oate_live
from atlas.sharing import permitted


def test_player_feed_is_in_release_and_pair_reads_the_host(monkeypatch):
    assert any(r.path == "/api/v1/oate/position" for r in app.routes)
    assert permitted("GET", "/api/v1/oate/position")

    player = SimpleNamespace(pid=42, path="DEMO.exe")
    monkeypatch.setattr(
        oate_live,
        "_reader",
        lambda: (
            lambda name: [player],
            lambda pid, path: SimpleNamespace(x=10.0, y=20.0, z=30.0),
            lambda value: {
                "connection": {"status": "connected"},
                "player": {"position": {"x": value.x, "y": value.y, "z": value.z}},
                "validation": {"position_valid": True},
            },
        ),
    )
    local = oate_live.oate_position(SimpleNamespace(scope={}))
    paired = oate_live.oate_position(SimpleNamespace(scope={"atlas_pairing": object()}))
    assert local["player"]["position"] == paired["player"]["position"]
    assert local["connection"]["transport"] == "localhost"
    assert paired["connection"]["transport"] == "paired-http"


def test_creature_photo_allowlist_includes_catalog_npc_artwork():
    assert "OB-creature-Ancient Ghost.jpg" in CREATURE_PHOTOS
    assert "OB-NPC-Dremora Caitiff Melee.jpg" in CREATURE_PHOTOS
    assert "SI-npc-Dark Seducer Summon.jpg" in CREATURE_PHOTOS
    assert creature_art("https://example.com/other.jpg").status_code == 400
