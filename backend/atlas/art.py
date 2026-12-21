"""Read only the selected local textures from classic BSA archives."""

import functools
import io
import json
import os
import struct
import threading
from contextlib import closing
from pathlib import Path

import pypdfium2 as pdf
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from PIL import Image

from .catalog import source_connection
from .config import PROJECT, root, sha
from .progress import current
from .reading import ART, reference, supplement
from .scenery import SCENES
from . import quest_scenes
from .steam import locate, safe, subrecords
from .tes4 import payload, string


def texture_index(archive):
    with archive.open("rb") as f:
        magic, version, start, flags, folders, files, folder_bytes, file_bytes, _ = (
            struct.unpack("<4s8I", f.read(36))
        )
        if (
            magic != b"BSA\0"
            or version != 103
            or flags & 3 != 3
            or folders > 80000
            or files > 250000
            or file_bytes > 32000000
        ):
            raise ValueError("Unsupported archive header")
        f.seek(start)
        counts = [struct.unpack("<QII", f.read(16))[1] for i in range(folders)]
        if sum(counts) != files:
            raise ValueError("Archive entry count mismatch")
        entries = []
        for count in counts:
            folder = f.read(f.read(1)[0]).rstrip(b"\0").decode("cp1252").lower()
            for _ in range(count):
                _, size, off = struct.unpack("<QII", f.read(16))
                entries.append(
                    (
                        folder,
                        size & 0x3FFFFFFF,
                        off,
                        bool(flags & 4) ^ bool(size & 0x40000000),
                    )
                )
        names = f.read(file_bytes).split(b"\0")
        if len(names) != files + 1:
            raise ValueError("Incomplete texture index")
        return {
            (row[0] + "/" + name.decode("cp1252")).replace("\\", "/").lower(): (
                archive,
                *row[1:],
            )
            for name, row in zip(names, entries)
        }


def texture(rec):
    path, size, off, compressed = rec
    if size > 34000000 or off + size > path.stat().st_size:
        raise ValueError("Invalid texture range")
    with path.open("rb") as f:
        f.seek(off)
        data = f.read(size)
    if compressed:
        data = payload(data, 0x40000)
    if not data.startswith(b"DDS "):
        raise ValueError("Expected DDS")
    h, w = struct.unpack_from("<II", data, 12)
    if w * h > 16777216:
        raise ValueError("Large texture")
    return Image.open(io.BytesIO(data), formats=["DDS"])


@functools.lru_cache(2)
def archive_index(d):
    files = {}
    for file in d.glob("*.bsa"):
        if file.name.lower() in (
            "oblivion - textures - compressed.bsa",
            "dlcshiveringisles - textures.bsa",
            "knights.bsa",
            "dlcbattlehorncastle.bsa",
            "dlchorsearmor.bsa",
            "dlcfrostcrag.bsa",
            "dlcthievesden.bsa",
            "dlcvilelair.bsa",
        ):
            files.update(texture_index(safe(d, file.name)))
    return files


router = APIRouter()
pdf_lock = threading.Lock()
EXPECTED = "3c5b2b7bee218ce123e4b96c37a9abc81b97de3b6428cec01505e45d89934d5b"
BOOK = "The Elder Scrolls IV Oblivion Game of the Year Prima Official Guide.pdf"


@functools.lru_cache(1)
def matched(path, mtime, size):
    return sha(path) == EXPECTED


def book():
    path = Path(os.environ.get("ATLAS_GUIDE", Path.home() / "Downloads" / BOOK))
    try:
        stat = path.stat()
        if matched(path, stat.st_mtime_ns, stat.st_size):
            return path
    except OSError:
        pass


def encode(im, kind="JPEG"):
    dst = io.BytesIO()
    if kind == "JPEG":
        im = im.convert("RGB")
    im.save(dst, kind, quality=92)
    return dst.getvalue()


@functools.lru_cache(96)
def illustration(path, n, index):
    with pdf_lock, pdf.PdfDocument(path) as doc:
        page = doc[n - 1]
        for i, obj in enumerate(page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE])):
            w, h = obj.get_px_size()
            if (
                i == index
                or index is None
                and 280 <= w <= 720
                and 1.48 < w / max(h, 1) < 1.98
                and h >= 143
            ):
                return encode(obj.get_bitmap().to_pil())


@functools.lru_cache(5)
def scan_page(path, n):
    with pdf_lock, pdf.PdfDocument(path) as doc:
        page = doc[n - 1]
        return encode(page.render(scale=2.5).to_pil())


@router.get("/reference/index")
def index():
    folder = current()
    if not folder:
        raise HTTPException(409, "Import a catalog first.")
    return dict(
        **reference(folder),
        available=bool(book()),
        landmarks=list(supplement(folder)[1].values()),
    )


@router.get("/art/page/{n}")
def page(n: int):
    path = book()
    if not path or not 1 <= n <= 545:
        raise HTTPException(404, "Guide unavailable.")
    return Response(scan_page(path, n), media_type="image/jpeg")


@functools.lru_cache(1)
def game():
    return locate(directory=os.environ.get("ATLAS_GAME_DATA"))[0]


@functools.lru_cache(4)
def world_map(file):
    im = texture(archive_index(game())["textures/menus/map/world/" + file + ".dds"])
    if file == "cyrodiil_resized":
        im = im.crop((0, 0, 2048, 1673))
    return encode(im)


@router.get("/art/world/{world}")
def overlay(world: str):
    if world not in ("Cyrodiil", "Shivering Isles", "The Fringe"):
        raise HTTPException(404)
    try:
        return Response(
            world_map("cyrodiil_resized" if world == "Cyrodiil" else "tes4semap"),
            media_type="image/jpeg",
        )
    except (KeyError, ValueError, OSError):
        raise HTTPException(404, "Local map unavailable.")


@functools.lru_cache(600)
def icon_data(folder, key):
    with closing(source_connection(folder / "catalog.sqlite")) as db:
        r = db.execute(
            "SELECT payload FROM entities WHERE id=? AND type IN ('items','quests')",
            (key,),
        ).fetchone()
        if not r:
            return
        e = json.loads(r[0])
    d = game()
    with safe(d, e["plugin"]).open("rb") as f:
        f.seek(e["offset"])
        sig, n, flags = struct.unpack_from("<4sII", f.read(20))
        if sig.decode("ascii") != e["sig"] or n > 16000000:
            return
        fields = dict(reversed(list(subrecords(payload(f.read(n), flags)))))
    file = (
        string(fields.get(b"ICON", fields.get(b"ICO2", b""))).replace("\\", "/").lower()
    )
    if file:
        bsa = archive_index(d)
        for scale in ("menus", "menus80", "menus50"):
            hit = bsa.get("textures/" + scale + "/icons/" + file)
            if hit:
                return encode(texture(hit).convert("RGBA"), "PNG")


@router.get("/art/icon/{key}")
def icon(key: str):
    try:
        data = icon_data(current(), key)
        if data:
            return Response(data, media_type="image/png")
    except (KeyError, ValueError, OSError, struct.error):
        pass
    return Response(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path fill="#a78a57" d="M16 1L29 16 16 31 3 16Z"/><path fill="#433525" d="M16 7L23 16 16 25 9 16Z"/></svg>',
        media_type="image/svg+xml",
    )


@router.get("/art/journal")
def journal_gallery():
    return [name for name in quest_scenes.FILES if quest_scenes.local(name)]


@router.get("/art/journal/{category}")
def journal_picture(category: str):
    path = quest_scenes.local(category)
    if not path:
        raise HTTPException(404)
    return FileResponse(path, media_type="image/" + path.suffix[1:])


@router.get("/art/category/{category}")
def category_pic(category: str):
    if category not in ART:
        raise HTTPException(404)
    n, i, ed = ART[category]
    path = book()
    if path:
        data = illustration(path, n, i)
        if data:
            return Response(data, media_type="image/jpeg")
    return icon(reference(current())["articles"].get(ed, {}).get("id", ""))


@router.get("/art/quest/{ed}")
def quest_pic(ed: str):
    meta = reference(current())["articles"].get(ed)
    if not meta:
        raise HTTPException(404)
    path = book()
    if path and meta["start"] and not meta["related"]:
        data = illustration(path, meta["start"], 5 if ed == "MQ02" else None)
        if data:
            return Response(data, media_type="image/jpeg")
    return category_pic(meta["category"])


SYMBOLS = {
    "Camp": "camp",
    "City": "city",
    "Cave": "cave",
    "Ayleid ruin": "elven_ruin",
    "Fort": "fort_ruin",
    "Mine": "mine",
    "Landmark": "mountain_peak",
    "Tavern": "tavern",
    "Settlement": "settlement",
    "Daedric shrine": "daedric_shrine",
    "Waypoint": "settlement",
}


@router.get("/art/symbol/{category}")
def symbol(category: str):
    try:
        rec = archive_index(game())[
            "textures/menus/map/world/world_map_icon_" + SYMBOLS[category] + ".dds"
        ]
        return Response(encode(texture(rec), "PNG"), media_type="image/png")
    except (KeyError, ValueError, OSError):
        return icon("")


# Only expose the selected interface decorations, never arbitrary archive paths.
SKIN = {
    "seal": "loading/loading_symbol",
    "paper": "genericbackground/center_background",
    "paperTile": "map/local/mappaper01",
    "hide": "shared/main_background",
    "topLeft": "genericbackground/top_left_corner",
    "topRight": "genericbackground/top_right_corner",
    "bottomLeft": "genericbackground/bottom_left_corner",
    "bottomRight": "genericbackground/bottom_right_corner",
    "coin": "inventory/inv_icon_small_value",
    "satchel": "inventory/inv_icon_tab_all",
    "armor": "inventory/inv_icon_tab_apparel",
    "arms": "inventory/inv_icon_tab_weapons",
    "potion": "inventory/inv_icon_tab_alchemy",
    "other": "inventory/inv_icon_tab_misc",
    "map": "map/map_icon_tab_world_map",
    "journal": "map/map_icon_tab_all_quests",
    "portrait": "stats/stat_icon_tab_char",
    "scroll": "icons/clutter/iconscroll1",
    "book": "icons/clutter/iconbook10",
    "quill": "icons/clutter/iconquill",
    "ink": "icons/clutter/iconinkwell",
    "gem": "icons/clutter/soulgems/azurasstar",
}


@functools.lru_cache(32)
def skin_image(name):
    path = "textures/menus/" + SKIN[name] + ".dds"
    return encode(texture(archive_index(game())[path]), "PNG")


@router.get("/art/skin/{name}")
def skin(name: str):
    try:
        return Response(skin_image(name), media_type="image/png")
    except (KeyError, OSError, ValueError):
        if name not in SKIN:
            raise HTTPException(404)
        if name in (
            "paper",
            "paperTile",
            "hide",
            "topLeft",
            "topRight",
            "bottomLeft",
            "bottomRight",
        ):
            return Response(
                '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>',
                media_type="image/svg+xml",
            )
        return icon("")


def scenes():
    if override := os.environ.get("ATLAS_SCENES"):
        return Path(override)
    local = root() / "assets" / "scenes"
    return local if local.is_dir() else PROJECT / "starter-media/scenes"


def scene_path(name):
    for folder in (scenes(), PROJECT / "starter-media/scenes"):
        path = folder / (name + ".jpg")
        if path.is_file() and not path.is_symlink() and path.resolve().parent == folder.resolve():
            return path
    return None


@router.get("/art/scenes")
def gallery():
    return sorted(name for name in SCENES if scene_path(name))


@router.get("/art/scenes/{name}")
def scene(name: str):
    if name not in SCENES:
        raise HTTPException(404)
    path = scene_path(name)
    if path is None:
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg")
