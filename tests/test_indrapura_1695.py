"""GM 1695: sultan yang melarikan diri (Mohammadsjah) menyerahkan kerajaan Indrapura kepada 'syn neeff Mansoersjah'.
Dua pemegang bernama, satu sisi kerabat OTHER ('neeff'); dua ejaan Mangsorsjah/Mansoersjah dicatat sebagai ejaan sumber; tanpa tautan identitas.
python3 -B -m unittest tests.test_indrapura_1695 -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Indrapura1695(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}

    def test_holders_and_quotes(self):
        for hid in ("H:SULTAN_MOHAMMADSJAH_1695", "H:SULTAN_MANSOERSJAH_1695"):
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["identity_status"], x["period"]), ("NAMED_UNBOUND", "UNRESOLVED", "1695"))
            e = x["evidence"][0]
            p = ROOT / e["locator"]["file"]
            if p.exists():
                L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), hid)

    def test_neeff_edge_is_other_and_one_term(self):
        k = self.k["K:MOHAMMADSJAH_MANSOERSJAH_NEEFF_1695"]
        self.assertEqual((k["from_id"], k["to_id"], k["relation_type"], k["kin_term_source"]), ("H:SULTAN_MOHAMMADSJAH_1695", "H:SULTAN_MANSOERSJAH_1695", "OTHER", "neeff"))
        self.assertIn("kemenakan atau keponakan", k["interpretation_caveat"])
        self.assertIn("neeff Mansoersjah", k["quote"])

    def test_spelling_both_forms_noted_without_identity_link(self):
        n = self.h["H:SULTAN_MANSOERSJAH_1695"]["note"]
        self.assertIn("Mangsorsjah", n)
        self.assertIn("surat yang sama", n)
        self.assertIn("tidak ditautkan", n.lower())
        for lk in self.s["holder_links"]:
            for hid in ("H:SULTAN_MANSOERSJAH_1695", "H:SULTAN_MOHAMMADSJAH_1695", "H:RADJA_MANGSOR_1692"):
                self.assertNotIn(hid, (lk["a"], lk["b"]))

    def test_no_forbidden_words(self):
        for hid in ("H:SULTAN_MOHAMMADSJAH_1695", "H:SULTAN_MANSOERSJAH_1695"):
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
