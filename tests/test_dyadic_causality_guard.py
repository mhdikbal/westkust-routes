#!/usr/bin/env python3
"""Automated Anti-Overclaim & Verbatim Anchor Guard Tests for Stage 1 Dyadic Causality Matrix."""
from __future__ import annotations

import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/research/pagaruyung_dyadic_matrix.csv"
JSON_PATH = ROOT / "data/research/pagaruyung_causality_tests.json"

ALLOWED_VERDICTS = {
    "ATTESTED_PRIMARY",
    "ATTESTED_INDIRECT_MEDIATED",
    "SYMBOLIC_PATRONAGE_ONLY",
    "NON_ATTESTED_IN_CORPUS",
    "TAMBO_SYMPTOM_ONLY",
}
ALLOWED_CAUSALITY_VERDICTS = {
    "TEMPORAL_PRECEDENCE_CONSISTENT",
    "MEDIATED_INSTITUTIONAL_ASSOCIATION",
    "OBSERVATIONAL_CORRELATION_CONFOUNDED",
    "NULL_OR_INSUFFICIENT_POWER",
}
BANNED_OVERCLAIM_WORDS = (
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "identik",
    "mutlak",
    "tuntas",
    "confirmed",
)


class TestDyadicCausalityGuard(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(CSV_PATH.exists(), f"Missing {CSV_PATH}")
        self.assertTrue(JSON_PATH.exists(), f"Missing {JSON_PATH}")
        with CSV_PATH.open(encoding="utf-8") as f:
            self.rows = list(csv.DictReader(f))
        self.payload = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    def test_eight_dyads_present_with_negative_control(self) -> None:
        ids = {r["dyad_id"] for r in self.rows}
        expected = {
            "PAGARUYUNG_INDRAPURA",
            "PAGARUYUNG_SUNGAI_PAGU",
            "PAGARUYUNG_PADANG",
            "PAGARUYUNG_SALIDO_PAINAN_BANDAR_X",
            "PAGARUYUNG_PARIAMAN_TIKU_BARUS_AGAM",
            "PAGARUYUNG_SIGUNTUR_SITIUNG_JAMBI",
            "PAGARUYUNG_EAST_RANTAU",
            "PAGARUYUNG_JAMBU_LIPO_CTRL",
        }
        self.assertEqual(ids, expected)

    def test_all_anchors_verified_verbatim(self) -> None:
        for did, info in self.payload["anchor_verification"].items():
            self.assertEqual(
                info["verified"],
                info["total"],
                f"Anchor verification failed for {did}: {info['details']}",
            )

    def test_zero_banned_overclaim_words(self) -> None:
        for r in self.rows:
            joined = " ".join(str(v) for v in r.values()).lower()
            for bw in BANNED_OVERCLAIM_WORDS:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(bw)}\b", joined),
                    f"Banned overclaim word '{bw}' found in {r['dyad_id']}",
                )

    def test_verdict_vocabulary_strict(self) -> None:
        verdict_cols = [
            "axis1_kinship_bio_verdict",
            "axis1b_kinship_fictive_verdict",
            "axis2_adat_structure_verdict",
            "axis3_institutional_seal_verdict",
            "axis4_economic_corridor_verdict",
            "axis5_tambo_symptom_verdict",
        ]
        for r in self.rows:
            for col in verdict_cols:
                self.assertIn(r[col], ALLOWED_VERDICTS, f"Invalid verdict {r[col]} in {r['dyad_id']}.{col}")
            self.assertEqual(r["axis5_tambo_symptom_verdict"], "TAMBO_SYMPTOM_ONLY")

    def test_jambu_lipo_negative_control_strict(self) -> None:
        jl = next(r for r in self.rows if r["dyad_id"] == "PAGARUYUNG_JAMBU_LIPO_CTRL")
        self.assertEqual(int(jl["printed_cooccur_windows"]), 0)
        self.assertEqual(int(jl["curated_surat_hits"]), 0)
        for col in (
            "axis1_kinship_bio_verdict",
            "axis1b_kinship_fictive_verdict",
            "axis2_adat_structure_verdict",
            "axis3_institutional_seal_verdict",
            "axis4_economic_corridor_verdict",
        ):
            self.assertEqual(jl[col], "NON_ATTESTED_IN_CORPUS")

    def test_causality_tests_have_valid_verdicts_and_caveats(self) -> None:
        for t in self.payload["test1_temporal_causality"]["tests"]:
            self.assertIn(t["verdict"], ALLOWED_CAUSALITY_VERDICTS)
        self.assertIn(self.payload["test2_spatial_did"]["verdict"], ALLOWED_CAUSALITY_VERDICTS)
        self.assertIn("warning", self.payload["test1_temporal_causality"]["archival_volume_confounder_check"])
        self.assertIn("confounder_caveat", self.payload["test2_spatial_did"])
        self.assertIn("anti_overclaim_note", self.payload["test3_qca_necessary_sufficient"])
        self.assertIn("anti_overclaim_note", self.payload["test4_kinship_horizontal_vs_vertical"])


if __name__ == "__main__":
    unittest.main()
