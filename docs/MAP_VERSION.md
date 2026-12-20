# Local map versioning

The map experience has an independent version identity exposed at
`/api/v1/maps/manifest`. It reports a semantic `map_version`, a SHA-256
checksum over the map UI, route planner, and map styling sources, and the live
player telemetry feature schema. The paired listener exposes the same endpoint,
so both PCs can verify that they are rendering the same map build.

The live player overlay is schema `0.1.0`, feature version `1.0.0`. It remains
external and read-only: the map stores no game coordinates and never writes to
Oblivion or its saves.

Map `0.4.0` added zoom-aware local city-plan overlays. The plans are bundled
almanac imagery positioned from the local Cyrodiil reference markers; they are
shown only at close zoom and can be toggled with **Hide city plans**.

Map `0.5.1` removes the experimental procedural raised-city canvas layer. The
map now returns to the clean terrain and optional bundled city-plan imagery;
there are no synthetic building shapes rendered over the map.

Map `0.6.0` adds a **Detailed** Cyrodiil layer using UESP's live raster tiles.
Tile bounds use UESP's published Cyrodiil worldspace extent
(-262144, -278400) to (262144, 245750), so roads, ruins and terrain line up
with our 4096-unit game grid and live player coordinates. Only visible tiles
are requested. UESP is credited on the map. The imagery requires internet on
each viewing PC; the local terrain and parchment layers remain available.

The frozen local `0.6.0` snapshot is stored in `.local/map-snapshots/` as a ZIP,
a JSON file with per-file SHA-256 hashes, and a `.sha256` file for the ZIP.
`tools/snapshot_map.py` creates the set and refuses to overwrite an existing
version. The archive includes map sources and the compiled frontend assets;
external UESP imagery and personal journal data are excluded.

Map `0.7.0` replaced the live player circle with a larger bronze and crimson
compass pointer. Its heading comes from successive read-only positions, with
small motion ignored and large travel jumps reset. The pointer keeps its last
direction while stationary. Position and context details are available by
clicking the marker; the always-visible marker label is removed. Both the
localhost and paired map use this same frontend code.

The paired listener keeps authenticated, read-only `/api/v1/*` access
forward-compatible. Once the second browser is paired, new map and catalog GET
routes from a local rebuild continue to work without changing the pairing code;
write routes remain explicitly allowlisted.

Map `0.8.0` adds the first map-engine refactor. Leaflet panes now give base
imagery, terrain, geography, exploration, roads, active routes, markers,
clusters, labels, player, selection and popups deterministic ownership and
pointer behavior. Location markers and game terrain are updated from the
viewport with owned cleanup. Camera position and zoom persist per worldspace.
The live marker is a gold and crimson directional triangle. The map remains
Leaflet-based and continues to use live UESP imagery without bundling it.

Map `0.8.1` adds safe empty and disconnected road graph handling and records
the route regression test in the local map snapshot.

Map `0.8.2` exposes the compiled frontend checksum and a People routines
checksum in the manifest. The primary page and paired listener use the same
manifest and the paired routine endpoint verifies each profile filename hash
before serving it.
