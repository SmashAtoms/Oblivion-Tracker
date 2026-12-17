# Local guide and map

## Looking up people

Open [People](http://127.0.0.1:8765/#people) from the left sidebar, or press **Ctrl+K** to look up a name from another page. Try [Agata](http://127.0.0.1:8765/#people/Agata). Select the quest, open the guide page, or follow **Sells spells**. [People and interior loot](PEOPLE.md) explains the source comparisons, checksum fields and reference-only entries.

Every person opens on a full page. The **People** link takes you back to the A–Z directory with your last search, filters and page. Use browser Back to return to the entry you came from. Try [Mankar Camoran](http://127.0.0.1:8765/#people/Mankar_Camoran) to see the quest pictures, family links and expandable story. Open **Items & magic** for recorded gear and spell effects. **My notes** is available on tracked characters.

## Exploring cities

Choose [Cities](http://127.0.0.1:8765/#cities) from the left sidebar. You can search across the cities for a person, business or quest. [Anvil](http://127.0.0.1:8765/#cities/Anvil) is a good place to start.

- **Places** groups shops, inns, homes and other buildings. Select a number beside a name to highlight its entry in the local map key. Select a resident to open their profile.
- **People** lets you search by name or service. Some characters can be listed in several places as the story progresses.
- **Quests** separates starts from other appearances. Each quest shows the journal category scene and name. Game entries also show the quest icon. Two untracked activities open directly on UESP.
- **Local map** has zoom controls and a full-size link. Choose a district for the Imperial City or New Sheoth. Kvatch has an overview only. Some map numbers are gates or other landmarks without a matching directory entry.

## Finding a quest

Open the [quest journal](http://127.0.0.1:8765/#quests) and search by title, quest ID, giver, location, reward or text in the walkthrough and tips. Press Enter to open the first result or Escape to clear the search. Ctrl+K also accepts an EditorID.

City totals count trackable quests **starting in the city**, across all questlines. [Anvil](http://127.0.0.1:8765/#quests/Anvil) has 11 starts and six related quests. The city guide also includes Illegal Cargo, an activity without a Classic journal ID. Finishing a Fighters Guild job adds one completion to both applicable views and one to the overall journal. Open a Fighters Guild or Mages Guild branch to find its members, services, city map and local quests.

On [Weynon Priory](http://127.0.0.1:8765/#quest/MQ04), choose **Details** beside any quick step for its longer reading. Use the step number there to jump back. A **Stage** button reveals one journal entry without checking it. **See stage** marks a suggested link based on shared terminology. These pointers can repeat. Branches and conditional outcomes do not all have to occur. Mark the stages you reached in your own game. **Good to know** covers optional objectives, timing and loot. **My notes** stays private to your character. **Previous in guide** and **Next in guide** follow reading order. Follow **Leads to** for the quest’s possible continuations instead.

### Rebuilding and checking the quest links

**Build guides.cmd** regenerates the local quest supplement after the people and city indexes. If it is absent, Atlas can still display the original short routes. The February 2025 [UESP archive](https://archive.org/details/wiki-en.uesp.net_w-20250225) supplies the ordered lists and longer readings. Walkthrough material is adapted from UESPWiki contributors under [CC BY-SA 2.5](https://creativecommons.org/licenses/by-sa/2.5/). Each entry links to the archived revision. The rendered Prima pages still come from your local PDF.

Download [the JSON](http://127.0.0.1:8765/atlas-quests/index.json) and [the SHA-256 digest](http://127.0.0.1:8765/atlas-quests/sha256.txt) from the journal. The file includes editorial notes and reference links. It contains no character saves, personal notes or progress. To check a downloaded file in PowerShell, compare the output of `Get-FileHash -Algorithm SHA256 .\Atlas-Quest-Links.json` with the digest.

The keys in `quests` are Classic editor IDs. Each entry contains the archived article revision and section hashes, ordered steps, detail and stage pointers, journal text comparison counts, local PDF page hashes and shared terms, and a name-to-target link index. `cities` and `halls` link back to the same IDs. A quest checksum covers the complete entry except its own checksum, using sorted compact UTF-8 JSON. A source checksum detects changes. Shared words on a Prima page do not confirm every detail. The comparison intentionally preserves conflicting reports and unmatched stages.

For future edits, update `editorial/reading.tsv` for page ranges, `editorial/quests/world.tsv` for the main story, and `tools/quest_notes.py` for exceptions, chapter references and stage pointers. Regenerate the file, then compare the changed quest's `checksum`, `quickHash`, `linkHash` and `stageHash`. The builder refuses invalid chapter and stage pointers. A shared UESP article can have a separate Atlas checklist for a short journal or an optional objective.

## Reading locally

Keep **The Elder Scrolls IV Oblivion Game of the Year Prima Official Guide.pdf** in Downloads. If you move it, set `ATLAS_GUIDE` to the new file before starting Atlas. The app checks the supplied edition’s SHA-256 to avoid pointing at unrelated pages. It renders requested pages on demand and keeps a bounded memory cache. Without that edition the journal keeps its steps, stages and game icons. Optional UESP links require internet.

## The item guide

Armor and Weapons open on 173 equipment rows matched by EditorID to Prima GOTY pages 57–59. Light and heavy armor each have 36 rows. Blade has 43, Blunt 40, Bows 10 and Arrows 8. The rows use installed base stats. The printed book and skill-adjusted prices or ratings in play can differ. The chainmail shield record is labeled Light Iron Shield in the installed game.

- Pick a material or the level by which ordinary equipment typically becomes available. These filters follow the book’s general availability tables. Some unique entries have no level. Page references open the user’s own PDF.
- Choose All armor or All weapons to see additional items. Use Alchemy for ingredients, potions and apparatus. Books has its own tab. All items provides category selection and optional filters for enchanted, leveled or favorite entries. A search from a chapter switches to the full catalog. Identically named items on the same page have their FormIDs shown.
- Select two or three entries to compare their base stats. Click a selected name in the comparison bar to remove it. The selection lasts until you leave the guide. A leveled comparison uses the first tier. In item details the initial tier is the highest threshold at or below your character’s level, falling back to the first. Select a tier for its exact stats and effects. Some scripts can only be represented by an internal name.
- Item details retain favorites and notes. No acquisition or quantity input is displayed. Historical data remains available to the backup system. The Settings audit still lists catalog provenance.

## Artwork

The journal opens with Cloud Ruler Temple and six questlines below it. Open a card to see its quest list. Each of the 23 categories uses a different [Elder Scrolls Wiki screenshot](SOURCES_AND_LICENSES.md#quest-category-screenshots). The private cache lives in `assets/scenes/journal`. If a screenshot is missing, the name, counter and progress bar still work. Run **Get artwork.cmd** from the Windows download to fetch missing images. Articles still draw their page illustrations from the guide.

Use the small settings control on the overview image to open Appearance. Choose any of the nine locally cached scenes, upload a personal image or use the original etching. The selection is saved in this browser. Classic menu textures supply the paper, corner ornaments, logo and icons. The Steam scenes live in `assets/scenes` under the app data directory, alongside a private origin manifest. No game data files are changed.

## Overlay alignment

The map uses Leaflet CRS.Simple with north up, 4,096 game units per cell. It reads selected texture records from installed classic archives. For a manually located installation, set `ATLAS_GAME_DATA` to the classic Data directory before launch. The location list and coordinate markers remain usable without a texture.

- Cyrodiil uses the 2,048 by 1,673 painted area of the square world texture. The west and east bounds are −59 and +59 cells, starting at +48 north. The map record spans 105 cells across 1,830 vertical pixels. The image extends south to 48 − 1,673 × 105 / 1,830.
- Approximate visual checks on an 830-pixel-wide preview place the Imperial Palace, Bruma Castle, Cheydinhal Castle, Castle Anvil and Leyawiin’s west gate within about 7 pixels of their illustrated city symbols. A painted map can shift a few pixels from the coordinate marker. The game coordinates determine the pin.
- Shivering Isles uses the 1,024-square expansion texture with cell bounds −32 to +32 west to east and +34 to −29 north to south. The Fringe shares that view and zooms to its four separate markers. Alignment there was checked visually.
- There are 371 tracked points. The 19 additional navigation pins come from named game references, including eight city anchors. City links point to a specific gate or palace. These blue reference pins carry no progress. Discovery and clearing remain separate.

The large snapshot and profile data stay under the private app directory. No imported record, character state, game or save needs a migration for this update.
## Checking a location

In **Map → Guide**, choose **Boss containers** to find locations with a mapped boss chest or coffin. Each location has a short introduction and a source comparison under **Cross-checks & checksums**. Jump to **Loot by room** for notable finds and possible boss drops. Select an item name for its stats or open the full list of possible drops to filter by level or category. **View map** shows that room’s floor and **Room loot** returns to the list. Nearby outdoor markers are excluded.

Open [Map → Guide](http://127.0.0.1:8765/#places) and search for the location or an item. [Amelion Tomb](http://127.0.0.1:8765/#places/classic:oblivion.esm:0158BC) shows two zones. Choose a floor, then select a map number or a row in the key. Use **All markers** for common containers. The selected entry gives its in-game coordinates and elevation. Each character's checks stay separate from discovery and clearing. Extra reference entries have no tracked pin and open read-only.

On the world map, use **Terrain** for the installed landscape or **Parchment** for the painted atlas. The terrain estimates sea-level water from the heights. Inland water and bridges may look different in the game. Select a named road or choose two endpoints. The colored line follows the shortest path through the main connected road network between waypoints. Dashed lines show off-road gaps. Barriers, dangerous terrain and quest conditions can affect travel. The Fringe uses the painted map.

**Cross-checks** shows which facts were compared. It also contains SHA-256 values for compiled map data, each linked zone, local guide extracts and reviewed UESP data. Named aliases are possible matches. The inhabitants check compares words across summaries. A matching term does not establish the population at a particular quest stage. A missing marker can mean that an item is generated, scripted, conditional or outside the supported categories. The diagrams use navigation links and placed objects. Lines are approximate paths and can overlap between elevations. They do not trace walls.

On the gaming PC, **Verify local files** rebuilds the reference index in memory, checks the selected plugins and snapshot, and compares the resulting checksums to the cached index. **Download checksums** saves a JSON report without personal notes or character information. Its outer digest covers the UTF-8 report object with sorted keys and compact separators. The manifest includes the hashes of the installed texture archives, road graphs, all indexed local interior records, spell records and guide pages. UESP hashes record the rendered text of the specific reviewed revisions. They are historical references. Verification does not contact UESP or claim complete coverage of every wiki entry.

The first field guide build can take a little while. The private cache lives under the Atlas data folder in field-guide. It is rebuilt for a new catalog, changed guide availability, or changed importer. Keep this folder private. The normal backup stores personal progress separately.

## Character and spell journal

Edit a character to pick race, class and birthsign. Race emblems use game magic effects. Classic creation art illustrates the classes and birthsigns. You can also use a custom class. Deleting a character requires entering the current name on the gaming PC. Atlas checks a backup before deleting that character's profile, progress and undo history. A backup can still contain the removed profile.

Use **Add note** to separate ideas. Individually saved entries remain readable in older plain text backups. If another screen changes a note while you edit, preserve your draft before canceling.

The spells table starts with standard spells. Use its type menu for all spell records, powers, abilities or internal entries. Schools and cost are based on game data. Mixed effects may require a school estimate. Check a spell against the matching school or tome table in the local guide. Potential sellers are inferred from spell service and spell list records. Purchase conditions can differ in play.

## All locations

Use **All locations** to find places by name, resident, service or quest. City crests open city guides and their numbered maps. Choose **World map** for additional wilderness and dungeon entries. These links reuse existing guides and keep discovery progress separate. Anvil’s local key links all 24 named sites. Its three exit gates remain orientation labels.

Open a photo or building name for a short introduction, contacts and services, nearby places, quests and available guide pages. The local pin returns to the highlighted map number. For example, The Flowing Bowl is pin 19 in Anvil, while the Prima guide uses entry 25 on page 529. Wawnet Inn in Weye rents a room for 10 gold. The Flowing Bowl has no beds for rent.

The current installation has 447 place pages with 900 links to people. Of those pages, 391 have specific photos. Labeled area views may appear where no building photo is available. UESP entries use the February 2025 archive. The available source data includes 441 UESP article or section matches and 363 Prima name matches, including 270 numbered guide entries. Extra page links are limited to four references per location. Some places lack a dedicated entry in one or both sources. A linked person can be a visitor or a quest contact.

**Cross-checks & checksums** separates shared names, training and lodging details from page presence. Names and skills are detected by overlap, so disagreements and missing references can go undetected. The SHA-256 hashes check source and data integrity. They cannot verify an entire story or the services available at your particular quest stage. Use **Source coverage & checksums** at the bottom of the directory to download the local reference JSON. It excludes personal progress. Keep the guide data local.

## Creature field guide

Open **Creatures** in the sidebar to search 125 representative Classic and Shivering Isles creatures by name, drops, disease or defense. Each entry has an original UESP game picture, a short description, combat traits, possible loot and links to the item guide. The 97 pictures are reused where a family has several ranks. Quest-specific and regional variants are not exhaustive.

**Browse summons** lists 28 player spells and six powers. Select a spell to open its spell details or expand **Summoned creature details** for its own actor stats. The player-level preview changes only the displayed estimates. It does not edit the character. Summon Scamp uses 16 × min(player level + 1, 5) health. Powers can have quest or race conditions.

Creature level and the first player level at which an enemy commonly appears are labeled separately. For example, Dread Zombie has a level-14 actor and typically appears from player level 16. Auto-calculated NPC stats, including summoned Dremora, use labeled UESP health references where a fixed extracted health is unavailable. Scripted enemies and quest rewards can behave differently.

Source comparisons use the supplied Prima GOTY PDF, the pinned February 2025 UESP archive and the installed Classic records. 96 bestiary stat tables and 18 additional name mentions are linked to guide pages. There are 542 agreements among 575 individual stat comparisons. Differences remain visible in each entry. A source mention or checksum alone is not factual verification. The downloadable Atlas-Creature-Checks.json includes source revisions, page hashes, media hashes, actor IDs, summon relationships and comparison results without personal progress.

Build guides.cmd rebuilds the bestiary with the other reference guides. Source media and compiled data remain in the private installation.
