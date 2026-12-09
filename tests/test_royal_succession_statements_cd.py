"""Peristiwa pergantian raja dengan istilah kerabat pada CD2-CD4 (Bagian 11): kutipan, kosakata, log keputusan.
python3 -B -m unittest tests.test_royal_succession_statements_cd -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
COLS = ["id", "volume", "file", "line_start", "line_end", "year", "polity", "person_predecessor", "person_successor", "kin_term_source", "route_class", "claim_status", "quote", "status", "caveat"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "")).lower()


class RoyalSuccessionCD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "royal_succession_statements_cd.csv", encoding="utf-8")))
        cls.G = list(csv.DictReader(open(D / "royal_succession_search_log_cd.csv", encoding="utf-8")))

    def test_shape_and_vocab(self):
        self.assertEqual(list(self.R[0]), COLS)
        for r in self.R:
            self.assertIn(r["route_class"], {"ANAK", "SAUDARA", "KEMENAKAN"})
            self.assertIn(r["claim_status"], {"DINYATAKAN", "KLAIM_DIBANTAH"})
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI")
            self.assertIn("bukan bukti aturan adat", r["caveat"])
            self.assertTrue(1650 <= int(r["year"]) <= 1700, r["id"])
            self.assertIn(r["volume"], {"CD2", "CD3", "CD4"})

    def test_quotes_at_locator(self):
        for r in self.R:
            p = ROOT / r["file"]
            if not p.exists():
                continue
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_route_follows_term(self):
        m = {"zoon": "ANAK", "soon": "ANAK", "dochter": "ANAK", "broeder": "SAUDARA", "zuster": "SAUDARA", "neef": "KEMENAKAN", "oom": "KEMENAKAN"}
        for r in self.R:
            self.assertEqual(m[r["kin_term_source"]], r["route_class"], r["id"])

    def test_disputed_claim_kept_separate(self):
        self.assertEqual({r["id"] for r in self.R if r["claim_status"] == "KLAIM_DIBANTAH"}, {"RC004"})

    def test_log_has_decision_and_reason(self):
        self.assertGreaterEqual(len(self.G), 7)
        for g in self.G:
            self.assertIn(g["decision"], {"DISINGKIRKAN", "DICATAT"})
            self.assertTrue(g["reason"])

    def test_no_forbidden_words(self):
        for r in self.R:
            self.assertNotRegex((r["caveat"] + r["quote"]).lower(), r"(terbukti|dikonfirmasi|membuktikan)")


if __name__ == "__main__":
    unittest.main()
