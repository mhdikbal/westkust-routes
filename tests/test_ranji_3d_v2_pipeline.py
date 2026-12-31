"""Uji kontrak pipeline Python -> Rust -> AstroJS untuk Ranji 3D v2."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "tools/ranji_3d_v2"


class Ranji3DV2PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = json.loads((V2 / "out/scene_core.json").read_text(encoding="utf-8"))
        cls.dist_html = (V2 / "web/dist/index.html").read_text(encoding="utf-8")

    def test_scene_core_compact_and_epistemic_invariants(self):
        sz = (V2 / "out/scene_core.json").stat().st_size
        self.assertLess(sz, 350 * 1024, f"scene_core.json terlalu besar: {sz}")
        self.assertEqual(self.core["meta"]["schema"], "ranji_v2/1")
        self.assertEqual(self.core["meta"]["year_range"], [1600, 1799])
        self.assertEqual(len(self.core["voc_excluded"]), 3)
        for h in self.core["holders"]:
            self.assertNotEqual(h["k"], "EUROPEAN_BESTOWED")
        kinds = {e["edge_kind"] for e in self.core["edges"]}
        self.assertTrue({"KIN", "TITLE_CHAIN", "EXILE_ARC", "SMUGGLING_ARC"} <= kinds)
        for e in self.core["edges"]:
            if e["edge_kind"] == "TITLE_CHAIN":
                self.assertIn("bukan suksesi", e["caution"].lower())

    def test_analytics_and_shards_present(self):
        an = self.core["analytics"]
        self.assertGreater(an["modularity_q"], 0.0)
        self.assertGreaterEqual(len(an["top_bridging_places"]), 5)
        self.assertGreaterEqual(an["spelling_reconciliation"]["matched_count"], 38)
        shards = list((V2 / "out/shards").glob("*.json"))
        self.assertGreaterEqual(len(shards), 35)
        padang = json.loads((V2 / "out/shards/padang.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(padang["holders"]), 100)
        self.assertGreaterEqual(len(padang["councils"]), 1)

        holder_ids = {h["id"] for h in self.core["holders"]}
        edge_ids = {e["edge_id"] for e in self.core["edges"]}
        for hid in (
            "H:NATAL_1693_RADIA_INDRA_SOUTHAN",
            "H:BANDAR_X_1700_AYAH_SAPULUAH",
            "H:AIR_BANGIS_1705_IBU_PATIH_BUBUR",
            "H:NATAL_1751_BAGINDA_MAHARADJA_LELLO",
        ):
            self.assertIn(hid, holder_ids)
        for i in range(1, 11):
            self.assertIn(f"KIN:NAT8553:{i:02d}", edge_ids)
        natal_shard = json.loads((V2 / "out/shards/natal.json").read_text(encoding="utf-8"))
        natal_ids = {h["id"] for h in natal_shard["holders"]}
        self.assertIn("H:NATAL_1751_BAGINDA_MAHARADJA_LELLO", natal_ids)

    def test_astro_dist_offline_and_vendor_three_present(self):
        self.assertTrue((V2 / "web/dist/vendor/three/three.module.js").is_file())
        self.assertTrue((V2 / "web/dist/data/scene_core.json").is_file())
        self.assertNotIn("https://cdn", self.dist_html)
        self.assertNotIn("unpkg.com", self.dist_html)


if __name__ == "__main__":
    unittest.main()
