"""Read a private Mutagen JSONL export and compare native proof rows."""

import sys
from atlas.steam import *
from atlas.tes4 import *
from collections import defaultdict

sigmap = {
    "Quest": "QUST",
    "Weapon": "WEAP",
    "Armor": "ARMO",
    "Npc": "NPC_",
    "PlacedObject": "REFR",
}


def compare(path):
    ref = {}
    counter = {}
    matched = Counter()
    issues = []
    samples = defaultdict(list)
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        r = json.loads(line)
        plugin = r["p"]
        if "counts" in r:
            counter[plugin] = r["counts"]
            continue
        local, name = r["id"].split(":")
        ref[plugin, "classic:" + name.lower() + ":" + local] = [
            sigmap[r["sig"]],
            (r["ed"] or "").strip(),
            r["name"].strip(),
            r["stages"],
        ]
    d, b = locate()
    m = scan("classic", d, b)
    stats = {}
    for p in m["files"]:
        if not p["selected"]:
            continue
        for sig, key, form, flags, start, stop, parents, names, fields in records(
            d, p, stats, True
        ):
            if sig == "REFR" and not any(k == b"XMRK" for k, v in fields):
                continue
            first = dict(reversed(fields))
            if b"FULL" not in first:
                continue
            value = [
                sig,
                string(first.get(b"EDID", b"")),
                string(first[b"FULL"]),
                sum(k == b"INDX" for k, v in fields) if sig == "QUST" else None,
            ]
            other = ref.pop((p["name"], key), None)
            if value != other:
                issues.append([p["name"], key, value, other])
            else:
                matched[sig] += 1
                if len(samples[sig]) < 3:
                    samples[sig].append([p["name"], key, value])
        s = stats[p["name"]]
        s["mutagen"] = sum(counter[p["name"]].values())
        s["parity_delta"] = sum(s["counts"].values()) - s["mutagen"]
        for kind, signature in sigmap.items():
            assert counter[p["name"]].get(kind, 0) == s["counts"].get(signature, 0)
    check_sources(d, m)
    report = dict(
        matched=dict(matched),
        mismatches=issues,
        missing=list(ref.values()),
        samples=samples,
        stats=stats,
    )
    write(root() / "staging/parity.json", report)
    print(
        matched,
        "mismatched",
        len(issues),
        issues[:3],
        "missing",
        len(ref),
        list(ref.values())[:3],
    )
    print([(k, v["difference"], v["parity_delta"]) for k, v in stats.items()])
    return not issues and not ref and not any(v["parity_delta"] for v in stats.values())


if __name__ == "__main__":
    sys.exit(0 if compare(sys.argv[1]) else 1)
