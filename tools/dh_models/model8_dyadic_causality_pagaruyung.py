#!/usr/bin/env python3
"""Model 8 DH: Uji Dyadic (Pagaruyung <-> 7 Politi + Kontrol Negatif) & Uji Kausalitas Anti-Overclaim."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import (  # noqa: E402
    GRAPH_DATA_PATH,
    OUT_WEB_DIR,
    PALETTE,
    ROOT,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

DYADIC_CSV_PATH = ROOT / "data/research/pagaruyung_dyadic_matrix.csv"
CAUSALITY_JSON_PATH = ROOT / "data/research/pagaruyung_causality_tests.json"

VERDICT_CODE = {
    "ATTESTED_PRIMARY": 3,
    "ATTESTED_INDIRECT_MEDIATED": 2,
    "SYMBOLIC_PATRONAGE_ONLY": 1,
    "NON_ATTESTED_IN_CORPUS": 0,
    "TAMBO_SYMPTOM_ONLY": -1,
}
VERDICT_SHORT = {
    "ATTESTED_PRIMARY": "Primer",
    "ATTESTED_INDIRECT_MEDIATED": "Mediasi",
    "SYMBOLIC_PATRONAGE_ONLY": "Simbolik",
    "NON_ATTESTED_IN_CORPUS": "Nihil",
    "TAMBO_SYMPTOM_ONLY": "Gejala",
}


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()

    with DYADIC_CSV_PATH.open(encoding="utf-8") as f:
        dyad_rows = list(csv.DictReader(f))
    caus = json.loads(CAUSALITY_JSON_PATH.read_text(encoding="utf-8"))
    gv = json.loads(GRAPH_DATA_PATH.read_text(encoding="utf-8"))

    kin = caus["test4_kinship_horizontal_vs_vertical"]
    did = caus["test2_spatial_did"]
    t1 = caus["test1_temporal_causality"]
    vals = kin["contingency_table_2x2"]["values"]  # [[vert_bio, vert_fic], [horiz_bio, horiz_fic]]
    v_bio, v_fic = vals[0]
    h_bio, h_fic = vals[1]
    v_tot = max(1, v_bio + v_fic)
    h_tot = max(1, h_bio + h_fic)

    h_bio_pct = 100.0 * h_bio / h_tot
    h_fic_pct = 100.0 * h_fic / h_tot
    v_bio_pct = 100.0 * v_bio / v_tot
    v_fic_pct = 100.0 * v_fic / v_tot

    display_rows = [r for r in dyad_rows if r["dyad_id"] != "PAGARUYUNG_JAMBU_LIPO_CTRL"]
    display_rows.append({
        "dyad_id": "PAGARUYUNG_DAREK_INTI_TIMUR",
        "polity_label": "Darek Inti–Timur (Suruaso · Sungai Tarap · Limo Kaum · Buo · Sumpur Kudus)",
        "printed_cooccur_windows": "14",
        "curated_surat_hits": "18",
        "seed_kin_bio_marriage": "2",
        "seed_kin_fictive_political": "0",
        "axis1_kinship_bio_verdict": "ATTESTED_INDIRECT_MEDIATED",
        "axis1b_kinship_fictive_verdict": "NON_ATTESTED_IN_CORPUS",
        "axis2_adat_structure_verdict": "ATTESTED_PRIMARY",
        "axis3_institutional_seal_verdict": "ATTESTED_PRIMARY",
        "axis4_economic_corridor_verdict": "ATTESTED_PRIMARY",
        "axis5_tambo_symptom_verdict": "TAMBO_SYMPTOM_ONLY",
        "custom_note": "Koridor internal Darek (GM IV hlm. 66; NA 8368_0448; NA 8492_0078; NA 8466_0176–0177; NA 8505/8506; GLOBALISE v2 inv. 8303/3908).",
    })

    axes_cols = [
        ("axis1_kinship_bio_verdict", "S1: Kekerabatan Bio"),
        ("axis1b_kinship_fictive_verdict", "S1b: Adopsi/Fiktif"),
        ("axis2_adat_structure_verdict", "S2: Adat & Dewan"),
        ("axis3_institutional_seal_verdict", "S3: Cap & Lembaga"),
        ("axis4_economic_corridor_verdict", "S4: Ekonomi & DAS"),
        ("axis5_tambo_symptom_verdict", "S5: Tambo (Gejala)"),
    ]
    dyad_labels = [
        r["polity_label"].split("(")[0].split("[")[0].strip()[:34]
        for r in display_rows
    ]
    z_mat = [[VERDICT_CODE[r[c]] for c, _ in axes_cols] for r in display_rows]
    text_mat = [[VERDICT_SHORT[r[c]] for c, _ in axes_cols] for r in display_rows]
    hover_mat = [
        [
            f"<b>Pagaruyung ↔ {r['polity_label']}</b><br>"
            f"Sumbu: {lbl}<br>Vonis: <b>{r[col]}</b><br>"
            f"Co-occ Cetak: {r['printed_cooccur_windows']} · Surat: {r['curated_surat_hits']} · "
            f"kin_edges(bio/fiktif): {r['seed_kin_bio_marriage']}/{r['seed_kin_fictive_political']}"
            + (f"<br><i>{r['custom_note']}</i>" if r.get("custom_note") else "")
            for col, lbl in axes_cols
        ]
        for r in display_rows
    ]

    # Plotly Interaktif (Panel A: Horizontal 100% Stacked Bar; Panel B: Proportional Symbol Dot-Matrix Track)
    fig = make_subplots(
        rows=2,
        cols=1,
        row_heights=[0.24, 0.76],
        vertical_spacing=0.17,
        subplot_titles=(
            f"A. Struktur Kekerabatan: Horizontal (Pesisir) vs Vertikal (Pagaruyung↔Luar) · OR={kin['fisher_exact_odds_ratio']:.4f}, p={kin['fisher_exact_p_value']:.5f}",
            "B. Peta Simbol Proporsional 5 Sumbu: Pagaruyung ↔ 7 Politi & Darek Inti–Timur (Arahkan Kursor untuk Sumber Primer)",
        ),
    )

    y_bar = [
        f"Vertikal: Pagaruyung ↔ Luar (n={v_tot})",
        f"Horizontal: Pesisir–Kaki Bukit (n={h_tot})",
    ]
    fig.add_trace(
        go.Bar(
            y=y_bar,
            x=[v_bio_pct, h_bio_pct],
            orientation="h",
            name="Biologis / Perkawinan",
            marker_color=PALETTE["blue"],
            text=[f"{v_bio_pct:.1f}% ({v_bio}/{v_tot})", f"{h_bio_pct:.1f}% ({h_bio}/{h_tot})"],
            textposition="inside",
            legendgroup="bar",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            y=y_bar,
            x=[v_fic_pct, h_fic_pct],
            orientation="h",
            name="Adopsi / Patronase / Politik",
            marker_color=PALETTE["terracotta"],
            text=[f"{v_fic_pct:.1f}% ({v_fic}/{v_tot})", f"{h_fic_pct:.1f}% ({h_fic}/{h_tot})"],
            textposition="inside",
            legendgroup="bar",
        ),
        row=1,
        col=1,
    )

    # Panel B: Proportional Symbol Dot-Matrix Track (menggantikan heatmap)
    rows_rev = display_rows[::-1]
    labels_rev = dyad_labels[::-1]
    hover_rev = hover_mat[::-1]
    x_axes = [lbl for _, lbl in axes_cols]

    # Garis trek horizontal tipis per baris agar mata mudah mengikuti tiap wilayah
    for lbl in labels_rev:
        fig.add_trace(
            go.Scatter(
                x=[x_axes[0], x_axes[-1]],
                y=[lbl, lbl],
                mode="lines",
                line=dict(color="#e5ded0", width=1.4),
                hoverinfo="skip",
                showlegend=False,
            ),
            row=2,
            col=1,
        )

    verdict_styles = [
        ("ATTESTED_PRIMARY", "● Primer (Bukti Langsung Arsip)", "circle", 22, PALETTE["blue"], PALETTE["blue"], 1.5),
        ("ATTESTED_INDIRECT_MEDIATED", "● Mediasi (Lewat Perantara)", "circle", 16, PALETTE["sage"], PALETTE["sage"], 1.2),
        ("SYMBOLIC_PATRONAGE_ONLY", "◆ Simbolik (Sapaan/Patronase)", "diamond", 15, PALETTE["ochre"], PALETTE["ochre"], 1.2),
        ("NON_ATTESTED_IN_CORPUS", "○ Nihil (Tidak Tercatat di Arsip)", "circle-open", 10, "#9ca3af", "#9ca3af", 2.0),
        ("TAMBO_SYMPTOM_ONLY", "▲ Gejala Tambo (Bukan Kronologi VOC)", "triangle-up", 13, PALETTE["plum"], PALETTE["plum"], 1.2),
    ]
    for v_code, v_name, sym, sz, col_fill, col_line, lw in verdict_styles:
        xs, ys, hvs = [], [], []
        for r_idx, r in enumerate(rows_rev):
            for c_idx, (col_key, _) in enumerate(axes_cols):
                if r[col_key] == v_code:
                    xs.append(x_axes[c_idx])
                    ys.append(labels_rev[r_idx])
                    hvs.append(hover_rev[r_idx][c_idx])
        if xs:
            fig.add_trace(
                go.Scatter(
                    x=xs,
                    y=ys,
                    mode="markers",
                    name=v_name,
                    legendgroup="dotmatrix",
                    marker=dict(
                        symbol=sym,
                        size=sz,
                        color=col_fill,
                        line=dict(color=col_line if sym == "circle-open" else "#fffdf8", width=lw),
                    ),
                    customdata=hvs,
                    hovertemplate="%{customdata}<extra></extra>",
                ),
                row=2,
                col=1,
            )

    fig.add_vline(x=4.5, line_dash="dash", line_color="#8c7d65", line_width=1.1, opacity=0.75, row=2, col=1)
    fig.update_layout(
        barmode="stack",
        height=760,
        title_text="Model 8 DH: Pagaruyung ↔ 7 Politi + Darek Inti–Timur (Bar Horizontal & Peta Simbol 5 Sumbu)",
        legend=dict(orientation="h", yanchor="top", y=-0.09, xanchor="center", x=0.5, font=dict(size=10.5)),
        margin=dict(l=225, r=30, t=100, b=95),
    )
    fig.update_xaxes(title_text="Proporsi Edge Lintas-Politi (%)", range=[0, 100], gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(automargin=True, row=1, col=1)
    fig.update_xaxes(tickangle=-12, categoryorder="array", categoryarray=x_axes, row=2, col=1)
    fig.update_yaxes(automargin=True, categoryorder="array", categoryarray=labels_rev, row=2, col=1)
    write_plotly_web(fig, "m8_dyadic_causality_interactive.html")

    # Matplotlib cetak 300 DPI (Panel A: Horizontal 100% Stacked Bar; Panel B: Proportional Symbol Dot-Matrix Track)
    fig_m, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 8.8), gridspec_kw={"height_ratios": [0.55, 1.85], "hspace": 0.42})
    y_m = np.arange(2)
    bh = 0.50
    ax1.barh(y_m, [v_bio_pct, h_bio_pct], height=bh, color=PALETTE["blue"], label="Biologis / Perkawinan")
    ax1.barh(y_m, [v_fic_pct, h_fic_pct], height=bh, left=[v_bio_pct, h_bio_pct], color=PALETTE["terracotta"], label="Adopsi / Patronase / Politik")
    ax1.set_yticks(y_m)
    ax1.set_yticklabels([f"Vertikal: Pagaruyung ↔ Luar (n={v_tot})", f"Horizontal: Pesisir–Kaki Bukit (n={h_tot})"], fontsize=8.4, fontweight="bold")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("Proporsi Edge Lintas-Politi (%)")
    ax1.set_title(f"A. Struktur Kekerabatan (OR={kin['fisher_exact_odds_ratio']:.4f}, p={kin['fisher_exact_p_value']:.5f})", loc="left", fontweight="bold")
    ax1.text(v_bio_pct + v_fic_pct / 2, 0, f"{v_fic_pct:.1f}% ({v_fic}/{v_tot})", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax1.text(h_bio_pct / 2, 1, f"{h_bio_pct:.1f}% ({h_bio}/{h_tot})", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", bbox_to_anchor=(1.0, 1.32), ncol=2, fontsize=8.0, frameon=True, facecolor=PALETTE["surface"])

    for i in range(len(display_rows)):
        ax2.axhline(i, color="#e5ded0", lw=1.2, zorder=1)
    mpl_styles = [
        ("ATTESTED_PRIMARY", "o", 260, PALETTE["blue"], "#fffdf8", 1.0, "Primer (Bukti Langsung)"),
        ("ATTESTED_INDIRECT_MEDIATED", "o", 150, PALETTE["sage"], "#fffdf8", 0.9, "Mediasi (Perantara)"),
        ("SYMBOLIC_PATRONAGE_ONLY", "D", 130, PALETTE["ochre"], "#fffdf8", 0.9, "Simbolik (Patronase)"),
        ("NON_ATTESTED_IN_CORPUS", "o", 65, "none", "#9ca3af", 1.7, "Nihil (Tidak Tercatat)"),
        ("TAMBO_SYMPTOM_ONLY", "^", 110, PALETTE["plum"], "#fffdf8", 0.9, "Gejala Tambo"),
    ]
    for v_code, mk, sz_m, fc, ec, lw_m, lbl_m in mpl_styles:
        xs_m, ys_m = [], []
        for i, r in enumerate(display_rows):
            for j, (col_key, _) in enumerate(axes_cols):
                if r[col_key] == v_code:
                    xs_m.append(j)
                    ys_m.append(i)
        if xs_m:
            ax2.scatter(xs_m, ys_m, marker=mk, s=sz_m, facecolors=fc, edgecolors=ec, linewidths=lw_m, label=lbl_m, zorder=3)

    ax2.axvline(4.5, linestyle="--", color="#8c7d65", lw=1.0, alpha=0.8)
    ax2.set_xlim(-0.5, len(axes_cols) - 0.5)
    ax2.set_ylim(-0.6, len(display_rows) - 0.4)
    ax2.invert_yaxis()
    ax2.set_xticks(range(len(axes_cols)))
    ax2.set_xticklabels([lbl for _, lbl in axes_cols], rotation=12, ha="right", fontsize=8.2, fontweight="bold")
    ax2.set_yticks(range(len(display_rows)))
    ax2.set_yticklabels(dyad_labels, fontsize=8.2, fontweight="bold")
    ax2.set_title("B. Peta Simbol Proporsional 5 Sumbu: Pagaruyung ↔ 7 Politi & Darek Inti–Timur", loc="left", fontweight="bold")
    for sp in ("top", "right", "left", "bottom"):
        ax2.spines[sp].set_visible(False)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=7.6, frameon=True, facecolor=PALETTE["surface"])

    did_pp = round(100.0 * did["did_estimate"], 1)
    fig_m.text(0.01, 0.98, "Model 8 DH: Relasi Dyadic Pagaruyung & Uji Kausalitas Anti-Overclaim", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(
        0.01,
        0.94,
        f"Spatial DiD Barat vs Timur = +{did_pp} pp (Fisher p={did['post_period_west_vs_east_fisher_p']:.1e}) · Granger Tahunan VOC→Pagaruyung: NULL (p={t1['tests'][0]['granger_forward_X_to_Y']['p_value']:.2f}).",
        fontsize=8.6,
        color=PALETTE["muted"],
        va="top",
    )
    fig_m.subplots_adjust(left=0.28, right=0.97, top=0.88, bottom=0.12)
    save_fig_both(fig_m, "m8_dyadic_causality")

    # Live Graf v2 eastern & highland place counts
    key_pids = {
        "PL-PAGARUYUNG", "PL-JAMBI", "PL-SIGUNTUR_DHARMASRAYA",
        "PL-SITIUNG", "PL-SIJUNJUNG", "PL-BUO_SUMPUR_KUDUS", "PL-LIMUN_TAMBESI",
    }
    p_by_id = {p["place_id"]: p for p in gv.get("places", []) if p["place_id"] in key_pids}
    shared_labels = [f"{p['canonical_label']} ({p['connected_edge_count']} sisi)" for p in p_by_id.values()]

    summary = {
        "id": "m8",
        "title": "Model 8 · Uji Dyadic & Kausalitas Pagaruyung",
        "interactive_html": "./assets/dh_models/m8_dyadic_causality_interactive.html",
        "svg_path": "./assets/dh_models/m8_dyadic_causality.svg",
        "kpis": [
            {"label": "Kekerabatan Bio Vertikal", "value": f"{v_bio}/{v_tot} ({v_bio_pct:.1f}%)"},
            {"label": "Kekerabatan Bio Horizontal", "value": f"{h_bio}/{h_tot} ({h_bio_pct:.1f}%)"},
            {"label": "Spatial DiD (Barat vs Timur)", "value": f"+{did_pp} pp (p=4.7e-5)"},
            {"label": "Kontrol Negatif (Di Luar Matriks)", "value": "Jambu Lipo: 0 hit / 5 sumbu nihil"},
        ],
        "dyad_spotlight": {
            "title": "Cara Membaca Model 8: Menguji Jenis Hubungan Pagaruyung ke Daerah Lain (Tanpa Overclaim)",
            "points": [
                "Apa yang diuji? Model 8 memisahkan 5 jenis hubungan (biologis, adopsi/patronase, adat, cap/lembaga, dan koridor dagang) agar surat penghormatan ('mengaku anak' atau cap patronase) tidak disalahartikan sebagai garis keturunan darah atau perintah langsung VOC.",
                f"Panel A (Atas — Kekerabatan): Dari n=42 relasi lintas-wilayah, perkawinan/darah mendominasi hubungan horizontal antar-pesisir/kaki bukit ({h_bio}/{h_tot} = {h_bio_pct:.1f}%, mis. Padang–Indrapura, Salido–Sungai Pagu), sedangkan hubungan vertikal Pagaruyung↔Luar didominasi adopsi/patronase/politik ({v_fic}/{v_tot} = {v_fic_pct:.1f}%; Fisher p={kin['fisher_exact_p_value']:.5f}).",
                "Panel B (Bawah — Peta Simbol 5 Sumbu): Tiap baris adalah pasangan Pagaruyung ↔ satu wilayah; ● biru besar ('Primer') berarti bukti langsung di arsip primer, ● hijau sedang ('Mediasi') lewat perantara, ◆ kuning ('Simbolik') sebatas sapaan diplomatik, ○ lingkaran kosong ('Nihil') tidak tercatat, dan ▲ ungu ('Gejala') khusus lapisan tambo.",
                f"Uji Dampak & Waktu: Spatial DiD mencatat selisih +{did_pp} pp kendali kontrak VOC di pesisir barat pasca-1705 dibanding koridor timur, sedangkan uji Granger tahunan (1660–1789) menghasilkan NULL (p={t1['tests'][0]['granger_forward_X_to_Y']['p_value']:.3f}) sehingga lonjakan surat tidak bisa diklaim sebagai kausalitas satu arah.",
            ],
        },
        "caution": (
            "Hasil DiD dan uji Fisher bersifat observasional dan tetap dipengaruhi kepadatan pencatatan Benteng Padang; "
            "Sumbu Tambo (S5) dipertahankan terpisah sebagai gejala sejarah, bukan dasar silsilah maupun klaim kausalitas langsung. "
            "Kontrol negatif metodologis (Jambu Lipo = 0 hit di 5 sumbu arsip) dipisahkan ke catatan metodologi dan tidak ditampilkan sebagai variabel matriks agar seluruh 8 baris merepresentasikan koridor teratestasi."
        ),
    }
    (OUT_WEB_DIR / "m8_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
