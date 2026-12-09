"""Konteks nama 'Ahmad Syah' di sumber: kutipan persis; identitas tidak disatukan.
python3 -B -m unittest tests.test_ahmad_syah_contexts"""
import csv, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]
SRC = {"DR1666-1667": "docs/DR/DR1666-1667.md", "DR1679": "docs/DR/DR1679.md", "DR1680": "docs/DR/DR1680.md", "DR1681": "docs/DR/DR1681.md",
       "CD2": "docs/cd/CD2.md", "CD3": "docs/cd/CD3.md", "CD6": "docs/cd/CD6.md"}
class T(unittest.TestCase):
    def setUp(self):
        for rel in SRC.values():
            if not (R / rel).exists():
                self.skipTest("korpus tidak dilacak git dan tidak ada: " + rel)

    def test_quotes_exact_and_no_identity_merge(self):
        rows = list(csv.DictReader(open(R / "data/research/adat_tree/ahmad_syah_contexts.csv", newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 13)
        cache = {}
        for r in rows:
            ln = cache.setdefault(r["volume"], (R / SRC[r["volume"]]).read_text(encoding="utf-8").split("\n"))
            self.assertIn(r["quote"], ln[int(r["line"]) - 1], r["id"])
        ctx = {r["context"] for r in rows}
        self.assertTrue({"INDRAGIRI_1664", "BAYANG", "MINANGKABAU_1679", "MINANGKABAU_1680", "MINANGKABAU_1669", "MINANGKABAU_1667"} <= ctx)
        self.assertNotIn("SAME", " ".join(r["note"] for r in rows).upper().split())
        self.assertIn("Califatoela", " ".join(r["form_as_written"] + r["quote"] for r in rows))        # AS13: nama yang disebut komandan Hurdt 1679
        self.assertTrue(any("vassael" in r["note"].lower() or "vasal" in r["note"].lower() for r in rows))     # tidak ada klaim 'sama orang'
if __name__ == "__main__":
    unittest.main()
