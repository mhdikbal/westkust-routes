"""Garis gelar 'Panglima Tsiaya/Taya/Tsjaja Radja' pada benih: glosa 'Panglima Kaya Radja' adalah dugaan peneliti (hipotesis); pemegang tidak ditetapkan;
tidak ada tautan ke Quitchil/Panglima Radja; alias Bintara Radja bersumber DR.
python3 -B -m unittest tests.test_panglima_tsiaya_title -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
VIZ = ROOT / "tools" / "adat_viz" / "data" / "viz_data.json"
HOLDERS = ("H:PANGLIMA_TSIAYA_RADJA_1667", "H:PANGLIMA_TAYA_RADJA_1671", "H:PANGLIMA_TSJAJA_RADJA_1679")


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "")).lower()


class TsiayaTitle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.t = {x["title_line_id"]: x for x in cls.seed["title_lines"]}["TITLE:PANGLIMA_TSIAYA_RADJA"]
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}

    def test_title_line_and_researcher_gloss(self):
        t = self.t
        self.assertEqual((t["layer"], t["holder_model"], t["individual_identity_claimed"]), ("LOCAL_GELAR", "UNKNOWN_SUCCESSIVE_HOLDERS", False))
        for f in ("Panglima Tsiaya Radja", "Panglima Taya Radja", "Panglima 't Siaya Radja", "Panglima Tsjaja Radja"):
            self.assertIn(f, t["source_forms"])
        g = t["researcher_gloss"]
        self.assertEqual(g["status"], "HYPOTHESIS_RESEARCHER")
        self.assertEqual(g["date"], "2026-12-09")
        self.assertIn("Panglima Kaya Radja", g["gloss"])
        self.assertIn("dugaan peneliti", g["gloss"])
        self.assertIn("Tsjinko", g["secondary_support"])                     # dasar ortografi: ts/tsj untuk c
        self.assertIn("bukan temuan sumber", t["note"])

    def test_holders_with_evidence_and_no_links(self):
        for hid in HOLDERS:
            x = self.h[hid]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["identity_status"]), ("TITLED_AT_TIME", "TITLE:PANGLIMA_TSIAYA_RADJA", "UNRESOLVED"))
            self.assertTrue(x["evidence"] and x["evidence"][0]["locator"]["file"].startswith("docs/DR/"))
        for lk in self.seed["holder_links"]:
            self.assertNotIn(lk["a"], HOLDERS)
            self.assertNotIn(lk["b"], HOLDERS)
        for k in self.seed["kin_edges"]:
            self.assertNotIn(k["from_id"], HOLDERS)
            self.assertNotIn(k["to_id"], HOLDERS)

    def test_quotes_at_locator(self):
        for hid in HOLDERS:
            e = self.h[hid]["evidence"][0]
            p = ROOT / e["locator"]["file"]
            if not p.exists():
                continue
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(e["locator"]["line_start"]), int(e["locator"]["line_end"])
            self.assertIn(_n(e["quote"]), _n(" ".join(L[a - 1:b])), hid)

    def test_alias_bintara_radja_from_dr(self):
        al = {a["alias_id"]: a for a in self.seed["alias_statements"]}["AL:BINTARA_RADJA_TAYA_RADJA_1671"]
        self.assertEqual(al["holder_id"], "H:PANGLIMA_TAYA_RADJA_1671")
        self.assertEqual(set(al["alias_forms"]), {"Bintara Radja", "Panglima Taya Radja"})
        self.assertIn("nu genaemt", al["evidence"][0]["quote"])

    def test_group_and_no_confirmation(self):
        v = json.loads(VIZ.read_text(encoding="utf-8"))
        tl = {x["id"]: x for x in v["title_lines"]}["TITLE:PANGLIMA_TSIAYA_RADJA"]
        self.assertEqual(tl["group"], "PADANG_UTARA")
        text = json.dumps(self.t, ensure_ascii=False)
        self.assertNotIn("CONFIRMED", text.replace("tidak pernah CONFIRMED", ""))


if __name__ == "__main__":
    unittest.main()
