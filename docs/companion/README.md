[Phase 3 preview, tests and rollback](PHASE3_VALIDATION.md) • Experimental 0.3.0-pre on 5183. The instructions below cover the earlier implementation.

# Phase 2 • conversational engine 0.2.0-pre

[Open the isolated preview](http://127.0.0.1:5183/#atlas-ai) in a fresh tab. Hybrid is the default when weights are present. The local model loads for an eligible turn, then releases resources. Some turns go directly to Classic. Each response identifies the route actually used. Expand Sources to inspect the record or underlying projection. Companion settings control the device, resource profile and optional conversation history. No production release was created.

Try “Who is A Stranger?” → “Where can I find him?” → “What happens if he dies?” → “Can you show me where he is?” Click Show on map to focus the documented entrance. Try the seven-turn battle mage example in [validation](VALIDATION.md) in a new chat. Switch companions while keeping the same thread. Switching disclosure levels starts a separate thread. Hints is the initial level. Full knowledge requires confirmation.

## Resumable Phase 2 checklist

- [x] **Gate 9 · Neural readiness** (passed) — Installed approved Qwen3 4B Q4_K_M and llama.cpp b13724 only. Actual CPU and Vulkan generation returned grounded answers. See MODELS.md and PERFORMANCE.md.
- [x] **Gate 10 · Conversational memory** (passed) — Seven-turn DEMO, A Stranger pronouns, character/save and disclosure boundaries, session reopening, regeneration, theme switch and explicit deletion tested. Bounded to 40 turns per session.
- [ ] **Gate 11 · Hybrid retrieval** (partial) — Real Vulkan synthesis grounded in People guide and map. Neural inventory paraphrase retrieved the correct journal. Indexed and structured retrieval tested. Two trainer drafts rejected. No dense vector comparison or comprehensive semantic accuracy audit.
- [ ] **Gate 12 · Character intelligence** (partial) — Two sandbox profiles read without profile edits. Seven-turn Khajiit build and training flow tested. Equipment, guild rank, complete attributes and live identity remain unavailable.
- [ ] **Gate 13 · Application integration** (partial) — Edge opened the focused Anvil entrance on the existing map. Automated tests cover read-only quest, NPC, marker, seller, trainer and weapon records. Required-NPC and quest failure coverage is incomplete. Edge also verified Jauffre, two quests, Iron Longsword and Bound Boots.
- [x] **Gate 14 · Chat experience** (passed) — Edge verified Hybrid streaming workflow, reloadable history, stop, regenerate, sources, narrow layout, map focus, three switchable companions and retained widget controls. Hardware test exercised all three personalities. Validated sentences stream, raw tokens remain private.
- [ ] **Gate 15 · Performance qualification** (partial) — Measured 11 Vulkan synthesis calls at 78.58 tokens/s median and CPU at 8.68 tokens/s on an NPC answer. Map interval p95 16.8 ms. Oblivion nearly idle. Active gameplay frame impact remains unmeasured.
- [ ] **Gate 16 · Validation and rollback** (partial) — 231 Python passed, 5 skipped. 22 frontend passed. TypeScript and Vite passed. 130 added checks, 14 hardware turns, browser and ASGI offline checks. 4,242 checkpoint hashes and SQLite integrity verified. Disabled-flag rollback verified. No destructive restore, air-gap or active gameplay qualification.

[Audit](PHASE2_BASELINE.md) · [Architecture](ARCHITECTURE.md) · [Models](MODELS.md) · [Memory](CONVERSATIONAL_MEMORY.md) · [Retrieval](RETRIEVAL_ENGINE.md) · [Relationships](ENTITY_RELATIONSHIPS.md) · [Character context](CHARACTER_CONTEXT.md) · [Performance](PERFORMANCE.md) · [Tests](VALIDATION.md) · [Recovery](ROLLBACK.md)

The following Phase 1 notes describe the legacy interface available with the conversation flag off. The Phase 2 documents above supersede its model, testing and history status.

# Phase 1 • Classic development preview

[Open the companion](http://127.0.0.1:5183/#atlas-ai). The dedicated preview reads the existing DEV catalog, guides and journal. It writes companion data only. Edit your journal on [regular DEV](http://127.0.0.1:5173/). The preview rejects journal changes.

## Start, test and stop

Use PowerShell from the isolated checkout’s **.local/release-source** folder. Leave normal DEV running for shared telemetry. Start the compiled preview with `./scripts/companion.ps1`. To rebuild after edits, run `./scripts/companion.ps1 -Stop`, wait for 5183 to close, then run `./scripts/companion.ps1 -Build`.

1. The demonstration link enables the feature for this browser unless explicitly disabled. Ordinary first visits default off. Check **Enable Oblivion Atlas AI** in Settings, then choose the new left menu entry. Switch between The Elder Scroll, Sheogorath and The Watcher without losing the current conversation.
2. Check **DEMO leveling**. Ask “Can I raise Endurance without leveling?” then “Show the math” and “What if I train Heavy Armor first?”. Try “What about my build?” or enter “Compare Endurance, 9 major gains, 8 Endurance gains, Block minor, Heavy Armor major” with your own values.
3. Ask “Who teaches Restoration near Chorrol?” then “Show the closest eligible one.” Try “Restoration trainer rank 35 near Chorrol”, “Anga”, “Who is Jauffre?”, “Which Daedric shrines can I do at my level?”, “Exclude completed quests”, “My inventory”, “My active quests” or “Where am I?”. Open Sources. Turn off **Hints only** and confirm to see quest details, full profile links and imported excerpts.
4. Pin to follow navigation or use the round icon over the map. Alt+Shift+I toggles the widget. Choose J, U or Off in companion settings. Escape dismisses the focused widget. Drag the grip, resize the corner or reset position. The position indicator samples the shared feed on demand. Click the timestamped position to refresh it. Unconfirmed positions are never bound to a profile.
5. Companion settings control serious dialogue and optional history. Up to 12 turns are retained per character, scoped by edition, snapshot, save and spoiler mode. A new scope replaces the previous persisted conversation on the next saved turn. Clear removes that character’s chat. Forget also resets preferences.
6. Disable in Atlas Settings to unmount the widget and cancel pending requests. No companion polling, inference or indexing starts when disabled. Stop the dedicated preview with **-Stop** and return to 5173 for ordinary DEV. To remove optional data after stopping, back up and move only `%LOCALAPPDATA%\OblivionAtlasSandbox\companion-v1` out of the sandbox. index.sqlite is regenerable. memory.sqlite contains preferences, history and packs. Models are separate.

## Architecture

```mermaid
flowchart LR
 Page[AI page and floating widget] --> Local[Loopback preview]
 Local --> Profile[Check character, save and catalog]
 Profile --> Providers[Read-only provider registry]
 Providers --> Records[Classic journal, catalog and guide index]
 Providers --> Math[Classic rules]
 Providers --> Position[Shared DEV snapshot]
 Providers --> Result[Typed facts and allowed actions]
 Result --> Render[Local answer]
 Result -. optional .-> CPU[CPU worker]
 CPU --> Validate[Accept existing IDs only]
 Validate --> Render
 Render --> Theme[Selected theme]
```

The UI loads once outside the map. The preview reuses Atlas read routes and local token checks. It rejects pairing, forwarded peers, foreign origins and journal mutations. The existing telemetry producer lives in the other DEV process. Keep the preview on loopback with proxy headers disabled. The map’s optional online tiles remain separate.

## Resumable checklist

- [x] 0. Verified RC2, hashes, sandbox and baseline.
- [x] 1. Flagged calculation and search, contracts, navigation and shared widget.
- [ ] 2. Three themes tested. Replace substitute artwork when the original sheet becomes available. Current portrait comes from the local People guide, SVGs from written direction.
- [ ] 3. Character, save, guide, services and hours, journal, locations and shared position connected. Expand routines, relationships, quest stages, live identity and interior routing. A connected feed matched the producer for 30/30 cells. Verify the actual in-game location separately.
- [ ] 4. [Coverage and extensions](EXTENSIONS.md). Whole-index rebuilds on changes. More mechanics and incremental updates remain.
- [ ] 5. **Blocked** pending trusted GGUF and compatible runtime. See [setup](MODELS.md). The experimental adapter selects sources only. Free-form neural dialogue is unimplemented.
- [x] 6. Trainer extension, opt-out test, example JSON pack and four extension paths.
- [ ] 7. [Measurements and tests](VALIDATION.md) cover the documented subset. Investigate telemetry p95 with a connected feed and evaluate a real model.
- [x] 8. Dedicated build, screenshots, rollback and evidence recorded.

Changed paths include frontend/src/App.tsx, frontend/src/features/companion/, frontend/tests/companion.test.tsx, frontend/ai-review.mjs, frontend/ai-bench.mjs, backend/atlas/companion/, tests/companion/, scripts/companion.ps1, docs/companion/ and docs/gates.json. The prior App.tsx and change list are in .local/ai-before.tsx and .local/ai-before.txt. Preserve concurrent work when reviewing diffs.
