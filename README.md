# Oblivion Atlas v3.4.0

A personal quest journal, item guide and interactive map for **The Elder Scrolls IV: Oblivion**. Play on your gaming PC and use a second browser on your home network to check off quests and write notes. You can also run everything on one PC.

## v3.4.0 Windows app

The desktop app opens with a themed loading screen and guided Classic setup.
Location headers include 393 checked photos. Atlas AI is available as an
opt-in local assistant; the optional model is a separate download. See the
[release notes](docs/RELEASE.md) for tested scope and open qualifications.

## Windows downloads

Use the installer for a normal Windows installation, or extract the complete portable ZIP. Both include the desktop shell, bundled Python, guides, and artwork. See [desktop build and update path](docs/WINDOWS_DESKTOP.md).

**[v3.4.0 Windows downloads](https://github.com/SmashAtoms/Oblivion-Tracker/releases/tag/v3.4.0)** · [Previous v3.2.0 release](https://github.com/SmashAtoms/Oblivion-Tracker/releases/tag/v3.2.0) · [Connection help](docs/RUNBOOK.md#second-pc)

## What's new in V2

Browse full People profiles and City guides. The map adds roads, routes, interior maps and loot. The spell guide, illustrated character profile and individual journal entries expand the original tracker.

## Start a new journal

Use a 64-bit Windows PC with the **classic Steam edition** installed. Atlas detects Remastered but cannot build a catalog from it. Only the gaming PC needs the game and the download.

1. Run the Windows installer and open **OblivionAtlas.exe**, or extract the entire portable ZIP and open the EXE there.
2. Atlas scans Steam automatically. If needed, choose your Classic Oblivion folder, review the detected game, and select **Build catalog**. This can take several minutes. Atlas reads the installed game files without editing them.
3. Atlas checks bundled guides against your catalog. If they differ, choose **Build matching guides** in the app. This step requires internet for a checked UESP archive.
4. Select **Create character**. Enter a name and level. Each new character starts with empty checklists, favorites and notes.

No separate Python or Node installation is needed for the Windows download. Reopen OblivionAtlas.exe to return to the same journal.

In **Settings**, enable Atlas AI to use the local checked assistant. It works
without a model; optional local model setup is described in the
[AI model guide](docs/companion/MODELS.md). The paired browser does not run AI.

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

The Windows release includes shared quest scenes, profile backgrounds, People portraits, city views, city maps and 393 location photos. Twelve catalog locations have no dedicated photo. Atlas checks bundled guides during setup and offers an in-app build if your Classic catalog differs. The guide build downloads the checked UESP text archive. The matching Prima GOTY PDF is optional and stays on your PC.

## Build from source

Use Python 3.12 x64 and Node 24 on Windows. In PowerShell, run the following from the project folder.

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1 -Open
```

The Windows workflow restores the checksum-pinned location photo build input
before packaging. To build locally, download that input from the
[photo build-input release](https://github.com/SmashAtoms/Oblivion-Tracker/releases/tag/assets-3.4.0),
verify its SHA-256 against `.github/workflows/windows.yml`, and extract it into
`frontend/dist` after the Vite build. Then package and test with an empty journal.

```powershell
.\.venv\Scripts\python.exe tools\windows\pack.py
.\.venv\Scripts\python.exe tools\windows\test_download.py
```

The ZIP and SHA-256 file appear under `dist`. The [runbook](docs/RUNBOOK.md) covers tests, configuration and troubleshooting.

Unofficial fan project. The Elder Scrolls and associated artwork belong to their respective rights holders. [Sources and credits](docs/SOURCES_AND_LICENSES.md) · [Third-party notices](docs/THIRD_PARTY.md)
