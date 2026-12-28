# Windows desktop build and update path

V3.2.0 uses one source repository and two separate runtime locations:

| Use | Application files | Default journal data |
|---|---|---|
| Source development | This Git checkout | `%LOCALAPPDATA%\OblivionAtlasDev` from `scripts/start.ps1` or the source `Start Atlas.cmd` |
| Installed or portable desktop | Installer directory or extracted ZIP | `%LOCALAPPDATA%\OblivionAtlas` |

The installed application does not read source files or development packages. Source changes cannot update the installed copy until a new installer is built and run. Both data roots may contain a `user/progress.sqlite` database, immutable catalog snapshots, backups, caches and artwork. The installer never writes to or deletes either journal root. An explicit `ATLAS_DATA` override remains available to source development commands for advanced workflows; use a separate directory for tests.

## Run and update

Open `OblivionAtlas.exe` from the Start Menu. It starts one owned loopback backend, shows the existing web UI in a WebView2 window and stops that backend when the window closes. **File → Open in browser** opens the same running instance. **View → Fullscreen** or F11 toggles fullscreen. Second-PC sharing remains off until enabled in Settings; the LAN listener is then opened by the existing backend.

The map's live player marker reads the supported Classic Steam executable with read-only process access. The executable checksum is checked before reading position. The paired browser requests the same host endpoint after pairing; it does not read the game process on the second PC. The map shows a disconnected state when the game is not running. Different executable builds need a separately verified reader.

The app prefers port 8765 and tries alternate loopback ports if it is busy. The original browser launcher uses 8765 and reports conflicts. The optional firewall helper targets the default 8766 sharing port; when the desktop shell uses an alternate port, sharing may require a matching manual firewall rule. The desktop shell never stops an unrelated process on a busy port.

**File → Check for updates** asks GitHub for the latest published release only when selected. It opens the release page for a newer version. Download the setup executable and its SHA-256 file, verify the hash, close Atlas, then run setup. Inno Setup recognizes the stable AppId and updates the existing installation. No background update service or mandatory online check is used. The application works offline after required local runtimes and guide inputs are available.

Existing V2 journals already live at `%LOCALAPPDATA%\OblivionAtlas` and are reused. Updates and uninstall leave that directory intact. Use **Settings → Backups → Create backup** and keep a copy outside the PC before a major upgrade. The current database schema is version 1. A newer unsupported schema causes a startup error rather than an automatic downgrade. Backup JSON is checksummed; restore previews the archive and adds new profiles, preserving originals. The runbook has full recovery steps.

## Build from source

Development still uses `scripts/setup.ps1` then `scripts/start.ps1 -Open`. A release builder needs Python 3.12 x64, Node 24, the .NET 10 SDK, Inno Setup 7, and the signed Microsoft WebView2 Evergreen bootstrapper. Build on Windows from a clean checkout:

```powershell
python -m pip install -r requirements.lock
Push-Location frontend
npm ci --no-audit --no-fund
npm test
npm run build
Pop-Location
$env:PYTHONPATH='backend'
python -m pytest tests -q
dotnet restore desktop/OblivionAtlas.Desktop/OblivionAtlas.Desktop.csproj --locked-mode
dotnet publish desktop/OblivionAtlas.Desktop/OblivionAtlas.Desktop.csproj -c Release -r win-x64 --self-contained true --no-restore -o .local/desktop-publish
python tools/windows/pack.py
python tools/windows/test_download.py
python tools/windows/stage_installer.py
$version=(Get-Content VERSION -Raw).Trim()
& $iscc '/Q' "/DAppVersion=$version" installer/OblivionAtlas.iss
```

Set `$iscc` to the local `ISCC.exe` path. Download Microsoft's WebView2 Evergreen bootstrapper to `.local/MicrosoftEdgeWebview2Setup.exe` and verify its Authenticode signature before compiling. The release workflow performs these steps and tests install/uninstall on a disposable Windows runner. Only a matching `vMAJOR.MINOR.PATCH` tag on the verified commit can publish a GitHub Release. Do not tag a build before reviewing the checks and distribution contents.

`VERSION` is the source of the backend API version, executable version, package names and installer version. The frontend reads the backend version in Settings. The installer is currently unsigned; Windows may show its ordinary publisher warning. Code signing can be added without changing the app or journal format.

The full RC build additionally requires the six checksum-verified generated
guide directories in `frontend/public/atlas-*` before the frontend build.
Stage curated media with `tools/windows/stage_release_media.py` using
`ATLAS_MEDIA_SOURCE` (a local input data directory) and `ATLAS_RELEASE_MEDIA`
(an isolated build output). `ATLAS_ARCHIVE_INDEX` may point to verified local
media archive indexes. Set `PYTHONPATH` to `backend` and the project root.
Keep `ATLAS_RELEASE_MEDIA` set when packaging and testing. These inputs are
excluded from source control. The packager rejects absent guide directories
and missing category artwork; fresh-package tests verify the HTTP paths.

## Distribution boundaries

Release staging is an allowlist. It includes compiled frontend files, source modules needed at runtime, an embedded Python runtime, the desktop shell and notices. It excludes `%LOCALAPPDATA%`, personal exports, game files, the guide PDF and optional third-party artwork. Players can import their own Classic Steam data and optional sources locally. Inspect the archive and installer staging tree before publishing any release.
