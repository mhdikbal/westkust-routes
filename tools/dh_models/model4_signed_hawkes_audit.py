#!/usr/bin/env python3
"""Model 4 DH: Signed Hawkes Audit (Eksitasi vs Inhibisi & Peta Jalan E1)."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

THIS_DIR = Path(__file__).resolve().parent
ROOT_DIR = THIS_DIR.parents[1]
GRAPH_V2_DIR = ROOT_DIR / "tools/graph_v2"
for p in (THIS_DIR, GRAPH_V2_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from audit_lorenz_hypotheses import HYPOTHESES  # noqa: E402
from common import (  # noqa: E402
    HAWKES_STRATUM_PATH,
    OUT_WEB_DIR,
    PALETTE,
    ROOT,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

E1_AUDIT_PATH = ROOT / "data/research/hawkes_e1_cross_witness_audit.json"


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()

    # 1. Petakan 16 rantai pada sumbu bertanda: +1 Eskalasi/Generatif, -1 Inhibisi/Preventif, 0 Teredam/Kontrol
    signed_rows = []
    for h in HYPOTHESES:
        l4 = h["l4_direction"]
        if l4 == "PREVENTIVE":
            score, grp, col = -1.0, "Inhibisi / Preventif (α < 0)", PALETTE["blue"]
        elif l4 == "GENERATIVE":
            score, grp, col = 1.0, "Eskalasi / Generatif (α > 0)", PALETTE["terracotta"]
        else:
            score, grp, col = 0.0, "Teredam / Kontrol Negatif (α ≈ 0)", PALETTE["ochre"]
        signed_rows.append({
            "id": h["id"],
            "year": h["trigger_year"],
            "score": score,
            "grp": grp,
            "col": col,
            "title": h["title"][:68],
            "basis": h["basis"],
            "verdict": h["verdict_label"],
        })

    # Offset tipis x_plot untuk tahun yang memiliki >1 hipotesis (mis. 1705: +1 vs -1)
    yr_counts = Counter(r["year"] for r in signed_rows)
    yr_seen: Counter[int] = Counter()
    for r in signed_rows:
        y = r["year"]
        if yr_counts[y] > 1:
            idx = yr_seen[y]
            yr_seen[y] += 1
            r["x_plot"] = y + (-0.8 if idx % 2 == 0 else 0.8)
        else:
            r["x_plot"] = float(y)

    # 2. Peta jalan E1 x Hari Tepat dari 141 baris Hawkes
    dec_ready: dict[int, Counter] = defaultdict(Counter)
    total_rows, e1_exact = 0, 0
    with HAWKES_STRATUM_PATH.open(encoding="utf-8") as f:
        for sr in csv.DictReader(f):
            total_rows += 1
            m = re.match(r"EVT-(\d{4})-", sr["event_id"])
            if not m:
                continue
            dec = (int(m.group(1)) // 10) * 10
            is_e1 = sr["evidence_tier"] == "E1_SOURCE_VERIFIED"
            is_ex = sr["precision_status"] == "exact_day"
            if is_e1 and is_ex:
                dec_ready[dec]["E1 + Hari Tepat (Siap Fit)"] += 1
                e1_exact += 1
            elif is_ex:
                dec_ready[dec]["Hari Tepat, Menunggu Verifikasi E1"] += 1
            else:
                dec_ready[dec]["Butuh Verifikasi E1 & Tanggal Tepat"] += 1

    decs = sorted(dec_ready.keys())
    dec_labels = [f"{d}-an" for d in decs]

    # Plotly Interaktif
    fig = make_subplots(
        rows=2, cols=1, row_heights=[0.52, 0.48], vertical_spacing=0.24,
        subplot_titles=(
            "A. Orientasi Dampak 16 Rantai (Eskalasi +1 vs Inhibisi -1 vs Teredam 0) + Guncangan Eksogen",
            "B. Peta Jalan Syarat E1 × Hari Tepat per Dekade (Mengapa G_causal = 0 · 0/10 PASS)",
        ),
    )

    for grp_name, col in [
        ("Eskalasi / Generatif (α > 0)", PALETTE["terracotta"]),
        ("Inhibisi / Preventif (α < 0)", PALETTE["blue"]),
        ("Teredam / Kontrol Negatif (α ≈ 0)", PALETTE["ochre"]),
    ]:
        sub = [r for r in signed_rows if r["grp"] == grp_name]
        fig.add_trace(
            go.Bar(
                x=[r["x_plot"] for r in sub],
                y=[r["score"] if r["score"] != 0 else 0.18 for r in sub],
                width=2.2,
                name=grp_name,
                marker_color=col,
                customdata=[
                    f"<b>{r['id']} ({r['year']})</b><br>{r['title']}<br>"
                    f"Status: <b>{r['verdict']}</b><br><i>{r['basis'][:140]}...</i>"
                    for r in sub
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=1, col=1,
        )

    for ex_yr, ex_lbl, ex_y in [
        (1659, "1659: Traktat Aceh", 1.22),
        (1663, "1663: Traktat Painan", 1.04),
        (1685, "1685: EIC Bengkulu", 1.22),
        (1740, "1740: Perang Jawa/Padang", 1.22),
    ]:
        fig.add_vline(x=ex_yr, line_dash="dot", line_color=PALETTE["ink"], line_width=1.1, row=1, col=1)
        fig.add_annotation(x=ex_yr, y=ex_y, text=ex_lbl, showarrow=False, font=dict(size=9.5, color=PALETTE["ink"]), row=1, col=1)

    backlog_cats = [
        ("E1 + Hari Tepat (Siap Fit)", PALETTE["sage"]),
        ("Hari Tepat, Menunggu Verifikasi E1", PALETTE["blue"]),
        ("Butuh Verifikasi E1 & Tanggal Tepat", PALETTE["ochre"]),
    ]
    for cat, col in backlog_cats:
        fig.add_trace(
            go.Bar(
                x=dec_labels,
                y=[dec_ready[d].get(cat, 0) for d in decs],
                name=cat,
                marker_color=col,
                customdata=[f"<b>{dl}</b> · {cat}: <b>{dec_ready[d].get(cat, 0)}</b> baris" for d, dl in zip(decs, dec_labels)],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    fig.update_layout(
        barmode="stack",
        title=dict(
            text="<b>Model 4 DH: Signed Hawkes (Eskalasi vs Inhibisi) & Peta Jalan Verifikasi E1</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>G_causal = 0 · 0/10 PASS: tidak melakukan fitting parameter palsu sebelum baris E1 + Hari Tepat ({e1_exact}/{total_rows}) terpenuhi</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.14, x=0.0, font=dict(size=10)),
        margin=dict(l=20, r=20, t=118, b=105),
        height=600,
    )
    fig.update_annotations(font_size=11)
    fig.update_yaxes(title_text="Arah (+1 / -1)", range=[-1.25, 1.35], gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(title_text="Baris Kandidat", gridcolor=PALETTE["grid"], row=2, col=1)
    write_plotly_web(fig, "m4_signed_hawkes_interactive.html")

    # Matplotlib cetak 300 DPI
    fig_m, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.8, 6.2), gridspec_kw={"height_ratios": [1.1, 1.0], "hspace": 0.42})
    for r in signed_rows:
        val = r["score"] if r["score"] != 0 else 0.18
        ax1.bar(r["x_plot"], val, width=2.0, color=r["col"], edgecolor=PALETTE["paper"])
    ax1.axhline(0, color=PALETTE["ink"], lw=0.9)
    for ex_yr, ex_lbl, ex_y in [
        (1659, "1659 Aceh", 1.18),
        (1663, "1663 Painan", 0.98),
        (1685, "1685 EIC", 1.18),
        (1740, "1740", 1.18),
    ]:
        ax1.axvline(ex_yr, color=PALETTE["muted"], linestyle=":", lw=1.0)
        ax1.text(ex_yr + 0.8, ex_y, ex_lbl, fontsize=7.6, color=PALETTE["ink"])
    ax1.set_ylim(-1.25, 1.35)
    ax1.set_ylabel("Arah (+1 / -1)")
    ax1.set_title("A. Orientasi 16 Rantai (Jingga = Eskalasi, Biru = Inhibisi Preventif, Kuning = Teredam)", loc="left", fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    bottom = np.zeros(len(decs))
    x = np.arange(len(decs))
    for cat, col in backlog_cats:
        vals = np.array([dec_ready[d].get(cat, 0) for d in decs])
        ax2.bar(x, vals, bottom=bottom, color=col, label=cat, edgecolor=PALETTE["paper"])
        bottom += vals
    ax2.set_xticks(x)
    ax2.set_xticklabels(dec_labels, rotation=35, ha="right", fontsize=8)
    ax2.set_ylabel("Jumlah Baris")
    ax2.set_title("B. Backlog Verifikasi Sumber Primer E1 & Hari Tepat (141 Baris)", loc="left", fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(fontsize=7.6, frameon=True, facecolor=PALETTE["surface"])

    fig_m.text(0.01, 0.98, "Model 4 DH: Signed Hawkes (Eskalasi vs Inhibisi) & Peta Jalan Verifikasi E1", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.935, "Memperlihatkan keterbatasan kernel positif murni sekaligus menjaga gerbang G_causal = 0 hingga pembacaan sumber primer selesai.", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.subplots_adjust(left=0.08, right=0.98, top=0.87, bottom=0.11)
    save_fig_both(fig_m, "m4_signed_hawkes")

    e1_audit = json.loads(E1_AUDIT_PATH.read_text(encoding="utf-8")) if E1_AUDIT_PATH.is_file() else {}
    n_printed_cand = e1_audit.get("printed_exact_day_candidates_count", 0)
    n_htr_pend = e1_audit.get("htr_exact_day_pending_image_count", 0)

    n_prev = sum(1 for r in signed_rows if r["score"] < 0)
    n_gen = sum(1 for r in signed_rows if r["score"] > 0)
    summary = {
        "id": "m4",
        "title": "Model 4 · Signed Hawkes & Peta Jalan E1",
        "interactive_html": "./assets/dh_models/m4_signed_hawkes_interactive.html",
        "svg_path": "./assets/dh_models/m4_signed_hawkes.svg",
        "kpis": [
            {"label": "Status Gerbang Kausal", "value": "0/10 PASS (Ditahan)"},
            {"label": "Baris Siap (E1 + Hari Tepat)", "value": f"{e1_exact} / {total_rows}"},
            {"label": "Kandidat Cetak Hari Tepat", "value": f"{n_printed_cand} baris siap-audit"},
            {"label": "Rantai Eskalasi / Preventif", "value": f"{n_gen} / {n_prev}"},
        ],
        "dyad_spotlight": {
            "title": "Peta Jalan Membuka Gerbang E1 (Tanpa Melonggarkan G_causal = 0)",
            "points": [
                f"Dari {total_rows} baris kandidat Hawkes, baru {e1_exact} baris yang berstatus E1 + Hari Tepat; audit silang terhadap linimasa_events.csv (data/research/hawkes_e1_cross_witness_audit.json) menemukan {n_printed_cand} baris berhari tepat tambahan yang sudah memiliki saksi cetak (DR/GM/CD/Netscher) dan siap diaudit promosi E1 tanpa menyentuh file baseline terkunci.",
                f"Sementara itu, {n_htr_pend} baris berhari tepat lainnya bertumpu pada arsip HTR sehingga tetap ditahan pada status menunggu pemeriksaan citra Nationaal Archief.",
                "Dengan demikian, gerbang G_causal = 0 (0/10 PASS) tetap dipertahankan secara ketat hingga verifikasi tingkat-baris selesai.",
            ],
        },
        "caution": "Model ini sengaja menahan estimasi parameter eksitasi/inhibisi hingga syarat sumber primer E1 dan presisi hari terpenuhi; tidak ada koefisien kausal yang dipaksakan.",
    }
    (OUT_WEB_DIR / "m4_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
