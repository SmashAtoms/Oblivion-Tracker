# Full-artwork Windows RC download

Published: https://github.com/SmashAtoms/Oblivion-Tracker/releases/tag/v3.3.0-rc.1
Public API verification confirmed `draft=false`, `prerelease=true`, eight
uploaded assets, and tag source `dec22e0a1824bedf277ddc305199fbbdfa786822`.
GitHub's SHA-256 digests matched the local installer and ZIP. `/releases/latest`
still returned v3.2.0. The release is not a stable promotion.

Application/packaging source: `b0c60a58e88b8adfb437614694be163b3a5d46b0`.
Version: `3.3.0-rc.1`. Channel: prerelease. Stable promotion remains blocked.

Both installer and portable package include six guide directories and the
manifest-selected media: 1,143 portraits, 434 city/location images, 183 creature
images, 23 quest scenes and nine backgrounds. Portrait previews are also in
the People guide bundle. Creature and city archive bytes were verified against
the original size/CRC records. Each starter image has a SHA-256 entry in
`App/docs/ARTWORK_MANIFEST.json`.

Validation: backend suite 47 passed / 5 skipped; focused live/artwork tests 11
passed; frontend 3 passed; TypeScript/Vite production build passed; .NET 10.0.405
desktop publish passed. Full portable fresh-start check used production mode
with an empty journal and verified guide checksums, portraits, routines, all 23
category images, nine scene backgrounds and all 183 creature routes. Inno Setup
7 compiled the separate installer. Its contents come from the verified package
staging tree. The newly compiled installer was not installed over production.
Atlas and Setup are unsigned; only Microsoft's WebView2 bootstrapper has a
verified Microsoft signature.

The package allowlist excludes databases, game archives, saves, PDF caches,
user journals, backups and credentials. A scan of guide JSON/text found no
local username, character names or private profile ID. No generated artwork
or private user-data directories are committed to Git.

Installer: 627,592,492 bytes; SHA-256
`fda4386616004bdaf53d290f12d7edfaeeeec588957511a26c3998d7e0e3d20c`.
Portable: 656,110,176 bytes; SHA-256
`589b0d4fe44c6c3515e18f178d21bf5c17c3fe34202a864ee752ef5856ce1af2`.

New users must build their own Classic catalog; they do not receive the owner's
game data or character progress. Physical paired-device, real-game restart,
and packaged FPS/frame/network qualification remain outstanding. This report
does not assert those gates passed.
