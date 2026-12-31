#!/usr/bin/env python3
"""Integrasi 6 klaster temuan spaCy NLP (HTR_UNCHECKED) dan 4 folio Gelombang 4 IIIF (HTR_VERIFIED)
ke korpus Enclosure Enclave Salido secara deterministik dan idempoten.
"""
from __future__ import annotations

import csv
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENC_DIR = ROOT / "data/research/enclosure_salido"
ENC_HTR_DIR = ENC_DIR / "htr_extracts"
GLOBAL_HTR_DIR = ROOT / "data/research/htr_extracts"

PACKETS_CSV = ENC_DIR / "htr_salido_1670_1738_evidence_packets.csv"
CORPUS_CSV = ENC_DIR / "salido_slave_circuits_corpus.csv"
ASSETS_CSV = ENC_DIR / "salido_assets_consumptie_liquidation.csv"
ECON_CSV = ROOT / "docs/thesis/GM/salido_mine_economics_extraction.csv"


def _find_zip(inv: str) -> Path:
    for root in (ROOT / "docs", ROOT / "data"):
        for zp in root.rglob(f"{inv}.zip"):
            return zp
    raise FileNotFoundError(f"ZIP not found for inventory {inv}")


def _extract_htr_folio(inv: str, scan: str, verified: bool = False) -> Path:
    dst = ENC_HTR_DIR / f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
    if dst.is_file():
        return dst
    if verified:
        src = GLOBAL_HTR_DIR / f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
        if src.is_file():
            shutil.copy2(src, dst)
            return dst
    zp = _find_zip(inv)
    token = f"{inv}_{scan}"
    with zipfile.ZipFile(zp) as zf:
        matches = [n for n in zf.namelist() if token in n and n.endswith(".txt")]
        if not matches:
            raise FileNotFoundError(f"{token} not found inside {zp}")
        raw_lines = zf.read(matches[0]).decode("utf-8", errors="replace").splitlines()
    status_line = (
        "# source_kind=HTR_MESIN status=HTR_VERIFIED (HTR_DIVERIFIKASI_PENELITI)"
        if verified
        else "# source_kind=HTR_MESIN status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)"
    )
    out_lines = [
        f"# NL-HaNA_1.04.02_{inv}_{scan}",
        status_line,
        "# Teks mesin apa adanya; tidak dikoreksi kamus; locator = 'baris L<n>' pada berkas ini.",
    ]
    for i, ln in enumerate(raw_lines, 1):
        out_lines.append(f"L{i}\t{ln}")
    dst.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return dst


def _verbatim_slice(path: Path, line_start: int, line_end: int) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    seg = []
    for ln in lines[line_start - 1 : line_end]:
        if "\t" in ln and ln.startswith("L"):
            ln = ln.split("\t", 1)[1]
        ln = ln.strip()
        if ln:
            seg.append(ln)
    return " ".join(seg)


def _append_csv_idempotent(csv_path: Path, id_col: str, new_rows: list[dict[str, str]]) -> int:
    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        existing = list(reader)
    existing_ids = {r[id_col] for r in existing}
    added = 0
    for row in new_rows:
        if row[id_col] in existing_ids:
            continue
        existing.append({k: row.get(k, "") for k in fieldnames})
        existing_ids.add(row[id_col])
        added += 1
    if added:
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(existing)
    return added


def main() -> None:
    ENC_HTR_DIR.mkdir(parents=True, exist_ok=True)

    spacy_folios = [
        ("8360", "0060", False),
        ("8360", "0127", False),
        ("7663", "0309", False),
        ("8494", "0371", False),
        ("8503", "0321", False),
        ("8463", "0059", False),
        ("7531", "0417", False),
    ]
    wave4_folios = [
        ("8498", "0357", True),
        ("8491", "0266", True),
        ("8498", "0393", True),
        ("7619", "0557", True),
    ]

    extracted = {}
    for inv, scan, ver in spacy_folios + wave4_folios:
        extracted[f"{inv}_{scan}"] = _extract_htr_folio(inv, scan, verified=ver)

    # Note: 3 header lines precede L1 in extracted files, so physical file line = 3 + L_num!
    def phys(l_num: int) -> int:
        return l_num + 3

    packet_rows = [
        {
            "packet_id": "HTR-SPC-01",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1685-11-17",
            "bab4_subchapter": "4.1.3",
            "ce_dimension": "D2_PRODUKTIVITAS_ASSAY",
            "inventory": "8360",
            "scan": "0060",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8360_0060.txt",
            "line_start": str(phys(1)),
            "line_end": str(phys(21)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8360_0060"], phys(1), phys(21)),
            "translation_id": "Buku besar & laporan pengujian bijih Tambang Emas Salido 17 Nov 1685 (Beneden Pagger): mencatat 940 pond bijih tersortir, Zuijderwerk kelas pertama 30 pond bijih bernilai perak f 22:18:5, serta rencana pembukaan kembali lubang lama.",
            "printed_cross_refs": "data/research/enclosure_salido/spacy_enclosure_gap_audit.json (LEDGER_1685_1686_INV_8360)",
            "critical_accounting_note": "Menutup celah neraca operasional 1685 pada deret E1 sebelum audit besar 1687.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 8360_0060",
        },
        {
            "packet_id": "HTR-SPC-02",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1686",
            "bab4_subchapter": "4.1.3",
            "ce_dimension": "D2_PRODUKTIVITAS_ASSAY",
            "inventory": "8360",
            "scan": "0127",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8360_0127.txt",
            "line_start": str(phys(2)),
            "line_end": str(phys(57)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8360_0127"], phys(2), phys(22)),
            "translation_id": "Laporan bijih & pengujian Tambang Salido tahun 1686 (Beneden Pagger): merinci Zuijderwerk jenis ke-1 (100 pond), jenis ke-2 (340 pond), dengan nilai leleh f 680:15:6.",
            "printed_cross_refs": "data/research/enclosure_salido/spacy_enclosure_gap_audit.json (LEDGER_1685_1686_INV_8360)",
            "critical_accounting_note": "Melengkapi kesinambungan seri assay fisik 1685–1686 dari inventaris 8360.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 8360_0127",
        },
        {
            "packet_id": "HTR-SPC-03",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1680-1695 (salinan kontrak)",
            "bab4_subchapter": "4.2.1",
            "ce_dimension": "D3_REPRODUKSI_SOSIAL",
            "inventory": "7663",
            "scan": "0309",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7663_0309.txt",
            "line_start": str(phys(23)),
            "line_end": str(phys(31)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["7663_0309"], phys(23), phys(31)),
            "translation_id": "Pasal ke-8 kontrak ekstradisi: setiap budak atau pegawai Kompeni yang melarikan diri dari Pulau Cingkuk, Salido, atau tambang emas wajib diserahkan kembali kepada opperhoofd Pulau Cingkuk dengan imbalan 8 rijksdaalder per budak.",
            "printed_cross_refs": "data/research/enclosure_salido/salido_slave_circuits_corpus.csv (ES-HTR-7663-FUGATIEF)",
            "critical_accounting_note": "Menunjukkan tarif imbalan penangkapan budak pelarian tambang (8 rd) mencapai dua kali lipat tarif standar 4 rd di kontrak pesisir lainnya.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 7663_0309",
        },
        {
            "packet_id": "HTR-SPC-04",
            "phase": "Fase 2 (1688-1735)",
            "date_label": "1690",
            "bab4_subchapter": "4.1.3",
            "ce_dimension": "D2_PRODUKTIVITAS_ASSAY",
            "inventory": "8494",
            "scan": "0371",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8494_0371.txt",
            "line_start": str(phys(3)),
            "line_end": str(phys(26)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8494_0371"], phys(24), phys(26)),
            "translation_id": "Laporan uji kadar bijih tambang Salido kepada Commandeur Salomon Lesage (1690): total 12.065 pond bijih (8.050 pond No. 1 + 4.015 pond No. 2) mengandung perak bernilai f 13.136:2:3 dan emas f 13.388:18:7 (taksiran total f 26.525).",
            "printed_cross_refs": "data/research/enclosure_salido/spacy_enclosure_gap_audit.json (ASSAY_REPORTS_1690_INV_8494)",
            "critical_accounting_note": "Menyajikan rincian kadar per centenaar (100 pond) bijih Salido kelas 1 dan 2 pada era pasca-Müller.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 8494_0371",
        },
        {
            "packet_id": "HTR-SPC-05",
            "phase": "Fase 2 (1688-1735)",
            "date_label": "1712",
            "bab4_subchapter": "4.1.4",
            "ce_dimension": "D2_NERACA_SEWA",
            "inventory": "8503",
            "scan": "0321",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8503_0321.txt",
            "line_start": str(phys(18)),
            "line_end": str(phys(25)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8503_0321"], phys(23), phys(25)),
            "translation_id": "Laporan lelang sewa 1712: sewa tambang emas Salido (pagt der sillidase goud mijne) yang hanya diminati penghulu setempat turun ke 80 rijksdaalder, atau 50 rijksdaalder lebih rendah dibanding periode sebelumnya.",
            "printed_cross_refs": "docs/thesis/GM/salido_mine_economics_extraction.csv (1712 salida_lease)",
            "critical_accounting_note": "Memperpanjang jejak penyewaan hak gali Salido (80 rx) delapan tahun lebih awal daripada catatan sewa 1720.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 8503_0321",
        },
        {
            "packet_id": "HTR-SPC-06",
            "phase": "Fase 3 (1736-1738)",
            "date_label": "1736-04-09",
            "bab4_subchapter": "4.1.4",
            "ce_dimension": "D2_CONSUMPTIE_LOGISTIK",
            "inventory": "8463",
            "scan": "0059",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8463_0059.txt",
            "line_start": str(phys(8)),
            "line_end": str(phys(26)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8463_0059"], phys(8), phys(14)),
            "translation_id": "Daftar kiriman logistik Salido tertanggal 9 April 1736: mencatat pasokan beras (Rijst) dan berbagai jenis bir (Serbster bier, Jopen bier) bagi kepala tambang dan pekerja menjelang fase likuidasi.",
            "printed_cross_refs": "data/research/enclosure_salido/salido_assets_consumptie_liquidation.csv (AST-11)",
            "critical_accounting_note": "Menunjukkan beban logistik pangan dan minuman Eropa yang masih mengalir ke Salido pada April 1736 sesudah mandat penutupan Heeren XVII 1735.",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 8463_0059",
        },
        {
            "packet_id": "HTR-SPC-07",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1680-1687",
            "bab4_subchapter": "4.2.1",
            "ce_dimension": "D3_REPRODUKSI_SOSIAL",
            "inventory": "7531",
            "scan": "0417",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7531_0417.txt",
            "line_start": str(phys(7)),
            "line_end": str(phys(19)),
            "source_layer": "HTR_UNCHECKED",
            "reading_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["7531_0417"], phys(7), phys(10)),
            "translation_id": "Catatan mikro 4 sampai 5 budak di Beneden Pagger dalam konteks interaksi dengan kapal Inggris, dua mardijker, serta pasokan beras (bamboes rijst).",
            "printed_cross_refs": "data/research/enclosure_salido/spacy_enclosure_gap_audit.json (BENEDEN_PAGGER_SLAVES_INV_7531)",
            "critical_accounting_note": "Memperlihatkan keterbukaan ruang Beneden Pagger terhadap perlintasan aktor non-VOC (Inggris dan mardijker).",
            "numeric_or_reading_flag": "SPACY_DISCOVERY_HTR_UNCHECKED: perlu cek citra NA 7531_0417",
        },
        {
            "packet_id": "HTR-W4-01",
            "phase": "Fase 2 (1688-1735)",
            "date_label": "1705-03-30",
            "bab4_subchapter": "4.2.3",
            "ce_dimension": "D3_RESISTENSI_HINTERLAND",
            "inventory": "8498",
            "scan": "0357",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8498_0357.txt",
            "line_start": str(phys(8)),
            "line_end": str(phys(26)),
            "source_layer": "HTR_VERIFIED",
            "reading_status": "HTR_DIVERIFIKASI_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8498_0357"], phys(8), phys(18)),
            "translation_id": "Krisis Panglima Zilida 30 Mar 1705 (Gelombang 4 IIIF): pemerasan denda 1 kepala kerbau atas kerabat Radja Carbouw dan 1 budak atas Nachoda Maharadja memicu serbuan rakyat Sungai Pagu dan XIII Koto yang menghancurkan negeri Salido.",
            "printed_cross_refs": "data/research/paleography_wave4_checklist.csv (8498_0357); tools/dh_models/model5_calculative_enclosure.py",
            "critical_accounting_note": "Menunjukkan batas kekuasaan enklave fiskal Salido terhadap ruang belakang otonom Sungai Pagu dan XIII Koto.",
            "numeric_or_reading_flag": "DIVERIFIKASI_CITRA_PENELITI (Gelombang 4 IIIF 2026-12-31)",
        },
        {
            "packet_id": "HTR-W4-02",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1686",
            "bab4_subchapter": "4.2.3",
            "ce_dimension": "D3_RESISTENSI_HINTERLAND",
            "inventory": "8491",
            "scan": "0266",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8491_0266.txt",
            "line_start": str(phys(1)),
            "line_end": str(phys(12)),
            "source_layer": "HTR_VERIFIED",
            "reading_status": "HTR_DIVERIFIKASI_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8491_0266"], phys(1), phys(10)),
            "translation_id": "Berkas Gelombang 4 IIIF mengenai koalisi lokal Radja Lakitan, Nang Sattij, dan Pelangai dalam ketegangan politik Pesisir Selatan di sekitar Salido tahun 1686.",
            "printed_cross_refs": "data/research/paleography_wave4_checklist.csv (8491_0266)",
            "critical_accounting_note": "Menghubungkan dinamika ruang belakang Lakitan–Pelangai dengan tekanan enklave VOC Salido–Cingkuk pada krisis 1686.",
            "numeric_or_reading_flag": "DIVERIFIKASI_CITRA_PENELITI (Gelombang 4 IIIF 2026-12-31)",
        },
        {
            "packet_id": "HTR-W4-03",
            "phase": "Fase 2 (1688-1735)",
            "date_label": "1705",
            "bab4_subchapter": "4.2.3",
            "ce_dimension": "D3_RESISTENSI_HINTERLAND",
            "inventory": "8498",
            "scan": "0393",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8498_0393.txt",
            "line_start": str(phys(1)),
            "line_end": str(phys(14)),
            "source_layer": "HTR_VERIFIED",
            "reading_status": "HTR_DIVERIFIKASI_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["8498_0393"], phys(1), phys(10)),
            "translation_id": "Struktur empat pangulu Amping Parak (piaman parak/pramanparak: Raja Perkasa, Mandana Bumi, Sri Maharaja, Raja Bagagar) dan Radja Pelangai pada berkas 1705 (Gelombang 4 IIIF).",
            "printed_cross_refs": "data/research/paleography_wave4_checklist.csv (8498_0393)",
            "critical_accounting_note": "Memperlihatkan tata kelola adat nagari di koridor Banda Sapuluah yang berinteraksi langsung dengan pos Pulau Cingkuk–Salido.",
            "numeric_or_reading_flag": "DIVERIFIKASI_CITRA_PENELITI (Gelombang 4 IIIF 2026-12-31)",
        },
        {
            "packet_id": "HTR-W4-04",
            "phase": "Fase 1 (1682-1687)",
            "date_label": "1687-01-15",
            "bab4_subchapter": "4.2.3",
            "ce_dimension": "D1_RUANG_STEWARDSHIP",
            "inventory": "7619",
            "scan": "0557",
            "extract_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7619_0557.txt",
            "line_start": str(phys(1)),
            "line_end": str(phys(14)),
            "source_layer": "HTR_VERIFIED",
            "reading_status": "HTR_DIVERIFIKASI_PENELITI",
            "verbatim_quote": _verbatim_slice(extracted["7619_0557"], phys(1), phys(10)),
            "translation_id": "Kontrak Indrapura 15 Jan 1687 melibatkan Vaandrig Thomas de Lima (komandan pos Bantal di perbatasan Indrapura–Mukomuko, terpisah dari Banten Jawa; Gelombang 4 IIIF).",
            "printed_cross_refs": "data/research/paleography_wave4_checklist.csv (7619_0557); docs/DeLima.docx",
            "critical_accounting_note": "Menunjukkan kesinambungan aparatur militer VOC Thomas de Lima dari Sungai Pagu (1681) ke pos perbatasan Bantal dan Indrapura (1687).",
            "numeric_or_reading_flag": "DIVERIFIKASI_CITRA_PENELITI (Gelombang 4 IIIF 2026-12-31)",
        },
    ]

    econ_rows = [
        {
            "year_fiscal": "1685",
            "scope": "salida_only",
            "period": "1685-11-17",
            "metric_type": "ore_assay_ledger",
            "revenue_raw": "f.22.18.5 (30 lb Zuijderwerk)",
            "cost_raw": "",
            "net_raw": "",
            "ore_qty_raw": "940 lb sorteerde erts",
            "source_document": "NA-8360_0060",
            "source_ref": "HTR-SPC-01 (HTR_UNCHECKED)",
            "confidence_note": "Temuan spaCy NLP pada buku besar tambang Salido 1685 (Beneden Pagger): 940 pond bijih tersortir; menunggu cek citra asli.",
        },
        {
            "year_fiscal": "1686",
            "scope": "salida_only",
            "period": "1686",
            "metric_type": "ore_assay_ledger",
            "revenue_raw": "f.680.15.6",
            "cost_raw": "",
            "net_raw": "",
            "ore_qty_raw": "340 lb erts (Zuijderwerk 1e/2e zoort)",
            "source_document": "NA-8360_0127",
            "source_ref": "HTR-SPC-02 (HTR_UNCHECKED)",
            "confidence_note": "Temuan spaCy NLP pada laporan assay Tambang Salido 1686 (Beneden Pagger): 340 pond bijih senilai f 680:15:6; menunggu cek citra asli.",
        },
        {
            "year_fiscal": "1690",
            "scope": "salida_only",
            "period": "1690",
            "metric_type": "ore_assay_ledger",
            "revenue_raw": "f.26525 (perak f.13136 + emas f.13388)",
            "cost_raw": "",
            "net_raw": "",
            "ore_qty_raw": "12065 lb erts (No.1 8050 lb + No.2 4015 lb)",
            "source_document": "NA-8494_0371",
            "source_ref": "HTR-SPC-04 (HTR_UNCHECKED)",
            "confidence_note": "Laporan uji kadar bijih kepada Commandeur Salomon Lesage (1690): 12.065 pond bijih diuji per centenaar; menunggu cek citra asli.",
        },
        {
            "year_fiscal": "1712",
            "scope": "salida_lease",
            "period": "1712",
            "metric_type": "annual_lease",
            "revenue_raw": "80 rx/tahun",
            "cost_raw": "",
            "net_raw": "-50 rd vs sebelumnya",
            "ore_qty_raw": "",
            "source_document": "NA-8503_0321",
            "source_ref": "HTR-SPC-05 (HTR_UNCHECKED)",
            "confidence_note": "Temuan spaCy NLP: sewa tambang emas Salido pada 1712 turun 50 rd menjadi 80 rx (8 tahun lebih awal dari catatan sewa 1720); menunggu cek citra asli.",
        },
    ]

    asset_rows = [
        {
            "asset_id": "AST-11",
            "year": "1736",
            "date_label": "1736-04-09",
            "category": "CONSUMPTIE_LOGISTIK",
            "item_name": "Pasokan 60 lasten beras (Rijst) & 20 tong Serbster/Jopen bier ke Salido",
            "site_scope": "Tambang Salido",
            "quantity_or_value_raw": "60 lasten Rijst; 20 vaten Serbster bier; Jopen bier",
            "accounting_treatment": "Menunjukkan beban logistik pangan dan minuman Eropa bagi kepala tambang serta pekerja masih dicatat pada April 1736 menjelang penutupan 1737–1738.",
            "source_layer": "HTR_UNCHECKED",
            "verification_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "source_citation": "NA 1.04.02 inv. 8463_0059 (HTR-SPC-06)",
        }
    ]

    corpus_rows = [
        {
            "evidence_id": "ES-HTR-7663-FUGATIEF",
            "source_layer": "HTR_UNCHECKED",
            "verification_status": "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
            "origin_group": "WESTKUST_ENCLOSURE_REGIME",
            "year": "1685",
            "date_label": "ca. 1680-1695 (pasal ke-8 kontrak Cingkuk-Salido)",
            "date_type": "DOCUMENT_DATE",
            "source_citation": "NA 1.04.02 inv. 7663_0309 (HTR-SPC-03)",
            "file_path": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7663_0309.txt",
            "line_start": str(phys(23)),
            "line_end": str(phys(31)),
            "place_context": "Pulau Cingkuk / Salido / Tambang Emas",
            "headcount_note": "8 rd/budak pelarian",
            "analytical_summary": "Pasal ke-8 kontrak ekstradisi mewajibkan pengembalian budak atau pegawai Kompeni yang melarikan diri dari Pulau Cingkuk, Salido, atau tambang emas dengan imbalan 8 rijksdaalder per budak (dua kali lipat tarif 4 rd standar pesisir).",
            "verbatim_quote": _verbatim_slice(extracted["7663_0309"], phys(23), phys(31)),
        }
    ]

    n_pkt = _append_csv_idempotent(PACKETS_CSV, "packet_id", packet_rows)
    n_ast = _append_csv_idempotent(ASSETS_CSV, "asset_id", asset_rows)
    n_crp = _append_csv_idempotent(CORPUS_CSV, "evidence_id", corpus_rows)

    # Idempotent append for ECON_CSV keyed by (year_fiscal, source_document)
    with ECON_CSV.open(newline="", encoding="utf-8") as fh:
        er = csv.DictReader(fh)
        efields = list(er.fieldnames or [])
        eexisting = list(er)
    ekeys = {(r["year_fiscal"], r["source_document"]) for r in eexisting}
    n_econ = 0
    for row in econ_rows:
        key = (row["year_fiscal"], row["source_document"])
        if key in ekeys:
            continue
        eexisting.append({k: row.get(k, "") for k in efields})
        ekeys.add(key)
        n_econ += 1
    if n_econ:
        with ECON_CSV.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=efields)
            w.writeheader()
            w.writerows(eexisting)

    print(f"INTEGRATED_ENCLOSURE OK: packets=+{n_pkt}, econ=+{n_econ}, assets=+{n_ast}, slave_circuits=+{n_crp}")


if __name__ == "__main__":
    main()
