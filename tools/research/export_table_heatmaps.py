#!/usr/bin/env python3
"""Generate publication-grade 300 DPI heatmaps replacing dense Tabel 1 and Tabel 5."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cache")

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "docs/journal_figures"
SUB_FIG_DIR = ROOT / "docs/journal_submission/journal_figures"

# Exact verified numbers from Table 1 (Section 4.1)
OPTICS_ROWS = [
    ("Kampar · Siak · Rokan", 15, 2408, 2.44, 252.03, +0.981, "***"),
    ("Batang Hari · Tambesi", 1, 29, 0.16, 3.04, +0.898, "***"),
    ("Lima Puluh Kota · Patapahan", 17, 235, 2.76, 24.60, +0.798, "***"),
    ("Buo · Sumpur Kudus (raw*)", 1, 2, 0.16, 0.21, +0.127, "ns"),
    ("Kuantan · Indragiri (Bridge)", 160, 300, 25.97, 31.40, +0.095, "ns"),
    ("Padang Sibusuk · Sijoenjong", 6, 5, 0.97, 0.52, -0.301, "ns"),
    ("Siguntur (Pesisir + Dharmasraya*)", 17, 5, 2.76, 0.52, -0.681, "***"),
    ("Rajo Adat/Ibadat · Basa Ampek", 27, 4, 4.38, 0.42, -0.826, "***"),
    ("Soutan di Jamboe (Barus, non-JL)", 14, 2, 2.27, 0.21, -0.831, "***"),
    ("Padang Ganting · Batipuah · Limo Kaum", 95, 6, 15.42, 0.63, -0.922, "***"),
    ("Suruaso", 111, 5, 18.02, 0.52, -0.944, "***"),
    ("Sungai Pagu · Kerinci", 25, 1, 4.06, 0.10, -0.950, "***"),
    ("Pagaruyung · Minangkabau", 26, 1, 4.22, 0.10, -0.952, "***"),
    ("VII Koto (Pariaman–Ulakan)", 36, 1, 5.84, 0.10, -0.965, "***"),
    ("Rao · Pasaman · Air Bangis", 125, 3, 20.29, 0.31, -0.970, "***"),
    ("Sungai Tarap", 43, 1, 6.98, 0.10, -0.971, "***"),
    ("Jambu Lipo · Lubuk Tarok (Neg. Ctrl)", 0, 0, 0.00, 0.00, None, "SILENT"),
]

# Exact verified matrix from Table 5 (Section 4.6)
DYAD_ROWS = [
    ("1. Indrapura (incl. Anak Sungai)", ["NON_ATTESTED", "SYMBOLIC", "MEDIATED", "PRIMARY", "PRIMARY", "TRADITION"]),
    ("2. Sungai Pagu", ["NON_ATTESTED", "NON_ATTESTED", "MEDIATED", "MEDIATED", "PRIMARY", "TRADITION"]),
    ("3. Padang (Panglima & 12 Penghulu)", ["MEDIATED", "NON_ATTESTED", "PRIMARY", "PRIMARY", "PRIMARY", "TRADITION"]),
    ("4. Salido, Painan & Banda Sapuluah", ["NON_ATTESTED", "NON_ATTESTED", "PRIMARY", "MEDIATED", "PRIMARY", "TRADITION"]),
    ("5. Pariaman, Ulakan, Tiku, Barus, Agam", ["NON_ATTESTED", "PRIMARY", "PRIMARY", "PRIMARY", "PRIMARY", "TRADITION"]),
    ("6. Siguntur Dharmasraya, Sitiung, Jambi", ["NON_ATTESTED", "PRIMARY", "PRIMARY", "PRIMARY", "PRIMARY", "TRADITION"]),
    ("7. Indragiri, Patapahan, Siak, Batu Bara", ["NON_ATTESTED", "SYMBOLIC", "PRIMARY", "PRIMARY", "PRIMARY", "TRADITION"]),
    ("8. Core & Eastern Darek (Suruaso–Buo)", ["MEDIATED", "NON_ATTESTED", "PRIMARY", "PRIMARY", "PRIMARY", "TRADITION"]),
]


def export_fig1_optics_heatmap() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.8})
    n = len(OPTICS_ROWS)
    fig, (ax_hm, ax_bar) = plt.subplots(
        1, 2, figsize=(13.6, 7.0), dpi=300, gridspec_kw={"width_ratios": [1.05, 1.35], "wspace": 0.08}
    )
    fig.patch.set_facecolor("white")

    # Left: log10(1 + rate per 10k) heatmap for Padang vs East Coast
    rates = np.array([[np.log10(1.0 + r[3]), np.log10(1.0 + r[4])] for r in OPTICS_ROWS])
    ax_hm.imshow(rates, cmap="YlGnBu", aspect="auto", vmin=0.0, vmax=np.max(rates))
    ax_hm.set_xticks([0, 1])
    ax_hm.set_xticklabels(["Padang Rate\n(/10k pages)", "East Coast Rate\n(/10k pages)"], fontweight="bold", fontsize=9)
    ax_hm.xaxis.tick_top()
    ax_hm.set_yticks(range(n))
    ax_hm.set_yticklabels([r[0] for r in OPTICS_ROWS], fontsize=8.7)
    for i, r in enumerate(OPTICS_ROWS):
        for j, (cnt, rt) in enumerate([(r[1], r[3]), (r[2], r[4])]):
            col = "white" if rates[i, j] > 1.35 else "#0f172a"
            ax_hm.text(j, i, f"{rt:.2f}\n(n={cnt})", ha="center", va="center", fontsize=7.6, color=col, fontweight="bold" if cnt > 0 else "normal")
    ax_hm.set_xticks(np.arange(-0.5, 2, 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax_hm.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
    ax_hm.tick_params(which="minor", bottom=False, left=False, top=False)

    # Right: Asymmetry Index A(e) diverging bar + Fisher marker
    cmap_div = plt.get_cmap("RdYlBu")
    vals = [r[5] if r[5] is not None else 0.0 for r in OPTICS_ROWS]
    colors = ["#cbd5e1" if r[5] is None else ("#0f766e" if r[5] > 0.35 else ("#b91c1c" if r[5] < -0.35 else "#64748b")) for r in OPTICS_ROWS]
    y_pos = np.arange(n)
    ax_bar.barh(y_pos, vals, color=colors, height=0.68, edgecolor="#1e293b", linewidth=0.5)
    ax_bar.axvline(0.0, color="#0f172a", linewidth=1.0)
    ax_bar.axvspan(-0.5, 0.5, color="#f1f5f9", alpha=0.55, zorder=0)
    ax_bar.set_xlim(-1.28, 1.28)
    ax_bar.set_ylim(n - 0.5, -0.5)
    ax_bar.set_yticks([])
    ax_bar.set_xlabel("Archival-Optics Asymmetry Index A(e)   [← Padang Dominant | Bridge | East-Coast Dominant →]", fontsize=8.8, fontweight="bold")
    ax_bar.xaxis.set_label_position("top")
    ax_bar.xaxis.tick_top()
    ax_bar.grid(axis="x", linestyle="--", alpha=0.35)

    for i, r in enumerate(OPTICS_ROWS):
        a_val, sig = r[5], r[6]
        if a_val is None:
            ax_bar.text(0.0, i, "SILENT (0 / 0 · Neg. Control)", ha="center", va="center", fontsize=7.8, fontweight="bold", color="#334155")
        elif a_val >= 0:
            ax_bar.text(a_val + 0.04, i, f"{a_val:+.3f} ({sig})", ha="left", va="center", fontsize=7.8, fontweight="bold", color="#0f172a")
        else:
            ax_bar.text(a_val - 0.04, i, f"{a_val:+.3f} ({sig})", ha="right", va="center", fontsize=7.8, fontweight="bold", color="#0f172a")

    fig.suptitle("Archival-Optics Heatmap & Asymmetry Index A(e) Across 157,149 VOC OBP HTR Pages (*** Fisher p < 0.001)", fontsize=11.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    SUB_FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "fig1_archival_optics_heatmap.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig1_archival_optics_heatmap.svg", bbox_inches="tight")
    plt.close(fig)
    shutil.copy2(FIG_DIR / "fig1_archival_optics_heatmap.png", SUB_FIG_DIR / "fig1_archival_optics_heatmap.png")


def export_fig5b_dyadic_heatmap() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.8})
    cat_to_int = {"NON_ATTESTED": 0, "SYMBOLIC": 1, "MEDIATED": 2, "PRIMARY": 3, "TRADITION": 4}
    cat_labels = {
        "NON_ATTESTED": "Non-Attested",
        "SYMBOLIC": "Symbolic Only",
        "MEDIATED": "Mediated",
        "PRIMARY": "Primary Attested",
        "TRADITION": "Tambo Tradition",
    }
    palette = ["#e2e8f0", "#fde68a", "#93c5fd", "#15803d", "#c4b5fd"]
    cmap = mcolors.ListedColormap(palette)

    mat = np.array([[cat_to_int[c] for c in r[1]] for r in DYAD_ROWS])
    n_rows, n_cols = mat.shape

    fig, ax = plt.subplots(figsize=(13.2, 5.5), dpi=300)
    fig.patch.set_facecolor("white")
    ax.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=4)

    cols = [
        "S1: Bio / Marital\nKinship",
        "S1b: Fictive /\nAdoptive Patronage",
        "S2: Adat &\nPenghulu Council",
        "S3: Royal Seal &\nInstitution",
        "S4: Economic &\nWatershed Corridor",
        "S5: Indigenous\nTambo Tradition",
    ]
    ax.set_xticks(range(n_cols))
    ax.set_xticklabels(cols, fontweight="bold", fontsize=8.7)
    ax.xaxis.tick_top()
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels([r[0] for r in DYAD_ROWS], fontsize=8.8, fontweight="bold")

    for i, (_, vals) in enumerate(DYAD_ROWS):
        for j, v in enumerate(vals):
            txt_col = "white" if v == "PRIMARY" else "#0f172a"
            lbl = cat_labels[v]
            if i == 2 and j == 0:
                lbl = "Mediated (1718)"
            elif i == 4 and j == 1:
                lbl = "Primary (1713)"
            elif i == 5 and j == 1:
                lbl = "Primary (1645)"
            ax.text(j, i, lbl, ha="center", va="center", fontsize=8.0, fontweight="bold", color=txt_col)

    ax.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.8)
    ax.tick_params(which="minor", bottom=False, left=False, top=False)

    legend_handles = [Patch(facecolor=palette[k], edgecolor="#475569", label=cat_labels[name]) for name, k in cat_to_int.items()]
    ax.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=5, frameon=False, fontsize=8.4)
    fig.text(
        0.5, -0.01,
        "Methodological Negative Control (Outside Matrix): Kerajaan Jambu Lipo (Lubuk Tarok) = Non-Attested across all 5 archival axes S1–S4 (0 hits in ~3.86M units); Tradition Only on S5.",
        ha="center", va="top", fontsize=8.0, style="italic", color="#475569",
    )
    ax.set_title("Five-Axis Dyadic Evidence Matrix: Pagaruyung ↔ Sumatran Corridors (Model 8 Option B)", fontsize=11.5, fontweight="bold", pad=16)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig5b_dyadic_matrix_heatmap.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig5b_dyadic_matrix_heatmap.svg", bbox_inches="tight")
    plt.close(fig)
    shutil.copy2(FIG_DIR / "fig5b_dyadic_matrix_heatmap.png", SUB_FIG_DIR / "fig5b_dyadic_matrix_heatmap.png")


def main() -> None:
    export_fig1_optics_heatmap()
    export_fig5b_dyadic_heatmap()
    print("Generated Fig 1A and Fig 5B heatmaps (.png & .svg).")


if __name__ == "__main__":
    main()
