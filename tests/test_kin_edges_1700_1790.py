"""Tujuh sisi kerabat 1705-1719 dari bacaan GM06/GM07, hanya bila kedua ujung disebut dalam satu kutipan dan cocok ke tepat satu pemegang pada tahun itu.
Tanpa UNCLE_NEPHEW (butuh dua kutipan), tanpa arah garis keturunan (tidak dinyatakan sumber), tanpa penyatuan lintas ejaan atau tahun.
python3 -B -m unittest tests.test_kin_edges_1700_1790 -v"""
import json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_kin_1700_1790 as M  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik|pasti", re.I)


class Kin1700To1790(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.e = {x["edge_id"]: x for x in cls.seed["kin_edges"]}

    def test_schema_validates(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_exactly_seven_new_edges_and_old_untouched(self):
        self.assertEqual(len(M.EDGES), 7)
        self.assertEqual(len(self.seed["kin_edges"]), 36 + 7 + 6 + 5)
        for spec in M.EDGES:
            self.assertIn(spec["edge_id"], self.e)

    def test_edge_fields(self):
        for spec in M.EDGES:
            k = self.e[spec["edge_id"]]
            self.assertEqual((k["from_id"], k["to_id"]), (spec["from"], spec["to"]))
            self.assertEqual(k["relation_type"], spec["relation"])
            self.assertIn(spec["relation"], ("SIBLING", "PARENT_CHILD", "OTHER"))
            self.assertEqual(k["kin_term_source"], spec["term"])
            self.assertIs(k["attested_by_source"], True)
            self.assertIn(k["confidence"], ("LOW", "MEDIUM"))
            self.assertNotIn("lineage_direction", k)
            self.assertNotIn("corroboration", k)
            for hid in (k["from_id"], k["to_id"]):
                self.assertIn(hid, self.h)
            self.assertEqual(self.h[k["from_id"]]["period"], self.h[k["to_id"]]["period"], spec["edge_id"])
            self.assertFalse(FORBIDDEN.search(json.dumps(k, ensure_ascii=False)), spec["edge_id"])

    def test_quote_names_both_parties_and_sits_at_locator(self):
        for spec in M.EDGES:
            k = self.e[spec["edge_id"]]
            L = (ROOT / k["locator"]["file"]).read_text(encoding="utf-8").split("\n")
            seg = re.sub(r"\s+", "", " ".join(L[k["locator"]["line_start"] - 1:k["locator"]["line_end"]])).lower()
            self.assertIn(re.sub(r"\s+", "", k["quote"]).lower(), seg, spec["edge_id"])
            q = re.sub(r"[^a-z0-9]", "", k["quote"].lower())
            self.assertIn(re.sub(r"[^a-z0-9]", "", spec["term"].lower()), q, spec["edge_id"])
            for hid in (spec["from"], spec["to"]):
                self.assertIn(spec["name_in_quote"][hid], re.sub(r"\s+", " ", k["quote"]), (spec["edge_id"], hid))

    def test_caveats_for_zoon_and_neef_and_contested_claim(self):
        for spec in M.EDGES:
            k = self.e[spec["edge_id"]]
            if spec["term"] in ("zoon", "neef", "neef.", "sijnen neef"):
                self.assertTrue(k.get("interpretation_caveat"), spec["edge_id"])
        k = self.e["K:SOUIAN_ABDUI_JAHL_SOEROEASSA_1717"]
        self.assertEqual(k["confidence"], "LOW")
        self.assertIn("desas-desus", k["interpretation_caveat"].lower())
        self.assertIn("bukan saudara", k["interpretation_caveat"].lower())

    def test_no_cycles_and_no_cross_spelling_merge(self):
        ends = [(s["from"], s["to"]) for s in M.EDGES]
        for a, b in ends:
            self.assertNotEqual(a, b)
        # 1718 Radja Pasissir dan 1719 Radja Pasisir (ejaan berbeda) tidak dihubungkan
        self.assertNotIn(("H:RADJA_PASISSIR_PADANG_1718", "H:RADJA_PASISIR_SURUASO_1719"), ends)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
