"""Sire/Siry Narra pada daftar Priaman (1671, 1682, 1684) dan Baros (1694): garis gelar terpisah dari TITLE:SIRY_NARA (Salida);
kesamaan ejaan tidak menyatukan; tanpa tautan dan tanpa glosa peneliti.
python3 -B -m unittest tests.test_siri_narra_pesisir_utara -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
IDS = {"H:SIRY_NARRA_PRIAMAN_1671": ("CD2", "1671"), "H:SIRRE_NARRA_PRIAMAN_1682": ("CD3", "1682"), "H:SIRY_NARRA_PRIAMAN_1684": ("CD3", "1684"), "H:SIRE_NARRA_BAROS_1694": ("CD4", "1694")}


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class SiriNarra(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.s["title_lines"]}
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}

    def test_separate_title_line(self):
        t = self.t["TITLE:SIRI_NARA_PESISIR_UTARA"]
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"], t["multi_polity"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False, True))
        self.assertNotIn("researcher_gloss", t)
        self.assertIn("tidak disatukan", t["note"])
        self.assertIn("TITLE:SIRY_NARA", t["note"])
        self.assertNotEqual(t["title_line_id"], "TITLE:SIRY_NARA")

    def test_holders_quotes_and_polity(self):
        for hid, (vol, yr) in IDS.items():
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"], x["period"], x["polity"]), ("TITLED_AT_TIME", "TITLE:SIRI_NARA_PESISIR_UTARA", "UNRESOLVED", yr, "OTHER"), hid)
            for e in x["evidence"]:
                self.assertEqual(e["locator"]["volume"], vol)
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (hid, e["quote"]))
        self.assertIn("Priaman", self.h["H:SIRY_NARRA_PRIAMAN_1671"]["place_hint"])
        self.assertIn("Baros", self.h["H:SIRE_NARRA_BAROS_1694"]["place_hint"])
        self.assertIn("fiscael", self.h["H:SIRE_NARRA_BAROS_1694"]["note"])

    def test_not_linked_to_salida_siry_nara(self):
        salida = {x["holder_id"] for x in self.s["holders"] if x.get("title_line_id") == "TITLE:SIRY_NARA"}
        for lk in self.s["holder_links"]:
            if lk["a"] in IDS or lk["b"] in IDS:
                self.fail("tautan identitas tidak boleh: %s" % lk)
        for k in self.s["kin_edges"]:
            self.assertNotIn(k["from_id"], IDS)
            self.assertNotIn(k["to_id"], IDS)
        for hid in IDS:
            self.assertFalse(salida & set(re.findall(r"H:[A-Z_0-9]+", json.dumps(self.h[hid]))), hid)
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
