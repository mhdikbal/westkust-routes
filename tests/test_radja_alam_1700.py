"""Pergantian panglima radja Padang 1700 (GM6): pemegang yang wafat 2 Juni 1700 dan Radja Alam ('susters soon', menantu) dipilih provisional dengan persetujuan ponglous enam negeri;
satu sisi OTHER dari pernyataan sumber (bukan UNCLE_NEPHEW), tanpa tautan lintas tahun.
python3 -B -m unittest tests.test_radja_alam_1700 -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
NEW = ["H:PANGLIMA_RADJA_PADANG_1700", "H:RADJA_ALAM_PADANG_1700"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class RadjaAlam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}

    def test_holders_and_quotes(self):
        for hid in NEW:
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"], x["period"], x["polity"]), ("TITLED_AT_TIME", "TITLE:PANGLIMA_RADJA_PADANG", "UNRESOLVED", "1700", "PADANG"), hid)
            for e in x["evidence"]:
                self.assertEqual(e["locator"]["volume"], "GM06")
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        self.assertIn("2 Juni 1700", self.h["H:PANGLIMA_RADJA_PADANG_1700"]["note"])
        n = self.h["H:RADJA_ALAM_PADANG_1700"]["note"]
        for w in ("provisional", "Bajang", "Priaman", "menantu"):
            self.assertIn(w, n)

    def test_edge_other_not_uncle_nephew(self):
        k = self.k["K:PANGLIMA_RADJA_RADJA_ALAM_SUSTERS_SOON_1700"]
        self.assertEqual((k["from_id"], k["to_id"], k["relation_type"], k["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1700", "H:RADJA_ALAM_PADANG_1700", "OTHER", "susters soon"))
        self.assertIn("anak saudara perempuan", k["interpretation_caveat"])
        self.assertIn("menikah dengan putri", k["interpretation_caveat"])
        self.assertTrue(k["attested_by_source"])

    def test_no_cross_year_links(self):
        for lk in self.s["holder_links"]:
            for hid in NEW:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
        for hid in NEW:
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")
            self.assertIn("tidak ditautkan", self.h[hid]["note"].lower())


if __name__ == "__main__":
    unittest.main()
