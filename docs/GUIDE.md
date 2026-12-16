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

Start with [the quest journal](http://127.0.0.1:8765/#quests). Search titles and quick walkthroughs by typing a name or place. For example, Jauffre brings up five quests. Press Enter for the top result or Escape to see all groups. Ctrl+K also accepts an EditorID. Open an article for linked names and places, quick steps, its Prima section when available, notes and optional stage checks. Follow the reading order with Previous and Next. These links make no claim about required quest order or branches. Some quest targets reveal characters encountered later.

The current index has short route cues for all 258 classic quest entries. Of those, 235 have direct page references, 19 have related reading only, and four have no page reference. Those four are the three Dark Brotherhood exile records and Battlehorn Castle. Each reference is an editorial aid. Some pages cover several quests. See `editorial/reading.tsv`, `illustrations.json` and `shrines.json` for the mapping. NPC names open local profiles where the catalog has a matching record. Unresolved names may be plain text or explicit external links.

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

In **Map → Guide**, choose **Boss containers** to find locations with a mapped boss chest or coffin. **Loot by room** separates possible rolls from directly placed valuables. Select **Browse** to filter by list level or item category, and select a gold value to open the item guide. Each room name jumps to its interior map. Nearby outdoor markers are excluded.

Open [Map → Guide](http://127.0.0.1:8765/#places) and search for the location or an item. [Amelion Tomb](http://127.0.0.1:8765/#places/classic:oblivion.esm:0158BC) shows two zones. Choose a floor, then select a map number or a row in the key. Use **All markers** for common containers. The selected entry gives its in-game coordinates and elevation. Each character's checks stay separate from discovery and clearing. Extra reference entries have no tracked pin and open read-only.

On the world map, use **Terrain** for the installed landscape or **Parchment** for the painted atlas. The terrain estimates sea-level water from the heights. Inland water and bridges may look different in the game. Select a named road or choose two endpoints. The colored line follows the shortest path through the main connected road network between waypoints. Dashed lines show off-road gaps. Barriers, dangerous terrain and quest conditions can affect travel. The Fringe uses the painted map.

**Cross-checks** shows which facts were compared. It also contains SHA-256 values for compiled map data, each linked zone, local guide extracts and reviewed UESP data. Named aliases are possible matches. The inhabitants check compares words across summaries. A matching term does not establish the population at a particular quest stage. A missing marker can mean that an item is generated, scripted, conditional or outside the supported categories. The diagrams use navigation links and placed objects. Lines are approximate paths and can overlap between elevations. They do not trace walls.

On the gaming PC, **Verify local files** rebuilds the reference index in memory, checks the selected plugins and snapshot, and compares the resulting checksums to the cached index. **Download checksums** saves a JSON report without personal notes or character information. Its outer digest covers the UTF-8 report object with sorted keys and compact separators. The manifest includes the hashes of the installed texture archives, road graphs, all indexed local interior records, spell records and guide pages. UESP hashes record the rendered text of the specific reviewed revisions. They are historical references. Verification does not contact UESP or claim complete coverage of every wiki entry.

The first field guide build can take a little while. The private cache lives under the Atlas data folder in field-guide. It is rebuilt for a new catalog, changed guide availability, or changed importer. Keep this folder private. The normal backup stores personal progress separately.

## Character and spell journal

Edit a character to pick race, class and birthsign. Race emblems use game magic effects. Classic creation art illustrates the classes and birthsigns. You can also use a custom class. Deleting a character requires entering the current name on the gaming PC. Atlas checks a backup before deleting that character's profile, progress and undo history. A backup can still contain the removed profile.

Use **Add note** to separate ideas. Individually saved entries remain readable in older plain text backups. If another screen changes a note while you edit, preserve your draft before canceling.

The spells table starts with standard spells. Use its type menu for all spell records, powers, abilities or internal entries. Schools and cost are based on game data. Mixed effects may require a school estimate. Check a spell against the matching school or tome table in the local guide. Potential sellers are inferred from spell service and spell list records. Purchase conditions can differ in play.
