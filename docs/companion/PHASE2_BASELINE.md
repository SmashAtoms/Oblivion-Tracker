# Conversational engine 0.2.0-pre • pre-change audit

The dedicated DEV service on 5183 runs atlas.companion.preview with .local/ai-dist. The original 5173 / 8767 process owns shared telemetry. No changes to that host, main version, or map renderer are needed.

* The actual runtime check returned false. No GGUFs were registered, and executable and file searches found no installed llama.cpp, Ollama, or LM Studio weights. The prior adapter could only reorder existing source/action IDs. Every answer came from a deterministic handler. No model had generated language.
* The local read-only inspection found 7,643 rows. 5,391 items, 1,166 people, 447 doors, 371 markers, 258 quests and 10 cities. FTS5 searches normalized names and alias strings. Spells require separate Atlas references. Only a short list of post-retrieval citation labels could reach the old worker.
* memory.sqlite had one preference row, no history or packs. Chat storage is opt-in. The 12-turn JSON array was overwritten by a new save or hints scope. The browser sent a previous string, not a stable subject or a multi-turn conversation. Character, edition, catalog and save were checked by the server.
* Live baseline probes found A Stranger with two citations. The follow-up “Where can I find him?” failed to resolve the subject. The death handler returned a generic uncertainty statement without reading essential status or quest associations. Hints leaked a class label that can reveal a hidden identity. “What should I do next?” and battle mage advice were treated as literal names. These are context, policy and retrieval failures, not absent NPC records or failed generation.
* Windows reported an i7-7700K with 8 logical processors and GTX 1080 Ti with 11,264 MiB VRAM. Free VRAM at the initial sample was 6,609 MiB. Benchmarks and model installation are separate from this audit.

Create a versioned recovery copy of the source, preview build and sandbox-only assistant database before edits. Keep normal DEV and the installed desktop app untouched.
