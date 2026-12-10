"""Radja Ketjil (GM5 1688: 'zoon van panglima radja') dan Radja Kitchil (GM5 1691: 'sijn vader panglima radja'): pemegang per waktu dan dua sisi PARENT_CHILD
dari pernyataan sumber; tanpa tautan identitas lintas tahun, tanpa 'Quitchil'.
python3 -B -m unittest tests.test_radja_kitchil_kin -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
NEW = ["H:RADJA_KETJIL_1688", "H:RADJA_KITCHIL_1691", "H:PANGLIMA_RADJA_PADANG_1688", "H:PANGLIMA_RADJA_PADANG_1691"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Kitchil(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}

    def test_holders_and_quotes(self):
        for hid in NEW:
            x = self.h[hid]
            self.assertEqual((x["identity_status"], x["period"] in ("1688", "1691")), ("UNRESOLVED", True), hid)
            for e in x["evidence"]:
                self.assertEqual(e["locator"]["volume"], "GM05")
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        for hid in ("H:PANGLIMA_RADJA_PADANG_1688", "H:PANGLIMA_RADJA_PADANG_1691"):
            self.assertEqual((self.h[hid]["holder_kind"], self.h[hid]["title_line_id"]), ("TITLED_AT_TIME", "TITLE:PANGLIMA_RADJA_PADANG"))
        for hid in ("H:RADJA_KETJIL_1688", "H:RADJA_KITCHIL_1691"):
            self.assertEqual(self.h[hid]["holder_kind"], "NAMED_UNBOUND")

    def test_two_parent_child_edges_from_source(self):
        a = self.k["K:PANGLIMA_RADJA_RADJA_KETJIL_PARENT_CHILD_1688"]
        self.assertEqual((a["from_id"], a["to_id"], a["relation_type"], a["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1688", "H:RADJA_KETJIL_1688", "PARENT_CHILD", "zoon"))
        b = self.k["K:PANGLIMA_RADJA_RADJA_KITCHIL_PARENT_CHILD_1691"]
        self.assertEqual((b["from_id"], b["to_id"], b["relation_type"], b["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1691", "H:RADJA_KITCHIL_1691", "PARENT_CHILD", "vader"))
        for k in (a, b):
            self.assertTrue(k["attested_by_source"])
            self.assertIn("garis ayah", k["interpretation_caveat"])
            self.assertIn("zoon", k["interpretation_caveat"].lower() + "zoon")

    def test_no_cross_year_links_no_quitchil(self):
        for lk in self.s["holder_links"]:
            for hid in NEW:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
        for hid in NEW:
            self.assertNotRegex(self.h[hid]["note"], r"Quitchil[^.;]{0,25}(adalah|sama dengan|identik dengan)")
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")
        self.assertIn("tidak ditautkan", self.h["H:RADJA_KITCHIL_1691"]["note"].lower())
        self.assertIn("Tiku", self.h["H:PANGLIMA_RADJA_PADANG_1691"]["note"])


if __name__ == "__main__":
    unittest.main()
