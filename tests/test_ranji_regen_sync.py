"""Uji kontrak sinkronisasi Regen x Penghulu (1683-1799) & analitik networkx/rapidfuzz/scipy di Ranji 3D."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402


class RanjiRegenSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
        cls.viz = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))
        cls.holders = {h["id"]: h for h in cls.viz["holders"]}
        cls.places = {p["id"]: p for p in cls.viz["places"]}

    def test_seed_valid_and_no_extra_kin_edges(self):
        self.assertEqual(S.validate(self.seed), [])
        self.assertGreaterEqual(len(self.seed["kin_edges"]), 77)

    def test_years_extended_to_1799_and_new_holders_present(self):
        self.assertEqual(self.viz["years"]["max"], 1799)
        self.assertGreaterEqual(self.viz["years"]["attested_max"], 1793)
        expected_ids = [
            "H:DATO_BENDAHARA_PATAPAHAN_1683",
            "H:NACHODA_INTCHE_ALAM_AIR_HAJI_1685",
            "H:SOUTAN_TJAJA_LADING_PAINAN_1712",
            "H:PRINS_BAGENDA_RADJA_ALAM_PAGARUYUNG_1726",
            "H:RADJA_PARAMPOAN_PADANG_1726",
            "H:RADJA_ADIEL_RADJA_KITJIK_SALIDO_1752",
            "H:PANGLIMA_SIRI_NARA_SALIDO_1759",
            "H:DATOE_MOEDA_BANDAHARA_HITAM_SUNGAI_PAGU_1759",
            "H:PANGLIMA_RADJA_DJALIL_PADANG_1781_1782",
            "H:TENGKU_BENDAHARA_RADJA_DJOHAN_PADANG_1781",
            "H:PANGLIMA_RADJA_DI_ILIR_PADANG_1793",
        ]
        for hid in expected_ids:
            self.assertIn(hid, self.holders, hid)
            self.assertEqual(self.holders[hid]["identity_status"], "UNRESOLVED", hid)

    def test_pagaruyung_and_siak_kuantan_populated(self):
        self.assertGreaterEqual(self.places["PLACE:PAGARUYUNG"]["n_holders"], 1)
        self.assertGreaterEqual(self.places["PLACE:SIAK_KUANTAN"]["n_holders"], 1)
        self.assertGreaterEqual(self.places["PLACE:AIR_HAJI"]["n_holders"], 2)

    def test_networkx_rapidfuzz_scipy_and_legacy_cleanup(self):
        cen = self.viz["network_metrics"]["centrality"]
        self.assertTrue(cen["available"])
        self.assertGreaterEqual(len(cen["top_bridging_holders"]), 5)
        self.assertGreaterEqual(len(cen["top_bridging_places"]), 5)
        self.assertTrue(self.viz["network_metrics"]["scipy_checks"]["available"])

        sr = self.viz["regen_penghulu_model"]["spelling_reconciliation"]
        self.assertTrue(sr["available"])
        self.assertGreaterEqual(sr["matched_count"], 38)

        self.assertNotIn("southern_regen_successions_1712_1759", self.viz)
        self.assertNotIn("northern_and_east_rantau_1683_1764", self.viz)
        self.assertIn("padang_successions_1713_1762", self.viz)


if __name__ == "__main__":
    unittest.main()
