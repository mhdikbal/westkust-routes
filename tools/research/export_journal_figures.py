#!/usr/bin/env python3
"""Tahap C1 — Publication-grade vector (SVG) & 300 DPI PNG figure exporter for:
"From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel
Witnesses, and Archival Silences in the VOC Records of West Sumatra"

Generates 4 deterministic figures in `docs/journal_figures/`:
  1. fig1_archival_optics_asymmetry.{svg,png}
  2. fig2_htr_false_negative_calibration.{svg,png}
  3. fig3_watershed_commodity_network.{svg,png}
  4. fig4_tenure_survival_and_smuggling.{svg,png}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_journal_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PACK_PATH = ROOT / "data/research/journal_computational_evidence_pack.json"
REGEN_MODELS_PATH = ROOT / "data/research/regen_swk/regen_models.json"
OUT_DIR = ROOT / "docs/journal_figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "svg.fonttype": "none",
})

NICE_LABELS = {
    "KAMPAR_SIAK_ROKAN": "Kampar · Siak · Rokan",
    "BATANG_HARI": "Batang Hari · Tambesi",
    "LIMA_PULUH_KOTA_PATAPAHAN": "Lima Puluh Kota · Patapahan",
    "BUO_LINTAU": "Buo · Sumpur Kudus (raw*)",
    "KUANTAN_INDRAGIRI": "Kuantan · Indragiri (Bridge)",
    "MAKHUDUM_SUMANIK": "Sumanik (raw*)",
    "SIJUNJUNG": "Padang Sibusuk · Syeikh Sijoenjong",
    "SIGUNTUR": "Siguntur (Pesisir + Dharmasraya*)",
    "RAJO_ADAT_IBADAT_BASA": "Rajo Adat/Ibadat · Basa Ampek",
    "JAMBU_MINANG_CONTEXT": "Soutan di Jamboe (Barus, non-Jambu Lipo)",
    "PADANG_GANTING_BATIPUAH": "Padang Ganting · Batipuah · Limo Kaum",
    "SURUASO": "Suruaso",
    "SUNGAI_PAGU_KERINCI": "Sungai Pagu · Kerinci",
    "PAGARUYUNG_MINANGKABAU": "Pagaruyung · Minangkabau",
    "KOTO_VII": "VII Koto (Pariaman–Ulakan)",
    "RAO_PASAMAN": "Rao · Pasaman · Air Bangis",
    "SUNGAI_TARAP": "Sungai Tarap",
}


def fig1_asymmetry(pack: dict) -> None:
    rows = [
        r for r in pack["model1_archival_optics_asymmetry"]["rows"]
        if r["asymmetry_A"] is not None and r["entity"] != "PULAU_PUNJUNG_DHARMASRAYA"
    ]
    rows.sort(key=lambda x: x["asymmetry_A"])

    fig, ax = plt.subplots(figsize=(10.4, 7.5))
    ax.axvspan(-1.05, -0.5, color="#fef2f2", alpha=0.75, zorder=0)
    ax.axvspan(-0.5, 0.5, color="#f8fafc", alpha=0.8, zorder=0)
    ax.axvspan(0.5, 1.05, color="#f0fdfa", alpha=0.8, zorder=0)
    ax.axvline(0.0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax.axvline(-0.5, color="#cbd5e1", lw=0.7, ls=":", zorder=1)
    ax.axvline(0.5, color="#cbd5e1", lw=0.7, ls=":", zorder=1)

    y_pos = np.arange(len(rows))
    for i, r in enumerate(rows):
        a = r["asymmetry_A"]
        lo = r["ci95_low"] if r["ci95_low"] is not None else a
        hi = r["ci95_high"] if r["ci95_high"] is not None else a
        col = "#0f766e" if a >= 0.5 else ("#b91c1c" if a <= -0.5 else "#d97706")
        ax.plot([lo, hi], [i, i], color=col, lw=2.0, alpha=0.85, zorder=3)
        ax.scatter([a], [i], color=col, s=46, zorder=4, edgecolors="white", linewidths=0.6)
        n_txt = f" (P:{r['padang_pages']} | E:{r['east_pages']})"
        if (hi - lo) > 1.5:
            # Wide CI spanning [-1, +1]: place label cleanly above the point
            ax.text(a, i + 0.28, f"{a:+.2f}{n_txt}", va="bottom", ha="center", fontsize=7.4, color="#334155")
        elif a >= 0.55:
            ax.text(lo - 0.03, i, f"{a:+.2f}{n_txt}", va="center", ha="right", fontsize=7.5, color="#334155")
        else:
            ax.text(hi + 0.03, i, f"{a:+.2f}{n_txt}", va="center", ha="left", fontsize=7.5, color="#334155")

    ax.set_yticks(y_pos)
    ax.set_yticklabels([NICE_LABELS.get(r["entity"], r["entity"]) for r in rows], fontsize=8.6)
    ax.set_xlim(-1.10, 1.12)
    ax.set_ylim(-0.8, len(rows) + 1.45)
    ax.set_xlabel("Archival-Optics Asymmetry Index  A(e) = (r_East − r_Padang) / (r_East + r_Padang)   [95% Bootstrap CI, B = 2,000]", fontsize=9.0)
    ax.set_title("Fig. 1. Archival-Optics Asymmetry Across 1,055,539 VOC OBP HTR Pages (1681–1780)", fontsize=11.0, pad=12)

    banner_y = len(rows) + 1.18
    ax.text(-0.775, banner_y, "Padang Westkust Optics\n(n = 61,604 pages)", ha="center", va="top", fontsize=8.1, color="#991b1b", fontweight="bold")
    ax.text(0.0, banner_y, "Bi-Coastal\nBridge", ha="center", va="top", fontsize=8.0, color="#b45309", fontweight="bold")
    ax.text(0.775, banner_y, "East-Coast OBP Optics\n(Jambi + Palembang + Malaka,\nn = 95,545 pages)", ha="center", va="top", fontsize=7.9, color="#115e59", fontweight="bold")

    fig.text(
        0.5, 0.012,
        "Bounded Archival Silence (0 verified hits across 2,012 ZIPs + DR/GM/CD/Plakaatboek/EIC): Jambu Lipo, Lubuk Tarok, Bagindo Tan Ameh, Kalambu Suto, Pulau Punjung.\n"
        "*Manual paleographic audit isolates Siguntur Dharmasraya (+1.00) & Sompoe–Boeo 1740 (+1.00) strictly inside East-Coast Jambi OBP.",
        ha="center", va="bottom", fontsize=7.6, color="#475569", style="italic",
    )
    plt.tight_layout(rect=[0.0, 0.055, 1.0, 0.99])
    for ext in ("svg", "png"):
        fig.savefig(OUT_DIR / f"fig1_archival_optics_asymmetry.{ext}", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def fig2_htr_calibration(pack: dict) -> None:
    m3 = pack["model3_htr_noise_calibration"]
    p_emp = m3["single_mention_detection_prob_at_fuzzy78"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.45), gridspec_kw={"width_ratios": [1.12, 1.05]})

    ks = np.arange(1, 11)
    ax1.semilogy(ks, (1.0 - p_emp) ** ks, "o-", color="#0f766e", lw=2.2, ms=6, label=f"Empirical VOC HTR (p_det = {p_emp:.4f}, n=74 GT pages)")
    ax1.semilogy(ks, (1.0 - 0.85) ** ks, "s--", color="#d97706", lw=1.5, ms=4.5, label="Conservative sensitivity (p_det = 0.85)")
    ax1.semilogy(ks, (1.0 - 0.75) ** ks, "^:", color="#94a3b8", lw=1.4, ms=4.5, label="Severe degradation bound (p_det = 0.75)")
    ax1.axhline(0.001, color="#dc2626", ls="--", lw=1.0, alpha=0.85)
    ax1.text(6.1, 0.0016, "p = 0.001 threshold", color="#dc2626", fontsize=7.8, fontweight="bold")
    ax1.set_xticks(ks)
    ax1.set_ylim(1e-8, 1.0)
    ax1.set_xlabel("True Unobserved Mentions in Corpus (k)")
    ax1.set_ylabel("False-Negative Probability  P(0 hits | k)  [log scale]")
    ax1.set_title("A. PAGE-XML Calibrated False-Negative Bound", fontsize=10.2)
    ax1.legend(frameon=False, fontsize=7.5, loc="lower left")
    ax1.grid(True, which="major", ls=":", alpha=0.35)

    # Panel B: Cross-corpus capture comparison (Jambu Lipo vs Eastern Neighbors)
    corpora = ["VOC HTR\n(2,012 ZIPs)", "Dagh-Reg.\n(29 vols)", "Gen. Miss.\n(14 vols)", "Corp. Dipl.\n(5 vols)", "Plakaatb.\n(6 vols)", "EIC/Marsden\n(4 src.)"]
    neighbors = [550, 197, 128, 48, 23, 21]
    jambu = [0, 0, 0, 0, 0, 0]
    x = np.arange(len(corpora))
    bars = ax2.bar(x, neighbors, width=0.56, color="#1d4ed8", alpha=0.85, label="Eastern Darek / Batang Hari neighbors")
    ax2.bar(x, jambu, width=0.56, color="#dc2626", label="Jambu Lipo / Lubuk Tarok (0 hits)")
    for b, v in zip(bars, neighbors):
        ax2.text(b.get_x() + b.get_width() / 2, v + 12, f"{v}", ha="center", va="bottom", fontsize=8.0, color="#1e3a8a", fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(corpora, fontsize=7.6)
    ax2.set_ylabel("Verified Attestations / Pages")
    ax2.set_ylim(0, 645)
    ax2.set_title("B. Multi-Corpus Neighbors vs Jambu Lipo (0 Hits)", fontsize=10.2)
    ax2.legend(frameon=False, fontsize=7.6, loc="upper right")

    fig.suptitle("Fig. 2. Probabilistic Calibration of Archival Silence via PAGE-XML Ground Truth & Multi-Corpus Triangulation", fontsize=11, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
    plt.subplots_adjust(wspace=0.26)
    for ext in ("svg", "png"):
        fig.savefig(OUT_DIR / f"fig2_htr_false_negative_calibration.{ext}", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def fig3_network(pack: dict) -> None:
    m4 = pack["model4_trade_diplomacy_network"]
    node_meta = {n["node_id"]: n for n in m4["nodes"]}

    G = nx.Graph()
    for n in m4["nodes"]:
        G.add_node(n["node_id"], **n)

    color_map = {
        "PESISIR_BARAT": "#b91c1c",
        "DAREK_INTI": "#6d28d9",
        "DAREK_TIMUR": "#7c3aed",
        "DAREK_SELATAN": "#4f46e5",
        "RANTAU_TIMUR": "#0f766e",
        "COMMODITY": "#d97706",
        "MECHANISM": "#334155",
    }

    edges = [
        ("POL:PADANG", "COM:EMAS", 4), ("POL:PADANG", "COM:LADA", 4), ("POL:PADANG", "COM:KAIN_GARAM", 5),
        ("POL:PADANG", "MECH:RECOGNITIE_EXILE", 5), ("POL:PADANG", "MECH:SLUIKHANDEL", 3),
        ("POL:SALIDO", "COM:EMAS", 5), ("POL:SALIDO", "MECH:RECOGNITIE_EXILE", 4), ("POL:SALIDO", "MECH:SLUIKHANDEL", 2),
        ("POL:PAINAN", "COM:LADA", 3), ("POL:PAINAN", "MECH:RECOGNITIE_EXILE", 4),
        ("POL:INDRAPURA", "COM:LADA", 5), ("POL:INDRAPURA", "MECH:KAIN_HADIAH_KONTRAK", 4),
        ("POL:PARIAMAN_TIKU", "COM:KAIN_GARAM", 4), ("POL:PARIAMAN_TIKU", "MECH:RECOGNITIE_EXILE", 3), ("POL:PARIAMAN_TIKU", "MECH:SLUIKHANDEL", 3),
        ("POL:BARUS", "COM:TIMAH_LILIN_KAMPER", 5), ("POL:BARUS", "MECH:RECOGNITIE_EXILE", 3), ("POL:BARUS", "MECH:SLUIKHANDEL", 4),
        ("POL:PAGARUYUNG_SURUASO", "MECH:CAP_BEVELBRIEF", 5), ("POL:PAGARUYUNG_SURUASO", "COM:EMAS", 4),
        ("POL:PAGARUYUNG_SURUASO", "POL:PADANG", 3), ("POL:PAGARUYUNG_SURUASO", "POL:PATAPAHAN_KAMPAR", 4),
        ("POL:PAGARUYUNG_SURUASO", "POL:SIGUNTUR_DHARMASRAYA", 4), ("POL:PAGARUYUNG_SURUASO", "POL:SOMPOE_BOEO", 5),
        ("POL:SUNGAI_TARAP_PG", "MECH:CAP_BEVELBRIEF", 4), ("POL:SUNGAI_TARAP_PG", "POL:PAGARUYUNG_SURUASO", 4),
        ("POL:SUNGAI_TARAP_PG", "POL:JAMBI_BATANG_HARI", 2),
        ("POL:SUNGAI_PAGU", "COM:EMAS", 4), ("POL:SUNGAI_PAGU", "POL:SALIDO", 4), ("POL:SUNGAI_PAGU", "POL:PATAPAHAN_KAMPAR", 3),
        ("POL:SUNGAI_PAGU", "POL:JAMBI_BATANG_HARI", 3), ("POL:SUNGAI_PAGU", "MECH:SLUIKHANDEL", 4),
        ("POL:SOMPOE_BOEO", "MECH:CAP_BEVELBRIEF", 4), ("POL:SOMPOE_BOEO", "COM:EMAS", 4), ("POL:SOMPOE_BOEO", "POL:JAMBI_BATANG_HARI", 5),
        ("POL:PATAPAHAN_KAMPAR", "COM:EMAS", 5), ("POL:PATAPAHAN_KAMPAR", "COM:KAIN_GARAM", 4), ("POL:PATAPAHAN_KAMPAR", "COM:TIMAH_LILIN_KAMPER", 4),
        ("POL:PATAPAHAN_KAMPAR", "MECH:SLUIKHANDEL", 5), ("POL:PATAPAHAN_KAMPAR", "MECH:KAIN_HADIAH_KONTRAK", 4),
        ("POL:PATAPAHAN_KAMPAR", "POL:SIAK_MALAKA", 5),
        ("POL:SIAK_MALAKA", "COM:KAIN_GARAM", 5), ("POL:SIAK_MALAKA", "COM:TIMAH_LILIN_KAMPER", 4), ("POL:SIAK_MALAKA", "MECH:KAIN_HADIAH_KONTRAK", 4),
        ("POL:KUANTAN_INDRAGIRI", "COM:EMAS", 4), ("POL:KUANTAN_INDRAGIRI", "COM:TIMAH_LILIN_KAMPER", 4), ("POL:KUANTAN_INDRAGIRI", "COM:KAIN_GARAM", 3),
        ("POL:KUANTAN_INDRAGIRI", "MECH:SLUIKHANDEL", 4), ("POL:KUANTAN_INDRAGIRI", "MECH:KAIN_HADIAH_KONTRAK", 4),
        ("POL:KUANTAN_INDRAGIRI", "POL:PAGARUYUNG_SURUASO", 4), ("POL:KUANTAN_INDRAGIRI", "POL:SIAK_MALAKA", 4),
        ("POL:SIGUNTUR_DHARMASRAYA", "COM:EMAS", 4), ("POL:SIGUNTUR_DHARMASRAYA", "MECH:CAP_BEVELBRIEF", 5),
        ("POL:SIGUNTUR_DHARMASRAYA", "MECH:KAIN_HADIAH_KONTRAK", 4), ("POL:SIGUNTUR_DHARMASRAYA", "POL:JAMBI_BATANG_HARI", 5),
        ("POL:JAMBI_BATANG_HARI", "COM:EMAS", 5), ("POL:JAMBI_BATANG_HARI", "COM:LADA", 5), ("POL:JAMBI_BATANG_HARI", "COM:KAIN_GARAM", 4),
        ("POL:JAMBI_BATANG_HARI", "MECH:SLUIKHANDEL", 5), ("POL:JAMBI_BATANG_HARI", "MECH:KAIN_HADIAH_KONTRAK", 4),
    ]
    for u, v, w in edges:
        G.add_edge(u, v, weight=w)

    # Clean deterministic geographic-layered positions (no label collisions)
    by_col = {
        -2.25: ["POL:BARUS", "POL:PARIAMAN_TIKU", "POL:PADANG", "POL:SALIDO", "POL:PAINAN", "POL:INDRAPURA"],
        -0.95: ["MECH:RECOGNITIE_EXILE", "MECH:SLUIKHANDEL", "MECH:CAP_BEVELBRIEF", "MECH:KAIN_HADIAH_KONTRAK"],
        0.55: ["POL:PAGARUYUNG_SURUASO", "POL:SUNGAI_TARAP_PG", "POL:SOMPOE_BOEO", "POL:SUNGAI_PAGU", "COM:EMAS", "COM:LADA", "COM:KAIN_GARAM", "COM:TIMAH_LILIN_KAMPER"],
        2.15: ["POL:SIAK_MALAKA", "POL:PATAPAHAN_KAMPAR", "POL:KUANTAN_INDRAGIRI", "POL:SIGUNTUR_DHARMASRAYA", "POL:JAMBI_BATANG_HARI"],
    }
    wrap_labels = {
        "MECH:RECOGNITIE_EXILE": "VOC Recognitie\n& Exile",
        "MECH:SLUIKHANDEL": "Smuggling /\nEast Diversion",
        "MECH:CAP_BEVELBRIEF": "Royal Seal &\nBevelbrief",
        "MECH:KAIN_HADIAH_KONTRAK": "Cloth Gifts &\nAutonomous Treaties",
        "COM:EMAS": "Gold (Goud / Limoens Goud)",
        "COM:LADA": "Pepper (Peper)",
        "COM:KAIN_GARAM": "Cloth & Salt (Cleeden/Zout)",
        "COM:TIMAH_LILIN_KAMPER": "Tin, Beeswax & Camphor",
    }
    pos = {}
    for cx, nlist in by_col.items():
        ys = np.linspace(1.0, -1.0, len(nlist))
        for nid, yv in zip(nlist, ys):
            dx = 0.22 if (cx == 0.55 and nid.startswith("COM:")) else (-0.12 if cx == 0.55 else 0.0)
            pos[nid] = (cx + dx, float(yv))

    fig, ax = plt.subplots(figsize=(11.0, 6.5))
    for u, v, d in G.edges(data=True):
        x1, y1 = pos[u]
        x2, y2 = pos[v]
        ax.plot([x1, x2], [y1, y2], color="#cbd5e1", lw=0.45 + 0.28 * d["weight"], alpha=0.65, zorder=1)

    for nid, (x, y) in pos.items():
        meta = node_meta[nid]
        sz = 180 + meta["betweenness"] * 2500
        col = color_map[meta["group"]]
        ax.scatter([x], [y], s=sz, color=col, edgecolors="white", linewidths=1.3, zorder=3)
        lbl = wrap_labels.get(nid, meta["label"])
        if meta["betweenness"] >= 0.10:
            lbl = f"{lbl}\n(btw={meta['betweenness']:.2f})"
        ha = "right" if x < -1.8 else ("left" if x > 1.8 else "center")
        dx_lbl = -0.14 if ha == "right" else (0.17 if ha == "left" else 0.0)
        dy_lbl = 0.0 if ha != "center" else (0.125 if "\n" in lbl else 0.095)
        ax.text(x + dx_lbl, y + dy_lbl, lbl, fontsize=7.6, ha=ha, va="center", color="#0f172a", fontweight="bold" if meta["betweenness"] >= 0.10 else "normal", zorder=4)

    ax.set_xlim(-3.55, 3.65)
    ax.set_ylim(-1.26, 1.32)
    ax.axis("off")
    ax.set_title(f"Fig. 3. Tripartite Watershed–Commodity–Mechanism Network (n={m4['nodes_count']}, e={m4['edges_count']}, Modularity Q={m4['modularity_Q']:.4f})", fontsize=11.0, pad=10)

    handles = [
        mpatches.Patch(color="#b91c1c", label="West Coast (VOC Padang Orbit)"),
        mpatches.Patch(color="#6d28d9", label="Core & Southern Darek"),
        mpatches.Patch(color="#0f766e", label="East Coast (Siak · Kuantan · Batang Hari)"),
        mpatches.Patch(color="#d97706", label="Commodities (Gold, Pepper, Cloth, Tin)"),
        mpatches.Patch(color="#334155", label="Governance / Resistance Mechanisms"),
    ]
    ax.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8.0, bbox_to_anchor=(0.5, -0.04))
    plt.tight_layout()
    for ext in ("svg", "png"):
        fig.savefig(OUT_DIR / f"fig3_watershed_commodity_network.{ext}", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def fig4_survival_and_smuggling(regen_models: dict) -> None:
    surv = regen_models["tenure_lifelines"]["survival_summary"]
    steps = surv["km_steps"]
    smug = regen_models["local_roles_and_resistance"]["smuggling_resistance"]["stats"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.75))

    xs = [s["year"] for s in steps]
    ys = [s["survival_pct"] for s in steps]
    max_x = max(xs)
    ax1.step(xs, ys, where="post", color="#1d4ed8", lw=2.3)
    ax1.fill_between(xs, ys, step="post", color="#dbeafe", alpha=0.45)
    for cp in ("5", "10", "15"):
        cp_i = int(cp)
        if cp_i <= max_x:
            val = surv["checkpoints_pct"][cp]
            ax1.scatter([cp_i], [val], color="#1e3a8a", s=36, zorder=4)
            ax1.text(cp_i + 0.35, val + 2.5, f"{val:.1f}%", fontsize=7.8, color="#1e3a8a", fontweight="bold")
    # Annotate final observed plateau clearly inside the plot
    ax1.scatter([max_x], [ys[-1]], color="#1e3a8a", s=36, zorder=4)
    ax1.text(max_x + 0.35, ys[-1] - 1.0, f"{ys[-1]:.1f}%\n(t={max_x}y+)", fontsize=7.6, color="#1e3a8a", va="center")

    ax1.set_xlim(0, max_x + 3.2)
    ax1.set_ylim(0, 108)
    ax1.set_xlabel("Office Tenure Duration (Years)")
    ax1.set_ylabel("Survival Without Rupture (%)")
    ax1.set_title(
        f"A. Kaplan–Meier Tenure Survival\n(n = {surv['individual_count']} individuals, {surv['rupture_count']} ruptures)",
        fontsize=9.8,
        pad=8,
    )
    ax1.grid(True, ls=":", alpha=0.35)

    # Panel B: Smuggling prevalence per 1,000 HTR scans + route totals
    labels = ["Phase I\n(1683–1705)", "Phase II\n(1706–1764)"]
    vals = [smug["p1_per_1k"], smug["p2_per_1k"]]
    bars = ax2.bar(labels, vals, width=0.46, color=["#64748b", "#0f766e"], alpha=0.9)
    for b, v, raw_c in zip(bars, vals, [smug["p1_count"], smug["p2_count"]]):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.1f} / 1k\n(n={raw_c})", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color="#0f172a")
    ax2.set_ylim(0, max(vals) * 1.32)
    ax2.set_ylabel("Smuggling / Diversion Mentions per 1,000 HTR Scans")
    ax2.set_title(
        f"B. Smuggling & Trade Diversion Surge\n(OR = {smug['odds_ratio']}, 95% CI [{smug['ci_low']}, {smug['ci_high']}], p = {smug['p_value_str']})",
        fontsize=9.8,
        pad=8,
    )

    rt = smug["routes_total"]
    fig.suptitle("Fig. 4. Institutional Instability vs. East-Coast Trade Diversion Resistance Across VOC Sumatra", fontsize=11, fontweight="bold", y=0.98)
    fig.text(
        0.5, 0.015,
        f"Co-attested smuggling routes across 107 VOC Westkust HTR inventories (n = 42,882 scans): "
        f"East-Coast (Patapahan–Siak–Jambi) = {rt['east_patapahan_siak']} | "
        f"EIC (Natal–Bengkulu) = {rt['english_natal_bengkulu']} | Aceh North = {rt['aceh_north']}.",
        ha="center", va="bottom", fontsize=7.8, color="#475569", style="italic",
    )
    plt.tight_layout(rect=[0.0, 0.055, 1.0, 0.92])
    plt.subplots_adjust(wspace=0.28)
    for ext in ("svg", "png"):
        fig.savefig(OUT_DIR / f"fig4_tenure_survival_and_smuggling.{ext}", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pack = json.loads(PACK_PATH.read_text(encoding="utf-8"))
    regen_models = json.loads(REGEN_MODELS_PATH.read_text(encoding="utf-8"))

    fig1_asymmetry(pack)
    fig2_htr_calibration(pack)
    fig3_network(pack)
    fig4_survival_and_smuggling(regen_models)
    outs = sorted(p.name for p in OUT_DIR.iterdir() if p.is_file())
    print(f"DONE: exported {len(outs)} journal figures to {OUT_DIR}: {outs}")


if __name__ == "__main__":
    main()
