"""Read the PC Classic 1.2 TES4 save layout. See UESP Oblivion Mod:Save File Format,
especially NPC, Player Data, REFR and QUST. Never execute scripts or load plugins.
"""

import ctypes
import datetime
import hashlib
import os
from pathlib import Path
import re
import struct
from .steam import OFFICIAL
from .reading import SKILLS

LIMIT = 128 * 1024**2
RACES = {
    0x23FE9: "Argonian",
    0x224FD: "Nord",
    0x224FC: "Breton",
    0x223C8: "Wood Elf",
    0x223C7: "Khajiit",
    0x191C1: "Dark Elf",
    0x191C0: "Orc",
    0x19204: "High Elf",
    0xD43: "Redguard",
    0x907: "Imperial",
}
SIGNS = "Apprentice Lady Mage Thief Atronach Lord Lover Ritual Serpent Shadow Steed Tower Warrior".split()


def directories():
    docs = [Path.home() / "Documents"]
    if os.name == "nt":
        # CSIDL_PERSONAL follows OneDrive and other Windows folder redirections.
        buf = ctypes.create_unicode_buffer(260)
        if (
            ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0
            and buf.value
        ):
            docs.insert(0, Path(buf.value))
    return {d / "My Games" / "Oblivion" / "Saves" for d in docs}


class Reader:
    def __init__(self, data, offset=0):
        self.data = data
        self.pos = offset

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise ValueError("Short save")
        self.pos += n
        return self.data[self.pos - n : self.pos]

    def num(self, n=4):
        return int.from_bytes(self.take(n), "little")

    def text(self):
        return self.take(self.num(1)).rstrip(b"\0").decode("cp1252").strip()


def header(data):
    r = Reader(data)
    if r.take(14) != b"TES4SAVEGAME\x00\x7d":
        raise ValueError("Unsupported save")
    r.take(20)
    end = 38 + r.num()
    number = r.num()
    name = r.text()
    level = r.num(2)
    location = r.text()
    if not name or len(name) > 128 or not 1 <= level <= 9999 or not r.pos < end < LIMIT:
        raise ValueError("Invalid player")
    return dict(name=name, level=level, location=location, number=number), end


def saves():
    for directory in directories():
        for path in directory.glob("*.ess"):
            try:
                if (
                    path.is_symlink()
                    or not path.is_file()
                    or path.resolve().parent != directory.resolve()
                ):
                    continue
                stat = path.stat()
                if not 0 < stat.st_size <= LIMIT:
                    continue
                with path.open("rb") as f:
                    info, end = header(f.read(1024))
                if end >= stat.st_size:
                    continue
                key = hashlib.sha256(
                    os.fsencode(path)
                    + struct.pack("<QQ", stat.st_size, stat.st_mtime_ns)
                ).hexdigest()
                kind = {"autosave": "Autosave", "quicksave": "Quicksave"}.get(
                    path.stem.lower(), f"Save {info['number']}"
                )
                stamp = datetime.datetime.fromtimestamp(
                    stat.st_mtime, datetime.UTC
                ).isoformat()
                yield dict(**info, id=key, kind=kind, saved=stamp), path
            except (ValueError, OSError, OverflowError):
                continue


def vitals(flags, body, level):
    # NPC_ (7) stores current attributes, innate reserves and accumulated
    # level-up health. Current endurance alone can't reconstruct that history.
    if flags & 0x18 != 0x18 or (level > 1 and not flags & 4):
        raise ValueError("No base stats")
    r = Reader(body, 4 if flags & 1 else 0)
    strength, intellect, will, agility, _, endurance, _, _ = r.take(8)
    magic, fatigue, saved_level = struct.unpack_from("<HHxxH", r.take(16), 4)
    if saved_level != level:
        raise ValueError("Level mismatch")
    if flags & 64:
        r.take(5 * r.num(2))
    if flags & 32:
        r.take(4 * r.num(2))
    if flags & 256:
        r.take(4)
    health = r.num() if flags & 4 else 0
    if health > 1000000:
        raise ValueError("Invalid health")
    return dict(
        strength=strength,
        health=2 * endurance + health,
        magicka=2 * intellect + magic,
        stamina=strength + will + agility + endurance + fatigue,
    )


def magic_snapshot(flags, body, forms, mods):
    """Read base skills and known plugin spells from the player NPC change record.

    The optional name field has an uncertain layout for player records. Leave
    skills unknown in that case instead of guessing an offset.
    """
    try:
        r = Reader(body, 4 if flags & 1 else 0)
        attributes = r.take(8) if flags & 8 else None
        if flags & 16:
            r.take(16)
        if flags & 64:
            r.take(5 * r.num(2))
        spells = None
        if flags & 32:
            refs = [r.num() for _ in range(r.num(2))]
            spells = set()
            for ref in refs:
                form = forms[ref] if ref < len(forms) else ref if ref >> 24 == 255 else None
                if form is not None and form >> 24 < len(mods):
                    mod = mods[form >> 24]
                    if mod in {x.lower() for x in OFFICIAL}:
                        spells.add(f"classic:{mod}:{form & 0xFFFFFF:06X}")
        if flags & 256:
            r.take(4)
        if flags & 4:
            r.take(4)
        if flags & (1 << 28):
            r.take(5 * r.num(2))
        if flags & (1 << 7):
            return dict(skills=None, luck=None, spells=sorted(spells) if spells is not None else None)
        skills = dict(zip(SKILLS, r.take(21))) if flags & (1 << 9) else None
        return dict(skills=skills, luck=attributes[7] if attributes else None,
                    spells=sorted(spells) if spells is not None else None)
    except (ValueError, IndexError, struct.error):
        return None


def player_stats(actor, forms, name):
    # Locate the documented PC statistics block only when its paired
    # signatures are unambiguous. Never substitute zero for an unknown value.
    starts = [m.start() for m in re.finditer(rb"\xec\x42.{19}\x96\x42", actor, re.S)]
    gates = explored = None
    sign = race = ""

    def ref(pos):
        idx = Reader(actor, pos).num()
        return forms[idx] if idx < len(forms) else None

    if len(starts) == 1 and starts[0] + 309 <= len(actor):
        start = starts[0]
        stats = struct.unpack_from("<34I", actor, start + 51)
        if stats[11] <= 10000 and stats[5] <= 100000:
            gates, explored = stats[11], stats[5]
        birth = ref(start + 305)
        if birth and 0x1FD91 <= birth <= 0x1FD9D:
            sign = "The " + SIGNS[birth - 0x1FD91]
    raw = name.encode("cp1252") + b"\0"
    index = actor.rfind(bytes([len(raw)]) + raw)
    if index >= 21:
        race = RACES.get(ref(index - 21), "")
    return dict(gates=gates, explored=explored, race=race, sign=sign)


def quest(flags, body):
    r = Reader(body)
    status = r.num(1) if flags & 4 else 0
    stages = []
    for _ in range(r.num(1)):
        stage, done, num = r.take(3)
        r.take(5 * num)
        if done & 1:
            stages.append(stage)
    if stages:
        return dict(completed=bool(status & 2), stages=stages)


def marker(flags, body):
    # A rumour (01) reveals the icon. Discovery (03) enables fast travel.
    if not flags & 0x400 or flags & 0xA:
        return False
    offset = (28 if flags & 4 else 0) + (4 if flags & 1 else 0)
    return body[offset : offset + 4] == b"\x01\x00\x33\x03"


def parse(data):
    info, end = header(data)
    r = Reader(data, end)
    mods = [r.text().lower() for _ in range(r.num(1))]
    if (
        not mods
        or mods[0] != "oblivion.esm"
        or len(mods) != len(set(mods))
        or any(x.startswith("altaresp") for x in mods)
    ):
        raise ValueError("Unexpected masters")
    allowed = {x.lower() for x in OFFICIAL}
    ptr, count = r.num(), r.num()
    if ptr >= len(data) or count > min(2000000, ptr // 12):
        raise ValueError("Invalid change table")
    r.take(32)
    r.take(8 * r.num(2))
    for _ in range(4):
        r.take(r.num(2))
    r.take(4)
    created = r.num()
    for _ in range(created):
        r.take(4)
        r.take(12 + r.num())
    for _ in range(4):
        r.take(r.num(2))
    quests = {}
    markers = set()
    cells = set()
    chests = set()
    stats = actor = player_record = None
    for _ in range(count):
        form, kind, flags, version, size = struct.unpack("<IBIBH", r.take(12))
        body = r.take(size)
        if form == 7 and kind == 35:
            stats = vitals(flags, body, info["level"])
            player_record = (flags, body)
        elif form == 20 and kind == 50:
            actor = body
        idx = form >> 24
        if idx >= len(mods) or mods[idx] not in allowed:
            continue
        key = f"classic:{mods[idx]}:{form & 0xFFFFFF:06X}"
        if kind == 59 and flags & 0x10000000:
            entry = quest(flags, body)
            if entry:
                quests[key] = entry
        elif kind == 49 and marker(flags, body):
            markers.add(key)
        elif kind == 49 and flags & 0x08000000:
            chests.add(key)
        elif kind == 48:
            cells.add(key)
    r.take(r.num())
    if r.pos != ptr or not actor or stats is None:
        raise ValueError("Invalid save records")
    n = r.num()
    if n > 2000000:
        raise ValueError("Invalid form table")
    forms = struct.unpack(f"<{n}I", r.take(n * 4))
    r.take(4 * r.num())
    if r.pos != len(data):
        raise ValueError("Invalid world table")
    info.update(stats, **player_stats(actor, forms, info["name"]))
    info["magic"] = magic_snapshot(*player_record, forms, mods)
    from .skill_groups import read_class
    skills = info["magic"].get("skills") if info["magic"] else None
    if skills:
        binding = read_class(actor, forms, info["name"], hashlib.sha256(data).hexdigest(), skills)
        if binding:
            info["skillClass"] = binding
    return info, quests, markers, cells, chests
