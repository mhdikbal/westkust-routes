import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH_JSON = ROOT / "data/research/spacy_voc_ner_benchmark.json"
STAGE1_CSV = ROOT / "data/research/spacy_discovered_candidates.csv"
STAGE1_JSON = ROOT / "data/research/spacy_discovery_stage1_summary.json"
STAGE2_TRIPLETS_CSV = ROOT / "data/research/spacy_signed_action_triplets.csv"
STAGE2_COMMODITIES_CSV = ROOT / "data/research/spacy_commodity_quantities.csv"
STAGE2_JSON = ROOT / "data/research/spacy_relations_stage2_summary.json"
CURATED_AUDIT_JSON = ROOT / "data/research/spacy_curated_stage12_audit.json"
ULAKAN_CSV = ROOT / "data/research/diaspora_minang/diaspora_ulakan_1751_resistance.csv"
STAGE3_JSON = ROOT / "data/research/dh_models/spacy_stage3_dh_signals.json"
SOUTH_SWEEP_JSON = ROOT / "data/research/southern_corridor_htr_sweep.json"
M5_SUMMARY_JSON = ROOT / "tools/graph_v2/web/assets/dh_models/m5_summary.json"
RQ3_AUDIT_JSON = ROOT / "data/research/rq3_pagaruyung_indrapura_audit.json"
V5_EN_MD = ROOT / "docs/journal_submission/jurnal/manuscript-draft-computational-evidence-voc-swk-v5.md"
V5_ID_MD = ROOT / "docs/journal_submission/jurnal/manuscript-draft-computational-evidence-voc-swk-v5-id.md"
WK_FULL_JSON = ROOT / "data/research/spacy_westkust_full_summary.json"
WK_FULL_TOPO = ROOT / "data/research/spacy_westkust_full_toponyms.csv"
WK_FULL_ACT = ROOT / "data/research/spacy_westkust_full_actors.csv"
WK_FULL_TRIP = ROOT / "data/research/spacy_westkust_full_triplets.csv"
WK_FULL_COMM = ROOT / "data/research/spacy_westkust_full_commodities.csv"
WAVE3_CSV = ROOT / "data/research/paleography_wave3_checklist.csv"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"
AUDIT_LOG_JSON = ROOT / "data/research/review/promotion_audit_log.json"
WB_SUMMARY_JSON = ROOT / "data/research/review/spacy_workbench_summary.json"
WB_TOPOS_CSV = ROOT / "data/research/review/adjudication_toponyms_clean.csv"
WB_ACTORS_CSV = ROOT / "data/research/review/adjudication_actors_top80.csv"
WB_SAMPLE_CSV = ROOT / "data/research/review/adjudication_triplets_commodities_sample100.csv"

BANNED_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)
EXPECTED_STATUS = "SPACY_CANDIDATE_PENDING_REVIEW"


class SpacyVocNerBenchmarkTests(unittest.TestCase):
    def test_benchmark_json_schema_and_cannot_link(self):
        self.assertTrue(BENCH_JSON.is_file(), "spacy_voc_ner_benchmark.json missing")
        raw = BENCH_JSON.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(raw))
        data = json.loads(raw)
        self.assertEqual(data["schema"], "spacy_voc_ner_benchmark_v1")
        self.assertEqual(data["model"], "nl_core_news_lg")
        self.assertGreaterEqual(data["pagexml_matched_pairs"], 70)

        bm = data["pagexml_benchmark"]
        self.assertGreater(
            bm["hybrid_spacy_plus_entity_ruler"]["f1"],
            bm["baseline_spacy_nl_core_news_lg"]["f1"],
        )
        p12 = data["priority_12_folios"]
        self.assertEqual(p12["folios_scanned"], 12)
        disamb = p12["cannot_link_disambiguations"]
        self.assertTrue(any(d["guard_verdict"] == "SOUTAN_DI_JAMBOE_BARUS_NON_JL" for d in disamb))

    def test_stage1_discovery_contract(self):
        self.assertTrue(STAGE1_CSV.is_file(), "spacy_discovered_candidates.csv missing")
        self.assertTrue(STAGE1_JSON.is_file(), "spacy_discovery_stage1_summary.json missing")

        csv_raw = STAGE1_CSV.read_text(encoding="utf-8")
        json_raw = STAGE1_JSON.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(csv_raw))
        self.assertIsNone(BANNED_RE.search(json_raw))

        with STAGE1_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 20)
        for row in rows:
            self.assertEqual(row["epistemic_status"], EXPECTED_STATUS)
            self.assertNotIn("CONFIRMED", row["epistemic_status"])

        summary = json.loads(json_raw)
        self.assertEqual(summary["schema"], "spacy_discovery_stage1_v1")
        self.assertEqual(summary["epistemic_status"], EXPECTED_STATUS)
        self.assertGreaterEqual(len(summary["top20_toponyms"]), 5)
        self.assertGreaterEqual(len(summary["top20_elite_actors"]), 5)
        self.assertGreaterEqual(len(summary["top20_subaltern_actors"]), 5)

    def test_stage2_relations_and_commodities_contract(self):
        self.assertTrue(STAGE2_TRIPLETS_CSV.is_file(), "spacy_signed_action_triplets.csv missing")
        self.assertTrue(STAGE2_COMMODITIES_CSV.is_file(), "spacy_commodity_quantities.csv missing")
        self.assertTrue(STAGE2_JSON.is_file(), "spacy_relations_stage2_summary.json missing")

        t_raw = STAGE2_TRIPLETS_CSV.read_text(encoding="utf-8")
        c_raw = STAGE2_COMMODITIES_CSV.read_text(encoding="utf-8")
        j_raw = STAGE2_JSON.read_text(encoding="utf-8")
        for raw in (t_raw, c_raw, j_raw):
            self.assertIsNone(BANNED_RE.search(raw))

        with STAGE2_TRIPLETS_CSV.open("r", encoding="utf-8", newline="") as f:
            t_rows = list(csv.DictReader(f))
        self.assertGreater(len(t_rows), 10)
        for row in t_rows:
            self.assertIn(row["sign"], ("-1", "1"))
            self.assertEqual(row["epistemic_status"], EXPECTED_STATUS)

        with STAGE2_COMMODITIES_CSV.open("r", encoding="utf-8", newline="") as f:
            c_rows = list(csv.DictReader(f))
        self.assertGreater(len(c_rows), 10)
        for row in c_rows:
            self.assertEqual(row["epistemic_status"], EXPECTED_STATUS)

        summary = json.loads(j_raw)
        self.assertEqual(summary["schema"], "spacy_relations_stage2_v1")
        self.assertEqual(summary["epistemic_status"], EXPECTED_STATUS)
        self.assertGreaterEqual(len(summary["top20_dyadic_signed_pairs"]), 5)

    def test_stage3_dh_bridge_and_curated_audit(self):
        self.assertTrue(CURATED_AUDIT_JSON.is_file(), "spacy_curated_stage12_audit.json missing")
        self.assertTrue(ULAKAN_CSV.is_file(), "diaspora_ulakan_1751_resistance.csv missing")
        self.assertTrue(STAGE3_JSON.is_file(), "spacy_stage3_dh_signals.json missing")

        for p in (CURATED_AUDIT_JSON, ULAKAN_CSV, STAGE3_JSON):
            self.assertIsNone(BANNED_RE.search(p.read_text(encoding="utf-8")), str(p))

        with ULAKAN_CSV.open("r", encoding="utf-8", newline="") as f:
            ul_rows = list(csv.DictReader(f))
        self.assertEqual(len(ul_rows), 4)
        for r in ul_rows:
            self.assertEqual(r["source_tier"], "HTR_CHECKED")
        self.assertTrue(any("Raja di Hilir" in r["display_name"] for r in ul_rows))

        s3 = json.loads(STAGE3_JSON.read_text(encoding="utf-8"))
        self.assertEqual(s3["schema"], "spacy_stage3_dh_signals_v1")
        self.assertEqual(s3["epistemic_status"], EXPECTED_STATUS)
        self.assertGreater(s3["model6_entropy_voc_decentering"]["trigger_shannon_entropy_bits"], 0.0)
        verdicts = {d["verdict"] for d in s3["cannot_link_disambiguations"]}
        self.assertIn("SOUTHAN_ABDUL_JALIEL_ULAKAN_NON_GALLOP_PAGARUYUNG", verdicts)
        self.assertIn("SLAVINNE_CAMBANG_BOEGIS_NON_KAMBANG_PESISIR", verdicts)

    def test_southern_corridor_and_model5_enclave(self):
        self.assertTrue(SOUTH_SWEEP_JSON.is_file(), "southern_corridor_htr_sweep.json missing")
        self.assertTrue(M5_SUMMARY_JSON.is_file(), "m5_summary.json missing")

        s_raw = SOUTH_SWEEP_JSON.read_text(encoding="utf-8")
        m_raw = M5_SUMMARY_JSON.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(s_raw))
        self.assertIsNone(BANNED_RE.search(m_raw))

        south = json.loads(s_raw)
        self.assertEqual(south["schema"], "southern_corridor_htr_sweep_v1")
        self.assertGreater(south["hits_by_place"].get("AIR_HAJI", 0), 0)
        self.assertGreater(south["hits_by_place"].get("BANDA_SAPULUAH", 0), 0)
        self.assertGreater(south["hits_by_place"].get("AMPING_PARAK", 0), 0)
        self.assertGreater(south["hits_by_place"].get("BANTAL_FRONTIER", 0), 0)
        self.assertIn("genre_counts_by_place", south)
        self.assertIn("POLITICAL_DIPLOMATIC_NARRATIVE", south["genre_counts_by_place"]["AIR_HAJI"])
        self.assertIn("GARRISON_ACCOUNTING_LEDGER", south["genre_counts_by_place"]["AIR_HAJI"])

        m5 = json.loads(m_raw)
        self.assertIn("spacy_enclave_signals", m5)
        self.assertEqual(m5["spacy_enclave_signals"]["epistemic_status"], EXPECTED_STATUS)

    def test_rq3_audit_and_manuscript_v5_sync(self):
        self.assertTrue(RQ3_AUDIT_JSON.is_file(), "rq3_pagaruyung_indrapura_audit.json missing")
        rq3_raw = RQ3_AUDIT_JSON.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(rq3_raw))
        rq3 = json.loads(rq3_raw)
        self.assertEqual(rq3["schema"], "rq3_pagaruyung_indrapura_audit_v1")
        self.assertGreaterEqual(rq3["counts"]["total_cooccur_records"], 10)
        self.assertIn("H3_AUTONOMOUS_TACTICAL_ALIGNMENT", rq3["hypothesis_distribution_combined"])

        for md_path in (V5_EN_MD, V5_ID_MD):
            self.assertTrue(md_path.is_file(), f"{md_path} missing")
            txt = md_path.read_text(encoding="utf-8")
            self.assertIsNone(BANNED_RE.search(txt), f"Banned word in {md_path.name}")
            self.assertIn("3.7", txt)
            self.assertIn("Adjerhadja", txt)

    def test_westkust_full_spacy_miner_contract(self):
        self.assertTrue(WK_FULL_JSON.is_file(), "spacy_westkust_full_summary.json missing")
        for p in (WK_FULL_TOPO, WK_FULL_ACT, WK_FULL_TRIP, WK_FULL_COMM):
            self.assertTrue(p.is_file(), f"{p.name} missing")

        j_raw = WK_FULL_JSON.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(j_raw))
        wk = json.loads(j_raw)
        self.assertEqual(wk["schema"], "spacy_westkust_full_mining_v1")
        self.assertEqual(wk["epistemic_status"], EXPECTED_STATUS)
        self.assertGreaterEqual(wk["pages_scanned"], 50000)
        self.assertGreaterEqual(wk["counts"]["triplets_total"], 500)
        self.assertGreaterEqual(wk["counts"]["commodities_total"], 500)

        for csv_p in (WK_FULL_TOPO, WK_FULL_ACT, WK_FULL_TRIP, WK_FULL_COMM):
            self.assertIsNone(BANNED_RE.search(csv_p.read_text(encoding="utf-8")), csv_p.name)
            with csv_p.open("r", encoding="utf-8", newline="") as f:
                for i, row in enumerate(csv.DictReader(f)):
                    self.assertEqual(row["epistemic_status"], EXPECTED_STATUS)
                    if i >= 100:
                        break

    def test_wave3_promotion_and_final_review_workbench(self):
        for p in (WAVE3_CSV, WAVE4_CSV, AUDIT_LOG_JSON, WB_SUMMARY_JSON, WB_TOPOS_CSV, WB_ACTORS_CSV, WB_SAMPLE_CSV):
            self.assertTrue(p.is_file(), f"Missing {p}")
            txt = p.read_text(encoding="utf-8")
            self.assertIsNone(BANNED_RE.search(txt), f"Banned word in {p.name}")
            self.assertNotIn('"CONFIRMED"', txt)

        with WAVE3_CSV.open("r", encoding="utf-8", newline="") as f:
            w3_rows = list(csv.DictReader(f))
        self.assertEqual(len(w3_rows), 12)
        for r in w3_rows:
            self.assertEqual(r["status"], "HTR_CHECKED")
            self.assertTrue(r["verifier_name"])
            self.assertEqual(len(r["sha256_extract"]), 64)

        with WAVE4_CSV.open("r", encoding="utf-8", newline="") as f:
            w4_rows = list(csv.DictReader(f))
        self.assertEqual(len(w4_rows), 16)
        for r in w4_rows:
            self.assertEqual(r["status"], "HTR_CHECKED")
            self.assertTrue(r["verifier_name"])
            self.assertEqual(len(r["sha256_extract"]), 64)

        reg = json.loads((ROOT / "data/research/place_registry/westkust_places_v2.json").read_text(encoding="utf-8"))
        reg_ids = {p["place_id"] for p in reg["places"]}
        self.assertGreaterEqual(len(reg["places"]), 75)
        self.assertIn("PL-AMPING_PARAK", reg_ids)
        self.assertIn("PL-BANTAL", reg_ids)

        wb_rep = json.loads((ROOT / "data/research/review/spacy_final_review_report.json").read_text(encoding="utf-8"))
        self.assertEqual(wb_rep["epistemic_status"], "SPACY_VALIDATED_SAMPLE_CHECKED")
        self.assertEqual(wb_rep["toponyms_reviewed"], 47)
        self.assertEqual(wb_rep["actors_reviewed"], 80)
        self.assertEqual(wb_rep["actors_approved_or_merged"], 75)
        self.assertEqual(wb_rep["precision_at_100"]["reviewed_count"], 100)
        self.assertEqual(wb_rep["precision_at_100"]["strict_tp_rate"], 0.44)
        self.assertEqual(wb_rep["precision_at_100"]["lenient_tp_rate"], 0.6)
        self.assertIn("triplets_50", wb_rep["precision_at_100"]["by_modality"])
        self.assertIn("commodities_50", wb_rep["precision_at_100"]["by_modality"])
        self.assertGreater(len(wb_rep["precision_at_100"]["error_taxonomy"]), 5)

        with WB_ACTORS_CSV.open("r", encoding="utf-8", newline="") as f:
            act_rows = list(csv.DictReader(f))
        self.assertEqual(len(act_rows), 80)
        act_by_id = {r["review_id"]: r for r in act_rows}
        self.assertEqual(act_by_id["RVA-051"]["decision"], "REJECT_NOISE")
        self.assertEqual(act_by_id["RVA-021"]["decision"], "KEEP_UNRESOLVED")

        with WB_SAMPLE_CSV.open("r", encoding="utf-8", newline="") as f:
            samp_rows = list(csv.DictReader(f))
        self.assertEqual(len(samp_rows), 100)
        self.assertEqual(sum(1 for r in samp_rows if r["sample_type"].startswith("TRIPLET_")), 50)
        self.assertEqual(sum(1 for r in samp_rows if r["sample_type"] == "COMMODITY_QUANTITY"), 50)
        self.assertTrue(all(r["decision"] in ("TRUE_POSITIVE", "PARTIAL_OCR_VALID", "FALSE_POSITIVE") for r in samp_rows))


if __name__ == "__main__":
    unittest.main()
