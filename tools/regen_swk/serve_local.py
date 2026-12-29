#!/usr/bin/env python3
"""Hardened local preview server for the standalone Panglima -> Regen SWK Astro site (/atlas/riset/regen/)."""
from __future__ import annotations

import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent / "web" / "dist"
BASE_PREFIX = "/atlas/riset/regen"


class RegenHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self) -> None:
        clean_path = unquote(self.path.split("?", 1)[0])
        if ".." in clean_path.split("/"):
            self.send_error(403, "Forbidden")
            return
        if clean_path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", f"{BASE_PREFIX}/")
            self.end_headers()
            return
        if clean_path == BASE_PREFIX:
            self.send_response(308)
            self.send_header("Location", f"{BASE_PREFIX}/")
            self.end_headers()
            return
        if clean_path.startswith(f"{BASE_PREFIX}/"):
            rel = clean_path[len(BASE_PREFIX):]
            self.path = rel or "/index.html"
        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8100)
    args = parser.parse_args()
    if not ROOT.is_dir():
        raise SystemExit(f"Dist directory not found: {ROOT}. Run astro build first.")
    handler = functools.partial(RegenHandler, directory=str(ROOT))
    srv = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Serving Panglima -> Regen SWK at http://{args.host}:{args.port}{BASE_PREFIX}/")
    srv.serve_forever()


if __name__ == "__main__":
    main()
