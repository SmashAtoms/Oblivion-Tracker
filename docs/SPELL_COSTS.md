# Classic spells and casting costs

The Spells page lists regular spells with evidence of player access through a
spell seller, the starting spell flag, a spell tome or a reviewed quest reward.
A spell present in the selected character’s save also provides evidence. Other
records, including blessings, abilities and powers, remain accessible under
NPC and other magic. An unverified record may still be obtainable through a
quest or script. The game records alone do not establish every acquisition path.

Steam sync reads the player’s base skills, Luck and known plugin spell references
from the Classic save. Custom spells created inside a save and references from
unsupported plugins are not resolved. The import reads the save without editing
it. Existing profiles need to sync once to obtain the new fields.

The default calculation follows the [UESP Construction Set spell cost rules](https://cs.uesp.net/wiki/Category:Spell_Cost)
and [effective skill rules](https://cs.uesp.net/wiki/Effective_Skill_Level).
Each effect uses its own base cost, magnitude to the power of 1.28, duration,
area and range. Each effect is scaled by its school skill and Luck, rounded down
and given a minimum cost of one. Manually priced spells use their recorded cost
and the dominant school’s skill. The estimate uses saved base stats. Temporary
effects, modified game settings and scripts can change the value seen in game.

The recorded base cost can differ from the formula result. For example, the local
Classic record for Flare stores 9 while the default effect formula yields 11.15
before rounding. The detail view shows both when they differ. Compare the displayed
estimate with the game’s magic menu using the same save and active effects before
treating it as an exact in-game value.
