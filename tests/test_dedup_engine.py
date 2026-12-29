"""Tes unit untuk mesin deduplikasi Fellegi-Sunter + Cannot-Link pada korpus Ranji."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/adat_viz"))
import dedup_engine as DE  # noqa: E402


class TestDedupEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.rows = DE.run_dedup_audit()

    def test_zero_cannot_link_violations(self):
        self.assertEqual(self.report["meta"]["cannot_link_violations"], 0)
        self.assertGreater(self.report["meta"]["cannot_link_pairs"], 0)

    def test_explicit_ab_parampoan_never_merged(self):
        for trk in self.report["tier2_candidate_tracks"]:
            hset = set(trk["holder_ids"])
            self.assertFalse(
                {"H:RADJA_PARAMPOAN_A_INDRAPURA_1707", "H:RADJA_PARAMPOAN_B_INDRAPURA_1707"}.issubset(hset),
                "Dua Radja Parampoan serentak (ibu vs adik ibu) tidak boleh masuk klaster sama",
            )

    def test_parampoan_pauh_not_merged_with_indrapura_or_padang(self):
        pauh_id = "H:RADJA_PARAMPOAN_PAUH_1710_1711"
        pauh_rows = [p for p in self.report["parampoan_place_audit"] if p["holder_id"] == pauh_id]
        self.assertEqual(len(pauh_rows), 1)
        self.assertEqual(pauh_rows[0]["effective_place"], "PLACE:PAUH")
        for trk in self.report["tier2_candidate_tracks"]:
            hset = set(trk["holder_ids"])
            if pauh_id in hset:
                self.assertEqual(set(trk["places"]), {"PLACE:PAUH"})

    def test_toboh_radja_alam_not_merged_into_padang_track(self):
        for trk in self.report["tier2_candidate_tracks"]:
            hset = set(trk["holder_ids"])
            self.assertFalse(
                {"H:RADJA_ALAM_PADANG_1705", "H:RADJA_ALAM_TOBOH_1717"}.issubset(hset),
                "Radja Alam Toboh (1717) tidak boleh terlipat otomatis ke jalur Padang",
            )

    def test_known_hard_duplicate_detected_in_tier1(self):
        t1_pairs = {tuple(sorted([r["holder_a"], r["holder_b"]])) for r in self.report["tier1_hard_duplicates"]}
        self.assertIn(
            tuple(sorted(["H:DATO_SIERE_NARE_BONGEPASSANG_1663", "H:SIRE_NARE_BONGE_PASSANG_1663"])),
            t1_pairs,
        )

    def test_non_destructive_and_fast(self):
        self.assertLess(self.report["meta"]["total_runtime_ms"], 3000.0)
        self.assertGreater(self.report["visual_load_projection"]["saved_by_collective"], 40)
        self.assertGreater(len(self.rows), 50)

    def test_entropy_and_category_cleaning_prunes_title_homonyms(self):
        cl = self.report["candidate_cleaning"]
        self.assertGreaterEqual(cl["pruned_counts"].get("HIGH_ENTROPY_TITLE_HOMONYM", 0), 15)
        t3_pairs = {tuple(sorted([r["holder_a"], r["holder_b"]])) for r in self.report["tier3_cross_place_mobility"]}
        # Homonim gelar generik lintas wilayah wajib tersaring keluar dari Tier 3
        self.assertNotIn(tuple(sorted(["H:RADJA_ALAM_PADANG_1709", "H:RADJA_ALAM_TOBOH_1717"])), t3_pairs)
        self.assertNotIn(tuple(sorted(["H:RADJA_IBRAHIM_PADANG_1701", "H:RADJA_IBRAHIM_PRIAMAN_1711"])), t3_pairs)
        self.assertNotIn(tuple(sorted(["H:RADJA_NANGSATTI_PRIAMAN_1733", "H:RADJA_NANGSATTI_SILLIDA_1728"])), t3_pairs)
        # Mobilitas historis spesifik (Radja Manuwassa Barus <-> Padang, dt=1) tetap terjaga
        self.assertIn(
            tuple(sorted([
                "H:RADJA_MANUASA_PADANG_1715",
                "H:RADJA_MANUWASSA_BAROS_UYT_HET_HUYS_VAN_DILHEER_IN_DAT_VAN_DHOULOE_1714",
            ])),
            t3_pairs,
        )


if __name__ == "__main__":
    unittest.main()
