#!/usr/bin/env python3
"""Server pratinjau lokal Diaspora Minangkabau (port 8098) dengan dukungan /api/config."""
import argparse
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = ROOT / "tools/diaspora_minang/web/dist"


def load_carto_key(env_path: Path | None = None) -> str:
    for var_name in ("CARTO_BASEMAP_KEY", "PUBLIC_CARTO_BASEMAP_KEY"):
        val = (os.environ.get(var_name) or "").strip()
        if val:
            return val
    target = env_path if env_path is not None else (ROOT / ".env")
    if not target.is_file():
        return ""
    found: dict[str, str] = {}
    for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[len("export "):].strip()
        v = v.strip().strip('"').strip("'")
        if k in ("CARTO_BASEMAP_KEY", "PUBLIC_CARTO_BASEMAP_KEY") and v:
            found[k] = v
    return found.get("CARTO_BASEMAP_KEY") or found.get("PUBLIC_CARTO_BASEMAP_KEY") or ""


class DiasporaHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        super().end_headers()

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        clean = self.path.split("?", 1)[0]
        if ".." in clean:
            self._send_json(400, {"error": "invalid_path"})
            return
        if clean in ("/", "/index.html"):
            self.send_response(302)
            self.send_header("Location", "/atlas/riset/diaspora/")
            self.end_headers()
            return
        if clean in ("/api/config", "/api/config/", "/atlas/riset/diaspora/api/config"):
            self._send_json(200, {"carto_basemap_key": load_carto_key()})
            return
        if clean in ("/api/health", "/api/health/"):
            self._send_json(200, {"status": "ok", "service": "diaspora_minang"})
            return
        prefix = "/atlas/riset/diaspora"
        if clean.startswith(prefix):
            rel = clean[len(prefix):] or "/"
            self.path = rel
        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve Diaspora Minangkabau static Astro dist.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8098)
    args = parser.parse_args()

    handler = functools.partial(DiasporaHandler, directory=str(DIST_DIR))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Diaspora Minangkabau server listening on http://{args.host}:{args.port}/atlas/riset/diaspora/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
