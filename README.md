# Oblivion Atlas v3.3.0-rc.1

A personal quest journal, item guide and interactive map for **The Elder Scrolls IV: Oblivion**. Play on your gaming PC and use a second browser on your home network to check off quests and write notes. You can also run everything on one PC.

## v3.3.0-rc.1 release candidate

This prerelease contains the validated telemetry producer and map loading
optimizations. It is for isolated testing only; production promotion remains
blocked until the documented physical pairing, real-game lifecycle, and
packaged-browser performance gates are complete.

## V3.1 desktop development

This repository contains the V3 source for expanded quest and place guides, a creature and summon guide, and a preview-and-merge flow for Classic Steam saves. The V3.1 branch adds a dedicated Windows desktop window and installer infrastructure. See [desktop build and update path](docs/WINDOWS_DESKTOP.md). The public Windows download linked below is still V2.0.0.

**[Download V2.0.0 for Windows x64](https://github.com/SmashAtoms/Oblivion-Tracker/releases/download/v2.0.0/Oblivion-Atlas-v2.0.0-Windows-x64.zip)** · [Release notes](https://github.com/SmashAtoms/Oblivion-Tracker/releases/tag/v2.0.0) · [Connection help](docs/RUNBOOK.md#second-pc)

## What's new in V2

Browse full People profiles and City guides. The map adds roads, routes, interior maps and loot. The spell guide, illustrated character profile and individual journal entries expand the original tracker.

## Start a new journal

Use a 64-bit Windows PC with the **classic Steam edition** installed. Atlas detects Remastered but cannot build a catalog from it. Only the gaming PC needs the game and the download.

1. Extract the entire Windows ZIP. Double-click **Start Atlas.cmd** and keep its window open. If your browser doesn’t open, go to [your local Atlas](http://127.0.0.1:8765/).
2. Choose **Scan Steam**, review the detected game and select **Build catalog**. This can take several minutes. Atlas reads the installed game files without editing them.
3. Select **Create character**. Enter a name and level. Each new character starts with empty checklists, favorites and notes.

No separate Python or Node installation is needed for the Windows download. Press **Ctrl+C** in the Atlas window when you’re finished. Use **Start Atlas.cmd** to return to the same journal.

## Use another PC while playing

1. Open **Settings → Second PC → Start sharing** on the gaming PC.
2. On your other PC, type the displayed address into a browser on the same trusted home network. Enter the one-time code within ten minutes.
3. Select the same character on both screens. Saved changes appear on the other screen within a few seconds.

The paired browser can view and edit every character. Keep the host awake. Use **Stop sharing** to disconnect. **New code** also ends the previous session. Sharing is off at launch and uses unencrypted HTTP. Keep it on your home network and leave router port forwarding off.

## Explore Cyrodiil

- **Quest journal** — Browse questlines, read quick walkthroughs, follow linked people and places, check individual stages and record your choices.
- **Item guide** — Look up stats and effects by name or ID. Filter equipment by material or level and compare up to three entries.
- **Map** — Search landmarks, filter markers and record discoveries in Cyrodiil, the Shivering Isles and the Fringe.
- **Character** — Keep a separate field journal, favorites and completion record for each playthrough. Press **Ctrl+K** to search.

Only completed quests and discovered locations count toward progress. Tracking is manual. Atlas never reads your save files. Some entries can be unreachable or mutually exclusive. [Coverage and limitations](docs/STATUS.md) · [Counting rules](docs/COUNT_POLICY.md)

## Your data stays on your PC

V2 includes shared artwork and starts with an empty journal on a fresh Windows account. Atlas stores journals in `%LOCALAPPDATA%\OblivionAtlas`. **If you already use Atlas on this Windows account, your existing characters will reappear.** Reinstalling or moving the app folder leaves your progress intact.

To share Atlas, send the download link. Keep your data directory and backup files private. To move your own progress, use **Settings → Backups → Create backup** and follow the [transfer instructions](docs/RUNBOOK.md#data-and-transfer).

## Artwork on a fresh machine

The Windows release includes shared quest scenes, profile backgrounds, People portraits, city views and city maps. After building the Classic catalog, run **Build guides.cmd** to link the bundled pictures to your installation and build the extra guides. That first guide import downloads the UESP text archive. The matching Prima GOTY PDF is optional and stays on your PC.

## Build from source

Use Python 3.12 x64 and Node 24 on Windows. In PowerShell, run the following from the project folder.

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1 -Open
```

To package a clean Windows ZIP from the production build and test it with an empty journal, run the following.

```powershell
.\.venv\Scripts\python.exe tools\windows\pack.py
.\.venv\Scripts\python.exe tools\windows\test_download.py
```

The ZIP and SHA-256 file appear under `dist`. The [runbook](docs/RUNBOOK.md) covers tests, configuration and troubleshooting.

Unofficial fan project. The Elder Scrolls and associated artwork belong to their respective rights holders. [Sources and credits](docs/SOURCES_AND_LICENSES.md) · [Third-party notices](docs/THIRD_PARTY.md)
