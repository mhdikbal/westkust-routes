"""Radja Ebraim, anak kedua Panglima Radja Padang, wakil di Tiku (CD3 1684; GM5 1695): pemegang per waktu, dua sisi PARENT_CHILD dari pernyataan sumber,
dan alias satu dokumen 'Setongel alias Radja Kitchil' (CD4 1693, Batahan); tanpa tautan lintas dokumen, tanpa penyatuan dengan Radja Ibrahim Priaman atau Radja Kitchil 1691.
python3 -B -m unittest tests.test_radja_ebraim_tiku -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
NEW = ["H:RADJA_EBRAIM_TIKU_1684", "H:RADJA_EBRAHIM_TIKU_1695", "H:PANGLIMA_RADJA_PADANG_1684", "H:PANGLIMA_RADJA_PADANG_1695", "H:SETONGEL_BATAHAN_1693"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Ebraim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}
        cls.al = {x["alias_id"]: x for x in cls.s["alias_statements"]}

    def test_holders_and_quotes(self):
        for hid in NEW:
            x = self.h[hid]
            self.assertEqual(x["identity_status"], "UNRESOLVED", hid)
            for e in x["evidence"]:
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        for hid in ("H:PANGLIMA_RADJA_PADANG_1684", "H:PANGLIMA_RADJA_PADANG_1695"):
            self.assertEqual((self.h[hid]["holder_kind"], self.h[hid]["title_line_id"]), ("TITLED_AT_TIME", "TITLE:PANGLIMA_RADJA_PADANG"))
        for hid in ("H:RADJA_EBRAIM_TIKU_1684", "H:RADJA_EBRAHIM_TIKU_1695", "H:SETONGEL_BATAHAN_1693"):
            self.assertEqual(self.h[hid]["holder_kind"], "NAMED_UNBOUND")
        self.assertIn("Tiku", self.h["H:RADJA_EBRAIM_TIKU_1684"]["place_hint"])
        self.assertEqual(self.h["H:RADJA_EBRAIM_TIKU_1684"]["evidence"][0]["locator"]["volume"], "CD3")
        self.assertEqual(self.h["H:RADJA_EBRAHIM_TIKU_1695"]["evidence"][0]["locator"]["volume"], "GM05")

    def test_edges(self):
        a = self.k["K:PANGLIMA_RADJA_RADJA_EBRAIM_PARENT_CHILD_1684"]
        self.assertEqual((a["from_id"], a["to_id"], a["relation_type"], a["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1684", "H:RADJA_EBRAIM_TIKU_1684", "PARENT_CHILD", "tweede soon"))
        b = self.k["K:PANGLIMA_RADJA_RADJA_EBRAHIM_PARENT_CHILD_1695"]
        self.assertEqual((b["from_id"], b["to_id"], b["relation_type"], b["kin_term_source"]), ("H:PANGLIMA_RADJA_PADANG_1695", "H:RADJA_EBRAHIM_TIKU_1695", "PARENT_CHILD", "zoon"))
        for k in (a, b):
            self.assertTrue(k["attested_by_source"])
            self.assertIn("garis ayah", k["interpretation_caveat"])

    def test_alias_is_single_document_and_ambiguous_list_noted(self):
        al = self.al["AL:SETONGEL_RADJA_KITCHIL_BATAHAN_1693"]
        self.assertEqual((al["holder_id"], al["scope"]), ("H:SETONGEL_BATAHAN_1693", "HOLDER_AT_TIME"))
        self.assertEqual(set(al["alias_forms"]), {"Setongel", "Radja Kitchil"})
        self.assertIn("Radja Katiep", al["note"])
        self.assertIn("tidak disamakan dengan Radja Kitchil 1691", al["note"])

    def test_no_cross_links_and_no_merging_ibrahim_priaman(self):
        for lk in self.s["holder_links"]:
            for hid in NEW:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
        for hid in ("H:RADJA_EBRAIM_TIKU_1684", "H:RADJA_EBRAHIM_TIKU_1695"):
            n = self.h[hid]["note"]
            self.assertIn("Radja Ibrahim", n)
            self.assertIn("tidak disamakan", n.lower())
            self.assertNotRegex(n.lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
