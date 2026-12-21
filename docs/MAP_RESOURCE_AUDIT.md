# Map resource audit

This audit uses the v3.2.0 browser capture recorded in
`docs/MAP_REFACTOR_AUDIT.md` and the current map source. It is an inventory of
what the browser requested; it does not treat the external UESP byte count as
known when Chromium reported zero transfer bytes for those cross-origin
requests.

| Resource | Type | Transfer / decoded | Duration | Cache status | Frequency | Immediate? | Classification |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| `/api/v1/maps/manifest` | local JSON | 0.8 KB / 0.8 KB | browser capture timing not retained | no-store | once per map mount | yes | Essential map data |
| `/api/v1/maps/{world}/markers` | local JSON | measured in API baseline as part of the 6.7 MB capture | browser capture timing not retained | no-store | once per world/filter | yes | Essential map data |
| `/api/v1/reference/roads` | local JSON | measured in API baseline | browser capture timing not retained | no-store | once when Roads is enabled | no | Road and route data |
| `/api/v1/art/terrain/{world}/{x}/{y}` | local JPEG | 1024px generated tile; size varies by terrain | browser capture timing not retained | private, max-age=3600 | viewport-cull, reused per key | no in Detailed mode | Visible map imagery |
| `maps.uesp.net/obmap/...jpg` | external JPEG | transfer unavailable to this probe; 28 live requests | browser timing unavailable | governed by UESP | viewport-cull, replaced on move/zoom | no in Terrain mode | External imagery |
| Leaflet marker icons | local/static image or SVG | included in application bundle | browser capture timing not retained | build-dependent | reused by visible markers | yes for visible locations | Marker artwork |
| `index-*.js`, `index-*.css` | hashed static assets | inventory depends on build | browser capture timing not retained | immutable after this checkpoint | once per browser cache miss | yes | Shared application assets |
| optional guide/reference endpoints | local JSON | not loaded by the map route | not requested in map capture | no-store | only when a guide is opened | no | Optional overlays |

Baseline counts were 370 DOM nodes, 25 visible markers, 17 image layers, 80
network resources and approximately 6.7 MB local transfer. The capture also
reported 32 cross-origin UESP requests, but no reliable cross-origin transfer
size or decode duration. Terrain mode previously created 16 requests before
viewport culling was applied; the optimized capture created one visible
terrain image and three total Leaflet image layers.

## Findings

The largest actionable transfer was local JSON and generated terrain/API
responses, not Leaflet itself. UESP imagery is third-party and remains subject
to its cache and media policies. The map already performs viewport culling and
deduplicates visible tile keys. The safe next improvements are response
compression for text, long-lived caching for content-hashed application
assets, and retaining catalog/version checks for invalidation. No external
imagery was copied into the repository.

## Phase 2B candidate checks

The rebuilt frontend produced a 635.43 KB JavaScript bundle and 134.83 KB CSS
bundle; Vite reported gzip sizes of 197.39 KB and 34.93 KB respectively. The
isolated server returned `Content-Encoding: gzip` for road JSON and the
immutable cache header for the hashed JavaScript asset, while terrain JPEGs
remained uncompressed. A packaged candidate started with `ATLAS_TEST_MODE=false`
and returned HTTP 200 for the map manifest, Cyrodiil markers and roads using
the sandbox catalog. No packaged-browser FPS or end-to-end transfer capture was
available, so the 30% map-transfer target remains unclaimed.
