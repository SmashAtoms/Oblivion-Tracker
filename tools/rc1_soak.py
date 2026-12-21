"""Durable isolated RC1 health/map/telemetry soak; writes one JSON summary."""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

base = sys.argv[1].rstrip("/")
seconds = int(sys.argv[2])
out = Path(sys.argv[3])
deadline = time.monotonic() + seconds
latencies = []
ages = []
errors = []
requests = 0
while time.monotonic() < deadline:
    for path in ("/api/v1/health", "/api/v1/maps/manifest", "/api/v1/oate/position"):
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(base + path, timeout=10) as response:
                body = json.load(response)
            latency = (time.perf_counter() - started) * 1000
            requests += 1
            latencies.append(latency)
            if path.endswith("/position") and isinstance(body.get("snapshot_age"), (int, float)):
                ages.append(float(body["snapshot_age"]))
        except Exception as exc:
            errors.append(f"{path}: {exc}")
        time.sleep(0.5)
summary = {
    "started_at_utc": time.time() - seconds,
    "duration_seconds": seconds,
    "requests": requests,
    "errors": len(errors),
    "error_samples": errors[:10],
    "latency_median_ms": statistics.median(latencies) if latencies else None,
    "latency_p95_ms": sorted(latencies)[int((len(latencies) - 1) * 0.95)] if latencies else None,
    "latency_p99_ms": sorted(latencies)[int((len(latencies) - 1) * 0.99)] if latencies else None,
    "latency_max_ms": max(latencies) if latencies else None,
    "snapshot_age_p95_seconds": sorted(ages)[int((len(ages) - 1) * 0.95)] if ages else None,
}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, separators=(",", ":")))
