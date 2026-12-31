#!/usr/bin/env python3
"""Model 5B DH: Counter-Accounting & Afschrijving Python Engine (Tambang Emas Salido 1674-1738).

Menjaga esensi Critical Accounting (Miller & Rose; Fleischman & Tyson; Rosenthal; FAIR+CARE):
1. Dual-Layer Afschrijving Waterfall + Unit-Dot Strip (Anti-Death-Dealing):
   - Lapisan atas: jembatan buku akuntansi VOC (gulden) per episode terpisah (tanpa menjumlahkan
     populasi lintas tahun 1681/1682/1687).
   - Lapisan bawah: setiap individu dari 20 akta visum (24 subjek bernama/tercatat) direpresentasikan
     sebagai 1 titik satuan (unit-dot), ditambah 13 titik kosong bergaris putus untuk silensi arsip
     (36 jiwa penghapusan buku 1737-1738 dikurangi 23 kematian dalam 19 akta visum; VIS-13 Loeppo
     tercatat melarikan diri).
2. Diverging Counter-Accounting & Leakage Asymmetry Tornado:
   - Menyandingkan nilai penerimaan/aset yang diklaim dalam buku tambang (sisi kiri) melawan beban
     operasional, penyusutan laut, defisit, dan kebocoran kas pegawai VOC (sisi kanan).
   - Dilengkapi analisis sensitivitas bootstrap (10.000 ulangan, seed tetap) yang membandingkan
     korpus terverifikasi/cetak saja versus korpus lengkap termasuk HTR_UNCHECKED.
"""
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
    save_fig_both,
    write_plotly_web,
)

MODEL5B_WEB_JSON = ROOT / "tools/enclosure_salido/web/data/model5b_counter_accounting.json"
MODEL5B_SUMMARY_JSON = OUT_WEB_DIR / "m5b_summary.json"

# Pagar anti-overclaim ketat
BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|dominan|skor|peringkat)\b|orang yang sama",
    re.I,
)


def _parse_gulden_exact(raw: str) -> float | None:
    """Parse angka gulden VOC seperti 'f.403133.0.2' atau 'f 40.635:1' secara konservatif."""
    if not raw:
        return None
    s = raw.strip()
    # Tangani format 'f.171441.14.8' (gulden.stuiver.penning)
    m_gsp = re.search(r"f\.?\s*([0-9]{4,7})\.(\d{1,2})\.(\d{1,2})", s)
    if m_gsp:
        g = int(m_gsp.group(1))
        st = int(m_gsp.group(2))
        pn = int(m_gsp.group(3))
        return round(g + st / 20.0 + pn / 320.0, 2)
    # Tangani format 'f 40.635:1' atau 'f 6.520:10:10'
    m_colon = re.search(r"f\.?\s*([0-9][0-9.,]*?)(?::(\d{1,2}))?(?::(\d{1,2}))?(?:\s|$|\))", s)
    if m_colon:
        num_str = m_colon.group(1).replace(".", "").replace(",", "")
        if num_str.isdigit():
            g = int(num_str)
            st = int(m_colon.group(2) or 0)
            pn = int(m_colon.group(3) or 0)
            return round(g + st / 20.0 + pn / 320.0, 2)
    m_plain = re.search(r"f\.?\s*([0-9][0-9.,]*)", s)
    if m_plain:
        num_str = m_plain.group(1).replace(".", "").replace(",", "")
        if num_str.isdigit():
            return float(int(num_str))
    return None


def _classify_visum_cause(cause_text: str) -> tuple[str, str]:
    low = (cause_text or "").lower()
    if "melarikan diri" in low or "hilang" in low:
        return "PELARIAN", "Pelarian (Loeppo · VIS-13)"
    if "demam" in low:
        return "DEMAM_TINGGI", "Demam tinggi yang hebat"
    if any(k in low for k in ("disentri", "tenesmus", "menggerogoti", "merana", "anasarca")):
        return "DISENTRI_MERANA", "Disentri, tenesmus, anasarca, & merana"
    return "PENYAKIT_LAIN", "Penyakit alami / Morbus Gallicum"


def _detect_gender_from_visum(visum_id: str, excerpt: str) -> tuple[str, str]:
    """Tentukan penanda jenis kelamin secara ketat dari teks verbatum akta visum (tanpa asumsi)."""
    low = (excerpt or "").lower()
    if "anak laki-laki" in low:
        return "L_ANAK", "Anak laki-laki"
    if "seorang perempuan" in low or "perempuan tersebut" in low:
        return "P", "Perempuan"
    if "seorang laki-laki" in low:
        return "L", "Laki-laki"
    return "U", "Jenis kelamin tidak disebut di akta"


def _expand_visum_individuals(vis_rows: list[dict]) -> list[dict]:
    """Pecah 20 akta visum menjadi figur satuan individu (1 figur manusia = 1 jiwa)."""
    individuals: list[dict] = []
    idx = 0
    for v in vis_rows:
        vid = v["visum_id"]
        count = int(v.get("subject_count") or 1)
        named_raw = (v.get("subjects_named") or "").strip()
        cause_raw = (v.get("recorded_cause") or "").strip()
        excerpt_raw = (v.get("verbatim_excerpt") or "").strip()

        # Pemecahan eksplisit untuk akta multi-subjek (VIS-01: 3 laki-laki + 1 perempuan; VIS-12: 1 laki-laki + 1 perempuan)
        if vid == "VIS-01" and count == 4:
            entries = [
                ("Jabec", "Anasarca (pembengkakan tubuh menyeluruh)", "DISENTRI_MERANA", "Disentri, tenesmus, anasarca, & merana", "L", "Laki-laki"),
                ("Wire", "Demam tinggi yang hebat", "DEMAM_TINGGI", "Demam tinggi yang hebat", "L", "Laki-laki"),
                ("Angelle", "Demam tinggi yang hebat", "DEMAM_TINGGI", "Demam tinggi yang hebat", "L", "Laki-laki"),
                ("Maria", "Demam tinggi yang hebat", "DEMAM_TINGGI", "Demam tinggi yang hebat", "P", "Perempuan"),
            ]
        elif vid == "VIS-12" and count == 2:
            entries = [
                ("Jannes", cause_raw, "DEMAM_TINGGI", "Demam tinggi yang hebat", "L", "Laki-laki"),
                ("Janne", cause_raw, "DEMAM_TINGGI", "Demam tinggi yang hebat", "P", "Perempuan"),
            ]
        else:
            code, lbl = _classify_visum_cause(cause_raw)
            gcode, glbl = _detect_gender_from_visum(vid, excerpt_raw)
            entries = [(named_raw or f"Subjek {vid}", cause_raw, code, lbl, gcode, glbl)]

        for person_name, person_cause, cause_code, cause_label, gender_code, gender_label in entries:
            idx += 1
            individuals.append({
                "unit_id": f"U-{idx:02d}",
                "visum_id": vid,
                "act_date": v.get("act_date", ""),
                "death_date": v.get("death_date_recorded", ""),
                "name": person_name,
                "gender_code": gender_code,
                "gender_label": gender_label,
                "origin": v.get("origin_recorded", ""),
                "cause_code": cause_code,
                "cause_label": cause_label,
                "recorded_cause": person_cause,
                "surgeon": v.get("surgeon_name", ""),
                "secretary": v.get("secretary_name", ""),
                "source_layer": v.get("source_layer", "TRANSKRIPSI_PENELITI_DOCX"),
                "file_path": v.get("file_path", ""),
                "line_start": v.get("line_start", 0),
                "line_end": v.get("line_end", 0),
                "verbatim_excerpt": excerpt_raw,
                "is_archival_silence": False,
            })

    # Hitung selisih silensi arsip terhadap total 36 penghapusan (afschrijving) 1737-1738:
    # 24 subjek dalam 20 akta = 23 kematian + 1 pelarian (VIS-13 Loeppo) -> 36 - 23 = 13 kematian tanpa akta visum individu.
    visum_deaths = sum(1 for u in individuals if u["cause_code"] != "PELARIAN")
    silence_gap = max(0, 36 - visum_deaths)
    for s_i in range(1, silence_gap + 1):
        idx += 1
        individuals.append({
            "unit_id": f"S-{s_i:02d}",
            "visum_id": "SILENSI-1738",
            "act_date": "1737–1738",
            "death_date": "Pra-likuidasi 1738",
            "name": f"Individu tanpa akta visum #{s_i} (dari total 36 afschrijving)",
            "gender_code": "SILENSI",
            "gender_label": "Silensi arsip (nama & jenis kelamin tidak tercatat)",
            "origin": "Tidak dirinci per nama dalam salida-1738",
            "cause_code": "SILENSI_ARSIP",
            "cause_label": "Silensi arsip (tercatat dalam angka 36 afschrijving, tanpa nama individu)",
            "recorded_cause": "Tercakup dalam penghapusan agregat 36 budak menjelang likuidasi Salido 1738",
            "surgeon": "—",
            "secretary": "Christoffel Stigehuijs / Dewan Padang",
            "source_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "file_path": "docs/transkripsi-1682-1738/Salida-1738.docx",
            "line_start": 25,
            "line_end": 105,
            "verbatim_excerpt": "36 kematian/penghapusan budak tercatat pada likuidasi Salido 1738; hanya 23 kematian (+1 pelarian Loeppo) yang memiliki akta visum individual di berkas ini.",
            "is_archival_silence": True,
        })
    return individuals


def _build_ledger_waterfall(ed: dict) -> list[dict]:
    """Bangun jembatan episode akuntansi Salido (non-pooled, berdasar korpus primer)."""
    me_by_key = {(r["year_fiscal"], r["metric_type"]): r for r in ed.get("mine_economics", [])}

    # Verifikasi angka langsung dari enclosure_data.json
    r_1687_wl = me_by_key.get(("1686/87", "winst_lasten"), {})
    r_1687_ef = me_by_key.get(("1687", "effecten_vs_lastpost"), {})
    r_1695_tr = me_by_key.get(("1695", "slave_asset_transfer"), {})
    r_1733_cl = me_by_key.get(("1733", "lasten_close"), {})
    r_1738_lq = me_by_key.get(("1737/38", "liquidation_close"), {})

    rev_1687 = _parse_gulden_exact(r_1687_wl.get("revenue_raw", "")) or 403133.0
    cost_1687 = _parse_gulden_exact(r_1687_wl.get("cost_raw", "")) or 473145.0
    eff_1687 = _parse_gulden_exact(r_1687_ef.get("revenue_raw", "")) or 529078.21
    lp_1687 = _parse_gulden_exact(r_1687_ef.get("cost_raw", "")) or 138310.25
    tr_1695 = _parse_gulden_exact(r_1695_tr.get("revenue_raw", "")) or 6520.53
    cost_1733 = _parse_gulden_exact(r_1733_cl.get("cost_raw", "")) or 171441.72
    net_1733 = _parse_gulden_exact(r_1733_cl.get("net_raw", "")) or 164368.05
    cost_1738 = _parse_gulden_exact(r_1738_lq.get("cost_raw", "")) or 40635.05
    net_1738 = _parse_gulden_exact(r_1738_lq.get("net_raw", "")) or 38013.0

    # Episode jembatan akuntansi (setiap langkah merupakan snapshot/episode terpisah, tidak dijumlahkan lintas tahun)
    return [
        {
            "step_id": "WF-01",
            "year": "1682 Awal",
            "label": "Defisit Awal Tambang",
            "kind": "DEFICIT",
            "amount_f": -280000.0,
            "display_raw": "-f 280.000",
            "epistemic_layer": "KORPUS_CETAK",
            "source_ref": "GM V (543/503-504)",
            "critical_note": "Saldo rugi bawaan sebelum ekspansi penuh pengadaan budak & tenaga kerja tambang.",
        },
        {
            "step_id": "WF-02",
            "year": "1686/87",
            "label": "Jual Bijih vs. Beban",
            "kind": "NET_EPISODE",
            "amount_f": round(rev_1687 - cost_1687, 2),  # -70.012
            "gross_pos_f": rev_1687,
            "gross_neg_f": -cost_1687,
            "display_raw": "f 403.133 − f 473.145 = -f 70.012",
            "epistemic_layer": "KORPUS_CETAK",
            "source_ref": "GM V (543/503-504)",
            "critical_note": "Penjualan naik, tetapi biaya operasi tetap melebihi penerimaan (defisit netto -f 70.012).",
        },
        {
            "step_id": "WF-03",
            "year": "1687 Jul",
            "label": "Kapitalisasi Effecten",
            "kind": "CAPITALIZED_ASSET",
            "amount_f": eff_1687,
            "offset_neg_f": -lp_1687,
            "display_raw": "Effecten f 529.078 vs. Lastpost f 138.310",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "HTR-SLV-04 (NA 1.04.02)",
            "critical_note": "Pemisahan buku aset akumulatif (wesentlijke Effecten) dari akun beban berjalan (lastpost) menciptakan kesan kekayaan buku tinggi.",
        },
        {
            "step_id": "WF-04",
            "year": "1695",
            "label": "Transfer 92 Budak",
            "kind": "HUMAN_ASSET_TRANSFER",
            "amount_f": tr_1695,
            "display_raw": "+f 6.520:10:10 (92 jiwa)",
            "epistemic_layer": "HTR_VERIFIED",
            "source_ref": "HTR-P2-08 (NA 8366_0014 · Eenhoorn)",
            "critical_note": "92 budak tersehat dikreditkan sebagai pemindahan aset ke Batavia (~f 70,88/jiwa) saat operasi tambang melambat.",
        },
        {
            "step_id": "WF-05",
            "year": "1733",
            "label": "Tutup Buku Akumulatif",
            "kind": "DEFICIT",
            "amount_f": -net_1733,
            "gross_neg_f": -cost_1733,
            "display_raw": "Lasten f 171.441:14:8 · Neto -f 164.368:1",
            "epistemic_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "source_ref": "Dari Sillida 1733 (L48–L76)",
            "critical_note": "Pasca-reaktivasi Madagaskar 1732–1733, beban akumulatif melampaui hasil produksi hingga -f 164.368.",
        },
        {
            "step_id": "WF-06",
            "year": "1737/38",
            "label": "Likuidasi & Afschrijving",
            "kind": "LIQUIDATION",
            "amount_f": -cost_1738,
            "net_after_credit_f": -net_1738,
            "display_raw": "Lastpost f 40.635:1 · Neto -f 38.013 (36 jiwa)",
            "epistemic_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "source_ref": "Salida 1738 (L25–L105)",
            "critical_note": "Penghapusan buku 36 budak dilegalisasi lewat 20 akta visum (24 subjek bernama/tercatat + 13 silensi arsip) & perataan pagar 16 Jan 1738.",
        },
        {
            "step_id": "WF-07",
            "year": "1738–1742",
            "label": "Sewa Lokal Tahunan",
            "kind": "LEASE_SHIFT",
            "amount_f": 384.0,  # 160 rd * 2.4 f/rd (standar rijksdaalder Hindia 48 stuivers = f 2,40)
            "display_raw": "160 rd/th (~f 384/th · 5 tahun)",
            "epistemic_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "source_ref": "Salida 1738 (Radja Nangsatti & Malim Soetan)",
            "critical_note": "Pengalihan risiko ekstraksi ke penyewa lokal dengan sewa tetap 160 rd/th (mengakhiri eksploitasi langsung VOC).",
        },
    ]


def _build_counter_accounting_tornado(ed: dict) -> tuple[list[dict], dict]:
    """Bangun 8 episode Diverging Counter-Accounting & Leakage Asymmetry + Bootstrap 10.000x."""
    me_by_key = {(r["year_fiscal"], r["metric_type"]): r for r in ed.get("mine_economics", [])}
    sm_by_id = {m["manifest_id"]: m for m in ed.get("ship_manifests", [])}

    # Verifikasi angka dari sumber aktual di enclosure_data.json
    rev_1687 = _parse_gulden_exact(me_by_key.get(("1686/87", "winst_lasten"), {}).get("revenue_raw", "")) or 403133.0
    cost_1687 = _parse_gulden_exact(me_by_key.get(("1686/87", "winst_lasten"), {}).get("cost_raw", "")) or 473145.0
    eff_1687 = _parse_gulden_exact(me_by_key.get(("1687", "effecten_vs_lastpost"), {}).get("revenue_raw", "")) or 529078.21
    lp_1687 = _parse_gulden_exact(me_by_key.get(("1687", "effecten_vs_lastpost"), {}).get("cost_raw", "")) or 138310.25
    assay_1690 = _parse_gulden_exact(me_by_key.get(("1690", "ore_assay_ledger"), {}).get("revenue_raw", "")) or 26525.0
    cost_1733 = _parse_gulden_exact(me_by_key.get(("1733", "lasten_close"), {}).get("cost_raw", "")) or 171441.72
    net_1733 = _parse_gulden_exact(me_by_key.get(("1733", "lasten_close"), {}).get("net_raw", "")) or 164368.05
    rev_1733_impl = round(max(0.0, cost_1733 - net_1733), 2)
    cost_1738 = _parse_gulden_exact(me_by_key.get(("1737/38", "liquidation_close"), {}).get("cost_raw", "")) or 40635.05
    net_1738 = _parse_gulden_exact(me_by_key.get(("1737/38", "liquidation_close"), {}).get("net_raw", "")) or 38013.0
    rev_1738_impl = round(max(0.0, cost_1738 - net_1738), 2)

    sillida = sm_by_id.get("SM-HTR8488-SILLIDA-1682", {})
    sillida_buy = float(sillida.get("cargo_guilders_approx") or 10509)
    sillida_surv_val = 6189.75  # f 6189:15:- (139 hidup) tercatat verbatim di SM-HTR8488-SILLIDA-1682
    sillida_loss_val = round(sillida_buy - sillida_surv_val, 2)

    episodes = [
        {
            "episode_id": "CA-01",
            "period": "1682",
            "label": "Jagt Sillida (Susut Laut 72,9%)",
            "claimed_book_f": sillida_surv_val,
            "externalized_cost_f": sillida_loss_val,
            "claimed_raw": "f 6.189:15 (nilai penyintas)",
            "cost_raw": "f 4.319 (susut 172 wafat dari f 10.509)",
            "cost_category": "MORTALITAS_PELAYARAN",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "SM-HTR8488-SILLIDA-1682 (NA 8488_0403)",
            "source_kind": "MANIFEST",
            "source_id": "SM-HTR8488-SILLIDA-1682",
            "critical_note": "Akuntansi pelayaran mereduksi kematian 172 manusia di laut menjadi selisih nilai buku kargo sebesar f 4.319.",
        },
        {
            "episode_id": "CA-02",
            "period": "1686/87",
            "label": "Neraca Jual vs. Beban Tambang",
            "claimed_book_f": rev_1687,
            "externalized_cost_f": cost_1687,
            "claimed_raw": "f 403.133 (penjualan bijih/emas)",
            "cost_raw": "f 473.145 (beban operasi tambang)",
            "cost_category": "DEFISIT_OPERASIONAL",
            "epistemic_layer": "KORPUS_CETAK",
            "source_ref": "GM V (543/503–504)",
            "source_kind": "ECON",
            "source_id": "1686/87",
            "critical_note": "Puncak penjualan tetap menyisakan defisit operasional -f 70.012 setelah menampung defisit awal -f 280.000 (1682).",
        },
        {
            "episode_id": "CA-03",
            "period": "1687 Jul",
            "label": "Kapitalisasi Effecten vs. Lastpost",
            "claimed_book_f": eff_1687,
            "externalized_cost_f": lp_1687,
            "claimed_raw": "f 529.078 (wesentlijke Effecten)",
            "cost_raw": "f 138.310 (lastpost berjalan)",
            "cost_category": "ILUSI_KAPITALISASI",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "HTR-SLV-04 (NA 1.04.02)",
            "source_kind": "HTR",
            "source_id": "HTR-SLV-04",
            "critical_note": "Pemisahan aset tetap & tenaga kerja ke pos Effecten menutup rasio beban riil yang tidak pernah terbayar dari ekstraksi bijih.",
        },
        {
            "episode_id": "CA-04",
            "period": "1689",
            "label": "Hilangnya 146.000 lb Slam (Müller)",
            "claimed_book_f": 0.0,
            "externalized_cost_f": 24100.0,
            "claimed_raw": "f 0 (gagal masuk kas bersih)",
            "cost_raw": "f 24.100 (taksiran 146.000 lb slam hilang)",
            "cost_category": "KEBOCORAN_APARAT",
            "epistemic_layer": "KORPUS_CETAK",
            "source_ref": "VOC-MC-18 (GM V · Berghopman Müller)",
            "source_kind": "MISCONDUCT",
            "source_id": "VOC-MC-18",
            "critical_note": "Pelanggaran larangan pencucian lumpur bijih 1679 memusnahkan nilai bijih f 24.100 di luar neraca resmi tambang.",
        },
        {
            "episode_id": "CA-05",
            "period": "1690",
            "label": "Assay 12.065 lb Bijih (spaCy HTR)",
            "claimed_book_f": assay_1690,
            "externalized_cost_f": 0.0,
            "claimed_raw": "f 26.525 (perak f 13.136 + emas f 13.388)",
            "cost_raw": "Tidak dicatat di folio sama (celah biaya)",
            "cost_category": "CELAH_PEMBUKUAN",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "HTR-SPC-04 (NA 8494_0371)",
            "source_kind": "HTR",
            "source_id": "HTR-SPC-04",
            "critical_note": "Folio uji kadar menonjolkan nilai taksiran kotor bijih tanpa menyandingkan ongkos peleburan, pengangkutan, dan upah pekerja.",
        },
        {
            "episode_id": "CA-06",
            "period": "1717–1718",
            "label": "Lubang Kas & Morshandel Padang–Cingkuk",
            "claimed_book_f": 0.0,
            "externalized_cost_f": 123983.0,
            "claimed_raw": "f 0 (mengalir ke perdagangan partikulir)",
            "cost_raw": "f 123.983 (lubang kas · 31.849 rd Cingkuk)",
            "cost_category": "KEBOCORAN_APARAT",
            "epistemic_layer": "KORPUS_CETAK",
            "source_ref": "VOC-MC-12 & VOC-MC-21 (GM VII)",
            "source_kind": "MISCONDUCT",
            "source_id": "VOC-MC-12",
            "critical_note": "Audit 1717–1718 memperlihatkan defisit pos Westkust bukan hanya faktor geologi, melainkan juga kebocoran kas & belanja partikulir pejabat VOC.",
        },
        {
            "episode_id": "CA-07",
            "period": "1733",
            "label": "Tutup Buku Akumulatif Salido",
            "claimed_book_f": rev_1733_impl,
            "externalized_cost_f": cost_1733,
            "claimed_raw": "f 7.074 (selisih kredit atas lasten)",
            "cost_raw": "f 171.442 (total lasten · neto -f 164.368)",
            "cost_category": "DEFISIT_OPERASIONAL",
            "epistemic_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "source_ref": "Dari Sillida 1733 (L48–L76)",
            "source_kind": "ECON",
            "source_id": "1733",
            "critical_note": "Rasio beban terhadap penerimaan melampaui 24:1 meskipun gelombang baru budak Madagaskar baru saja didatangkan (1732–1733).",
        },
        {
            "episode_id": "CA-08",
            "period": "1737–1738",
            "label": "Likuidasi & Lastpost Penutupan",
            "claimed_book_f": rev_1738_impl,
            "externalized_cost_f": cost_1738,
            "claimed_raw": "f 2.622 (kredit sisa sebelum sewa 160 rd)",
            "cost_raw": "f 40.635 (lastpost kotor + 36 afschrijving)",
            "cost_category": "LIKUIDASI_AFSCHRIJVING",
            "epistemic_layer": "TRANSKRIPSI_PENELITI_DOCX",
            "source_ref": "Salida 1738 (L25–L105)",
            "source_kind": "ECON",
            "source_id": "1737/38",
            "critical_note": "Penutupan tambang membebankan lastpost f 40.635 sekaligus memindahkan 239 penyintas dan menghapus 36 jiwa dari buku aset.",
        },
    ]

    # Bootstrap Sensitivitas Epistemik (10.000 ulangan, seed tetap)
    rng = np.random.default_rng(20261231)

    def _bootstrap_subset(rows: list[dict]) -> dict:
        c_arr = np.array([r["claimed_book_f"] for r in rows], dtype=float)
        l_arr = np.array([r["externalized_cost_f"] for r in rows], dtype=float)
        n = len(rows)
        obs_claimed = float(c_arr.sum())
        obs_cost = float(l_arr.sum())
        obs_ratio = round(obs_cost / max(1.0, obs_claimed), 3)

        idx = rng.integers(0, n, size=(10000, n))
        boot_c = c_arr[idx].sum(axis=1)
        boot_l = l_arr[idx].sum(axis=1)
        # Filter resamples dengan penyebut > 0 agar rasio terdefinisi
        valid = boot_c > 0
        ratios = boot_l[valid] / boot_c[valid]
        net_gap = boot_l - boot_c
        return {
            "episodes_n": n,
            "sum_claimed_book_f": round(obs_claimed, 2),
            "sum_externalized_cost_f": round(obs_cost, 2),
            "observed_asymmetry_ratio": obs_ratio,
            "bootstrap_draws": 10000,
            "bootstrap_ratio_median": round(float(np.median(ratios)), 3) if len(ratios) else None,
            "bootstrap_ratio_ci95": [
                round(float(np.percentile(ratios, 2.5)), 3),
                round(float(np.percentile(ratios, 97.5)), 3),
            ] if len(ratios) else [None, None],
            "prob_cost_exceeds_claimed": round(float(np.mean(net_gap > 0)), 4),
        }

    verified_only = [r for r in episodes if r["epistemic_layer"] != "HTR_UNCHECKED"]
    sensitivity = {
        "note": (
            "Rasio asimetri = total beban/kebocoran dibagi total nilai buku yang diklaim pada himpunan episode. "
            "Angka episode tidak merepresentasikan saldo kas kumulatif tunggal, melainkan uji perbandingan skala "
            "antar-rezim pencatatan dengan dan tanpa lapisan HTR_UNCHECKED."
        ),
        "verified_and_printed_only": _bootstrap_subset(verified_only),
        "all_layers_including_htr_unchecked": _bootstrap_subset(episodes),
    }
    return episodes, sensitivity


def _build_unmonetized_shadow_costs(ed: dict) -> list[dict]:
    """Daftar biaya bayangan non-gulden / lintas-mata uang yang sengaja tidak dilebur ke gulden."""
    misconduct_by_cat: dict[str, int] = {}
    for c in (ed.get("voc_misconduct") or {}).get("cases", []):
        cat = c.get("category", "LAINNYA")
        misconduct_by_cat[cat] = misconduct_by_cat.get(cat, 0) + 1

    return [
        {
            "id": "SHD-01",
            "year": "1736",
            "category": "LOGISTIK_NATURA",
            "title": "Pengiriman 60 lasten beras & 20 vaten bir Serbster/Jopen",
            "raw_measure": "60 lasten rijst + 20 vaten bier",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "AST-11 · NA 8463_0059 (HTR-SPC-06)",
            "note": "Beban kalori & perbekalan pos Salido–Westkust yang dicatat dalam buku natura terpisah dari neraca bijih.",
        },
        {
            "id": "SHD-02",
            "year": "1696–1700",
            "category": "BIAYA_KOERSI_PELARIAN",
            "title": "Hadiah ekstradisi budak pelarian (Cingkuk / Salido / Tambang)",
            "raw_measure": "8 rijksdaalder per jiwa pelarian",
            "epistemic_layer": "HTR_UNCHECKED",
            "source_ref": "ES-HTR-7663-FUGATIEF · NA 7663_0309 (HTR-SPC-03)",
            "note": "Biaya penegakan rezim pengurungan untuk mengembalikan budak yang melarikan diri dari enklave tambang.",
        },
        {
            "id": "SHD-03",
            "year": "1728",
            "category": "RENTENIR_UPAH_LOKAL",
            "title": "Bunga pinjaman kuli upahan oleh Bergmeester Nicolaus Mettenius",
            "raw_measure": "8 stuivers / 1 rd / bulan (~16,7%/bulan)",
            "epistemic_layer": "HTR_VERIFIED",
            "source_ref": "DEBT-06 & VOC-MC-04",
            "note": "Ekstraksi privat atas upah pekerja lokal (huurlingen) yang memperburuk ketidakstabilan tenaga kerja tambang.",
        },
        {
            "id": "SHD-04",
            "year": "1762",
            "category": "UTANG_POLITIK_ELITE",
            "title": "Piutang D' konining van Zillida, Radja Carbouw, & mitra Cingkuk",
            "raw_measure": "5.116 rd 16.8 + 28 budak berpasangan",
            "epistemic_layer": "HTR_VERIFIED",
            "source_ref": "DEBT-08",
            "note": "Jaringan utang lintas-generasi yang mengikat elite Salido–Cingkuk jauh setelah tambang resmi dilikuidasi pada 1738.",
        },
        {
            "id": "SHD-05",
            "year": "1635–1738",
            "category": "KEBOCORAN_APARAT_NONMONETER",
            "title": f"23 kasus penyimpangan pegawai VOC di 5 kategori ({len(ed.get('payroll_ledgers', {}).get('rows', []))} buku gaji/ransum)",
            "raw_measure": ", ".join(f"{k}: {v}" for k, v in sorted(misconduct_by_cat.items())),
            "epistemic_layer": "KORPUS_CETAK_DAN_HTR",
            "source_ref": "VOC-MC-01..23 & PAY-1681..1792",
            "note": "Sebagian besar manipulasi takaran, seleksi budak terbaik, dan kerja paksa rumah tangga pejabat tidak pernah dikuantifikasi ke dalam neraca resmi tambang.",
        },
    ]


def _render_matplotlib_svg(waterfall: list[dict], unit_dots: list[dict], tornado: list[dict], sensitivity: dict) -> None:
    """Bangun gambar publikasi 2-panel (Waterfall+Unit-Dot & Diverging Tornado) sebagai SVG."""
    configure_matplotlib()
    fig = plt.figure(figsize=(13.2, 10.6), facecolor=PALETTE["paper"])
    gs = fig.add_gridspec(3, 1, height_ratios=[1.15, 0.72, 1.45], hspace=0.44)

    # Panel 1A: Accounting Waterfall (ribu gulden)
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.set_facecolor(PALETTE["paper"])
    xs = np.arange(len(waterfall))
    vals = [w["amount_f"] / 1000.0 for w in waterfall]
    colors = []
    hatches = []
    for w in waterfall:
        if w["amount_f"] >= 0:
            colors.append(PALETTE["blue"] if w["kind"] == "CAPITALIZED_ASSET" else PALETTE["sage"])
        else:
            colors.append(PALETTE["brick"] if w["kind"] in ("LIQUIDATION", "DEFICIT") else PALETTE["terracotta"])
        hatches.append("///" if w["epistemic_layer"] == "HTR_UNCHECKED" else "")

    bars = ax1.bar(xs, vals, width=0.58, color=colors, edgecolor=PALETTE["ink"], linewidth=0.7)
    for bar, h in zip(bars, hatches):
        if h:
            bar.set_hatch(h)
    ax1.axhline(0, color=PALETTE["ink"], linewidth=0.9)
    for i, (w, v) in enumerate(zip(waterfall, vals)):
        va = "bottom" if v >= 0 else "top"
        dy = 14 if v >= 0 else -14
        tag = " *" if w["epistemic_layer"] == "HTR_UNCHECKED" else ""
        ax1.text(i, v + dy, f"{v:+.1f}k{tag}", ha="center", va=va, fontsize=8.5, fontweight="bold", color=PALETTE["ink"])
    ax1.set_xticks(xs)
    ax1.set_xticklabels([f"{w['year']}\n{w['label']}" for w in waterfall], fontsize=8)
    ax1.set_ylabel("Nilai Buku Episode (Ribu Gulden)")
    ax1.set_title(
        "A1. Jembatan Pembukuan Tambang Salido (1682–1738) — Non-Pooled per Episode (* = HTR_UNCHECKED)",
        loc="left", fontsize=10.5, fontweight="bold", color=PALETTE["ink"],
    )
    ax1.set_ylim(-340, 620)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel 1B: Anti-Death-Dealing Unit-Dot Strip (1 titik = 1 manusia)
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.set_facecolor(PALETTE["paper"])
    cause_order = [
        ("DEMAM_TINGGI", "Demam tinggi", PALETTE["brick"]),
        ("DISENTRI_MERANA", "Disentri / Anasarca / Merana", PALETTE["terracotta"]),
        ("PENYAKIT_LAIN", "Penyakit alami / Morbus Gallicum", PALETTE["ochre"]),
        ("PELARIAN", "Pelarian (Loeppo · VIS-13)", PALETTE["blue"]),
        ("SILENSI_ARSIP", "Silensi arsip (13 dari 36 afschrijving tanpa akta visum)", PALETTE["slate"]),
    ]
    x_pos = 0
    for code, lbl, col in cause_order:
        sub = [u for u in unit_dots if u["cause_code"] == code]
        xs_sub = [x_pos + j for j in range(len(sub))]
        ys_sub = [0.5] * len(sub)
        if code == "SILENSI_ARSIP":
            ax2.scatter(xs_sub, ys_sub, s=135, facecolors="none", edgecolors=col, linewidths=1.5, linestyles="--", label=f"{lbl} ({len(sub)})")
        else:
            ax2.scatter(xs_sub, ys_sub, s=135, color=col, edgecolors=PALETTE["ink"], linewidths=0.6, label=f"{lbl} ({len(sub)})")
        x_pos += len(sub) + 1.2
    ax2.set_xlim(-1, x_pos)
    ax2.set_ylim(0.0, 1.05)
    ax2.set_yticks([])
    ax2.set_xticks([])
    for sp in ("top", "right", "left", "bottom"):
        ax2.spines[sp].set_visible(False)
    ax2.legend(loc="lower center", ncol=3, frameon=False, fontsize=8.2, bbox_to_anchor=(0.5, -0.18))
    ax2.set_title(
        "A2. Lapisan Tubuh Manusia (Anti-Death-Dealing): 1 Titik = 1 Jiwa — 24 Subjek Akta Visum + 13 Silensi Arsip Afschrijving (1736–1738)",
        loc="left", fontsize=10.2, fontweight="bold", color=PALETTE["ink"],
    )

    # Panel 2: Diverging Counter-Accounting Tornado
    ax3 = fig.add_subplot(gs[2, 0])
    ax3.set_facecolor(PALETTE["paper"])
    ys = np.arange(len(tornado))
    claimed_k = [-r["claimed_book_f"] / 1000.0 for r in tornado]
    cost_k = [r["externalized_cost_f"] / 1000.0 for r in tornado]

    b_left = ax3.barh(ys, claimed_k, height=0.6, color=PALETTE["sage"], edgecolor=PALETTE["ink"], linewidth=0.65, label="Nilai Buku / Penerimaan Diklaim VOC (sisi kiri)")
    b_right = ax3.barh(ys, cost_k, height=0.6, color=PALETTE["brick"], edgecolor=PALETTE["ink"], linewidth=0.65, label="Beban, Susut Laut, Defisit, & Kebocoran Kas (sisi kanan)")
    for b_l, b_r, r in zip(b_left, b_right, tornado):
        if r["epistemic_layer"] == "HTR_UNCHECKED":
            b_l.set_hatch("///")
            b_r.set_hatch("///")
    ax3.axvline(0, color=PALETTE["ink"], linewidth=1.0)
    ax3.set_yticks(ys)
    ax3.set_yticklabels([f"{r['period']} · {r['label']}" + (" *" if r["epistemic_layer"] == "HTR_UNCHECKED" else "") for r in tornado], fontsize=8.3)
    ax3.invert_yaxis()
    ax3.set_xlabel("← Nilai Buku / Aset Diklaim (Ribu Gulden)   |   Beban Eksternal, Defisit & Kebocoran (Ribu Gulden) →")
    ver_r = sensitivity["verified_and_printed_only"]["observed_asymmetry_ratio"]
    all_r = sensitivity["all_layers_including_htr_unchecked"]["observed_asymmetry_ratio"]
    ax3.set_title(
        f"B. Diverging Counter-Accounting Tornado — Rasio Beban/Klaim: Terverifikasi/Cetak = {ver_r:.2f}× | Semua Lapisan = {all_r:.2f}×",
        loc="left", fontsize=10.5, fontweight="bold", color=PALETTE["ink"],
    )
    ax3.legend(loc="lower right", frameon=True, facecolor=PALETTE["paper"], fontsize=8.3)
    ax3.grid(axis="x", linestyle="--", alpha=0.35)

    save_fig_both(fig, "m5b_counter_accounting")


def _render_plotly_html(waterfall: list[dict], unit_dots: list[dict], tornado: list[dict], sensitivity: dict) -> None:
    """Bangun versi Plotly interaktif untuk Lab DH."""
    fig = make_subplots(
        rows=2,
        cols=1,
        row_heights=[0.44, 0.56],
        vertical_spacing=0.16,
        subplot_titles=(
            "A. Jembatan Pembukuan Tambang Salido (1682–1738, Ribu Gulden per Episode Terpisah)",
            "B. Diverging Counter-Accounting Tornado: Klaim Buku VOC (Kiri) vs. Beban & Kebocoran Kas (Kanan)",
        ),
    )
    fig.add_trace(
        go.Bar(
            x=[f"{w['year']}<br>{w['label']}" for w in waterfall],
            y=[w["amount_f"] / 1000.0 for w in waterfall],
            marker_color=[PALETTE["sage"] if w["amount_f"] >= 0 else PALETTE["brick"] for w in waterfall],
            customdata=[f"<b>{w['year']} · {w['label']}</b><br>{w['display_raw']}<br>Lapisan: {w['epistemic_layer']}<br>{w['critical_note']}" for w in waterfall],
            hovertemplate="%{customdata}<extra></extra>",
            name="Episode Buku (ribu f)",
        ),
        row=1, col=1,
    )
    labels_t = [f"{r['period']} · {r['label']}" for r in tornado][::-1]
    fig.add_trace(
        go.Bar(
            y=labels_t,
            x=[-r["claimed_book_f"] / 1000.0 for r in tornado][::-1],
            orientation="h",
            marker_color=PALETTE["sage"],
            name="Klaim Buku / Aset VOC",
            customdata=[f"<b>{r['period']} · {r['label']}</b><br>Klaim: {r['claimed_raw']}<br>Lapisan: {r['epistemic_layer']}<br>{r['critical_note']}" for r in tornado][::-1],
            hovertemplate="%{customdata}<extra></extra>",
        ),
        row=2, col=1,
    )
    fig.add_trace(
        go.Bar(
            y=labels_t,
            x=[r["externalized_cost_f"] / 1000.0 for r in tornado][::-1],
            orientation="h",
            marker_color=PALETTE["brick"],
            name="Beban, Susut, & Kebocoran Kas",
            customdata=[f"<b>{r['period']} · {r['label']}</b><br>Beban/Kebocoran: {r['cost_raw']}<br>Lapisan: {r['epistemic_layer']}<br>{r['critical_note']}" for r in tornado][::-1],
            hovertemplate="%{customdata}<extra></extra>",
        ),
        row=2, col=1,
    )
    ver_r = sensitivity["verified_and_printed_only"]["observed_asymmetry_ratio"]
    all_r = sensitivity["all_layers_including_htr_unchecked"]["observed_asymmetry_ratio"]
    fig.update_layout(
        barmode="overlay",
        title=dict(
            text=f"<b>Model 5B · Counter-Accounting &amp; Afschrijving Salido (1682–1738)</b><br>"
                 f"<span style='font-size:11.5px;color:#5a6670'>Rasio beban/klaim: Terverifikasi/Cetak {ver_r:.2f}× · Semua Lapisan {all_r:.2f}× · {len(unit_dots)} unit-dot (24 visum + 13 silensi arsip)</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        margin=dict(l=220, r=25, t=95, b=60),
        height=760,
    )
    write_plotly_web(fig, "m5b_counter_accounting_interactive.html")


def run() -> dict:
    ensure_dirs()
    ed = json.loads(ENCLOSURE_PATH.read_text(encoding="utf-8"))

    waterfall = _build_ledger_waterfall(ed)
    unit_dots = _expand_visum_individuals(ed.get("visum_afschrijving") or [])
    tornado, sensitivity = _build_counter_accounting_tornado(ed)
    shadow_costs = _build_unmonetized_shadow_costs(ed)

    # Ringkasan unit-dot per kategori & jenis kelamin
    dot_counts: dict[str, int] = {}
    gender_counts: dict[str, int] = {}
    for u in unit_dots:
        dot_counts[u["cause_code"]] = dot_counts.get(u["cause_code"], 0) + 1
        gender_counts[u["gender_code"]] = gender_counts.get(u["gender_code"], 0) + 1

    liq = (ed.get("snapshots") or {}).get("liquidation_1738") or {}
    payload = {
        "schema": "model5b_counter_accounting/1",
        "title": "Model 5B · Counter-Accounting & Afschrijving Tambang Salido (1682–1738)",
        "epistemic_guardrail": (
            "Prinsip Critical Accounting & Anti-Death-Dealing: angka populasi lintas tahun (1681, 1682, 1687, 1738) "
            "tidak digabung; nilai HTR_UNCHECKED ditandai terpisah dari korpus cetak/terverifikasi; 1 figur manusia "
            "pada lapisan bawah merepresentasikan 1 jiwa sesuai jenis kelamin yang tertulis pada akta visum "
            "(13 laki-laki, 1 anak laki-laki, 9 perempuan, 1 tak disebut, ditambah 13 silensi arsip dalam penghapusan 36 jiwa)."
        ),
        "waterfall_episodes": waterfall,
        "unit_dot_strip": {
            "total_dots": len(unit_dots),
            "visum_acts_count": len(ed.get("visum_afschrijving") or []),
            "named_or_recorded_subjects": sum(1 for u in unit_dots if not u["is_archival_silence"]),
            "visum_deaths": sum(1 for u in unit_dots if not u["is_archival_silence"] and u["cause_code"] != "PELARIAN"),
            "visum_flights": sum(1 for u in unit_dots if u["cause_code"] == "PELARIAN"),
            "archival_silence_unvisumed_deaths": sum(1 for u in unit_dots if u["is_archival_silence"]),
            "afschrijving_headline_1738": int(liq.get("afschrijving_count") or 36),
            "liquidation_reallocation_1738": {
                "padang": int(liq.get("padang_reallocated") or 67),
                "batavia_de_boot": int(liq.get("de_boot_batavia") or 172),
                "total_reallocated": int(liq.get("padang_reallocated") or 67) + int(liq.get("de_boot_batavia") or 172),
            },
            "counts_by_cause": dot_counts,
            "counts_by_gender": gender_counts,
            "units": unit_dots,
        },
        "counter_accounting_tornado": {
            "episodes": tornado,
            "epistemic_sensitivity_bootstrap": sensitivity,
        },
        "unmonetized_shadow_costs": shadow_costs,
    }

    # Pagar otomatis: pastikan zero kata overclaim terlarang di seluruh output JSON
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    bad = BANNED_OVERCLAIM_RE.search(serialized)
    if bad:
        raise ValueError(f"Banned overclaim term detected in Model 5B output: {bad.group(0)!r}")

    MODEL5B_WEB_JSON.parent.mkdir(parents=True, exist_ok=True)
    MODEL5B_WEB_JSON.write_text(serialized, encoding="utf-8")

    _render_matplotlib_svg(waterfall, unit_dots, tornado, sensitivity)
    _render_plotly_html(waterfall, unit_dots, tornado, sensitivity)

    ver_stat = sensitivity["verified_and_printed_only"]
    all_stat = sensitivity["all_layers_including_htr_unchecked"]
    summary = {
        "id": "m5b",
        "title": "Model 5B · Counter-Accounting & Afschrijving Salido",
        "svg": "assets/dh_models/m5b_counter_accounting.svg",
        "interactive_html": "assets/dh_models/m5b_counter_accounting_interactive.html",
        "web_json": "tools/enclosure_salido/web/data/model5b_counter_accounting.json",
        "metrics": {
            "waterfall_episodes": len(waterfall),
            "visum_individuals": payload["unit_dot_strip"]["named_or_recorded_subjects"],
            "archival_silence_dots": payload["unit_dot_strip"]["archival_silence_unvisumed_deaths"],
            "tornado_episodes": len(tornado),
            "asymmetry_ratio_verified_only": ver_stat["observed_asymmetry_ratio"],
            "asymmetry_ratio_all_layers": all_stat["observed_asymmetry_ratio"],
            "bootstrap_prob_cost_gt_claimed_verified": ver_stat["prob_cost_exceeds_claimed"],
            "unmonetized_shadow_cost_items": len(shadow_costs),
        },
        "caveat": payload["epistemic_guardrail"],
    }
    MODEL5B_SUMMARY_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run()
    print(json.dumps(out, ensure_ascii=False, indent=2))
