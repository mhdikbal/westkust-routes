#!/usr/bin/env python3
"""Model 5 DH: Dinamika Sistem Calculative Enclosure (Tambang Salido 1682-1738)."""
from __future__ import annotations

import json
import re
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
    ENCLOSURE_PATH,
    OUT_WEB_DIR,
    PALETTE,
    ROOT,
    configure_matplotlib,
    ensure_dirs,
    hex_to_rgba,
    save_fig_both,
    write_plotly_web,
)

IISH_COMP_PATH = ROOT / "data/research/enclosure_salido/salido_iish_dataverse_comparative.json"


def _parse_gulden(raw: str) -> float | None:
    if not raw:
        return None
    m = re.search(r"f\.?\s*([0-9]+)", raw.replace(",", ""))
    if m:
        return float(m.group(1))
    return None


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()
    ed = json.loads(ENCLOSURE_PATH.read_text(encoding="utf-8"))
    econ = ed.get("mine_economics") or []

    # Seri fiskal Westkust / Tambang dari enclosure_data.json
    fiscal_rows = []
    for r in econ:
        rev = _parse_gulden(r.get("revenue_raw", ""))
        cost = _parse_gulden(r.get("cost_raw", ""))
        if rev is not None or cost is not None:
            fiscal_rows.append({
                "year": r.get("year_fiscal", "?"),
                "scope": r.get("scope", ""),
                "rev": rev or 0.0,
                "cost": cost or 0.0,
                "rev_raw": r.get("revenue_raw", ""),
                "cost_raw": r.get("cost_raw", ""),
                "net_raw": r.get("net_raw", ""),
            })
    fiscal_rows.sort(key=lambda x: x["year"])

    # Arus Demografis-Akuntansi (berdasarkan catatan primer terverifikasi di enclosure_data.json & linimasa)
    sankey_nodes = [
        "Kedatangan & Stok Tambang (1681–1682: 214→244)",  # 0
        "Pelayaran Madagaskar Binnewijsend (1732: 190)",     # 1
        "Tenaga Kerja Tambang Salido & Cingkuk",            # 2
        "17 Budak Rote Tebus Tunai (1690)",                 # 3
        "Deportasi ke Batavia Fase I (1695: 92)",           # 4
        "36 Kematian & 20 Visum Forensik (1737)",           # 5
        "Likuidasi Akhir Salido (1738: 239)",               # 6
        "Afschrijving & Lastpost f 40.635 / Defisit f 171.441",  # 7
    ]
    sankey_colors = [
        PALETTE["blue"], PALETTE["terracotta"], PALETTE["ink"],
        PALETTE["sage"], PALETTE["ochre"], PALETTE["brick"], PALETTE["slate"], PALETTE["plum"],
    ]
    links = [
        (0, 2, 244, "244 orang dicatat saat serah-terima Boven/Beneden Pagger (1682, NA 7964_0055)."),
        (1, 2, 154, "190 dimuat di Madagaskar → 160 Padang → 154 Cingkuk → 151 penyintas (NA 11257 × 8526_0638)."),
        (1, 5, 36, "Mortalitas pelayaran Binnewijsend (36 tidak selamat hingga Cingkuk)."),
        (2, 3, 17, "11 dewasa + 6 anak budak Rote menebus kemerdekaan tunai (50 & 40 rx, NA 8494_0183–0184)."),
        (2, 4, 92, "92 budak tersehat (nilai f 6.520:10:10) dikapalkan ke Batavia per Eenhoorn (1695, NA 8366_0014)."),
        (2, 5, 36, "20 akta visum dokter bedah melegalkan afschrijving 36 kematian budak (1737, NA 8536)."),
        (2, 6, 239, "Likuidasi resmi 1738: 67 ke Padang (40 terpilih) + 172 ke Batavia (NA 8536_0230)."),
        (5, 7, 72, "Kematian & penyusutan tenaga kerja masuk ke penghapusan aset (afschrijving)."),
        (6, 7, 239, "Pembubaran tambang dipicu defisit kumulatif f 171.441 (1733) & lastpost f 40.635 (1738)."),
    ]

    spacy_s3_path = ROOT / "data/research/dh_models/spacy_stage3_dh_signals.json"
    south_sweep_path = ROOT / "data/research/southern_corridor_htr_sweep.json"
    rq3_audit_path = ROOT / "data/research/rq3_pagaruyung_indrapura_audit.json"
    spacy_s3 = json.loads(spacy_s3_path.read_text(encoding="utf-8")) if spacy_s3_path.is_file() else {}
    south_sweep = json.loads(south_sweep_path.read_text(encoding="utf-8")) if south_sweep_path.is_file() else {}
    rq3_audit = json.loads(rq3_audit_path.read_text(encoding="utf-8")) if rq3_audit_path.is_file() else {}

    genre_map = south_sweep.get("genre_counts_by_place", {})
    panel_c_order = [
        ("AIR_HAJI", "Air Haji (Frontier Post Adjerhadja)"),
        ("TAPAN_INDRAPURA", "Tapan–Indrapura–Manjuto"),
        ("KAMBANG", "Kambang (Non-Boegis)"),
        ("BATANG_KAPAS", "Batang Kapas"),
        ("BANDA_SAPULUAH", "Banda Sapuluah"),
        ("BAYANG_TARUSAN", "Bayang–Tarusan–Lumpo"),
        ("LAKITAN", "Lakitan"),
        ("PELANGAI", "Pelangai"),
        ("AMPING_PARAK", "Amping Parak"),
        ("SURANTIAH", "Surantiah"),
    ]
    c_labels = [lbl for key, lbl in panel_c_order if key in genre_map]
    c_pol = [genre_map[key].get("POLITICAL_DIPLOMATIC_NARRATIVE", 0) for key, _ in panel_c_order if key in genre_map]
    c_gar = [genre_map[key].get("GARRISON_ACCOUNTING_LEDGER", 0) for key, _ in panel_c_order if key in genre_map]

    # Plotly 3-Panel Interaktif: Sankey (Panel A) + Seri Fiskal (Panel B) + Enklave vs Hinterland (Panel C)
    fig = make_subplots(
        rows=3,
        cols=1,
        row_heights=[0.40, 0.28, 0.32],
        vertical_spacing=0.12,
        specs=[[{"type": "sankey"}], [{"type": "xy"}], [{"type": "xy"}]],
        subplot_titles=(
            "A. Alur Demografis–Akuntansi Calculative Enclosure (1681–1738)",
            "B. Penerimaan vs. Beban Fiskal Tambang & Westkust (Ribuan Gulden)",
            "C. Arsitektur Enklave VOC vs. Hinterland Otonom (118 ZIP HTR · HTR_UNCHECKED)",
        ),
    )
    fig.add_trace(
        go.Sankey(
            arrangement="snap",
            node=dict(
                pad=16, thickness=18,
                line=dict(color=PALETTE["ink"], width=0.6),
                label=sankey_nodes, color=sankey_colors,
                hovertemplate="%{label}<br>Total arus: %{value}<extra></extra>",
            ),
            link=dict(
                source=[l[0] for l in links],
                target=[l[1] for l in links],
                value=[l[2] for l in links],
                color=[hex_to_rgba(sankey_colors[l[0]], 0.35) for l in links],
                customdata=[f"<b>{sankey_nodes[l[0]]} → {sankey_nodes[l[1]]}</b><br>Jumlah: <b>{l[2]}</b><br>{l[3]}" for l in links],
                hovertemplate="%{customdata}<extra></extra>",
            ),
        ),
        row=1, col=1,
    )
    if fiscal_rows:
        yrs = [r["year"] for r in fiscal_rows]
        fig.add_trace(
            go.Bar(
                x=yrs,
                y=[r["rev"] / 1000.0 for r in fiscal_rows],
                name="Penerimaan (ribuan gulden)",
                marker_color=PALETTE["blue"],
                customdata=[
                    f"<b>{r['year']}</b> ({r['scope']})<br>Penerimaan: <b>{r['rev_raw'] or '-'}</b><br>Netto: {r['net_raw'] or '-'}"
                    for r in fiscal_rows
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )
        fig.add_trace(
            go.Bar(
                x=yrs,
                y=[r["cost"] / 1000.0 for r in fiscal_rows],
                name="Beban / Lasten (ribuan gulden)",
                marker_color=PALETTE["terracotta"],
                customdata=[
                    f"<b>{r['year']}</b> ({r['scope']})<br>Beban: <b>{r['cost_raw'] or '-'}</b><br>Netto: {r['net_raw'] or '-'}"
                    for r in fiscal_rows
                ],
                hovertemplate="%{customdata}<extra></extra>",
            ),
            row=2, col=1,
        )
    if c_labels:
        fig.add_trace(
            go.Bar(
                y=c_labels[::-1],
                x=c_pol[::-1],
                orientation="h",
                name="Folio Politik / Diplomasi (HTR_UNCHECKED)",
                marker_color=PALETTE["sage"],
                hovertemplate="<b>%{y}</b><br>Folio Politik/Diplomasi: %{x}<extra></extra>",
            ),
            row=3, col=1,
        )
        fig.add_trace(
            go.Bar(
                y=c_labels[::-1],
                x=c_gar[::-1],
                orientation="h",
                name="Folio Garnisun / Lasten (Enklave VOC)",
                marker_color=PALETTE["ochre"],
                hovertemplate="<b>%{y}</b><br>Folio Garnisun/Lasten: %{x}<extra></extra>",
            ),
            row=3, col=1,
        )
    fig.update_layout(
        barmode="group",
        title=dict(
            text="<b>Model 5 DH: Calculative Enclosure, Neraca Fiskal, &amp; Arsitektur Enklave vs. Hinterland</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Menghubungkan penyusutan tenaga kerja tambang Salido hingga garis pos perbatasan Air Haji–Indrapura</span>",
            x=0.02, y=0.985, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        legend=dict(orientation="h", yanchor="top", y=-0.06, x=0.0, font=dict(size=10)),
        margin=dict(l=180, r=20, t=105, b=95),
        height=1060,
    )
    fig.add_annotation(
        x=0.0, y=-0.105, xref="paper", yref="paper", showarrow=False,
        text=f"Sumber: enclosure_data.json ({len(ed.get('assets_consumptie', []))} aset, {len(ed.get('care_named_individuals', []))} individu) & sapuan 118 ZIP HTR selatan (HTR_UNCHECKED).",
        font=dict(size=10, color=PALETTE["muted"]),
    )
    fig.update_yaxes(title_text="Ribuan Gulden (f.)", gridcolor=PALETTE["grid"], row=2, col=1)
    fig.update_xaxes(tickangle=-25, row=2, col=1)
    fig.update_xaxes(title_text="Jumlah Folio HTR", gridcolor=PALETTE["grid"], row=3, col=1)
    write_plotly_web(fig, "m5_calculative_enclosure_interactive.html")

    # Matplotlib cetak 300 DPI: 2-Panel (Seri Fiskal + Enklave vs Hinterland Koridor Selatan)
    fig_m, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 8.6), gridspec_kw={"height_ratios": [1.0, 1.15]})
    if fiscal_rows:
        yrs = [r["year"] for r in fiscal_rows]
        revs = [r["rev"] / 1000.0 for r in fiscal_rows]
        costs = [r["cost"] / 1000.0 for r in fiscal_rows]
        x = np.arange(len(yrs))
        w = 0.36
        ax1.bar(x - w / 2, revs, width=w, color=PALETTE["blue"], label="Penerimaan (ribuan gulden)")
        ax1.bar(x + w / 2, costs, width=w, color=PALETTE["terracotta"], label="Beban / Lasten (ribuan gulden)")
        ax1.set_xticks(x)
        ax1.set_xticklabels(yrs, rotation=35, ha="right", fontsize=8)
    ax1.set_ylabel("Ribuan Gulden (f.)")
    ax1.set_title("A. Penerimaan vs. Beban Fiskal Tambang Salido & Westkust (enclosure_data.json)", loc="left", fontweight="bold")
    ax1.grid(axis="y", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor=PALETTE["surface"], fontsize=8)

    if c_labels:
        y_pos = np.arange(len(c_labels))
        h = 0.36
        ax2.barh(y_pos + h / 2, c_pol[::-1], height=h, color=PALETTE["sage"], label="Politik / Diplomasi (HTR_UNCHECKED)")
        ax2.barh(y_pos - h / 2, c_gar[::-1], height=h, color=PALETTE["ochre"], label="Garnisun / Lasten (Enklave VOC)")
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(c_labels[::-1], fontsize=8.5)
    ax2.set_xlabel("Jumlah Folio HTR (118 ZIP Sumatra)")
    ax2.set_title("B. Arsitektur Enklave VOC vs. Ruang Belakang Koridor Selatan–Indrapura", loc="left", fontweight="bold")
    ax2.grid(axis="x", linestyle="--", lw=0.6, color=PALETTE["grid"])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(frameon=True, facecolor=PALETTE["surface"], fontsize=8, loc="lower right")
    fig_m.tight_layout()
    save_fig_both(fig_m, "m5_calculative_enclosure")

    iish_data = json.loads(IISH_COMP_PATH.read_text(encoding="utf-8")) if IISH_COMP_PATH.is_file() else {}
    n_iish_prices = len(iish_data.get("slave_price_rows") or [])
    n_iish_bgb = len(iish_data.get("bgb_westkust_rows") or [])

    n_spacy_comm = spacy_s3.get("model5_commodity_fiscal_signals", {}).get("total_extractions", 0)
    n_south_folios = south_sweep.get("total_matched_folios", 0)
    south_hits = south_sweep.get("hits_by_place", {})
    rq3_counts = rq3_audit.get("counts", {})

    summary = {
        "id": "m5",
        "title": "Model 5 · Dinamika Calculative Enclosure",
        "interactive_html": "./assets/dh_models/m5_calculative_enclosure_interactive.html",
        "svg_path": "./assets/dh_models/m5_calculative_enclosure.svg",
        "kpis": [
            {"label": "Seri Fiskal Tercatat", "value": f"{len(fiscal_rows)} tahun buku"},
            {"label": "Pembanding IISH–ESTA", "value": f"{n_iish_prices} harga · {n_iish_bgb} BGB"},
            {"label": "Vonis Raad van Justitie", "value": f"{len(ed.get('raad_justitie', []))} perkara"},
            {"label": "Likuidasi Tambang (1738)", "value": "67 Padang + 172 Batavia"},
        ],
        "dyad_spotlight": {
            "title": "Skema Pengadaan Budak Nias, Korupsi Aparat, & Pembanding IISH–ESTA",
            "points": [
                "Rantai Nias–Padang–Salido: pada 1675 VOC memberi lisensi resmi kepada 3 warga Tionghoa Padang berdagang budak ke Nias (GM IV L495–497); pada 1687–1688 pegawai VOC Baros Peperman diseret ke pengadilan karena mark-up 31 budak Nias tak layak seharga 49 rsd/orang (patokan 45 rsd, GM V L10742–10756); dan pada Jan–Mei 1693 Vaandrig Joannes Sas meneken serangkaian kontrak politik-dagang di Air Bangis, Baros, dan Nias (GM V L27568–27569).",
                "Temuan HTR (HTR_UNCHECKED / PENDING_MANUAL_ADJUDICATION): NA 7647_0413 mencatat pengiriman Pantjallang Padang membawa kargo barang dagangan untuk ditukar langsung (trocqueren) dengan budak Nias; sementara ekstraktor Tahap B Oost-Indische Testamenten (51 ZIP, 53.370 hlm.) mengekstrak 576 halaman terhubung Sumatra, 31 klausul manumisi, dan 42 individu Sumatra merdeka maupun terperbudak (termasuk NA 6849 & 6855: April, Fortuijn, Delima ca. 13 thn) yang berstatus PENDING_MANUAL_ADJUDICATION.",
                f"Pembanding DataverseNL / IISH–ESTA (salido_iish_dataverse_comparative.json): memuat {n_iish_prices} baris seri harga budak & {n_iish_bgb} baris BGB Westkust sebagai tolok ukur eksternal atas biaya konsumsi dan penyusutan tubuh pekerja tambang.",
                "Jalur Hulu–Hilir Salido ↔ Sungai Pagu (17 Jun–13 Sep 1681, docs/delima_1681_sungai_pagu_extract.md [LOCAL_TRANSLATION_PARTIALLY_ANCHORED_DR1681_P425]): ekspedisi Thomas de Lima merekam 120 saham tambang milik Gubernur Sri Narra Salido di Sungai Pagu yang dijual ke VOC (P047), sengketa hak pendapatan Salido (P037–P038, P092), kondisi tambang emas yang rusak, serta boikot kuli & intrik lintas-politi (Parempan, Bunga Pasang, Bayang, Indrapura).",
                "Enklave Kolonial vs. Ruang Belakang Otonom (Hinterland): Salido–Pulau Cingkuk–Painan berfungsi sebagai enklave tambang-fiskal VOC, namun ruang belakangnya (Sungai Pagu, XIII Koto, Sapuluah Buah Bandar, Air Haji, Indrapura) mempertahankan daya tawar dan resistensi—tampak pada krisis Panglima Zilida (30 Mar 1705, NA 8498_0357, HTR_UNCHECKED) ketika pemerasan atas sepupu Radja Carbouw, Batang Kapas, dan Sapuluah Buah Bandar memicu serbuan rakyat Sungai Pagu + XIII Koto ke Salido, serta pada perlawanan kolektif lintas-suku Ulakan–Pakandangan (1751, NA 8553_0447–0453, HTR_UNCHECKED).",
                f"Lapisan Ekstraksi Kuantitatif spaCy (SPACY_CANDIDATE_PENDING_REVIEW): {n_spacy_comm} ekstraksi kuantitas komoditas/fiskal (thailen goud, realen, rds, lasten zout, pack peper, mineraal) dan sapuan koridor selatan (Air Haji–Banda Sapuluah: {n_south_folios} folio terindeks; {south_hits}) dicatat sebagai kandidat pra-verifikasi IIIF, terpisah tegas dari KORPUS_CETAK/HTR_CHECKED.",
            ],
        },
        "spacy_enclave_signals": {
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
            "spacy_commodity_extractions": n_spacy_comm,
            "southern_corridor_matched_folios": n_south_folios,
            "southern_corridor_hits_by_place": south_hits,
            "genre_counts_by_place": genre_map,
            "rq3_pagaruyung_indrapura_counts": rq3_counts,
        },
        "caution": "Angka pada Sankey menggabungkan catatan pelayaran/inventaris berlainan tahun sebagai alur struktural fase I–II—bukan stok populasi tunggal pada satu hari yang sama.",
    }
    (OUT_WEB_DIR / "m5_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
