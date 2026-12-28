"""Stage only manifest-selected public artwork; never copy a user's data tree."""
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
from urllib.parse import quote
from urllib.request import Request, urlopen

from PIL import Image
from atlas import quest_scenes, scenery
from atlas.config import PROJECT
from tools import community


def main():
    source = Path(os.environ["ATLAS_MEDIA_SOURCE"])
    target = Path(os.environ["ATLAS_RELEASE_MEDIA"])
    for group, entries in community.media_manifest().items():
        for name, entry in entries.items():
            original = source / "community-v2" / group / name
            dest = target / group / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if community.valid_image(original, entry):
                shutil.copyfile(original, dest)
        available = community.pictures(target / group, entries)
        if len(available) != len(entries):
            raise ValueError(f"Incomplete {group} artwork: {len(available)}/{len(entries)}")
    for name in scenery.SCENES:
        original = source / "assets/scenes" / (name + ".jpg")
        dest = target / "scenes" / original.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, dest)
    for category, name in quest_scenes.FILES.items():
        originals = [(source / "assets/scenes/journal" / Path(name).stem).with_suffix(ext)
                     for ext in (".webp", ".png")]
        original = next(p for p in originals if p.is_file())
        quest_scenes.inspect(original.read_bytes(), category)
        dest = target / "scenes/journal" / original.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, dest)

    names = json.loads((PROJECT / "editorial/creature-media.json").read_bytes())
    dest = target / "creatures"
    dest.mkdir(parents=True, exist_ok=True)
    if archive_index := os.environ.get("ATLAS_ARCHIVE_INDEX"):
        entries = {}
        for prefix, filename in (("OB", "images18.json"), ("SI", "images14.json")):
            index = json.loads((Path(archive_index) / filename).read_bytes())
            entries.update({name: index[name] for name in names if name.startswith(prefix)})
        if len(community.pictures(dest, entries)) != len(names):
            raise ValueError("Incomplete archived creature artwork")
        for name in names:
            with Image.open(dest / name) as picture:
                picture.verify()
        print(f"Staged all curated artwork, including {len(names)} checksum-verified creature images.")
        return

    def fetch(name):
        if Path(name).name != name:
            raise ValueError("Invalid creature filename")
        path = dest / name
        if not path.is_file():
            req = Request("https://en.uesp.net/wiki/Special:FilePath/" + quote(name),
                          headers={"User-Agent": "OblivionAtlas/3.3 artwork packaging"})
            with urlopen(req, timeout=30) as response:
                data = response.read(8_000_001)
            if len(data) > 8_000_000:
                raise ValueError("Oversized creature artwork")
            path.write_bytes(data)
        with Image.open(path) as picture:
            if picture.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Invalid creature image")
            picture.verify()
        return name

    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch, name): name for name in names}
        completed = 0
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
                completed += 1
            except Exception as exc:
                failures.append((futures[future], str(exc)))
            if (completed + len(failures)) % 25 == 0:
                print(f"Creature artwork: {completed}/{len(names)}, errors={len(failures)}", flush=True)
    if failures:
        raise RuntimeError(f"Artwork staging incomplete: {failures}")
    print(f"Staged all curated portraits, city scenes, 23 quest scenes and {completed} creature images.")


if __name__ == "__main__":
    main()
