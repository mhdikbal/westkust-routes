#!/usr/bin/env python3
"""Model 1 DH: Silensi Arsip, Multi-Witness Capture-Recapture & Bias Pelaporan."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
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
    TAMBO_EXT_PATH,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

NON_VOC_WITNESS_PATH = ROOT / "data/research/non_voc_place_witnesses.csv"


def _witness_family(tier: str, corpus: str, locator: str) -> str:
    t = (tier or "").upper()
    c = (corpus or "").lower()
    loc = (locator or "").lower()
    if "tambo" in t or "tambo" in c:
        return "Tambo Lokal"
    if "bl_ior" in loc or "eic" in c or "british" in c or "bior" in loc:
        return "Inggris (EIC / BL IOR)"
    if "htr" in t or "gt_" in t or "transkripsi" in t or "na " in loc or "nl-hana" in loc:
        return "VOC Manuskrip (HTR/GT/NA)"
    return "VOC Cetak (DR/GM/CD)"


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()
    gv = json.loads(GRAPH_DATA_PATH.read_text(encoding="utf-8"))
    places = {p["place_id"]: p for p in gv["places"]}
    abs_map = (gv.get("network_metrics") or {}).get("absence_risk_by_place") or {}

    fam_by_place: dict[str, Counter] = defaultdict(Counter)
    non_voc_corpus_by_place: dict[str, Counter] = defaultdict(Counter)
    non_voc_sources_by_place: dict[str, list[str]] = defaultdict(list)
    loc_by_place: dict[str, set] = defaultdict(set)
    edges_by_place: Counter = Counter()

    for e in gv["edges"]:
        fam = _witness_family(e.get("epistemic_tier", ""), e.get("source_corpus", ""), e.get("source_locator", ""))
        loc = (e.get("source_locator") or "").strip()
        for pid in (e.get("place_ids") or []):
            if pid in places:
                fam_by_place[pid][fam] += 1
                edges_by_place[pid] += 1
                if loc:
                    loc_by_place[pid].add(loc)

    # Muat indeks saksi Non-VOC terverifikasi (7 korpus teks docs/ + IISH-ESTA)
    if NON_VOC_WITNESS_PATH.is_file():
        with NON_VOC_WITNESS_PATH.open(encoding="utf-8") as f:
            for wr in csv.DictReader(f):
                pid = (wr.get("place_id") or "").strip()
                wf = (wr.get("witness_family") or "").strip()
                sl = (wr.get("source_label") or "").strip()
                if pid not in places:
                    continue
                if "Inggris" in wf:
                    non_voc_corpus_by_place[pid]["eic"] += 1
                elif "Lokal" in wf:
                    non_voc_corpus_by_place[pid]["lokal"] += 1
                else:
                    non_voc_corpus_by_place[pid]["eropa_iish"] += 1
                if sl and sl not in non_voc_sources_by_place[pid]:
                    non_voc_sources_by_place[pid].append(sl)

    # Tambahkan hitungan baris Tambo Inderapura eksternal
    tambo_rows = 0
    if TAMBO_EXT_PATH.is_file():
        with TAMBO_EXT_PATH.open(encoding="utf-8") as f:
            tambo_rows = sum(1 for _ in csv.DictReader(f))

    # Chapman capture-recapture VOC vs Non-VOC (menggabungkan graf aktif + indeks Non-VOC docs/ & IISH-ESTA)
    voc_only, non_voc_only, both_seen = 0, 0, 0
    graph_non_voc_places = 0
    place_rows = []
    for pid, p in places.items():
        fc = fam_by_place[pid]
        nc = non_voc_corpus_by_place[pid]
        voc_n = fc["VOC Cetak (DR/GM/CD)"] + fc["VOC Manuskrip (HTR/GT/NA)"]
        eic_n = fc["Inggris (EIC / BL IOR)"] + nc["eic"]
        eropa_iish_n = nc["eropa_iish"]
        lokal_n = fc["Tambo Lokal"] + nc["lokal"]
        if (fc["Inggris (EIC / BL IOR)"] + fc["Tambo Lokal"]) > 0:
            graph_non_voc_places += 1
        non_voc_n = eic_n + eropa_iish_n + lokal_n
        if voc_n > 0 and non_voc_n > 0:
            both_seen += 1
        elif voc_n > 0:
            voc_only += 1
        elif non_voc_n > 0:
            non_voc_only += 1

        ar = abs_map.get(pid, {})
        place_rows.append({
            "place_id": pid,
            "label": p["canonical_label"],
            "zone": p["zone"],
            "total_edges": edges_by_place[pid],
            "unique_locators": len(loc_by_place[pid]),
            "voc_cetak": fc["VOC Cetak (DR/GM/CD)"],
            "voc_ms": fc["VOC Manuskrip (HTR/GT/NA)"],
            "eic": eic_n,
            "eropa_iish": eropa_iish_n,
            "tambo": lokal_n,
            "non_voc_sources": non_voc_sources_by_place[pid],
            "risk_level": ar.get("risk_level", "RENDAH"),
            "risk_reason": ar.get("reason", "Cakupan seimbang pada korpus aktif"),
        })

    n1 = voc_only + both_seen
    n2 = non_voc_only + both_seen
    m2 = both_seen
    chapman_N = ((n1 + 1) * (n2 + 1) / (m2 + 1)) - 1.0 if (n1 and n2) else float(len(places))

    # Top 14 wilayah untuk grafik komposisi saksi (pastikan PL-PAGARUYUNG & PL-JAMBI hadir)
    place_rows.sort(key=lambda r: (-r["total_edges"], r["label"]))
    top14_list = list(place_rows[:14])
    existing_pids = {r["place_id"] for r in top14_list}
    for must_pid in ("PL-PAGARUYUNG", "PL-JAMBI"):
        if must_pid not in existing_pids:
            match = next((r for r in place_rows if r["place_id"] == must_pid), None)
            if match:
                top14_list.pop()
                top14_list.append(match)
                existing_pids.add(must_pid)
    top14_list.sort(key=lambda r: (-r["total_edges"], r["label"]))
    top14 = top14_list[::-1]

    # Plotly Interaktif
    fig = make_subplots(
        rows=1, cols=2, column_widths=[0.6, 0.4], horizontal_spacing=0.1,
        subplot_titles=(
            "A. Komposisi Keluarga Saksi per Wilayah (14 Wilayah Terpadat)",
            "B. Bias Ketebalan Arsip: Sisi Aktif vs Lokator Unik",
        ),
    )

    fams = [
        ("voc_cetak", "VOC Cetak (DR/GM/CD)", PALETTE["blue"]),
        ("voc_ms", "VOC Manuskrip (HTR/GT/NA)", PALETTE["terracotta"]),
        ("eic", "Inggris (EIC / BL IOR / SFR)", PALETTE["ochre"]),
        ("eropa_iish", "Eropa Non-VOC & IISH–ESTA", PALETTE["plum"]),
        ("tambo", "Lokal / Melayu (Surat 1615 & Tambo)", PALETTE["sage"]),
    ]
    labels = [r["label"] for r in top14]
    for key, name, col in fams:
        fig.add_trace(
            go.Bar(
                y=labels,
                x=[r[key] for r in top14],
                orientation="h",
                name=name,
                marker_color=col,
                customdata=[
                    f"<b>{r['label']}</b><br>{name}: <b>{r[key]}</b> sisi<br>"
                    f"Total sisi: {r['total_edges']} · Lokator unik: {r['unique_locators']}<br>"
                    f"Risiko silensi: <b>{r['risk_level']}</b>"
                    for r in top14
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=1, col=1,
        )

    risk_colors = {"TINGGI": PALETTE["brick"], "SEDANG": PALETTE["ochre"], "RENDAH": PALETTE["sage"]}
    fig.add_trace(
        go.Scatter(
            x=[r["unique_locators"] for r in place_rows],
            y=[r["total_edges"] for r in place_rows],
            mode="markers",
            name=f"Wilayah ({len(places)} simpul)",
            marker=dict(
                size=9,
                color=[risk_colors.get(r["risk_level"], PALETTE["blue"]) for r in place_rows],
                line=dict(width=0.8, color=PALETTE["ink"]),
            ),
            customdata=[
                f"<b>{r['label']}</b> ({r['zone']})<br>"
                f"Lokator unik: <b>{r['unique_locators']}</b> · Sisi aktif: <b>{r['total_edges']}</b><br>"
                f"VOC Cetak: {r['voc_cetak']} · Manuskrip NA: {r['voc_ms']} · EIC: {r['eic']} · Eropa/IISH: {r['eropa_iish']} · Lokal: {r['tambo']}<br>"
                f"Risiko Silensi: <b>{r['risk_level']}</b>"
                for r in place_rows
            ],
            hovertemplate="%{customdata}<extra></extra>",
            showlegend=False,
        ),
        row=1, col=2,
    )

    fig.update_layout(
        barmode="stack",
        title=dict(
            text="<b>Model 1 DH: Peta Silensi Arsip & Bias Pelaporan Lintas Saksi</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>Chapman Capture–Recapture VOC ({n1} wil.) × Non-VOC ({n2} wil., irisan {m2}) → Estimasi N = {chapman_N:.1f} wilayah · Tambo eksternal = {tambo_rows} relasi</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.17, x=0.0, font=dict(size=10.5)),
        margin=dict(l=160, r=20, t=115, b=95),
        height=540,
    )
    fig.update_annotations(font_size=11.5)
    fig.update_xaxes(title_text="Jumlah Sisi Bukti", gridcolor=PALETTE["grid"], row=1, col=1)
    fig.update_yaxes(automargin=True, row=1, col=1)
    fig.update_xaxes(title_text="Jumlah Lokator Arsip Unik", gridcolor=PALETTE["grid"], row=1, col=2)
    fig.update_yaxes(title_text="Total Sisi", gridcolor=PALETTE["grid"], row=1, col=2)
    write_plotly_web(fig, "m1_archival_silence_interactive.html")

    # Matplotlib cetak 300 DPI
    fig_m, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 5.4), gridspec_kw={"width_ratios": [1.35, 1.0]})
    y = np.arange(len(top14))
    left = np.zeros(len(top14))
    for key, name, col in fams:
        vals = np.array([r[key] for r in top14])
        ax1.barh(y, vals, left=left, color=col, label=name, edgecolor=PALETTE["paper"], lw=0.6)
        left += vals
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.3, fontweight="bold")
    ax1.set_xlabel("Jumlah Sisi Bukti")
    ax1.set_title("A. Komposisi Saksi per Wilayah", loc="left", fontweight="bold")
    ax1.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor=PALETTE["surface"])

    ax2.scatter(
        [r["unique_locators"] for r in place_rows],
        [r["total_edges"] for r in place_rows],
        c=[risk_colors.get(r["risk_level"], PALETTE["blue"]) for r in place_rows],
        edgecolors=PALETTE["ink"], linewidths=0.6, s=42, alpha=0.88,
    )
    ann_rows = list(place_rows[:5])
    ann_pids = {r["place_id"] for r in ann_rows}
    for must_pid in ("PL-PAGARUYUNG", "PL-JAMBI"):
        if must_pid not in ann_pids:
            m_row = next((r for r in place_rows if r["place_id"] == must_pid), None)
            if m_row:
                ann_rows.append(m_row)
    for r in ann_rows:
        ax2.annotate(r["label"], (r["unique_locators"], r["total_edges"]), xytext=(4, 2), textcoords="offset points", fontsize=7.4)
    ax2.set_xlabel("Lokator Arsip Unik")
    ax2.set_ylabel("Total Sisi Aktif")
    ax2.set_title("B. Ketebalan Bundel vs Jejak Wilayah", loc="left", fontweight="bold")
    ax2.grid(True, linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig_m.text(0.01, 0.98, "Model 1 DH: Peta Silensi Arsip & Bias Pelaporan Lintas Saksi", fontsize=13, fontweight="bold", family="Georgia", va="top")
    fig_m.text(0.01, 0.93, f"Chapman Capture–Recapture (VOC={n1}, Non-VOC={n2}, irisan={m2}) · Wilayah tanpa saksi Non-VOC = {voc_only} (zona buta perspektif lokal/Inggris).", fontsize=8.8, color=PALETTE["muted"], va="top")
    fig_m.tight_layout(rect=[0.0, 0.02, 1.0, 0.90])
    save_fig_both(fig_m, "m1_archival_silence")

    monopoly_labels = [r["label"] for r in place_rows if (r["voc_cetak"] + r["voc_ms"]) > 0 and (r["eic"] + r["eropa_iish"] + r["tambo"]) == 0]
    summary = {
        "id": "m1",
        "title": "Model 1 · Silensi Arsip & Bias Pelaporan",
        "interactive_html": "./assets/dh_models/m1_archival_silence_interactive.html",
        "svg_path": "./assets/dh_models/m1_archival_silence.svg",
        "kpis": [
            {"label": "Wilayah Terekam VOC", "value": f"{n1} / {len(places)}"},
            {"label": "Wilayah dengan Saksi Non-VOC", "value": f"{n2} (irisan {m2})"},
            {"label": "Estimasi Chapman (N)", "value": f"{chapman_N:.1f} wilayah"},
            {"label": "Zona Monopoli Saksi VOC", "value": f"{voc_only} wilayah"},
        ],
        "dyad_spotlight": {
            "title": "Triangulasi Lintas-Korpus: Menutup Celah Monopoli Saksi VOC",
            "points": [
                f"Dengan menautkan indeks saksi Non-VOC (data/research/non_voc_place_witnesses.csv: EIC/BL IOR/SFR, William Marsden 1811, J.W. Vogel 1690, Surat Emas 1615, Tambo Inderapura, A.S. Bickmore 1868, dan IISH–ESTA), cakupan saksi Non-VOC meningkat dari {graph_non_voc_places} wilayah (hanya sisi graf awal) menjadi {n2} dari {len(places)} wilayah.",
                f"Zona monopoli murni saksi VOC kini terisolasi menjadi {voc_only} wilayah ({', '.join(monopoly_labels[:8])}{'...' if len(monopoly_labels) > 8 else ''}) yang memang belum terekam dalam 7 korpus Non-VOC lokal maupun dataset pembanding IISH–ESTA.",
                "Pemisahan 5 keluarga saksi juga menampilkan kontribusi korpus korupsi EIC (BL IOR SFR) dan jaringan pelayaran/harga budak IISH–DataverseNL sebagai penyeimbang narasi VOC.",
            ],
        },
        "caution": "Estimasi Chapman hanya menilai cakupan lintas-korpus VOC vs Non-VOC; wilayah dengan 1 keluarga saksi ditandai sebagai zona rawan pembungkaman arsip, bukan ketiadaan peristiwa.",
    }
    (OUT_WEB_DIR / "m1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
