# Verification scope

Each check applies only to the scope described. The catalog is provisional. See [how to run the tests](RUNBOOK.md#reproduce-checks).

| Check | Status | Evidence |
|---|---|---|
| G00 Fresh installation | passed | tests/test_shell.py and tools/windows/test_download.py verified an empty journal, no imported catalog, no backups, no custom wallpapers and sharing off in fresh storage. |
| G01 Local shell | passed | frontend, backend/atlas/api.py, scripts/start.ps1. npm run build OK, pytest tests/test_shell.py 1 passed with same-origin checks. |
| G02 Steam discovery | passed | Classic Steam detection and source verification tested with base game and ten official add-ons. Synthetic official load order. |
| G03 Extraction proof | passed | tools/Parity, tools/compare.py, atlas/tes4.py. dotnet build, Mutagen 0.55.0 export, compare.py and 3 pytest checks passed. 6,055 matching named rows (368 QUST with stage counts, 1403 WEAP, 1111 ARMO, 2646 NPC_, 527 REFR), zero differences and equal per-plugin totals. |
| G04 Raw index | passed | Classic physical index only. python -m atlas.extract on build 1510065, 1,190,841 occurrences and 1,188,443 winners across 11 files, header and Mutagen totals match, unchanged inputs. Ten REFR in Oblivion.esm have undeclared high bytes and are isolated. 3 regression tests and compare.py passed. Raw fields addressable by original range, selective semantic decoding. |
| G05 Editorial catalog | blocked | Real provisional taxonomy and controlled grouping in editorial/ and logical.py. UESP automated access disallowed under its robots rules. The next step is manual review of game-only candidates and missing activities against authorized evidence. |
| G06 Catalog and progress counts | passed | The classic reference install produced 258 quests and 371 discoveries. Separate checks verified that item and NPC references are excluded from the completion count. |
| G07 Character persistence | passed | backend/atlas/progress.py, migrations/001.sql. pytest 5 passed including isolated profiles, reinitialization, stale and concurrent writes, rollback, undo, quantity and backup tampering. v1 only. |
| G08 Quest tracker and guide | passed | Edge loaded 23 distinct Elder Scrolls Wiki images from the local cache. The Main Quest banner is 2560 pixels wide and the other scenes are 1280. Tested journal widths from 320 to 2560 pixels and opened categories with and without images. The index contains 258 quick guides. Of these, 235 point to direct Prima sections, 19 to related chapters and 4 have no match. Tested full-page navigation, guide paging, status, stage checks and undo in Edge. The journal finder matches Jauffre and navigates to MQ02 with Enter. |
| G09 Interactive item guide | passed | 173 matching classic EditorIDs in six equipment sections from Prima pp. 57–59. 5,391 total reference entries. Tested filtering, stat sorting, selecting a tier, comparison at desktop and phone widths and removal of inventory controls. |
| G10 Linked characters | passed | 976 reference candidates remain in the catalog. The standalone view is retired. Tested the inline Jauffre link, local profile and search exclusion. Historical records preserved. |
| G11 World map overlays | passed | Local classic textures and symbols. 371 tracked locations and 19 additional waypoints. Tested the Cyrodiil overlay, Weynon Priory focus, pin visibility, Shivering Isles and list updates. See GUIDE.md for projection and visual alignment. |
| G12 Search and illustrated dashboard | passed | Real classic scope. Nine Steam scenes and 22 selected interface textures. Tested gallery selection, item search and live width checks at 360, 768, 1280 and 1920 pixels. |
| G13 Backup and update | passed | Restore-as-new subset. tests/test_transfer.py clean root matches inventory and notes. Changed snapshot test retains missing entries and excludes from totals. Corrupted backup rejected. v1.1 activation made a prior backup and changes report. |
| G14 Interface and keyboard | passed | Checked widths 1920, 1280, 360 in Edge, focus/Enter/Escape and manual visual review, wallpaper validation and conversion in tests/test_transfer.py. Not a WCAG certification. |
| G15 Reliability and local security | passed | 16 backend tests and two frontend tests passed with a local classic catalog. Two separate PCs confirmed updates in both directions on a home network. The optional firewall rule remains untested. |
| G16 Full core release | blocked | V1 covers manual classic tracking only. Complete catalog verification and other editions remain outside this release. |
| G17 Optional save import | pending | Optional save adapter deferred. No save read or changed. |
| G18 Extended modules | pending | Extended modules deferred until verified core acceptance. |
