"""Maharadja Nenda/Nanda, hoofdregent Priaman (1671, 1678, 1682, 1684, 1691): garis gelar dan lima pemegang pada waktu tertentu;
kesinambungan 1671-1691 hanya sebagai catatan editor GM; Radja Kitchil hanya usulan; tanpa tautan.
python3 -B -m unittest tests.test_maharadja_nenda_priaman -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
IDS = {"H:MAHARADJA_NENDA_PRIAMAN_1671": "1671", "H:MAHARADJA_NANDA_PRIAMAN_1678": "1678", "H:MAHARADJA_NENDA_PRIAMAN_1682": "1682", "H:MAHARADJA_NENDA_PRIAMAN_1684": "1684", "H:MAHARADJA_NANDA_PRIAMAN_1691": "1691"}


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Nenda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.s["title_lines"]}
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}

    def test_title_line(self):
        t = self.t["TITLE:MAHARADJA_NENDA_PRIAMAN"]
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False))
        for f in ("maradja Nenda", "Mharadja Nenda", "maharadja Nanda", "Macharadja Nanda"):
            self.assertIn(f, t["source_forms"])
        self.assertNotIn("researcher_gloss", t)

    def test_holders_and_quotes(self):
        for hid, yr in IDS.items():
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"], x["period"]), ("TITLED_AT_TIME", "TITLE:MAHARADJA_NENDA_PRIAMAN", "UNRESOLVED", yr), hid)
            for e in x["evidence"]:
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        self.assertEqual(self.h["H:MAHARADJA_NANDA_PRIAMAN_1691"]["evidence"][0]["locator"]["volume"], "GM05")
        self.assertGreaterEqual(len(self.h["H:MAHARADJA_NANDA_PRIAMAN_1691"]["evidence"]), 2)

    def test_1691_note_keeps_kitchil_as_proposal_and_editor_continuity(self):
        n = self.h["H:MAHARADJA_NANDA_PRIAMAN_1691"]["note"]
        self.assertIn("Radja Kitchil", n)
        self.assertIn("usulan", n.lower())
        self.assertIn("catatan editor", n.lower())
        self.assertIn("6 Desember 1671", n)

    def test_no_links_and_no_kitchil_holder(self):
        for lk in self.s["holder_links"]:
            for hid in IDS:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
        for k in self.s["kin_edges"]:
            self.assertNotIn(k["from_id"], IDS)
            self.assertNotIn(k["to_id"], IDS)
        self.assertFalse([h for h in self.h if "KITCHIL" in h and "PRIAMAN" in h])
        for hid in IDS:
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
