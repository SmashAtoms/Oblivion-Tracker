[Phase 3 preview, tests and rollback](PHASE3_VALIDATION.md) • Experimental 0.3.0-pre on 5183. The instructions below cover the earlier implementation.

# Phase 2 validation • 0.2.0-pre

The historical Phase 2 build was index-KjlyZMdw.js with Companion-CVm4II2e.js. The ordinary development service retained index-BfO2TMbh.js and its existing listener on 5173 and 8767. The preview stayed on 5183. No publishing, game writes, production changes or desktop activation.

## Reproduction

From the isolated .local/release-source folder, use the existing Python environment in PowerShell. The hardware test requires the locally installed model. The browser test expects the default Hybrid setting and refuses a profile with persisted history enabled.

```powershell
$env:ATLAS_DATA=Join-Path $env:LOCALAPPDATA 'OblivionAtlasSandbox'
$env:ATLAS_TEST_MODE='1'
$env:PYTHONPATH='backend'
$env:PYTHONUTF8='1'
$env:TEMP=(Resolve-Path .local).Path
$env:TMP=$env:TEMP
../../.venv/Scripts/python.exe -m pytest -q --tb=short
../../.venv/Scripts/python.exe tests/companion/offline.py
../../.venv/Scripts/python.exe tests/companion/local_model.py
Push-Location frontend
node node_modules/vitest/vitest.mjs run
Pop-Location
node frontend/ai-review.mjs
node frontend/ai-chat-review.mjs
node frontend/ai-detail-review.mjs
node frontend/ai-bench.mjs 5183 idle
./tests/companion/resources.ps1 -Seconds 29
```

To measure concurrent inference, start the resource sampler and hardware script in separate local shells and run the map benchmark during generation. Use the preview build procedure in README. Leave production and regular DEV running independently.

## Evidence

* 231 Python cases passed, 5 skipped. A Starlette test client deprecation warning remains. There are 130 new cases in tests/companion/test_companion.py. The parameterized sets cover 36 NPC, 36 map and 27 quest scenarios plus 23 specific answer checks and 8 additional cases. These are deterministic assertions and integration tests, not 130 independent model quality ratings. No answer is accepted on length alone. Checks cover record titles, actions, values, disclosure boundaries, fact references, uncertainty, profile isolation, comparison, skill roles, stale telemetry, ambiguity, memory and failed runtime behavior. The forced GPU failure is a test double. Real CPU execution was measured separately.
* The first seven hardware questions were “I am a level 10 Khajiit battle mage.”, “What should I improve?”, “What about Conjuration?”, “Who can train me?”, “Which trainer is closest to my character?”, “Show me their location.” and “Do I need to join a guild first?”. The topic persisted through 7/7. Four answers used generated wording, two used checked fallbacks, one used direct Atlas evidence. The assistant identified Alberic Litte, requested a city without a verified exterior position, requested clarification for multiple locations and did not invent a guild requirement.
* In 14 hardware turns, 9 displayed validated model prose, 1 used neural intent resolution with a direct inventory result, 2 failed the wording check and 2 bypassed generation. A Stranger retained the correct subject for the address, protection and map. An initial rejected draft guessed the nearest trainer. The revised prompt withholds candidate names when the origin is missing. Some useful paraphrases are also rejected. No general factual accuracy percentage or independent human quality score is inferred. See [performance](PERFORMANCE.md).
* 22 Vitest cases, TypeScript and the dedicated Vite build passed. A large main bundle warning remains. Edge passed at normal and 150% scale for companion switching, pinning, resizing, minimizing and map preservation. Real Hybrid Edge tests verified pronouns, attribution, the actual focused Anvil map, history, stop, regenerate and a 390 px viewport. The read-only detail test opened Jauffre, Bruma Gate, Deliver the Amulet, Iron Longsword and Bound Boots and asserted the visible headings. Chat made zero external requests. The existing optional online map tiles attempted maps.uesp.net and were blocked during map testing.
* The Python socket audit observed zero DNS or external attempts during two temporary-store passes including Phase 2 Classic streaming and deletion. The model was run with --offline and local files. The audit does not instrument native child sockets. A disconnected-machine test remains open.
* Rollback testing verified all 4,242 saved file hashes, the backup and current SQLite integrity, identical normalized original preferences and no persisted chat rows. The sandbox serialized four new default preference fields. With ATLAS_CONVERSATION=0 the test host returned the old UI flag, rejected /chat with 404 and answered the legacy Jauffre question. No recovery data was copied over the working tree.

See [gate checklist](README.md). Below are historical Phase 1 results.

# Phase 1 DEV validation • 26 December 2026

The isolated checkout was on refactor/map-engine ec324a4. Its sign-in launcher runs a nested checkout at .local/release-source on release/v3.3.0-rc.2, revision 8a8ed52bbec2e7d9e48d1097545bc7976df75dbb. Both have configured remotes. No fetch, push, release, version, game, installer or startup edits. The main process retained loopback ports 5173 and 8767 and its original frontend index-BfO2TMbh.js. The isolated 5183 build uses index-PVublM9I.js and Companion-rAY_unS3.js. Its normal Atlas writes are rejected. Assets remain in .local/ai-dist. The working copy has unrelated existing changes, recorded in .local/ai-before.txt.

## Results

Python 3.12.16 and Node 24.24.0. Baseline 54 Python passes, 5 skips and 21 frontend passes. Final 101 Python passes, same 5 skips, one Starlette deprecation warning. 22 frontend passes, no skips. Typecheck and Vite build passed with bundler warnings about module directives and main chunk size. The v1 evaluation has 36 cases. DEMO profiles use disposable SQLite journals, real local Classic catalog and guide records. Tests cover missing inputs, ambiguous names, exact shrine sets, math, follow-ups, spoiler policy, memory and profile invalidation, interrupted index transaction, FTS fallback, simulated worker failure and cancellation, invalid files, rejected evidence and access boundaries. The actual inference gate remains blocked.

The offline Python test installed a socket audit hook before imports to reject DNS and non-loopback connections, with local Windows event-loop sockets permitted. Two ASGI test sessions, one temporary store, zero attempted external connections or DNS requests. First Jauffre lookup including index generation 271 ms, median 40.5 ms over 12. Reopened median 38.45 ms. This tests application networking, not an OS firewall or native model runtime. Browser routing denied off-origin requests. The AI page attempted none. The map attempted its pre-existing maps.uesp.net tile service. No system firewall changes.

Edge at 1280×800 and 1536×900 at 150% with synthetic labels, vitals and browser preferences tested all three themes, matching facts, serious dialogue, keyboard and minimize, drag, clamping, expansion and reset, character switching and disabling. Five cycles retained the same Leaflet element and pane transform at each scale. Escape previously closed the category pane and shifted the map 160 px. The focused widget now consumes it. Time from clicking the DEMO question to visible answer was 168 and 158 ms. Profile persistence and cross-persona equality also passed independently through the API.

## Performance

Three loads per condition. Median of the run metrics, 120 animation frames and 25 telemetry samples per load. Browser heap is approximate. CPU is browser task duration during sampling. Startup is page navigation to visible Leaflet container. Raw results are in .local/ai-final-*.log.

| Condition | Ready ms | Frame median / p95 ms | Telemetry p95 ms | Heap MB | Task ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5173 baseline | 401 | 16.7 / 17.0 | 16.1 | 18 | 71 |
| 5183 disabled | 305 | 16.7 / 16.9 | 15.1 | 24 | 51 |
| 5183 idle | 312 | 16.7 / 17.0 | 20.5 | 19 | 66 |
| 5183 rebuilding | 336 | 16.7 / 17.0 | 18.7 | 19 | 62 |

Frame p95 stayed inside 10%. Idle telemetry was 27% above baseline, indexing 16% above. The separate preview calls the original producer through loopback. Connection reuse reduced some overhead but run variance remained high. Idle p95 ranged 12.5–22.5 ms. The game was disconnected. The feed returned null timestamps, making its raw age meaningless. Live position accuracy, detailed map alignment, live gameplay load, long-term leaks, VRAM, inference speed and genuine cancellation latency remain unmeasured. No independent guarantee of full offline coverage for unrelated Atlas pages.

### Later connected sample

When the existing DEV feed became connected, 30 paired direct and preview requests 110 ms apart agreed on the cell in all 30 samples. Python HTTP p95 was 16.0 ms for each path and preview snapshot age p95 was 0.263 s. The exact winning CELL record supplied the interior name. Player identity was null, so the companion shows an unconfirmed observation and sample time. No private coordinates or profile records are saved in this report. This did not measure game performance, verify the actual room in game or repeat the in-browser frame benchmark under gameplay load.

## Reproduce

Run from the nested development source with preview active. Repeat the benchmark separately for 5183 off, idle and index. Do not run benchmarks concurrently.

```powershell
$env:ATLAS_DATA = Join-Path $env:LOCALAPPDATA 'OblivionAtlasSandbox'
$env:ATLAS_TEST_MODE = '1'
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:TEMP = (Resolve-Path .local).Path
$env:TMP = $env:TEMP
../../.venv/Scripts/python.exe -m pytest -q --tb=short
../../.venv/Scripts/python.exe tests/companion/offline.py
Push-Location frontend
node node_modules/vitest/vitest.mjs run
Pop-Location
./scripts/companion.ps1 -Build
node frontend/ai-review.mjs
node frontend/ai-bench.mjs 5173 base
node frontend/ai-bench.mjs 5183 off
node frontend/ai-bench.mjs 5183 idle
node frontend/ai-bench.mjs 5183 index
```

Manual follow-up checklist for a future connected game session

- [ ] Inspect a selected marker and filter, pan, change zoom, then open, pin, resize, close and reopen the companion. Check selected marker, layer, zoom, pan and scroll.
- [ ] Compare outdoor, indoor, loading and stale snapshots to the existing map. Confirm that null identity stays unconfirmed.
- [ ] Switch characters and saves while a real model responds. Verify cancellation, no prior answers, no orphan worker and no journal writes.
- [ ] Repeat measurements with the game connected and CPU inference active before considering GPU support.
- [ ] Inspect DEMO captures under .local/ai-home.png, ai-0-open.png through ai-2-open.png and matching -mini.png files. These files stay outside Git.
