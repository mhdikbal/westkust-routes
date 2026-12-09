"""Uji jangkar tahun abad ke-17 Tambo Inderapura: 14 jangkar semuanya diuji; hasil berkosakata tetap; uji hari-bulan-tahun dapat dihitung ulang;
hasil negatif tidak dibaca sebagai bukti; SEJALAN hanya untuk selingan sejarah dunia (pengetahuan umum); tidak ada klaim terkonfirmasi.
python3 -B -m unittest tests.test_tambo_anchor_tests_1600s -v"""
import csv
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
RES = {"PERLU_UJI", "BERBEDA", "SEJALAN", "TIDAK_ADA_PADANAN"}
COLS = ["id", "anchor_id", "naskah_page", "year_written", "claim", "test_applied", "corpus_search_result", "result",
        "evidence_file_lines", "evidence_quote", "note", "caveat"]
DOC = (ROOT / "docs" / "peta-gejala-tambo-inderapura.md").read_text(encoding="utf-8")


def _n(s):
    return re.sub(r"\s+", "", s).lower()


def _isl_jd(y, m, d):
    return d + math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + math.floor((3 + 11 * y) / 30) + 1948439.5 - 1


WD = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]


class AnchorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "tambo_anchor_tests_1600s.csv", encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(D / "tambo_inderapura_date_anchors.csv", encoding="utf-8", newline="") as fh:
            cls.anchors = list(csv.DictReader(fh))
        cls.by = {r["anchor_id"]: r for r in cls.rows}

    def test_all_1600s_anchors_tested_once(self):
        want = [a["id"] for a in self.anchors if 1600 <= int(a["year_written"]) <= 1699]
        self.assertEqual([r["anchor_id"] for r in self.rows], want)
        self.assertEqual(len(self.rows), 14)
        self.assertEqual(list(self.rows[0]), COLS)
        for r in self.rows:
            self.assertIn(r["result"], RES, r["id"])
            self.assertIn("bukan bukti", (r["caveat"] + r["note"]).lower(), r["id"])

    def test_weekday_check_recomputes(self):
        self.assertEqual(WD[int(_isl_jd(1070, 5, 17) + 1.5) % 7], "Jumat")          # Januari 1660
        self.assertEqual(WD[int(_isl_jd(1071, 5, 17) + 1.5) % 7], "Selasa")         # Januari 1661
        r = self.by["TD036"]
        self.assertEqual(r["result"], "BERBEDA")
        self.assertIn("1070 H (Januari 1660) = hari Jumat", r["corpus_search_result"])
        self.assertIn("meleset 1-2 hari", r["note"])

    def test_sejalan_only_for_world_history_and_marked_general_knowledge(self):
        sej = [r for r in self.rows if r["result"] == "SEJALAN"]
        self.assertEqual({r["anchor_id"] for r in sej}, {"TD047", "TD048"})
        for r in sej:
            self.assertIn("tidak diverifikasi di korpus repo", r["test_applied"])
            self.assertIn("tidak bertentangan dengan pengetahuan umum", r["note"])

    def test_negative_results_not_read_as_disproof(self):
        for r in self.rows:
            if r["result"] == "TIDAK_ADA_PADANAN":
                self.assertIn("bukan bukti", r["note"], r["id"])

    def test_evidence_quotes_at_locator_and_no_confirmation_language(self):
        for r in self.rows:
            self.assertNotRegex((r["note"] + r["claim"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama)", r["id"])
            if r["evidence_file_lines"]:
                f, lines = r["evidence_file_lines"].rsplit(":", 1)
                p = ROOT / f
                if not p.exists():
                    continue
                a, b = [int(x) for x in lines.split("-")]
                L = p.read_text(encoding="utf-8").split("\n")
                self.assertIn(_n(r["evidence_quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_document_summarizes_counts(self):
        cnt = {k: sum(1 for r in self.rows if r["result"] == k) for k in RES}
        self.assertIn(f"{cnt['TIDAK_ADA_PADANAN']} tidak ditemukan padanan", DOC)
        self.assertIn(f"{cnt['PERLU_UJI']} perlu diuji", DOC)
        self.assertIn(f"{cnt['SEJALAN']} sejalan", DOC)
        self.assertIn(f"{cnt['BERBEDA']} berbeda", DOC)


if __name__ == "__main__":
    unittest.main()
