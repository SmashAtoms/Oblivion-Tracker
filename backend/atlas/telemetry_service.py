"""One bounded, read-only telemetry producer shared by all Atlas clients."""

from __future__ import annotations

import copy
import threading
import time
from pathlib import Path
from typing import Callable, Any


def disconnected_snapshot(sequence: int = 0) -> dict[str, Any]:
    return {
        "schema_version": "0.1.0",
        "source": "oblivion_classic_external_read",
        "sequence": sequence,
        "timestamp": None,
        "connection_status": "disconnected",
        "executable_verified": False,
        "connection": {
            "status": "disconnected",
            "executable_version": None,
        },
        "player": {
            "identity": None,
            "position": None,
            "orientation": None,
            "worldspace": None,
            "cell": None,
            "interior": None,
        },
        "validation": {
            "executable_verified": False,
            "position_valid": False,
            "context_valid": False,
            "stale": True,
        },
    }


class TelemetryService:
    """Maintain one latest validated player snapshot per backend process.

    The reader is intentionally injected so the service can be tested without
    touching a game process. The production reader only requests read-only
    Windows permissions and validates the supported executable before memory is
    read.
    """

    def __init__(
        self,
        reader_factory: Callable[[], tuple[Callable, Callable, Callable, Callable]],
        interval: float = 0.25,
        idle_after: float = 2.0,
        stale_after: float = 1.0,
    ):
        self._reader_factory = reader_factory
        self._interval = max(0.1, float(interval))
        self._idle_after = max(self._interval, float(idle_after))
        self._stale_after = max(self._interval, float(stale_after))
        self._lock = threading.RLock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._process_by_name: Callable | None = None
        self._read_position: Callable | None = None
        self._as_dict: Callable | None = None
        self._validate_executable: Callable | None = None
        self._pid: int | None = None
        self._path: Path | None = None
        self._identity: Any = None
        self._validation_error: str | None = None
        self._validation_signature: tuple[int, int, int] | None = None
        self._sequence = 0
        self._last_request = 0.0
        self._last_sample = 0.0
        self._snapshot = disconnected_snapshot()
        self._metrics = {
            "process_enumerations": 0,
            "checksum_validations": 0,
            "samples": 0,
            "errors": 0,
        }

    def start(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop.clear()
            self._wake.clear()
            self._load_reader()
            self._thread = threading.Thread(
                target=self._run,
                name="atlas-telemetry",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        thread = self._thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=max(2.0, self._interval * 4))
        with self._lock:
            self._thread = None
            self._reset_session_locked()

    def touch(self) -> None:
        with self._lock:
            self._last_request = time.monotonic()
        self._wake.set()

    def snapshot(self, transport: str) -> dict[str, Any]:
        self.touch()
        with self._lock:
            result = copy.deepcopy(self._snapshot)
            age = (
                None
                if not self._last_sample
                else max(0.0, time.time() - float(result.get("timestamp") or 0))
            )
            if age is not None and age > self._stale_after:
                result["validation"]["stale"] = True
                if result["connection"]["status"] == "connected":
                    result["connection"]["status"] = "stale"
                    result["connection_status"] = "stale"
            result["connection"]["transport"] = transport
            result["snapshot_age"] = age
            return result

    def metrics(self) -> dict[str, int]:
        with self._lock:
            return dict(self._metrics)

    def _load_reader(self) -> None:
        if self._process_by_name is not None:
            return
        (
            self._process_by_name,
            self._read_position,
            self._as_dict,
            self._validate_executable,
        ) = self._reader_factory()

    def _run(self) -> None:
        while not self._stop.is_set():
            with self._lock:
                active = bool(self._last_request) and (
                    time.monotonic() - self._last_request <= self._idle_after
                )
            if active:
                self._sample_once()
                self._stop.wait(self._interval)
            else:
                self._wake.wait(min(1.0, self._idle_after))
                self._wake.clear()

    def _reset_session_locked(self) -> None:
        self._pid = None
        self._path = None
        self._identity = None
        self._validation_error = None
        self._validation_signature = None

    def _set_disconnected(self) -> None:
        with self._lock:
            self._reset_session_locked()
            self._snapshot = disconnected_snapshot(self._sequence)
            self._last_sample = time.monotonic()

    def _set_error(self, message: str) -> None:
        with self._lock:
            self._snapshot = disconnected_snapshot(self._sequence)
            self._snapshot["connection_status"] = "error"
            self._snapshot["connection"] = {
                "status": "error",
                "executable_version": None,
                "error": message[:240],
            }
            self._snapshot["validation"]["error"] = message[:240]
            self._last_sample = time.monotonic()

    def _sample_once(self) -> None:
        if self._process_by_name is None:
            self._load_reader()
        try:
            with self._lock:
                self._metrics["process_enumerations"] += 1
            processes = self._process_by_name("Oblivion.exe")
            process = next((item for item in processes if item.path), None)
        except (OSError, RuntimeError, ValueError) as exc:
            with self._lock:
                self._metrics["errors"] += 1
            self._set_error(str(exc))
            return
        if process is None:
            self._set_disconnected()
            return

        path = Path(process.path)
        with self._lock:
            session_changed = self._pid != process.pid or self._path != path
            if session_changed:
                self._pid = process.pid
                self._path = path
                self._identity = None
                self._validation_error = None
                self._validation_signature = None
            identity = self._identity
            validation_error = self._validation_error
            validation_signature = self._validation_signature

        if identity is not None and not identity.matches(path):
            identity = None
            validation_error = None
            validation_signature = None
        elif validation_error is not None:
            try:
                stat = path.stat()
                current_signature = (stat.st_size, stat.st_mtime_ns, getattr(stat, "st_ino", 0))
            except OSError:
                current_signature = None
            if current_signature != validation_signature:
                validation_error = None
                validation_signature = None
        if identity is None and validation_error is None:
            try:
                with self._lock:
                    self._metrics["checksum_validations"] += 1
                identity = self._validate_executable(path)
                with self._lock:
                    self._identity = identity
                    self._validation_error = None
                    self._validation_signature = None
            except (OSError, RuntimeError, ValueError) as exc:
                with self._lock:
                    self._metrics["errors"] += 1
                    self._validation_error = str(exc)
                    try:
                        stat = path.stat()
                        self._validation_signature = (
                            stat.st_size,
                            stat.st_mtime_ns,
                            getattr(stat, "st_ino", 0),
                        )
                    except OSError:
                        self._validation_signature = None
                self._set_error(str(exc))
                return
        if validation_error is not None:
            self._set_error(validation_error)
            return
        try:
            position = self._read_position(process.pid, path, identity=identity)
            result = self._as_dict(position)
        except (OSError, RuntimeError, ValueError) as exc:
            with self._lock:
                self._metrics["errors"] += 1
                # A failed memory read loses the verified session. The next
                # sample must validate again instead of caching a read error.
                self._identity = None
                self._validation_error = None
                self._validation_signature = None
            self._set_error(str(exc))
            return

        with self._lock:
            self._metrics["samples"] += 1
            self._validation_error = None
            self._validation_signature = None
            self._sequence += 1
            result["sequence"] = self._sequence
            result["connection_status"] = "connected"
            result["executable_verified"] = True
            result["validation"]["executable_verified"] = True
            result["validation"]["stale"] = False
            self._snapshot = result
            self._last_sample = time.monotonic()

