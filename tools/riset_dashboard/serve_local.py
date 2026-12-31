#!/usr/bin/env python3
"""Server pratinjau lokal Dashboard Riset (/atlas/riset/) pada port 8090."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent / "web"


class NoCacheHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description="Pratinjau lokal Dashboard Riset")
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()
    srv = ThreadingHTTPServer((args.bind, args.port), NoCacheHandler)
    print(f"riset_dashboard listening on http://{args.bind}:{args.port}/")
    srv.serve_forever()


if __name__ == "__main__":
    main()
