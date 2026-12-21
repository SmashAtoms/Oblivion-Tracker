# Performance comparison

The v3.2.0 audit baseline and the first optimization are recorded in:

- [PERFORMANCE_BASELINE.md](PERFORMANCE_BASELINE.md)
- [TELEMETRY_BENCHMARK.md](TELEMETRY_BENCHMARK.md)
- [MAP_RESOURCE_AUDIT.md](MAP_RESOURCE_AUDIT.md)
- [MAP_OPTIMIZATION.md](MAP_OPTIMIZATION.md)

The first measured optimization targets only live telemetry. It reduces the
telemetry endpoint from 514.6 ms median / 569.2 ms p95 to 1.88 ms median /
2.64 ms p95 in the isolated backend benchmark. The map resource checkpoint adds
selective gzip for text/API responses and immutable caching for content-hashed
application assets. Existing viewport culling and overlay cleanup are
preserved. No map FPS improvement or 30% transfer reduction is claimed yet
because a new packaged-browser capture is still required.

The corrected 30-minute sandbox soak completed 15,435 valid requests with zero
errors, 0.31 s snapshot-age p95, and +0.46 MB working-set growth. Its mixed
map/API p95 was 33.55 ms, while a telemetry-only sample remained at 3.06 ms
median and 6.30 ms p95. The packaged candidate started with test mode disabled
and returned successful map manifest, marker and road responses.

No claim is made for cold desktop startup, total memory improvement, or physical
paired-browser performance until those tests are completed.

