# Phase 3 validation • 0.3.0-pre • 27 December 2026

**Development only.** [Open the companion](http://127.0.0.1:5183/#atlas-ai). Refresh the page after the host switch. Production promotion remains blocked. The restored host runs atlas.companion.preview, with sandbox profiles, the conversation engine and Phase 3 enabled. Final GET checks returned 200 for the page, companion script and CSS. The page references index-B6Eh86m6.js, with Companion-CmDrW_Js.js and Companion-BmzUT-wY.css. The 5173 and 8767 listeners retained PID 13028. No production, GitHub, game or personal journal writes were made by the tests.

The evidence directory below is .local/phase3-20261226-01 under the isolated .local/release-source checkout. Keep it private. See [Phase 3 audit and frozen criteria](PHASE3.md) and [gate ledger](../gates.json). The earlier research checksum and source audit stand. The resume used the existing artifacts, including the original baseline and soak. It did not rerun research verification.

## Five-minute test

1. **0–1 min**  Choose Hybrid, then Guided, in a new chat. Ask “Why is Azura ignoring me?” Check the offering, time window, source details and route actually used. A first call can take several seconds.
2. **1–2 min**  Say “I’m level 2 and have the dust.” Then ask “Can I buy it instead?” A statement in chat should leave the journal alone. The answer should distinguish possible sellers from current stock.
3. **2–3 min**  Ask “Show me where that is.” Choose “Ogier Georick” and open the entrance. Return to Atlas AI. Change companion and check that the thread remains. To try a reward question, select Full knowledge with confirmation and ask “Back to Azura. What do I get?” Changing disclosure starts a separate thread. Start in Full if testing the exact six-turn sequence below.
4. **3–4 min**  In a new chat, ask “How do I beat a Frost Atronach?” Check fire advice, the distinction from a summoned spell, and the creature profile.
5. **4–5 min**  Ask “Is Vilvarin worth clearing?” and “How many recharge stones are left?” Look for Vilverin, the entrance and a distinction between placements and what remains. Try Hints in a new thread. Use Report issue only if you want to store local feedback.

## Results and evidence

| Measure | Earlier result | Latest result | Interpretation |
| --- | ---: | ---: | --- |
| Searchable records | 7,643 | 8,174 | 125 creatures, 405 spells, one skill added. 629 eligible tracking entries stay separate. |
| Pilot top five | 12/30 | 30/30 | 18 paired gains and zero losses. Visible lexical set. |
| Azura journey in Edge | Second turn failed in both modes | 6/6 Classic and 6/6 Hybrid | Verified shop entrance, return and reward route. |
| Warm Vulkan first sentence p95 | 3.829 s | 3.376 s | 11.8% faster. Five warm turns per version. |
| Warm CPU first sentence p95 | 12.773 s | 9.687 s | 24.2% faster. Five warm turns per version. |
| Warm Vulkan total p95 | 3.808 s | 4.135 s | 8.6% slower to complete, including paced text. |
| Warm CPU total p95 | 12.754 s | 10.380 s | 18.6% faster. |
| Matched checked fallbacks | 8/12 | 0/12 | Observed modes only. Necessity needs review. A separate seller follow-up still fell back. |

### Completed regression checks

- **Python** 277 passed, zero skipped in 13.16 s, including 41 Phase 3 checks. One Starlette/AnyIO deprecation warning. See pytest-final.log and phase3-final.log. The initial 262 passes and five skips were superseded. The five catalog integration tests use copies of the sandbox catalog and synthetic characters in temporary directories, with in-process TestClient requests. No production listener was used.
- **Frontend** 22/22 Vitest cases across six files, including map tests (all-front.log). TypeScript and staged Vite build succeeded (build-contrast.log). The main chunk still exceeds the Vite advisory size. The initial served bundle lacked feedback. After bringing it up to date, the last change to the delivered interface was the chat background contrast correction.
- **Offline and rollback** Two DEMO passes per switch setting with a Python audit hook. Zero DNS or outbound attempts. Phase 2 chat, pronouns, settings, history and deletion exercised with Phase 3 off. Phase 3 streamed deltas matched final text. Consent refusal, saved feedback, disclosure filtering, withdrawal confirmation and deletion also passed (offline2.log, offline3.log). Edge blocked external requests. The chat test observed none before map navigation. The existing map attempted maps.uesp.net tiles, which were blocked. This does not certify a disconnected basemap or an OS-level air gap.
- **Browser** Edge on disposable DEMO profiles. chat2.log covers real Vulkan follow-up, source expansion, history, Stop, Regenerate, phone layout and Abandoned House focus. details.log covers Jauffre, Bruma Gate, Deliver the Amulet, Iron Longsword and Bound Boots. widget.log covers all three themes, drag, pin, resize, minimize, expansion, map continuity and profile switching at device scale 1 and 1.5 with intercepted settings. access-final.log covers keyboard, focus return, reduced-motion preference, opt-in report/export/withdrawal, Full to Hints, regeneration, creature and entrance links, popup and profile separation. Panel and log overflow measured zero at 360, 768 and 1440 px in the full view, plus 360 and 1440 pinned. The last CSS-only build was retested for these controls and map frames. Other browser checks preceded that overlay change.
- **Contrast** For normal text, the lightest edge of the overlay over white gave a conservative minimum of 3.94 to 1 across five sampled foreground colors. A darker overlay raised the minimum to 5.27 to 1. See contrast.json and contrast-final.json. This calculation covers the sampled palette, with no independent readability assessment.
- **Soak recovered** soak.jsonl ended at 1,800.0 s. Consecutive IDs 0–138, 139/139 expected-substring matches, 127 Classic and 12 real Qwen Vulkan plans. Stored display history capped at 40. Retrieval median/p95/max 17.39/29.90/50.53 ms. Total median/p95/max 670.3/3,646.1/9,905.7 ms. This cycled one six-turn script on the earlier journey build. Hybrid ran every twelfth turn, always the opening question. It gives no general factual accuracy or leak guarantee.

### Failures and corrections

| Original observation | Disposition |
| --- | --- |
| Phase 2 lost Azura after the level statement (before.log, beforeHybrid.log) | Both complete flows pass in classic-final.log and hybrid-final.log. |
| Jaufre and workplace missed in the first 28/30 expanded pilot | Bounded fuzzy lookup and reverse workplace relation now put both first. A broad job match also misrouted The Unfortunate Shopkeeper. Narrower matching restored both quest prompts. Three direct regression tests assert answers, evidence and routes. |
| Browser report submission returned Field required | Typed the FastAPI body as Report. Added HTTP consent, export-scope and deletion regression coverage. Edge saved, exported and withdrew the note. |
| Import cancellation stub failed before signaling | The importer already passes directory. Updated only the test double and asserted the default. extra.log records the failure, extra-cancel.log and pytest-final.log the pass. |
| “Where can I find him?” produced a checked fallback | Real Qwen selected card 1 from a single-card list. The validator rejected it and kept the map link. Follow-ups now send explicit zero-based keys. Real rerun chose 0. A deliberately invalid simulated selection remains rejected. |
| One browser script timed out after switching disclosure | It submitted before the new state was ready. Wait for the Full response and enabled Send button. Both modes then passed unchanged content checks. |
| Hybrid seller selection rejected | **Still reproducible.** Five of six final Hybrid plans accepted. The third turn used checked Atlas text and retained seller links. This passes safe fallback behavior and fails an all-neural interpretation of that sequence. |
| Telemetry freshness in soak | **Unusable.** 69 null and 70 epoch-scale age values. No evidence of a bound, fresh player stream. No valid gameplay or telemetry regression conclusion. |

### Retrieval and language quality

qual.log, first-pass.log, first-lexical.json and lexical.json compare the same 30 targets against the selected catalog. Intervals are descriptive Wilson 95% limits. The probes share entities and were visible during tuning. These are retrieval tests, separate from whole-answer tests.

| Branch | Hit@5 | 95% interval | MRR@5 | p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Prefix | 9/30 | 16.66–47.88% | .278 | .71 |
| Existing lookup | 12/30 | 24.59–57.68% | .400 | 67.72 |
| Aliases + lookup | 20/30 | 48.78–80.77% | .622 | 62.61 |
| Weighted | 28/30 | 78.68–98.15% | .889 | 2.05 |
| Expanded | 30/30 | 88.65–100% | .939 | 2.50 |

All 8,174 full-scope IDs ranked first. The point estimate exceeds 95% on this pilot. Its lower confidence bound falls below 95%. Six dedicated ambiguous inputs gave the required choices or clarification without destinations (6/6, Wilson 61–100%). The broader ambiguity target remains open. The optional dense comparison remains unmeasured because no separate encoder was approved or installed.

- **Direct Atlas** 90/90 scripted combinations (10 cases × three voices × three disclosure levels), 225 turns, 168 eligible action targets and retrieval p95 24.62 ms. Checks included required text, selected forbidden terms below Full, card references and server-side destination eligibility. They did not click 168 links or grade every clause. See matrix.json.
- **Visible development inputs** 120 exercised, p95 20.18 ms, zero flagged missing match or unexpected route categories. This is coverage. Content grading remains open. dev-locked.json SHA-256 3107b008404cf992adc851a99b9cc55dc902c8b1facd0fabdeeaefccb0811d3c.
- **Provisional transfer** 100/100 start/giver checks from two templates across 50 disjoint quest families. Author-visible, correlated and reused after correction. provisional-locked.json SHA-256 55759eada90c2f2f3f7981196835a1156614a3c97b06fd206b2938f96061c488. An independently labeled, unseen set is still required.
- **Simulations** Pytest injects invalid model plans, changed claims, missing runtime and cancellation. These cases test rejection and scope. No simulated response is counted as real inference.

### Real hardware and sample conversation

Qwen3 4B Q4_K_M via llama.cpp b13724 on the Windows i7-7700K and GTX 1080 Ti. Each browser run asked the same three questions twice per device with a fresh chat each time. Phase 2 measurements were retained. Phase 3 ran twelve actual generations. New-chat performance preceded the follow-up-only indexing fix and final CSS adjustment. The worker reloads per turn. First GPU includes initial validation costs. CPU runs second with caches already primed. Each row shows the first call or five warm medians, in milliseconds except decode rate. First output and load are runtime timings. First text and sentence come from a DOM observer after submit. Total comes from server timings. The clocks have different origins.

| Version/device | Sample | Load | Model output | Visible text | Sentence | Total | tokens/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 Vulkan | First | 577 | 2440 | 8126 | 8126 | 8106 | 81.80 |
| 3 Vulkan | First | 645 | 3188 | 8668 | 8915 | 9669 | 71.92 |
| 2 Vulkan | Warm | 627 | 2695 | 3388 | 3388 | 3407 | 73.50 |
| 3 Vulkan | Warm | 595 | 2454 | 2997 | 3271 | 4006 | 70.03 |
| 2 CPU | First | 3673 | 5892 | 13348 | 13348 | 13323 | 5.20 |
| 3 CPU | First | 4176 | 6221 | 8658 | 8911 | 9666 | 8.43 |
| 2 CPU | Warm | 3888 | 6022 | 10346 | 10346 | 10328 | 8.28 |
| 3 CPU | Warm | 4314 | 6430 | 8854 | 9105 | 9862 | 8.49 |

Warm p95 retrieval was 96.46 ms Vulkan and 22.60 ms CPU. First Vulkan sentence was 789 ms slower on the initial call. Warm paired changes in sentence time ranged from −577 to +450 ms Vulkan and −3,269 to +1,024 ms CPU. The 150 ms retrieval and 10% sentence regression limits held in this sample. Nearest-rank p95 is the maximum of five. Two of five warm pairs slowed on each device. These runs cannot support tight confidence limits for tail latency. See perf2.jsonl, perf3.jsonl and timings.json.

Across 358 resource samples, device-wide peak GPU usage reached 100% and memory 6,335 MiB. Peak llama working set was 4,779 MiB (233 samples), peak normalized CPU 38.7% (221 samples). No game process measurements. frames-warm.log recorded 480 Edge frame intervals each on a stationary map with the widget open, idle and during a 3.60 s Vulkan response. Both had median 16.7 ms and p95 16.8 ms. The map pane transform stayed fixed. The first 300-frame trial covered only part of cold startup. Neither trial measures game FPS.

**Actual Full conversation** from hybrid-final.log, with selected excerpts. Qwen chooses permitted Atlas clauses and control order. The app supplies facts, wording and links. Checked fallback is direct Atlas output.

| User | Displayed excerpt | Path |
| --- | --- | --- |
| Why is Azura ignoring me? | Bring one Glow Dust at level 2 or higher. Activate the shrine at 5–7 am or 5–7 pm in game. | Vulkan plan |
| I’m level 2 and have the dust. | Your stated level meets the requirement. Try 6 am or 6 pm in game. | Vulkan plan |
| Can I buy it instead? | Try Ogier Georick at The Main Ingredient or Claudette Perrick at The Gilded Carafe in the Market District. | Checked fallback |
| Show me where that is. | Which seller do you mean, Ogier Georick or Claudette Perrick? | Vulkan plan |
| Ogier Georick | Ogier Georick works at The Main Ingredient in the Imperial City Market District. | Vulkan plan |
| Back to Azura. What do I get? | You receive Azura’s Star, a reusable soul gem. | Vulkan plan |

## Implementation and source boundaries

- **Index** backend/atlas/companion/graph3.py and terms3.json build a separate immutable SQLite generation. .local/ai-knowledge/current.json records Classic build 1510065, ordered plugins, importer classic-1.1, input hashes, coverage and exclusions. The index SHA-256 is b17bb9a147c15a9fc60c7b0d1d147b0949b737bdc3c9f361432f12303e359322. Snapshot 670b28e34f174a4fc6d60b2c1c89510aaccadb0c7ee0bca996ed377872838873. The previous pointer identifies Phase 2. No index rebuild is needed for the restored preview.
- **Scope and evidence** 6,996 catalog entities and 629 tracked opportunities are distinct from search rows. Baseline labels had 6,695 distinct lowercased names and 499 collisions. Nodes retain typed IDs and source/plugin fields. FTS5 words provide title, aliases and body. Edges encode source, relation, target, reference, disclosure and condition. The 93 references carry source locators and applicable revisions or hashes. Local definitions stay private. UESP contributor revisions are recorded under CC BY-SA 2.5. Prima entries are private page locators. No redistribution or training. Unmatched creatures, non-player spells and unreviewed packs are excluded from the sidecar.
- **Reasoning** journey.py and topics3.py combine scoped typed focus, curated branches, bounded relationships, original providers and calculations. Seven traversal tests cover Azura sellers and reward, fencing, book recipient, tower access, training and statue quest. Conditions can be true, false or unknown. Coverage varies by branch. For Vilverin, 1,393 winning references across four cells yield 20 placed Welkynd Stones and one Varla Stone. The guide counts 21 and two. The source scopes differ. Neither establishes what remains. Frost Atronach level evidence also conflicts.
- **Contracts** contracts.py, checked.py and preview.py preserve NDJSON v1. The model selects a fact and bounded card/action indexes. The server verifies the scoped result, resolves eligible targets again on click and streams approved wording only. Invalid selections yield checked Atlas answers when possible. Diagnostics distinguish direct, interpreted and rejected answers. The frontend changes are in Companion.tsx, Review.tsx, types.ts and companion.css. scripts/companion.ps1 stages the build before replacing the entry page.
- **Storage** memory.py keeps the Phase 2 table and adds Phase 3 to the scope digest. Owner, snapshot, save, disclosure and thread partition chats. Request IDs bind prior actions. Remember is opt-in. feedback.py stores consented reports separately in companion_review_v3 with owner, report ID and JSON. Reports include issue, correction, disclosure, basis, evidence references and diagnostic. Free text may still contain private information. Export and withdraw from settings. Deleting all feedback requires confirmation and covers that character across disclosure levels. Accept a correction only after checking evidence and adding a regression. No automatic learning or weight change.

## Gates and release decision

| Gate | Status | Evidence or remaining work |
| --- | --- | --- |
| AI17 Knowledge audit and expansion | passed | Prior source audit and 14 digests retained. 7,643 original docs, 8,174 sidecar nodes, 2,297 edges. Exact IDs and SQLite integrity checked. Vilverin counts remain source-specific. See PHASE3.md and restore.json. |
| AI18 Terminology and conversation | partial | Six ambiguity regressions passed with no destinations. Both corrected lookups, the shopkeeper quest, Azura return and A Stranger follow-up passed. Broader ambiguity and unavailable equipment or live identity remain open. |
| AI19 Retrieval experiment | passed | Lexical pilot improved from 12/30 to 30/30 top five with 18 gains and zero losses. All 8,174 full-scope IDs ranked first. Provisional only. No approved dense encoder. See qual.log and lexical.json. |
| AI20 Conditional knowledge graph | partial | Seven graph paths tested, including missing conditions and disabled plugin. 90 scripted cases. Limited hand-curated paths, no exhaustive branch or save-state proof. See test_phase3.py and matrix.json. |
| AI21 Structured response contracts | passed | Bounds, mutation, click scope, rejection, cancellation and stream checks passed. Qwen chose a nonexistent card in one follow-up. Explicit indexes corrected it and test_followup_indexes_and_bounds guards rejection. Seller fallback preserved controls. See chat2.log and hybrid-final.log. |
| AI22 Interactive response components | partial | Edge covered three widths, feedback, keyboard, history, map return, disclosure, three themes and five detail routes. 168 host destination checks. Independent readability and full route review outstanding. |
| AI23 Feedback and learning | passed | HTTP body binding corrected. DEMO consent, scope, export, withdrawal and deletion passed. Pending review only. No training or automatic fact changes. See offline3.log and access-final.log. |
| AI24 Conversational quality | partial | 120 visible prompts exercised. 90/90 scripted combinations and provisional 100/100 quest checks. No independent blind set, factual-clause or readability sign-off. |
| AI25 Performance and regression qualification | partial | 277 Python and 22 frontend passed. 139/139 soak checks. Warm first-sentence p95 improved on CPU and Vulkan in a small paired sample. Telemetry age unusable. Gameplay, broad fallback and accuracy thresholds remain unverified. |
| AI26 Recovery and handoff | passed | 4,272 copies verified in disposable storage, journal and preferences compared read-only. Both engine flag settings exercised with DEMO. No live restore. See restore.json, offline2.log, offline3.log and docs/companion/PHASE3_VALIDATION.md. |

AI11, AI12, AI13, AI15 and AI16 remain partial. A passed engineering check applies only to the stated scope. Mandatory release review is open.

**Pending** Collect trustworthy telemetry age and matched player-operated outdoor, interior and combat trials with inference disabled and enabled. Aim for three five-minute runs per condition. Evaluate the 5% median game FPS and 10% p95 frame-time limits. Check disconnected map behavior and the remaining seller rejection. No separately approved encoder is available.

**Independently unverified** Freeze a new independent set of 100 or more unseen questions, including ambiguous cases. Review each factual clause, required uncertainty, spoiler and character boundaries, actual destination and unnecessary fallback. Score the 95% retrieval and clarification thresholds, 98% clause support, zero critical errors or leaks, all rendered routes, 25% relative unnecessary fallback reduction and median readability of 4/5. The visible fixtures and smoke tests cannot establish these rates.

## Recovery and handoff

The checkpoint remains at .local/phase3-20261226-01/checkpoint. SHA-256 of sha.json is 107ca4fde77f38ad2598c34367a55dbd777a305b0835dc64c2194026aef3509d. A disposable restore matched all 4,272 files including original index-KjlyZMdw.js. SQLite integrity and foreign keys passed for restored and sandbox databases and the active sidecar. Original preferences, packs, history, conversations, character rows, progress, journal history and 7,643 index documents compared equal at check time. MapPage.tsx, MapPlan.ts, BuildingIndex.ts and UespTiles.ts matched the checkpoint. No production or live data restore. See restore.json.

To return to Phase 2, finish any active response first. Run the following from the isolated .local/release-source directory in PowerShell. Restarting loses volatile chats. Leave the old checkpoint and any later user edits intact.

```powershell
./scripts/companion.ps1 -Stop
Start-Sleep -Seconds 3
if (Get-NetTCPConnection -LocalPort 5183 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Wait for the preview to close before restarting.'
}
$env:ATLAS_CONVERSATION='1'
$env:ATLAS_PHASE3='0'
./scripts/companion.ps1
```

Refresh the preview. Repeat with ATLAS_PHASE3 set to '1' to resume. No build, catalog swap, journal restore, model reinstall or changes to 5173 are required. If file recovery is ever needed, compare the verified copy against later work in a separate directory. Never overwrite live data from the checkpoint.

**Last confirmed step** AI26 recovery and handoff. Normal 5183 sandbox restored after DEMO testing. **Next executable task** collect a fresh paired gameplay trace when a player session is available and verify snapshot age before interpreting latency. Keep independent evaluation separate from the developer-visible fixtures. Do not promote this build.
