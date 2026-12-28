# Oblivion Atlas v3.2.0 performance baseline

Status: `IN_PROGRESS` (read-only audit)

Captured: 2026-12-21 06:40 UTC

Commit under test: `80b782c9180eb5aa85f358035db2ff0d4d1449fd` (`v3.2.0`)

Host: Windows 10 Pro 64-bit, Intel Core i7-7700K @ 4.20 GHz, 68,640,698,368 bytes RAM.

Environments:

- Installed production desktop: `%LOCALAPPDATA%\Programs\Oblivion Atlas`, backend `127.0.0.1:8765`, `ATLAS_TEST_MODE=false`.
- Localhost development backend: `127.0.0.1:8767`, sandbox data `%LOCALAPPDATA%\OblivionAtlasSandbox`, `ATLAS_TEST_MODE=true`.
- The production journal was inspected read-only and passed SQLite `PRAGMA integrity_check` (`ok`); it contains two characters. No production database writes were made during this audit.

## Measured results

### Browser shell and map

Measurements used headless Edge 1280x800, a fresh page load with `?profile-map=1#locations`, then 10 seconds of observation. The existing `frontend/public/map-profiler.js` probe collected navigation, resource, frame, long-task, DOM, marker, layer and heap values.

| Metric | Installed production | Localhost | Notes |
| --- | ---: | ---: | --- |
| DOMContentLoaded | 134.5 ms | 143.5 ms | Browser navigation timing |
| page load event | 136.6 ms | 145.6 ms | Does not include all image decode work |
| resource entries | 80 | 80 | 48 local API/assets and 32 UESP map requests |
| local transfer on map load | 6,697,632 bytes | 6,689,787 bytes | UESP transfer was reported as 0 by the browser due to cross-origin timing policy |
| DOM nodes | 370 | 370 | After map settled |
| Leaflet marker icons | 25 | 25 | Visible marker layer at this viewport |
| Leaflet image layers | 17 | 17 | Terrain/overlay layers |
| images complete | 53/53 | 53/53 | Browser image elements |
| JS heap used | 16.38 MB | 16.36 MB | `performance.memory` at capture |
| frame interval p50 | 16.7 ms | 16.7 ms | Approximately 60 FPS |
| frame interval p95 | 16.8 ms | 16.8 ms | |
| frame interval p99 | 16.8 ms | 16.8 ms | |
| frames over 33.3 ms | 5 | 4 | During the 10-second sample |
| long tasks | 2 / 116 ms total | 3 / 189 ms total | Maximum task 60 ms / 69 ms |

The page made eight `/api/v1/oate/position` calls in the five-second resource sample. The other map calls were one each for health (three calls total), catalog manifest, characters, character summary, map manifest, Cyrodiil markers, roads, skin assets and marker symbols.

### Navigation memory sample

The map was opened, navigated to Overview, and opened again four times in one browser context. DOM and layer counts stayed at 370 and 17. Heap samples were 16.96 MB, 20.04 MB, 20.01 MB and 19.59 MB. This is a small retained increase after the first navigation cycle, not proof of an unbounded leak; a longer soak test is still required.

### API latency

Each endpoint was requested sequentially 20 times from Node 22 using the installed production backend. Values below are client-observed round-trip times.

| Endpoint | Median | p95 | Response bytes |
| --- | ---: | ---: | ---: |
| `health` | 1.46 ms | 1.89 ms | 181 |
| `catalog/manifest` | 2.91 ms | 4.07 ms | 5,402 |
| `characters` | 3.37 ms | 3.64 ms | 12,912 |
| `characters/{id}/summary` | 47.80 ms | 51.30 ms | 12,747 |
| `maps/Cyrodiil/markers` | 20.25 ms | 23.66 ms | 90,080 |
| `reference/roads` | 25.28 ms | 28.92 ms | 58,656 |
| `reference/directory` | 16.55 ms | 20.16 ms | 71,093 |

### Telemetry

The live map request was sampled ten times with a 200 ms delay between requests. Median latency was 514.6 ms and p95 was 569.2 ms. The backend process CPU counter increased from 181.64 seconds to 187.02 seconds during the sample, while its working set remained about 177.8 MB.

Source inspection confirms the cause: `backend/atlas/oate_live.py` performs process enumeration and calls `read_position()` on every request. `research/oate/telemetry/player_position.py` recomputes the complete executable Adler-32 checksum on every `read_position()` call. The frontend requests this endpoint every 500 ms. This is the clearest current performance bottleneck and is the first optimization candidate.

### Desktop process memory

At the time of capture, the installed desktop's bundled Python backend used approximately 177.8 MB working set and the WebView2 child used approximately 136.1 MB. These are point-in-time values, not a leak measurement.

### Database integrity

Both production and sandbox progress databases passed `PRAGMA integrity_check` with `ok`. Each contains two character profiles. No migration or write was performed for this audit.

## Reproduced bottlenecks

1. Telemetry is synchronous per client request and repeats executable validation. A 500 ms UI poll therefore produces roughly two expensive process/checksum reads per second per client.
2. The installed frontend directory contains four historical hashed JavaScript bundles and four historical hashed CSS bundles. `index.html` references only the current pair, but the stale files remain on disk because upgrades preserve generated guide content. This increases installed footprint and makes bundle-size totals ambiguous; it did not increase the current page's resource count.
3. The map makes 32 cross-origin UESP requests in the measured viewport. Their transfer size cannot be measured by the browser probe, so an asset-level network audit is still needed.
4. Character summary, roads and directory responses are materially slower and larger than health/catalog metadata. These are candidates for query-plan and caching inspection, not yet justified for schema changes.

## Not measured yet

- Cold executable launch to backend availability and WebView interactive time. The currently running desktop was not forcibly terminated for this audit because the launch timing command was blocked by the host process policy.
- Physical second-PC pairing, firewall and reconnect timing.
- A 30-minute map/navigation soak test.
- Browser memory outside Chromium's exposed `performance.memory` sample.
- Before/after optimization comparison.

## Gate status

`PROD-00` is `IN_PROGRESS`, not passed. This document records an actual baseline and reproducible bottlenecks. No optimization claim or production promotion is made from these measurements.

