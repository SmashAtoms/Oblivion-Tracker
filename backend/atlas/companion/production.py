"""Local desktop integration. Existing Atlas guards still protect all writes."""
from fastapi.responses import JSONResponse
from .. import api
from ..oate_live import telemetry_service

def attach():
    from . import preview
    prefix="/api/v1/companion/"
    if any(getattr(r,"path","").startswith(prefix) for r in api.app.routes):return
    preview.live=lambda:telemetry_service.snapshot("localhost")
    routes=[r for r in preview.app.routes if getattr(r,"path","").startswith(prefix)]
    api.app.router.routes[0:0]=routes
    @api.app.middleware("http")
    async def local_only(request,call_next):
        if request.url.path.startswith(prefix) and (
            request.scope.get("atlas_pairing") is not None or
            not request.client or request.client.host!="127.0.0.1"
        ):
            return JSONResponse({"detail":"Use the local desktop companion."},403)
        return await call_next(request)
