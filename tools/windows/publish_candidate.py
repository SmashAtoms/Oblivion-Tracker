"""Publish verified prerelease files using the existing Git credential helper.

Credentials remain in memory and are never written or printed. No stable
release or existing release asset is overwritten.
"""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import subprocess
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit", required=True)
    parser.add_argument("--notes", type=Path, required=True)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    credentials = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n", text=True,
        capture_output=True, check=True, timeout=30,
    )
    secret = dict(line.split("=", 1) for line in credentials.stdout.splitlines() if "=" in line).get("password")
    if not secret:
        raise RuntimeError("GitHub publishing credential unavailable")
    headers = {"Authorization": "Bearer " + secret, "User-Agent": "OblivionAtlas-Release",
               "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    repo = "https://api.github.com/repos/SmashAtoms/Oblivion-Tracker"
    tag = "v3.3.0-rc.1"

    def api(path, data=None, method=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(repo + path, data=body, headers={**headers, "Content-Type": "application/json"}, method=method)
        with urlopen(req, timeout=60) as response:
            return json.load(response)

    releases = api("/releases?per_page=100")
    existing = next((r for r in releases if r["tag_name"] == tag), None)
    if existing and not existing["draft"]:
        raise RuntimeError("This tag already has a public release; do not overwrite it")
    release = existing or api("/releases", {
        "tag_name": tag, "target_commitish": args.commit,
        "name": "Oblivion Atlas 3.3.0-rc.1 — Windows app with bundled guides and artwork",
        "body": args.notes.read_text(encoding="utf8"),
        "draft": True, "prerelease": True, "make_latest": "false",
    })
    upload_base = release["upload_url"].split("{")[0]
    for path in args.files:
        digest = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
        asset = next((a for a in release["assets"] if a["name"] == path.name), None)
        if asset:
            if asset.get("digest") != "sha256:" + digest or asset["size"] != path.stat().st_size:
                raise RuntimeError("Existing draft asset differs: " + path.name)
        else:
            url = urlsplit(upload_base + "?name=" + quote(path.name))
            connection = http.client.HTTPSConnection(url.hostname, timeout=120)
            connection.putrequest("POST", url.path + "?" + url.query)
            for key, value in headers.items():
                connection.putheader(key, value)
            connection.putheader("Content-Type", "application/octet-stream")
            connection.putheader("Content-Length", str(path.stat().st_size))
            connection.endheaders()
            with path.open("rb") as source:
                while chunk := source.read(4 * 1024 * 1024):
                    connection.send(chunk)
            response = connection.getresponse()
            raw = response.read()
            if response.status != 201:
                raise RuntimeError(f"Upload failed for {path.name}: HTTP {response.status}")
            asset = json.loads(raw)
            connection.close()
        if asset["size"] != path.stat().st_size or asset.get("digest") != "sha256:" + digest:
            raise RuntimeError("GitHub artifact checksum mismatch: " + path.name)
        print("Uploaded and verified " + path.name, flush=True)
    # Publish only after every required file has been independently verified.
    release = api("/releases/" + str(release["id"]), {
        "draft": False, "prerelease": True, "make_latest": "false",
        "body": args.notes.read_text(encoding="utf8"),
    }, method="PATCH")
    checked = api("/releases/" + str(release["id"]))
    assert not checked["draft"] and checked["prerelease"]
    assert {p.name for p in args.files} <= {a["name"] for a in checked["assets"]}
    print("Published prerelease: " + checked["html_url"], flush=True)


if __name__ == "__main__":
    main()
