"""Stage public community media for the Windows release."""
import os
import json
from pathlib import Path
from PIL import Image

from atlas import quest_scenes, scenery
from tools import community


def artwork_paths(root):
    for name in json.loads((community.PROJECT / "editorial/creature-media.json").read_bytes()):
        path = root / "creatures" / name
        with Image.open(path) as picture:
            picture.verify()
        yield path
    for group, entries in community.media_manifest().items():
        for name, entry in entries.items():
            path = root / group / name
            if not community.valid_image(path, entry):
                raise ValueError(f"Missing or invalid public image {name}")
            yield path
    for key in sorted(scenery.SCENES):
        yield root / "scenes" / (key + ".jpg")
    for category in quest_scenes.FILES:
        base = root / "scenes/journal" / Path(quest_scenes.FILES[category]).stem
        matches = [base.with_suffix(ext) for ext in (".webp", ".png") if base.with_suffix(ext).is_file()]
        if len(matches) != 1:
            raise ValueError(f"Missing or ambiguous quest artwork for {category}")
        yield matches[0]


def main():
    folder = Path(os.environ["ATLAS_RELEASE_MEDIA"]).resolve()
    os.environ["ATLAS_DATA"] = str(folder.parent / "artwork-import")
    os.environ["ATLAS_SCENES"] = str(folder / "scenes")
    for group, entries in community.media_manifest().items():
        community.pictures(folder / group, entries)
    scenery.fetch()
    source = Path(os.environ["ATLAS_DATA"]) / "assets/scenes"
    folder.joinpath("scenes").mkdir(parents=True, exist_ok=True)
    for key in scenery.SCENES:
        name = key + ".jpg"
        (folder / "scenes" / name).write_bytes((source / name).read_bytes())
    quest_scenes.fetch()
    for path in artwork_paths(folder):
        if not path.is_file():
            raise FileNotFoundError(path)


if __name__ == "__main__":
    main()
