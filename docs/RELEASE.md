# Oblivion Atlas v3.4.1

This patch keeps the live player marker on the detailed world map inside
Classic city worldspaces. Leyawiin was checked against a live position on the
street outside the Mages Guild. It also ships the checksum-checked room index
needed for building interiors; the missing file caused “Room index unavailable”
in the Leyawiin Mages Guild. Building room maps now scroll to the live player
marker. Cave interior following remains available.

This release adds a themed opening screen, a visible error when the browser
bundle is missing, and a timeout with a reconnect action when initial requests
stall. Guided first launch scans Steam, accepts a Classic folder when needed,
builds a catalog with consent, and checks bundled guides against its snapshot.

The installer and portable ZIP include the desktop shell, Python runtime,
guides, curated artwork, and 393 checked location photos. Twelve catalog
locations have no dedicated photo. Photo display checks the location ID, name,
world, review state, and image digest; catalog-specific map and loot audits
still require an exact snapshot match.

Atlas AI is an opt-in local assistant in Settings. It can answer through the
checked Classic path without a model. An optional local Qwen3 model and
llama.cpp runtime are not bundled. Advanced Phase 3 responses remain disabled
without a separately validated knowledge sidecar. AI answers are experimental;
review citations, spoiler settings, and in-game facts before relying on them.
AI history and settings stay in the local Atlas data directory. The paired
browser cannot reach the AI API.

The 3.4.0 base passed an isolated fresh-data package smoke test. The 3.4.1
patch passed focused reader and room-map tests and TypeScript locally. The
Windows release workflow checks the packaged room index and its HTTP endpoint
alongside startup scripts, location photos, and the AI route. A
clean Windows machine, full first-launch UI walkthrough, live gameplay
performance, and independent AI accuracy review remain unverified. These
checks are still open in `docs/PRODUCTION_GATES.json` and
`docs/companion/PHASE3_VALIDATION.md`; they are not counted as passed.

Keep a backup of your journal before upgrading. The installer and portable
folder use `%LOCALAPPDATA%\OblivionAtlas` for writable data. A fresh Windows
user does not need Python or Node; WebView2 may require an internet connection
when it is not installed. Guide rebuilding requires the checked UESP archive.
