# Coverage and extension guide

## Classic mechanics

| Request | Scope and local evidence |
| --- | --- |
| Leveling and governed bonuses | Local UESP Leveling 3159726 and Efficient Leveling 3225123. Gain ten major points to lock the interval. Sleep takes the level. Skill ranks alone cannot establish gains. |
| Conjuration | “Conjuration with 25 XP left” gives 5 valid casts. Round remaining XP divided by 6 up. Conjuration 3127180. Remaining progress must be supplied. |
| Paid training | Five per level. Standard caps from Trainers 3247024. DLC exceptions, prior unlocks, skill boosts and actual availability require checking. City estimates use the median of paired exterior entrance coordinates in the same world. |
| Armor | “Calculate armor base 10 skill 70 condition 90”. Single piece at supplied condition percentage. Armor 3228404. |
| Weapon | “Calculate weapon base 5 strength 50 skill 36”. Full condition estimate per [Atlas weapon damage](../WEAPON_DAMAGE.md). |
| Attributes | “Calculate health endurance 59”, “Calculate magicka intelligence 50 race bonus 0 sign bonus 50”, “Calculate fatigue endurance 50 strength 60 agility 40 willpower 30”. Health per level, base Magicka and maximum Fatigue, using named whole inputs 0–100. Endurance 3127124 and Magicka 3240472. |
| Shrines | Exact quest IDs joined to guide level requirements and journal level. Other conditions remain open. |
| Unsupported | Remastered, composite spell effectiveness, Fatigue combat multipliers, exact final damage, leveled reward planning, NPC death consequences, alchemy and enchanting. |

## Four extension paths

1. **Knowledge**. Start from [demo.json](demo.json). A pack is one UTF-8 JSON file under 128 KB with the v1 manifest and up to 100 plain-text sections. No executable files, archives or external paths. Give each section a distinct ID and add its title to cases. To refresh the hash use atlas.config.digest on the decoded object excluding hash. Validate with the commands below. Choose the file under Companion settings → Local knowledge. Check the pack ID, count and replacement status. Install, then Rebuild index or let the next lookup refresh it. Turn off Hints only, confirm, and search “Demo field notes”. Treat the excerpt as unreviewed. Roll back restores one previous version or removes a first install. The index refreshes within a SQLite transaction. Failed rebuilds preserve the prior table and suppress stale results.
2. **Provider**. See backend/atlas/companion/trainers.py. Add an explicit matcher and handler accepting Session and Result, declare Provider ID, dependencies and limits, and insert it in engine.py before records. Resolve facts from read services. Cite the record before emitting facts. Only Action-validated hash links can navigate. Deactivate by omitting the provider from registration. The DEMO parity test exercises this path. Provider time budgets currently discard late results after return, without preempting synchronous work.
3. **Presentation**. Add a static local asset and entry in themes.ts, accessible name, greeting, accent and short aside. Extend the server’s Preferences.theme allowlist in contracts.py. The same image supplies the launcher. Run the theme, shortcut, serious mode, profile and map checks. Never branch calculations on personality.
4. **Model**. Follow [the offline guide](MODELS.md). Add a new worker or compatible reviewed model profile. Keep the typed ID validator and run the same evaluation set. History and knowledge are independent of model weights.

```powershell
$env:ATLAS_TEST_MODE = '1'
$env:ATLAS_DATA = Join-Path $env:LOCALAPPDATA 'OblivionAtlasSandbox'
$env:PYTHONPATH = (Resolve-Path backend).Path
../../.venv/Scripts/python.exe -m atlas.companion.packs docs/companion/demo.json
```

Before registering an extension, check edition and source freshness, missing values, spoiler boundaries, invalid input, character switching, offline behavior, disabled behavior, rollback and map focus. Record failures alongside passes in docs/gates.json.
