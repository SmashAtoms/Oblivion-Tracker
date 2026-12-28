# Live telemetry architecture

Version: v3.2.0 optimization checkpoint

## Before

Every `GET /api/v1/oate/position` request enumerated `Oblivion.exe`, opened a
read-only process handle, recalculated the complete executable Adler-32 checksum,
read three position floats, and closed the handle. The map requested this route
every 500 ms. Localhost and paired browsers therefore repeated the same work
independently.

## After

```text
Oblivion.exe
    |
    v
TelemetryService (one per Atlas backend)
    |-- process discovery
    |-- cached executable identity and checksum
    |-- bounded read-only samples
    |-- thread-safe latest snapshot
    |
    +--> localhost /api/v1/oate/position
    +--> paired /api/v1/oate/position
```

`TelemetryService` starts and stops with the FastAPI lifespan. It remains idle
until a client requests telemetry, samples at a bounded 250 ms interval while a
client is active, and stops sampling after two seconds without a request. Every
client receives a copy of the same latest snapshot; no client creates a reader
or a sampling thread.

## Validation and identity

The first sample for a process session hashes and validates the executable. The
validated identity includes the process ID, path, file size, modification time,
file index and Adler-32 result. The service revalidates when the process ID or
path changes, when file metadata changes, or when a previous validation/read
session is lost. Unsupported executables are cached as invalid for the same
identity, so repeated client polls do not repeat the checksum.

Memory access remains read-only (`PROCESS_QUERY_LIMITED_INFORMATION |
PROCESS_VM_READ`). No write, injection, DLL loading or save-file operation was
added.

## Snapshot contract

The existing `connection`, `player` and `validation` fields remain available.
The response also includes `sequence`, `connection_status`,
`executable_verified` and `snapshot_age`. Unknown worldspace, cell, interior,
orientation and identity fields remain `null`. A stopped game returns a stale,
disconnected snapshot; an unsupported executable returns an error snapshot and
never exposes unverified coordinates.

## Lifecycle limits

Process handles are opened and closed for each background sample. This keeps
shutdown and process-restart behavior simple and bounds stale Windows handles.
The API itself never performs process discovery or executable hashing. SSE and
WebSocket delivery were not added because the cached HTTP route already meets
the measured latency target and preserves the paired-client contract.

