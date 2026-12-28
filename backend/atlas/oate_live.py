"""Version-checked, read-only Classic player position for local and paired maps."""

import sys

from fastapi import APIRouter, Request

from .config import PROJECT
from .telemetry_service import TelemetryService

router = APIRouter()


def _reader():
    research = PROJECT / "research" / "oate"
    if str(research) not in sys.path:
        sys.path.insert(0, str(research))
    from discovery.process_reader import process_by_name
    from telemetry.player_position import (
        as_dict,
        read_position,
        validate_executable,
    )

    return process_by_name, read_position, as_dict, validate_executable


telemetry_service = TelemetryService(_reader)


@router.get("/oate/position")
def oate_position(request: Request):
    transport = "paired-http" if request.scope.get("atlas_pairing") else "localhost"
    return telemetry_service.snapshot(transport)
