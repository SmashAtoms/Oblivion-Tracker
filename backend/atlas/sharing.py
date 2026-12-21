"""A separate, temporary, paired listener on one private Windows interface."""

import ipaddress
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from .config import PROJECT

NETWORKS = tuple(
    ipaddress.ip_network(net)
    for net in ("192.168.0.0/16", "172.16.0.0/12", "10.0.0.0/8")
)
PAIR_PAGE = (PROJECT / "backend/atlas/pair.html").read_text(encoding="utf8")
COOKIE = "atlas_second_pc"
PIN_LIFE = 600
SESSION_LIFE = 12 * 3600


def private_interface():
    """Require a preferred address on a Windows Private network with a gateway."""
    if os.name != "nt":
        raise ValueError("Second PC hosting requires Windows.")
    exe = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    script = """
    $ErrorActionPreference='Stop'
    Get-NetConnectionProfile -NetworkCategory Private |
      Where-Object IPv4Connectivity -ne Disconnected |
      ForEach-Object {
        $index=$_.InterfaceIndex
        if (Get-NetRoute -InterfaceIndex $index -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue) {
          Get-NetIPAddress -InterfaceIndex $index -AddressFamily IPv4 -AddressState Preferred |
            Select-Object IPAddress,PrefixLength
        }
      } | ConvertTo-Json -Compress
    """
    result = subprocess.run(
        [str(exe), "-NoProfile", "-NonInteractive", "-Command", script],
        timeout=15,
        check=True,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    found = json.loads(result.stdout or b"[]")
    for row in found if isinstance(found, list) else [found]:
        address = ipaddress.ip_interface(f"{row['IPAddress']}/{row['PrefixLength']}")
        if any(address.network.subnet_of(n) for n in NETWORKS):
            return address
    raise ValueError("Connect to a trusted home network marked Private in Windows.")


def denied(message="Open Second PC on the host to pair this browser.", status=403):
    return JSONResponse(
        {"detail": message}, status, headers={"Cache-Control": "no-store"}
    )


def prompt(message="", status=200):
    return HTMLResponse(
        PAIR_PAGE.replace("{{message}}", message),
        status,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            "Referrer-Policy": "same-origin",
            "X-Content-Type-Options": "nosniff",
        },
    )


def permitted(method, path):
    if method in ("GET", "HEAD"):
        if not path.startswith("/api/"):
            return True
        # Pairing authenticates the browser and limits it to the trusted LAN.
        # Keep map/catalog reads forward-compatible after a local rebuild, but
        # never expose host-only backups, imports, exports, or sharing controls.
        if re.search(r"/(?:backups|sharing|wallpapers|imports|report)(?:/|$)", path):
            return False
        if path == "/api/v1/reference/audit" or re.match(
            r"^/api/v1/steam/(?:saves|preview)(?:/|$)", path
        ):
            return False
        if path.endswith("/export.csv"):
            return False
        return path.startswith("/api/v1/")
    if method == "POST":
        return path == "/api/v1/characters"
    if method == "PATCH":
        return bool(re.fullmatch(r"/api/v1/characters/[a-f0-9]{32}(?:/notes)?", path))
    return method == "PUT" and bool(
        re.fullmatch(
            r"/api/v1/characters/[0-9a-f]{32}/(?:quests|locations|items|people)/[^/]+",
            path,
        )
    )


class Pairing:
    def __init__(self, interface, port):
        self.interface = interface
        self.host = f"{interface.ip}:{port}"
        self.lock = threading.RLock()
        self.active = True
        self.rotate()

    def rotate(self):
        with self.lock:
            self.secret = secrets.token_urlsafe(32)
            self.code = f"{secrets.randbelow(100000000):08d}"
            self.expires = time.monotonic() + PIN_LIFE
            self.failures = 0
            self.peer = None
            self.session = None

    def status(self):
        with self.lock:
            remaining = max(0, int(self.expires - time.monotonic()))
            return dict(
                active=True,
                url="http://" + self.host + "/",
                remaining=remaining,
                code=self.code if remaining and not self.peer else None,
                connected=bool(self.peer and remaining),
            )

    def pair(self, ip, code):
        with self.lock:
            if not self.active or self.peer or time.monotonic() >= self.expires:
                return prompt("Request a new code in Settings on your gaming PC.", 403)
            if not secrets.compare_digest(code, self.code.encode("ascii")):
                self.failures += 1
                if self.failures >= 5:
                    self.expires = 0
                    return prompt(
                        "Too many attempts. Request a new code on your gaming PC.", 429
                    )
                return prompt(
                    "That code did not match. Check the eight digits and try again.",
                    403,
                )
            self.peer = ip
            self.code = None
            self.session = secrets.token_urlsafe(32)
            self.expires = time.monotonic() + SESSION_LIFE
            response = RedirectResponse(
                "/", status_code=303, headers={"Cache-Control": "no-store"}
            )
            response.set_cookie(COOKIE, self.session, httponly=True, samesite="strict")
            return response

    async def check(self, req):
        host = req.headers.get("host")
        origin = req.headers.get("origin")
        ip = req.client.host if req.client else ""
        if (
            not self.active
            or host != self.host
            or (origin and origin != "http://" + self.host)
            or not ip
            or ipaddress.ip_address(ip) not in self.interface.network
        ):
            return denied()
        if req.url.path == "/pair" and req.method == "POST":
            if (
                origin != "http://" + self.host
                or int(req.headers.get("content-length", "0")) > 128
                or req.headers.get("content-type")
                != "application/x-www-form-urlencoded"
            ):
                return denied()
            body = await req.body()
            return self.pair(
                ip, body.removeprefix(b"code=") if body.startswith(b"code=") else b""
            )
        with self.lock:
            cookie = req.cookies.get(COOKIE, "")
            if (
                ip != self.peer
                or not self.session
                or time.monotonic() >= self.expires
                or not cookie.isascii()
                or not secrets.compare_digest(cookie, self.session)
            ):
                if req.method == "GET" and req.url.path == "/":
                    return prompt()
                return denied(status=401)
            if not permitted(req.method, req.url.path):
                return denied("This action is only available on the gaming PC.")
            req.state.peer_token = self.secret
        return None


class Sharing:
    def __init__(self):
        self.lock = threading.RLock()
        self.server = self.pairing = self.worker = None

    def status(self):
        with self.lock:
            if self.worker and self.worker.is_alive() and self.pairing.active:
                return self.pairing.status()
            return {"active": False}

    def stop(self):
        with self.lock:
            if self.server:
                self.pairing.active = False
                self.server.should_exit = True
                self.worker.join(timeout=3)
            return {"active": False}

    def start(self, app, port):
        with self.lock:
            if self.status()["active"]:
                return self.status()
            try:
                interface = private_interface()
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    sock.bind((str(interface.ip), port))
                except Exception:
                    sock.close()
                    raise
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                raise HTTPException(
                    409,
                    "Could not start sharing. Check that Windows shows a Private home "
                    f"network and that port {port} is free.",
                ) from exc
            pairing = Pairing(interface, port)

            async def remote(scope, receive, send):
                scope["atlas_pairing"] = pairing
                await app(scope, receive, send)

            config = uvicorn.Config(
                remote,
                host=str(interface.ip),
                port=port,
                lifespan="off",
                log_config=None,
                access_log=False,
                proxy_headers=False,
                ws="none",
                timeout_graceful_shutdown=2,
            )
            server = uvicorn.Server(config)

            def run():
                with sock:
                    server.run(sockets=[sock])

            self.pairing = pairing
            self.server = server
            self.worker = threading.Thread(target=run, name="Atlas LAN", daemon=True)
            self.worker.start()
            for _ in range(150):
                if server.started:
                    return pairing.status()
                if not self.worker.is_alive():
                    break
                time.sleep(0.02)
            self.stop()
            raise HTTPException(409, "The second PC listener could not start.")

    def renew(self):
        with self.lock:
            if not self.status()["active"]:
                raise HTTPException(409, "Start sharing first.")
            self.pairing.rotate()
            return self.status()


sharing = Sharing()
