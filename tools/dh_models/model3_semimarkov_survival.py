#!/usr/bin/env python3
"""Model 3 DH: Semi-Markov & Competing Risks (Usia Aliansi + Linimasa Kalender Nyata 1600-1785)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import (  # noqa: E402
    LINIMASA_PATH,
    OUT_WEB_DIR,
    PALETTE,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

STATUS_LBL = {
    "voc_alliance": "Aliansi VOC",
    "internal_conflict": "Konflik Internal",
    "foreign_orbit": "Orbit Asing (Inggris/Lain)",
    "aceh_dominion": "Dominasi Aceh",
    "independence": "Otonomi Lokal",
    "voc_withdrawal": "Penarikan VOC",
}

STATUS_COL = {
    "voc_alliance": PALETTE["blue"],
    "internal_conflict": PALETTE["brick"],
    "foreign_orbit": PALETTE["ochre"],
    "aceh_dominion": PALETTE["plum"],
    "independence": PALETTE["sage"],
    "voc_withdrawal": PALETTE["slate"],
}

FORT_CANON = {
    "Indrapura": "Inderapura",
    "Indrapoera": "Inderapura",
    "Indrapoura": "Inderapura",
    "Priaman": "Pariaman",
    "Salida": "Salido",
    "Baros": "Barus",
    "Tikoe": "Tiku",
}

ISKANDAR_MUDA_1615_CLAIMS = {
    "Barus": (
        "<b>Barus · Klaim Diplomatik Aceh (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), Shellabear 1898 L1202, L1216).<br>"
        "Disebut sebagai kutub utara wilayah <i>pihak maghrib</i> ('negeri yang takluk ke Priaman dan ke Barus').<br>"
        "<i>Catatan metode:</i> Ini klaim kedaulatan surat kerajaan (Lombard cat. 5), bukan catatan garnisun harian."
    ),
    "Tiku": (
        "<b>Tiku · Klaim Diplomatik vs Kendali Jauh (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1216, L1236–1240).<br>"
        "Masuk daftar wilayah taklukan, namun sultan justru menolak izin dagang Inggris di Tiku–Priaman<br>"
        "karena <i>'negri itu negri dusun, lagi jauh deri-pada kita'</i>—menunjukkan keterbatasan pengawasan langsung."
    ),
    "Pariaman": (
        "<b>Pariaman · Poros Klaim &amp; Pembatasan Dagang (1615 / 1024 H)</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1202, L1216, L1236–1240).<br>"
        "Disebut sebagai poros taklukan barat ('negeri yang takluk ke Priaman'), tetapi dinyatakan jauh dari pusat<br>"
        "sehingga pedagang Inggris diarahkan berdagang langsung ke bandar Aceh."
    ),
    "Salido": (
        "<b>Salido (Salida) · Klaim Tambang Emas dalam Surat 1615</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1216, L1271).<br>"
        "Disebut eksplisit dalam daftar taklukan serta klaim <i>'gold mines in the country of Priaman in the Salida mountain'</i>.<br>"
        "<i>Catatan metode:</i> Penanda klaim diplomatik sepihak, terpisah dari durasi kendali operasional Semi-Markov."
    ),
    "Inderapura": (
        "<b>Inderapura · Klaim Surat Emas Aceh 1615</b><br>"
        "Sumber: Surat Sultan Iskandar Muda ke Raja James I (MS. Laud Or. b. I (R), L1224; Lombard hlm. 132 cat. 5).<br>"
        "Masuk daftar klaim <i>pihak maghrib</i> bersama Bengkulu, Silebar, Palembang, dan Jambi;<br>"
        "catatan konflik operasional pertama dengan Aceh di korpus VOC baru muncul tahun 1633."
    ),
}


def _build_episode_hover(fort: str, ep: dict) -> str:
    st_name = STATUS_LBL.get(ep["status"], ep["status"])
    nxt_lbl = STATUS_LBL.get(ep["next_status"], ep["next_status"])
    samples = "<br>• ".join(ep.get("samples", [])[:2])
    cross_note = ""
    if fort == "Inderapura" and ep["start"] <= 1682 <= ep["end"]:
        cross_note = (
            "<br><i>Jejak lintas-pelabuhan:</i> Surat dinasti Indrapura–Aceh 20 Jun 1673 (DR1673); "
            "Vogel 1 Jan 1682 mencatat Sultan Mametchia mengunjungi Pulau Cingkuak menerima uang tahunan VOC."
        )
    sample_block = f"<br><b>Contoh catatan ({ep['n_events']} entri):</b><br>• {samples}" if samples else ""
    return (
        f"<b>{fort}</b> ({ep['start']}–{ep['end']})<br>"
        f"Status operasional: <b>{st_name}</b> · Durasi tercatat: <b>{ep['dur']} thn</b><br>"
        f"Pergeseran berikut: <b>{nxt_lbl}</b>"
        f"{sample_block}{cross_note}"
    )


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()

    by_fort: dict[str, list[tuple[int, int, str, str]]] = defaultdict(list)
    with LINIMASA_PATH.open(encoding="utf-8") as f:
        for idx, r in enumerate(csv.DictReader(f)):
            fort_raw = (r.get("fort_name") or "").strip()
            fort = FORT_CANON.get(fort_raw, fort_raw)
            st = (r.get("dominion_status") or "").strip()
            yr_raw = (r.get("year") or "").strip()
            if not fort or not st or not yr_raw.isdigit():
                continue
            by_fort[fort].append((int(yr_raw), idx, st, (r.get("title") or "").strip()[:75]))

    episodes = []
    dwell_by_status: dict[str, list[int]] = defaultdict(list)
    voc_exit_outcomes = Counter()

    for fort, seq in by_fort.items():
        seq.sort(key=lambda x: (x[0], x[1]))
        if not seq:
            continue
        cur_st = seq[0][2]
        start_yr = seq[0][0]
        last_yr = seq[0][0]
        ep_samples = [f"{seq[0][0]}: {seq[0][3]}"] if seq[0][3] else []
        ep_n = 1
        for yr, _, st, ttl in seq[1:]:
            if st != cur_st:
                dur = max(1, yr - start_yr)
                episodes.append({
                    "fort": fort, "status": cur_st, "next_status": st,
                    "start": start_yr, "end": yr, "dur": dur, "censored": False,
                    "n_events": ep_n, "samples": ep_samples,
                })
                dwell_by_status[cur_st].append(dur)
                if cur_st == "voc_alliance":
                    voc_exit_outcomes[st] += 1
                cur_st = st
                start_yr = yr
                ep_samples = [f"{yr}: {ttl}"] if ttl else []
                ep_n = 1
            else:
                ep_n += 1
                if ttl and len(ep_samples) < 3:
                    ep_samples.append(f"{yr}: {ttl}")
            last_yr = yr
        dur_c = max(1, last_yr - start_yr)
        episodes.append({
            "fort": fort, "status": cur_st, "next_status": "Akhir Catatan (Tersensor)",
            "start": start_yr, "end": last_yr, "dur": dur_c, "censored": True,
            "n_events": ep_n, "samples": ep_samples,
        })
        dwell_by_status[cur_st].append(dur_c)

    # Kurva Usia Aliansi (t=0 = tahun pertama masuk Aliansi VOC di tiap pelabuhan)
    voc_eps = [ep for ep in episodes if ep["status"] == "voc_alliance"]
    n_voc = max(1, len(voc_eps))
    t_grid = list(range(0, 51, 2))
    cif_conflict = [100.0 * sum(1 for ep in voc_eps if not ep["censored"] and ep["next_status"] == "internal_conflict" and ep["dur"] <= t) / n_voc for t in t_grid]
    cif_foreign = [100.0 * sum(1 for ep in voc_eps if not ep["censored"] and ep["next_status"] == "foreign_orbit" and ep["dur"] <= t) / n_voc for t in t_grid]
    cif_remain = [100.0 * sum(1 for ep in voc_eps if ep["censored"] or ep["dur"] > t) / n_voc for t in t_grid]

    # Pilih 12 pelabuhan terpadat untuk Linimasa Kalender Nyata (1600-1785), memastikan 5 pelabuhan klaim 1615 + Pulau Cingkuak hadir
    fort_counts = Counter(ep["fort"] for ep in episodes)
    top_forts = [f for f, _ in fort_counts.most_common(12)]
    for must_have in ("Pariaman", "Inderapura", "Tiku", "Pulau Cingkuak"):
        if must_have in by_fort and must_have not in top_forts:
            top_forts[-1] = must_have
    top_forts_rev = top_forts[::-1]

    # Plotly Interaktif: 2 Panel Vertikal (Panel A: Usia Aliansi, Panel B: Linimasa Kalender 1600-1785)
    fig = make_subplots(
        rows=2, cols=1, row_heights=[0.41, 0.59], vertical_spacing=0.22,
        subplot_titles=(
            "A. Kurva Ketahanan Aliansi VOC · t=0 = Tahun Awal Aliansi Tiap Pelabuhan (Painan 1663 · Padang 1665 · Pariaman 1671 · Barus 1679 · Nias 1693)",
            "B. Linimasa Kalender Nyata (1600–1785) &amp; Lapisan Terpisah Klaim Surat Emas Aceh 1615 — Arahkan Kursor untuk Rincian",
        ),
    )

    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_remain, mode="lines+markers", name="Tetap Aliansi / Tersensor (%)",
        line=dict(color=PALETTE["blue"], width=2.4),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> masih bertahan<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_conflict, mode="lines+markers", name="Bergeser ke Konflik Internal (%)",
        line=dict(color=PALETTE["brick"], width=2.2),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> bergeser ke Konflik Internal<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=t_grid, y=cif_foreign, mode="lines+markers", name="Bergeser ke Orbit Asing (%)",
        line=dict(color=PALETTE["ochre"], width=2.2, dash="dash"),
        hovertemplate="Usia Aliansi %{x} tahun: <b>%{y:.1f}%</b> bergeser ke Orbit Asing<extra></extra>",
    ), row=1, col=1)

    seen_legend = set()
    for fort in top_forts_rev:
        f_eps = [ep for ep in episodes if ep["fort"] == fort]
        for ep in f_eps:
            st = ep["status"]
            st_name = STATUS_LBL.get(st, st)
            col = STATUS_COL.get(st, PALETTE["slate"])
            x_end = ep["end"] if ep["end"] > ep["start"] else ep["start"] + 1
            show_lg = st not in seen_legend
            seen_legend.add(st)
            hover_txt = _build_episode_hover(fort, ep)
            fig.add_trace(
                go.Scatter(
                    x=[ep["start"], x_end],
                    y=[fort, fort],
                    mode="lines+markers",
                    name=st_name,
                    legendgroup=st,
                    showlegend=show_lg,
                    line=dict(color=col, width=10),
                    marker=dict(size=7, color=col),
                    customdata=[hover_txt, hover_txt],
                    hovertemplate="%{customdata}<extra></extra>",
                ),
                row=2, col=1,
            )

    # Lapisan terpisah: Klaim Surat Emas Sultan Iskandar Muda ke Raja James I (1615 / 1024 H)
    claim_forts = [f for f in top_forts_rev if f in ISKANDAR_MUDA_1615_CLAIMS]
    if claim_forts:
        fig.add_vline(
            x=1615, line_dash="dot", line_color=PALETTE["plum"], line_width=1.6, opacity=0.72,
            row=2, col=1,
        )
        fig.add_annotation(
            x=1615, y=1.04, xref="x2", yref="y2 domain",
            text="1615 · Klaim Surat Emas Aceh→James I",
            showarrow=False, xanchor="left", xshift=4,
            font=dict(size=10, color=PALETTE["plum"]),
        )
        fig.add_trace(
            go.Scatter(
                x=[1615] * len(claim_forts),
                y=claim_forts,
                mode="markers",
                name="◇ Klaim Diplomatik Aceh 1615 (non-operasional)",
                legendgroup="claim_1615",
                showlegend=True,
                marker=dict(
                    symbol="diamond-open", size=11, color=PALETTE["plum"],
                    line=dict(width=2.3, color=PALETTE["plum"]),
                ),
                customdata=[ISKANDAR_MUDA_1615_CLAIMS[f] for f in claim_forts],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )

    med_voc = float(np.median(dwell_by_status["voc_alliance"])) if dwell_by_status["voc_alliance"] else 0.0
    med_conf = float(np.median(dwell_by_status["internal_conflict"])) if dwell_by_status["internal_conflict"] else 0.0
    fig.update_layout(
        title=dict(
            text="<b>Model 3 DH: Usia Aliansi (Semi-Markov) &amp; Linimasa Kalender Nyata (1600–1785)</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>{len(episodes)} episode di {len(by_fort)} pelabuhan · Median Aliansi VOC = {med_voc:.0f} thn vs Konflik = {med_conf:.0f} thn · Klaim 1615 dipisahkan</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.12, x=0.0, font=dict(size=10)),
        margin=dict(l=24, r=24, t=115, b=118),
        height=690,
    )
    fig.update_annotations(font_size=11)
    fig.update_xaxes(title_text="Usia Aliansi (Tahun Sejak Masuk Aliansi VOC · t=0 = Awal Aliansi Tiap Pelabuhan)", gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(title_text="Proporsi (%)", range=[0, 105], gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_xaxes(title_text="Tahun Kalender Asli (1600–1785)", range=[1600, 1788], dtick=20, gridcolor=PALETTE["grid"], row=2, col=1)
    fig.update_yaxes(automargin=True, gridcolor=PALETTE["grid"], row=2, col=1)
    write_plotly_web(fig, "m3_semimarkov_survival_interactive.html")

    # Matplotlib cetak 300 DPI (2 panel vertikal sama)
    fig_m, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 7.2), gridspec_kw={"height_ratios": [0.95, 1.45], "hspace": 0.44})
    ax1.plot(t_grid, cif_remain, color=PALETTE["blue"], lw=2.2, label="Tetap Aliansi / Tersensor")
    ax1.plot(t_grid, cif_conflict, color=PALETTE["brick"], lw=2.0, label="Ke Konflik Internal")
    ax1.plot(t_grid, cif_foreign, color=PALETTE["ochre"], lw=2.0, linestyle="--", label="Ke Orbit Asing")
    ax1.set_xlabel("Usia Aliansi (Tahun Sejak Masuk Aliansi VOC · t=0 = Awal Aliansi Tiap Pelabuhan)")
    ax1.set_ylabel("Proporsi (%)")
    ax1.set_ylim(0, 105)
    ax1.set_title("A. Kurva Risiko Pesaing Aliansi VOC (Painan 1663 · Padang 1665 · Pariaman 1671 · Barus 1679 · Nias 1693)", loc="left", fontweight="bold", fontsize=9.8)
    ax1.grid(True, linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(fontsize=7.8, frameon=True, facecolor=PALETTE["surface"])

    y_pos = np.arange(len(top_forts_rev))
    for idx, fort in enumerate(top_forts_rev):
        for ep in episodes:
            if ep["fort"] != fort:
                continue
            w = max(1.5, ep["end"] - ep["start"])
            ax2.barh(idx, w, left=ep["start"], height=0.56, color=STATUS_COL.get(ep["status"], PALETTE["slate"]), edgecolor=PALETTE["paper"], lw=0.5)
    ax2.axvline(1615, linestyle=":", color=PALETTE["plum"], lw=1.2, alpha=0.8)
    for idx, fort in enumerate(top_forts_rev):
        if fort in ISKANDAR_MUDA_1615_CLAIMS:
            ax2.scatter([1615], [idx], marker="D", s=46, facecolors="white", edgecolors=PALETTE["plum"], linewidths=1.6, zorder=5)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(top_forts_rev, fontsize=8.4, fontweight="bold")
    ax2.set_xlim(1600, 1788)
    ax2.set_xlabel("Tahun Kalender Asli (1600–1785)")
    ax2.set_title("B. Linimasa Kalender Nyata per Pelabuhan Utama & Lapisan Klaim Surat Emas Aceh 1615 (◇)", loc="left", fontweight="bold", fontsize=9.8)
    ax2.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    patches = [mpatches.Patch(color=STATUS_COL[s], label=STATUS_LBL[s]) for s in ("aceh_dominion", "voc_alliance", "internal_conflict", "foreign_orbit", "independence")]
    patches.append(
        plt.Line2D([0], [0], marker="D", color="w", label="Klaim Diplomatik 1615 (non-operasional)",
                   markerfacecolor="white", markeredgecolor=PALETTE["plum"], markeredgewidth=1.5, markersize=6.5)
    )
    ax2.legend(handles=patches, loc="lower right", ncol=3, fontsize=7.3, frameon=True, facecolor=PALETTE["surface"])

    fig_m.text(0.01, 0.985, "Model 3 DH: Usia Aliansi (Semi-Markov) & Linimasa Kalender Nyata (1600–1785)", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.94, f"Menghitung dwell time nyata pada {len(episodes)} episode ({len(by_fort)} pelabuhan); klaim 1615 dipisahkan sebagai lapisan rujukan diplomatik.", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.subplots_adjust(left=0.12, right=0.98, top=0.88, bottom=0.09)
    save_fig_both(fig_m, "m3_semimarkov_survival")

    ind_eps = [ep for ep in episodes if ep["fort"] == "Inderapura"]
    ind_span = f"{min(ep['start'] for ep in ind_eps)}–{max(ep['end'] for ep in ind_eps)}" if ind_eps else "n/a"

    summary = {
        "id": "m3",
        "title": "Model 3 · Semi-Markov & Linimasa Kalender",
        "interactive_html": "./assets/dh_models/m3_semimarkov_survival_interactive.html",
        "svg_path": "./assets/dh_models/m3_semimarkov_survival.svg",
        "kpis": [
            {"label": "Episode Status Tercatat", "value": f"{len(episodes)} ({len(by_fort)} pelabuhan)"},
            {"label": "Median Durasi Aliansi VOC", "value": f"{med_voc:.0f} tahun"},
            {"label": "Seri Inderapura Utuh", "value": f"{len(ind_eps)} episode ({ind_span})"},
            {"label": "Keluar Aliansi → Konflik / Asing", "value": f"{voc_exit_outcomes['internal_conflict']} / {voc_exit_outcomes['foreign_orbit']}"},
        ],
        "dyad_spotlight": {
            "title": "Klaim Kedaulatan 1615 vs Kendali Efektif & Penyatuan Seri Inderapura (1633–1783)",
            "points": [
                "Surat Emas Sultan Iskandar Muda ke Raja James I (1024 H / 1615 M, MS. Laud Or. b. I (R); Shellabear 1898, docs/biostor-176520.md L1215–1240, L1271) mencantumkan Barus, Pasaman, Tiku, Priaman, Salida (tambang emas), Indrapura, Bengkulu, dan Silebar sebagai wilayah taklukan pihak maghrib.",
                "Namun isi surat yang sama menolak izin dagang Inggris di Tiku–Priaman karena 'negri itu negri dusun, lagi jauh deri-pada kita' (L1236–1240). Denys Lombard (hlm. 132 cat. 5, L6815–6823) menegaskan daftar itu merupakan klaim kedaulatan resmi, sehingga pada Panel B hanya ditandai sebagai lapisan ◇ non-operasional (tidak dihitung sebagai durasi Semi-Markov).",
                "Penyatuan ejaan Indrapura → Inderapura memulihkan seri utuh Inderapura (1633–1783; 36 entri, termasuk surat dinasti Indrapura–Aceh 20 Jun 1673 dalam DR1673 hlm. 158–164) yang sebelumnya terpecah menjadi satu batang terisolasi 1673–1673.",
                "Kesaksian Johann Wilhelm Vogel (1 Jan 1682, docs/bsb10468472.txt L9875–9932) merekam Sultan Mametchia Indrapura datang ke Pulau Cingkuak menerima pembayaran tahunan VOC atas kebebasan dagang lada sebelum retaknya aliansi 1685–1686.",
            ],
        },
        "caution": "Panel A menyelaraskan tiap pelabuhan ke t=0 (tahun awal Aliansi VOC masing-masing); Panel B menampilkan tahun kalender aslinya (1600–1785) dan memisahkan penanda ◇ Klaim Surat Emas 1615 dari perhitungan dwell time agar klaim diplomatik tidak bercampur dengan kendali operasional.",
    }
    (OUT_WEB_DIR / "m3_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
