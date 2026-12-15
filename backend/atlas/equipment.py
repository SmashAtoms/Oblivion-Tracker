"""Local EditorIDs in the Prima GOTY pages 57–59 equipment sections.
Read actual item values from the installed catalog. Levels are general availability
guidance for ordinary materials, not quest requirements or guaranteed drops.
"""


def equipment():
    rows = {}

    def add(editor, chapter, material, level, page):
        rows[editor.casefold()] = dict(
            section=chapter,
            material=material,
            available=level,
            page=page,
            position=len(rows),
        )

    for kind, grades in [
        ("Light armor", "Fur Leather Chainmail Mithril Elven Glass"),
        ("Heavy armor", "Iron Steel Dwarven Orcish Ebony Daedric"),
    ]:
        for grade, level in zip(grades.split(), [1, 3, 6, 10, 15, 20]):
            for slot in "Helmet Gauntlets Boots Greaves Cuirass Shield".split():
                add(grade + slot, kind, grade, level, 57)
    for kind, parts in [
        ("Blade", "Dagger Shortsword Longsword Claymore"),
        ("Blunt", "WarAxe Mace BattleAxe Warhammer"),
        ("Bows", "Bow"),
        ("Arrows", "Arrow"),
    ]:
        for idx, (grade, level) in enumerate(
            zip(
                "Iron Steel Silver Dwarven Elven Glass Ebony Daedric".split(),
                [1, 2, 4, 6, 9, 12, 16, 20],
            ),
            1,
        ):
            if kind == "Arrows":
                add("Arrow" + str(idx) + grade, kind, grade, level, 59)
                continue
            if kind == "Blade" and idx == 3:
                for suffix in ("", "Fine", "2H"):
                    add("WeapAkaviriLongSword" + suffix, kind, "Akaviri", None, 58)
            for part in parts.split():
                page = (
                    59
                    if kind == "Bows"
                    or (
                        kind == "Blunt"
                        and (idx > 3 or idx == 3 and part == "Warhammer")
                    )
                    else 58
                )
                for finish in ("", "Fine") if idx <= 2 else ("",):
                    add("Weap" + grade + part + finish, kind, grade, level, page)
    return rows


EQUIPMENT = equipment()
