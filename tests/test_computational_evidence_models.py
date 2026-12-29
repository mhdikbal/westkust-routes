"""Unit & cross-app integrity tests for Paket 3 computational evidence models."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "data/research/journal_computational_evidence_pack.json"
CROSSWALK = ROOT / "data/research/canonical_entity_crosswalk.json"


class TestComputationalEvidenceModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pack = json.loads(PACK.read_text(encoding="utf-8"))
        cls.cw = json.loads(CROSSWALK.read_text(encoding="utf-8"))

    def test_model1_asymmetry_ci_bounds(self) -> None:
        m1 = self.pack["model1_archival_optics_asymmetry"]
        self.assertGreater(m1["n_padang_pages"], 50000)
        self.assertGreater(m1["n_east_pages"], 80000)
        for r in m1["rows"]:
            if r["asymmetry_A"] is not None:
                self.assertGreaterEqual(r["asymmetry_A"], -1.0)
                self.assertLessEqual(r["asymmetry_A"], 1.0)
                self.assertLessEqual(r["ci95_low"], r["ci95_high"])

    def test_model2_capture_recapture_sanity(self) -> None:
        m2 = self.pack["model2_capture_recapture"]
        self.assertGreaterEqual(m2["chapman_lincoln_petersen"]["N_hat"], m2["observed_polities_count"])
        self.assertGreaterEqual(m2["chao1_lower_bound"]["S_chao1"], m2["observed_polities_count"])

    def test_model3_htr_noise_calibration_from_pagexml(self) -> None:
        m3 = self.pack["model3_htr_noise_calibration"]
        self.assertGreater(m3["pages_evaluated"], 10)
        self.assertGreater(m3["single_mention_detection_prob_at_fuzzy78"], 0.5)
        self.assertLess(m3["false_negative_prob_zero_hits_given_k_mentions"]["5"], 0.05)

    def test_model4_network_metrics(self) -> None:
        m4 = self.pack["model4_trade_diplomacy_network"]
        self.assertGreater(m4["nodes_count"], 15)
        self.assertGreater(m4["edges_count"], 30)
        self.assertGreater(m4["modularity_Q"], 0.0)

    def test_model5_canonical_crosswalk_anti_drift(self) -> None:
        self.assertTrue(
            self.cw["integrity"]["all_checks_passed"],
            f"Missing cross-app refs: {self.cw['integrity']['missing_cross_app_refs']}",
        )
        self.assertEqual(self.cw["integrity"]["ranji_confirmed_identity_leaks"], 0)


if __name__ == "__main__":
    unittest.main()
