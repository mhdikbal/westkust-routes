"""Bukti tambahan dari surat ke-1/ke-2 DR1673 untuk pemegang yang SUDAH ada di benih (Radja Besaer, Radja Poety, Radja Malaforcha):
tidak menambah pemegang atau sisi kerabat; kutipan ada di baris.
python3 -B -m unittest tests.test_dr1673_holder_evidence -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
WANT = {
    "H:RADJA_BESAER_1673": "in geen andere huysen woonen of eeten, als in het huys van Radja Malaforcha",
    "H:POETY_INDRAPURA_1673": "welcke in 'tgevecht is gebleven",
    "H:RADJA_MALAFARCHA_1673": "tot gouverneur op Indrapoera om de thollen te ontfangen gemaeckt",
}


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class HolderEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}

    def test_extra_evidence_present(self):
        for hid, q in WANT.items():
            quotes = [e["quote"] for e in self.h[hid]["evidence"]]
            self.assertTrue(any(_n(q) in _n(x) for x in quotes), hid)
            self.assertGreaterEqual(len(quotes), 2, hid)

    def test_holder_count_and_no_new_kin_edges(self):
        self.assertEqual(len(self.seed["holders"]), 428)          # +12 lapisan jabatan Aceh (add_aceh_office_1633_1707; 9 pemegang titled + 3 EUROPEAN_BESTOWED) | 78 + 4 pengirim/pembawa surat Indrapura (test_indrapura_royals_1673) + 36 pemegang Padang 1700-1715 + 15 pemegang pesisir 1700-1712 + 102 pemegang 1700-1790 dari tugas 37 + 6 pemegang wilayah dari tugas 38 + 8 pemegang borgtocht Cambang dan Indrapura 1682 + 71 pemegang jabatan kolektif 1700-1790 (2026-12-10)
        self.assertEqual(len(self.seed["kin_edges"]), 54)  # 36 lama + 7 dari add_kin_1700_1790 (modul pemegang ini tidak menambah sisi)
        for h in self.h.values():
            self.assertEqual(h["identity_status"], "UNRESOLVED")

    def test_quotes_at_locator(self):
        f = ROOT / "docs/DR/DR1673.md"
        if not f.exists():
            self.skipTest("korpus tidak ada")
        L = f.read_text(encoding="utf-8").split("\n")
        for hid in WANT:
            for e in self.h[hid]["evidence"]:
                a, b = int(e["locator"]["line_start"]), int(e["locator"]["line_end"])
                self.assertIn(_n(e["quote"]), _n(" ".join(L[a - 1:b])), hid)


if __name__ == "__main__":
    unittest.main()
