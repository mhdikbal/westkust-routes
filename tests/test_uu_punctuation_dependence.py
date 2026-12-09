"""Ketergantungan 13 pembacaan arah pada tanda baca transliterator (naskah tanpa tanda baca).
python3 -B -m unittest tests.test_uu_punctuation_dependence -v"""
import csv
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "research" / "adat_tree"


class PunctuationDependence(unittest.TestCase):
    def test_covers_all_direction_rows(self):
        dire = {r["statement_id"]: r["direction"] for r in csv.DictReader(open(D / "uu_padang_kinship_direction.csv", encoding="utf-8"))}
        T = list(csv.DictReader(open(D / "uu_padang_kinship_punctuation_dependence.csv", encoding="utf-8")))
        self.assertEqual({r["statement_id"] for r in T}, set(dire))
        for r in T:
            self.assertEqual(r["direction"], dire[r["statement_id"]])
            self.assertIn(r["dependence"], {"BERGANTUNG_TANDA_BACA_TRANSLITERATOR", "ADA_PENANDA_NASKAH"})
            self.assertIn("komunikasi pribadi", r["note"])
            if r["editor_markers_in_quote"]:
                self.assertEqual(r["dependence"], "ADA_PENANDA_NASKAH")


if __name__ == "__main__":
    unittest.main()
