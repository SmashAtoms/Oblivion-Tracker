"""Synthetic DEMO save. No access to game files or real character journals."""

import json
import sqlite3
import struct
import pytest
from fastapi.testclient import TestClient
from atlas.api import app
from atlas import classic_save as reader, steam_sync as sync, progress
from atlas.sharing import permitted

Q = "classic:knights.esp:000101"
L = "classic:oblivion.esm:000102"


def demo():
    def record(form, kind, flags, body):
        return struct.pack("<IBIBH", form, kind, flags, 125, len(body)) + body

    def text(name):
        return bytes([len(name)]) + name

    header = (
        bytes(4)
        + text(b"DEMO\0")
        + struct.pack("<H", 4)
        + text(b"DEMO Hall\0")
        + bytes(40)
    )
    lead = b"TES4SAVEGAME\0\x7d" + bytes(20) + struct.pack("<I", len(header)) + header
    lead += b"\x03" + text(b"Oblivion.esm") + text(b"DEMO.esp") + text(b"Knights.esp")
    npc = bytes([40, 50, 60, 30, 40, 50, 40, 30]) + struct.pack(
        "<IHHHHII", 0, 50, 0, 0, 4, 0, 14
    )
    actor = bytearray(400)
    actor[:2] = b"\xecB"
    actor[21:23] = b"\x96B"
    struct.pack_into("<I", actor, 51 + 44, 7)
    stage = bytes([2, 2, 10, 1, 1]) + bytes(5) + bytes([20, 0, 0])
    body = (
        bytes(32 + 2 + 8 + 4 + 4 + 8)
        + b"".join(
            [
                record(7, 35, 28, npc),
                record(20, 50, 0, actor),
                record(0x2000101, 59, 0x10000004, stage),
                record(0x1000101, 59, 0x10000004, stage),
                record(0x102, 49, 0x404, bytes(28) + b"\1\0\x33\3"),
                record(0x103, 49, 0x400, b"\1\0\x33\1"),
                record(0x104, 48, 0, b""),
                record(0x105, 49, 0x08000000, b""),
            ]
        )
        + bytes(4)
    )
    return lead + struct.pack("<II", len(lead) + 8 + len(body), 8) + body + bytes(8)


def test_classic_records():
    data = demo()
    stats, quests, markers, cells, chests = reader.parse(data)
    assert (stats["health"], stats["magicka"], stats["stamina"], stats["gates"]) == (
        114,
        150,
        180,
        7,
    )
    assert quests == {Q: {"completed": True, "stages": [10]}}
    assert markers == {L}
    assert reader.player_stats(b"", [], "DEMO")["gates"] is None
    assert not reader.quest(0x10000004, bytes([1, 1, 10, 1, 0]))["completed"]
    for broken in [
        data[:-1],
        data[:200],
        b"GVAS" + data,
        data.replace(b"\0\x7d", b"\0\x7f", 1),
    ]:
        with pytest.raises(ValueError):
            reader.parse(broken)
    assert not permitted("GET", "/api/v1/steam/saves")
    assert not permitted("GET", "/api/v1/steam/preview/DEMO/key")
    assert not permitted("POST", "/api/v1/characters/" + "a" * 32 + "/steam")


@pytest.fixture
def demo_api(tmp_path, monkeypatch):
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    monkeypatch.setattr(reader, "directories", lambda: {tmp_path})
    slot = tmp_path / "DEMO.ess"
    slot.write_bytes(demo())
    progress.write(tmp_path / "current.json", {"snapshot": "a" * 64})
    folder = progress.current()
    folder.mkdir(parents=True)
    with sqlite3.connect(folder / "catalog.sqlite") as db:
        db.execute(
            "create table entities(id text,type text,payload text, category text, name text)"
        )
        for key, typ, cat in [
            (Q, "quests", "Fighters Guild"),
            (L, "locations", "Cave"),
        ]:
            value = dict(
                id=key,
                sources=[key],
                type=typ,
                category=cat,
                name="DEMO",
                stages=[dict(key=Q + "-10")],
            )
            db.execute(
                "insert into entities values(?,?,?,?,?)",
                (key, typ, json.dumps(value), cat, "DEMO"),
            )
    zone = dict(
        id="classic:oblivion.esm:000104",
        name="DEMO room",
        points=[dict(id="classic:oblivion.esm:000105", kind="Boss chest")],
    )
    monkeypatch.setattr(sync, "fieldbook", lambda: dict(places={L: dict(zones=[zone])}))
    with TestClient(app, base_url="http://127.0.0.1:8765/api/v1/") as c:
        c.headers.update({"x-atlas-token": c.get("health").json()["token"]})
        ids = [
            c.post(
                "characters", json={"name": "DEMO " + name, "notes": "DEMO notes"}
            ).json()["id"]
            for name in "AB"
        ]
        yield c, *ids, slot


def test_merge_and_backup(demo_api):
    c, a, b, slot = demo_api
    slot_id = c.get("steam/saves").json()[0]["id"]
    url = f"characters/{a}/steam"
    preview = f"steam/preview/{a}/{slot_id}"
    info = c.get(preview).json()
    assert info["items"][0]["evidence"] == dict(rooms=["DEMO room"], zones=1, bosses=1)
    req = dict(save=slot_id, preview=info["preview"])
    assert c.post(url, json=req).status_code == 409
    req["confirm_link"] = True
    assert c.post(f"characters/{b}/steam", json=req).status_code == 409
    assert c.post(url, json=dict(req, cleared=[Q])).status_code == 422
    progress.mutate(
        a,
        L,
        progress.Change(revision=0, notes="DEMO", favorite=True),
        dict(type="locations"),
    )
    assert c.post(url, json=req).status_code == 409
    req["preview"] = c.get(preview).json()["preview"]
    assert c.post(url, json=req).json() == {"changed": 2}
    with progress.connection() as db:
        assert progress.profile(db, a)["level"] == 4
        assert progress.profile(db, a)["notes"] == "DEMO notes"
        assert progress.profile(db, b)["level"] == 1
        assert progress.state(db, b, Q)[1] == 0
        q = progress.state(db, a, Q)[0]
        assert q.done and q.stages == {Q + "-10": True}
        loc = progress.state(db, a, L)[0]
        assert loc.done and not loc.cleared and loc.notes == "DEMO" and loc.favorite
    req["preview"] = c.get(preview).json()["preview"]
    assert c.post(url, json=req).json() == {"changed": 0}
    assert c.post(url, json=dict(req, cleared=[L])).json() == {"changed": 1}
    with progress.connection() as db:
        assert progress.state(db, a, L)[0].cleared
    assert slot.read_bytes() == demo()
    backups = list((progress.root() / "backups").glob("*.json"))
    assert len(backups) == 2
    for backup in backups:
        bundle = progress.Bundle.model_validate_json(backup.read_bytes())
        assert progress.restore(bundle)["profiles"] == ["DEMO A", "DEMO B"]
    slot.write_bytes(b"DEMO changed")
    assert c.post(url, json=req).status_code == 409
