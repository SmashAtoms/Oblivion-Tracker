# Local guide and map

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
