# Phase 2C production release qualification

Qualification is being performed on `optimization/performance-production` and
preserves Phase 2B checkpoint `76cf50392480ba58055907a7b5c1e97ab2db08df`.
The installed production app on port 8765 was not modified.

## Protection and build evidence

- Production data backup: `C:\Users\alanj\Documents\Codex\2026-12-21\Phase2C-production-backup-20261221-024045`
- Backup contains 1,928 files. `user/progress.sqlite` SHA-256 matches the live
  source: `30F0A105EEDD84D9C079EB94FC313C5B42869DF66791F9DA7FFEC154E351785D`.
- Required SDK: .NET `10.0.405`, from `global.json`.
- SDK installed only at `C:\Users\alanj\Documents\Codex\2026-12-21\dotnet-sdk-10.0.405`.
- WebView2 bootstrapper signature validated as Microsoft Corporation.
- Separate portable candidate SHA-256:
  `E7D1CB4F9A27F45142AD6ABD1D9DABDD17F2EAF40BC1F7E2759202F84AB1528A`.
- Separate installer candidate SHA-256:
  `25D92872762BFAB6E4CFECD4E3B8DFA78D68F7A8E1E817376C2D1B23AE9E4FD6`.

## Candidate checks

- Fresh install passed in an isolated directory.
- Same-version upgrade passed in an isolated directory.
- User-data sentinel survived upgrade and uninstall.
- Uninstaller removed the application files while preserving the sentinel.
- Packaged candidate started with `ATLAS_TEST_MODE=false` and returned HTTP 200
  for map manifest, Cyrodiil markers and roads using the sandbox catalog.

## Still blocked

- The one-hour isolated soak is running; results will be recorded only after it
  completes.
- Physical second-PC pairing requires the second machine and user action.
- Real Oblivion shutdown/restart requires user cooperation and was not forced.
- Packaged browser FPS/frame/network capture requires an interactive browser
  session; no result is claimed here.
- Rollback requires a distinct previous production installer. The available
  artifacts are the same 3.2.0 version, so rollback is not marked passed.

Production promotion remains blocked. No release has been published and no
production installation or journal was overwritten.
