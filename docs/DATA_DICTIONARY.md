# Data dictionary

| File or table | Meaning |
|---|---|
| source-manifest.json | Edition, Steam build, logical filenames, file sizes, hashes, master lists, installed plugin classification, enabled list evidence, synthetic order and scan time. |
| raw.sqlite / raw | One physical record per row, with canonical form, raw hexadecimal ID, signature, source, flags, byte offset and length, and applicable world and cell. Full bytes remain in the original plugins. |
| raw.sqlite / winners, detail | Last occurrence per canonical identity and selected hex subrecords for interpretation. Unknown fields stay addressable through source offsets. The reader never evaluates embedded scripts. |
| catalog.sqlite / entities | Stable logical key, name, category, order, search text, source origin and JSON payload. Payloads include evidence, log entries, base values, placement metadata, cross-links and source IDs where available. |
| catalog.sqlite / dispositions | Included record to entity mapping and specific exclusions among evaluated candidates. Noncandidate signatures are excluded by domain. Unresolved high bytes use a distinct physical namespace. |
| catalog.sqlite / names | FTS5 index with optional substring fallback and accent folding. |
| manifest.json | Version 1 metadata and checksums, selected source files, scope, totals, coverage and activation candidate timestamp. |
| counts.json, reconciliation.csv, by-plugin.csv | Counts by domain, primary category, origin, signature and source occurrence. See COUNT_POLICY.md. |
| editorial.csv, issues.json | Local candidates, exclusions, inaccessible references, invalid identities and targets outside the tracked domain. |
| progress.sqlite / characters | UUID, profile JSON, created and updated UTC. Only classic progress is writable. Profiles use the active local scope. |
| progress.sqlite / progress | One state and revision per character and logical ID. State contains status, prior status, completion, favorites, notes, stage map, variant acquisition, quantities and cleared flag. |
| progress.sqlite / history | Prior and resulting state, revision, UTC and write source for each change. Undo writes a new revision. |
| Backup | Schema version 1, snapshot ID, creation time, profiles and state keyed by stable IDs. SHA-256 covers the canonical payload. Restore assigns fresh profile IDs and revision history. |

Form keys use edition, lower-case origin plugin and six hexadecimal digits. Quest journals and leveled families have distinct namespaces. Stage keys use the source quest form and stage number. The visible eight-digit FormID is plugin-local and may differ from a runtime prefix. No cross-edition aliases are assumed.

All JSON semantic digests use UTF-8, sorted object keys, no insignificant whitespace, no nonfinite floats, explicit nulls and preserved array order. Logical entities are ordered by ID. Source fingerprints include selected file names, hashes, masters, format and synthetic order. The raw digest includes source bytes by hash, ordered record offsets, identity, flags, group context and selected fields. The snapshot hashes a named set of semantic digests including policy, editorial rules and parser version. Volatile timestamps, private paths and SQLite layout are excluded. hashes.sha256 separately fingerprints exact output files. A checksum detects corruption and does not authenticate an outside author.
