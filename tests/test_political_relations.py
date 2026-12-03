"""Relasi politik hasil klasifikasi 461 frasa kedudukan roster (pesisir dan pedalaman). Sinyal teori hanya bila tertulis.
python3 -B -m unittest tests.test_political_relations -v"""
import csv, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POL = ROOT / "data/research/adat_tree/political_relations.csv"
ROSTER = ROOT / "data/research/adat_tree/roster_attestations.csv"
COLS = ["roster_id", "relation_class", "political", "other_party_form", "other_party_polity", "valence", "common_enemy_signal",
        "voc_pragmatism_signal", "basis_phrase", "confidence", "rationale"]
CLASSES = {"SUBORDINATION", "OVERLORDSHIP_TRIBUTE", "APPOINTMENT_REPRESENTATION", "ALLIANCE_AGREEMENT", "HOSTILITY_CONFLICT", "KINSHIP", "TRADE_COMMERCE", "ROLE_DESCRIPTION", "UNCLEAR"}
POLITICAL = {"SUBORDINATION", "OVERLORDSHIP_TRIBUTE", "APPOINTMENT_REPRESENTATION", "ALLIANCE_AGREEMENT", "HOSTILITY_CONFLICT"}
POLITIES = {"ACEH", "VOC", "MINANGKABAU_KING", "SUNGAI_PAGU", "BANDA_X", "INDRAPURA", "PADANG_LOCAL", "PRIAMAN_LOCAL", "PAINAN_LOCAL", "TIKU_LOCAL", "OTHER_LOCAL", "JAMBI", "BANTEN", "OTHER", "NONE"}


class Political(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(POL, newline="", encoding="utf-8") as fh:
            r = csv.DictReader(fh); cls.cols = r.fieldnames; cls.rows = list(r)
        with open(ROSTER, newline="", encoding="utf-8") as fh:
            cls.ros = {x["roster_id"]: x for x in csv.DictReader(fh)}

    def test_schema_and_consistency(self):
        self.assertEqual(self.cols, COLS)
        ids = [x["roster_id"] for x in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for x in self.rows:
            self.assertIn(x["roster_id"], self.ros)
            self.assertIn(x["relation_class"], CLASSES); self.assertIn(x["other_party_polity"], POLITIES)
            self.assertEqual(x["political"] == "YA", x["relation_class"] in POLITICAL, x["roster_id"])
            self.assertIn(x["common_enemy_signal"], ("ANTI_ACEH", "ANTI_OTHER", "NONE"))
            self.assertIn(x["voc_pragmatism_signal"], ("SEEKS_VOC_PROTECTION", "VOC_CONTRACT", "VOC_TRADE", "NONE"))
            self.assertIn(x["valence"], ("SUBORDINATE", "ALLY", "HOSTILE", "NEUTRAL", "NA"))
            self.assertIn(x["confidence"], ("HIGH", "MEDIUM", "LOW"))

    def test_covers_every_roster_row_with_relation_phrase(self):
        want = {i for i, x in self.ros.items() if x["relation_phrase"].strip() and x["region"] in ("WESTCOAST", "INLAND")}
        self.assertEqual({x["roster_id"] for x in self.rows}, want)
        self.assertEqual(len(self.rows), 461)

    def test_signals_require_written_basis(self):
        norm = lambda s: re.sub(r"[\W_]+", "", s.lower())
        for x in self.rows:
            r = self.ros[x["roster_id"]]
            if x["basis_phrase"]:
                self.assertIn(norm(x["basis_phrase"]), norm(r["relation_phrase"] + " " + r["quote"]), x["roster_id"])
            if x["common_enemy_signal"] != "NONE" or x["voc_pragmatism_signal"] != "NONE":
                self.assertTrue(x["basis_phrase"].strip(), x["roster_id"])    # sinyal tanpa kutipan dasar ditolak

    def test_counts_by_class(self):
        import collections
        c = collections.Counter(x["relation_class"] for x in self.rows)
        self.assertEqual(c["SUBORDINATION"], 64); self.assertEqual(c["ROLE_DESCRIPTION"], 130); self.assertEqual(c["HOSTILITY_CONFLICT"], 53)
        self.assertEqual(sum(1 for x in self.rows if x["political"] == "YA"), 243)

    def test_pre_1660_aceh_is_overlord_not_common_enemy(self):
        pre = [x for x in self.rows if int(self.ros[x["roster_id"]]["year"]) < 1660 and x["political"] == "YA"]
        aceh = [x for x in pre if x["other_party_polity"] == "ACEH"]
        self.assertGreater(len(aceh) / len(pre), 0.7)
        self.assertGreaterEqual(sum(1 for x in aceh if x["relation_class"] == "SUBORDINATION"), 25)
        self.assertLessEqual(sum(1 for x in pre if x["common_enemy_signal"] == "ANTI_ACEH"), 2)


if __name__ == "__main__":
    unittest.main()
