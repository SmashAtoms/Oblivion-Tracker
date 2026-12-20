"""Preview and merge Classic Steam saves into one journal on the host."""

import hashlib
import json
import struct
from fastapi import APIRouter, HTTPException
from pydantic import Field
from . import classic_save
from .config import digest, now
from .fieldbook import fieldbook
from .progress import (
    Model,
    Profile,
    SteamSnapshot,
    backup,
    connection,
    lock,
    profile,
    record_change,
    state,
)
from .routes import catalog, snap

router = APIRouter()
DUNGEONS = {"Ayleid ruin", "Cave", "Mine", "Fort"}


class Merge(Model):
    save: str = Field(pattern="^[0-9a-f]{64}$")
    preview: str = Field(pattern="^[0-9a-f]{64}$")
    cleared: list[str] = Field(default_factory=list, max_length=1000)
    confirm_link: bool = False


@router.get("/steam/saves")
def choices():
    return sorted(
        [info for info, _ in classic_save.saves()],
        key=lambda x: x["saved"],
        reverse=True,
    )


def read_slot(key):
    for info, path in classic_save.saves():
        if info["id"] != key:
            continue
        try:
            with path.open("rb") as f:
                data = f.read(classic_save.LIMIT + 1)
            if len(data) > classic_save.LIMIT:
                raise ValueError("Too large")
            player, quests, markers, cells, chests = classic_save.parse(data)
            if not any(x["id"] == key for x, _ in classic_save.saves()):
                break
            player.update(
                saved=info["saved"], checksum=hashlib.sha256(data).hexdigest()
            )
            return player, quests, markers, cells, chests
        except (ValueError, OSError, struct.error, IndexError, OverflowError) as exc:
            raise HTTPException(
                422, "Incomplete or unsupported Classic save. Try another slot."
            ) from exc
    raise HTTPException(409, "The save changed. Scan again.")


def evidence(place, cells, chests):
    zones = place.get("zones", [])
    rooms = [z["name"] for z in zones if z["id"] in cells]
    bosses = sum(
        p["id"] in chests and p["kind"] == "Boss chest"
        for z in zones
        for p in z["points"]
    )
    return dict(rooms=rooms, zones=len(zones), bosses=bosses)


def plan(db, cid, slot):
    player, quests, markers, cells, chests = slot
    person = profile(db, cid)
    person.pop("id")
    saved = Profile(**person)
    current = saved.steam
    if current and (
        current.name != player["name"]
        or any(
            getattr(current, k) and player[k] and getattr(current, k) != player[k]
            for k in ("race", "sign")
        )
    ):
        raise HTTPException(
            409,
            "This journal is linked to another game character. Choose its save or switch Atlas profiles.",
        )
    if current and player["saved"] < current.saved:
        raise HTTPException(
            409,
            "This save predates the last sync. Choose a newer slot to keep your journal current.",
        )
    try:
        places = fieldbook()["places"]
    except HTTPException:
        places = {}
    items = []
    updates = {}
    versions = {}
    seen_q = set()
    seen_l = set()
    with catalog() as cat:
        for row in cat.execute(
            "select payload from entities where type in ('quests','locations') order by category,name"
        ):
            entry = json.loads(row[0])
            key = entry["id"]
            isq = entry["type"] == "quests"
            hits = [k for k in entry["sources"] if k in (quests if isq else markers)]
            if not hits:
                continue
            obj, rev = state(db, cid, key)
            versions[key] = rev
            before = obj.model_dump_json()
            item = dict(
                id=key,
                name=entry["name"],
                category=entry["category"],
                type=entry["type"],
            )
            if isq:
                seen_q.update(hits)
                finished = any(quests[k]["completed"] for k in hits)
                reached = {f"{k}-{n}" for k in hits for n in quests[k]["stages"]}
                stages = [s["key"] for s in entry["stages"] if s["key"] in reached]
                if not stages and not finished:
                    continue
                if finished and obj.status in ("in_progress", "not_started"):
                    obj.prior = obj.status
                    obj.status = "completed"
                    obj.done = True
                elif obj.status == "not_started":
                    obj.status = "in_progress"
                obj.stages.update(dict.fromkeys(stages, True))
                item.update(finished=finished, stages=len(stages), status=obj.status)
            else:
                seen_l.update(hits)
                obj.done = True
                item.update(cleared=obj.cleared)
                if entry["category"] in DUNGEONS:
                    item["evidence"] = evidence(places.get(key, {}), cells, chests)
            item["changed"] = before != obj.model_dump_json()
            items.append(item)
            updates[key] = (rev, before, obj)
    fingerprint = digest([cid, person, snap().name, versions, player, items])
    result = dict(
        preview=fingerprint,
        player=player,
        items=items,
        linked=bool(current),
        skippedQuests=len(quests.keys() - seen_q),
        skippedMarkers=len(markers - seen_l),
    )
    return result, saved, updates


@router.get("/steam/preview/{cid}/{key}")
def preview(cid: str, key: str):
    slot = read_slot(key)
    with lock, connection() as db:
        return plan(db, cid, slot)[0]


@router.post("/characters/{cid}/steam")
def apply(cid: str, request: Merge):
    slot = read_slot(request.save)
    with lock:
        with connection() as db:
            result, saved, updates = plan(db, cid, slot)
        if request.preview != result["preview"]:
            raise HTTPException(
                409, "The save or journal changed. Review a fresh preview."
            )
        if not saved.steam and not request.confirm_link:
            raise HTTPException(409, "Confirm the game character before linking.")
        eligible = {
            x["id"] for x in result["items"] if "evidence" in x and not x["cleared"]
        }
        if not set(request.cleared) <= eligible:
            raise HTTPException(422, "Choose only discovered dungeons in this preview.")
        for k in request.cleared:
            updates[k][2].cleared = True
        stats = result["player"]
        saved.level = stats["level"]
        saved.steam = SteamSnapshot(**{k: stats[k] for k in SteamSnapshot.model_fields if k in stats})
        changed = [
            k for k, (_, old, s) in updates.items() if old != s.model_dump_json()
        ]
        with connection() as db:
            if not changed and dict(id=cid, **saved.model_dump()) == profile(db, cid):
                return dict(changed=0)
        backup()
        with connection(True) as db:
            if plan(db, cid, slot)[0]["preview"] != request.preview:
                raise HTTPException(409, "The journal changed. Review a fresh preview.")
            for k in changed:
                record_change(db, cid, k, *updates[k], "steam")
            db.execute(
                "UPDATE characters SET profile=?,updated=? WHERE id=?",
                (saved.model_dump_json(), now(), cid),
            )
        return dict(changed=len(changed))
