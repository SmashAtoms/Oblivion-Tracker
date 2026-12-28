# Oblivion Atlas AI • experimental engine 0.2.0-pre

[Preview on 5183](http://127.0.0.1:5183/#atlas-ai) · [baseline audit](PHASE2_BASELINE.md) · [qualification](VALIDATION.md) · [rollback](ROLLBACK.md)

This is a Classic-only Windows DEV feature. Atlas remains v3.3.0-rc.2. The preview runs atlas.companion.preview as a separate loopback process and serves .local/ai-dist. Its existing preview switch, per-browser Settings toggle and ATLAS_CONVERSATION environment flag control exposure. The server verifies loopback, Host, Origin and the Atlas token for writes. The only write routes exposed by the preview are companion routes. The existing telemetry owner on 8767 remains the sole producer. The ordinary frontend on 5173 has no preview health flag.

## One turn

1. Companion.tsx sends a typed Turn to companion/chat. The server resolves the character, edition, catalog and save before retrieval and on commit. It discards browser-provided prior text. See [conversation storage](CONVERSATIONAL_MEMORY.md).
2. conversation.retrieve resolves a reference, skill, service, calculation, character question or indexed entity. [Retrieval](RETRIEVAL_ENGINE.md), [relationships](ENTITY_RELATIONSHIPS.md) and [character data](CHARACTER_CONTEXT.md) detail the sources. Results contain typed evidence, facts, warnings and validated hash links.
3. Classic returns the projection directly. Hybrid and Neural use the [local adapter](MODELS.md). A failed search can trigger a model intent rewrite to a closed set of read-only searches. Synthesis receives the scoped topic, user question and projected answer, never raw tables or arbitrary tools. Neural requests a conversational follow-up. Both modes use the same grounding checks. Neither is unrestricted pretrained lore chat.
4. Raw model output stays in the worker until an entire sentence passes the checks. The server sends newline-delimited JSON status, delta, error and result packets. The full answer includes underlying structured lists where needed. Sources disclose the underlying projection. Classic handles sensitive decisions, missing evidence, uncertain access, character stats, imports, calculations and direct comparisons. The selected mode may differ from the actual mode shown on a reply.
5. Only the application can produce an Action. Character, people, locations, quest, skills, cities, spells and items use internal hash links. A user click opens the target. Generated text renders as plain React text. No automatic file edits, game writes, shell input or generated URLs. Stop signals the private process and the request. Disconnect or preview shutdown also ends work.

The application does not run a second inference server, accept arbitrary model paths or send data to a cloud provider. A LAN service is a future option only. It would require an authenticated private channel, explicit consent and redaction of character data, separate latency measurements and a local fallback. Loopback restrictions remain in force.
