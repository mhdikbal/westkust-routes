#!/usr/bin/env python3
"""Model 7 DH: Galeri 3 Grafik Beranotasi Aktor Kolonial & Asing (VOC, EIC, & Perantara, 1635–1793)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import (  # noqa: E402
    GRAPH_DATA_PATH,
    OUT_WEB_DIR,
    PALETTE,
    configure_matplotlib,
    ensure_dirs,
    hex_to_rgba,
    save_fig_both,
    write_plotly_web,
)

RUMPUN_MAP = {
    "MORSHANDEL_DAN_KORUPSI_KAS": "Dagang Pribadi & Morshandel",
    "PRIVATE_TRADE_MORSHANDEL": "Dagang Pribadi & Morshandel",
    "MANIPULASI_TAKARAN_DAN_KADAR": "Takaran, Kadar, & Selisih Harga",
    "WEIGHT_ASSAY_PRICE_FRAUD": "Takaran, Kadar, & Selisih Harga",
    "PEMERASAN_DAN_EKSPLOITASI": "Utang Paksa, Bunga, & Ekstraksi Kerja",
    "COERCIVE_DEBT_SLAVERY_AND_EXTORTION": "Utang Paksa, Bunga, & Ekstraksi Kerja",
    "BRIBERY_OFFICE_ABUSE": "Wewenang Jabatan, Suap, & Yurisdiksi",
    "PELAMPAUAN_WEWENANG_HUKUM_POLITIK": "Wewenang Jabatan, Suap, & Yurisdiksi",
    "KOLUSI_DAN_SELEKSI_BUDAK": "Jaringan Budak & Perantara Lintas-Bendera",
    "FOREIGN_INTERMEDIARY_COLLUSION": "Jaringan Budak & Perantara Lintas-Bendera",
}

BLOC_LABEL = {
    "VOC": "VOC (Salido & Westkust)",
    "EIC": "EIC / Inggris (BL IOR)",
    "FOREIGN_INTERMEDIARY": "Perantara & Aktor Asing",
}

BLOC_COLOR = {
    "VOC": PALETTE["blue"],
    "EIC": PALETTE["ochre"],
    "FOREIGN_INTERMEDIARY": PALETTE["plum"],
}

RUMPUN_ORDER = [
    "Dagang Pribadi & Morshandel",
    "Takaran, Kadar, & Selisih Harga",
    "Utang Paksa, Bunga, & Ekstraksi Kerja",
    "Wewenang Jabatan, Suap, & Yurisdiksi",
    "Jaringan Budak & Perantara Lintas-Bendera",
]


def _classify_response(resp: str, tier: str) -> str:
    if tier == "HTR_UNCHECKED":
        return "Terdokumentasi / Antrean Cek HTR"
    r = (resp or "").lower()
    if any(k in r for k in ("pengadilan", "rechte", "dipecat", "denda", "beboet", "diganti", "disingkirkan", "dihukum", "vonis", "hukuman")):
        return "Proses Hukum / Pemecatan / Denda"
    if any(k in r for k in ("mengganti jadwal", "beralih ke sistem", "melarang", "lisensi", "menghentikan sementara", "mengatur")):
        return "Reformasi Aturan / Lisensi"
    if any(k in r for k in ("teguran", "dipanggil", "pemeriksaan", "audit", "menuntut", "menolak", "peringatan", "pengawas", "menyelidiki", "penyelidikan")):
        return "Teguran / Pemanggilan / Audit"
    return "Terdokumentasi / Antrean Cek HTR"


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()

    gv = json.loads(GRAPH_DATA_PATH.read_text(encoding="utf-8"))
    raw_cases = gv.get("colonial_malfeasance_cases") or []
    rows = []
    for c in raw_cases:
        bloc = c.get("actor_bloc", "VOC")
        rumpun = RUMPUN_MAP.get(c.get("category", ""), "Wewenang Jabatan, Suap, & Yurisdiksi")
        resp_type = _classify_response(c.get("institutional_response", ""), c.get("epistemic_tier", ""))
        rows.append({
            **c,
            "bloc_label": BLOC_LABEL.get(bloc, bloc),
            "rumpun": rumpun,
            "resp_type": resp_type,
        })

    df = pd.DataFrame(rows)

    # =========================================================================
    # 1. GRAFIK BERANOTASI 1: Peta Cerita Kronologis 1635–1793 (3 Lajur Blok)
    # =========================================================================
    bloc_lanes = ["FOREIGN_INTERMEDIARY", "EIC", "VOC"]
    lane_labels = [
        f"Perantara & Asing ({int((df['actor_bloc']=='FOREIGN_INTERMEDIARY').sum())})",
        f"EIC / Inggris ({int((df['actor_bloc']=='EIC').sum())})",
        f"VOC Salido & Westkust ({int((df['actor_bloc']=='VOC').sum())})",
    ]
    lane_y = {b: i for i, b in enumerate(bloc_lanes)}

    fig_tl = go.Figure()
    for b_idx, bloc in enumerate(bloc_lanes):
        sub = df[df["actor_bloc"] == bloc].copy()
        for tier_grp, sym, t_sfx in [
            (sub[sub["epistemic_tier"] != "HTR_UNCHECKED"], "circle", "Cetak / GT / Verifikasi NA"),
            (sub[sub["epistemic_tier"] == "HTR_UNCHECKED"], "diamond-open", "HTR_UNCHECKED"),
        ]:
            if tier_grp.empty:
                continue
            ys = []
            seen_xy: Counter = Counter()
            for _, row in tier_grp.iterrows():
                k_xy = (int(row["year"]), b_idx)
                off = (seen_xy[k_xy] % 5 - 2) * 0.085
                seen_xy[k_xy] += 1
                ys.append(b_idx + off)
            fig_tl.add_trace(go.Scatter(
                x=tier_grp["year"],
                y=ys,
                mode="markers",
                name=f"{BLOC_LABEL[bloc]} ({t_sfx})",
                marker=dict(
                    symbol=sym, size=10.5, color=BLOC_COLOR[bloc],
                    line=dict(width=1.7, color=PALETTE["ink"] if sym == "circle" else BLOC_COLOR[bloc]),
                ),
                customdata=[
                    f"<b>{r['case_id']} ({r['date_label']})</b> · {r['bloc_label']}<br>"
                    f"Pelaku: <b>{r['actors']}</b><br>"
                    f"Rumpun: <b>{r['rumpun']}</b><br>"
                    f"Wilayah: {', '.join(r['place_labels'])}<br>"
                    f"Praktik: {r['modus_operandi'][:150]}<br>"
                    f"Respons: {r['institutional_response'][:130]}<br>"
                    f"Status: <b>{r['epistemic_tier']}</b> · {r['source_citation']}"
                    for _, r in tier_grp.iterrows()
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ))

    # 10 Anotasi Editorial Bergaris Penunjuk (posisi disebar agar tidak tumpang tindih)
    callouts = [
        (1675, lane_y["FOREIGN_INTERMEDIARY"], "1675 · Lisensi 3 Tionghoa<br>Padang → budak Nias", 28, -32, PALETTE["plum"]),
        (1688, lane_y["VOC"], "1688 · Peperman mark-up<br>31 budak Nias (49 rsd)", -42, -46, PALETTE["blue"]),
        (1693, lane_y["VOC"], "1693 · Hofman perbesar<br>takaran oliematen Tiku", 20, -42, PALETTE["blue"]),
        (1697, lane_y["VOC"], "1697 · Boudens klaim<br>Teluk Buton (>100 budak)", 36, 44, PALETTE["blue"]),
        (1728, lane_y["VOC"], "1728 · Mettenius bunga<br>16,7%/bln di Salido", -26, 44, PALETTE["blue"]),
        (1732, lane_y["VOC"], "1732 · Patroli VOC selundup<br>budak Nias (PB IV)", 16, -44, PALETTE["blue"]),
        (1738, lane_y["VOC"], "1738 · Seleksi 40 budak<br>likuidasi Salido", 34, 42, PALETTE["blue"]),
        (1751, lane_y["EIC"], "1751–53 · Pendudukan Natal<br>& suap R. Hindley", -28, -42, PALETTE["ochre"]),
        (1764, lane_y["EIC"], "1764–67 · Bahar volume vs<br>weight & debt-slavery", 30, 42, PALETTE["ochre"]),
        (1793, lane_y["FOREIGN_INTERMEDIARY"], "1793 · Bergman & korsair<br>Prancis Le Même", -38, 36, PALETTE["plum"]),
    ]
    for cx, cy, ctxt, ax, ay, ccol in callouts:
        fig_tl.add_annotation(
            x=cx, y=cy, text=ctxt, showarrow=True, arrowhead=2, arrowsize=0.8, arrowwidth=1.2,
            arrowcolor=ccol, ax=ax, ay=ay,
            bgcolor="#faf7f0", bordercolor=ccol, borderwidth=1, borderpad=3,
            font=dict(size=9.5, color=PALETTE["ink"]),
        )

    fig_tl.update_layout(
        title=dict(
            text="<b>Peta Cerita Kronologis Aktor Kolonial &amp; Asing (VOC · EIC · Perantara, 1635–1793)</b><br>"
                 "<span style='font-size:11px;color:#5a6670'>43 perkara beranotasi · ● = Korpus Cetak / GT / Verifikasi NA · ◇ = HTR_UNCHECKED · Arahkan kursor untuk detail lengkap</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=13.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.16, x=0.0, font=dict(size=9.8)),
        margin=dict(l=20, r=24, t=95, b=115),
        height=540,
    )
    fig_tl.update_xaxes(title_text="Tahun Kalender (1630–1798)", range=[1628, 1800], dtick=20, gridcolor=PALETTE["grid"])
    fig_tl.update_yaxes(
        tickvals=list(range(len(bloc_lanes))),
        ticktext=lane_labels,
        range=[-0.65, 2.65],
        automargin=True,
        gridcolor=PALETTE["grid"],
    )
    write_plotly_web(fig_tl, "m7_colonial_annotated_timeline.html")

    # =========================================================================
    # 2. GRAFIK BERANOTASI 2: Alur Alluvial/Sankey 3-Lapis Beranotasi
    # =========================================================================
    blocs = ["VOC (Salido & Westkust)", "EIC / Inggris (BL IOR)", "Perantara & Aktor Asing"]
    resps = [
        "Proses Hukum / Pemecatan / Denda",
        "Teguran / Pemanggilan / Audit",
        "Reformasi Aturan / Lisensi",
        "Terdokumentasi / Antrean Cek HTR",
    ]
    nodes_lbl = blocs + RUMPUN_ORDER + resps
    idx_of = {lbl: i for i, lbl in enumerate(nodes_lbl)}
    node_cols = [
        PALETTE["blue"], PALETTE["ochre"], PALETTE["plum"],
        PALETTE["terracotta"], PALETTE["slate"], PALETTE["brick"], PALETTE["sage"], PALETTE["ink"],
        PALETTE["blue"], PALETTE["terracotta"], PALETTE["sage"], PALETTE["muted"],
    ]

    src_idx, tgt_idx, val_list, col_list, hover_list = [], [], [], [], []
    for (bl, rp), grp in df.groupby(["bloc_label", "rumpun"]):
        ids_sample = ", ".join(grp["case_id"].tolist()[:4])
        src_idx.append(idx_of[bl])
        tgt_idx.append(idx_of[rp])
        val_list.append(int(len(grp)))
        base_c = PALETTE["blue"] if "VOC" in bl else (PALETTE["ochre"] if "EIC" in bl else PALETTE["plum"])
        col_list.append(hex_to_rgba(base_c, 0.38))
        hover_list.append(f"<b>{bl} → {rp}</b><br>Jumlah: <b>{len(grp)}</b> perkara<br>Contoh: {ids_sample}")

    for (rp, rs), grp in df.groupby(["rumpun", "resp_type"]):
        ids_sample = ", ".join(grp["case_id"].tolist()[:4])
        src_idx.append(idx_of[rp])
        tgt_idx.append(idx_of[rs])
        val_list.append(int(len(grp)))
        col_list.append(hex_to_rgba(PALETTE["terracotta"], 0.28))
        hover_list.append(f"<b>{rp} → {rs}</b><br>Jumlah: <b>{len(grp)}</b> perkara<br>Contoh: {ids_sample}")

    fig_sankey = go.Figure(data=[go.Sankey(
        arrangement="snap",
        node=dict(
            pad=14, thickness=16,
            line=dict(color=PALETTE["ink"], width=0.5),
            label=nodes_lbl, color=node_cols,
            hovertemplate="%{label}: <b>%{value}</b> perkara<extra></extra>",
        ),
        link=dict(
            source=src_idx, target=tgt_idx, value=val_list, color=col_list,
            customdata=hover_list, hovertemplate="%{customdata}<extra></extra>",
        ),
    )])
    fig_sankey.update_layout(
        title=dict(
            text="<b>Alur Praktik Ekonomi-Politik &amp; Respons Kelembagaan (VOC · EIC · Asing, 1635–1793)</b><br>"
                 f"<span style='font-size:11px;color:#5a6670'>{len(df)} perkara: VOC terpusat di morshandel &amp; takaran (20/32), EIC di private trade &amp; utang-budak, perantara di lintas-bendera</span>",
            x=0.02, y=0.97, yanchor="top", font=dict(size=13.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        margin=dict(l=18, r=18, t=78, b=56),
        height=470,
        annotations=[dict(
            x=0.0, y=-0.10, xref="paper", yref="paper", showarrow=False,
            text="Catatan Editorial: Hanya 7/43 perkara berujung vonis hukum/pemecatan/denda keras; sebagian besar berhenti pada teguran administratif (13) atau catatan arsip.",
            font=dict(size=10, color=PALETTE["muted"]),
        )],
    )
    write_plotly_web(fig_sankey, "m7_colonial_foreign_sankey.html")

    # =========================================================================
    # 3. GRAFIK BERANOTASI 3: Matriks Pelabuhan × 5 Rumpun Praktik
    # =========================================================================
    place_counter: Counter = Counter()
    place_rumpun_cases: dict[tuple[str, str], list[str]] = {}
    for _, r in df.iterrows():
        for pl in (r.get("place_labels") or []):
            place_counter[pl] += 1
            key = (pl, r["rumpun"])
            place_rumpun_cases.setdefault(key, []).append(f"{r['case_id']} ({r['year']})")

    top_places = [pl for pl, _ in place_counter.most_common(10)][::-1]
    z_mat, text_mat, hover_mat = [], [], []
    for pl in top_places:
        zr, tr, hr = [], [], []
        for rp in RUMPUN_ORDER:
            cids = place_rumpun_cases.get((pl, rp), [])
            cnt = len(cids)
            zr.append(cnt)
            tr.append(str(cnt) if cnt > 0 else "·")
            hr.append(
                f"<b>{pl}</b> × <b>{rp}</b><br>"
                f"Jumlah perkara: <b>{cnt}</b><br>"
                f"{('<br>'.join(cids[:6])) if cids else 'Tidak ada perkara tercatat'}"
            )
        z_mat.append(zr)
        text_mat.append(tr)
        hover_mat.append(hr)

    fig_mat = go.Figure(data=go.Heatmap(
        z=z_mat, x=RUMPUN_ORDER, y=top_places,
        text=text_mat, texttemplate="%{text}", textfont=dict(size=11.5),
        colorscale=[[0.0, "#f3ede0"], [0.2, "#e6c79c"], [0.55, "#c88a2e"], [0.85, "#9f5222"], [1.0, "#17232c"]],
        showscale=False, xgap=4, ygap=4,
        customdata=hover_mat, hovertemplate="%{customdata}<extra></extra>",
    ))
    fig_mat.update_layout(
        title=dict(
            text="<b>Matriks Konsentrasi Pelabuhan × Rumpun Praktik Aktor Kolonial &amp; Asing (1635–1793)</b><br>"
                 "<span style='font-size:11px;color:#5a6670'>10 lokus terpadat · Arahkan kursor ke setiap sel untuk melihat kode perkara dan tahun kejadian</span>",
            x=0.02, y=0.97, yanchor="top", font=dict(size=13.5, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        xaxis=dict(side="top", tickangle=-14, tickfont=dict(size=9.8)),
        yaxis=dict(automargin=True, tickfont=dict(size=10.5)),
        margin=dict(l=20, r=20, t=145, b=36),
        height=490,
    )
    write_plotly_web(fig_mat, "m7_colonial_port_matrix.html")

    # =========================================================================
    # 4. Matplotlib 300 DPI (Cetak)
    # =========================================================================
    fig_m, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 5.2), gridspec_kw={"width_ratios": [1.05, 1.25]})
    bloc_cols = ["VOC", "EIC", "FOREIGN_INTERMEDIARY"]
    bloc_short = ["VOC", "EIC (Inggris)", "Perantara Asing"]
    mat = np.zeros((len(RUMPUN_ORDER), len(bloc_cols)), dtype=int)
    for i, rp in enumerate(RUMPUN_ORDER):
        for j, bl in enumerate(bloc_cols):
            mat[i, j] = int(((df["rumpun"] == rp) & (df["actor_bloc"] == bl)).sum())

    ax1.imshow(mat, cmap="YlOrBr", aspect="auto")
    ax1.set_xticks(np.arange(len(bloc_short)))
    ax1.set_xticklabels(bloc_short, fontsize=8.5, fontweight="bold")
    ax1.set_yticks(np.arange(len(RUMPUN_ORDER)))
    ax1.set_yticklabels(RUMPUN_ORDER, fontsize=8.2, fontweight="bold")
    for i in range(len(RUMPUN_ORDER)):
        for j in range(len(bloc_short)):
            c_txt = "#ffffff" if mat[i, j] > mat.max() * 0.55 else PALETTE["ink"]
            ax1.text(j, i, str(mat[i, j]), ha="center", va="center", color=c_txt, fontsize=9.2, fontweight="bold")
    ax1.set_title("A. Matriks Blok Aktor × Rumpun Praktik", loc="left", fontweight="bold", fontsize=9.8)

    y_map = {rp: i for i, rp in enumerate(RUMPUN_ORDER)}
    for bloc in bloc_cols:
        sub = df[df["actor_bloc"] == bloc]
        c_ver = sub[sub["epistemic_tier"] != "HTR_UNCHECKED"]
        c_htr = sub[sub["epistemic_tier"] == "HTR_UNCHECKED"]
        if not c_ver.empty:
            ax2.scatter(c_ver["year"], [y_map[r] for r in c_ver["rumpun"]], color=BLOC_COLOR[bloc], s=38, alpha=0.88, edgecolors=PALETTE["ink"], linewidths=0.5, label=bloc_short[bloc_cols.index(bloc)])
        if not c_htr.empty:
            ax2.scatter(c_htr["year"], [y_map[r] for r in c_htr["rumpun"]], facecolors="white", edgecolors=BLOC_COLOR[bloc], marker="D", s=40, linewidths=1.4)
    ax2.set_yticks(np.arange(len(RUMPUN_ORDER)))
    ax2.set_yticklabels([""] * len(RUMPUN_ORDER))
    ax2.set_xlim(1630, 1798)
    ax2.set_xlabel("Tahun Kalender (1635–1793)")
    ax2.set_title("B. Sebaran Kronologis (● Terverifikasi · ◇ HTR_UNCHECKED)", loc="left", fontweight="bold", fontsize=9.8)
    ax2.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower left", fontsize=7.6, frameon=True, facecolor=PALETTE["surface"])

    fig_m.text(0.01, 0.985, "Model 7 DH: Praktik Ekonomi-Politik Aparat VOC, EIC, & Perantara Asing (1635–1793)", fontsize=12.5, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.935, f"{len(df)} perkara terstruktur · VOC ({int((df['actor_bloc']=='VOC').sum())}) · EIC ({int((df['actor_bloc']=='EIC').sum())}) · Perantara Asing ({int((df['actor_bloc']=='FOREIGN_INTERMEDIARY').sum())}).", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.tight_layout(rect=[0.0, 0.02, 1.0, 0.90])
    save_fig_both(fig_m, "m7_colonial_foreign")

    summary = {
        "id": "m7",
        "title": "Aktor Kolonial & Asing (VOC · EIC · Perantara)",
        "timeline_html": "./assets/dh_models/m7_colonial_annotated_timeline.html",
        "sankey_html": "./assets/dh_models/m7_colonial_foreign_sankey.html",
        "matrix_html": "./assets/dh_models/m7_colonial_port_matrix.html",
        "svg_path": "./assets/dh_models/m7_colonial_foreign.svg",
        "total_cases": int(len(df)),
        "by_bloc": {k: int(v) for k, v in df["actor_bloc"].value_counts().items()},
        "by_rumpun": {k: int(v) for k, v in df["rumpun"].value_counts().items()},
        "by_response": {k: int(v) for k, v in df["resp_type"].value_counts().items()},
    }
    (OUT_WEB_DIR / "m7_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
