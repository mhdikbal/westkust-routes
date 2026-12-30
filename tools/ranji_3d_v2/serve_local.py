"""Server lokal port 8095 untuk Ranji 3D v2 (tools/ranji_3d_v2/web/dist)."""
import argparse
import functools
import http.server
from pathlib import Path

DIST_DIR = Path(__file__).resolve().parent / "web" / "dist"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8095)
    args = ap.parse_args()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    srv = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Ranji 3D v2 listening at http://{args.host}:{args.port}/ (serving {DIST_DIR})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
