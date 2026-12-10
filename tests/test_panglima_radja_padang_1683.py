"""Panglima Radja Padang 1683 (GM4 19 Maret 1683) dan saudara tuanya Dato Bandhara: pemegang baru dan satu sisi SIBLING dari pernyataan sumber;
tanpa rantai bersyarat ke Quitchil atau Radja Bandara Indrapura.
python3 -B -m unittest tests.test_panglima_radja_padang_1683 -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class PanglimaRadja1683(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.s["title_lines"]}
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}

    def test_title_and_holder(self):
        t = self.t["TITLE:PANGLIMA_RADJA_PADANG"]
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False))
        self.assertIn("Panglima Radja", t["source_forms"])
        self.assertNotIn("researcher_gloss", t)
        h = self.h["H:PANGLIMA_RADJA_PADANG_1683"]
        self.assertEqual((h["holder_kind"], h["title_line_id"], h["identity_status"], h["period"]), ("TITLED_AT_TIME", "TITLE:PANGLIMA_RADJA_PADANG", "UNRESOLVED", "1683"))
        e = h["evidence"][0]
        self.assertEqual(e["locator"]["volume"], "GM04")
        p = ROOT / e["locator"]["file"]
        if p.exists():
            L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
            self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])))

    def test_sibling_edge_from_source_statement(self):
        k = self.k["K:PANGLIMA_RADJA_BENDAHARA_PADANG_SIBLING_1683"]
        self.assertEqual((k["from_id"], k["to_id"], k["relation_type"], k["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1683", "H:BENDAHARA_PADANG_1683", "SIBLING", "ouder broeder"))
        self.assertTrue(k["attested_by_source"])
        self.assertIn("lebih tua", k["interpretation_caveat"])
        self.assertIn("tidak menentukan", k["interpretation_caveat"])
        self.assertIn("ouder broeder", k["quote"])

    def test_no_conditional_chain_and_no_links(self):
        for hid in ("H:PANGLIMA_RADJA_PADANG_1683",):
            for lk in self.s["holder_links"]:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
            self.assertNotRegex(self.h[hid]["note"], r"Quitchil")
        for k in self.s["kin_edges"]:
            if "PANGLIMA_RADJA_PADANG_1683" in (k["from_id"], k["to_id"]):
                self.assertEqual(k["edge_id"], "K:PANGLIMA_RADJA_BENDAHARA_PADANG_SIBLING_1683")

    def test_no_forbidden_words(self):
        self.assertNotRegex(self.h["H:PANGLIMA_RADJA_PADANG_1683"]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
