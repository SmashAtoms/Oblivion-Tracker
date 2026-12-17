"""Select representative Shivering Isles encounters for the creature guide.

Keep one actor per named rank. Where Mania and Dementia share a name, pair
the reference actor with the matching region's family portrait. Summons with
their own stats are linked separately via the spell records.
"""

# Values transcribed from each UESP Shivering:<species> table. A row contains
# the base form ID, first player level, fixed HP and optional photo suffix.
# None for HP means scaling or no independent numerical match.
_RANKS = {
    "Baliwog": [
        ("011B6A", 1, None, "Young Baliwog"),
        ("011B6B", 10, 130),
        ("03BAA1", 20, 180),
    ],
    "Elytra": [
        ("011B5B", 1, 24, "Elytra (Mania)"),
        ("011B70", 6, 120, "Elytra (Dementia)"),
        ("011B5D", 11, 210, "Elytra (Mania)"),
        ("011B72", 16, 275, "Elytra (Dementia)"),
        ("011B5F", 21, None, "Elytra (Mania)"),
    ],
    "Gnarl": [
        ("012002", 1, None, "Gnarl (Mania)"),
        ("01200D", 8, 90, "Gnarl (Dementia)"),
        ("012004", 13, 250, "Gnarl (Mania)"),
        ("01200F", 18, 300, "Gnarl (Dementia)"),
        ("012006", 23, None, "Gnarl (Mania)"),
    ],
    "Grummite": [
        ("011B65", 1, None, "Grummite (Mania)"),
        ("011B66", 8, 125, "Grummite (Mania)"),
        ("011B67", 13, 200, "Grummite (Mania)"),
        ("011B68", 18, 325, "Grummite (Mania)"),
        ("011B69", 23, None, "Grummite (Mania)"),
        ("055FB3", 1, None, "Grummite (Dementia)"),
        # The Magus Beater has conflicting appearance levels on the
        # Shivering:Creatures overview (8) and Shivering:Grummite (1).
        ("055FB4", None, 160, "Grummite (Dementia)"),
        ("055FB5", 13, 220, "Grummite (Dementia)"),
        ("055FB6", 18, 270, "Grummite (Dementia)"),
        ("055FB7", 23, None, "Grummite (Dementia)"),
        ("0696BA", 1, None, "Grummite (Dementia)"),
        ("0696B4", None, None, "Grummite (Dementia)"),
        ("0696B1", 13, 220, "Grummite (Dementia)"),
        ("0696A8", None, None, "Grummite (Dementia)"),
        ("0696A5", 23, None, "Grummite (Dementia)"),
    ],
    "Scalon": [
        ("011B79", 9, 125, "Scalon-Mania"),
        ("011B7F", 14, 175, "Scalon-Dementia"),
        ("011B7B", 19, 320, "Scalon-Mania"),
    ],
    "Hunger": [
        ("06D610", 1, 40, "Ravenous Hunger"),
        ("06D60B", 6, 100, "Ravenous Hunger"),
        ("012016", 11, 200, "Ravenous Hunger"),
        ("012017", 16, 360, "Ravenous Hunger"),
        ("012018", 21, 400, "Ravenous Hunger"),
    ],
    "Flesh Atronach": [
        ("011B60", 1, None, "Flesh Atronach 11b60"),
        ("011B61", 8, 80, "Flesh Atronach 11b61-3"),
        ("011B62", 13, 125, "Flesh Atronach 11b61-3"),
        ("011B63", 18, 180, "Flesh Atronach 11b61-3"),
        ("011B64", 23, None, "Flesh Atronach 11b64"),
    ],
    "Shambles": [
        ("012011", 9, 150, "Shambles 12011"),
        ("012008", 14, 300, "Shambles 12008"),
        ("03BAA0", 18, None, "Shambles 3baa0"),
        ("012009", 20, None, "Shambles 12009"),
    ],
    "Skinned Hound": [("03B818", 4, None), ("07929A", 12, 225)],
    "Dark Seducer": [("0459A9", None, None)],
    "Golden Saint": [("0459A8", None, None)],
    # For unique encounters with leveled versions, select the first tier.
    "Gatekeeper": [("0435A4", 1, 80)],
    "Jyggalag": [("0825BF", 1, None)],
    "Bregor the Cremator": [("080D25", 1, 20)],
    "Uncle Leo": [("09661A", None, 80)],
    "Ushnar's Dog": [("071FC5", None, 75)],
    "Ushnar's Skinned Hound": [("072DA4", None, None)],
}

_FAMILIES = {
    "Bregor the Cremator": "Skeleton",
    "Uncle Leo": "Zombie",
    "Ushnar's Dog": "Dog",
    "Ushnar's Skinned Hound": "Skinned Hound",
}


def isles(x, wiki, media):
    """Join local actors to the UESP article and the corresponding local art."""
    rows = []
    for subject, ranks in _RANKS.items():
        title = "Shivering:" + subject
        for form, encounter, health, *portrait in ranks:
            actor = x["creatures"].get("classic:oblivion.esm:" + form)
            if not actor:
                continue
            if subject in ("Dark Seducer", "Golden Saint"):
                photo = f"SI-npc-{subject} Summon.jpg"
            else:
                photo = f"SI-creature-{portrait[0] if portrait else subject}.jpg"
            if photo not in media:
                raise ValueError(f"Missing Shivering Isles portrait: {photo}")

            # Shaman Beater and Painbringer have conflicting form IDs in
            # UESP. Never transfer fixed stats between different records.
            if "00" + form not in wiki[title][1].upper():
                encounter = health = None
            rows.append(
                {
                    "name": actor["name"],
                    "family": _FAMILIES.get(subject, subject),
                    "actor": actor,
                    "photo": photo,
                    "title": title,
                    "encounter": encounter,
                    "wikiHealth": health,
                }
            )
    return rows
