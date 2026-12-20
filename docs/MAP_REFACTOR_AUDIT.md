# Map refactor audit — Gate 00

Scope: isolated local development branch `refactor/map-engine`. This is the pre-refactor baseline observed on 2026-12-20 in the local Chromium browser at `127.0.0.1:8767`. No production or public repository activation is part of this branch.

## Architecture and dependency graph

```mermaid
flowchart LR
  App[App.tsx hash route and character] --> Map[MapPage.tsx Leaflet instance]
  Data[data.ts React Query] --> Map
  Map --> Uesp[UespTiles.ts detailed image overlays]
  Map --> Roads[Roads.tsx road and route controls]
  Map --> Live[OATE position poll]
  Data --> API[api.py]
  API --> Routes[routes.py markers and progress]
  API --> Fieldbook[fieldbook.py roads cache]
  API --> Terrain[terrain.py game texture tiles]
  API --> Art[art.py world map and symbols]
  Terrain --> Art
  Roads --> Fieldbook
```

`MapPage.tsx` owns the Leaflet map, raster selection, grid, city plans, location markers, player marker, camera, filters, and Map/List/Guide mode. `Roads.tsx` draws the extracted road graph, calculates routes and places its own controls and overlays. `UespTiles.ts` selects detailed tiles within the viewport. `data.ts` provides a 15-second React Query cache and the same-origin API wrapper. `App.tsx` supplies the selected character and remounts the map at route boundaries. `guide.css` contains the map's main layout, tools, markers, and overlays; `fieldbook.css`, `style.css`, and `theme.css` supply shared guide and theme styles. The backend serves marker rows from the catalog, cached road data from the fieldbook, world maps and icons from local game assets, and 1024px terrain JPEGs generated from installed DDS files. Terrain has a 20-entry memory cache and a serialized endpoint; there is no persistent local tile pyramid.

## Baseline browser observations

The temporary `?profile-map=1` browser probe used the Navigation and Resource Timing APIs, `PerformanceObserver` for long tasks, `requestAnimationFrame` intervals, DOM counts, and Chromium `performance.memory`. These numbers are one local run, not a statistical benchmark. The navigation `load` event can precede asynchronous map imagery and API completion.

| Cyrodiil detailed view | New tab | Reload in same browser |
| --- | ---: | ---: |
| Navigation `load` | 173 ms | 298 ms |
| Resource entries | 70 | 68 |
| Local resource transferred bytes | 1,229,028 | 387,786 |
| UESP tile requests | 28 | 28 |
| DOM nodes | 1,004 | 1,004 |
| Leaflet marker elements | 345 | 345 |
| Image elements / complete | 369 / 369 | 369 / 369 |
| Leaflet image overlays | 13 | 13 |
| Frame interval p95, 235–290 samples | 16.8 ms | 16.8 ms |
| Long tasks | 2, 103 ms total | 0 |
| JS heap used at sample | 16.8 MB | 25.6 MB |

The browser reports zero transferred and decoded bytes for the cross-origin UESP requests, so those byte totals cannot be inferred from this probe. Chromium's resource timing does not expose image decode duration. The frame samples mostly cover idle rendering, so they do not establish pan or zoom responsiveness. The first tab was new, but its browser disk cache may have been warm. A category change from all 338 results to Fort (53) replaced the marker set: 345 to 73 marker elements and 1,004 to 420 DOM nodes. Changing to Terrain created 16 terrain image requests immediately; all 16 remained incomplete after several seconds, while the parchment overview remained visible. This reproduces the reported delayed terrain overlay. The map currently calls `fitBounds` on search/category changes, which explains unexpected camera jumps.

## First implementation comparison

After the initial pane, culling and cleanup implementation, the same local browser view produced 20 marker elements and 361 DOM nodes at the regional camera. The viewport terrain view had one terrain image element and three total Leaflet image layers, compared with 16 terrain requests in the baseline terrain switch. Detailed UESP imagery remained at 28 live tile requests. The after sample had a 180 ms navigation load event, a 16.8 ms frame p95, one 51 ms long task and 21.9 MB reported heap. The marker and terrain counts are direct improvements in this view. Navigation and frame timings are close to the baseline and do not support a broad performance claim. Category filtering kept the same map transform and reduced the visible marker set to eight Fort markers. These measurements are evidence for the implemented layer and culling changes, not a final Gate 08 result.

## Source-level problems and priorities

1. Marker drawing now keeps stable visible records and culls outside the viewport. Adjacent-bin merging is still linear search over earlier bins. Same-coordinate locations can remain inaccessible at maximum zoom.
2. The map instance is removed and recreated when worldspace or Map/List/Guide mode changes. Camera state now persists per worldspace. Explicit Fit markers and route planning still intentionally move the camera.
3. Grid and city plan layers clear and rebuild on movement. The city plan loop returns on the first non-intersecting plan, skipping later visible plans.
4. Image, road, marker, route, and live overlays now use explicit panes with pointer behavior. Asynchronous UESP and terrain callbacks are guarded after cleanup.
5. The terrain endpoint serializes requests under one lock and computes a water mask from game records on first use. The frontend now requests only viewport tiles. A persistent disk tile pyramid and checksum invalidation remain to be investigated.
6. The road route effect no longer recalculates for unrelated visual visibility changes. The route engine now returns an empty path safely for empty or disconnected graphs. Canvas rendering and a worker remain unneeded until profiling demonstrates a need.

## Measurement limits and next gates

The probe can compare the same browser and map state before and after changes, but it cannot attribute image decode time or native image memory. Remaining work will validate camera, routes, controls, telemetry and paired-browser behavior across all requested worldspaces and transitions.
