from atlas.api import app
from atlas.progress import *
from fastapi.testclient import TestClient
import pytest, shutil, time, statistics


@pytest.fixture
def live(tmp_path, monkeypatch):
    active = Path(os.environ.get("ATLAS_TEST_SNAPSHOT", "missing"))
    if not (active / "manifest.json").is_file():
        pytest.skip("Pass a real private snapshot for integration")
    monkeypatch.setenv("ATLAS_DATA", str(tmp_path))
    dest = tmp_path / "catalogs/classic" / active.name
    dest.mkdir(parents=True)
    for name in ("manifest.json", "counts.json", "catalog.sqlite", "issues.json"):
        shutil.copyfile(active / name, dest / name)
    write(tmp_path / "current.json", {"snapshot": active.name})
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        c.headers.update({"x-atlas-token": c.get("/api/v1/health").json()["token"]})
        yield c


def test_catalog_flow(live):
    c = live
    api = "/api/v1/"
    get = lambda route: c.get(api + route).raise_for_status().json()
    user = (
        lambda name: c.post(api + "characters", json={"name": name})
        .raise_for_status()
        .json()["id"]
    )
    a, b = user("DEMO"), user("DEMO 2")
    pre = "characters/" + a + "/"
    who = "?character_id=" + a
    summary = get(pre + "summary")
    assert summary["grand"] == [
        0,
        sum(summary["totals"][t][1] for t in ("quests", "locations")),
    ]
    equipment = get("reference/equipment" + who)
    assert len(equipment) == len({x["id"] for x in equipment}) == 173
    assert equipment[0]["editor"] == "FurHelmet" and equipment[0]["available"] == 1
    assert {x["section"] for x in equipment} == {
        "Light armor",
        "Heavy armor",
        "Blade",
        "Blunt",
        "Bows",
        "Arrows",
    }
    assert c.get(api + "art/scenes/not-an-image").status_code == 404
    assert c.get(api + "art/journal/not-an-image").status_code == 404
    assert c.get(api + "art/skin/not-an-image").status_code == 404
    ref = get("reference/index")
    assert ref["articles"]["MQ02"]["start"] == 79
    assert ref["articles"]["MQ02"]["end"] == 81
    assert all(v["steps"] for v in ref["articles"].values())
    assert {v["category"] for v in ref["articles"].values()} <= ref[
        "illustrations"
    ].keys()
    assert not get("search" + who + "&browse=true&q=Jauffre&type=people")["total"]
    assert c.get(api + "art/page/0").status_code == 404
    first = get(
        "items" + who + "&category=Weapons&sort=Damage&descending=true&limit=5"
    )["rows"]
    numbers = [row["info"]["Damage"] for row in first]
    assert numbers == sorted(numbers, reverse=True)
    for kind in ("quests", "items", "people", "locations"):
        entry = get(kind + who + "&status=" + ("leveled" if kind == "items" else ""))[
            "rows"
        ][0]
        key = entry["id"]
        detail = get(kind + "/" + key + who)
        change = (
            lambda **x: c.put(api + pre + kind + "/" + key, json=x)
            .raise_for_status()
            .json()
        )
        if kind == "items":
            v = detail["variants"][-1]["id"]
            change(revision=0, variant=v, quantity=50)
            change(revision=1, variant=v, quantity=0)
            assert get(pre + "summary")["variants"] == 1
        else:
            change(revision=0, done=True)
        if kind == "quests":
            st = detail["stages"][0]["key"]
            assert change(revision=1, stage=st, checked=True)["done"]
            assert get("search" + who + "&q=" + detail["ed"])["total"] >= 1
        assert get("search" + who + "&q=" + detail["form"])["total"] >= 1
    assert get(pre + "summary")["grand"][0] == 2
    assert get("characters/" + b + "/summary")["grand"][0] == 0
    assert get("maps/Cyrodiil/markers" + who)[0]["x"]
    assert c.get(api + "search" + who + "&q=%27--").status_code == 200
    assert (
        c.put(api + pre + "quests/bad", json={"done": True, "revision": 0}).status_code
        == 404
    )
    data = get("backups/" + c.post(api + "backups").json()["name"])
    assert c.post(api + "backups/restore-preview", json=data).json()["rows"] == 4
    assert c.post(api + "backups/restore", json=data).status_code == 400
    restored = (
        c.post(api + "backups/restore?confirm=true", json=data)
        .raise_for_status()
        .json()["created"]
    )
    assert get("characters/" + restored[0] + "/summary")["grand"][0] == 2
    data["payload"]["profiles"][0]["profile"]["name"] = "Tampered"
    assert c.post(api + "backups/restore-preview", json=data).status_code == 422
    assert c.post(api + "wallpapers", content=b"<svg/>").status_code == 422
    assert c.get(api + "backups/..%2f..%2fcurrent.json").status_code != 200
    for endpoint in ("search" + who + "&q=ch", "quests" + who, pre + "summary"):
        times = []
        for _ in range(20):
            start = time.perf_counter()
            get(endpoint)
            times.append(time.perf_counter() - start)
        print(
            endpoint.split("?")[0].split("/")[-1],
            "p95 ms",
            round(sorted(times)[18] * 1000, 2),
        )
