#!/usr/bin/env python3
"""Generator infografis editorial cetak (Matplotlib SVG/PNG) & 5 visual interaktif (Plotly)
untuk Audit Data Nyata Markov x Hawkes x Lorenz di Graf v2 dan tesis.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import shutil
import sys
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import plotly
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[2]
GRAPH_V2_DIR = Path(__file__).resolve().parent
if str(GRAPH_V2_DIR) not in sys.path:
    sys.path.insert(0, str(GRAPH_V2_DIR))

from audit_lorenz_hypotheses import HYPOTHESES  # noqa: E402

GRAPH_DATA_PATH = ROOT / "tools/graph_v2/web/data/graph_v2_data.json"
MARKOV_PATH = ROOT / "data/export/model2_markov_audit.json"
HAWKES_STRATUM_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/model_input_candidate/HAWKES_V2_141_ROW_STRATUM_ASSIGNMENT.csv"
HAWKES_ONTO_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/HAWKES_BASELINE_V2_ACTOR_ACTION_OUTCOME_ONTOLOGY.csv"
LINIMASA_PATH = ROOT / "data/research/linimasa_events.csv"

OUT_WEB_DIR = ROOT / "tools/graph_v2/web/assets/visuals"
OUT_THESIS_DIR = ROOT / "docs/thesis/figures/model_explainers"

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
}

STATUS_LABELS = {
    "voc_alliance": "Aliansi VOC",
    "internal_conflict": "Konflik Internal",
    "foreign_orbit": "Orbit Asing (Inggris/Lain)",
    "aceh_dominion": "Dominasi Aceh",
    "independence": "Otonomi Lokal",
    "voc_withdrawal": "Penarikan VOC",
    "relapse_aceh": "Kembali ke Aceh",
}

STATUS_COLORS = {
    "voc_alliance": "#1f5a70",
    "internal_conflict": "#a93226",
    "foreign_orbit": "#c88a2e",
    "aceh_dominion": "#5c4a72",
    "independence": "#3f7356",
    "voc_withdrawal": "#7f6a52",
    "relapse_aceh": "#8c8c8c",
}

LORENZ_SHORT_NAMES = {
    "BIF-1686-BANTEN": "1686 · Pelarian 2 Pangeran Bengkulu",
    "BIF-1705-KERBAU": "1705 · Denda 1 Kerbau & 1 Budak Salido",
    "BIF-1793-BERGMAN": "1793 · Pembelotan Bergman ke Le Même",
    "BIF-1674": "1674 · Wafat Agmetchia & Pecah Pedalaman",
    "BIF-1681-EKO": "1681 · Gempa & Banjir Tambang Salido",
    "BIF-1718-TIMUR": "1718 · Putri Djamilan & Radja Ketjil",
    "BIF-1636": "1636 · Wafat Iskandar Muda & Traktat 1659",
    "BIF-1663": "1667 · Rekayasa Stadhouder & Banting-Balik",
    "BIF-1692-ADAT": "1692 · Penggeledahan Rumah Radja Parampoan",
    "BIF-1738-BAWAH": "1738 · Pelarian 4 Budak Madagaskar",
    "BIF-1680-MATERAI": "1680 · Audit Materai Suruaso (Nader Verbond)",
    "BIF-1690-ROTE": "1690 · Penebusan Tunai 17 Budak Rote",
    "BIF-1702-PAUH": "1702 · Surat Palsu Pauh & Een Gelijck Gesag",
    "BIF-1705-INDRAPURA": "1705 · Seruan Pagaruyung Diserahkan ke VOC",
    "BIF-1713-NISAN": "1713 · Sitaan 2 Batu Nisan & Blokade Darek",
    "BIF-1732-BINNEWIJSEND": "1732 · Binnewijsend & 20 Visum → Tutup 1738",
}

VERDICT_SHORT = {
    "PREVENTIVE_BUTTERFLY": "Kupu-Kupu Preventif",
    "GENERATIVE_BUTTERFLY": "Kupu-Kupu Generatif",
    "COMPOUND_OR_ELITE_BIFURCATION": "Bifurkasi Majemuk",
    "MACRO_OR_INSTITUTIONAL_CASCADE": "Kaskade Makro",
    "DAMPED_OR_POST_HOC_CONTROL": "Teredam / Kontrol",
}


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
        "axes.titlesize": 12,
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
    })


def save_fig_both(fig: plt.Figure, stem: str) -> None:
    for out_dir in (OUT_WEB_DIR, OUT_THESIS_DIR):
        fig.savefig(out_dir / f"{stem}.svg", format="svg", bbox_inches="tight", dpi=300)
        fig.savefig(out_dir / f"{stem}.png", format="png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def write_plotly_both(fig: go.Figure, filename: str) -> None:
    fig.write_html(
        str(OUT_WEB_DIR / filename),
        include_plotlyjs="./plotly.min.js",
        config={"displayModeBar": False, "responsive": True},
    )
    fig.write_html(
        str(OUT_THESIS_DIR / filename),
        include_plotlyjs=True,
        config={"displayModeBar": True, "responsive": True},
    )


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return p, max(0.0, center - half), min(1.0, center + half)


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _wrap_html(text: str, width: int = 62) -> str:
    return "<br>".join(textwrap.wrap(text, width=width))


# 1. MARKOV SANKEY INTERAKTIF (PLOTLY)
def build_markov_sankey(m2: dict) -> None:
    datasets = m2["datasets"]
    ordered_states = [
        "voc_alliance",
        "internal_conflict",
        "foreign_orbit",
        "aceh_dominion",
        "independence",
        "voc_withdrawal",
        "relapse_aceh",
    ]

    def make_sankey_trace(ds_key: str, visible: bool) -> go.Sankey:
        counts = datasets[ds_key]["counts"]
        node_labels = [f"{STATUS_LABELS[s]} (Awal)" for s in ordered_states] + [
            f"{STATUS_LABELS[s]} (Berikut)" for s in ordered_states
        ]
        node_colors = [STATUS_COLORS[s] for s in ordered_states] * 2

        sources, targets, values, link_colors, custom_hover = [], [], [], [], []
        n_states = len(ordered_states)
        for i, src in enumerate(ordered_states):
            row = counts.get(src, {})
            row_tot = sum(int(v) for v in row.values())
            for j, dst in enumerate(ordered_states):
                cnt = int(row.get(dst, 0))
                if cnt <= 0:
                    continue
                pct = (100.0 * cnt / row_tot) if row_tot else 0.0
                sources.append(i)
                targets.append(n_states + j)
                values.append(cnt)
                link_colors.append(_hex_to_rgba(STATUS_COLORS[src], 0.34))
                custom_hover.append(
                    f"<b>{STATUS_LABELS[src]} → {STATUS_LABELS[dst]}</b><br>"
                    f"Frekuensi tercatat: <b>{cnt}</b> dari {row_tot} ({pct:.1f}%)<br>"
                    f"<i>Kasus kecil tetap bermakna secara historis dan ditelaah lewat close reading.</i>"
                )

        return go.Sankey(
            visible=visible,
            arrangement="snap",
            node=dict(
                pad=18,
                thickness=18,
                line=dict(color=PALETTE["ink"], width=0.6),
                label=node_labels,
                color=node_colors,
                hovertemplate="%{label}<br>Total aliran: %{value}<extra></extra>",
            ),
            link=dict(
                source=sources,
                target=targets,
                value=values,
                color=link_colors,
                customdata=custom_hover,
                hovertemplate="%{customdata}<extra></extra>",
            ),
        )

    fig = go.Figure(
        data=[
            make_sankey_trace("corpus_345_all_including_htr_unchecked", True),
            make_sankey_trace("corpus_345_verified_only", False),
        ]
    )

    fig.update_layout(
        title=dict(
            text=(
                "<b>Alur Perpindahan Dominasi Pelabuhan (Model 2 Markov)</b><br>"
                "<span style='font-size:11.5px;color:#5a6670'>"
                "Klik tombol di kanan atas untuk membandingkan Set Penuh (223 transisi) vs Sumber Terverifikasi (110 transisi) · Kembali ke Aceh = 0 kasus</span>"
            ),
            x=0.02,
            y=0.98,
            yanchor="top",
            font=dict(size=14.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        updatemenus=[
            dict(
                type="buttons",
                direction="right",
                active=0,
                x=0.98,
                xanchor="right",
                y=1.12,
                yanchor="top",
                bgcolor="#efe8d8",
                bordercolor="#cbbda5",
                font=dict(size=11, color=PALETTE["ink"]),
                buttons=[
                    dict(label="Set Penuh (223 transisi)", method="update", args=[{"visible": [True, False]}]),
                    dict(label="Sumber Terverifikasi (110 transisi)", method="update", args=[{"visible": [False, True]}]),
                ],
            )
        ],
        font=dict(size=11.5, color=PALETTE["ink"], family="DejaVu Sans, Arial, sans-serif"),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        margin=dict(l=20, r=20, t=118, b=58),
        height=500,
        annotations=[
            dict(
                x=0.0,
                y=-0.11,
                xref="paper",
                yref="paper",
                showarrow=False,
                text="Sumber: model2_markov_audit.json · Ketebalan pita mencerminkan frekuensi urutan arsip; kasus berfrekuensi kecil (mis. Otonomi Lokal / Penarikan VOC) tetap wajib dibaca dekat.",
                font=dict(size=10, color=PALETTE["muted"]),
            )
        ],
    )
    write_plotly_both(fig, "markov_sankey_interactive.html")


# 2. MARKOV DUMBBELL (MATPLOTLIB CETAK + PLOTLY INTERAKTIF)
def _extract_top_markov_pairs(m2: dict) -> list[dict]:
    ds_all = m2["datasets"]["corpus_345_all_including_htr_unchecked"]["counts"]
    ds_ver = m2["datasets"]["corpus_345_verified_only"]["counts"]

    all_pairs = []
    for src, row in ds_all.items():
        row_tot = sum(int(v) for v in row.values())
        for dst, cnt in row.items():
            if cnt > 0:
                all_pairs.append((src, dst, int(cnt), row_tot))
    all_pairs.sort(key=lambda x: (-x[2], x[0], x[1]))
    top_pairs = all_pairs[:7][::-1]

    rows = []
    for src, dst, cnt_all, tot_all in top_pairs:
        p, lo, hi = wilson_ci(cnt_all, tot_all)
        vrow = ds_ver.get(src, {})
        tot_ver = sum(int(v) for v in vrow.values())
        cnt_ver = int(vrow.get(dst, 0))
        pv, lov, hiv = wilson_ci(cnt_ver, tot_ver)
        rows.append({
            "label": f"{STATUS_LABELS[src]} → {STATUS_LABELS[dst]}",
            "cnt_all": cnt_all, "tot_all": tot_all, "p_all": p * 100, "lo_all": lo * 100, "hi_all": hi * 100,
            "cnt_ver": cnt_ver, "tot_ver": tot_ver, "p_ver": pv * 100, "lo_ver": lov * 100, "hi_ver": hiv * 100,
        })
    return rows


def build_fig1_markov_dumbbell(m2: dict) -> None:
    rows = _extract_top_markov_pairs(m2)
    labels = [r["label"] for r in rows]
    y = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10.5, 5.5))

    for idx, r in enumerate(rows):
        ax.plot([r["p_all"], r["p_ver"]], [y[idx], y[idx]], color="#b9ae9a", lw=2.4, zorder=1)

    ax.errorbar(
        [r["p_all"] for r in rows], y + 0.12,
        xerr=[[r["p_all"] - r["lo_all"] for r in rows], [r["hi_all"] - r["p_all"] for r in rows]],
        fmt="o", color=PALETTE["terracotta"], ecolor=PALETTE["terracotta"],
        elinewidth=1.4, capsize=3, markersize=7.5, label="Set Penuh (termasuk HTR belum dicek)", zorder=3,
    )
    ax.errorbar(
        [r["p_ver"] for r in rows], y - 0.12,
        xerr=[[r["p_ver"] - r["lo_ver"] for r in rows], [r["hi_ver"] - r["p_ver"] for r in rows]],
        fmt="s", color=PALETTE["blue"], ecolor=PALETTE["blue"],
        elinewidth=1.4, capsize=3, markersize=7.0, label="Sumber Terverifikasi Saja", zorder=4,
    )

    for idx, r in enumerate(rows):
        ax.text(r["hi_all"] + 1.8, y[idx] + 0.13, f"{r['p_all']:.0f}% ({r['cnt_all']}/{r['tot_all']})",
                va="center", fontsize=8, color=PALETTE["terracotta"], fontweight="bold")
        ax.text(r["hi_ver"] + 1.8, y[idx] - 0.15, f"{r['p_ver']:.0f}% ({r['cnt_ver']}/{r['tot_ver']})",
                va="center", fontsize=8, color=PALETTE["blue"])

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9, fontweight="bold")
    ax.set_xlim(0, 114)
    ax.set_xlabel("Proporsi Transisi dari Kondisi Awal (%) · Garis horisontal = Batas Generalisasi Statistik (Wilson 95%)")
    ax.grid(axis="x", linestyle="--", linewidth=0.7, color=PALETTE["grid"], alpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", frameon=True, facecolor=PALETTE["surface"], edgecolor=PALETTE["grid"], fontsize=8.5)

    fig.text(0.01, 0.98, "Setelah Konflik atau Aliansi, Ke Arah Mana Pelabuhan Bergeser?", fontsize=13.5, fontweight="bold", family="Georgia", va="top")
    fig.text(0.01, 0.925, "Perbandingan 7 pasangan transisi terbanyak (Set Penuh 223 transisi vs Sumber Terverifikasi 110 transisi)", fontsize=9.5, color=PALETTE["muted"], va="top")
    fig.text(
        0.01, 0.01,
        "Catatan Historiografis: Rentang garis lebar menandakan frekuensi kemunculan kecil (mis. Dominasi Aceh n=9)—bukan berarti peristiwanya kurang bermakna atau boleh diabaikan.\n"
        "Garis ini hanya membatasi generalisasi persentase statistik dan menjadi penanda wajib pembacaan dekat (close reading) arsip; kembali ke Aceh = 0 kasus.",
        fontsize=7.9, color=PALETTE["muted"],
    )
    fig.tight_layout(rect=[0.0, 0.065, 1.0, 0.89])
    save_fig_both(fig, "fig1_markov_dumbbell")


def build_markov_dumbbell_interactive(m2: dict) -> None:
    rows = _extract_top_markov_pairs(m2)
    labels = [r["label"] for r in rows]
    fig = go.Figure()

    for r in rows:
        fig.add_trace(go.Scatter(
            x=[r["p_all"], r["p_ver"]],
            y=[r["label"], r["label"]],
            mode="lines",
            line=dict(color="#b9ae9a", width=2.5),
            hoverinfo="skip",
            showlegend=False,
        ))

    fig.add_trace(go.Scatter(
        x=[r["p_all"] for r in rows],
        y=labels,
        mode="markers",
        name="Set Penuh (223 transisi)",
        marker=dict(color=PALETTE["terracotta"], size=11, symbol="circle"),
        error_x=dict(
            type="data",
            symmetric=False,
            array=[r["hi_all"] - r["p_all"] for r in rows],
            arrayminus=[r["p_all"] - r["lo_all"] for r in rows],
            color=PALETTE["terracotta"],
            thickness=1.6,
            width=5,
        ),
        customdata=[
            f"<b>{r['label']}</b><br>Set Penuh: <b>{r['p_all']:.1f}%</b> ({r['cnt_all']}/{r['tot_all']})<br>"
            f"Rentang Wilson 95%: {r['lo_all']:.1f}% – {r['hi_all']:.1f}%<br>"
            f"<i>Batas statistik ini tidak mengecilkan arti kasus berfrekuensi kecil; setiap kejadian langka ditelaah lewat close reading.</i>"
            for r in rows
        ],
        hovertemplate="%{customdata}<extra></extra>",
    ))

    fig.add_trace(go.Scatter(
        x=[r["p_ver"] for r in rows],
        y=labels,
        mode="markers",
        name="Sumber Terverifikasi (110 transisi)",
        marker=dict(color=PALETTE["blue"], size=10, symbol="square"),
        error_x=dict(
            type="data",
            symmetric=False,
            array=[r["hi_ver"] - r["p_ver"] for r in rows],
            arrayminus=[r["p_ver"] - r["lo_ver"] for r in rows],
            color=PALETTE["blue"],
            thickness=1.6,
            width=5,
        ),
        customdata=[
            f"<b>{r['label']}</b><br>Sumber Terverifikasi: <b>{r['p_ver']:.1f}%</b> ({r['cnt_ver']}/{r['tot_ver']})<br>"
            f"Rentang Wilson 95%: {r['lo_ver']:.1f}% – {r['hi_ver']:.1f}%<br>"
            f"<i>Batas statistik ini tidak mengecilkan arti kasus berfrekuensi kecil; setiap kejadian langka ditelaah lewat close reading.</i>"
            for r in rows
        ],
        hovertemplate="%{customdata}<extra></extra>",
    ))

    fig.update_layout(
        title=dict(
            text="<b>Setelah Konflik atau Aliansi, Ke Arah Mana Pelabuhan Bergeser?</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Arahkan kursor ke titik atau garis rentang untuk membaca pecahan kasus & catatan historiografis</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        xaxis=dict(title="Proporsi Transisi dari Kondisi Awal (%)", range=[0, 108], gridcolor=PALETTE["grid"]),
        yaxis=dict(automargin=True),
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0.0),
        margin=dict(l=20, r=20, t=105, b=115),
        height=510,
        annotations=[dict(
            x=0.0, y=-0.30, xref="paper", yref="paper", showarrow=False,
            text="Catatan Historiografis: Rentang garis lebar menandakan frekuensi kecil (bukan kurang bermakna) dan menjadi penanda wajib close reading arsip.",
            font=dict(size=10, color=PALETTE["muted"]),
        )],
    )
    write_plotly_both(fig, "markov_dumbbell_interactive.html")


# 3. HAWKES READINESS (MATPLOTLIB CETAK + PLOTLY INTERAKTIF)
def _load_hawkes_rows() -> list[dict]:
    linimasa_by_hash: dict[str, dict] = {}
    if LINIMASA_PATH.is_file():
        with LINIMASA_PATH.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                key = "|".join([
                    r.get("source_document", ""),
                    r.get("source_page", ""),
                    r.get("book_page", ""),
                    r.get("event_date_raw", ""),
                    r.get("title", ""),
                ])
                linimasa_by_hash[hashlib.sha1(key.encode("utf-8")).hexdigest()[:4]] = r

    with HAWKES_ONTO_PATH.open(encoding="utf-8") as f:
        onto = {r["event_id"]: r for r in csv.DictReader(f)}
    with HAWKES_STRATUM_PATH.open(encoding="utf-8") as f:
        strat = list(csv.DictReader(f))

    tier_labels = {
        "E1_SOURCE_VERIFIED": "E1 Sumber Primer",
        "E2_PROVENANCE_AUDITED_NOT_SOURCE_REVERIFIED": "E2 Provenans Diaudit",
        "E3_METADATA_ONLY_OR_INSUFFICIENT": "E3 Metadata Saja",
        "E0_CONFIRMED_DEFECT": "E0 Defek Tercatat",
    }

    out = []
    for sr in strat:
        eid = sr["event_id"]
        o = onto.get(eid, {})
        lm = linimasa_by_hash.get(eid.split("-")[-1], {})
        m = re.match(r"EVT-(\d{4})-", eid)
        yr = int(m.group(1)) if m else None
        p = sr["precision_status"].strip()
        if p == "exact_day":
            pg = "Hari Tepat"
        elif p in ("month", "month_or_range", "year", "range"):
            pg = "Bulan / Tahun / Rentang"
        else:
            pg = "Kosong / Tidak Tercatat"

        raw_loc = (lm.get("fort_name") or "").strip() or (o.get("location") or "").strip()
        loc = "Lintas Pelabuhan / Regional" if (not raw_loc or raw_loc == "UNRESOLVED") else raw_loc
        title = (lm.get("title") or "").strip() or (o.get("action_project_analytic_category") or "Peristiwa arsip").strip()
        if len(title) > 78:
            title = title[:75].rstrip() + "..."
        date_raw = (lm.get("event_date_raw") or "").strip() or (str(yr) if yr else "Tanpa tanggal")
        cat = (lm.get("event_type") or o.get("action_project_analytic_category") or "arsip").strip()
        src_doc = (lm.get("source_document") or sr.get("provenance_status") or "").strip()
        if src_doc == "PROVENANCE_AMBIGUOUS":
            src_doc = "Sumber perlu audit"
        ev_tier = sr["evidence_tier"].strip()

        out.append({
            "event_id": eid,
            "year": yr,
            "date_raw": date_raw,
            "title": title,
            "category": cat,
            "source_doc": src_doc,
            "evidence_tier": ev_tier,
            "tier_label": tier_labels.get(ev_tier, ev_tier),
            "precision_status": p,
            "prec_group": pg,
            "location": loc,
        })
    return out


def build_fig2_hawkes_readiness() -> None:
    rows = _load_hawkes_rows()
    bins = list(range(1600, 1795, 5))
    by_group_years: dict[str, list[int]] = defaultdict(list)
    tier_counts, prec_counts = Counter(), Counter()
    for r in rows:
        if r["year"] and 1600 <= r["year"] <= 1790:
            by_group_years[r["prec_group"]].append(r["year"])
        tier_counts[r["evidence_tier"]] += 1
        prec_counts[r["prec_group"]] += 1

    fig = plt.figure(figsize=(10.5, 6.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.45, 1.0], hspace=0.45)

    ax1 = fig.add_subplot(gs[0])
    groups = ["Hari Tepat", "Bulan / Tahun / Rentang", "Kosong / Tidak Tercatat"]
    g_colors = [PALETTE["blue"], PALETTE["ochre"], PALETTE["brick"]]
    ax1.hist([by_group_years[g] for g in groups], bins=bins, stacked=True, color=g_colors, edgecolor=PALETTE["paper"], linewidth=0.7, label=groups)
    ax1.annotate("1660–1667: Traktat & Konsolidasi", xy=(1665, 22), xytext=(1635, 26),
                 arrowprops=dict(arrowstyle="->", color=PALETTE["ink"], lw=1.0), fontsize=8.2, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc=PALETTE["surface"], ec=PALETTE["grid"]))
    ax1.annotate("1680-an: Persaingan EIC & Salido", xy=(1685, 22), xytext=(1704, 25),
                 arrowprops=dict(arrowstyle="->", color=PALETTE["ink"], lw=1.0), fontsize=8.2, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc=PALETTE["surface"], ec=PALETTE["grid"]))
    ax1.set_title("A. Sebaran Tahun 141 Kandidat Peristiwa Menurut Ketajaman Tanggal (per 5 Tahun)", loc="left", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Jumlah Kandidat")
    ax1.set_xlim(1598, 1790)
    ax1.grid(axis="y", linestyle="--", linewidth=0.7, color=PALETTE["grid"], alpha=0.8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor=PALETTE["surface"], edgecolor=PALETTE["grid"], fontsize=8)

    ax2 = fig.add_subplot(gs[1])
    total = len(rows)
    tier_order = [
        ("E1_SOURCE_VERIFIED", "E1 Sumber Primer", PALETTE["sage"]),
        ("E2_PROVENANCE_AUDITED_NOT_SOURCE_REVERIFIED", "E2 Provenans Diaudit", PALETTE["blue"]),
        ("E3_METADATA_ONLY_OR_INSUFFICIENT", "E3 Metadata Saja", PALETTE["ochre"]),
        ("E0_CONFIRMED_DEFECT", "E0 Defek Tercatat", PALETTE["brick"]),
    ]
    left = 0.0
    for key, lbl, col in tier_order:
        val = tier_counts.get(key, 0)
        pct = 100.0 * val / total
        ax2.barh(1.0, pct, left=left, height=0.45, color=col, edgecolor=PALETTE["paper"], linewidth=1.2)
        if pct >= 8:
            ax2.text(left + pct / 2, 1.0, f"{lbl}\n{val} ({pct:.1f}%)", ha="center", va="center", color="#fff", fontsize=8, fontweight="bold")
        elif val > 0:
            ax2.text(left + pct / 2, 1.32, f"{lbl}: {val}", ha="center", va="bottom", color=col, fontsize=7.5, fontweight="bold")
        left += pct

    left = 0.0
    for key, col in zip(groups, g_colors):
        val = prec_counts.get(key, 0)
        pct = 100.0 * val / total
        ax2.barh(0.0, pct, left=left, height=0.45, color=col, edgecolor=PALETTE["paper"], linewidth=1.2)
        ax2.text(left + pct / 2, 0.0, f"{key}\n{val} ({pct:.1f}%)", ha="center", va="center", color="#fff", fontsize=8, fontweight="bold")
        left += pct

    ax2.set_yticks([0.0, 1.0])
    ax2.set_yticklabels(["Ketajaman Tanggal", "Lapisan Bukti"], fontsize=9.5, fontweight="bold")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(-0.45, 1.65)
    ax2.set_xlabel("Persentase dari 141 Baris Kandidat (%)")
    ax2.set_title("B. Papan Kesiapan Arsip: Mengapa Uji Efek Domino (G_causal = 0) Belum Bisa Dijalankan (0/10 PASS)", loc="left", fontsize=10, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.text(0.01, 0.985, "Mengapa Rem Uji Efek Domino (Hawkes) Masih Ditarik? (0/10 Gerbang)", fontsize=13.5, fontweight="bold", family="Georgia", va="top")
    fig.text(0.01, 0.935, "Uji penularan antar-kejadian membutuhkan tanggal hari tepat dan verifikasi sumber primer; baru 1 dari 141 baris berstatus E1 Sumber Primer.", fontsize=9.2, color=PALETTE["muted"], va="top")
    fig.text(0.01, 0.01, "Sumber: HAWKES_V2_141_ROW_STRATUM_ASSIGNMENT.csv (141 baris kandidat) · Mayoritas baris (101) berstatus E2 Provenans Diaudit.", fontsize=8, color=PALETTE["muted"])
    fig.subplots_adjust(left=0.14, right=0.98, top=0.86, bottom=0.11)
    save_fig_both(fig, "fig2_hawkes_readiness")


def build_hawkes_readiness_interactive() -> None:
    rows = _load_hawkes_rows()
    bin_starts = list(range(1600, 1790, 5))
    groups = ["Hari Tepat", "Bulan / Tahun / Rentang", "Kosong / Tidak Tercatat"]
    g_colors = {
        "Hari Tepat": PALETTE["blue"],
        "Bulan / Tahun / Rentang": PALETTE["ochre"],
        "Kosong / Tidak Tercatat": PALETTE["brick"],
    }

    buckets: dict[tuple[int, str], list[dict]] = defaultdict(list)
    tier_counts, prec_counts = Counter(), Counter()
    for r in rows:
        if r["year"] and 1600 <= r["year"] <= 1789:
            b = (r["year"] // 5) * 5
            buckets[(b, r["prec_group"])].append(r)
        tier_counts[r["evidence_tier"]] += 1
        prec_counts[r["prec_group"]] += 1

    fig = make_subplots(
        rows=2, cols=1, row_heights=[0.55, 0.45], vertical_spacing=0.25,
        subplot_titles=(
            "A. Sebaran 141 Kandidat per 5 Tahun (Arahkan kursor untuk melihat tanggal, lokasi, & judul peristiwa)",
            "B. Papan Kesiapan Arsip: Lapisan Bukti vs Ketajaman Tanggal (0/10 Gerbang Kausal)",
        ),
    )

    for grp in groups:
        xs = [f"{b}–{b+4}" for b in bin_starts]
        ys = [len(buckets[(b, grp)]) for b in bin_starts]
        hovers = []
        for b in bin_starts:
            items = buckets[(b, grp)]
            if not items:
                hovers.append(f"<b>{b}–{b+4}</b> · {grp}: 0 baris")
            else:
                ex = "<br>".join(
                    f"• <b>{x['date_raw']}</b> · {x['location']} ({x['category']}, {x['source_doc']}) — {x['title']}"
                    for x in items[:3]
                )
                more = f"<br><i>...dan {len(items) - 3} peristiwa lain pada blok 5 tahun ini</i>" if len(items) > 3 else ""
                hovers.append(f"<b>{b}–{b+4} · {grp}</b><br>Jumlah: <b>{len(items)}</b> kandidat<br>{ex}{more}")
        fig.add_trace(
            go.Bar(x=xs, y=ys, name=grp, marker_color=g_colors[grp], customdata=hovers, hovertemplate="%{customdata}<extra></extra>"),
            row=1, col=1,
        )

    total = len(rows)
    tier_meta = [
        ("E1_SOURCE_VERIFIED", "E1 Sumber Primer", PALETTE["sage"], "Sudah dibaca ulang langsung pada sumber primer."),
        ("E2_PROVENANCE_AUDITED_NOT_SOURCE_REVERIFIED", "E2 Provenans Diaudit", PALETTE["blue"], "Jejak asal arsip diaudit, tetapi belum dibaca ulang baris sumber primernya."),
        ("E3_METADATA_ONLY_OR_INSUFFICIENT", "E3 Metadata Saja", PALETTE["ochre"], "Baru metadata ringkas / asal-usul masih ambigu untuk pemodelan kausal."),
        ("E0_CONFIRMED_DEFECT", "E0 Defek Tercatat", PALETTE["brick"], "Baris memiliki cacat tanggal/entri tercatat sehingga ditahan."),
    ]
    for key, lbl, col, desc in tier_meta:
        val = tier_counts.get(key, 0)
        pct = 100.0 * val / total
        fig.add_trace(
            go.Bar(
                y=["Lapisan Bukti"], x=[pct], orientation="h", name=lbl, marker_color=col, showlegend=False,
                text=f"{lbl}: {val}" if pct >= 11 else "", textposition="inside",
                customdata=[f"<b>{lbl}</b><br>{val} dari {total} baris ({pct:.1f}%)<br>{_wrap_html(desc, 50)}"],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    prec_desc = {
        "Hari Tepat": "Tanggal hari tepat tersedia — syarat minimal untuk menghitung jarak hari antar-peristiwa.",
        "Bulan / Tahun / Rentang": "Hanya diketahui bulan, tahun, atau rentang — menyulitkan urutan hari tepat.",
        "Kosong / Tidak Tercatat": "Tanggal belum terisi atau belum selesai diidentifikasi pada baris pilot.",
    }
    for grp in groups:
        val = prec_counts.get(grp, 0)
        pct = 100.0 * val / total
        fig.add_trace(
            go.Bar(
                y=["Ketajaman Tanggal"], x=[pct], orientation="h", name=grp, marker_color=g_colors[grp], showlegend=False,
                text=f"{grp}: {val} ({pct:.0f}%)" if pct >= 14 else "", textposition="inside",
                customdata=[f"<b>{grp}</b><br>{val} dari {total} baris ({pct:.1f}%)<br>{_wrap_html(prec_desc[grp], 50)}"],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    fig.update_layout(
        barmode="stack",
        title=dict(
            text="<b>Mengapa Rem Uji Efek Domino (Hawkes) Masih Ditarik? (0/10 Gerbang)</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Arahkan kursor ke batang untuk memeriksa contoh peristiwa nyata & alasan penahanan gerbang kausal</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.15, x=0.0),
        margin=dict(l=20, r=20, t=118, b=100),
        height=600,
    )
    fig.update_annotations(font_size=11)
    fig.update_xaxes(tickangle=-40, row=1, col=1)
    fig.update_yaxes(title_text="Kandidat", gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_xaxes(title_text="Persentase dari 141 Kandidat (%)", range=[0, 100], row=2, col=1)
    write_plotly_both(fig, "hawkes_readiness_interactive.html")


# 4. LORENZ SCORECARD 16 RANTAI (MATPLOTLIB CETAK + PLOTLY INTERAKTIF)
def _lorenz_cell_style(col_idx: int, raw: str) -> tuple[str, str]:
    if col_idx == 3:
        if raw == "PREVENTIVE":
            return "Preventif", PALETTE["blue"]
        if raw == "GENERATIVE":
            return "Generatif", PALETTE["terracotta"]
        if raw == "LOCAL_DEFECTION_THEN_DAMPED":
            return "Diredam", PALETTE["ochre"]
        return "Tak Terkait", PALETTE["brick"]
    if col_idx == 5:
        if raw == "KORPUS_CETAK":
            return "Korpus Cetak", PALETTE["sage"]
        if raw == "GT_PAGEXML_NA":
            return "GT Citra NA", PALETTE["blue"]
        if raw == "HTR_DIVERIFIKASI_PENELITI":
            return "Citra NA Verif", PALETTE["blue"]
        return "HTR Unchecked", PALETTE["ochre"]
    if raw == "PASS":
        return "Lolos", PALETTE["sage"]
    if raw == "PARTIAL":
        return "Parsial", PALETTE["ochre"]
    return "Gugur", PALETTE["brick"]


def build_fig3_lorenz_scorecard() -> None:
    cols = [
        "L1\nPemicu Kecil",
        "L2\nSituasi Rapuh",
        "L3\nJejak Rantai",
        "L4\nArah Dampak",
        "L5\nLolos Kontrol",
        "L6\nKualitas Arsip",
    ]
    n_rows = len(HYPOTHESES)
    fig, ax = plt.subplots(figsize=(11.5, 9.2))
    ax.set_xlim(-3.9, 7.65)
    ax.set_ylim(-0.6, n_rows + 0.7)
    ax.axis("off")

    ax.text(-3.8, n_rows + 0.15, f"Rantai Peristiwa Historis ({n_rows} Kasus)", ha="left", va="center", fontsize=9.5, fontweight="bold")
    for c_idx, c_title in enumerate(cols):
        ax.text(c_idx, n_rows + 0.2, c_title, ha="center", va="center", fontsize=8.4, fontweight="bold")
    ax.text(6.5, n_rows + 0.15, "Kesimpulan Uji", ha="center", va="center", fontsize=9.5, fontweight="bold")
    ax.plot([-3.85, 7.55], [n_rows - 0.35, n_rows - 0.35], color=PALETTE["ink"], lw=1.1)

    for r_idx, h in enumerate(HYPOTHESES):
        y = n_rows - 1 - r_idx
        if r_idx % 2 == 1:
            ax.add_patch(mpatches.Rectangle((-3.85, y - 0.45), 11.4, 0.9, facecolor=PALETTE["surface"], edgecolor="none", zorder=0))

        ax.text(-3.8, y, LORENZ_SHORT_NAMES.get(h["id"], h["id"]), ha="left", va="center", fontsize=8.3, fontweight="bold")
        vals = [
            h["l1_micro_scale"], h["l2_unstable_initial"], h["l3_traced_mechanism"],
            h["l4_direction"], h["l5_counterfactual_not_damped"], h["l6_epistemic_tier"],
        ]
        for c_idx, raw in enumerate(vals):
            lbl, col = _lorenz_cell_style(c_idx, raw)
            pill = mpatches.FancyBboxPatch(
                (c_idx - 0.44, y - 0.27), 0.88, 0.54,
                boxstyle="round,pad=0.04,rounding_size=0.14",
                facecolor=col, edgecolor="none", zorder=2,
            )
            ax.add_patch(pill)
            ax.text(c_idx, y, lbl, ha="center", va="center", color="#fff", fontsize=7.2, fontweight="bold", zorder=3)

        ax.text(6.5, y, VERDICT_SHORT.get(h["verdict"], h["verdict"]), ha="center", va="center", fontsize=8.0, fontweight="bold", color=PALETTE["ink"])

    fig.text(0.01, 0.985, f"{n_rows} Rantai Efek Kupu-Kupu: Mana yang Meledak, Dipadamkan, atau Kebetulan?", fontsize=13.5, fontweight="bold", family="Georgia", va="top")
    fig.text(0.01, 0.95, "Kartu Skor 6 Pagar Uji Edward N. Lorenz (1963, 1972) — Memisahkan pemicu kecil dari guncangan makro & jebakan urutan waktu", fontsize=9.2, color=PALETTE["muted"], va="top")
    fig.text(
        0.01, 0.01,
        "Perluasan 16 Rantai: mencakup 1680 (Audit Materai Padang), 1690 (Penebusan 17 Budak Rote), 1702 (Pauh–Een Gelijck Gesag), 1705 (Indrapura serahkan surat perang), 1713 (Batu Nisan Priaman), dan 1732–1738 (Binnewijsend & 20 Visum).",
        fontsize=7.9, color=PALETTE["muted"],
    )
    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.925])
    save_fig_both(fig, "fig3_lorenz_scorecard")


def build_lorenz_scorecard_interactive() -> None:
    cols = ["L1 Pemicu Kecil", "L2 Situasi Rapuh", "L3 Jejak Rantai", "L4 Arah Dampak", "L5 Lolos Kontrol", "L6 Kualitas Arsip", "Kesimpulan"]
    color_to_code = {
        PALETTE["sage"]: 0,
        PALETTE["blue"]: 1,
        PALETTE["terracotta"]: 2,
        PALETTE["ochre"]: 3,
        PALETTE["brick"]: 4,
        PALETTE["surface"]: 5,
    }
    colorscale = [
        [0.0, PALETTE["sage"]], [0.16, PALETTE["sage"]],
        [0.17, PALETTE["blue"]], [0.33, PALETTE["blue"]],
        [0.34, PALETTE["terracotta"]], [0.50, PALETTE["terracotta"]],
        [0.51, PALETTE["ochre"]], [0.66, PALETTE["ochre"]],
        [0.67, PALETTE["brick"]], [0.83, PALETTE["brick"]],
        [0.84, PALETTE["surface"]], [1.0, PALETTE["surface"]],
    ]

    ordered = list(reversed(HYPOTHESES))
    y_labels = [LORENZ_SHORT_NAMES.get(h["id"], h["id"]) for h in ordered]
    z_mat, text_mat, hover_mat = [], [], []

    for h in ordered:
        vals = [
            h["l1_micro_scale"], h["l2_unstable_initial"], h["l3_traced_mechanism"],
            h["l4_direction"], h["l5_counterfactual_not_damped"], h["l6_epistemic_tier"],
        ]
        z_row, t_row, h_row = [], [], []
        places_str = ", ".join(h["place_ids"])
        basis_html = _wrap_html(h["basis"], 60)
        for c_idx, raw in enumerate(vals):
            lbl, col = _lorenz_cell_style(c_idx, raw)
            z_row.append(color_to_code.get(col, 3))
            t_row.append(lbl)
            h_row.append(
                f"<b>{h['id']} ({h['trigger_year']}) — {cols[c_idx]}</b><br>"
                f"Status: <b>{lbl}</b> (<code>{raw}</code>)<br>"
                f"Judul: {_wrap_html(h['title'], 58)}<br>"
                f"Wilayah: {places_str}<br>"
                f"Vonis: <b>{h['verdict_label']}</b><br>"
                f"<i>Bukti Arsip:</i> {basis_html}"
            )
        z_row.append(5)
        t_row.append(VERDICT_SHORT.get(h["verdict"], h["verdict"]))
        h_row.append(
            f"<b>{h['id']} ({h['trigger_year']})</b><br>"
            f"Vonis: <b>{h['verdict_label']}</b><br>"
            f"Wilayah: {places_str}<br>"
            f"<i>Bukti Arsip:</i> {basis_html}"
        )
        z_mat.append(z_row)
        text_mat.append(t_row)
        hover_mat.append(h_row)

    fig = go.Figure(data=go.Heatmap(
        z=z_mat,
        x=cols,
        y=y_labels,
        text=text_mat,
        texttemplate="%{text}",
        textfont=dict(size=10.5, color="#ffffff"),
        colorscale=colorscale,
        zmin=0, zmax=5,
        showscale=False,
        xgap=4, ygap=4,
        customdata=hover_mat,
        hovertemplate="%{customdata}<extra></extra>",
    ))
    # Kolom terakhir (Kesimpulan) memakai teks gelap di atas krem: tambahkan anotasi teks atau biarkan kontras; agar terbaca jelas, overlay teks gelap di kolom 6:
    for r_i, h in enumerate(ordered):
        fig.add_annotation(
            x="Kesimpulan", y=y_labels[r_i],
            text=f"<b>{VERDICT_SHORT.get(h['verdict'], h['verdict'])}</b>",
            showarrow=False, font=dict(size=10.5, color=PALETTE["ink"]),
        )
        text_mat[r_i][6] = ""
    fig.data[0].text = text_mat

    fig.update_layout(
        title=dict(
            text=f"<b>{len(HYPOTHESES)} Rantai Efek Kupu-Kupu: Kartu Skor Interaktif L1–L6</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Arahkan kursor ke sel mana pun untuk membaca rincian peristiwa, wilayah, & kutipan arsip</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        xaxis=dict(side="top", tickangle=-12, tickfont=dict(size=10.5, color=PALETTE["ink"])),
        yaxis=dict(automargin=True, tickfont=dict(size=10, color=PALETTE["ink"])),
        margin=dict(l=20, r=20, t=145, b=30),
        height=650,
    )
    write_plotly_both(fig, "lorenz_scorecard_interactive.html")


# 5. GELOMBANG 12 PELABUHAN (MATPLOTLIB CETAK + PLOTLY INTERAKTIF)
def _compute_ports_top12(gv: dict) -> tuple[list[int], list[tuple[str, str, int, list[int]]]]:
    places_by_id = {p["place_id"]: p for p in gv["places"]}
    decades = list(range(1600, 1790, 10))
    dec_counts: dict[str, Counter] = defaultdict(Counter)
    place_totals: Counter = Counter()

    for e in gv["edges"]:
        ys = e.get("year_start")
        if not isinstance(ys, int) or ys < 1600 or ys > 1789:
            continue
        dec = (ys // 10) * 10
        for pid in (e.get("place_ids") or []):
            if pid in places_by_id:
                dec_counts[pid][dec] += 1
                place_totals[pid] += 1

    top12 = [pid for pid, _ in place_totals.most_common(12)]
    series = []
    for pid in top12:
        vals = [dec_counts[pid].get(d, 0) for d in decades]
        series.append((pid, places_by_id[pid]["canonical_label"], place_totals[pid], vals))
    return decades, series


def build_fig4_ports_small_multiples(gv: dict) -> None:
    decades, series = _compute_ports_top12(gv)
    ymax = max((max(vals) for _, _, _, vals in series), default=10)

    fig, axes = plt.subplots(3, 4, figsize=(11.2, 6.8), sharex=True, sharey=True)
    for idx, (pid, lbl, tot, vals) in enumerate(series):
        ax = axes.flatten()[idx]
        ax.fill_between(decades, vals, color=PALETTE["blue"], alpha=0.22)
        ax.plot(decades, vals, color=PALETTE["blue"], lw=1.8)
        ax.axvline(1663, color=PALETTE["terracotta"], linestyle=":", lw=1.0, alpha=0.85)
        ax.axvline(1674, color=PALETTE["ochre"], linestyle=":", lw=1.0, alpha=0.85)
        ax.set_title(lbl, loc="left", fontsize=9.2, fontweight="bold", pad=4)
        ax.text(0.97, 0.86, f"{tot} sisi", transform=ax.transAxes, ha="right", va="top", fontsize=7.8, color=PALETTE["terracotta"], fontweight="bold")
        ax.grid(axis="y", linestyle="--", lw=0.5, color=PALETTE["grid"], alpha=0.7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_ylim(0, ymax * 1.12)
        ax.set_xticks([1600, 1660, 1720, 1780])

    fig.text(0.01, 0.985, "Kapan Jejak Arsip Menumpuk di Sedikit Pelabuhan, dan Kapan Menyebar?", fontsize=13.5, fontweight="bold", family="Georgia", va="top")
    fig.text(0.01, 0.94, "Profil gelombang 12 wilayah paling aktif di Graf v2 (1600–1785) — Pengganti pembacaan angka Entropi & Fano mentah", fontsize=9.3, color=PALETTE["muted"], va="top")
    fig.text(0.01, 0.012, "Garis putus jingga = 1663 (Traktat Painan) · Garis putus kuning = 1674 (Wafat Agmetchia) · Sumber: graph_v2_data.json (796 simpul, 1.783 sisi aktif).", fontsize=8, color=PALETTE["muted"])
    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.91])
    save_fig_both(fig, "fig4_ports_small_multiples")


def build_ports_small_multiples_interactive(gv: dict) -> None:
    decades, series = _compute_ports_top12(gv)
    ymax = max((max(vals) for _, _, _, vals in series), default=10)
    titles = [f"<b>{lbl}</b> ({tot} sisi)" for _, lbl, tot, _ in series]

    fig = make_subplots(rows=3, cols=4, subplot_titles=titles, shared_xaxes=True, shared_yaxes=True, vertical_spacing=0.14, horizontal_spacing=0.05)
    for idx, (pid, lbl, tot, vals) in enumerate(series):
        r = idx // 4 + 1
        c = idx % 4 + 1
        fig.add_trace(
            go.Scatter(
                x=decades, y=vals, mode="lines+markers",
                line=dict(color=PALETTE["blue"], width=2),
                marker=dict(size=5, color=PALETTE["blue"]),
                fill="tozeroy", fillcolor=_hex_to_rgba(PALETTE["blue"], 0.16),
                showlegend=False,
                customdata=[f"<b>{lbl}</b><br>Dekade {d}-an: <b>{v}</b> sisi bertahun<br>Total wilayah: {tot} sisi" for d, v in zip(decades, vals)],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=r, col=c,
        )
        fig.add_vline(x=1663, line_dash="dot", line_color=PALETTE["terracotta"], line_width=1, row=r, col=c)
        fig.add_vline(x=1674, line_dash="dot", line_color=PALETTE["ochre"], line_width=1, row=r, col=c)

    fig.update_yaxes(range=[0, ymax * 1.12], gridcolor=PALETTE["grid"])
    fig.update_xaxes(tickvals=[1600, 1660, 1720, 1780], gridcolor=PALETTE["grid"])
    fig.update_layout(
        title=dict(
            text="<b>Kapan Jejak Arsip Menumpuk di Sedikit Pelabuhan, dan Kapan Menyebar?</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Garis putus jingga = 1663 (Traktat Painan) · Kuning = 1674 (Wafat Agmetchia) · Arahkan kursor per dekade</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        margin=dict(l=30, r=20, t=112, b=36),
        height=580,
    )
    fig.update_annotations(font_size=10.5)
    write_plotly_both(fig, "ports_small_multiples_interactive.html")


def main() -> None:
    OUT_WEB_DIR.mkdir(parents=True, exist_ok=True)
    OUT_THESIS_DIR.mkdir(parents=True, exist_ok=True)
    configure_matplotlib()

    plotly_js_src = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"
    shutil.copy2(plotly_js_src, OUT_WEB_DIR / "plotly.min.js")

    m2 = json.loads(MARKOV_PATH.read_text(encoding="utf-8"))
    gv = json.loads(GRAPH_DATA_PATH.read_text(encoding="utf-8"))

    build_markov_sankey(m2)
    build_fig1_markov_dumbbell(m2)
    build_markov_dumbbell_interactive(m2)
    build_fig2_hawkes_readiness()
    build_hawkes_readiness_interactive()
    build_fig3_lorenz_scorecard()
    build_lorenz_scorecard_interactive()
    build_fig4_ports_small_multiples(gv)
    build_ports_small_multiples_interactive(gv)

    print(f"Generated 5 interactive Plotly + 4 Matplotlib figures ({len(HYPOTHESES)} Lorenz chains) in:\n  - {OUT_WEB_DIR}\n  - {OUT_THESIS_DIR}")


if __name__ == "__main__":
    main()
