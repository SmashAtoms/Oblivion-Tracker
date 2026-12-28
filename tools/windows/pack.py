import hashlib
import json
from importlib import metadata
from pathlib import Path
import sys, zipfile, io, os, re
from PIL import Image

here = Path(__file__).resolve().parent
src = here.parents[1]
sys.path.insert(0, str(src))
sys.path.insert(0, str(src / "backend"))
if not __debug__:
    raise RuntimeError(
        "Run packaging without Python optimization so checks are enabled."
    )
assert (src / "backend/atlas/config.py").exists()
assert (
    sys.platform == "win32"
    and sys.maxsize > (1 << 32)
    and sys.version_info[:2] == (3, 12)
)
base = Path(sys.base_prefix)
frontend_build = Path(os.environ.get("ATLAS_RELEASE_DIST", src / "frontend/dist"))
out = src / "dist"
out.mkdir(exist_ok=True)
version = (src / "VERSION").read_text(encoding="ascii").strip()
assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?", version)
release = out / f"Oblivion-Atlas-v{version}-Windows-x64.zip"
desktop_exe = Path(os.environ.get("ATLAS_DESKTOP_EXE", src / ".local/desktop-publish/OblivionAtlas.exe"))
assert desktop_exe.is_file(), "Build the desktop shell before packaging."
root = "Oblivion Atlas/"
skip = {
    "site-packages",
    "__pycache__",
    "test",
    "tests",
    "tkinter",
    "ensurepip",
    "turtledemo",
    "idlelib",
    "lib2to3",
    "venv",
    "distutils",
}
lib = io.BytesIO()
with zipfile.ZipFile(lib, "w", compression=zipfile.ZIP_STORED) as libz:
    for p in (base / "Lib").rglob("*.py"):
        name = p.relative_to(base / "Lib")
        if not skip.intersection(name.parts):
            source = p.read_bytes()
            if name.as_posix() == "ssl.py" and b"codex-rejected-cas.pem" in source:
                # This Python build carries a certificate trust adjustment.
                # Preserve it when the stdlib is moved into a zip archive.
                original = b"os.path.join(os.path.dirname(__file__), 'codex-rejected-cas.pem')"
                relocated = b"os.path.join(os.path.dirname(sys.executable), 'codex-rejected-cas.pem')"
                assert source.count(original) == 1
                source = source.replace(original, relocated)
            libz.writestr(name.as_posix(), source)
seen = set()
with zipfile.ZipFile(
    release, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
) as z:

    def add(name, data, *, starter_image=False, public_asset=False):
        assert not Path(name).anchor and ".." not in Path(name).parts
        assert starter_image or not set(name.lower().split("/")).intersection(
            {
                "backups",
                "catalogs",
                "wallpapers",
                "scenes",
                "staging",
                "exports",
                ".git",
                "user",
            }
        )
        assert name.lower() not in seen, name
        seen.add(name.lower())
        if isinstance(data, Path):
            data = data.read_bytes()
        if isinstance(data, str):
            data = data.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf8")
        checked = data.lower()
        # This exact pydantic-core 2.50.5 wheel includes compiler references
        # to the same Cargo registry path used on GitHub's Windows runners.
        if name == "App/runtime/packages/pydantic_core/_pydantic_core.cp312-win_amd64.pyd":
            assert hashlib.sha256(data).hexdigest() == (
                "4e5d4f530f6b453112b1d27186c94710c275d19cf765c1f212d9285d032ed2a4"
            ), "Unexpected pydantic-core binary"
            checked = checked.replace(b"c:\\users\\runneradmin\\.cargo\\registry\\", b"")
        assert not any(
            bad in checked
            for bad in (
                str(Path.home()).lower().encode(),
                str(Path.home()).lower().replace("\\", "/").encode(),
            )
        ), name
        assert starter_image or public_asset or not name.lower().endswith(
            (
                ".sqlite",
                ".sqlite3",
                ".db",
                ".esp",
                ".bsa",
                ".esm",
                ".pdf",
                ".ess",
                ".sav",
                ".pyc",
                ".pyo",
                ".webp",
                ".jpg",
                ".jpeg",
                ".dds",
                ".png",
                ".env",
                ".csv",
                ".bak",
                ".jsonl",
            )
        ), name
        assert ".sqlite" not in name.lower() and not data.startswith(
            b"SQLite format 3"
        ), name
        z.writestr(root + name, data)

    for item in ("Read me.txt", "Start Atlas.cmd", "Get artwork.cmd", "Build guides.cmd"):
        add(item, (here / item).read_text(encoding="utf8").replace("{{VERSION}}", version))
    add("OblivionAtlas.exe", desktop_exe)
    add("App/VERSION", src / "VERSION")
    for notice in ("DOTNET_LICENSE.txt", "DOTNET_THIRD_PARTY_NOTICES.txt", "WEBVIEW2_LICENSE.txt"):
        add("App/docs/" + notice, src / "desktop/licenses" / notice)
    for pattern in (
        "backend/atlas/*.py",
        "backend/atlas/companion/*.py",
        "backend/atlas/companion/terms3.json",
        "backend/atlas/pair.html",
        "frontend/src/BuildingIndex.ts",
        "research/oate/discovery/__init__.py",
        "research/oate/discovery/process_reader.py",
        "research/oate/telemetry/__init__.py",
        "research/oate/telemetry/player_position.py",
        "backend/migrations/001.sql",
        "tools/build_people.py",
        "tools/build_personality.py",
        "tools/essential.py",
        "tools/people_stories.py",
        "tools/place_facts.py",
        "tools/story_checks.py",
        "tools/build_cities.py",
        "tools/build_quests.py",
        "tools/build_creatures.py",
        "tools/creature_records.py",
        "tools/creature_guide.py",
        "tools/creature_isles.py",
        "tools/creature_spells.py",
        "editorial/creature-media.json",
        "tools/quest_text.py",
        "tools/quest_notes.py",
        "editorial/quests/world.tsv",
        "tools/build_loot.py",
        "tools/community.py",
        "editorial/community-media.json",
        "editorial/place-media.json",
        "docs/PEOPLE.md",
        "editorial/classic.json",
        "editorial/policy.json",
        "editorial/illustrations.json",
        "editorial/shrines.json",
        "editorial/reading.tsv",
        "docs/GUIDE.md",
        "docs/THIRD_PARTY.md",
        "docs/SOURCES_AND_LICENSES.md",
        "docs/RC1_DOWNLOAD.md",
    ):
        sources = sorted(src.glob(pattern))
        assert sources, pattern
        for p in sources:
            assert not p.is_symlink() and p.resolve().is_relative_to(src)
            add("App/" + p.relative_to(src).as_posix(), p)
    add("App/companion-enabled", "")
    for pattern in (
        "index.html",
        "startup.js",
        "map-profiler.js",
        "assets/index-*.js",
        "assets/index-*.css",
        "assets/Companion-*.js",
        "assets/Companion-*.css",
        "assets/rooms-*.json",
        "assets/*.woff*",
    ):
        files = sorted(frontend_build.glob(pattern))
        assert files, pattern
        if pattern == "assets/rooms-*.json":
            match = re.search(r'"file":"([0-9a-f]{64})"',
                              (src / "frontend/src/BuildingIndex.ts").read_text(encoding="utf8"))
            assert match and len(files) == 1, "Expected one checked room index"
            assert files[0].name == f"rooms-{match.group(1)}.json"
            assert hashlib.sha256(files[0].read_bytes()).hexdigest() == match.group(1)
        for path in files:
            add("App/frontend/dist/" + path.relative_to(frontend_build).as_posix(), path)
    # These generated, checksum-addressed guide bundles are required by the
    # People, quest, creature, loot, and city detail pages.  They are public
    # release assets (not user journals or game saves), but Vite does not fold
    # them into the hashed assets directory.  Keep the allowlist explicit so
    # private/generated data cannot enter a Windows package accidentally.
    for directory in (
        "atlas-almanac",
        "atlas-creatures",
        "atlas-loot",
        "atlas-people",
        "atlas-personality",
        "atlas-quests",
    ):
        files = sorted((frontend_build / directory).rglob("*"))
        assert files, directory
        for path in files:
            if path.is_file():
                add(
                    "App/frontend/dist/" + path.relative_to(frontend_build).as_posix(),
                    path,
                    public_asset=True,
                )
    # Location banners read this index before selecting a photo. A package
    # without the index silently renders the fallback art for every location.
    location_art = frontend_build / "location-art"
    index_path = location_art / "index.json"
    assert index_path.is_file() and not index_path.is_symlink(), "Build location art before packaging."
    photo_index = json.loads(index_path.read_text(encoding="utf8"))
    photos = {
        entry["image"]["sha256"] + ".jpg"
        for entry in photo_index["entries"].values()
        if entry.get("image")
    }
    assert len(photos) == photo_index["counts"]["images"]
    assert photos == {path.name for path in location_art.glob("*.jpg")}
    add("App/frontend/dist/location-art/index.json", index_path, public_asset=True)
    for filename in sorted(photos):
        path = location_art / filename
        assert not path.is_symlink()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == path.stem
        add("App/frontend/dist/location-art/" + filename, path, public_asset=True)
    if artwork := os.environ.get("ATLAS_RELEASE_MEDIA"):
        media = Path(artwork).resolve()
        from tools.windows.release_media import artwork_paths
        for path in artwork_paths(media):
            assert not path.is_symlink() and path.resolve().is_relative_to(media)
            with Image.open(path) as image:
                image.verify()
            add("App/starter-media/" + path.relative_to(media).as_posix(), path, starter_image=True)
        records = []
        from atlas import quest_scenes, scenery
        for path in artwork_paths(media):
            relative = path.relative_to(media).as_posix()
            records.append({"file": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        add("App/docs/ARTWORK_MANIFEST.json", __import__('json').dumps({
            "files": records,
            "portraits_and_cities": "https://archive.org/details/wiki-enuespnet_w",
            "isles": "https://archive.org/details/wiki-uespnet_w",
            "quest_sources": {name: quest_scenes.links(name)[0] for name in quest_scenes.FILES},
            "scene_sources": {str(app): "https://store.steampowered.com/app/" + str(app) for app in scenery.GALLERIES},
            "rights": "Artwork remains the property of its respective owners; see SOURCES_AND_LICENSES.md."
        }, indent=2))
    else:
        # The guide indexes do not contain the category photographs. Include
        # their existing local originals even in a build without full media.
        from backend.atlas import quest_scenes
        journal = Path(os.environ.get("ATLAS_RELEASE_JOURNAL", src / ".local/release-journal"))
        for category, filename in quest_scenes.FILES.items():
            matches = [
                (journal / Path(filename).stem).with_suffix(ext)
                for ext in (".webp", ".png")
                if (journal / Path(filename).stem).with_suffix(ext).is_file()
            ]
            assert len(matches) == 1, f"Stage category artwork with ATLAS_RELEASE_JOURNAL: {category}"
            path = matches[0]
            assert not path.is_symlink()
            quest_scenes.inspect(path.read_bytes(), category)
            add("App/starter-media/scenes/journal/" + path.name, path, starter_image=True)
    for helper in (
        "Allow Atlas on private network.cmd",
        "Remove Atlas firewall rule.cmd",
    ):
        add(helper, (src / helper).read_text(encoding="utf8"))
    rt = "App/runtime/"
    for f in (
        "python.exe",
        "python3.dll",
        "python312.dll",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "LICENSE.txt",
    ):
        add(rt + f, base / f)
    add(rt + "python312.zip", lib.getvalue())
    if (base / "Lib/codex-rejected-cas.pem").is_file():
        add(rt + "codex-rejected-cas.pem", base / "Lib/codex-rejected-cas.pem")
    add(rt + "python312._pth", "python312.zip\nDLLs\n.\npackages\n..\\backend\n..\n")
    for p in (base / "DLLs").iterdir():
        if p.suffix.lower() not in (".pyd", ".dll") or p.name.startswith(
            ("_test", "_tkinter", "_ctypes_test", "tk86", "tcl86")
        ):
            continue
        add(rt + "DLLs/" + p.name, p)
    packages = "annotated-doc annotated-types anyio click colorama fastapi h11 idna pillow pydantic pydantic_core pypdfium2 starlette typing-inspection typing_extensions uvicorn vdf zstandard".split()
    versions = []
    for name in packages:
        dist = metadata.distribution(name)
        versions.append(f"{name}=={dist.version}")
        for file in dist.files:
            if (
                file.is_absolute()
                or ".." in file.parts
                or "__pycache__" in file.parts
                or file.suffix in (".pyc", ".pyo")
                or file.name in ("direct_url.json", "RECORD", "INSTALLER", "REQUESTED")
            ):
                continue
            p = Path(dist.locate_file(file))
            if p.is_file():
                add(rt + "packages/" + file.as_posix(), p)
    add(
        rt + "components.txt",
        f"CPython {sys.version.split()[0]} (Windows AMD64)\n"
        + "\n".join(versions)
        + "\n",
    )
print("Built", release.name, len(seen), release.stat().st_size, "bytes")
with zipfile.ZipFile(release) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(seen)
digest = hashlib.sha256(release.read_bytes()).hexdigest()
release.with_suffix(".zip.sha256").write_text(
    f"{digest}  {release.name}\n", encoding="ascii"
)
print("SHA256", digest)
