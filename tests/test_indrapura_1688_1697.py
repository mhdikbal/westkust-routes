"""Pemegang Indrapura 1689-1697 dari GM5: Radja Parampowan (1689, 1696, 1697), Sultan Indrapura 1692 (afgeweken), Radja Mangsor, Radja Passysier;
dua sisi kerabat sumber (OTHER); pernyataan peneliti Mangsor = Mansur (ejaan) sebagai hipotesis; tanpa tautan identitas.
python3 -B -m unittest tests.test_indrapura_1688_1697 -v"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
NEW = ["H:RADJA_PARAMPOWAN_1689", "H:RADJA_PARAMPOWAN_1696", "H:RADJA_PARAMPOWAN_1697", "H:SULTHAN_INDRAPOERA_AFGEWEKEN_1692", "H:RADJA_MANGSOR_1692", "H:RADJA_PASSYSIER_1697"]


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Indrapura1688(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.s["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.s["kin_edges"]}

    def test_holders_and_evidence(self):
        for hid in NEW:
            x = self.h[hid]
            self.assertEqual(x["identity_status"], "UNRESOLVED", hid)
            e = x["evidence"][0]
            self.assertEqual(e["locator"]["volume"], "GM05")
            p = ROOT / e["locator"]["file"]
            if p.exists():
                L = p.read_text(encoding="utf-8", errors="ignore").split("\n")
                self.assertIn(_n(e["quote"]), _n(" ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])), hid)
        for hid in NEW[:3]:
            self.assertEqual((self.h[hid]["holder_kind"], self.h[hid]["title_line_id"]), ("TITLED_AT_TIME", "TITLE:RADJA_PARAMPOWAN"))
        self.assertEqual(self.h["H:RADJA_MANGSOR_1692"]["holder_kind"], "NAMED_UNBOUND")
        self.assertEqual(self.h["H:RADJA_PASSYSIER_1697"]["holder_kind"], "NAMED_UNBOUND")

    def test_mangsor_equals_mansur_is_researcher_hypothesis_only(self):
        n = self.h["H:RADJA_MANGSOR_1692"]["note"]
        self.assertIn("pernyataan peneliti 2026-12-09", n.lower())
        self.assertIn("Mangsor sama dengan Mansur", n)
        self.assertIn("hipotesis peneliti", n)
        for lk in self.s["holder_links"]:
            self.assertNotIn("H:RADJA_MANGSOR_1692", (lk["a"], lk["b"]))
        self.assertNotIn("H:RADJA_MANSOR_CHIA_1663", json.dumps(self.h["H:RADJA_MANGSOR_1692"]))

    def test_two_source_kin_edges_use_other_not_uncle_nephew(self):
        a = self.k["K:SULTHAN_1692_MANGSOR_SUSTERA_SOON"]
        self.assertEqual((a["from_id"], a["to_id"], a["relation_type"], a["kin_term_source"]), ("H:SULTHAN_INDRAPOERA_AFGEWEKEN_1692", "H:RADJA_MANGSOR_1692", "OTHER", "sustera soon"))
        self.assertIn("anak saudara perempuan", a["interpretation_caveat"])
        b = self.k["K:PASSYSIER_PARAMPOWAN_1697"]
        self.assertEqual((b["from_id"], b["to_id"], b["relation_type"], b["kin_term_source"]), ("H:RADJA_PASSYSIER_1697", "H:RADJA_PARAMPOWAN_1697", "OTHER", "vermaegtschapt"))
        self.assertNotIn("UNCLE_NEPHEW", {k["relation_type"] for k in self.k.values() if k["edge_id"] in (a["edge_id"], b["edge_id"])})

    def test_parampowan_1689_note_keeps_brother_unidentified(self):
        n = self.h["H:RADJA_PARAMPOWAN_1689"]["note"]
        self.assertIn("saudara laki-laki", n)
        self.assertIn("tidak disebut nama", n)
        self.assertNotIn("H:RADJA_MANGSOR_1692", json.dumps(self.k["K:PASSYSIER_PARAMPOWAN_1697"]))

    def test_no_forbidden_words(self):
        for hid in NEW:
            self.assertNotRegex(self.h[hid]["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama|identik)")


if __name__ == "__main__":
    unittest.main()
