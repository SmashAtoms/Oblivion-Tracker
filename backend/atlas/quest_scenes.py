"""Local copies of selected Elder Scrolls Wiki screenshots. Only the CLI goes online."""

import hashlib
import io
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from PIL import Image

from .config import PROJECT, root, sha, write

# Public File: titles from the community's Oblivion Remastered location gallery.
FILES = {
    "Main Quest": "Cloud Ruler Temple Night (Oblivion Remastered).png",
    "Fighters Guild": "Chorrol Fighter Guild Remastered.png",
    "Mages Guild": "Frostcrag Spire Altars (Oblivion Remastered).png",
    "Thieves Guild": "Sterets of Bravil at Night Remastered.png",
    "Dark Brotherhood": "The Black Door Remastered.png",
    "Arena": "Arena District Remastered.png",
    "Daedric Quests": "Azura's Shrine Oblivion Remastered.png",
    "Shivering Isles": "A Strange Door Portal Remastered.png",
    "Knights of the Nine": "Anvil Remastered.png",
    "Official Add-ons": "Frostcrag Spire (Oblivion Remastered).png",
    "Master Training": "Cloud Ruler Temple (Oblivion Remastered).png",
    "Homes": "Cheydinhal from above Remastered.png",
    "Anvil": "Anvil Docks Remastered.png",
    "Bravil": "Bravil Remastered.png",
    "Bruma": "Bruma at Dusk Remastered.png",
    "Cheydinhal": "Cheydinhal Bridge Remastered.png",
    "Chorrol": "Chorrol Remastered.png",
    "City & Regional": "Market District Remastered.png",
    "Imperial City": "Imperial City Palace Remastered.png",
    "Kvatch": "Kvatch Remastered.png",
    "Leyawiin": "Leyawiin city square Remastered.png",
    "Settlements & Wilderness": "Skingrad environs Remastered.png",
    "Skingrad": "Skingrad aerial Remastered.png",
}
WIKI = "https://elderscrolls.fandom.com/wiki/File:"
CDN = "https://static.wikia.nocookie.net/elderscrolls/images/"


def folder():
    return Path(os.environ.get("ATLAS_SCENES", root() / "assets" / "scenes")) / "journal"


def links(category):
    title = FILES[category].replace(" ", "_")
    # MediaWiki distributes uploads into directories by filename.
    prefix = hashlib.md5(title.encode(), usedforsecurity=False).hexdigest()[:2]
    name = quote(title, safe="()")
    url = f"{CDN}{prefix[0]}/{prefix}/{name}/revision/latest"
    if category != "Main Quest":
        url += "/scale-to-width-down/1280"
    return WIKI + name, url


def local(category):
    if category not in FILES:
        return None
    # Key files by source title so changing the selection never reuses a stale image.
    for directory in (folder(), PROJECT / "starter-media/scenes/journal"):
        base = directory / Path(FILES[category]).stem
        for ext in (".webp", ".png"):
            path = base.with_suffix(ext)
            if path.is_file() and not path.is_symlink() and path.resolve().parent == directory.resolve():
                return path
    return None


def inspect(data, category):
    with Image.open(io.BytesIO(data), formats=["WEBP", "PNG"]) as image:
        minimum = 1920 if category == "Main Quest" else 1200
        if not minimum <= image.width <= 4096 or not 540 <= image.height <= 4096:
            raise ValueError(f"Unexpected screenshot size for {category}")
        image.load()
        return image.format.lower(), image.size


def fetch():
    dest = folder()
    dest.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != dest:
        raise ValueError("Choose a local assets folder")
    sources = {}
    for category, title in FILES.items():
        page, url = links(category)
        path = local(category)
        if path is None:
            with urlopen(url, timeout=25) as response:
                if not response.url.startswith(CDN):
                    raise ValueError("Unexpected screenshot source")
                data = response.read(12_000_001)
            if len(data) > 12_000_000:
                raise ValueError("Screenshot too large")
            fmt, size = inspect(data, category)
            path = dest / (Path(title).stem + "." + fmt)
            with path.open("xb") as out:
                out.write(data)
        else:
            _, size = inspect(path.read_bytes(), category)
        sources[category] = dict(page=page, url=url, size=size, sha256=sha(path))
        print(category, size, flush=True)
    manifest = dest / "sources.json"
    if not manifest.is_symlink():
        write(manifest, sources)


if __name__ == "__main__":
    fetch()
