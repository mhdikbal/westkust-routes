"""Raja-raja Indrapura pada surat DR1673 (Seleman, Mansourcha, Ziridie Wamacha Radje, Radja Macotta) dan catatan hipotesis rantai Bandara:
glosa peneliti berlabel hipotesis (tanda tanya dipertahankan), tautan hanya dua pasangan kandidat sempit, rantai Bandara bukan sisi kerabat.
python3 -B -m unittest tests.test_indrapura_royals_1673 -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
IDS = {
    "H:RADJA_SELEMAN_1673": ("Radja Seleman", "Raja Sulaiman"),
    "H:RADJA_MANSOURCHA_1673": ("Radja Mansourcha", "Raja Mansursyah"),
    "H:ZIRIDIE_WAMACHA_RADJE_1673": ("Ziridie Wamacha Radje", "Ziridie(?) Warmansyah Radja"),
    "H:RADJA_MACOTTA_1673": ("Radja Macotta", "Radja Makuto?"),
}


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class IndrapuraRoyals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}

    def test_four_holders_with_researcher_glosses_labeled_hypothesis(self):
        for hid, (form, gloss) in IDS.items():
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["polity"], x["identity_status"], x["period"]), ("NAMED_UNBOUND", "INDRAPURA", "UNRESOLVED", "1673"))
            self.assertIsNone(x.get("title_line_id"))
            self.assertIn(form, x["source_form"])
            self.assertIn(gloss, x["note"])                                  # glosa peneliti persis, tanda tanya dipertahankan
            self.assertIn("hipotesis peneliti", x["note"].lower())
            self.assertIn("bukan temuan sumber", x["note"].lower())
            self.assertIn("2026-12-09", x["note"])
            self.assertEqual(x["evidence"][0]["locator"]["volume"], "DR1673")

    def test_quotes_at_locator(self):
        f = ROOT / "docs/DR/DR1673.md"
        if not f.exists():
            self.skipTest("korpus tidak ada")
        L = f.read_text(encoding="utf-8").split("\n")
        for hid in IDS:
            for e in self.h[hid]["evidence"]:
                a, b = int(e["locator"]["line_start"]), int(e["locator"]["line_end"])
                self.assertIn(_n(e["quote"]), _n(" ".join(L[a - 1:b])), hid)

    def test_narrow_candidate_links_only(self):
        # keputusan 2026-12-09 atas delegasi peneliti (memo opsi a): hanya dua pasangan berglosa peneliti pada kelompok raja Indrapura
        links = [l for l in self.seed["holder_links"] if l["a"] in IDS or l["b"] in IDS]
        pairs = {frozenset((l["a"], l["b"])) for l in links}
        self.assertEqual(pairs, {frozenset(("H:RADJA_SULEMAN_1667", "H:RADJA_SELEMAN_1673")),
                                 frozenset(("H:RADJA_MANSOR_CHIA_1663", "H:RADJA_MANSOURCHA_1673"))})
        for l in links:
            self.assertEqual((l["link_type"], l["status"]), ("POSSIBLE_SAME_HOLDER", "CANDIDATE"))
            self.assertIn("sumber tidak menyatakan satu orang", l["basis"])
        for hid in ("H:RADJA_SELEMAN_1673", "H:RADJA_MANSOURCHA_1673"):
            self.assertIn("KANDIDAT saja", self.h[hid]["note"])
            self.assertNotIn("TIDAK ditautkan", self.h[hid]["note"])
            self.assertEqual(self.h[hid]["identity_status"], "UNRESOLVED")
        banned = [frozenset(("H:SULTHAN_MAHOMETSIA_1673", "H:SULTHAN_MONGHAMETSA_1667")), frozenset(("H:RADJA_MALAFARCHA_1673", "H:RADJA_MALASHARSA_1667"))]
        got = {frozenset((l["a"], l["b"])) for l in self.seed["holder_links"]}
        for b in banned:
            self.assertNotIn(b, got)
        for hid in ("H:SULTHAN_MONGHAMETSA_1667", "H:RADJA_MALASHARSA_1667"):          # larangan tetap
            self.assertFalse(any(hid in pr for pr in got), hid)

    def test_bandara_chain_note_is_hypothesis_not_kin_edge(self):
        for hid in ("H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673", "H:BENDAHARA_PADANG_1683"):
            n = self.h[hid]["note"]
            self.assertIn("usulan asisten riset", n.lower(), hid)
            self.assertIn("bukan sisi kerabat", n.lower(), hid)
            self.assertIn("Quitchil", n, hid)
        # Satu-satunya sisi yang boleh menyentuh Bendahara Padang 1683: SIBLING dari pernyataan GM4 langsung
        # ("sijn ouder broeder Dato Bandhara"), bukan dari rantai bersyarat Quitchil / Radja Bandara (2026-12-10).
        allowed = {"K:PANGLIMA_RADJA_BENDAHARA_PADANG_SIBLING_1683"}
        for k in self.seed["kin_edges"]:
            for hid in ("H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673", "H:BENDAHARA_PADANG_1683"):
                if hid == "H:BENDAHARA_PADANG_1683" and k["edge_id"] in allowed:
                    self.assertEqual((k["relation_type"], k["locator"]["volume"]), ("SIBLING", "GM04"))
                    continue
                self.assertNotIn(hid, (k["from_id"], k["to_id"]))

    def test_counts(self):
        self.assertEqual(len(self.seed["holders"]), 409)   # +12 lapisan jabatan Aceh (add_aceh_office_1633_1707) | 82 + 3 pemegang Panglima Tsiaya/Taya/Tsjaja Radja (2026-12-09) + 36 pemegang Padang 1700-1715 + 15 pemegang pesisir 1700-1712 + 102 pemegang 1700-1790 dari tugas 37 + 6 pemegang wilayah dari tugas 38 + 8 pemegang borgtocht Cambang dan Indrapura 1682 + 71 pemegang jabatan kolektif 1700-1790 (2026-12-10)


if __name__ == "__main__":
    unittest.main()
