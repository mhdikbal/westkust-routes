#!/usr/bin/env python3
"""Model 2 DH: Jejaring Berlapis (Multilayer) & Brokerage Darek-Pasisia-Kolonial."""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict, deque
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
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)


def _brandes_betweenness(adj: dict[str, set[str]], nodes: list[str]) -> dict[str, float]:
    cb = {v: 0.0 for v in nodes}
    for s in nodes:
        stack = []
        pred: dict[str, list[str]] = {w: [] for w in nodes}
        sigma = {w: 0.0 for w in nodes}
        sigma[s] = 1.0
        dist = {w: -1 for w in nodes}
        dist[s] = 0
        q: deque[str] = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj.get(v, ()):
                if dist[w] < 0:
                    q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = {w: 0.0 for w in nodes}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w] > 0:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]
    n = len(nodes)
    norm = 1.0 / ((n - 1) * (n - 2)) if n > 2 else 1.0
    return {k: v * norm for k, v in cb.items()}


def _short_label(s: str, max_len: int = 34) -> str:
    txt = " ".join((s or "").split())
    if len(txt) <= max_len:
        return txt
    cut = txt[: max_len - 1].rsplit(" ", 1)[0]
    if len(cut) < max_len // 2:
        cut = txt[: max_len - 1]
    return cut + "…"


def _classify_actor_bloc(node: dict) -> str:
    src = (node.get("source_corpus") or "").upper()
    role = (node.get("role_category") or "").upper()
    orig = (node.get("term_origin") or "").upper()
    lbl = (node.get("label") or "").lower()
    if "EIC" in src or "EIC" in role or "FOREIGN" in role or "MALFEASANCE_EIC" in src or "MALFEASANCE_FOREIGN" in src or "ingles" in lbl or "le même" in lbl:
        return "EIC & Perantara Asing"
    if "VOC" in orig or "ENCLOSURE_VOC_MISCONDUCT" in src or "MALFEASANCE_VOC" in src or "RAAD" in src or "commandeur" in lbl or "resident" in lbl or "fiscaal" in lbl or "opperhoofd" in lbl or "bergmeester" in lbl or "pits" in lbl or "groenewegen" in lbl:
        return "Aparat VOC"
    return "Aktor Lokal / Adat"


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()
    gv = json.loads(GRAPH_DATA_PATH.read_text(encoding="utf-8"))
    nodes = {n["key"]: n for n in gv["nodes"]}
    place_zone = {p["place_id"]: p["zone"] for p in gv["places"]}

    eras = [
        ("1600–1674", 1600, 1674),
        ("1675–1713", 1675, 1713),
        ("1714–1799", 1714, 1799),
    ]

    # Hitung betweenness pada graf penuh dan per era
    adj_all: dict[str, set[str]] = defaultdict(set)
    cross_zone_cnt: Counter = Counter()
    node_domains: dict[str, set[str]] = defaultdict(set)
    female_nodes = 0
    for k, n in nodes.items():
        if n.get("gender_status") == "female" or "parampoan" in (n.get("label") or "").lower() or "djamilan" in (n.get("label") or "").lower():
            female_nodes += 1

    for e in gv["edges"]:
        s, t = e["source"], e["target"]
        if s in nodes and t in nodes:
            adj_all[s].add(t)
            if not e.get("directed", True):
                adj_all[t].add(s)
            dom = e.get("domain") or "UMUM"
            node_domains[s].add(dom)
            node_domains[t].add(dom)
            zs = {place_zone.get(pid) for pid in (e.get("place_ids") or []) if pid in place_zone}
            if len(zs) > 1:
                cross_zone_cnt[s] += 1
                cross_zone_cnt[t] += 1

    cb_all = _brandes_betweenness(adj_all, list(nodes.keys()))
    top_brokers = sorted(
        [(k, cb_all[k], len(node_domains[k]), cross_zone_cnt[k]) for k in nodes if nodes[k].get("kind") == "ACTOR"],
        key=lambda x: (-x[1], -x[3]),
    )[:12]

    # Temporal brokerage per jendela era (menutup celah agregat statis 1600-1799)
    era_top_brokers: list[str] = []
    for lbl, lo, hi in eras:
        adj_e: dict[str, set[str]] = defaultdict(set)
        active_e: set[str] = set()
        for e in gv["edges"]:
            ys = e.get("year_start")
            if not isinstance(ys, int) or not (lo <= ys <= hi):
                continue
            s, t = e["source"], e["target"]
            if s in nodes and t in nodes:
                adj_e[s].add(t)
                if not e.get("directed", True):
                    adj_e[t].add(s)
                active_e.add(s)
                active_e.add(t)
        cb_e = _brandes_betweenness(adj_e, list(active_e)) if active_e else {}
        cand_e = sorted(
            [(k, cb_e.get(k, 0.0)) for k in active_e if nodes[k].get("kind") == "ACTOR"],
            key=lambda x: -x[1],
        )
        top_names = ", ".join(f"{_short_label(nodes[k]['label'], 28)} ({val*100:.1f})" for k, val in cand_e[:2]) if cand_e else "—"
        era_top_brokers.append(f"{lbl}: {top_names}")

    bloc_counts = Counter(_classify_actor_bloc(n) for n in nodes.values() if n.get("kind") == "ACTOR")

    # Pergeseran kepadatan antar-domain per era
    era_domain_counts: dict[str, Counter] = {lbl: Counter() for lbl, _, _ in eras}
    for e in gv["edges"]:
        ys = e.get("year_start")
        if not isinstance(ys, int):
            continue
        for lbl, lo, hi in eras:
            if lo <= ys <= hi:
                era_domain_counts[lbl][e.get("domain") or "LAINNYA"] += 1
                break

    domains = ["PAINAN_PASISIA", "PAGARUYUNG_RANTAU", "ENCLOSURE_SALIDO", "PANGLIMA_REGEN", "G6_BASELINE"]
    dom_labels = {
        "PAINAN_PASISIA": "Pasisia & Kontrak",
        "PAGARUYUNG_RANTAU": "Pagaruyung & Rantau",
        "ENCLOSURE_SALIDO": "Enclosure Salido",
        "PANGLIMA_REGEN": "Panglima → Regen",
        "G6_BASELINE": "Dasar G6",
    }
    dom_colors = {
        "PAINAN_PASISIA": PALETTE["blue"],
        "PAGARUYUNG_RANTAU": PALETTE["terracotta"],
        "ENCLOSURE_SALIDO": PALETTE["ochre"],
        "PANGLIMA_REGEN": PALETTE["plum"],
        "G6_BASELINE": PALETTE["sage"],
    }

    # Plotly Interaktif
    fig = make_subplots(
        rows=1, cols=2, column_widths=[0.58, 0.42], horizontal_spacing=0.12,
        subplot_titles=(
            "A. 12 Aktor Perantara Tertinggi (Directed Betweenness & Lapisan)",
            "B. Pergeseran Aktivitas Antar-Lapisan Domain (3 Era)",
        ),
    )

    rev_b = top_brokers[::-1]
    b_labels = [_short_label(nodes[k]["label"], 34) for k, _, _, _ in rev_b]
    b_vals = [val * 100.0 for _, val, _, _ in rev_b]
    b_layers = [lay for _, _, lay, _ in rev_b]
    b_blocs = [_classify_actor_bloc(nodes[k]) for k, _, _, _ in rev_b]
    bloc_colors = {
        "Aktor Lokal / Adat": PALETTE["terracotta"],
        "Aparat VOC": PALETTE["blue"],
        "EIC & Perantara Asing": PALETTE["ochre"],
    }
    b_cols = [bloc_colors.get(bl, PALETTE["slate"]) for bl in b_blocs]

    fig.add_trace(
        go.Bar(
            y=b_labels, x=b_vals, orientation="h", marker_color=b_cols, showlegend=False,
            customdata=[
                f"<b>{nodes[k]['label']}</b><br>"
                f"Blok Aktor: <b>{bl}</b><br>"
                f"Skor Perantara (Betweenness): <b>{val * 100:.2f}</b><br>"
                f"Menjembatani <b>{lay}</b> lapisan domain · <b>{cz}</b> sisi lintas-zona<br>"
                f"Domain: {', '.join(sorted(node_domains[k]))}"
                for (k, val, lay, cz), bl in zip(rev_b, b_blocs)
            ],
            hovertemplate="%{customdata}<extra></extra>",
        ),
        row=1, col=1,
    )

    era_names = [e[0] for e in eras]
    for dom in domains:
        fig.add_trace(
            go.Bar(
                x=era_names,
                y=[era_domain_counts[en].get(dom, 0) for en in era_names],
                name=dom_labels[dom],
                marker_color=dom_colors[dom],
                customdata=[
                    f"<b>Era {en} · {dom_labels[dom]}</b><br>Jumlah sisi aktif: <b>{era_domain_counts[en].get(dom, 0)}</b>"
                    for en in era_names
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=1, col=2,
        )

    multi_layer_actors = sum(1 for k, n in nodes.items() if n.get("kind") == "ACTOR" and len(node_domains[k]) >= 2)
    fig.update_layout(
        barmode="stack",
        title=dict(
            text="<b>Model 2 DH: Jejaring Berlapis &amp; Temporal Brokerage (Lokal vs VOC vs EIC/Asing)</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>Terakota = Lokal/Adat ({bloc_counts['Aktor Lokal / Adat']}) · Biru = Aparat VOC ({bloc_counts['Aparat VOC']}) · Kuning = EIC/Asing ({bloc_counts['EIC & Perantara Asing']}) · ≥2 Lapisan = {multi_layer_actors}</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.17, x=0.0, font=dict(size=10.5)),
        margin=dict(l=200, r=20, t=115, b=95),
        height=540,
    )
    fig.update_annotations(font_size=11.5)
    fig.update_xaxes(title_text="Skor Perantara Terarah (×100)", gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(automargin=True, row=1, col=1)
    fig.update_yaxes(title_text="Jumlah Sisi Bertahun", gridcolor=PALETTE["grid"], row=1, col=2)
    write_plotly_web(fig, "m2_multilayer_brokerage_interactive.html")

    # Matplotlib cetak 300 DPI
    fig_m, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 5.4), gridspec_kw={"width_ratios": [1.3, 1.0]})
    y = np.arange(len(rev_b))
    ax1.barh(y, b_vals, color=b_cols, edgecolor=PALETTE["paper"])
    ax1.set_yticks(y)
    ax1.set_yticklabels(b_labels, fontsize=8.2, fontweight="bold")
    ax1.set_xlabel("Skor Perantara Terarah (×100)")
    ax1.set_title("A. 12 Aktor Perantara (Terakota=Lokal · Biru=VOC · Kuning=Asing)", loc="left", fontweight="bold")
    ax1.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    bottom = np.zeros(len(era_names))
    x = np.arange(len(era_names))
    for dom in domains:
        vals = np.array([era_domain_counts[en].get(dom, 0) for en in era_names])
        ax2.bar(x, vals, bottom=bottom, color=dom_colors[dom], label=dom_labels[dom], edgecolor=PALETTE["paper"])
        bottom += vals
    ax2.set_xticks(x)
    ax2.set_xticklabels(era_names, fontweight="bold")
    ax2.set_ylabel("Sisi Bertahun")
    ax2.set_title("B. Lapisan Domain Lintas 3 Era", loc="left", fontweight="bold")
    ax2.grid(axis="y", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(fontsize=7.6, frameon=True, facecolor=PALETTE["surface"])

    fig_m.text(0.01, 0.98, "Model 2 DH: Jejaring Berlapis & Penjaga Gerbang (Brokerage)", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.93, f"Menghitung sentralitas terarah pada {len(nodes)} simpul tanpa menggabungkan gelar serupa lintas pelabuhan.", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.tight_layout(rect=[0.0, 0.02, 1.0, 0.90])
    save_fig_both(fig_m, "m2_multilayer_brokerage")

    # Hitung dyad Indrapura <-> Pagaruyung secara langsung dari graph_v2_data.json
    ind_edges = [e for e in gv["edges"] if "PL-INDRAPURA" in (e.get("place_ids") or [])]
    pag_edges = [e for e in gv["edges"] if "PL-PAGARUYUNG" in (e.get("place_ids") or [])]
    direct_ind_pag = [e for e in gv["edges"] if "PL-INDRAPURA" in (e.get("place_ids") or []) and "PL-PAGARUYUNG" in (e.get("place_ids") or [])]
    ind_nodes = {e["source"] for e in ind_edges} | {e["target"] for e in ind_edges}
    pag_nodes = {e["source"] for e in pag_edges} | {e["target"] for e in pag_edges}
    shared_ind_pag = sorted((ind_nodes & pag_nodes) - {"PL-INDRAPURA", "PL-PAGARUYUNG"})
    shared_labels = [nodes[sk]["label"] for sk in shared_ind_pag if sk in nodes]

    top_broker_lbl = "—"
    if top_brokers:
        raw_top = nodes[top_brokers[0][0]]["label"]
        top_broker_lbl = "Siery Nara (Salido 1669–1670)" if "Sierinara" in raw_top else raw_top[:32]

    summary = {
        "id": "m2",
        "title": "Model 2 · Jejaring Berlapis & Brokerage",
        "interactive_html": "./assets/dh_models/m2_multilayer_brokerage_interactive.html",
        "svg_path": "./assets/dh_models/m2_multilayer_brokerage.svg",
        "kpis": [
            {"label": "Simpul / Sisi Aktif", "value": f"{len(nodes)} / {len(gv['edges'])}"},
            {"label": "Komposisi Blok (Lokal/VOC/Asing)", "value": f"{bloc_counts['Aktor Lokal / Adat']} / {bloc_counts['Aparat VOC']} / {bloc_counts['EIC & Perantara Asing']}"},
            {"label": "Broker Teratas", "value": top_broker_lbl},
            {"label": "Dyad Indrapura ↔ Pagaruyung", "value": f"{len(direct_ind_pag)} sisi · {len(shared_ind_pag)} simpul bersama"},
        ],
        "dyad_spotlight": {
            "title": "Uji Relasi Indrapura ↔ Pagaruyung (Adat, Kekerabatan, atau Ketaklukan?)",
            "direct_edges_count": len(direct_ind_pag),
            "shared_nodes_count": len(shared_ind_pag),
            "shared_node_labels": shared_labels,
            "points": [
                "1667 (DR 1666–1667:14688–14690): surat-surat awal menyebut relasi kekerabatan 'soon en soons sonen' melalui tokoh bersama (Agha Metcha, Sulthan Monghametsa, Radja Suleman).",
                "Tambo Inderapura (2023, hlm. 139 & 233): menolak status 'sapiah balahan' dan menyatakan Inderapura setara / satu sumber dengan Pagaruyung (tidak bertakluk), meski bagian lain naskah tetap memakai sumpah daulat Pagaruyung.",
                "1687–1705 (NA 8492_0194 & 8498_0114): Indrapura bernegosiasi otonom dengan Inggris/VOC; ketika muncul seruan perang atas nama Pagaruyung (Nov 1705) yang menyapa 'mijn vader', Sultan Indrapura justru menyerahkannya ke sersan VOC.",
                "1713 (NA 8504_0166–0167): Kaisar Achmetchia menunjuk Sulthan Pasisir Barat [Indrapura] sebagai 'tjaedjoe / kindskind' (cucu)—menunjukkan hubungan kekerabatan-diplomatik yang lentur, bukan komando administratif tunggal.",
                f"Temporal Brokerage per Era — { ' | '.join(era_top_brokers) }.",
                f"Perbandingan Blok Aktor (Non-Tempat): {bloc_counts['Aktor Lokal / Adat']} Aktor Lokal/Adat vs {bloc_counts['Aparat VOC']} Aparat VOC vs {bloc_counts['EIC & Perantara Asing']} EIC/Perantara Asing (menjawab ketimpangan analisis dengan memasukkan perkara korupsi/morshandel pejabat kolonial).",
            ],
        },
        "caution": "Skor perantara (betweenness) mengukur posisi struktural di dalam arsip tercatat—gelar adat yang sama di dua pelabuhan (mis. Sri Nara lintas periode) tetap dipisah oleh pagar anti-konflasi.",
    }
    (OUT_WEB_DIR / "m2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
