"""Tes kontrak integrasi Tahap 1 (`math_engine` manifest + sidecar `math_pack.json`)."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
PACK_PATH = ROOT / "tools/adat_viz/data/math_pack.json"


class MathEngineIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.viz = json.loads(VIZ_PATH.read_text(encoding="utf-8"))
        cls.manifest = cls.viz["math_engine"]
        cls.pack = json.loads(PACK_PATH.read_text(encoding="utf-8"))

    def test_manifest_and_pack_consistent_zero_3d_collisions(self):
        self.assertTrue(self.manifest["available"])
        self.assertEqual(self.manifest["pack_file"], "data/math_pack.json")
        self.assertEqual(self.manifest["quality_metrics"], self.pack["quality_metrics"])
        qm = self.pack["quality_metrics"]
        self.assertEqual(qm["collisions_3d"], 0)
        self.assertGreaterEqual(qm["min_pair_dist"], 2.39)
        self.assertLessEqual(qm["mean_anchor_drift"], 2.2)
        self.assertEqual(qm["cannot_link_violations"], 0)
        # Tidak boleh ada string CONFIRMED di sidecar juga
        raw_pack = PACK_PATH.read_text(encoding="utf-8")
        self.assertNotIn("CONFIRMED", raw_pack.replace("NOT_CONFIRMED", ""))

    def test_every_holder_present_in_holders_math3d(self):
        m3d = self.pack["holders_math3d"]
        self.assertEqual(len(m3d), len(self.viz["holders"]))
        for h in self.viz["holders"]:
            m = m3d.get(h["id"])
            self.assertIsInstance(m, dict, h["id"])
            for k in ("x", "y", "z", "lod_tier", "lod_score", "k_core", "pagerank", "leiden_comm", "participation"):
                self.assertIn(k, m, (h["id"], k))
            self.assertIn(m["lod_tier"], (0, 1, 2))

    def test_time_warp_lut_strictly_monotone(self):
        lut = self.pack["time_warp_lut"]
        ys = [lut[str(y)] for y in range(1600, 1800)]
        for a, b in zip(ys, ys[1:]):
            self.assertLess(a, b)

    def test_2d_trees_zero_crossings_on_core_views(self):
        trees = self.pack["trees_2d"]
        for key in ("KIN", "PLACE:PADANG", "PLACE:SILLIDA", "PLACE:PAINAN", "PLACE:INDRAPURA", "ZONE:PASISIA_UTARA"):
            self.assertIn(key, trees)
            self.assertEqual(trees[key]["edge_crossings"], 0, key)
            self.assertEqual(trees[key]["card_overlaps"], 0, key)
        self.assertLessEqual(trees["ALL_CONNECTED"]["edge_crossings"], 25)

    def test_entity_resolution_and_parampoan_guards(self):
        er = self.pack["entity_resolution"]
        self.assertGreaterEqual(er["tiers_summary"]["tier1_hard_duplicate_pairs"], 5)
        self.assertGreaterEqual(er["tiers_summary"]["tier2_candidate_tracks"], 20)
        self.assertGreaterEqual(er["tiers_summary"]["tier4_collective_series"], 35)
        for trk in er["tier2_candidate_tracks"]:
            hset = set(trk["holder_ids"])
            self.assertFalse(
                {"H:RADJA_PARAMPOAN_PAUH_1710_1711", "H:RADJA_PARAMPOAN_PADANG_1726"}.issubset(hset)
            )

    def test_era_bursts_leiden_and_correspondence_analysis(self):
        self.assertGreaterEqual(len(self.pack["era_bursts"]["significant_burst_windows_z_ge_2"]), 6)
        self.assertGreater(self.pack["leiden_communities"]["modularity_Q"], 0.90)
        self.assertGreater(self.pack["correspondence_analysis"]["cramers_v"], 0.40)

    def test_sumatra_map_3d_regions_bridges_and_zero_collisions(self):
        sm = self.pack["sumatra_map"]
        cc = self.pack["category_cleaning"]
        self.assertEqual(sm["map_collisions_3d"], 0)
        self.assertEqual(len(sm["regions"]), 11)
        reg_ids = {r["id"] for r in sm["regions"]}
        self.assertNotIn("PESISIR_UMUM", reg_ids)
        self.assertIn("RANTAU_TIMUR", reg_ids)
        self.assertIn("JAMBI_BATANG_HARI", reg_ids)
        self.assertIn("DAREK_TIMUR_SIJUNJUNG", reg_ids)
        self.assertGreaterEqual(len(sm["coast_poly"]), 40)
        self.assertGreaterEqual(len(sm["islands"]), 5)
        # Konservasi non-destruktif: aktif + karantina == seluruh pemegang viz
        self.assertEqual(
            sm["active_holders_count"] + sm["quarantined_holders_count"],
            len(self.viz["holders"]),
        )
        self.assertEqual(len(sm["holders_map3d"]), sm["active_holders_count"])
        self.assertGreaterEqual(cc["counts"]["active_recovered"], 30)
        self.assertGreaterEqual(cc["counts"]["quarantine_external"], 5)
        self.assertLessEqual(cc["counts"]["quarantine_unlocalized"], 3)
        kin_bridges = [b for b in sm["bridges"] if b["kin_count"] > 0]
        self.assertGreaterEqual(len(kin_bridges), 5)
        # Pastikan jembatan Padang-Pauh <-> Indrapura tercatat & tidak ada jembatan ke PESISIR_UMUM
        self.assertFalse(any("PESISIR_UMUM" in (b["from_region"], b["to_region"]) for b in sm["bridges"]))
        self.assertTrue(
            any({b["from_region"], b["to_region"]} == {"PADANG_PAUH", "INDRAPURA_SELATAN"} and b["kin_count"] >= 4 for b in kin_bridges)
        )
        # Paket A: Jembatan asal-usul Sri Nara Salido <-> Sungai Pagu (DR1673) aktif di peta
        self.assertTrue(
            any({b["from_region"], b["to_region"]} == {"SALIDO_PAINAN", "SUNGAI_PAGU_KERINCI"} and b["kin_count"] >= 1 for b in kin_bridges)
        )
        # Paket B+C: Epistemic tagging per holder + lapisan Tambo/Adat terpisah
        m3d = self.pack["holders_math3d"]
        self.assertEqual(m3d["H:MAMMA_SIRY_NARA_SILLIDA_1673"]["epistemic_source"], "KORPUS_CETAK")
        self.assertEqual(m3d["H:OUDEN_ZULTHAN_MAHARADJA_ALPHA_MEMORI_1752"]["epistemic_source"], "HTR_UNCHECKED")
        tl = self.pack["tambo_adat_layer"]
        self.assertEqual(tl["counts"]["institutions"], 9)
        self.assertEqual(tl["counts"]["doctrine_links"], 6)
        # Pohon 4-lapis per wilayah aktif: bebas tumpukan kartu & konektivitas tinggi
        for rid, min_n in (("PADANG_PAUH", 100), ("SALIDO_PAINAN", 75), ("INDRAPURA_SELATAN", 50), ("DAREK_INTI", 35), ("SUNGAI_PAGU_KERINCI", 8)):
            t = self.pack["trees_2d"].get(f"REGION:{rid}")
            self.assertIsNotNone(t, rid)
            self.assertEqual(t["card_overlaps"], 0, rid)
            self.assertGreaterEqual(t["n_nodes"], min_n, rid)


if __name__ == "__main__":
    unittest.main()
