"""One-time, explicit import of selected public Steam gallery images for this installation."""

import io
import json
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from .config import root, write

GALLERIES = {
    22330: {
        "woodland": "0000009037",
        "chapel": "0000009041",
        "town": "0000009052",
        "inn": "0000009057",
        "ruins": "0000009060",
        "study": "0000009061",
    },
    2623190: {
        "vista": "ss_3cfe517f1464aa4d77df744c1e3d96e506da378d",
        "glade": "ss_5b7d3079d983cd40a8f0b676b164e6c0fbf3edd2",
        "hall": "ss_27619a5ffb8d3b41d807a0387dc0a3d3616d4b48",
    },
}
SCENES = {k for gallery in GALLERIES.values() for k in gallery}


def fetch():
    folder = root() / "assets" / "scenes"
    folder.mkdir(parents=True, exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError("Choose a local assets folder")
    sources = {}
    for app, choices in GALLERIES.items():
        with urllib.request.urlopen(
            f"https://store.steampowered.com/api/appdetails?appids={app}&l=english",
            timeout=20,
        ) as response:
            pictures = json.loads(response.read(4000000))[str(app)]["data"][
                "screenshots"
            ]
        for key, stem in choices.items():
            candidates = [
                p["path_full"]
                for p in pictures
                if Path(urlparse(p["path_full"]).path).name == stem + ".1920x1080.jpg"
            ]
            if not candidates:
                continue
            url = candidates[0]
            p = urlparse(url)
            if (
                p.scheme != "https"
                or p.hostname
                not in (
                    "shared.akamai.steamstatic.com",
                    "shared.fastly.steamstatic.com",
                    "shared.cloudflare.steamstatic.com",
                )
                or not p.path.startswith(f"/store_item_assets/steam/apps/{app}/")
            ):
                continue
            out = folder / (key + ".jpg")
            if not out.exists():
                with urllib.request.urlopen(url, timeout=25) as response:
                    jpg = response.read(12000001)
                if len(jpg) > 12000000:
                    raise ValueError("Artwork too large")
                with Image.open(io.BytesIO(jpg), formats=["JPEG"]) as im:
                    if max(im.size) > 4096:
                        raise ValueError("Resolution outside gallery range")
                    im.verify()
                with out.open("xb") as file:
                    file.write(jpg)
            sources[key] = dict(app=app, url=url)
            print(key, out.stat().st_size)
    if not (folder / "sources.json").is_symlink():
        write(folder / "sources.json", sources)


if __name__ == "__main__":
    fetch()
