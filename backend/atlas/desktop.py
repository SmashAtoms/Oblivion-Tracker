"""Windows download launcher. Reuse a running Atlas on the same PC."""
import argparse
import http.client
import json
import webbrowser
from .serve import serve

def running(port):
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        client.request("GET", "/api/v1/health")
        response = client.getresponse()
        if response.status == 200:
            result = json.loads(response.read(4096))
            return (isinstance(result, dict) and result.get("service") == "Oblivion Atlas"
                    and result.get("ok") is True and not result.get("test_mode"))
    except (OSError, ValueError, http.client.HTTPException):
        pass
    finally:
        client.close()
    return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    print("OBLIVION ATLAS    |    Classic edition\n")
    if running(args.port):
        print("Already open on this PC at " + url)
        if not args.no_browser and not webbrowser.open(url):
            input("Copy the address above into your browser. Press Enter to close this window.")
    else:
        print("Keep this window open while using Atlas.")
        print("After saving your notes, press Ctrl+C here to stop the app.\n")
        serve(args.port, launch=not args.no_browser)
