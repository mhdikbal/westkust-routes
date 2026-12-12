"""Radja Parampowan (GM 1688): garis gelar dan pemegang pada waktu itu; penguasa perempuan menurut GM; tanpa tautan, tanpa sisi kerabat.
python3 -B -m unittest tests.test_radja_parampowan -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Parampowan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.s["title_lines"]}["TITLE:RADJA_PARAMPOWAN"]
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}["H:RADJA_PARAMPOWAN_1688"]

    def test_title_line(self):
        t = self.t
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False))
        self.assertIn("Radja Parampowan", t["source_forms"])
        self.assertIn("Vorst Vrouw", t["note"])          # glosa editor GM
        self.assertIn("bukan nama diri", t["note"])
        g = t["researcher_gloss"]                        # glosa peneliti ditambahkan 12 Des 2026 (parampoan_1692_1717)
        self.assertEqual(g["status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("Raja Perempuan", g["gloss"])

    def test_holder_evidence_and_no_links(self):
        h = self.h
        self.assertEqual((h["holder_kind"], h["title_line_id"], h["identity_status"], h["period"]), ("TITLED_AT_TIME", "TITLE:RADJA_PARAMPOWAN", "UNRESOLVED", "1688"))
        e = h["evidence"][0]
        self.assertEqual(e["locator"]["volume"], "GM05")
        p = ROOT / e["locator"]["file"]
        if p.exists():
            L = p.read_text(encoding="utf-8").split("\n")
            self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])))
        for lk in self.s["holder_links"]:
            self.assertNotIn("H:RADJA_PARAMPOWAN_1688", (lk["a"], lk["b"]))
        for k in self.s["kin_edges"]:
            self.assertNotIn("H:RADJA_PARAMPOWAN_1688", (k["from_id"], k["to_id"]))

    def test_note_flags_not_same_as_panglima_radja_wife(self):
        self.assertIn("tidak dinyatakan sama", self.h["note"])


if __name__ == "__main__":
    unittest.main()
