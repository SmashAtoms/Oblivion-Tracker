from fastapi import FastAPI, Request
from . import __version__
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from .config import PROJECT
from .sharing import sharing, denied
from typing import Literal
import secrets, os, re

app = FastAPI(
    title="Oblivion Atlas", version=__version__, docs_url=None, redoc_url=None
)
token = secrets.token_urlsafe(32)
prefix = "/api/v1"
revision = secrets.token_hex(12)


@app.middleware("http")
async def guard(req: Request, call_next):
    if (
        "transfer-encoding" in req.headers
        or not req.headers.get("content-length", "0").isdigit()
        or int(req.headers.get("content-length", "0")) > 32000000
    ):
        return JSONResponse({"detail": "File too large"}, 413)
    global revision
    peer = req.scope.get("atlas_pairing")
    if peer is not None:
        rejection = await peer.check(req)
        if rejection is not None:
            return rejection
    else:
        host = req.headers.get("host", "")
        origin = req.headers.get("origin")
        if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:[0-9]{1,5})?", host) or (
            origin and origin != "http://" + host
        ):
            return denied("Use the local Atlas page and refresh before retrying.")
    if req.method not in ("HEAD", "GET"):
        sent = req.headers.get("x-atlas-token", "")
        expected = req.state.peer_token if peer is not None else token
        if not sent.isascii() or not secrets.compare_digest(sent, expected):
            return denied("Refresh Atlas before retrying.")
    r = await call_next(req)
    if (
        req.method in ("POST", "PUT", "PATCH", "DELETE")
        and r.status_code < 300
        and req.url.path.startswith(prefix + "/characters")
    ):
        revision = secrets.token_hex(12)
    r.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )
    if peer is not None or req.url.path == "/":
        r.headers["Cache-Control"] = "private, no-store"
    elif req.url.path.startswith("/api/v1/art/"):
        r.headers["Cache-Control"] = "private, max-age=3600"
    elif req.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-store"
    return r


@app.get(prefix + "/health")
def health(request: Request):
    return dict(
        service="Oblivion Atlas",
        version=__version__,
        ok=True,
        token=getattr(request.state, "peer_token", token),
        remote="atlas_pairing" in request.scope,
        revision=revision,
        test_mode=os.getenv("ATLAS_TEST_MODE") == "1" and bool(os.getenv("ATLAS_DATA")),
    )


@app.get(prefix + "/sharing")
def sharing_status():
    return sharing.status()


@app.post(prefix + "/sharing/{action}")
def sharing_control(request: Request, action: Literal["start", "renew", "stop"]):
    if action == "stop":
        return sharing.stop()
    if action == "renew":
        return sharing.renew()
    # Use the listening socket, never the user-supplied Host header, for the port.
    port = request.scope["server"][1]
    return sharing.start(app, port + 1 if port < 65535 else port - 1)


from .art import router as artwork
from .fieldbook import router as fieldbook
from .terrain import router as terrain
from .routes import router
from .steam_sync import router as steam_sync
from .progress import init
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    init()
    try:
        yield
    finally:
        sharing.stop()


app.router.lifespan_context = lifespan
app.include_router(artwork, prefix=prefix)
app.include_router(fieldbook, prefix=prefix)
app.include_router(terrain, prefix=prefix)
app.include_router(steam_sync, prefix=prefix)
app.include_router(router, prefix=prefix)
app.mount(
    "/", StaticFiles(directory=PROJECT / "frontend/dist", html=True, check_dir=False)
)
