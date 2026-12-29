#!/usr/bin/env python3
"""Server pratinjau lokal Ranji 3D v1.1.1 (port 8094) dengan dukungan /api/config untuk API Key peta."""
import argparse
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "tools/adat_viz"


def _read_env_vars(env_path: Path | None = None) -> dict[str, str]:
    wanted = ("CARTO_BASEMAP_KEY", "PUBLIC_CARTO_BASEMAP_KEY", "MAPTILER_API_KEY", "PUBLIC_MAPTILER_API_KEY")
    found: dict[str, str] = {}
    for var_name in wanted:
        val = (os.environ.get(var_name) or "").strip()
        if val:
            found[var_name] = val
    target = env_path if env_path is not None else (ROOT / ".env")
    if target.is_file():
        for raw_line in target.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k.startswith("export "):
                k = k[len("export "):].strip()
            v = v.strip().strip('"').strip("'")
            if k in wanted and v and k not in found:
                found[k] = v
    return found


def load_map_config(env_path: Path | None = None) -> dict[str, str]:
    found = _read_env_vars(env_path)
    return {
        "carto_basemap_key": found.get("CARTO_BASEMAP_KEY") or found.get("PUBLIC_CARTO_BASEMAP_KEY") or "",
        "maptiler_api_key": found.get("MAPTILER_API_KEY") or found.get("PUBLIC_MAPTILER_API_KEY") or "",
    }


class RanjiHandler(SimpleHTTPRequestHandler):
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
        if clean in ("/api/config", "/api/config/", "/atlas/riset/ranji-3d/api/config"):
            self._send_json(200, load_map_config())
            return
        if clean in ("/api/health", "/api/health/"):
            self._send_json(200, {"status": "ok", "service": "ranji_3d"})
            return
        super().do_GET()


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve Ranji 3D local preview with /api/config.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8094)
    args = parser.parse_args()

    handler = functools.partial(RanjiHandler, directory=str(WEB_DIR))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Ranji 3D v1.1.1 server listening on http://{args.host}:{args.port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
