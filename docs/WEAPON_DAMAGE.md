# Weapon damage on localhost

Weapon detail dialogs now show a Classic damage calculator. It uses the active character’s synced Strength and the skill that matches the weapon type. Blade weapons use Blade, blunt weapons use Blunt and bows use Marksman. Weapon health is omitted from the visible stats because the guide is presenting the full-condition weapon rating.

The calculator uses the full-condition Classic rating

`Base damage × (0.075 + Strength × 0.0005) × (1 + skill × 0.075)`

The item record's `Damage` value is the weapon's base damage, not the damage
shown for a particular character. For example, an Iron Dagger with base damage
5, Strength 50 and Blade 36 calculates to 1.85, which the game displays as 2.

The result is an estimate of the weapon rating before target armor, fatigue, enchantments, poisons, sneak attacks, power attacks or other combat effects. It explains the formula beside the result. The number is not presented as the final damage dealt to every target.

Steam sync now stores Strength in the character snapshot. Existing snapshots created before this field was added remain valid, but they show a prompt to sync again before calculating. The current sandbox profile is one of those older snapshots.

Weapon details link to People entries whose local almanac records `Weapons` in their buying category. The store name is shown when available. This is a buyer-category link, not a claim that every individual weapon is guaranteed stock at every hour or level.

The local Iron Dagger browser check verified that the calculator, missing-health display, and vendor links render together. The full Python suite passed 50 tests with 5 expected skips. TypeScript, Vite, frontend unit tests and the People browser checks passed. The full source audit rechecked the catalog, People and place evidence, all 1,166 personality profiles, 1,143 portraits and 545 Prima pages.
