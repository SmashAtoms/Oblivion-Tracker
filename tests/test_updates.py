import json
from atlas.catalog import current, verify
from atlas import routes
from test_real import live
import pytest, threading


def test_cancel(live, monkeypatch):
    before = current()
    inside = threading.Event()

    def paused(step, profile, *, directory):
        assert directory is None
        inside.set()
        routes.cancel.wait(3)
        step("test")
        raise AssertionError("Cancellation ignored")

    monkeypatch.setattr(routes, "rebuild", paused)
    assert live.post("/api/v1/imports/run").status_code == 200
    assert inside.wait(2)
    assert live.post("/api/v1/imports/run").status_code == 409
    live.post("/api/v1/imports/cancel").raise_for_status()
    with routes.joblock:
        assert routes.job["status"] == "cancelled"
    assert before == current()


def test_corrupt_snapshot(live):
    directory = current()
    (directory / "hashes.sha256").write_text("f" * 64 + "  counts.json\n")
    with pytest.raises(ValueError, match="Integrity failure"):
        verify(directory)
