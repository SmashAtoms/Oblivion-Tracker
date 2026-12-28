"""Local Atlas server with optional paired access controlled by Settings. A private, per-port stop file controls this process."""

from .progress import *
import uvicorn, argparse, webbrowser, socket, time


def serve(port=8765, launch=False, stop=False):
    if not 1024 <= port <= 65535:
        raise SystemExit("Use a port from 1024 to 65535.")
    run = root() / "run"
    run.mkdir(parents=True, exist_ok=True)
    marker = run / f"server-{port}.json"
    if stop:
        if not marker.exists():
            raise SystemExit("No Atlas instance registered on this port.")
        token = read(marker)["instance"]
        if not re.fullmatch("[a-f0-9]{32}", token):
            raise ValueError("Invalid instance")
        (run / (token + ".stop")).touch()
        for _ in range(60):
            if not marker.exists():
                print("Atlas stopped.")
                return
            time.sleep(0.1)
        raise SystemExit("Stop request pending. Check the Atlas terminal.")
    if (PROJECT / "companion-enabled").is_file():
        os.environ["ATLAS_COMPANION_PRODUCTION"]="1"
        from .companion.production import attach
        attach()
    token = uuid.uuid4().hex
    flag = run / (token + ".stop")
    server = uvicorn.Server(
        uvicorn.Config(
            "atlas.api:app",
            host="127.0.0.1",
            port=port,
            access_log=False,
            proxy_headers=False,
        )
    )
    url = f"http://127.0.0.1:{port}/"
    period = float(os.getenv("ATLAS_BACKUP_HOURS", "24")) * 3600

    def watch():
        while not server.started and not server.should_exit:
            time.sleep(0.1)
        if launch:
            webbrowser.open(url)
        due = time.monotonic() + period
        while not server.should_exit:
            time.sleep(0.4)
            if flag.exists():
                server.should_exit = True
                return
            if period > 0 and time.monotonic() >= due:
                try:
                    backup()
                except Exception:
                    print("Scheduled backup failed. Check free disk space.")
                due = time.monotonic() + period

    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            raise SystemExit(f"Port {port} is occupied. Check {url} or use -Port 8766.")
        write(marker, {"instance": token, "pid": os.getpid()})
        print("Oblivion Atlas · " + url, flush=True)
        threading.Thread(target=watch, daemon=True).start()
        try:
            server.run(sockets=[sock])
        finally:
            marker.unlink(missing_ok=True)
            flag.unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--open", action="store_true")
    p.add_argument("--stop", action="store_true")
    a = p.parse_args()
    serve(a.port, a.open, a.stop)
