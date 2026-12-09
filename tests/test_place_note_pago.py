"""place_note 'revier Pago' (DR1673): pernyataan asal-usul keturunan Siry Narra; pembacaan Sungai Pagu adalah USULAN
(CANDIDATE_READING), bukan glosa peneliti dan bukan temuan sumber; tidak pernah CONFIRMED.
python3 -B -m unittest tests.test_place_note_pago -v"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
VIZ = ROOT / "tools" / "adat_viz" / "data" / "viz_data.json"


def _n(s):
    return re.sub(r"\s+", "", s).lower()


class PlaceNotePago(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.pn = {p["place_note_id"]: p for p in cls.seed["place_notes"]}

    def test_candidate_reading_status_allowed_but_confirmed_never(self):
        self.assertIn("CANDIDATE_READING", S.GLOSS_STATUSES)                          # kosakata tetap ada walau catatan ini sudah naik
        self.assertEqual(S.validate(self.seed), [])
        bad = json.loads(json.dumps(self.seed))
        for p in bad["place_notes"]:
            if p["place_note_id"] == "PLACE:REVIER_PAGO":
                p["gloss_status"] = "CONFIRMED"
        self.assertTrue(any("CONFIRMED" in e or "E_HYPOTHESIS_CONFIRMED" in e for e in S.validate(bad)))

    def test_note_content(self):
        p = self.pn["PLACE:REVIER_PAGO"]
        self.assertEqual(p["gloss_status"], "HYPOTHESIS_RESEARCHER")                 # keputusan 2026-12-09 atas delegasi peneliti (memo opsi a)
        self.assertEqual(p["source_form"], "revier Pago")
        self.assertTrue(p["gloss"].startswith("Sungai Pagu (hipotesis peneliti"))
        self.assertIn("atas delegasi peneliti", p["note"])
        self.assertIn("2026-12-09", p["note"])
        self.assertIn("tidak pernah CONFIRMED", p["note"])
        self.assertIn("peneliti dapat membatalkan", p["note"])

    def test_quote_at_locator(self):
        ev = self.pn["PLACE:REVIER_PAGO"]["evidence"][0]
        loc = ev["locator"]
        f = ROOT / loc["file"]
        if not f.exists():
            self.skipTest("korpus tidak ada")
        L = f.read_text(encoding="utf-8").split("\n")
        seg = " ".join(L[int(loc["line_start"]) - 1:int(loc["line_end"])])
        self.assertIn(_n(ev["quote"]), _n(seg))
        self.assertEqual(loc["volume"], "DR1673")

    def test_viz_export_keeps_actual_status(self):
        v = json.loads(VIZ.read_text(encoding="utf-8"))
        pn = {p["id"]: p for p in v["place_notes"]}
        self.assertEqual(pn["PLACE:REVIER_PAGO"]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertEqual(pn["PLACE:COTTATENGA"]["status"], "HYPOTHESIS_RESEARCHER")
        ev = pn["PLACE:REVIER_PAGO"]["evidence"]
        self.assertTrue(ev and "revierPago" in re.sub(r"\s+", "", ev[0]["quote"]))      # panel menampilkan kutipan asli
        self.assertEqual(ev[0]["locator"]["volume"], "DR1673")
        dn = pn["PLACE:REVIER_PAGO"].get("decision_note", "")
        self.assertIn("atas delegasi peneliti", dn)                                   # jejak keputusan tampil di panel
        self.assertIn("peneliti dapat membatalkan", dn)
        self.assertNotIn("CONFIRMED", dn)
        self.assertEqual(pn["PLACE:COTTATENGA"].get("decision_note", ""), "")


if __name__ == "__main__":
    unittest.main()
