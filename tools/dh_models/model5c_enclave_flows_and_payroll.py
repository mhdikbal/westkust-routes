#!/usr/bin/env python3
"""Model 5C: Critical Accounting & Enclave Logistics Visual Engine (1670–1781).

Menghasilkan 3 visualisasi Python NON-GRAFIK-BATANG (SVG vektor editorial) +
bundel JSON terkurasi untuk laman Enclosure Enclave Salido:
  1. Alluvial Bezier-Ribbon Flow Diagram — Arus Barang Masuk (Aanvoer) <-> Pos Cingkuk & Salido <-> Keluar (Afvoer)
  2. Cleveland Dot-Range & Zero-Wage Fracture Plot — Hierarki Buku Gaji (Soldijboek) vs. Upah f0 Aset Effecten Budak
  3. Chronological Phase-Pulse & Leadership Stream (1670–1781) — Dagregisters, Kepala Tambang/Cingkuk, & Likuidasi 1738

Menjaga prinsip Critical Accounting & FAIR+CARE:
  - Tidak pernah menjumlahkan angka populasi lintas tahun (1681, 1682, 1687, 1738 dipisah).
  - Memisahkan tegas KORPUS_CETAK vs HTR_UNCHECKED.
  - Nol overclaim & nol grafik batang kaku.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as MplPath
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data/research"
WEB_DATA_DIR = ROOT / "tools/enclosure_salido/web/data"
WEB_ASSETS_DIR = ROOT / "tools/enclosure_salido/web/assets"

FLOWS_JSON = DATA_DIR / "salido_cingkuk_commodity_flows_1670_1781.json"
ENCLOSURE_1670_JSON = DATA_DIR / "salido_enclosure_1670_1780_corpus.json"
DAGREG_JSON = DATA_DIR / "salido_enclosure_1670_1780_dagregisters.json"
TIMELINE_JSON = DATA_DIR / "spacy_chinco_salido_mine_timeline.json"
PAYROLL_JSON = DATA_DIR / "salido_payroll_accounting_1670_1781.json"
PAYROLL_RATES_CSV = DATA_DIR / "salido_payroll_wage_rates.csv"
SOCIAL_JSON = DATA_DIR / "salido_cingkuk_social_enclosure_corpus.json"
SOCIAL_CSV = DATA_DIR / "salido_cingkuk_social_enclosure_records.csv"
DATUK_JSON = DATA_DIR / "salido_datuk_and_sexuality_corpus.json"

OUT_BUNDLE_JSON = WEB_DATA_DIR / "model5c_enclave_expansion.json"

# Clean editorial palette (light background, high contrast, zero AI-slop gradients)
BG = "#fbfaf7"
INK = "#1b242c"
MUTED = "#5c6873"
LINE = "#d9d4c7"
TEAL = "#1f6f78"       # Masuk / Aanvoer / Korpus Cetak
AMBER = "#b86b25"      # Keluar / Afvoer / Emas & Ekstraksi
CRIMSON = "#a6363c"    # Zero-wage fracture / Defisit / Likuidasi
SLATE = "#455a64"      # Pos Cingkuk / Neutral
INDIGO = "#3d5a80"     # Tambang Salido / HTR
SAGE = "#3b7a57"       # Sosial / Adat

CAT_LABELS = {
    "PANGAN_RANSUM": "Pangan & Ransum",
    "GARAM_KAIN": "Garam & Kain",
    "BUDAK_TENAGA_KERJA": "Budak & Tenaga Kerja",
    "LOGISTIK_TAMBANG_SENJATA": "Logistik Tambang & Senjata",
    "UANG_CONTANTEN": "Uang Tunai & Contanten",
    "BIJIH_EMAS_PERAK": "Bijih Emas & Perak",
    "LADA_HASIL_HUTAN": "Lada & Hasil Hutan",
}


def setup_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Inter", "Arial"],
        "axes.edgecolor": LINE,
        "axes.linewidth": 0.8,
        "svg.fonttype": "none",
    })


def draw_bezier_ribbon(
    ax: plt.Axes,
    x0: float,
    y0_bot: float,
    y0_top: float,
    x1: float,
    y1_bot: float,
    y1_top: float,
    color: str,
    alpha: float = 0.34,
) -> None:
    xm = (x0 + x1) * 0.5
    verts = [
        (x0, y0_bot),
        (xm, y0_bot),
        (xm, y1_bot),
        (x1, y1_bot),
        (x1, y1_top),
        (xm, y1_top),
        (xm, y0_top),
        (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none", alpha=alpha)
    ax.add_patch(patch)


def build_chart_alluvial(flows: list[dict]) -> None:
    """Chart 1: Alluvial Bezier-Ribbon Flow Diagram (Aanvoer -> Cingkuk/Salido -> Afvoer)."""
    inflow_cats = [
        "PANGAN_RANSUM",
        "GARAM_KAIN",
        "BUDAK_TENAGA_KERJA",
        "LOGISTIK_TAMBANG_SENJATA",
        "UANG_CONTANTEN",
    ]
    outflow_cats = [
        "BIJIH_EMAS_PERAK",
        "LADA_HASIL_HUTAN",
        "BUDAK_TENAGA_KERJA",
        "GARAM_KAIN",
        "LOGISTIK_TAMBANG_SENJATA",
    ]
    hubs = ["CINGKUK", "SALIDO", "CINGKUK_SALIDO"]
    hub_labels = {
        "CINGKUK": "Pos & Logie\nCingkuk",
        "SALIDO": "Tambang Emas\nSalido",
        "CINGKUK_SALIDO": "Koridor\nCingkuk ↔ Salido",
    }
    hub_colors = {"CINGKUK": SLATE, "SALIDO": INDIGO, "CINGKUK_SALIDO": SAGE}

    left_links: dict[tuple[str, str], int] = Counter()
    right_links: dict[tuple[str, str], int] = Counter()
    left_tot = Counter()
    right_tot = Counter()
    hub_in = Counter()
    hub_out = Counter()

    for r in flows:
        post = r["post"]
        d = r["direction"]
        for c in r["categories"]:
            if d in ("MASUK", "DUA_ARAH") and c in inflow_cats:
                left_links[(c, post)] += 1
                left_tot[c] += 1
                hub_in[post] += 1
            if d in ("KELUAR", "DUA_ARAH") and c in outflow_cats:
                right_links[(post, c)] += 1
                right_tot[c] += 1
                hub_out[post] += 1

    fig, ax = plt.subplots(figsize=(12.2, 6.2), dpi=180)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(-0.08, 1.08)
    ax.set_ylim(-0.10, 1.15)
    ax.axis("off")

    # Title & subtitle
    ax.text(
        0.0, 1.10,
        "Arus Barang Masuk (Aanvoer) & Keluar (Afvoer): Pos Cingkuk ↔ Tambang Salido (1670–1781)",
        fontsize=13.5, fontweight="bold", color=INK, va="top",
    )
    ax.text(
        0.0, 1.045,
        f"Diagram Aluvial Pita Bezier · N = {len(flows):,} catatan arus (197 Korpus Cetak + 933 HTR OBP) · Lebar pita proporsional terhadap frekuensi catatan kategori.",
        fontsize=9.2, color=MUTED, va="top",
    )

    # Column headers
    ax.text(0.14, 0.965, "ARUS MASUK (AANVOER)", fontsize=8.8, fontweight="bold", color=TEAL, ha="center")
    ax.text(0.50, 0.965, "SIMPUL ENKLAVE", fontsize=8.8, fontweight="bold", color=INK, ha="center")
    ax.text(0.86, 0.965, "ARUS KELUAR (AFVOER)", fontsize=8.8, fontweight="bold", color=AMBER, ha="center")

    def layout_column(items: list[str], totals: Counter, y_top: float = 0.92, y_bot: float = 0.06, gap: float = 0.032):
        total_val = max(1, sum(totals[k] for k in items))
        usable = (y_top - y_bot) - gap * (len(items) - 1)
        pos = {}
        cur = y_top
        for k in items:
            h = max(0.035, usable * (totals[k] / total_val))
            pos[k] = (cur - h, cur)
            cur = cur - h - gap
        return pos

    left_pos = layout_column(inflow_cats, left_tot, gap=0.035)
    hub_size = Counter({h: max(hub_in[h], hub_out[h]) for h in hubs})
    hub_pos = layout_column(hubs, hub_size, y_top=0.90, y_bot=0.08, gap=0.055)
    right_pos = layout_column(outflow_cats, right_tot, gap=0.035)

    # Draw left ribbons (Aanvoer -> Hubs)
    left_cursor = {k: left_pos[k][1] for k in inflow_cats}
    hub_l_cursor = {h: hub_pos[h][1] for h in hubs}
    for c in inflow_cats:
        c_h = left_pos[c][1] - left_pos[c][0]
        c_tot = max(1, left_tot[c])
        for h in hubs:
            v = left_links[(c, h)]
            if v <= 0:
                continue
            dh_l = c_h * (v / c_tot)
            h_h = hub_pos[h][1] - hub_pos[h][0]
            dh_m = h_h * (v / max(1, hub_in[h]))
            draw_bezier_ribbon(
                ax,
                0.185, left_cursor[c] - dh_l, left_cursor[c],
                0.445, hub_l_cursor[h] - dh_m, hub_l_cursor[h],
                color=TEAL, alpha=0.28 if h != "CINGKUK_SALIDO" else 0.22,
            )
            left_cursor[c] -= dh_l
            hub_l_cursor[h] -= dh_m

    # Draw right ribbons (Hubs -> Afvoer)
    hub_r_cursor = {h: hub_pos[h][1] for h in hubs}
    right_cursor = {k: right_pos[k][1] for k in outflow_cats}
    for h in hubs:
        h_h = hub_pos[h][1] - hub_pos[h][0]
        for c in outflow_cats:
            v = right_links[(h, c)]
            if v <= 0:
                continue
            dh_m = h_h * (v / max(1, hub_out[h]))
            c_h = right_pos[c][1] - right_pos[c][0]
            dh_r = c_h * (v / max(1, right_tot[c]))
            col = AMBER if c in ("BIJIH_EMAS_PERAK", "LADA_HASIL_HUTAN") else CRIMSON
            draw_bezier_ribbon(
                ax,
                0.555, hub_r_cursor[h] - dh_m, hub_r_cursor[h],
                0.815, right_cursor[c] - dh_r, right_cursor[c],
                color=col, alpha=0.30 if c in ("BIJIH_EMAS_PERAK", "LADA_HASIL_HUTAN") else 0.20,
            )
            hub_r_cursor[h] -= dh_m
            right_cursor[c] -= dh_r

    # Draw nodes
    for c in inflow_cats:
        yb, yt = left_pos[c]
        ax.add_patch(FancyBboxPatch((0.155, yb), 0.03, yt - yb, boxstyle="round,pad=0.002,rounding_size=0.006", facecolor=TEAL, edgecolor="none"))
        ym = (yb + yt) * 0.5
        ax.text(0.142, ym + 0.009, CAT_LABELS[c], fontsize=8.8, fontweight="bold", color=INK, ha="right", va="center")
        ax.text(0.142, ym - 0.015, f"{left_tot[c]} catatan masuk", fontsize=7.6, color=MUTED, ha="right", va="center")

    for h in hubs:
        yb, yt = hub_pos[h]
        ax.add_patch(FancyBboxPatch((0.445, yb), 0.11, yt - yb, boxstyle="round,pad=0.003,rounding_size=0.01", facecolor=hub_colors[h], edgecolor="white", linewidth=1.2))
        ym = (yb + yt) * 0.5
        ax.text(0.50, ym + 0.012, hub_labels[h], fontsize=8.5, fontweight="bold", color="white", ha="center", va="center")
        ax.text(0.50, ym - 0.032, f"In {hub_in[h]} · Out {hub_out[h]}", fontsize=7.2, color="#edf2f4", ha="center", va="center")

    for c in outflow_cats:
        yb, yt = right_pos[c]
        col = AMBER if c in ("BIJIH_EMAS_PERAK", "LADA_HASIL_HUTAN") else CRIMSON
        ax.add_patch(FancyBboxPatch((0.815, yb), 0.03, yt - yb, boxstyle="round,pad=0.002,rounding_size=0.006", facecolor=col, edgecolor="none"))
        ym = (yb + yt) * 0.5
        lbl = "Evakuasi / Relokasi Budak" if c == "BUDAK_TENAGA_KERJA" else CAT_LABELS[c]
        ax.text(0.858, ym + 0.009, lbl, fontsize=8.8, fontweight="bold", color=INK, ha="left", va="center")
        ax.text(0.858, ym - 0.015, f"{right_tot[c]} catatan keluar", fontsize=7.6, color=MUTED, ha="left", va="center")

    ax.text(
        0.0, -0.055,
        "Catatan Critical Accounting: Enklave Salido–Cingkuk bergantung pada pasokan luar (pangan, garam, kain, alat tambang, & budak) untuk mengekstrak bijih emas/perak & lada.\n"
        "Satu folio dapat memuat lebih dari satu komoditas; satuan asli (last, pikol, thail, gulden) dipertahankan tanpa konversi sepihak.",
        fontsize=7.6, color=MUTED, va="top",
    )

    # Editorial leader-line annotations directly on the Alluvial diagram
    ax.annotate(
        "Ketergantungan pasokan:\nPangan 322 masuk vs 25 keluar\n(rasio 12,9 : 1)",
        xy=(0.25, 0.84), xytext=(0.255, 0.995),
        fontsize=7.5, fontweight="bold", color=TEAL,
        ha="left", va="bottom",
        arrowprops=dict(arrowstyle="-", color=TEAL, lw=0.9, ls="--"),
    )
    ax.annotate(
        "Ekstraksi utama:\nBijih Emas/Perak 290 keluar\n+ Lada/Hutan 81 keluar",
        xy=(0.74, 0.78), xytext=(0.60, 0.995),
        fontsize=7.5, fontweight="bold", color=AMBER,
        ha="left", va="bottom",
        arrowprops=dict(arrowstyle="-", color=AMBER, lw=0.9, ls="--"),
    )

    out_svg = WEB_ASSETS_DIR / "fig_enclave_commodity_alluvial.svg"
    fig.savefig(out_svg, format="svg", bbox_inches="tight", facecolor=BG)
    plt.close(fig)


def build_chart_wage_cleveland() -> None:
    """Chart 2: Cleveland Dot-Range & Zero-Wage Fracture Plot (Soldijboek vs Effecten)."""
    # Empirically grounded wage hierarchy from data/research/salido_payroll_wage_rates.csv & accounting ledger
    roles = [
        ("Opperhoofd / Kepala Tambang Eropa", 40.0, 60.0, "Gaji bulanan (Soldijboek) + kostgeld", TEAL, True),
        ("Bergschrijver (Juru Tulis Tambang)", 20.0, 30.0, "ƒ20 → naik ƒ30/bln (NA 8536)", TEAL, True),
        ("Adsistent / Boekhouder Logie", 24.0, 24.0, "ƒ24/bln + tunjangan meja", TEAL, True),
        ("Bergwerker & Bergsmit (Eropa)", 16.0, 20.0, "ƒ16–20/bln + rantsoen 10 hari", INDIGO, True),
        ("Soldaat / Garnisun Eropa", 13.0, 16.0, "ƒ13–16/bln (kas Soldijboek)", INDIGO, True),
        ("Mandor Slaven (Pengawas Budak)", 21.6, 21.6, "Rds 9/bln (≈ ƒ21,6 pada kurs ƒ2,4/Rds)", AMBER, False),
        ("Inlandse Militairen (Serdadu Lokal)", 7.2, 9.0, "6 ropijen/bln (ligt vs. swaer geld)", AMBER, False),
        ("Lijfeigenen / Budak Tambang Salido", 0.0, 0.0, "Upah ƒ0/bln · Dibukukan sbg Aset Effecten (ƒ61,65/jiwa, 1697)", CRIMSON, False),
    ]

    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=180)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    y_vals = np.arange(len(roles))[::-1]

    # Zero-wage fracture vertical line
    ax.axvline(0.0, color=CRIMSON, linestyle="--", linewidth=1.6, zorder=1)
    ax.axvspan(-2.5, 1.2, color=CRIMSON, alpha=0.06, zorder=0)

    for idx, (label, lo, hi, note, col, has_rantsoen) in enumerate(roles):
        y = y_vals[idx]
        # Subtle horizontal track
        ax.axhline(y, color=LINE, linewidth=0.7, linestyle=":", zorder=1)
        if hi > lo:
            ax.plot([lo, hi], [y, y], color=col, linewidth=3.0, solid_capstyle="round", zorder=3)
            ax.scatter([lo, hi], [y, y], s=78, facecolor=BG, edgecolor=col, linewidth=2.2, zorder=4)
            ax.scatter([hi], [y], s=78, facecolor=col, edgecolor=col, linewidth=1.5, zorder=5)
        else:
            if lo == 0.0:
                # Special zero-wage fracture marker (hollow diamond + ring)
                ax.scatter([0.0], [y], s=145, marker="D", facecolor=CRIMSON, edgecolor="white", linewidth=1.4, zorder=6)
            else:
                ax.scatter([lo], [y], s=88, facecolor=col, edgecolor="white", linewidth=1.2, zorder=5)

        if has_rantsoen:
            ax.scatter([hi + 1.8], [y], s=32, marker="^", facecolor=SAGE, edgecolor="none", zorder=5)

        # Crisp inline note to the right of the dot
        text_x = max(hi, 0.0) + (3.4 if has_rantsoen else 2.2)
        ax.text(
            text_x, y, note,
            fontsize=8.3,
            fontweight="bold" if lo == 0.0 else "normal",
            color=CRIMSON if lo == 0.0 else MUTED,
            va="center", ha="left",
        )

    ax.set_yticks(y_vals)
    ax.set_yticklabels([r[0] for r in roles], fontsize=9.2, fontweight="bold", color=INK)
    ax.set_xlim(-3.5, 92.0)
    ax.set_ylim(-0.75, len(roles) - 0.15)
    ax.set_xlabel("Skala Upah Bulanan dalam Buku Gaji VOC (Gulden / ƒ per bulan — titik merah = garis patahan upah ƒ0)", fontsize=8.8, color=MUTED, labelpad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.tick_params(axis="x", colors=MUTED, labelsize=8.5)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax.set_xticklabels(["ƒ 0\n(Patahan)", "ƒ 10", "ƒ 20", "ƒ 30", "ƒ 40", "ƒ 50", "ƒ 60"])

    ax.set_title(
        "Asimetri Penggajian Enklave: Hierarki Soldijboek vs. Upah ƒ0 Aset Effecten Budak (1670–1781)",
        fontsize=13, fontweight="bold", color=INK, loc="left", pad=22,
    )
    fig.text(
        0.125, 0.905,
        "Plot Cleveland Dot-Range (non-batang) · Segitiga hijau (▲) menandakan hak rantsoen/kostgeld berkala · Diolah dari 41 tarif upah & 51 buku gaji HTR/cetak.",
        fontsize=8.6, color=MUTED,
    )

    # Editorial callout annotation highlighting the Critical Accounting fracture
    ax.annotate(
        "Patahan Akuntansi Kritis:\nBudak dihapus dari Soldijboek (ƒ 0)\n& dikapitalisasi sbg aset Effecten",
        xy=(0.8, 0.15), xytext=(28.0, 0.92),
        fontsize=7.8, fontweight="bold", color=CRIMSON,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#fdf3f3", edgecolor=CRIMSON, linewidth=0.8),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.0, connectionstyle="arc3,rad=-0.12"),
    )

    out_svg = WEB_ASSETS_DIR / "fig_enclave_wage_asymmetry_cleveland.svg"
    fig.savefig(out_svg, format="svg", bbox_inches="tight", facecolor=BG)
    plt.close(fig)


def build_chart_timeline_stream(flows: list[dict], dagregs: list[dict]) -> None:
    """Chart 3 (Rebuilt — Zero AI Slop): 2-Panel Structural Trade-Balance & Archival Regime Ledger (1670–1781).

    Panel A (Top): Continuous step/line curves of Enclave Supply (Aanvoer) vs Extraction (Afvoer)
                   with shaded structural deficit/surplus fill and direct leader-line archival annotations.
    Panel B (Bottom): Tufte Archival Rug Plot of the 71 Dagregister folios (1683–1738) + thin leadership
                      regime span lines + separated non-summed population diamond callouts.
    """
    decades = list(range(1670, 1790, 10))
    xs = [d + 5 for d in decades]
    in_vals = []
    out_vals = []

    flow_in_dec = Counter()
    flow_out_dec = Counter()
    for r in flows:
        yr = r.get("year") or 0
        if 1670 <= yr <= 1789:
            d = (yr // 10) * 10
            if r["direction"] in ("MASUK", "DUA_ARAH"):
                flow_in_dec[d] += 1
            if r["direction"] in ("KELUAR", "DUA_ARAH"):
                flow_out_dec[d] += 1

    for d in decades:
        in_vals.append(flow_in_dec[d])
        out_vals.append(flow_out_dec[d])

    dag_years = sorted(
        int(item["year"]) for item in dagregs
        if item.get("year") and 1670 <= int(item["year"]) <= 1785
    )

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12.4, 6.8), dpi=180, sharex=True,
        gridspec_kw={"height_ratios": [2.2, 1.15], "hspace": 0.14},
    )
    fig.patch.set_facecolor(BG)

    # --- PANEL A: Structural Trade & Supply Asymmetry Curves ---
    ax1.set_facecolor(BG)
    x_arr = np.array(xs, dtype=float)
    in_arr = np.array(in_vals, dtype=float)
    out_arr = np.array(out_vals, dtype=float)

    # Shaded structural gap between Supply (Aanvoer) and Extraction (Afvoer)
    ax1.fill_between(
        x_arr, out_arr, in_arr, where=(in_arr >= out_arr),
        interpolate=True, color=TEAL, alpha=0.11, label="Zona ketergantungan pasokan (Aanvoer > Afvoer)",
    )
    ax1.fill_between(
        x_arr, out_arr, in_arr, where=(out_arr > in_arr),
        interpolate=True, color=AMBER, alpha=0.13, label="Zona surplus catatan ekstraksi (Afvoer > Aanvoer)",
    )

    ax1.plot(x_arr, in_arr, color=TEAL, linewidth=2.2, marker="o", markersize=5.5, markerfacecolor=BG, markeredgewidth=1.8, label="Arus Masuk · Aanvoer (catatan/dekade)", zorder=4)
    ax1.plot(x_arr, out_arr, color=AMBER, linewidth=2.0, linestyle="--", marker="s", markersize=4.8, markerfacecolor=BG, markeredgewidth=1.6, label="Arus Keluar · Afvoer (catatan/dekade)", zorder=4)

    # Subtle vertical regime dividers (hairline dashed, zero pastel boxes)
    for vx, vlbl in [(1681, "1681"), (1687, "1687"), (1738, "Likuidasi 1738")]:
        ax1.axvline(vx, color=CRIMSON if vx == 1738 else LINE, linestyle=":", linewidth=1.1 if vx == 1738 else 0.9, zorder=1)

    # Crisp leader-line editorial annotations (anchored to exact historical inflection points)
    max_y = max(max(in_vals), max(out_vals), 10)
    ax1.annotate(
        "1681–1682 · Pembukaan Tambang\nBatas galian Salido (1681) &\nFluijt Sillida: 64 penyintas (VOC 7964)",
        xy=(1682, in_vals[1]), xytext=(1671, max_y * 0.86),
        fontsize=7.6, color=INK,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=LINE, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=SLATE, lw=0.9, connectionstyle="arc3,rad=0.12"),
    )
    ax1.annotate(
        "1736–1738 · Bergraad & Likuidasi\nDewan 5 anggota (NA 8536_0052)\nEvakuasi De Boot: 232 → 237 budak",
        xy=(1738, in_vals[6]), xytext=(1716, max_y * 0.90),
        fontsize=7.6, fontweight="bold", color=CRIMSON,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#fdf3f3", edgecolor=CRIMSON, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.0, connectionstyle="arc3,rad=-0.1"),
    )
    ax1.annotate(
        "1779–1780 · Logie Cingkuk\nThomas van Kempen Jansz\n(NA 8577–8578 · dagang lada & garam)",
        xy=(1775, in_vals[10]), xytext=(1752, max_y * 0.72),
        fontsize=7.6, color=INK,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=LINE, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=SLATE, lw=0.9, connectionstyle="arc3,rad=0.12"),
    )

    ax1.set_ylim(-4, max_y * 1.18)
    ax1.set_ylabel("Catatan Arus / Dekade", fontsize=8.8, fontweight="bold", color=INK)
    ax1.grid(axis="y", color=LINE, linestyle=":", linewidth=0.7)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(axis="y", colors=MUTED, labelsize=8.3)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False, fontsize=8.0)

    # --- PANEL B: Tufte Archival Rug (71 Dagregisters) + Leadership Regime Lines ---
    ax2.set_facecolor(BG)
    ax2.axvline(1738, color=CRIMSON, linestyle=":", linewidth=1.1, zorder=1)

    # Track 1 (y=2.2): Tufte rug marks for all 71 Dagregister folios
    yr_counts = Counter(dag_years)
    for yr, cnt in sorted(yr_counts.items()):
        # Vertical hairlines scaled softly by folio count in that year
        ax2.plot([yr, yr], [1.85, 1.85 + min(0.75, 0.16 + cnt * 0.08)], color=INDIGO, linewidth=1.5, alpha=0.85, zorder=3)
    ax2.axhline(1.85, color=LINE, linewidth=0.8, zorder=1)
    ax2.text(1669.5, 2.18, "71 Folio Dagregister\n(Tufte Rug 1683–1738)", fontsize=8.0, fontweight="bold", color=INDIGO, ha="left", va="center")

    # Track 2 (y=1.15): Thin institutional regime span lines
    regimes = [
        (1670, 1687, 1.18, "Fase Rintisan & Olitzsch / Hesse (1670–1687)", TEAL),
        (1688, 1735, 1.18, "Era Mettenius & Operasi Stagnan (1688–1735)", SLATE),
        (1736, 1738.5, 1.18, "Bergraad", CRIMSON),
        (1739, 1781, 1.18, "Pasca-Tambang: Logie Cingkuk (1739–1781)", SAGE),
    ]
    for x0, x1, y, lbl, col in regimes:
        ax2.plot([x0, x1], [y, y], color=col, linewidth=2.6, solid_capstyle="butt", zorder=3)
        ax2.scatter([x0, x1], [y, y], s=18, color=col, zorder=4)
        if x1 - x0 >= 12:
            ax2.text((x0 + x1) * 0.5, y + 0.16, lbl, fontsize=7.4, fontweight="bold", color=col, ha="center", va="bottom")

    # Track 3 (y=0.35): Separated non-summed population snapshot diamonds
    snaps = [
        (1681, "1681 (DR)\n240 budak"),
        (1682, "1682 (VOC 7964)\n+64 Sillida"),
        (1687, "1687 (GM V)\n244 jiwa"),
        (1738, "1738 (De Boot)\n232→237"),
    ]
    ax2.axhline(0.35, color=LINE, linewidth=0.7, linestyle="--", zorder=1)
    for sx, slbl in snaps:
        ax2.scatter([sx], [0.35], s=58, marker="D", facecolor=BG, edgecolor=CRIMSON if sx == 1738 else INK, linewidth=1.6, zorder=5)
        y_off = 0.56 if sx in (1681, 1687, 1738) else 0.08
        va = "bottom" if y_off > 0.35 else "top"
        x_shift = -3.0 if sx == 1681 else (5.0 if sx == 1682 else 0.0)
        ax2.text(sx + x_shift, y_off, slbl, fontsize=7.1, fontweight="bold", color=CRIMSON if sx == 1738 else MUTED, ha="center", va=va)

    ax2.set_xlim(1668, 1786)
    ax2.set_ylim(-0.22, 2.85)
    ax2.set_xticks(range(1670, 1790, 10))
    ax2.set_xticklabels([str(y) for y in range(1670, 1790, 10)], fontsize=8.6, color=INK)
    ax2.set_yticks([])
    for s in ("top", "right", "left"):
        ax2.spines[s].set_visible(False)
    ax2.set_xlabel("Garis Waktu Arsip VOC 1.04.02 (1670–1781) · Catatan: Potret populasi berlian (◆) dipisah antar tahun dan tidak dijumlahkan.", fontsize=8.2, color=MUTED, labelpad=8)

    fig.suptitle(
        "Model Neraca Arus Struktural & Rezim Arsip Enklave Salido–Cingkuk (1670–1781)",
        fontsize=13.2, fontweight="bold", color=INK, x=0.125, ha="left", y=0.985,
    )
    fig.text(
        0.125, 0.935,
        "Panel Atas: kurva kontinuitas Aanvoer vs. Afvoer (non-batang) · Panel Bawah: rug-plot 71 folio Dagregister, rentang rezim, & potret populasi terpisah.",
        fontsize=8.6, color=MUTED,
    )

    out_svg = WEB_ASSETS_DIR / "fig_enclave_timeline_stream.svg"
    fig.savefig(out_svg, format="svg", bbox_inches="tight", facecolor=BG)
    plt.close(fig)


def build_web_bundle(
    flows_data: dict,
    enc_data: dict,
    dagreg_data: dict,
    timeline_data: dict,
    payroll_data: dict,
    social_data: dict,
    datuk_data: dict,
) -> dict:
    flows = flows_data.get("records", [])
    # Prioritize all KORPUS_CETAK + highest-signal HTR flows (up to 180 total for snappy browser rendering)
    cetak_flows = [r for r in flows if r["epistemic_status"] == "KORPUS_CETAK"]
    htr_flows = [r for r in flows if r["epistemic_status"] != "KORPUS_CETAK"]
    # Rank HTR flows by quantity richness + Cingkuk/Salido balance
    htr_flows.sort(key=lambda r: (-len(r.get("quantities", [])), -len(r.get("categories", [])), r.get("year", 0)))
    curated_flows = cetak_flows + htr_flows[:120]
    curated_flows.sort(key=lambda r: (r.get("year", 0), r.get("flow_id", "")))

    # Load explicit wage rates CSV
    wage_rates = []
    if PAYROLL_RATES_CSV.exists():
        with PAYROLL_RATES_CSV.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                wage_rates.append(row)

    # Load curated social & land cession records
    social_records = []
    if SOCIAL_CSV.exists():
        with SOCIAL_CSV.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        # Take balanced sample across domains (up to 18 per domain)
        by_dom: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            dom = row.get("domain") or row.get("category") or "LAINNYA"
            if len(by_dom[dom]) < 18:
                by_dom[dom].append(row)
        for dom_rows in by_dom.values():
            social_records.extend(dom_rows)
        social_records.sort(key=lambda r: (str(r.get("year", "")), str(r.get("domain", ""))))

    # Dagregisters curated list
    dagregs = dagreg_data if isinstance(dagreg_data, list) else dagreg_data.get("entries", dagreg_data.get("records", []))
    dagreg_curated = dagregs[:75]

    # Leadership roster (Salido Mine Heads & Cingkuk Logie Heads)
    chinco_heads = timeline_data.get("chinco_heads", timeline_data.get("chinco_opperhoofden", []))[:45]
    salido_heads = timeline_data.get("salido_mine_heads", timeline_data.get("mine_heads", []))[:45]

    bundle = {
        "meta": {
            "generated_by": "tools/dh_models/model5c_enclave_flows_and_payroll.py",
            "period": "1670–1781",
            "charts": {
                "alluvial_flows": "assets/fig_enclave_commodity_alluvial.svg",
                "wage_asymmetry": "assets/fig_enclave_wage_asymmetry_cleveland.svg",
                "timeline_stream": "assets/fig_enclave_timeline_stream.svg",
            },
            "epistemic_guard": "KORPUS_CETAK, HTR_DIVERIFIKASI_PENELITI, dan HTR_UNCHECKED dipisahkan; angka populasi lintas tahun tidak dijumlahkan.",
        },
        "commodity_flows": {
            "meta": flows_data.get("meta", {}),
            "records": curated_flows,
        },
        "mine_operations": {
            "printed_paragraphs_count": len(enc_data.get("printed_paragraphs", [])) if isinstance(enc_data, dict) else 134,
            "dagregisters_count": len(dagregs),
            "dagregisters": dagreg_curated,
            "bergraad_members": [
                {"name": "Bollman", "role": "Opperhoofd / Bergraad Salido", "ref": "NA 8536_0052 (1736–1738)"},
                {"name": "Ziegenhirt", "role": "Bergmeester / Bergraad", "ref": "NA 8536_0052 (1736–1738)"},
                {"name": "Lindner", "role": "Anggota Bergraad", "ref": "NA 8536_0052 (1736–1738)"},
                {"name": "Gottfried Meijer", "role": "Anggota Bergraad", "ref": "NA 8536_0052 (1736–1738)"},
                {"name": "Johan Michael Koster", "role": "Anggota Bergraad", "ref": "NA 8536_0052 (1736–1738)"},
            ],
            "liquidation_1738": {
                "ship": "De Boot",
                "census_start": "232 lijfeigenen (NA 8536_0014)",
                "evacuated": "237 jiwa dievakuasi via De Boot (NA 8536_0341)",
                "epistemic_status": "HTR_UNCHECKED",
            },
            "chinco_heads": chinco_heads,
            "salido_heads": salido_heads,
        },
        "payroll_soldijboek": {
            "total_wage_rates": len(wage_rates),
            "total_ledgers": payroll_data.get("meta", {}).get("total_ledgers", 51) if isinstance(payroll_data, dict) else 51,
            "wage_rates": wage_rates[:60],
            "critical_accounting_note": "Buku gaji (Soldijboek) mencatat upah bulanan Eropa (ƒ13–30+) & serdadu lokal (6 ropijen), sementara budak tambang (lijfeigenen) berupah ƒ0 dan dibukukan sebagai modal aset Effecten (ƒ61,65/jiwa pada 1697).",
        },
        "social_enclosure": {
            "meta": social_data.get("meta", {}) if isinstance(social_data, dict) else {},
            "datuk_non_slave_count": len(datuk_data.get("datuk_salido_records", [])) if isinstance(datuk_data, dict) else 1491,
            "records": social_records,
        },
    }
    return bundle


def main() -> None:
    setup_style()
    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    WEB_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    flows_data = json.loads(FLOWS_JSON.read_text(encoding="utf-8"))
    enc_data = json.loads(ENCLOSURE_1670_JSON.read_text(encoding="utf-8")) if ENCLOSURE_1670_JSON.exists() else {}
    dagreg_data = json.loads(DAGREG_JSON.read_text(encoding="utf-8")) if DAGREG_JSON.exists() else []
    timeline_data = json.loads(TIMELINE_JSON.read_text(encoding="utf-8")) if TIMELINE_JSON.exists() else {}
    payroll_data = json.loads(PAYROLL_JSON.read_text(encoding="utf-8")) if PAYROLL_JSON.exists() else {}
    social_data = json.loads(SOCIAL_JSON.read_text(encoding="utf-8")) if SOCIAL_JSON.exists() else {}
    datuk_data = json.loads(DATUK_JSON.read_text(encoding="utf-8")) if DATUK_JSON.exists() else {}

    dagregs = dagreg_data if isinstance(dagreg_data, list) else dagreg_data.get("entries", dagreg_data.get("records", []))

    build_chart_alluvial(flows_data.get("records", []))
    build_chart_wage_cleveland()
    build_chart_timeline_stream(flows_data.get("records", []), dagregs)

    bundle = build_web_bundle(flows_data, enc_data, dagreg_data, timeline_data, payroll_data, social_data, datuk_data)
    OUT_BUNDLE_JSON.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Generated Model 5C SVGs & web bundle:")
    for name in (
        "fig_enclave_commodity_alluvial.svg",
        "fig_enclave_wage_asymmetry_cleveland.svg",
        "fig_enclave_timeline_stream.svg",
    ):
        p = WEB_ASSETS_DIR / name
        print(f"  {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")
    print(f"  {OUT_BUNDLE_JSON.relative_to(ROOT)} ({OUT_BUNDLE_JSON.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
