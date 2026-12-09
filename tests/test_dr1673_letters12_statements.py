"""Pernyataan surat ke-1 dan ke-2 raja-raja Indrapura (DR1673, 20 Juni 1673, L7990-8237):
kutipan terverifikasi pada baris tanpa baris tabel '|', penanda in_seed sesuai benih,
source_note memuat konteks 3 brieven + pernyataan satu pihak + penanda surat 1/2,
istilah kerabat Belanda dicatat apa adanya tanpa sisi kerabat baru, dan tidak ada klaim identitas.
python3 -B -m unittest tests.test_dr1673_letters12_statements -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "dr1673_letters12_statements.csv"
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
COLS = ["id", "topic", "file", "line_start", "line_end", "quote", "in_seed", "source_note", "claim"]


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class Dr1673Letters12(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))

    def test_shape_and_ids(self):
        self.assertTrue(10 <= len(self.rows) <= 20, f"harus 10-20 pernyataan, dapat {len(self.rows)}")
        self.assertEqual(list(self.rows[0]), COLS)
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(set(ids)), len(ids))
        for r in self.rows:
            self.assertRegex(r["id"], r"^L12-\d{2}$", r["id"])
            self.assertEqual(r["file"], "docs/DR/DR1673.md", r["id"])
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(7990 <= a <= b <= 8237, (r["id"], a, b))
            self.assertNotIn("|", r["quote"], r["id"])
            self.assertNotIn("\n", r["quote"], r["id"])
            self.assertIn(r["in_seed"], ("ya", "tidak"), r["id"])

    def test_source_notes_and_no_identity_claims(self):
        has_s1 = False
        has_s2 = False
        for r in self.rows:
            sn = r["source_note"].lower()
            self.assertIn("pernyataan satu pihak", sn, r["id"])
            self.assertIn("3 brieven", sn, r["id"])
            is_s1 = "surat ke-1" in sn
            is_s2 = "surat ke-2" in sn
            self.assertTrue(is_s1 or is_s2, f"harus menyebut surat ke-1 atau surat ke-2: {r['id']}")
            has_s1 = has_s1 or is_s1
            has_s2 = has_s2 or is_s2
            self.assertNotRegex(r["claim"].lower(), r"(adalah orang yang sama|identik dengan|berasal dari|diturunkan|meniru)", r["id"])
        self.assertTrue(has_s1 and has_s2, "harus mencakup pernyataan dari surat ke-1 dan surat ke-2")

    def test_quotes_verified_at_locator_and_no_table_rows(self):
        p = ROOT / "docs/DR/DR1673.md"
        if not p.exists():
            self.skipTest("korpus DR1673 tidak ada")
        L = p.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            seg_lines = L[a - 1:b]
            for ln in seg_lines:
                self.assertNotIn("|", ln, f"hindari baris tabel '|' untuk {r['id']}: {ln}")
            self.assertIn(_n(r["quote"]), _n(" ".join(seg_lines)), r["id"])

    def test_in_seed_flag_matches_seed_locators(self):
        loc = []
        for k in ("holders", "structures", "seats", "place_notes", "alias_statements"):
            for x in self.seed.get(k, []):
                for e in x.get("evidence") or []:
                    if e["locator"].get("volume") == "DR1673":
                        loc.append((int(e["locator"]["line_start"]), int(e["locator"]["line_end"])))
        for k in self.seed["kin_edges"] + self.seed.get("structure_edges", []):
            if k["locator"].get("volume") == "DR1673":
                loc.append((int(k["locator"]["line_start"]), int(k["locator"]["line_end"])))
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            want = "ya" if any(s <= b and a <= e for s, e in loc) else "tidak"
            self.assertEqual(r["in_seed"], want, (r["id"], a, b, want))


if __name__ == "__main__":
    unittest.main()
