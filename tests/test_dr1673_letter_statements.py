"""Pernyataan surat raja-raja Indrapura (DR1673, 20-21 Juni 1673) yang belum ada di benih: kutipan ada di baris, sumber diberi label
pernyataan satu pihak, istilah kerabat tidak dijadikan sisi, tidak ada klaim identitas.
python3 -B -m unittest tests.test_dr1673_letter_statements -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "dr1673_letter_statements.csv"
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
COLS = ["id", "topic", "file", "line_start", "line_end", "quote", "in_seed", "source_note", "claim"]


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class Dr1673Letter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))

    def test_shape(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        for r in self.rows:
            self.assertIn("pernyataan satu pihak", r["source_note"])
            self.assertEqual(r["file"], "docs/DR/DR1673.md")

    def test_quotes_at_locator(self):
        p = ROOT / self.rows[0]["file"]
        if not p.exists():
            self.skipTest("korpus tidak ada")
        L = p.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_in_seed_flag_matches_seed(self):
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
            self.assertEqual(r["in_seed"], "ya" if any(s <= b and a <= e for s, e in loc) else "tidak", r["id"])

    def test_oom_not_made_a_kin_edge_and_no_identity_claims(self):
        dl08 = next(r for r in self.rows if r["id"] == "DL08")
        self.assertIn("tidak dijadikan sisi kerabat", dl08["claim"])
        self.assertFalse([k for k in self.seed["kin_edges"] if "ZEYCHIE" in k["edge_id"].upper() or "QUITCHIL" in k["edge_id"].upper()])
        for r in self.rows:
            self.assertNotRegex(r["claim"].lower(), r"(adalah orang yang sama|identik dengan)", r["id"])

    def test_sender_identified_and_history_in_third_letter(self):
        by = {r["id"]: r for r in self.rows}
        self.assertIn("Koninck van Indrapoura", by["DL12"]["quote"])
        self.assertIn("Sulthan Mahometsia", by["DL13"]["quote"])
        for r in self.rows:
            self.assertIn("3de BRIEF", r["source_note"])
            self.assertIn("pernyataan satu pihak", r["source_note"])
        self.assertGreaterEqual(len(self.rows), 16)
        self.assertIn("Manangcabo", by["DL15"]["quote"])
        self.assertIn("tribuyt", by["DL16"]["quote"])

    def test_pago_note_has_zongipago_evidence_and_status_after_decision(self):
        pn = {p["place_note_id"]: p for p in self.seed["place_notes"]}["PLACE:REVIER_PAGO"]
        self.assertEqual(pn["gloss_status"], "HYPOTHESIS_RESEARCHER")
        self.assertTrue(any("Zongipago" in e["quote"] for e in pn["evidence"]))
        self.assertGreaterEqual(len(pn["evidence"]), 3)


if __name__ == "__main__":
    unittest.main()
