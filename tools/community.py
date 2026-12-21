"""Rebuild optional V2 guides on the player's Windows host, without journal access."""
import hashlib
import json
import lzma
import os
from pathlib import Path
import shutil
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
import zlib

import zstandard
from atlas.catalog import current
from atlas.config import PROJECT, root, sha
from . import build_cities, build_creatures, build_loot, build_people, build_quests, build_personality

ARCHIVE = "https://archive.org/download/"
DUMP = "wiki-en.uesp.net_w-20250225/en.uesp.net_w-20250225-current.xml.zst"
DUMP_SHA = "8526d4fe90ebef6d7a3ea2c05f92ec91c450ae99304c41af2189fb30b1e8ad5f"
MEDIA = {
    "OB": ("wiki-enuespnet_w/enuespnet_w-20180531-wikidump.7z", lzma.FILTER_LZMA2),
    "SI": ("wiki-uespnet_w/uespnet_w-20140628-wikidump.7z", lzma.FILTER_LZMA1),
}
MANIFEST_SHA = "4896a8532dce1eb468cb7f9cd9bd239b33b245b1d66d5ea8500e071f9a007dfd"


def download(source, start, size):
    headers = {"User-Agent": "OblivionAtlas/2.0 (personal guide import)"}
    if start is not None:
        headers["Range"] = f"bytes={start}-{start+size-1}"
    req = urllib.request.Request(ARCHIVE + source, headers=headers)
    with urllib.request.urlopen(req, timeout=70) as response:
        if start is not None and (
            response.status != 206
            or not response.headers.get("Content-Range", "").startswith(
                f"bytes {start}-{start+size-1}/"
            )
        ):
            raise ValueError("Archive did not serve the requested range")
        data = response.read(size + 1)
        if len(data) != size:
            raise ValueError("Unexpected archive response size")
        return data


def articles(cache):
    target = cache / "places25.json"
    if target.is_file() and sha(target) == build_cities.CHECKS[target.name]:
        return
    source = cache / "current.xml.zst"
    if not source.is_file() or sha(source) != DUMP_SHA:
        print("Downloading the February 2025 UESP text archive (113 MB)...", flush=True)
        data = download(DUMP, None, 112954791)
        if hashlib.sha256(data).hexdigest() != DUMP_SHA:
            raise ValueError("UESP archive checksum mismatch")
        source.write_bytes(data)
        del data
    print("Indexing UESP articles...", flush=True)
    rows = {}
    reader = zstandard.ZstdDecompressor(max_window_size=1024**3)
    with source.open("rb") as raw, reader.stream_reader(raw) as stream:
        for _, page in ET.iterparse(stream, events=["end"]):
            if not page.tag.endswith("}page"):
                continue
            title = page.findtext("{*}title")
            if title.startswith(("Oblivion:", "Shivering:", "Template:Oblivion", "Template:Shivering")):
                revision = page.find("{*}revision")
                text = revision.findtext("{*}text") or ""
                if len(text) < 400000:
                    rows[title] = [int(revision.findtext("{*}id")), text]
            page.clear()
    target.write_bytes(json.dumps(rows).encode())
    if sha(target) != build_cities.CHECKS[target.name]:
        raise ValueError("Unexpected UESP article index")


def valid_image(path, entry):
    return (path.is_file() and path.stat().st_size == entry[2]
            and zlib.crc32(path.read_bytes()) == entry[3])


def ranges(entries):
    # Read only nearby non-solid members together. Never fetch an entire media dump.
    batch = []
    start = end = 0
    for name, entry in sorted(entries, key=lambda pair: pair[1][0]):
        offset, length, _, _ = entry
        if batch and (offset - end > 512000 or offset + length - start > 5_000_000):
            yield start, end, batch
            batch = []
        if not batch:
            start = offset
        batch.append((name, entry))
        end = offset + length
    if batch:
        yield start, end, batch


def pictures(folder, entries):
    folder.mkdir(parents=True, exist_ok=True)
    missing = []
    for name, entry in entries.items():
        if Path(name).name != name or name[:2] not in MEDIA:
            raise ValueError("Bad media name")
        if not valid_image(folder / name, entry):
            missing.append((name, entry))
    for prefix, (archive, codec) in MEDIA.items():
        batches = list(ranges((k, v) for k, v in missing if k.startswith(prefix)))
        for i, (start, end, members) in enumerate(batches, 1):
            print(f"Reading {prefix} {folder.name} {i}/{len(batches)}...", flush=True)
            for attempt in range(2):
                try:
                    body = download(archive, start, end - start)
                    for name, (off, length, size, crc) in members:
                        chunk = body[off-start:off-start+length]
                        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                            filters=[{"id":codec,"dict_size":16 << 20}])
                        # Some raw 7z LZMA streams omit an end marker.
                        # The indexed size and CRC identify the complete member.
                        pixels = decoder.decompress(chunk, max_length=size)
                        if len(pixels) != size or zlib.crc32(pixels) != crc:
                            raise ValueError("Media checksum mismatch")
                        (folder / name).write_bytes(pixels)
                    break
                except (OSError, ValueError, lzma.LZMAError) as e:
                    if attempt:
                        print("Skipped an unavailable media block.", str(e))
                    else:
                        time.sleep(1)
    return {name: entry for name, entry in entries.items() if valid_image(folder / name, entry)}


def activate(stage):
    # Installed application files may be read-only. Generated guides belong to
    # the writable Atlas data directory, separate from bundled release guides.
    dest = root() / "guides" / stage.name
    dest.mkdir(parents=True, exist_ok=True)
    # Publish immutable media before replacing the two small index files.
    for path in stage.iterdir():
        if path.suffix in (".png", ".jpg") or (path.suffix == ".json" and path.name not in ("index.json",)):
            shutil.copyfile(path, dest / path.name)
    for name in ("index.json", "sha256.txt"):
        with tempfile.NamedTemporaryFile(dir=dest, delete=False) as out:
            out.write((stage / name).read_bytes())
        os.replace(out.name, dest / name)


def media_manifest():
    manifest = PROJECT / "editorial/community-media.json"
    if sha(manifest) != MANIFEST_SHA:
        raise ValueError("Unexpected media manifest")
    images = json.loads(manifest.read_bytes())
    images['cities'].update(build_cities.place_media())
    return images


def main(progress=print):
    if not current():
        raise SystemExit("First start Atlas and choose Scan Steam and Build catalog.")
    # A manual folder may have been selected after artwork was first opened.
    from atlas.art import game
    game.cache_clear()
    cache = root() / "community-v2"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        work = Path(tmp)
        progress("Building local loot tables")
        loot = work / "atlas-loot"
        build_loot.build(loot)
        activate(loot)
        progress("Checking guide source archive")
        articles(cache)
        images = media_manifest()
        for group, entries in images.items():
            target = cache / group
            target.mkdir(exist_ok=True)
            for name, entry in entries.items():
                bundled = PROJECT / "starter-media" / group / name
                if valid_image(bundled, entry) and not valid_image(target / name, entry):
                    shutil.copyfile(bundled, target / name)
        progress("Preparing guide artwork")
        plates = pictures(cache / "cities", images["cities"])
        portraits = pictures(cache / "photos", images["photos"])
        people, cities = work / "atlas-people", work / "atlas-almanac"
        progress("Building People and daily routines")
        build_people.build(cache, people, media=portraits)
        personality = work / "atlas-personality"
        build_personality.build(cache / "places25.json", people_file=people / "index.json", out=personality)
        build_cities.build(cache, cities, media=plates, people_file=people/"index.json")
        quests = work / "atlas-quests"
        progress("Building quests and walkthroughs")
        build_quests.build(cache, quests, people_file=people/"index.json", cities_file=cities/"index.json")
        creatures = work / "atlas-creatures"
        build_creatures.build(cache, creatures)
        activate(creatures)
        activate(people)
        activate(personality)
        activate(cities)
        activate(quests)
        if len(plates)+len(portraits) < sum(map(len, images.values())):
            print("Some images are missing. Run Build guides again to retry.")
    print("Guides ready. Refresh Atlas on both screens.")


if __name__ == "__main__":
    main()
