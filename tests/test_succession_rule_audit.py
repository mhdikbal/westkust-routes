"""Audit atas pengumpulan pernyataan aturan peralihan (Neon, Tugas 16): tiga temuan.
python3 -B -m unittest tests.test_succession_rule_audit -v"""
import csv
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "research" / "adat_tree"


class SuccessionAudit(unittest.TestCase):
    def test_refers_to_existing_statements_and_vocab(self):
        ids = {r["id"]: r for r in csv.DictReader(open(D / "succession_rule_statements.csv", encoding="utf-8"))}
        A = list(csv.DictReader(open(D / "succession_rule_audit.csv", encoding="utf-8")))
        self.assertEqual({r["statement_id"] for r in A}, {"SR043", "SR021", "SR046"})
        for r in A:
            self.assertIn(r["statement_id"], ids)
            self.assertIn(r["issue"], {"BUKAN_PERALIHAN_GELAR", "JALUR_ANAK_TIDAK_TEGAS", "JALUR_CAMPUR"})
            self.assertTrue(r["explanation"] and r["handling"])


if __name__ == "__main__":
    unittest.main()
