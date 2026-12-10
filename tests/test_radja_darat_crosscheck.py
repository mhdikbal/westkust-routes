"""Radja Darat: datou bandhara Padang 1705 (GM6; ayahnya memegang jabatan itu di bawah panglima lama), daftar Padang 1698 (CD4), 'Tuanku Raja Darat' pada silsilah UU Padang:
register uji silang (PERLU_UJI), satu pemegang pada benih, tanpa tautan identitas.
python3 -B -m unittest tests.test_radja_darat_crosscheck -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class RadjaDarat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = list(csv.DictReader(open(D / "radja_darat_crosscheck.csv", encoding="utf-8")))
        cls.by = {r["id"]: r for r in cls.R}
        cls.s = json.loads((D / "adat_tree_seed.json").read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}

    def test_shape_vocab_and_quotes(self):
        self.assertEqual(list(self.R[0]), ["id", "source", "locator", "year", "quote", "reading", "result", "caveat"])
        for r in self.R:
            self.assertIn(r["result"], {"SEJALAN", "BERBEDA", "PERLU_UJI", "TIDAK_ADA_PADANAN", "SUMBER"})
            f, rng = r["locator"].rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")]
            p = ROOT / f
            if p.exists():
                L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])
            self.assertNotRegex((r["reading"] + r["caveat"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama dengan|identik dengan)")

    def test_key_rows(self):
        self.assertIn("datou bandhara van Padang", self.by["RD01"]["quote"])
        self.assertIn("zijnen vader dat ampt", self.by["RD02"]["quote"])
        self.assertIn("Radja Darat", self.by["RD03"]["quote"])
        self.assertIn("Tuanku Raja Darat", self.by["RD04"]["quote"])
        self.assertEqual(self.by["RD05"]["result"], "PERLU_UJI")
        self.assertIn("Radja Mangsor", self.by["RD06"]["quote"])
        self.assertEqual(self.by["RD06"]["result"], "PERLU_UJI")

    def test_seed_holder_1705(self):
        x = self.h["H:RADJA_DARAT_BENDAHARA_PADANG_1705"]
        self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"], x["period"], x["polity"]), ("TITLED_AT_TIME", "TITLE:BENDAHARA", "UNRESOLVED", "1705", "PADANG"))
        self.assertEqual(x["evidence"][0]["locator"]["volume"], "GM06")
        self.assertIn("ayahnya", x["note"])
        self.assertIn("tidak ditautkan", x["note"].lower())
        for lk in self.s["holder_links"]:
            self.assertNotIn("H:RADJA_DARAT_BENDAHARA_PADANG_1705", (lk["a"], lk["b"]))
        for k in self.s["kin_edges"]:
            self.assertNotIn("H:RADJA_DARAT_BENDAHARA_PADANG_1705", (k["from_id"], k["to_id"]))


if __name__ == "__main__":
    unittest.main()
