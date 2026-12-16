"""Synthetic DEMO fixtures. No guide or installed game needed."""

import struct

import pytest
from fastapi import HTTPException

from atlas.fieldbook import compare, graph, notes, text_hash
from atlas.sharing import permitted
from atlas.terrain import heights
from atlas.progress import Change, State, update, init, connection, create, Profile
from atlas.routes import character_notes, change


def test_demo_road_and_interior_graph():
    a = (10, 20, 40)
    b = (100, -80, 4)
    nodes = b"".join(struct.pack("<3fB3x", *point, 1) for point in (a, b))
    destinations = b"".join(struct.pack("<3f", *point) for point in (b, a))
    result = graph({b"PGRP": nodes, b"PGRR": destinations}, True)
    assert result == dict(nodes=[[20, 10], [-80, 100]], edges=[[0, 1]])
    assert result == graph({b"PGRP": nodes, b"PGRR": struct.pack("<hh", 1, 0)})
    with pytest.raises(ValueError):
        graph({b"PGRP": nodes, b"PGRR": b""})


def test_demo_terrain_delta():
    data = struct.pack("<f", 1) + bytes([255, 3]) + bytes(31) + bytes([2]) + bytes(1089)
    result = list(heights(data))
    assert len(result) == 1024
    assert result[:2] == [0, 24] and result[32] == 16


def test_demo_entries_do_not_cross_gate_boundaries():
    entries = notes(
        {
            500: "1. DEMO Vault: Two-level cave, boss chest.\n2. DEMO gate\n3. DEMO Hall: Upper room.\nWorld Maps\nFooter"
        }
    )
    assert set(entries) == {"demovault", "demohall"}
    assert entries["demovault"]["sha"] == text_hash("Two-level cave, boss chest.")
    assert entries["demohall"]["text"] == "Upper room."
    zones = [{"points": []}, {"points": [{"kind": "Boss chest"}]}]
    checks = compare({"size": "M", "tags": []}, entries["demovault"], zones)
    assert len(checks) == 3 and all(r["match"] for r in checks)
    assert not all(r["match"] for r in compare(None, entries["demovault"], zones[:1]))
    assert not compare(None, {"text": "On the top two levels."}, zones)
    assert entries["demovault"]["sha"] != text_hash("Two-level cave.")


def test_demo_marker_checks_are_independent():
    s = State()
    for checked in [True, False]:
        update(
            s,
            Change(revision=0, stage="find:demo", checked=checked),
            {"type": "locations"},
        )
        assert bool(s.stages.get("find:demo")) == checked
        assert not s.done and not s.cleared
    with pytest.raises(HTTPException):
        update(s, Change(revision=0, stage="demo", checked=True), {"type": "locations"})


def test_demo_concurrent_notes(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    init()
    with connection(True) as db:
        cid = create(db, Profile(name="DEMO"))["id"]
    assert character_notes(cid, "", "DEMO note")["notes"] == "DEMO note"
    assert change(cid, Profile(name="DEMO", level=2))["notes"] == "DEMO note"
    with pytest.raises(HTTPException) as exc:
        character_notes(cid, "", "STALE")
    assert exc.value.status_code == 409
    assert character_notes(cid, "DEMO note", "DEMO updated")["level"] == 2


def test_paired_reference_permissions():
    for name in ["fieldbook", "spells", "roads", "directory", "places/demo"]:
        assert permitted("GET", "/api/v1/reference/" + name)
    assert permitted("PATCH", "/api/v1/characters/" + "a" * 32 + "/notes")
    assert not permitted("GET", "/api/v1/reference/audit")
    assert not permitted("POST", "/api/v1/reference/verify")
    assert not permitted("DELETE", "/api/v1/characters/" + "a" * 32)
