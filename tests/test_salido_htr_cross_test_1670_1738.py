"""Automated provenance, 100% verbatim grounding, anti-overclaim, and Scopus-integrity
tests for the Salido Enclosure Enclave HTR (1670-1738) cross-test deliverables.

Run:
  python3 -B -m unittest tests.test_salido_htr_cross_test_1670_1738 -v
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from htr_index import extract_salido_1670_1738 as E  # noqa: E402
from htr_index import pagexml as P  # noqa: E402

MATRIX_CSV = ROOT / "data/research/enclosure_salido/htr_salido_1670_1738_inventory_matrix.csv"
PACKETS_CSV = ROOT / "data/research/enclosure_salido/htr_salido_1670_1738_evidence_packets.csv"
WNT_JSON = ROOT / "data/research/enclosure_salido/wnt_salido_glossary.json"
REPORT_MD = ROOT / "docs/uji-silang-htr-enclosure-enclave-salido-1670-1738.md"
SCOPUS_MD = ROOT / "docs/tinjauan-scopus-digital-humanities-arsip-akuntansi-kritis.md"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi\w*|membuktikan|identik|pasti|mutlak|tuntas)\b|orang yang sama",
    re.I,
)

ALLOWED_STATUS = {
    "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI",
    "HTR_DIVERIFIKASI_PENELITI",
    "GT_PAGEXML_NA",
    "DOCX_TIDAK_DIPERIKSA",
    "KORPUS_CETAK",
}

VERIFIED_SCOPUS_DOIS = [
    "10.1177/10323732251313890",
    "10.1177/10323732231203011",
    "10.2308/AAHJ-2025-025",
    "10.5334/johd.210",
    "10.48088/ejg.si.spat.hum.l.wis.12.17",
    "10.1108/JD-07-2018-0114",
    "10.1215/01642472-7145658",
    "10.5334/dsj-2020-043",
]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


class SalidoHtrCrossTest1670To1738(unittest.TestCase):
    def test_01_inventory_matrix_completeness(self) -> None:
        self.assertTrue(MATRIX_CSV.exists(), f"Missing {MATRIX_CSV}")
        with open(MATRIX_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 230)

        by_inv = {r["inventory"]: r for r in rows}
        # All 50 SWK volumes 8488..8537
        for inv_num in range(8488, 8538):
            inv = str(inv_num)
            self.assertIn(inv, by_inv, f"Missing SWK inventory {inv}")
            self.assertEqual(by_inv[inv]["local_status"], "TERSEDIA_LOKAL", inv)

        # 10 local Prioritas A & B
        for inv in ("7964", "8463", "8492", "8495", "8530", "8536", "8584", "8585", "8589", "8623"):
            self.assertIn(inv, by_inv, inv)
            self.assertEqual(by_inv[inv]["local_status"], "TERSEDIA_LOKAL", inv)
            self.assertEqual(by_inv[inv]["activity_status"], "ADA_AKTIVITAS", inv)

        # 6 non-local Prioritas A & B explicitly flagged
        for inv in ("1369", "2287", "4858", "4862", "11255", "11257"):
            self.assertIn(inv, by_inv, inv)
            self.assertEqual(by_inv[inv]["local_status"], "TIDAK_TERSEDIA_LOKAL", inv)
            self.assertEqual(by_inv[inv]["activity_status"], "TIDAK_TERSEDIA_LOKAL", inv)

        # Key parallel & Testamenten volumes
        for inv in ("8360", "9372", "8364", "8365", "8366", "8681", "6877", "6889", "6891"):
            self.assertIn(inv, by_inv, f"Missing key volume {inv}")
            self.assertEqual(by_inv[inv]["local_status"], "TERSEDIA_LOKAL", inv)

        for r in rows:
            self.assertNotIn("\\", r["sample_key_scans"], r["inventory"])
            for num_col in ("total_scans", "gt_pagexml_scans", "salido_scans", "mine_enclave_scans", "salido_mine_cooccur", "salido_slave_scans"):
                self.assertGreaterEqual(int(r[num_col]), 0, f"{r['inventory']}.{num_col}")

    def test_02_evidence_packets_verbatim_and_raw_zip_parity(self) -> None:
        self.assertTrue(PACKETS_CSV.exists(), f"Missing {PACKETS_CSV}")
        report_txt = REPORT_MD.read_text(encoding="utf-8")
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(packets), 55)

        seen_ids = set()
        raw_cache: dict[tuple[str, str, str], list[str]] = {}
        for p in packets:
            pid = p["packet_id"]
            self.assertNotIn(pid, seen_ids, pid)
            seen_ids.add(pid)
            self.assertIn(p["reading_status"], ALLOWED_STATUS, pid)
            self.assertIn(f"`{pid}`", report_txt, f"{pid} not cited in master Markdown report")

            ext_path = ROOT / p["extract_file"]
            self.assertTrue(ext_path.exists(), f"{pid}: missing extract {ext_path}")
            ext_lines = ext_path.read_text(encoding="utf-8").splitlines()
            ls, le = int(p["line_start"]), int(p["line_end"])
            self.assertGreaterEqual(ls, 4, f"{pid}: line_start must skip 3 header lines")
            self.assertLessEqual(le, len(ext_lines), f"{pid}: line_end > len(lines)")
            seg = _norm(" ".join(re.sub(r"^L\d+\t", "", ln).strip() for ln in ext_lines[ls - 1 : le]))
            self.assertIn(_norm(p["verbatim_quote"]), seg, f"{pid}: verbatim mismatch in {ext_path}:{ls}-{le}")

            # Verify parity between extract file and original zip / PAGE XML
            inv, sc, layer = p["inventory"], p["scan"], p["source_layer"]
            key = (inv, sc, layer)
            if key not in raw_cache:
                if layer == "GT_PAGEXML_NA":
                    parsed = P.parse_scan(E.GT_XML_DIR / f"NL-HaNA_1.04.02_{inv}_{sc}.xml")
                    self.assertIsNotNone(parsed, f"{pid}: missing GT XML")
                    raw_cache[key] = [l["text"] for l in parsed["lines"]]
                else:
                    src = "testamenten" if inv.startswith("68") else "voc"
                    raw_cache[key] = E.read_zip_scan_lines(inv, sc, source=src)
            ext_body = [s for s in (re.sub(r"^L\d+\t", "", ln).strip() for ln in ext_lines[3:]) if s]
            self.assertEqual(ext_body, raw_cache[key], f"{pid}: extract diverges from raw source {inv}_{sc}")

    def test_03_printed_cross_references_exist(self) -> None:
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        path_re = re.compile(r"((?:docs|data)/[A-Za-z0-9_./+\-äöüÄÖÜ]+?\.(?:md|txt|csv|docx|json))")
        checked = 0
        for p in packets:
            for rel in path_re.findall(p["printed_cross_refs"]):
                target = ROOT / rel
                self.assertTrue(target.exists(), f"{p['packet_id']}: missing referenced file {rel}")
                checked += 1
        self.assertGreater(checked, 20)

    def test_04_zero_overclaim_gate(self) -> None:
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        for p in packets:
            for col in ("translation_id", "critical_accounting_note", "numeric_or_reading_flag"):
                m = BANNED_OVERCLAIM_RE.search(p[col])
                self.assertIsNone(m, f"{p['packet_id']}.{col} overclaim violation: {p[col]}")

        for path in (REPORT_MD, SCOPUS_MD):
            for idx, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if ln.startswith("  > "):
                    continue
                m = BANNED_OVERCLAIM_RE.search(ln)
                self.assertIsNone(m, f"{path.name}:L{idx} overclaim violation ({m.group(0) if m else ''}): {ln[:120]}")

    def test_05_prioritas_b_anomalies_and_wnt_glossary(self) -> None:
        txt = REPORT_MD.read_text(encoding="utf-8")
        # Both 1017 and 1087 must be preserved without silent overwriting
        self.assertIn("1017 lb", txt)
        self.assertIn("1087 lb", txt)
        self.assertIn("niet boven de 3", txt)
        self.assertIn("4675: 2.1", txt)
        self.assertIn("4675:2:4", txt)
        self.assertIn("Malua Soetan", txt)
        self.assertIn("Radja Nangsatti", txt)
        self.assertIn("Malim Soetan", txt)
        self.assertIn("tinjauan-scopus-digital-humanities-arsip-akuntansi-kritis.md", txt)
        # Ensure false homonym for schot (young cow / trout) is NOT included in Bagian 8
        self.assertNotIn("M062971", txt)
        self.assertNotIn("M062972", txt)

        self.assertTrue(WNT_JSON.exists())
        wnt = json.loads(WNT_JSON.read_text(encoding="utf-8"))
        self.assertEqual(wnt["error_count"], 0)
        self.assertGreaterEqual(len(wnt["dutch_wnt_entries"]), 25)
        self.assertGreaterEqual(len(wnt["non_wnt_german_and_technical_terms"]), 6)

    def test_06_scopus_review_has_all_verified_dois(self) -> None:
        self.assertTrue(SCOPUS_MD.exists(), f"Missing {SCOPUS_MD}")
        txt = SCOPUS_MD.read_text(encoding="utf-8")
        for doi in VERIFIED_SCOPUS_DOIS:
            self.assertIn(doi, txt, f"Missing verified Scopus DOI {doi}")

    def test_07_vogel_daily_and_settlement_cross_test(self) -> None:
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(packets), 110)

        vogel_path = ROOT / "docs/bsb10468472.txt"
        self.assertTrue(vogel_path.exists(), f"Missing {vogel_path}")
        vogel_txt = vogel_path.read_text(encoding="utf-8", errors="replace")
        for key in (
            "Toeleboe",
            "Inaſochi",
            "50. 60. biß",
            "gepfefferten Peckel",
            "sieben Häuser",
            "Guna Cambi",
            "Laymanoe",
            "Eylande Nias",
        ):
            self.assertIn(key, vogel_txt, f"Missing Vogel key text: {key}")

        report_txt = REPORT_MD.read_text(encoding="utf-8")
        packets_txt = PACKETS_CSV.read_text(encoding="utf-8")
        for required in (
            "## Bagian 10.",
            "## Bagian 11.",
            "7964_0130",
            "20 Sep 1682",
            "21 September 1682",
            "Toeleboe",
            "Inasochi",
            "8494_0344",
            "8515_0362",
            "8531_0167",
            "Intje Amat",
            "6855_1064",
        ):
            self.assertIn(required, report_txt, f"Missing required Section 10-11 item: {required}")

        for excluded in ("8584_0062", "8584_0149"):
            self.assertNotIn(excluded, report_txt, f"Cabo de goede Hoop scan leaked into report: {excluded}")
            self.assertNotIn(excluded, packets_txt, f"Cabo de goede Hoop scan leaked into packets CSV: {excluded}")

    def test_08_causality_and_raad_justitie_verdicts(self) -> None:
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(packets), 140)
        by_id = {p["packet_id"]: p for p in packets}

        for req_id in (
            "HTR-CS-01", "HTR-CS-02", "HTR-CS-03", "HTR-CS-04", "HTR-CS-05", "HTR-CS-06", "HTR-CS-07",
            "HTR-RVJ-01", "HTR-RVJ-02", "HTR-RVJ-03", "HTR-RVJ-04", "HTR-RVJ-05", "HTR-RVJ-06",
            "HTR-RVJ-07", "HTR-RVJ-08", "HTR-RVJ-09", "HTR-RVJ-10", "HTR-RVJ-11", "HTR-RVJ-12",
            "HTR-RVJ-13", "HTR-RVJ-14", "HTR-RVJ-15", "HTR-RVJ-16", "HTR-RVJ-17", "HTR-RVJ-18",
            "HTR-RVJ-19", "HTR-RVJ-20", "HTR-RVJ-21", "HTR-RVJ-22", "HTR-RVJ-23", "HTR-RVJ-24",
            "HTR-KW-01", "HTR-KW-02", "HTR-KW-03", "HTR-KW-04", "HTR-KW-05", "HTR-KW-06", "HTR-KW-07",
        ):
            self.assertIn(req_id, by_id, f"Missing expected packet {req_id}")
        for pid, pkt in by_id.items():
            if pid.startswith(("HTR-ST-", "HTR-CS-", "HTR-RVJ-", "HTR-KW-")):
                self.assertEqual(pkt["reading_status"], "HTR_DIVERIFIKASI_PENELITI", pid)

        report_txt = REPORT_MD.read_text(encoding="utf-8")
        packets_txt = PACKETS_CSV.read_text(encoding="utf-8")
        for required in (
            "## Bagian 12.",
            "### 12.2.",
            "## Bagian 13.",
            "### 13.2.",
            "Joannes Hoffman",
            "Christiaan Zijbrantsz",
            "weeshuijs",
            "Soetan Radja Odaro",
            "Silen",
            "Badjiloe",
            "Tintinde",
            "Silaride",
            "Stannako",
            "Kaijba",
            "Tioedjoe",
            "brandijsers",
            "Angoolse Caffers",
            "Silameh",
            "Simadang",
            "Simaloua",
            "Gisouw",
            "Simieij",
            "Aron",
            "Lemanire",
            "Jan Bresselaar",
            "Sara van batavia",
            "Tomas van Kempen",
            "Commissaris van Huwelijks Zaken",
            "Pandito Molano",
            "Intie Tengo",
            "GM_9.txt",
            "PB-1-1602-1642.md",
            "PB-4-1709-1743.md",
        ):
            self.assertIn(required, report_txt, f"Missing required Section 12-13 term: {required}")

        for excluded in ("8584_0062", "8584_0149", "Calicoilan", "Tolintok"):
            self.assertNotIn(excluded, report_txt, f"Out-of-region term leaked into report: {excluded}")
            self.assertNotIn(excluded, packets_txt, f"Out-of-region term leaked into packets CSV: {excluded}")
        self.assertNotIn("6849_0421", packets_txt, "Batavia testament 6849_0421 leaked into packets CSV")

    def test_09_opsi_abc_gt_obp_crosstest_and_testamenten(self) -> None:
        with open(PACKETS_CSV, newline="", encoding="utf-8") as fh:
            packets = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(packets), 216)
        by_id = {p["packet_id"]: p for p in packets}

        for i in range(1, 16):
            pid = f"GT-SAL-{i:02d}"
            self.assertIn(pid, by_id, pid)
            self.assertEqual(by_id[pid]["source_layer"], "GT_PAGEXML_NA", pid)
            self.assertEqual(by_id[pid]["reading_status"], "GT_PAGEXML_NA", pid)
        for i in range(1, 29):
            pid = f"HTR-OBP-{i:02d}"
            self.assertIn(pid, by_id, pid)
            self.assertEqual(by_id[pid]["source_layer"], "HTR_UNCHECKED", pid)
            self.assertEqual(by_id[pid]["reading_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", pid)
        for i in (1, 2):
            pid = f"HTR-BGT-{i:02d}"
            self.assertIn(pid, by_id, pid)
            self.assertEqual(by_id[pid]["source_layer"], "HTR_VERIFIED", pid)
            self.assertEqual(by_id[pid]["reading_status"], "HTR_DIVERIFIKASI_PENELITI", pid)
        for i in range(1, 15):
            pid = f"HTR-TST-{i:02d}"
            self.assertIn(pid, by_id, pid)
            self.assertEqual(by_id[pid]["source_layer"], "HTR_UNCHECKED", pid)
            self.assertEqual(by_id[pid]["reading_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", pid)

        report_txt = REPORT_MD.read_text(encoding="utf-8")
        packets_txt = PACKETS_CSV.read_text(encoding="utf-8")
        for required in (
            "## Bagian 14.",
            "## Bagian 15.",
            "## Bagian 16.",
            "na haare wyven geloopen",
            "590. rx:s",
            "201: stux",
            "Malim Sontan",
            "Ida Bela Griese",
            "Cornelia Petronella van Padang",
            "mustisse klederagie",
            "April, van Nius",
            "salido_mine_economics_extraction.csv",
            "8488_p396-397_transkribus.md",
        ):
            self.assertIn(required, report_txt, f"Missing required Section 14-16 item: {required}")

        for excluded in ("8584_0062", "8584_0149", "6849_0421"):
            self.assertNotIn(excluded, packets_txt, f"Excluded scan leaked into packets CSV: {excluded}")


if __name__ == "__main__":
    unittest.main()
