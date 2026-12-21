# Oblivion Atlas V3.2.0

V3.2 restores creature photos in the Windows app by packaging the Python runtime's certificate trust file and accepting every verified creature photo filename, including NPC-named images. The live Classic player marker and follow control now run in the Windows app and use the same authenticated host feed on the paired PC. The app header and Windows title show version 3.2.0. Existing local guide files survive the installer upgrade.

V3.1 adds a native Windows window around the existing local Atlas application. The installer starts Atlas without a terminal or browser, adds a Start Menu shortcut, supports per-user upgrades and leaves journals under `%LOCALAPPDATA%\OblivionAtlas` when updated or uninstalled. A portable ZIP remains available.

The V3 source also expands quest and place guides, adds a creature and summon guide, and can preview and merge Classic Steam save information into a journal after a backup. Existing characters, notes and catalog files remain in the same data directory. The source development launcher uses a separate `OblivionAtlasDev` directory by default.

The installer includes a Microsoft WebView2 Runtime bootstrapper and uses it only when the runtime is missing. Internet access may then be needed once during installation. Atlas itself does not require a sign-in and works offline with locally available data. Optional guide sources and artwork are acquired on the user's own PC; this release does not include personal exports, game files, guide PDFs or third-party screenshots.

Before updating, create a backup in **Settings → Backups** and keep a copy outside the PC. Close Atlas before running setup. Use **File → Check for updates** to find later published versions. [Build, update and recovery instructions](https://github.com/SmashAtoms/Oblivion-Tracker/blob/main/docs/WINDOWS_DESKTOP.md).
