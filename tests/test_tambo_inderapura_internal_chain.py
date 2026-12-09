"""Rantai suksesi internal Tambo Inderapura (29 pernyataan dibaca manual): kutipan pada baris, hubungan kerabat hanya yang dinyatakan,
pertentangan urutan dengan penanda era dicatat, tidak dijadikan kronologi dan tidak masuk benih.
python3 -B -m unittest tests.test_tambo_inderapura_internal_chain -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
TAMBO = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
DOC = (ROOT / "docs" / "peta-gejala-tambo-inderapura.md").read_text(encoding="utf-8")
COLS = ["id", "succession_id", "naskah_page", "md_line", "kind", "predecessor_as_written", "successor_as_written", "relation_stated", "era_markers", "quote", "caveat"]


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class InternalChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "tambo_inderapura_internal_chain.csv", encoding="utf-8", newline="") as fh:
            cls.R = list(csv.DictReader(fh))
        with open(D / "tambo_inderapura_succession_stated.csv", encoding="utf-8", newline="") as fh:
            cls.S = list(csv.DictReader(fh))
        cls.by = {r["succession_id"]: r for r in cls.R}
        cls.ind = [r for r in cls.R if r["kind"] == "INDERAPURA_SUKSESI"]

    def test_shape_and_coverage(self):
        self.assertEqual(list(self.R[0]), COLS)
        self.assertEqual([r["succession_id"] for r in self.R], [s["id"] for s in self.S])   # semua 29 pernyataan dibaca
        for r in self.R:
            self.assertIn("BUKAN kronologi", r["caveat"], r["id"])
            self.assertIn("bukan bukti", r["caveat"], r["id"])

    def test_quotes_on_lines(self):
        if not TAMBO.exists():
            self.skipTest("naskah tidak ada")
        L = TAMBO.read_text(encoding="utf-8").split("\n")
        for r in self.R:
            self.assertIn(_n(r["quote"]), _n(L[int(r["md_line"]) - 1]), r["id"])
            self.assertTrue(435 <= int(r["md_line"]) <= 9371, r["id"])

    def test_kin_terms_only_when_stated(self):
        rel = {r["succession_id"]: r["relation_stated"] for r in self.ind}
        self.assertTrue(rel["TS003"].startswith("mamak"))
        self.assertTrue(rel["TS004"].startswith("saudara"))
        self.assertTrue(rel["TS007"].startswith("anak"))
        stated = [k for k, v in rel.items() if not v.startswith("tidak dinyatakan")]
        self.assertEqual(sorted(stated), ["TS003", "TS004", "TS007", "TS024"])

    def test_era_markers_conflict_with_page_order(self):
        self.assertIn("Raffles", self.by["TS011"]["era_markers"])
        self.assertIn("1660", self.by["TS010"]["era_markers"])
        self.assertIn("1660", self.by["TS012"]["era_markers"])
        self.assertIn("kompeni Ulanda", self.by["TS015"]["era_markers"])
        for r in (self.by["TS020"], self.by["TS023"]):
            self.assertIn("regent", r["era_markers"])
        lines = {k: int(v["md_line"]) for k, v in self.by.items()}
        self.assertTrue(lines["TS010"] < lines["TS011"] < lines["TS012"] < lines["TS015"])   # urutan penyebutan pada naskah (TS011 dan TS012 satu halaman)

    def test_duplicates_flagged(self):
        for dup, orig in (("TS028", "TS013"), ("TS029", "TS019"), ("TS024", "TS023")):
            self.assertIn(orig, self.by[dup]["era_markers"])

    def test_document_numbers_and_no_confirmation(self):
        title = {"Muhammad Syah": 0, "Firman": 0, "lain": 0}
        for r in self.ind:
            s = r["successor_as_written"]
            title["Muhammad Syah" if ("Muhammad Syah" in s or "Muhammad Syak" in s) else ("Firman" if "Firman" in s else "lain")] += 1
        self.assertIn(f"{len(self.ind)} pergantian takhta Indrapura", DOC)
        self.assertIn(f"Muhammad Syah {title['Muhammad Syah']}, Firman Syah {title['Firman']}, lain {title['lain']}", DOC)
        self.assertNotRegex(DOC.lower(), r"\b(terbukti|dikonfirmasi|membuktikan)\b")


if __name__ == "__main__":
    unittest.main()
