from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from . import __version__
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse, Response
from .config import PROJECT, sha
from .guide_setup import SECTIONS, guide_dir
from .sharing import sharing, denied
from .map_manifest import manifest as map_manifest
from typing import Literal
import secrets, os, re, json
from urllib.request import Request as UrlRequest, urlopen
from urllib.parse import quote

app = FastAPI(
    title="Oblivion Atlas", version=__version__, docs_url=None, redoc_url=None
)


class SelectiveGZipMiddleware:
    """Compress text/API responses while leaving already-compressed imagery alone."""

    def __init__(self, app):
        self.app = app
        self.gzip = GZipMiddleware(app, minimum_size=1024, compresslevel=6)

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path.startswith("/api/v1/art/") or path.lower().endswith(
            (".jpg", ".jpeg", ".png", ".webp", ".gif", ".ico")
        ):
            await self.app(scope, receive, send)
            return
        await self.gzip(scope, receive, send)


app.add_middleware(SelectiveGZipMiddleware)
CREATURE_PHOTOS = frozenset(
    json.loads((PROJECT / "editorial/creature-media.json").read_text(encoding="utf8"))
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
            "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://maps.uesp.net https://en.uesp.net https://images.uesp.net; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )
    if peer is not None or req.url.path == "/":
        r.headers["Cache-Control"] = "private, no-store"
    elif req.url.path.startswith("/assets/"):
        # Vite asset names contain content hashes, so they are safe to cache
        # across launches. index.html remains revalidated so upgrades are
        # discovered without deleting user data or generated guides.
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif req.url.path == "/api/v1/art/journal":
        # Availability changes when local artwork is restored or installed.
        # Never retain an empty gallery across those changes.
        r.headers["Cache-Control"] = "no-store"
    elif req.url.path.startswith("/api/v1/art/") and r.status_code == 200:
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
        companion=os.getenv("ATLAS_COMPANION_PRODUCTION")=="1",
        test_mode=os.getenv("ATLAS_TEST_MODE") == "1" and bool(os.getenv("ATLAS_DATA")),
    )


@app.get(prefix + "/sharing")
def sharing_status():
    return sharing.status()


@app.get(prefix + "/maps/manifest")
def maps_manifest():
    return map_manifest()


@app.get(prefix + "/reference/personality/{filename}")
def personality_profile(filename: str):
    """Serve a routine profile only when its content hash matches its filename.

    Keeping this read on the authenticated API also makes the feature work on
    the paired HTTP page, where browser Web Crypto is unavailable.
    """
    if not re.fullmatch(r"[a-f0-9]{64}\.json", filename):
        return JSONResponse({"detail": "Invalid routine profile reference."}, 400)
    path = guide_dir("personality") / filename
    try:
        if not path.is_file() or sha(path) != filename[:-5]:
            return JSONResponse({"detail": "Routine profile checksum mismatch."}, 404)
    except OSError:
        return JSONResponse({"detail": "Routine profile unavailable."}, 404)
    return FileResponse(path, media_type="application/json", headers={"Cache-Control": "private, no-store"})


@app.get(prefix + "/art/creature/{filename}")
def creature_art(filename: str):
    """Proxy the catalog's named UESP creature photo through the local API.

    The catalog stores only the verified UESP filename. Restricting the route
    to the exact media manifest prevents arbitrary URL fetching while making the
    same-origin image work on localhost and the paired HTTP browser.
    """
    if filename not in CREATURE_PHOTOS:
        return JSONResponse({"detail": "Invalid creature artwork reference."}, 400)
    bundled = PROJECT / "starter-media" / "creatures" / filename
    if bundled.is_file() and not bundled.is_symlink():
        return FileResponse(bundled)
    url = "https://en.uesp.net/wiki/Special:FilePath/" + quote(filename)
    try:
        request = UrlRequest(url, headers={"User-Agent": "OblivionAtlas/1.0 local artwork"})
        with urlopen(request, timeout=20) as source:
            data = source.read(8_000_000)
            content_type = source.headers.get_content_type()
    except Exception:
        return JSONResponse({"detail": "Creature artwork unavailable."}, 404)
    if content_type not in {"image/jpeg", "image/png", "image/webp"}:
        return JSONResponse({"detail": "Creature artwork is not an image."}, 415)
    return Response(data, media_type=content_type, headers={"Cache-Control": "private, max-age=86400"})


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
    from .oate_live import telemetry_service

    telemetry_service.start()
    try:
        yield
    finally:
        telemetry_service.stop()
        sharing.stop()


app.router.lifespan_context = lifespan
app.include_router(artwork, prefix=prefix)
app.include_router(fieldbook, prefix=prefix)
app.include_router(terrain, prefix=prefix)
app.include_router(steam_sync, prefix=prefix)
from .oate_live import router as oate_live

app.include_router(oate_live, prefix=prefix)
app.include_router(router, prefix=prefix)


@app.get("/atlas-{section}/{filename}")
def generated_guide(section: str, filename: str):
    if section not in SECTIONS or not re.fullmatch(r"[A-Za-z0-9._-]+", filename):
        return JSONResponse({"detail": "Unknown guide resource."}, 404)
    target = guide_dir(section) / filename
    if not target.is_file() or target.is_symlink() or target.resolve().parent != guide_dir(section).resolve():
        return JSONResponse({"detail": "Guide resource unavailable."}, 404)
    return FileResponse(target, headers={"Cache-Control": "no-store"})


app.mount(
    "/", StaticFiles(directory=PROJECT / "frontend/dist", html=True, check_dir=False)
)
