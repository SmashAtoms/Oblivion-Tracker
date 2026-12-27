"""DEMO fixtures only."""
import struct
from atlas.skill_groups import read_class, grouping, SKILLS
from atlas.progress import SteamSnapshot


def demo(ids):
    tag = bytes(21) + b"\x05DEMO\0" + bytes(4)
    actor = tag + struct.pack("<13I", 1,5,1,*ids,1,0,0) + b"\x04Mage\x00" + bytes(4)
    skills = dict(zip(SKILLS, range(21)))
    record = read_class(actor, [0x22843], "DEMO", "a"*64, skills)
    return dict(steam=dict(name="DEMO", level=1, race="", sign="", saved="DEMO",
        health=100, magicka=100, stamina=100, gates=None, explored=None,
        checksum="a"*64, magic=dict(skills=skills), skillClass=record))


def test_custom_class_and_hash():
    char = demo([20,14,21,22,17,18,25])
    char["steam"] = SteamSnapshot(**char["steam"]).model_dump()
    g = grouping(char)
    assert g["major"] == ["Alteration","Blade","Conjuration","Destruction","Hand to Hand","Heavy Armor","Restoration"]
    assert len(g["minor"]) == 14 and "Alchemy" in g["minor"]
    char["steam"]["magic"]["skills"]["Blade"] += 1
    assert grouping(char) is None
    char["steam"]["magic"]["skills"]["Blade"] -= 1
    char["steam"]["checksum"] = "b"*64
    assert grouping(char) is None


def test_invalid_class():
    for bad in [11,33,20]:
        assert demo([20,14,21,22,17,18,bad])["steam"]["skillClass"] is None

from test_steam_sync import demo_api


def test_skill_sync_round_trip(demo_api, monkeypatch):
    from atlas import steam_sync, progress
    from atlas.skill_groups import signature
    client, cid, other, slot = demo_api
    key = client.get("steam/saves").json()[0]["id"]
    original = steam_sync.read_slot

    def read(k):
        data = original(k)
        player = data[0]
        sample = demo([20,14,21,22,17,18,25])["steam"]
        player["magic"] = sample["magic"]
        record = player["skillClass"] = sample["skillClass"]
        record["digest"] = signature(player["checksum"], player["magic"]["skills"], record["name"], record["majors"])
        return data

    monkeypatch.setattr(steam_sync, "read_slot", read)
    preview = client.get(f"steam/preview/{cid}/{key}").json()
    req = dict(save=key, preview=preview["preview"], confirm_link=True)
    assert client.post(f"characters/{cid}/steam", json=req).status_code == 200
    with progress.connection() as db:
        stored = progress.profile(db, cid)
        assert not progress.profile(db, other).get("steam")
    assert stored["steam"]["magic"]["skills"] == preview["player"]["magic"]["skills"]
    assert grouping(stored)["major"] == preview["player"]["skillClass"]["majors"]
    assert len(grouping(stored)["minor"]) == 14
