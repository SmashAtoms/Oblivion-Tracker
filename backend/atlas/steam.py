"""Discovery never writes under Steam. Selected order is an independent profile."""

from .config import *
import vdf, struct

OFFICIAL = "Oblivion.esm DLCHorseArmor.esp DLCMehrunesRazor.esp Knights.esp DLCShiveringIsles.esp DLCVileLair.esp DLCFrostcrag.esp DLCBattlehornCastle.esp DLCSpellTomes.esp DLCThievesDen.esp DLCOrrery.esp".split()
EDITIONS = {
    "classic": ("22330", "Data"),
    "remastered": ("2623190", "OblivionRemastered/Content/Dev/ObvData/Data"),
}
VERSION = "classic-1.1"


def steam_roots():
    if sys.platform == "win32":
        import winreg

        for h, k, v in [
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\WOW6432Node\Valve\Steam",
                "InstallPath",
            ),
        ]:
            try:
                with winreg.OpenKey(h, k) as key:
                    yield Path(winreg.QueryValueEx(key, v)[0])
            except OSError:
                pass
        yield Path(os.getenv("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"
    else:
        for s in (
            ".steam/steam",
            ".local/share/Steam",
            ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        ):
            yield Path.home() / s


def readvdf(p):
    with p.open(encoding="utf-8-sig") as f:
        return vdf.load(f)


def discover(roots=None):
    libs = set()
    for base in roots if roots is not None else steam_roots():
        libs.add(base.resolve())
        f = base / "steamapps/libraryfolders.vdf"
        if not f.is_file():
            continue
        for key, item in next(iter(readvdf(f).values())).items():
            if key.isdecimal():
                path = item.get("path") if isinstance(item, dict) else item
                if path and Path(path).is_absolute():
                    libs.add(Path(path).resolve())
    for base in sorted(libs):
        for edition, (appid, rel) in EDITIONS.items():
            acf = base / "steamapps" / f"appmanifest_{appid}.acf"
            if not acf.is_file():
                continue
            a = readvdf(acf)["AppState"]
            common = (base / "steamapps/common").resolve()
            d = (common / a["installdir"] / rel).resolve()
            if (
                a["appid"] == appid
                and d.is_relative_to(common)
                and (d / "Oblivion.esm").is_file()
            ):
                yield edition, d, a.get("buildid")


def subrecords(buf):
    pos = 0
    while pos < len(buf):
        if pos + 6 > len(buf):
            raise ValueError("Truncated subrecord")
        key, size = struct.unpack_from("<4sH", buf, pos)
        pos += 6
        if key == b"XXXX":
            if size != 4 or pos + 10 > len(buf):
                raise ValueError("Invalid extended size")
            size, key = struct.unpack_from("<I4s", buf, pos)
            pos += 10
        if pos + size > len(buf):
            raise ValueError("Subrecord overflow")
        yield key, buf[pos : pos + size]
        pos += size


def header(p):
    with p.open("rb") as f:
        h = f.read(20)
        if len(h) != 20 or h[:4] != b"TES4":
            raise ValueError("Bad plugin header")
        size = struct.unpack_from("<I", h, 4)[0]
        if size > 16777216:
            raise ValueError("Large header")
        buf = f.read(size)
        if len(buf) != size:
            raise ValueError("Truncated plugin")
    fields = list(subrecords(buf))
    version, count = struct.unpack_from("<fI", dict(fields)[b"HEDR"])
    if round(version, 2) not in (0.8, 1.0):
        raise ValueError("Unsupported classic header")
    return (
        [data.rstrip(b"\0").decode("cp1252") for key, data in fields if key == b"MAST"],
        count,
        round(version, 2),
    )


def safe(d, name):
    f = (d / name).resolve(strict=True)
    if f.parent != d.resolve() or f.name.casefold() != name.casefold():
        raise ValueError("Unsafe plugin path")
    return f


def scan(edition, d, build=None, base_only=False):
    d = d.resolve()
    files = {
        p.name.lower(): p
        for p in d.iterdir()
        if p.suffix.lower() in (".esp", ".esm", ".bsa") and p.is_file()
    }
    if "oblivion.esm" not in files:
        raise ValueError("Missing Oblivion.esm")
    profile = OFFICIAL + (
        [] if edition == "classic" else ["AltarESPMain.esp", "AltarDeluxe.esp"]
    )
    known = [name.lower() for name in profile]
    active = Path(os.getenv("LOCALAPPDATA", "")) / "Oblivion/Plugins.txt"
    enabled = []
    if active.exists() and edition == "classic" and sys.platform == "win32":
        enabled = [
            s.strip().lower()
            for s in active.read_text(
                encoding="utf-8-sig", errors="replace"
            ).splitlines()
            if s and not s.startswith("#")
        ]
    warnings = [
        "Synthetic official order. It does not change or reproduce the game's load order."
    ]
    if len(enabled) != len(set(enabled)):
        warnings.append(
            "Duplicate in Plugins.txt: "
            + ", ".join(sorted(k for k in set(enabled) if enabled.count(k) > 1))
        )
    entries = []
    order = []
    archives = []
    stamp = now()
    times = set()
    for name in dict.fromkeys(known + sorted(files)):
        if name not in files:
            continue
        p = safe(d, files[name].name)
        stat = p.stat()
        if name.endswith(".bsa"):
            archives.append(dict(name=p.name, bytes=stat.st_size))
            continue
        selected = name in known and (not base_only or name == "oblivion.esm")
        masters = []
        hedr = None
        version = None
        if selected and edition == "classic":
            masters, hedr, version = header(p)
            if any(m.lower() not in order for m in masters):
                raise ValueError("Missing or misordered master for " + p.name)
        if stat.st_mtime_ns in times:
            warnings.append("Plugin timestamps tie. Game order unresolved.")
        times.add(stat.st_mtime_ns)
        entries.append(
            dict(
                name=p.name,
                path="Data/" + p.name,
                bytes=stat.st_size,
                sha256=sha(p),
                masters=masters,
                edition=edition,
                classification="official filename" if name in known else "unknown",
                selected=selected,
                enabled=(name in enabled or name == "oblivion.esm")
                if enabled
                else None,
                order=len(order) if selected else None,
                header_count=hedr,
                format=version,
                parser=VERSION if edition == "classic" else None,
                scanned_at=stamp,
                build=build,
            )
        )
        if selected:
            order.append(name)
    return dict(
        edition=edition,
        build=build,
        profile="base" if base_only else "official",
        files=entries,
        archives=archives,
        load_order=order,
        warnings=warnings,
    )


def locate(edition="classic", directory=None):
    if directory:
        return Path(directory).resolve(), None
    selection = root() / "classic-data-path"
    if edition == "classic" and selection.is_file():
        return classic_directory(selection.read_text(encoding="utf8")), None
    matches = [(d, b) for e, d, b in discover() if e == edition]
    if len(matches) != 1:
        raise ValueError("Select one installed Data directory with --data-dir.")
    return matches[0]


def classic_directory(directory):
    if not directory.strip():
        raise ValueError("Enter the folder where Classic Oblivion is installed.")
    path = Path(directory).expanduser().resolve()
    if (path / "Data").is_dir():
        path = path / "Data"
    if not (path / "Oblivion.esm").is_file() or not (path.parent / "Oblivion.exe").is_file():
        raise ValueError("Select the Classic Oblivion installation folder or its Data folder.")
    return path


def check_sources(d, m):
    for p in m["files"]:
        if p["selected"] and sha(safe(d, p["name"])) != p["sha256"]:
            raise ValueError("Plugin changed during import")
