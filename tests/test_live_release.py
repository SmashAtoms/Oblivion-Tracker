"""DEMO checks for the packaged read-only player feed."""

from types import SimpleNamespace
import time

from atlas.api import CREATURE_PHOTOS, app, creature_art
from atlas import oate_live
from atlas.telemetry_service import TelemetryService
from atlas.sharing import permitted


def test_player_feed_is_in_release_and_pair_reads_the_host(monkeypatch):
    assert any(r.path == "/api/v1/oate/position" for r in app.routes)
    assert permitted("GET", "/api/v1/oate/position")

    player = SimpleNamespace(pid=42, path="DEMO.exe")
    reader = (
        lambda name: [player],
        lambda pid, path, identity=None: SimpleNamespace(x=10.0, y=20.0, z=30.0),
        lambda value: {
            "connection": {"status": "connected"},
            "player": {"position": {"x": value.x, "y": value.y, "z": value.z}},
            "validation": {"position_valid": True},
        },
        lambda path: SimpleNamespace(matches=lambda other: True),
    )
    service = TelemetryService(lambda: reader)
    service._sample_once()
    monkeypatch.setattr(oate_live, "telemetry_service", service)
    local = oate_live.oate_position(SimpleNamespace(scope={}))
    paired = oate_live.oate_position(SimpleNamespace(scope={"atlas_pairing": object()}))
    assert local["player"]["position"] == paired["player"]["position"]
    assert local["connection"]["transport"] == "localhost"
    assert paired["connection"]["transport"] == "paired-http"


def test_shared_service_samples_once_for_many_reads(monkeypatch):
    player = SimpleNamespace(pid=42, path="DEMO.exe")
    enumerations = []
    reads = []

    def find(name):
        enumerations.append(name)
        return [player]

    def read(pid, path, identity=None):
        reads.append(identity)
        return SimpleNamespace(x=1.0, y=2.0, z=3.0)

    reader = (
        find,
        read,
        lambda value: {
            "connection": {"status": "connected"},
            "player": {"position": {"x": value.x, "y": value.y, "z": value.z}},
            "validation": {"position_valid": True},
        },
        lambda path: SimpleNamespace(matches=lambda other: True),
    )
    service = TelemetryService(lambda: reader)
    service._sample_once()
    service._sample_once()
    first = service.snapshot("localhost")
    second = service.snapshot("paired-http")
    assert len(enumerations) == 2
    assert len(reads) == 2
    assert first["sequence"] == 2
    assert second["sequence"] == first["sequence"]
    assert first["player"] == second["player"]
    assert service.metrics()["process_enumerations"] == 2
    assert service.metrics()["checksum_validations"] == 1


def test_creature_photo_allowlist_includes_catalog_npc_artwork():
    assert "OB-creature-Ancient Ghost.jpg" in CREATURE_PHOTOS
    assert "OB-NPC-Dremora Caitiff Melee.jpg" in CREATURE_PHOTOS
    assert "SI-npc-Dark Seducer Summon.jpg" in CREATURE_PHOTOS
    assert creature_art("https://example.com/other.jpg").status_code == 400


def test_bundled_creature_photo_never_contacts_network(monkeypatch, tmp_path):
    from atlas import api
    folder = tmp_path / "starter-media/creatures"
    folder.mkdir(parents=True)
    path = folder / "OB-creature-Ancient Ghost.jpg"
    path.write_bytes(b"DEMO artwork")
    monkeypatch.setattr(api, "PROJECT", tmp_path)
    def offline(*args, **kwargs):
        raise AssertionError("Bundled artwork must not contact the network")
    monkeypatch.setattr(api, "urlopen", offline)
    assert api.creature_art(path.name).path == path


def test_shared_service_marks_game_shutdown_stale():
    service = TelemetryService(lambda: (
        lambda name: [],
        lambda pid, path, identity=None: None,
        lambda value: {},
        lambda path: None,
    ))
    service._sample_once()
    result = service.snapshot("localhost")
    assert result["connection"]["status"] == "disconnected"
    assert result["validation"]["stale"] is True


def test_shared_service_caches_unsupported_executable_validation():
    player = SimpleNamespace(pid=42, path="DEMO.exe")
    validations = []

    def validate(path):
        validations.append(str(path))
        raise RuntimeError("unsupported Oblivion executable checksum")

    service = TelemetryService(lambda: (
        lambda name: [player],
        lambda pid, path, identity=None: None,
        lambda value: {},
        validate,
    ))
    service._sample_once()
    service._sample_once()
    assert validations == ["DEMO.exe"]
    assert service.snapshot("localhost")["connection"]["status"] == "error"
    assert service.metrics()["checksum_validations"] == 1


def test_shared_service_revalidates_after_game_restart():
    players = [SimpleNamespace(pid=42, path="DEMO.exe"), SimpleNamespace(pid=43, path="DEMO.exe")]
    current = [players[0]]
    validations = []

    def validate(path):
        validations.append(str(path))
        return SimpleNamespace(matches=lambda other: True)

    service = TelemetryService(lambda: (
        lambda name: list(current),
        lambda pid, path, identity=None: SimpleNamespace(x=float(pid), y=2.0, z=3.0),
        lambda value: {
            "connection": {"status": "connected"},
            "player": {"position": {"x": value.x, "y": value.y, "z": value.z}},
            "validation": {"position_valid": True},
        },
        validate,
    ))
    service._sample_once()
    current[:] = [players[1]]
    service._sample_once()
    assert len(validations) == 2
    assert service.snapshot("localhost")["player"]["position"]["x"] == 43.0


def test_shared_service_marks_an_old_snapshot_stale():
    player = SimpleNamespace(pid=42, path="DEMO.exe")
    service = TelemetryService(lambda: (
        lambda name: [player],
        lambda pid, path, identity=None: SimpleNamespace(x=1.0, y=2.0, z=3.0),
        lambda value: {
            "connection": {"status": "connected"},
            "player": {"position": {"x": value.x, "y": value.y, "z": value.z}},
            "validation": {"position_valid": True},
        },
        lambda path: SimpleNamespace(matches=lambda other: True),
    ))
    service._sample_once()
    service._snapshot["timestamp"] = time.time() - 2
    result = service.snapshot("localhost")
    assert result["connection"]["status"] == "stale"
    assert result["validation"]["stale"] is True
