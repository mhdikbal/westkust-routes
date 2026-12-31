#!/usr/bin/env python3
"""Capture fresh high-DPI screenshots of the 4 production Digital Humanities apps
(Ranji 3D v2, Graf v2.2, Panglima -> Regen, Diaspora Minangkabau) with live
working basemaps and stitch them into Fig. 2 (docs/journal_figures/fig7_research_apps_composite.png).
"""
from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs/journal_figures"
SCRATCH_DIR = Path("/tmp/westkust_fig2_shots")
OUT_PNG = OUT_DIR / "fig7_research_apps_composite.png"

MOUNT_MAP = [
    ("/atlas/riset/ranji-3d/", ROOT / "tools/ranji_3d_v2/web/dist"),
    ("/atlas/riset/graf/regen/", ROOT / "tools/graph_v2/web/regen"),
    ("/atlas/riset/graf/", ROOT / "tools/graph_v2/web"),
    ("/atlas/riset/diaspora/", ROOT / "tools/diaspora_minang/web/dist"),
]


class MultiMountHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        for prefix, target_dir in MOUNT_MAP:
            if clean == prefix.rstrip("/"):
                clean = prefix
            if clean.startswith(prefix):
                rel = clean[len(prefix) :].lstrip("/")
                full = target_dir / rel
                if full.is_dir():
                    full = full / "index.html"
                return str(full)
        return str(ROOT / clean.lstrip("/"))

    def log_message(self, format: str, *args) -> None:  # quiet
        pass


def start_server() -> tuple[socketserver.TCPServer, int]:
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), MultiMountHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def capture_panels(port: int) -> list[tuple[str, Path]]:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{port}"
    specs = [
        (
            "(A) Ranji 3D v2: Bukit Barisan Topographic Prosopography (594 Holders, 44 Polities)",
            f"{base}/atlas/riset/ranji-3d/",
            SCRATCH_DIR / "panel_a_ranji3d.png",
            "ranji",
        ),
        (
            "(B) Graf v2.2: Multi-Corpus Knowledge Graph & DH Lab (75 Places, 1,247 Nodes)",
            f"{base}/atlas/riset/graf/",
            SCRATCH_DIR / "panel_b_graf.png",
            "graf",
        ),
        (
            "(C) Panglima -> Regen: Institutional Transitions & Spatial Map (93 Transitions, 1631–1799)",
            f"{base}/atlas/riset/graf/regen/",
            SCRATCH_DIR / "panel_c_regen.png",
            "regen",
        ),
        (
            "(D) Diaspora Minangkabau: Maritime Exile & Archival Voyages (49 Persons, 39 Voyages)",
            f"{base}/atlas/riset/diaspora/",
            SCRATCH_DIR / "panel_d_diaspora.png",
            "diaspora",
        ),
    ]

    results: list[tuple[str, Path]] = []
    with sync_playwright() as p:
        launch_args = [
            "--enable-webgl",
            "--ignore-gpu-blocklist",
            "--use-gl=angle",
            "--use-angle=swiftshader",
        ]
        try:
            browser = p.chromium.launch(headless=True, args=launch_args)
        except Exception:
            browser = p.chromium.launch(headless=True, channel="chrome", args=launch_args)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        for title, url, out_path, mode in specs:
            page = ctx.new_page()
            page.goto(url, wait_until="networkidle", timeout=45000)
            page.wait_for_timeout(2500)
            if mode == "ranji":
                # Let Three.js WebGL scene finish initial camera settle
                page.wait_for_timeout(2000)
            elif mode == "graf":
                # Click Spatial Map or keep clean network + KPI overview; wait for D3 layout
                page.wait_for_timeout(1500)
            elif mode == "regen":
                # Scroll slightly so the live Leaflet map of Westkust/Rantau Timur is prominently visible
                page.evaluate("""() => {
                    const mapEl = document.querySelector('#regen-map, .leaflet-container');
                    if (mapEl) mapEl.scrollIntoView({block: 'center'});
                }""")
                page.wait_for_timeout(3500)
            elif mode == "diaspora":
                # Scroll to OceanMap so maritime routes & tiles are prominently visible
                page.evaluate("""() => {
                    const mapEl = document.querySelector('.leaflet-container');
                    if (mapEl) mapEl.scrollIntoView({block: 'center'});
                }""")
                page.wait_for_timeout(3500)

            page.screenshot(path=str(out_path), full_page=False)
            page.close()
            results.append((title, out_path))
            print(f"Captured {out_path.name}")
        browser.close()
    return results


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def compose_grid(panels: list[tuple[str, Path]]) -> None:
    pw, ph = 1440, 900
    hdr_h = 54
    pad = 36
    gap_x = 32
    gap_y = 36

    canvas_w = pad * 2 + pw * 2 + gap_x
    canvas_h = pad * 2 + (ph + hdr_h) * 2 + gap_y
    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = load_font(28)

    coords = [
        (pad, pad),
        (pad + pw + gap_x, pad),
        (pad, pad + ph + hdr_h + gap_y),
        (pad + pw + gap_x, pad + ph + hdr_h + gap_y),
    ]

    for (title, img_path), (x, y) in zip(panels, coords):
        draw.text((x, y + 10), title, fill=(15, 23, 42), font=font)
        im = Image.open(img_path).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y + hdr_h))
        draw.rectangle(
            [x - 1, y + hdr_h - 1, x + pw, y + hdr_h + ph],
            outline=(203, 213, 225),
            width=2,
        )

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT_PNG, dpi=(300, 300), optimize=True)
    print(f"WROTE {OUT_PNG} ({canvas.size[0]}x{canvas.size[1]})")


def main() -> None:
    httpd, port = start_server()
    try:
        panels = capture_panels(port)
    finally:
        httpd.shutdown()
    compose_grid(panels)


if __name__ == "__main__":
    main()
