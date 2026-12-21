# Oblivion Atlas 3.3.0-rc.1 — Windows download

The candidate includes six guide bundles, People portraits and previews,
habits/routines, quest supplements, city/location imagery, creature photos,
23 quest category scenes and nine decorative scenes. The empty-gallery cache
bug is fixed and creature photos are served from the package first.

## Install and start

1. Download **Windows-x64-Setup.exe** and run Setup, or extract the ENTIRE
   **Windows-x64.zip** and open **OblivionAtlas.exe**.
2. Install your own Classic Steam Oblivion. Choose **Scan Steam**, review the
   plugins, and choose **Build catalog** in Atlas.
3. Create a character or preview and confirm a Classic Steam save import.

Windows x64 10 1809 or newer is required. Python and .NET are bundled.
Microsoft WebView2 Runtime is required; Setup includes Microsoft's signed
bootstrapper if needed, which may require internet once. Atlas and Setup are
unsigned. Included artwork needs no further download. UESP detailed map imagery
requires internet. The bundled guides target the Classic official-plugin catalog;
a different catalog can require rebuilding matching guides. Remastered import
and telemetry are not supported by this Classic candidate.

## Data and credits

The download excludes personal profiles, journal progress, saves, databases,
private PDF caches, game archives, custom backgrounds and credentials. Users
build their catalog from their own installed game. The Prima page reader needs
the user's own matching PDF. See `App/docs/SOURCES_AND_LICENSES.md` for UESP
credits, share-alike terms and individual artwork source pages. Game imagery
remains copyrighted by its respective owners; bundling does not transfer rights.

## Upgrades and recovery

Back up in **Settings → Backups**, close Atlas, then run Setup. Journals remain
under `%LOCALAPPDATA%\OblivionAtlas`. Keep a separate copy of the backup.
The previous v3.2.0 download remains available. Recovery can use the previous
app and a version-matched data backup; preserve newer data separately before
restoring. A backup cannot retain progress recorded after it was made.

## Qualification status

**NOT QUALIFIED for stable production promotion.** Physical second-PC pairing,
real-game shutdown/restart/reconnection and packaged frontend FPS/frame/network
qualification remain incomplete. Automated package checks and installer
compilation do not establish those integration results. This is a GitHub
prerelease; stable Check for updates may not offer it. Use the direct downloads.
