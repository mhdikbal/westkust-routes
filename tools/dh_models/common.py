#!/usr/bin/env python3
"""Utilitas bersama untuk 6 model komputasional sejarah dalam ranah Digital Humanities."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[2]
GRAPH_DATA_PATH = ROOT / "tools/graph_v2/web/data/graph_v2_data.json"
LINIMASA_PATH = ROOT / "data/research/linimasa_events.csv"
MARKOV_PATH = ROOT / "data/export/model2_markov_audit.json"
HAWKES_STRATUM_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/model_input_candidate/HAWKES_V2_141_ROW_STRATUM_ASSIGNMENT.csv"
TAMBO_EXT_PATH = ROOT / "data/research/adat_tree/tambo_inderapura_external_relations.csv"
ENCLOSURE_PATH = ROOT / "tools/enclosure_salido/web/data/enclosure_data.json"

OUT_WEB_DIR = ROOT / "tools/graph_v2/web/assets/dh_models"
OUT_THESIS_DIR = ROOT / "docs/thesis/figures/dh_models"
SUMMARY_OUT_PATH = ROOT / "tools/graph_v2/web/data/dh_models_summary.json"

PALETTE = {
    "paper": "#faf7f0",
    "surface": "#f3ede0",
    "ink": "#17232c",
    "muted": "#5a6670",
    "grid": "#dfd7c7",
    "terracotta": "#9f5222",
    "blue": "#1f5a70",
    "ochre": "#c88a2e",
    "sage": "#3f7356",
    "brick": "#a93226",
    "slate": "#6c7a86",
    "plum": "#5c4a72",
}


def ensure_dirs() -> None:
    OUT_WEB_DIR.mkdir(parents=True, exist_ok=True)
    OUT_THESIS_DIR.mkdir(parents=True, exist_ok=True)


def configure_matplotlib() -> None:
    plt.rcParams.update({
        "figure.facecolor": PALETTE["paper"],
        "axes.facecolor": PALETTE["paper"],
        "savefig.facecolor": PALETTE["paper"],
        "text.color": PALETTE["ink"],
        "axes.labelcolor": PALETTE["ink"],
        "xtick.color": PALETTE["muted"],
        "ytick.color": PALETTE["muted"],
        "axes.edgecolor": PALETTE["grid"],
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "axes.titlesize": 11.5,
        "axes.labelsize": 9.2,
        "xtick.labelsize": 8.4,
        "ytick.labelsize": 8.4,
    })


def save_fig_both(fig: plt.Figure, stem: str) -> None:
    ensure_dirs()
    fig.savefig(OUT_WEB_DIR / f"{stem}.svg", format="svg", bbox_inches="tight", dpi=300)
    fig.savefig(OUT_THESIS_DIR / f"{stem}.svg", format="svg", bbox_inches="tight", dpi=300)
    fig.savefig(OUT_THESIS_DIR / f"{stem}.png", format="png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def write_plotly_web(fig: go.Figure, filename: str) -> None:
    ensure_dirs()
    fig.write_html(
        str(OUT_WEB_DIR / filename),
        include_plotlyjs="../visuals/plotly.min.js",
        config={"displayModeBar": False, "responsive": True},
    )


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"
