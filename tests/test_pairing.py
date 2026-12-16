import ipaddress
import time

from fastapi.testclient import TestClient

from atlas.api import app, token
from atlas.sharing import Pairing


def peer():
    pair = Pairing(ipaddress.ip_interface("192.168.40.8/24"), 8766)

    async def remote(scope, receive, send):
        scope["atlas_pairing"] = pair
        await app(scope, receive, send)

    address = "http://" + pair.host
    client = TestClient(remote, client=("192.168.40.11", 10001), base_url=address)
    client.headers.update({"origin": address})
    return pair, client


def test_pairing_is_one_time_and_host_controls_stay_local():
    pair, c = peer()
    code = pair.code
    assert "Connect your journal" in c.get("/").text
    assert code not in c.get("/").text
    assert c.get("/api/v1/health").status_code == 401
    assert c.get("/api/v1/characters").status_code == 401
    assert c.get("/api/v1/art/journal").status_code == 401
    assert c.get("/", headers={"host": "localhost"}).status_code == 403
    assert (
        c.post(
            "/pair", data={"code": code}, headers={"origin": "http://other"}
        ).status_code
        == 403
    )
    assert (
        c.post("/pair", data={"code": code}, follow_redirects=False).status_code == 303
    )
    assert c.post("/pair", data={"code": code}).status_code == 403
    health = c.get("/api/v1/health").json()
    assert health["remote"] and health["token"] != token
    assert pair.status()["connected"] and not pair.status()["code"]
    assert c.get("/api/v1/art/journal").status_code == 200
    c.headers.update({"x-atlas-token": health["token"]})
    assert c.delete("/api/v1/characters/" + "a" * 32).status_code == 403
    for url in (
        "backups",
        "sharing",
        "catalog/report",
        "wallpapers",
        "imports/current",
        "characters/" + "a" * 32 + "/export.csv",
    ):
        assert c.get("/api/v1/" + url).status_code == 403
    for url in ("sharing/stop", "backups/restore", "imports/run", "wallpapers"):
        assert c.post("/api/v1/" + url).status_code == 403
    pair.rotate()
    assert c.get("/api/v1/health").status_code == 401


def test_pairing_expiry_lockout_and_subnet():
    pair, c = peer()
    pair.expires = time.monotonic() - 1
    assert c.post("/pair", data={"code": pair.code}).status_code == 403
    pair.rotate()
    for _ in range(4):
        assert c.post("/pair", data={"code": "invalid"}).status_code == 403
    assert c.post("/pair", data={"code": "invalid"}).status_code == 429
    assert c.post("/pair", data={"code": pair.code}).status_code == 403
    pair.rotate()
    pair.interface = ipaddress.ip_interface("192.168.50.8/24")
    assert c.get("/").status_code == 403
    assert c.post("/pair", data={"code": pair.code}).status_code == 403
