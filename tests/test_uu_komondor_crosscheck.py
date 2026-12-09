"""Uji silang daftar komondor UU Adat Lembaga (1660-an) dengan DR: kutipan pada baris, urutan Verspreet-Pits-Hurt sejalan tetapi tahun dipadatkan,
kecocokan nama fonetis bukan bukti.
python3 -B -m unittest tests.test_uu_komondor_crosscheck -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
COLS = ["id", "manuscript_id", "manuscript_name", "manuscript_year", "manuscript_lines", "manuscript_quote", "corpus_evidence", "corpus_quote", "result", "note", "caveat"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "")).lower()


class KomondorCrosscheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "uu_komondor_crosscheck_1660s.csv", encoding="utf-8", newline="") as fh:
            cls.R = list(csv.DictReader(fh))
        with open(D / "uu_adat_lembaga_komondor_list.csv", encoding="utf-8", newline="") as fh:
            cls.KL = {r["id"]: r for r in csv.DictReader(fh)}
        cls.by = {r["id"]: r for r in cls.R}

    def test_shape_vocab_and_links_to_list(self):
        self.assertEqual(list(self.R[0]), COLS)
        for r in self.R:
            self.assertIn(r["result"], {"SEJALAN", "BERBEDA", "PERLU_UJI", "TIDAK_ADA_PADANAN"}, r["id"])
            self.assertIn("bukan bukti", r["caveat"], r["id"])
            self.assertIn(r["manuscript_id"], self.KL, r["id"])
            self.assertEqual(r["manuscript_name"], self.KL[r["manuscript_id"]]["name_as_written"], r["id"])

    def test_corpus_quotes_at_locator(self):
        for r in self.R:
            if not r["corpus_evidence"]:
                continue
            f, lines = r["corpus_evidence"].rsplit(":", 1)
            if f.startswith("GM:"):
                self._check_gm(r, f[3:], lines)
                continue
            p = ROOT / f
            if not p.exists():
                continue
            a, b = [int(x) for x in lines.split("-")]
            L = p.read_text(encoding="utf-8").split("\n")
            self.assertIn(_n(r["corpus_quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def _check_gm(self, r, volume, lines):
        import sqlite3
        db = ROOT / "outputs" / "corpus-index-v1" / "20261203T070816" / "corpus.sqlite"
        if not db.exists():
            return
        a, b = [int(x) for x in lines.split("-")]
        c = sqlite3.connect(str(db))
        txt = " ".join(t for (t,) in c.execute("select text from lines where corpus='GM' and volume=? and line_no between ? and ? order by line_no", (volume, a, b)))
        self.assertIn(_n(r["corpus_quote"]), _n(txt), r["id"])

    def test_1700s_cd4_rows(self):
        self.assertEqual((self.by["KC18"]["result"], self.by["KC19"]["result"], self.by["KC20"]["result"]), ("SEJALAN", "PERLU_UJI", "SEJALAN"))
        self.assertIn("Cornelis de Heyde", self.by["KC20"]["corpus_quote"])
        self.assertIn("tidak independen dari DR", self.by["KC18"]["caveat"])

    def test_buyk_row(self):
        self.assertEqual(self.by["KC21"]["result"], "PERLU_UJI")
        self.assertIn("Emond Buyk", self.by["KC21"]["corpus_quote"])
        self.assertIn("selisih tiga tahun", self.by["KC21"]["note"])

    def test_gm_rows(self):
        self.assertEqual(self.by["KC16"]["result"], "BERBEDA")
        self.assertEqual(self.by["KC17"]["result"], "PERLU_UJI")
        self.assertIn("tidak independen dari DR/CD", self.by["KC16"]["caveat"])

    def test_order_agrees_but_years_compressed(self):
        self.assertEqual(self.by["KC03"]["result"], "SEJALAN")       # Ibrahim ~ Verspreet
        self.assertEqual(self.by["KC04"]["result"], "SEJALAN")       # Pits 1667
        self.assertEqual(self.by["KC06"]["result"], "BERBEDA")       # Hurt: tahun berbeda
        self.assertIn("URUTAN Verspreet, Pits, Hurt sejalan", self.by["KC06"]["note"])
        self.assertIn("sepuluh tahun tidak digambarkan", self.by["KC05"]["note"])
        self.assertIn("DR1677", self.by["KC05"]["corpus_evidence"])
        self.assertIn("DR1678", self.by["KC06"]["corpus_evidence"])

    def test_later_period_cd_rows(self):
        self.assertEqual([r["id"] for r in self.R], ["KC%02d" % i for i in range(1, 22)])
        for i in ("KC08", "KC09", "KC12", "KC13"):
            self.assertEqual(self.by[i]["result"], "SEJALAN", i)
        self.assertEqual(self.by["KC15"]["result"], "BERBEDA")
        self.assertIn("mungkin orang lain", self.by["KC15"]["note"])
        for i in ("KC08", "KC09", "KC10", "KC11", "KC12", "KC13", "KC14", "KC15"):
            self.assertTrue(self.by[i]["corpus_evidence"].startswith("docs/cd/CD"), i)

    def test_no_confirmation_language(self):
        for r in self.R:
            self.assertNotRegex(r["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama)", r["id"])
        self.assertIn("hasil negatif bukan bukti keliru", self.by["KC02"]["note"])


if __name__ == "__main__":
    unittest.main()
