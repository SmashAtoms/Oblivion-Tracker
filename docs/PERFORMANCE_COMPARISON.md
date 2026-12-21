# Performance comparison

The v3.2.0 audit baseline and the first optimization are recorded in:

- [PERFORMANCE_BASELINE.md](PERFORMANCE_BASELINE.md)
- [TELEMETRY_BENCHMARK.md](TELEMETRY_BENCHMARK.md)

The first measured optimization targets only live telemetry. It reduces the
telemetry endpoint from 514.6 ms median / 569.2 ms p95 to 1.88 ms median /
2.64 ms p95 in the isolated backend benchmark. Map rendering and startup have
not been changed or remeasured as part of this phase.

No claim is made for cold desktop startup, total memory improvement, or physical
paired-browser performance until those tests are completed.

