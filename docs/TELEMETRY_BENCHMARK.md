# Telemetry optimization benchmark

Commit under test: `3144829d740a6bbb2aec59c19b932d0f5d88e14e` telemetry
implementation, with the map checkpoint at `1577303f647f78fabd1770e7c0f783462d237240`.

Environment: Windows 10 Pro 64-bit, Intel i7-7700K @ 4.20 GHz, 68 GB RAM,
isolated backend port `8771`, supported Oblivion process running, localhost
client. Production port `8765` and the installed app were not modified.

## Results

| Test | Baseline v3.2.0 | Optimized service | Target |
| --- | ---: | ---: | ---: |
| One-client median | 514.6 ms | 1.88 ms | < 10 ms |
| One-client p95 | 569.2 ms | 2.64 ms | < 25 ms |
| One-client snapshot age p95 | not measured | 0.27 s | < 1 s |
| Ten simultaneous clients, batch median | not measured | 8.78 ms | informational |
| Ten simultaneous clients, batch p95 | not measured | 28.27 ms | informational |
| Python backend working set | ~177.8 MB production point sample | 60.4 MB isolated service point sample | no regression target set |

The optimized one-client sample made 30 sequential requests with a 100 ms
delay after a one-second warm-up. The simultaneous sample made 20 batches of
10 concurrent requests after the same warm-up. Every simultaneous batch read a
single sequence value, demonstrating shared snapshots rather than per-client
sampling.

The service was idle before the first request and resumed sampling after the
first request. A first request after the idle window can return an older stale
snapshot while the producer wakes; subsequent active samples stayed below the
one-second age target.

## Phase 2B soak

The first attempted soak used an invalid marker URL without `character_id` and
is excluded from evidence (3,216 HTTP 422 errors). The corrected run used a
real sandbox character and valid health, manifest, marker, roads and telemetry
routes for 30.01 minutes:

| Metric | Corrected soak result |
| --- | ---: |
| Requests | 15,435 |
| Errors | 0 |
| Mixed map/API latency median | 10.37 ms |
| Mixed map/API latency p95 | 33.55 ms |
| Active snapshot age p95 | 0.31 s |
| CPU seconds consumed | 360.86 s |
| Working set before / after | 165.17 / 165.63 MB |
| Working-set delta | +0.46 MB |
| Handles at end | 241 |

The mixed map/API p95 is informational; the telemetry-only sample remained
below target at 3.06 ms median, 6.30 ms p95 and 0.26 s snapshot-age p95.
Handles are released by `ReadOnlyProcess`'s context manager and remained
stable during the soak.

## Validation-count evidence

Unit tests in `tests/test_live_release.py` verify that two samples perform two
process enumerations but only one checksum validation for an unchanged process
and file identity. They also cover game shutdown, restart revalidation, stale
snapshots and cached unsupported-executable validation. Current targeted result:
7 passed. The real game was not terminated or restarted during the soak.

## Remaining validation

The soak and packaged candidate smoke test passed, but this remains short of a
production gate pass because a real game restart, physical second-PC pairing,
and a fresh browser frame/transfer capture are still required.

Phase 2C has started a separate one-hour sandbox soak on port 8774. Its result
is intentionally not included until the run exits successfully.

