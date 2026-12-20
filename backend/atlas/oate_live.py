"""Local-only OATE live position endpoint.

This endpoint is deliberately available only in the localhost test server. It
uses the bounded, read-only process reader and never writes to the game.
"""

import os
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from .config import PROJECT

router = APIRouter()


def _reader():
    research = PROJECT / "research" / "oate"
    if str(research) not in sys.path:
        sys.path.insert(0, str(research))
    from discovery.process_reader import process_by_name
    from telemetry.player_position import as_dict, read_position

    return process_by_name, read_position, as_dict


@router.get("/oate/position")
def oate_position(request: Request):
    if os.getenv("ATLAS_TEST_MODE") != "1":
        raise HTTPException(status_code=404, detail="OATE is localhost-only")
    process_by_name, read_position, as_dict = _reader()
    processes = process_by_name("Oblivion.exe")
    process = processes[0] if processes else None
    if process is None or not process.path:
        return {
            "schema_version": "0.1.0",
            "connection": {"status": "disconnected", "executable_version": None, "transport": "paired-http" if request.scope.get("atlas_pairing") else "localhost"},
            "player": {"position": None, "worldspace": None, "cell": None, "interior": None},
            "validation": {"position_valid": False, "context_valid": False, "stale": True},
        }
    try:
        result = as_dict(read_position(process.pid, Path(process.path)))
        result["connection"]["transport"] = "paired-http" if request.scope.get("atlas_pairing") else "localhost"
        return result
    except (OSError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
