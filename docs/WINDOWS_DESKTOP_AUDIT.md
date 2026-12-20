# Windows desktop audit — V3 baseline

Date: 2026-12-17. Branch: `feature/windows-desktop`. Recovery commit: `ec324a410098496e08b27fff2eb84c4bd63675ec` on `main`.

## Existing architecture

- `backend/atlas` is a FastAPI application served by Uvicorn on `127.0.0.1`, normally port 8765. `backend/atlas/serve.py` owns the loopback socket and a per-port stop marker. `backend/atlas/desktop.py` launches a browser and reuses an Atlas service already answering on that port. The API checks Host and Origin, requires a per-process token for writes, and exposes paired access only when the user starts sharing. Sharing uses a second listener on a selected private LAN address.
- `frontend/src` is React and TypeScript; Vite emits static files under `frontend/dist`. The backend serves that directory. The build has no Node runtime dependency. The current UI uses browser storage for appearance and navigation preferences; character data is stored by the backend.
- Windows distribution is a portable ZIP made by `tools/windows/pack.py`. It embeds CPython 3.12, locked Python packages, application code, the built frontend and optional fetched artwork. `tools/windows/test_download.py` checks an isolated first run. It has no native application window, executable or installer.
- `.github/workflows/v1.yml` builds and publishes V2 only from `main` or a manual dispatch. The script pins the V2 artifact name and tag and fetches artwork. There is no V3 release pipeline or update manifest.
- Source dependencies are pinned in `requirements.lock` and `frontend/package-lock.json`; the packager has a separate explicit list of Python runtime packages. The independent parity tool uses .NET and Mutagen only for verification.

## Data and recovery

- On Windows, `backend/atlas/config.py` defaults to `%LOCALAPPDATA%\OblivionAtlas`; `ATLAS_DATA` overrides it. Current progress is `user/progress.sqlite` with SQLite WAL. `catalogs/classic/<snapshot>` contains immutable catalog snapshots selected by `current.json`. Local caches, artwork, backups and run markers are also below the data root. A data root already exists on this audit machine; this audit did not modify its contents.
- `backend/migrations/001.sql` establishes schema version 1. `progress.init()` accepts version 1, creates version 1 for an empty database and refuses unknown or newer schemas. There is no version 2 migration. Any future migration needs a verified backup before changes and an explicit compatibility policy.
- Checksummed JSON backup and restore exist. Restore previews and adds new characters; catalog replacement and confirmed restore create backups. Profile deletion verifies a backup first. Periodic backup defaults to 24 hours. Exports contain personal text and are not encrypted.
- The development launcher also defaults to the production data root. The current arrangement can make development and installed builds write the same database. This must be separated without moving existing production data.

## Function and reference baseline

- The repository contains quest and character journals, profile and progress history, item and spell guides, maps and routing, People and place directories, a creature and summon guide, backup/restore, Classic Steam discovery and catalog extraction, optional Classic save preview/merge, and opt-in second-PC access.
- Recorded reference totals include 258 quests, 371 tracked discoveries, 125 representative creature actors, 34 player-accessible summon spells/powers and 447 place pages. These are prior local-catalog checks in `docs/gates.json`, not new counts from this clean checkout. The catalog is provisional and some editorial gates remain blocked or pending.
- Source manifests and catalog reports use SHA-256 checks. `docs/DATA_DICTIONARY.md`, `docs/COUNT_POLICY.md` and `docs/gates.json` describe their scope. Do not substitute a hash for editorial verification.

## Distribution and privacy constraints

- `docs/SOURCES_AND_LICENSES.md` requires installed game files, extracted game text, personal data, PDF material and third-party images to remain private. `docs/THIRD_PARTY.md` carries frontend notices. The public installer must use only redistributable code and resources; optional art acquisition must remain a local user action unless rights are documented.
- The raw ZIP supplied outside the repository contains a `Saved progress` export and cannot be published. The source packager has a file allowlist, but the existing V2 workflow deliberately stages third-party imagery. A new release workflow needs a clean artifact scan and must not publish that personal ZIP.
- Application code still reports `2.0.0` in `backend/atlas/__init__.py`; V2 is also hard-coded in the packager, package smoke test, launcher text, workflow and release notes. The frontend has no application version. There is no single authoritative version or update protocol.

## Baseline validation

- From this branch after building `frontend/dist`: Python `pytest tests -q`: **38 passed, 5 skipped**. The skips need a local Classic snapshot. Before the frontend build, `test_shell` failed solely because the clean checkout had no ignored `frontend/dist` directory.
- Frontend TypeScript `tsc --noEmit`: passed. Vitest: **3 passed**. Vite production build: passed with its existing static asset and bundle-size warnings.
- The test dependencies came from the existing local development environment. The release workflow must perform a clean dependency install and packaged smoke test on its own runner.

## Gaps to close for V3.1.0

1. Native window, icon, process ownership, startup error handling and a non-conflicting installed backend port.
2. Per-user installer and upgrade behavior that leaves `%LOCALAPPDATA%\OblivionAtlas` untouched on update and uninstall.
3. Separation of development data and installed data by default, with an explicit opt-in override for advanced use.
4. One version source, build metadata, repeatable CI validation, artifact checksums and a safe update path.
5. A release rights review, clean-machine installer test and upgrade test before any public V3.1.0 tag or release.

This report records the existing system before architectural changes. No production data was copied or migrated.
