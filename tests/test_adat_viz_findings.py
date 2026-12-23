"""Data tampilan untuk panel 'Temuan penting' dan 'Pola peralihan jabatan': kartu dari register terverifikasi, pemegang ada di benih, label n kecil, tanpa klaim terlarang.
python3 -B -m unittest tests.test_adat_viz_findings -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIZ = ROOT / "tools" / "adat_viz" / "data" / "viz_data.json"
BADGES = {"SUMBER_VOC", "CATATAN_EDITOR", "GEJALA_NASKAH_LOKAL", "HIPOTESIS_PENELITI", "ARSIP_BELUM_TERBACA"}


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Findings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(VIZ.read_text(encoding="utf-8"))

    def test_findings_cards(self):
        F = self.d["findings"]
        self.assertEqual([f["id"] for f in F], ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08", "F09", "F10"])
        hid = {h["id"] for h in self.d["holders"]}
        for f in F:
            self.assertIn(f["badge"], BADGES, f["id"])
            self.assertTrue(f["title"] and f["summary"] and f["caution"], f["id"])
            for x in f["holder_ids"]:
                self.assertIn(x, hid, (f["id"], x))
            self.assertTrue(f["evidence"], f["id"])
            for e in f["evidence"]:
                p = ROOT / e["locator"]["file"]
                if p.exists():
                    L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                    self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), (f["id"], e["quote"]))
        by = {f["id"]: f for f in F}
        self.assertEqual(by["F05"]["badge"], "ARSIP_BELUM_TERBACA")
        self.assertEqual(by["F06"]["badge"], "HIPOTESIS_PENELITI")
        self.assertIn("tidak ditautkan", by["F06"]["summary"])
        self.assertIn("Radja Parampowan", by["F01"]["summary"])
        self.assertIn("Sri Nara", by["F07"]["summary"])
        self.assertIn("Mamak", by["F07"]["summary"])
        self.assertIn("1682", by["F08"]["title"])
        self.assertIn("1680", by["F09"]["title"])
        self.assertIn("Darwis Thaib", by["F10"]["title"])

    def test_succession_patterns(self):
        sp = self.d["succession_patterns"]
        self.assertEqual(set(sp), {"bagian_11", "bagian_13", "bagian_14"})
        b13 = sp["bagian_13"]
        self.assertEqual(b13["n"], 5)
        self.assertEqual(len(b13["rows"]), 5)
        self.assertIn("terlalu kecil", b13["reading"])
        self.assertEqual({r["layer"] for r in b13["rows"]}, {"PRA_TERDAFTAR_1666_1697", "EKSPLORATIF_1698_1715"})
        for r in b13["rows"]:
            self.assertTrue(r["quote"] and r["locator"] and r["route_class"])
        b11 = sp["bagian_11"]
        self.assertEqual((b11["n"], b11["anak"], b11["saudara"], b11["kemenakan"]), (17, 12, 4, 1))
        self.assertEqual(b11["interpretation"], "tidak menentukan")
        b14 = sp["bagian_14"]
        self.assertEqual(b14["n"], 14)
        self.assertEqual(len(b14["rows"]), 14)
        self.assertEqual({r["layer"] for r in b14["rows"]}, {"PRA_TERDAFTAR", "EKSPLORATIF"})
        self.assertIn("tanpa pernyataan kerabat", b14["reading"])
        self.assertNotIn("terlalu kecil", b14["reading"])
        self.assertEqual({r["negeri"] for r in b14["rows"]}, {"INDRAPURA", "PRIAMAN", "BAROS", "TIKU"})

    def test_crosstest_panel_data(self):
        xt = self.d["crosstest"]
        self.assertEqual([g["id"] for g in xt["groups"]], ["G%d" % i for i in range(1, 9)])
        for g in xt["groups"]:
            self.assertEqual([c["naskah"] for c in g["cells"]], ["TAMBO", "UU"], g["id"])
            for c in g["cells"]:
                self.assertIn(c["result"], {"SEJALAN", "BERBEDA", "PERLU_UJI", "TIDAK_ADA_PADANAN"})
                self.assertTrue(c["voc"]["quote"] and c["voc"]["locator_text"], (g["id"], c["naskah"]))
                if c["searched"] == "YA":
                    self.assertTrue(c["naskah_side"]["quote"], (g["id"], c["naskah"]))
        self.assertEqual(xt["summary"], {"SEJALAN": 7, "PERLU_UJI": 9, "BERBEDA": 0, "TIDAK_ADA_PADANAN": 0})
        flags = [(g["id"], c["naskah"]) for g in xt["groups"] for c in g["cells"] if c["punct_flag"]]
        self.assertEqual(flags, [("G6", "UU")])
        belum = [(g["id"], c["naskah"]) for g in xt["groups"] for c in g["cells"] if c["searched"] == "BELUM"]
        self.assertEqual(belum, [])

    def test_no_forbidden_claims_in_new_keys(self):
        t = json.dumps({"f": self.d["findings"], "s": self.d["succession_patterns"], "x": self.d["crosstest"]}, ensure_ascii=False)
        self.assertNotRegex(t, r"(terbukti|dikonfirmasi|membuktikan|CONFIRMED|dominan\b)")


if __name__ == "__main__":
    unittest.main()
