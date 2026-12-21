# Telemetry optimization benchmark

Commit under test: `5591f40` baseline plus the Phase 2 implementation (local
uncommitted checkpoint at capture time)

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

## Validation-count evidence

Unit tests in `tests/test_live_release.py` verify that two samples perform two
process enumerations but only one checksum validation for an unchanged process
and file identity. They also cover game shutdown and cached unsupported
executable validation. Full backend result: 55 passed, 5 skipped.

## Remaining validation

This is an optimization benchmark, not a production gate pass. A 30-minute
soak, game restart on the real host, physical second-PC pairing, and packaged
Windows validation remain required before production promotion.

