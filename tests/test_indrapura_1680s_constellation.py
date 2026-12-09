"""Konstelasi Indrapura 1680-an: kutipan GM/DR/Tambo, penguasa perempuan (Radja Parampowan), pelarian ke Silebar, pencarian negatif.
python3 -B -m unittest tests.test_indrapura_1680s_constellation -v"""
import csv
import re
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
DB = ROOT / "outputs" / "corpus-index-v1" / "20261203T070816" / "corpus.sqlite"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Constellation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "indrapura_1680s_constellation.csv", encoding="utf-8")))
        cls.by = {r["id"]: r for r in cls.R}
        cls.N = list(csv.DictReader(open(D / "indrapura_1680s_negative_search.csv", encoding="utf-8")))

    def test_quotes_at_locator(self):
        for r in self.R:
            loc, rng = r["locator"].rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")]
            if loc.startswith("GM:"):
                if not DB.exists():
                    continue
                c = sqlite3.connect(str(DB))
                txt = " ".join(t for (t,) in c.execute("select text from lines where volume=? and line_no between ? and ? order by line_no", (loc[3:], a - 3, b + 3)))
            else:
                p = ROOT / loc
                if not p.exists():
                    continue
                txt = " ".join(p.read_text(encoding="utf-8").split("\n")[a - 3:b + 2])
            self.assertIn(_n(r["quote"]), _n(txt), r["id"])

    def test_female_ruler_and_silebar_rows(self):
        self.assertIn("Radja Parampowan", self.by["IC03"]["quote"])
        self.assertEqual(self.by["IC03"]["kind"], "TOKOH_PEREMPUAN")
        self.assertIn("Vorstin", self.by["IC04"]["quote"])
        self.assertIn("Sillebaar", self.by["IC06"]["quote"])
        self.assertIn("Radja Zakty", self.by["IC07"]["quote"])
        self.assertIn("tidak dinyatakan sama", self.by["IC05"]["reading"])

    def test_later_gm_chain_1689_1697(self):
        self.assertEqual([r["id"] for r in self.R][-10:], ["IC%d" % i for i in range(14, 24)])
        self.assertIn("Parampouan", self.by["IC17"]["quote"])
        self.assertIn("Keyserinne", self.by["IC18"]["quote"])
        self.assertIn("sustera", self.by["IC20"]["quote"])
        self.assertIn("Radja Passysier", self.by["IC22"]["quote"])
        self.assertIn("Parampoang", self.by["IC22"]["quote"])
        self.assertIn("tidak disamakan dengan Jang de Pertuan Minangkabau", self.by["IC06"]["reading"] + self.by["IC07"]["reading"])
        for i in range(14, 24):
            self.assertTrue(self.by["IC%d" % i]["locator"].startswith("docs/GM/GeneraleMissiven_5.md:"))

    def test_tambo_rows_are_symptoms(self):
        for r in self.R:
            if r["source"] == "TAMBO":
                self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI")
        self.assertIn("Putri Rakiyah", self.by["IC10"]["quote"])

    def test_negative_search_recomputes(self):
        srcs = {"tambo": ("docs/TAMBO INDERAPURA_2023.md", 435, 9371), "uu": ("docs/UndangAdatLembagaMinang.md", 206, 5058)}
        for r in self.N:
            f, a, b = srcs[r["source"]]
            p = ROOT / f
            if not p.exists():
                continue
            L = p.read_text(encoding="utf-8").split("\n")[a - 1:b]
            self.assertEqual(int(r["hit_count"]), sum(1 for l in L if re.search(r["search_term"], l, re.I)), (r["source"], r["search_term"]))
        z = {(r["source"], r["search_term"]) for r in self.N if r["hit_count"] == "0"}
        self.assertIn(("tambo", "Silebar"), z)
        self.assertIn(("tambo", "Parampuan"), z)

    def test_no_forbidden_words(self):
        for r in self.R:
            self.assertNotRegex((r["reading"] + r["caveat"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
