#!/usr/bin/env python3
"""Server pratinjau lokal Graf Wilayah–Aktor–Bukti v2 dengan dukungan `/api/config`.

Meniru pola `tools/enclosure_salido/src/server.rs`:
- Menyajikan aset statis di `tools/graph_v2/web/`.
- Menyajikan `GET /api/config` dari variabel lingkungan `CARTO_BASEMAP_KEY` /
  `PUBLIC_CARTO_BASEMAP_KEY` (atau file `.env` di root repositori bila tidak diset)
  tanpa pernah mencetak nilai kunci ke stdout/log.
"""
import argparse
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "tools/graph_v2/web"


def load_carto_key(env_path: Path | None = None) -> str:
    """Baca CARTO_BASEMAP_KEY atau PUBLIC_CARTO_BASEMAP_KEY dari env atau `.env` lokal."""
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


class GrafV2RequestHandler(SimpleHTTPRequestHandler):
    """Handler statis + `/api/config` & `/api/health` untuk pratinjau lokal Graf v2."""

    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".geojson": "application/geo+json; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".html": "text/html; charset=utf-8",
    }

    def log_message(self, format: str, *args) -> None:
        return  # Keep terminal output concise and free of noisy access logs

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if not getattr(self, "_cache_header_sent", False):
            self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store")
        self._cache_header_sent = True
        self.end_headers()
        self._cache_header_sent = False
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        clean = unquote(self.path.split("?", 1)[0])
        if ".." in clean.split("/"):
            self.send_error(403, "Forbidden")
            return
        if clean.startswith("/atlas/riset/graf/"):
            rel = clean[len("/atlas/riset/graf"):]
            self.path = rel or "/index.html"
            clean = rel
        if clean in ("/api/config", "/api/config/"):
            self._send_json(200, {"carto_basemap_key": load_carto_key()})
            return
        if clean in ("/api/health", "/api/health/"):
            self._send_json(200, {"status": "ok", "service": "graph_v2"})
            return
        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve Graf v2 preview with local /api/config.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8097)
    args = parser.parse_args()

    handler = functools.partial(GrafV2RequestHandler, directory=str(WEB_DIR))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    has_key = bool(load_carto_key())
    print(f"Graf v2 local server listening on http://{args.host}:{args.port} (carto_key_present={has_key})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
