# Operations

## Install and run

The portable Windows ZIP includes a runtime. Extract it and double-click **Start Atlas.cmd**. The following instructions apply to the source code. A new checkout needs Python 3.12+, Node 22.12+ or 24, PowerShell and tar. The tested setup uses Python 3.12.16, Node 24.24.0, npm 11.6.2 and SQLite 3.55.0. The setup script accepts -Python and -Node executable paths. Exact libraries are in requirements.lock and frontend/package-lock.json. npm bootstrap is SHA-256 checked. The .NET SDK is only needed to repeat independent exporter checks.

From the project directory in PowerShell, run the following for a new checkout.

    .\scripts\setup.ps1
    .\scripts\start.ps1 -Open

Visit http://127.0.0.1:8765/. A conflict reports the occupied port. Use -Port 8766 for a separate port. Do not run multiple writable instances against the same data. Stop with Ctrl+C in the server terminal or use the following in another terminal in the project directory.

    .\scripts\stop.ps1
    .\scripts\stop.ps1 -Port 8766

Use only the command for the matching port. The stop file targets the Atlas instance registered in this data root. It never terminates a process by name. If a terminal closes abruptly and the next launch reports a port conflict, check the URL before relaunching.

For Linux, the untested equivalents are sh scripts/setup.sh and sh scripts/start.sh. Use sh scripts/start.sh --stop to stop. Source launchers now default to `OblivionAtlasDev` under XDG_DATA_HOME or `~/.local/share` on Linux and `%LOCALAPPDATA%` on Windows. Installed and portable Windows builds continue to use `%LOCALAPPDATA%\OblivionAtlas`, so existing journals remain available and development does not write to them by default. Set `ATLAS_DATA` to a separate absolute folder before starting for another instance. Keep it outside Steam, the game and the source tree. [Desktop build and update path](WINDOWS_DESKTOP.md) explains installer upgrades.

## CLI

Use this environment in PowerShell. Scan writes a report under staging. Rebuild performs extraction, reconciliation, validation and publication. It takes time and uses temporary disk space. Use the web job for progress and cancellation.

    $env:PYTHONPATH="$PWD\backend"
    $env:PYTHONUTF8="1"
    $py="$PWD\.venv\Scripts\python.exe"
    & $py -m atlas.cli scan
    & $py -m atlas.cli audit --verify-hashes
    & $py -m atlas.cli backup

For an explicit source, add --data-dir and the actual installed Data directory containing Oblivion.esm. These are alternative rebuilds. Run with the server stopped and use the scope you want for all characters.

    & $py -m atlas.cli rebuild --profile official
    & $py -m atlas.cli rebuild --profile base --data-dir 'D:\SteamLibrary\steamapps\common\Oblivion\Data'

The path in the second command is illustrative. Base means Oblivion.esm only. Shivering Isles data can be embedded in that master. The source scan records only archive names and sizes. Archive contents play no part in this count. Remastered detection via --edition remastered is separate and cannot activate a classic snapshot.

## Data and transfer

- user\progress.sqlite and its SQLite sidecars hold characters and revision history. Avoid copying an open database. Use portable JSON instead.
- backups\ contains checksummed JSON. Automatic backups run before catalog replacement and confirmed restore, and after every 24 hours of continuous operation. Set ATLAS_BACKUP_HOURS to a positive number of hours or 0 to disable periodic backups. This first migration creates a new schema only. Unknown existing schemas are refused.
- catalogs\classic\<snapshot>\ contains private read-only records and reports. current.json selects the active snapshot. changes\<snapshot>.json lists added, removed and changed IDs on replacement. Orphaned progress remains saved. The dashboard excludes it and Data audit shows the count.
- assets\wallpapers contains local derivatives. Pick an image in Settings → Appearance. Artwork selection, selected character and list filters are local UI preferences. No checkmarks or notes depend on browser storage.
- To transfer, create a backup and click its filename to download. Transfer it yourself to the destination, build a local catalog there, and choose Restore JSON. Preview names, row count, digest and orphan count. Confirm only if the preview is correct. Restore always adds new profiles. Merging and replacing are disabled. Unknown stage or item mappings are rejected for review. CSV is for reading, not restore. JSON contains personal text and no encryption. Keep it private.

Preview a backup without writing profiles by supplying its full local path.

    & $py -m atlas.cli restore --preview 'D:\Backups\atlas.json'

A failed checksum, stale revision or failed import does not justify deleting progress. Refresh a stale tab. For a damaged snapshot stop Atlas, preserve the data root, and recover a known-good snapshot from a separate copy or rebuild in a fresh ATLAS_DATA folder and restore your JSON. Do not edit the installed plugins. On missing masters or an ambiguous install, check the selected directory and source manifest. Notify the maintainer of an unexpected identity conflict.

## Reproduce checks

Use the PowerShell variables in the CLI section. Full integration tests read the selected catalog into a disposable directory. The real-data tests skip if ATLAS_TEST_SNAPSHOT is absent.

    $data=Join-Path $env:LOCALAPPDATA 'OblivionAtlas'
    $tag=(Get-Content "$data\current.json" -Raw | ConvertFrom-Json).snapshot
    $env:ATLAS_TEST_SNAPSHOT="$data\catalogs\classic\$tag"
    & $py -m pytest -q -s
    Push-Location frontend
    npm test
    npm run build
    Pop-Location
    .\scripts\browser-test.ps1

With the isolated test server running, use npm run test:e2e in frontend in another terminal. Edge is required by this Windows test configuration. Ctrl+C ends the test server. If npm is missing on PATH, after setup substitute node ..\.local\npm\bin\npm-cli.js for npm from frontend. Test outputs are ignored. The browser test checks test-mode before writing. Use the classic all-official catalog for the current real-data test.

To repeat independent parity checks, use .NET 10 and the locked Mutagen project. In PowerShell 7, with $game pointing to the detected classic Data folder, run the following. The export stays in private staging.

    dotnet restore tools/Parity --locked-mode
    dotnet build tools/Parity --no-restore
    $files=(Get-Content "$env:ATLAS_TEST_SNAPSHOT\source-manifest.json" -Raw | ConvertFrom-Json).files
    $sources=$files | Where-Object selected | ForEach-Object { Join-Path $game $_.name }
    dotnet tools/Parity/bin/Debug/net10.0/Parity.dll @sources > "$data\staging\reference.jsonl"
    & $py tools/compare.py "$data\staging\reference.jsonl"

The comparison script uses the autodetected classic official installation. The API schema is served at http://127.0.0.1:8765/openapi.json. External reference links open only when selected.

## Second PC

Launch Start Atlas.cmd on the gaming PC. Open Settings → Second PC → Start sharing. Windows needs a Private network with a preferred IPv4 address and a default gateway. The host page stays on 127.0.0.1 port 8765. Atlas opens a separate listener on one private address on the next port, normally 8766.

Visit the displayed address on the second PC over the same home network. Enter the one-time code within ten minutes. Five failed attempts require a new code. The paired browser can read and edit characters, notes and progress. Both browsers refresh saved progress within about four seconds while visible. Save a note on one PC before editing it on the other. Imports, backups, wallpaper files and sharing controls stay local. Atlas does not watch game saves.

Pairing lasts up to twelve hours and is tied to the browser and address. Getting a new code revokes the old session. Stop sharing when finished and close the other browser tab to clear the visible page. Restart sharing if the host address changes. Sharing ends when Atlas closes.

### Troubleshooting

Use the displayed address including http and the port. Both PCs need to be on the same subnet. Avoid guest Wi-Fi or networks with client isolation. The code restricts access but HTTP does not encrypt traffic. Keep router port forwarding off.

If Windows Firewall blocks access, leave sharing active, right-click **Allow Atlas on private network.cmd** on the gaming PC and choose **Run as administrator**. The optional rule is restricted to the running Atlas program on TCP 8766, the Private profile and the local subnet. To undo it, run **Remove Atlas firewall rule.cmd** as administrator. If you move the portable folder or switch host versions, the program path can change. Recreate the rule in that case. The helper supports the default ports only.
