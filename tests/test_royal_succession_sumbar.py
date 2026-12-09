"""Subset Sumatra Barat dari Bagian 11 hanya deskriptif (n=3): merujuk baris yang ada, tidak mengklaim pola.
python3 -B -m unittest tests.test_royal_succession_sumbar -v"""
import csv
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "research" / "adat_tree"


class Sumbar(unittest.TestCase):
    def test_rows_exist_and_descriptive_only(self):
        src = {r["id"] for f in ("royal_succession_statements_dr.csv", "royal_succession_statements_cd.csv") for r in csv.DictReader(open(D / f, encoding="utf-8"))}
        A = list(csv.DictReader(open(D / "royal_succession_sumbar_descriptive.csv", encoding="utf-8")))
        self.assertEqual([r["statement_id"] for r in A], ["RD003", "RD012", "RD017"])
        for r in A:
            self.assertIn(r["statement_id"], src)
            self.assertIn("bukan uji", r["caveat"])


if __name__ == "__main__":
    unittest.main()
