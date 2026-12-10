"""Garis gelar tommongon/tumenggung pesisir utara (Priaman, Baros): pemegang Catip Moeda (Priaman 1676, GM4) dan tommongon tanpa nama (Baros 1679, CD3);
tanpa tautan, tanpa hubungan dengan 'Raddeen Tamonggon' 1781.
python3 -B -m unittest tests.test_tommongon_title -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Tommongon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.s["title_lines"]}["TITLE:TOMMONGON_PESISIR_UTARA"]
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}

    def test_title_line(self):
        t = self.t
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"], t["multi_polity"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False, True))
        for f in ("tommongon", "tommagon", "tumenggung"):
            self.assertIn(f, t["source_forms"])
        self.assertNotIn("researcher_gloss", t)
        self.assertIn("Raddeen Tamonggon", t["note"])        # catatan: tidak disamakan

    def test_holders_and_quotes(self):
        for hid, vol in (("H:CATIP_MOEDA_PRIAMAN_1676", "GM04"), ("H:TOMMONGON_BAROS_1679", "CD3")):
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"]), ("TITLED_AT_TIME", "TITLE:TOMMONGON_PESISIR_UTARA", "UNRESOLVED"), hid)
            for e in x["evidence"]:
                self.assertEqual(e["locator"]["volume"], vol)
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        self.assertGreaterEqual(len(self.h["H:CATIP_MOEDA_PRIAMAN_1676"]["evidence"]), 2)       # teks surat + catatan editor
        self.assertEqual(self.h["H:CATIP_MOEDA_PRIAMAN_1676"]["period"], "1676")
        self.assertEqual(self.h["H:TOMMONGON_BAROS_1679"]["period"], "1679")

    def test_no_links_no_kin(self):
        for hid in ("H:CATIP_MOEDA_PRIAMAN_1676", "H:TOMMONGON_BAROS_1679"):
            for lk in self.s["holder_links"]:
                self.assertNotIn(hid, (lk["a"], lk["b"]))
            for k in self.s["kin_edges"]:
                self.assertNotIn(hid, (k["from_id"], k["to_id"]))

    def test_notes_cautious(self):
        self.assertIn("juru tulis Melayu", self.h["H:CATIP_MOEDA_PRIAMAN_1676"]["note"])
        self.assertIn("jabatan terpisah atau", self.h["H:TOMMONGON_BAROS_1679"]["note"])
        for hid in ("H:CATIP_MOEDA_PRIAMAN_1676", "H:TOMMONGON_BAROS_1679"):
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
