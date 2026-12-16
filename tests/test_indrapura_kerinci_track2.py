"""Track 2 verification tests: Veevers (2020) x Indrapura (I2)-Kerinci,
V2.1 ontology conformance, and process-tracing causality boundaries.

Run:
    python3 -B -m unittest tests.test_indrapura_kerinci_track2 -v
"""
import csv
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "research" / "indrapura_kerinci_eic"
CORPUS_CSV = DATA_DIR / "indrapura_kerinci_evidence_corpus.csv"
VEEVERS_CSV = DATA_DIR / "veevers_claims_cross_test.csv"
CAUSAL_CSV = DATA_DIR / "indrapura_kerinci_causality_tests.csv"
REPORT_MD = DATA_DIR / "indrapura_kerinci_veevers_report.md"
ONTOLOGY_JSON = ROOT / "data" / "power_relations" / "indrapura_kerinci_i2_relational_validation_artifact_v2_1.json"
MIGRATED_ONTOLOGY_JSON = ROOT / "data" / "power_relations" / "migrated_v2_1" / "indrapura_kerinci_i2_relational_validation_artifact_v2_1.json"
VALIDATOR_PY = ROOT / "scripts" / "research_validators" / "validate_power_relation_ontology.py"
PROTO_VALIDATOR_PY = ROOT / "scripts" / "research_validators" / "validate_multi_case_power_relations_prototype.py"
VEEVERS_MD = ROOT / "docs" / "the-origins-of-the-british-empire-in-asia.md"
LINIMASA_CSV = ROOT / "data" / "research" / "linimasa_events.csv"
SEED_JSON = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
VIZ_JSON = ROOT / "tools" / "adat_viz" / "data" / "viz_data.json"
BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas"
    r"|sovereignty|definitely|certainly|payoff|equilibrium|winner|loser|prove|proves|proving|proven)\b"
    r"|orang yang sama",
    re.I,
)

LAYER_STATUS_MAP = {
    "VOC_CETAK_CD": "KORPUS_CETAK",
    "VOC_CETAK_GM": "KORPUS_CETAK",
    "VEEVERS_SEKUNDER_EIC": "SEKUNDER_BERBASIS_ARSIP_EIC",
    "BRITISH_SEKUNDER_SFR": "SEKUNDER_BERBASIS_ARSIP_EIC",
    "TAMBO_GEJALA_TRADISI": "GEJALA_TRADISI_BUKAN_ARSIP_KONTEMPORER",
}
ALLOWED_DATE_TYPES = {"EXACT", "YEAR", "MONTH", "DATE_RANGE", "UNDATED"}
ALLOWED_VC_VERDICTS = {
    "TERDUKUNG_ARSIP_VOC",
    "DILENGKAPI_ARSIP_VOC",
    "DIKOREKSI_ARSIP_VOC",
    "TITIK_BUTA_VEEVERS_KERINCI_PADANG",
    "KONVERGEN_LINTAS_ARSIP",
}


class Track2IndrapuraKerinciTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with CORPUS_CSV.open(encoding="utf-8") as f:
            cls.corpus = list(csv.DictReader(f))
        with VEEVERS_CSV.open(encoding="utf-8") as f:
            cls.claims = list(csv.DictReader(f))
        with CAUSAL_CSV.open(encoding="utf-8") as f:
            cls.causal = list(csv.DictReader(f))
        cls.by_id = {r["evidence_id"]: r for r in cls.corpus}
        cls.ontology = json.loads(ONTOLOGY_JSON.read_text(encoding="utf-8"))

        spec = importlib.util.spec_from_file_location("v21_validator", VALIDATOR_PY)
        cls.validator_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.validator_mod)

    def test_required_files_exist_and_schemas_clean(self):
        for p in (CORPUS_CSV, VEEVERS_CSV, CAUSAL_CSV, REPORT_MD, ONTOLOGY_JSON):
            self.assertTrue(p.exists(), f"Missing Track 2 file: {p}")
        self.assertGreaterEqual(len(self.corpus), 24)
        self.assertEqual(len(self.claims), 10)
        self.assertEqual(len(self.causal), 6)
        for row in self.corpus + self.claims + self.causal:
            self.assertNotIn(None, row, f"CSV column overflow in {row}")
            for k, v in row.items():
                self.assertNotEqual(v.strip(), "", f"Blank column {k} in {row}")

    def test_epistemic_layer_statuses_and_verbatim_quotes_against_sources(self):
        seen_layers = set()
        file_lines = {}
        for row in self.corpus:
            layer = row["source_layer"]
            self.assertIn(layer, LAYER_STATUS_MAP)
            self.assertEqual(row["verification_status"], LAYER_STATUS_MAP[layer], row["evidence_id"])
            self.assertIn(row["date_type"], ALLOWED_DATE_TYPES, row["evidence_id"])
            seen_layers.add(layer)

            fp = ROOT / row["file_path"]
            self.assertTrue(fp.exists(), f"Missing source file: {fp}")
            if fp not in file_lines:
                file_lines[fp] = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = file_lines[fp]
            start = int(row["line_start"])
            end = int(row["line_end"])
            self.assertGreaterEqual(start, 1, row["evidence_id"])
            self.assertLessEqual(end, len(lines), row["evidence_id"])
            self.assertLessEqual(start, end, row["evidence_id"])

            excerpt = "\n".join(lines[start - 1 : end])
            for frag in row["verbatim_quote"].split(" || "):
                self.assertIn(frag, excerpt, f"{row['evidence_id']} fragment mismatch: {frag!r}")

        self.assertEqual(seen_layers, set(LAYER_STATUS_MAP.keys()))

    def test_veevers_omits_kerinci_and_padang(self):
        text = VEEVERS_MD.read_text(encoding="utf-8")
        kerinci_hits = re.findall(r"kerinci|korintji|corint|crintj|korinchi|kurinci", text, re.I)
        padang_hits = re.findall(r"padang", text, re.I)
        self.assertEqual(kerinci_hits, [], f"Unexpected Kerinci matches in Veevers: {kerinci_hits}")
        self.assertEqual(padang_hits, [], f"Unexpected Padang matches in Veevers: {padang_hits}")

    def test_strict_tambo_segregation_and_cross_references(self):
        for cl in self.claims:
            self.assertIn(cl["verdict"], ALLOWED_VC_VERDICTS, cl["claim_id"])
            ev_ids = cl["supporting_evidence_ids"].split(";")
            self.assertGreaterEqual(len(ev_ids), 2, cl["claim_id"])
            layers = set()
            for eid in ev_ids:
                self.assertIn(eid, self.by_id, f"{cl['claim_id']} unknown evidence {eid}")
                layers.add(self.by_id[eid]["source_layer"])
            if cl["verdict"] in ("TERDUKUNG_ARSIP_VOC", "DIKOREKSI_ARSIP_VOC"):
                self.assertNotEqual(layers, {"TAMBO_GEJALA_TRADISI"}, cl["claim_id"])
                self.assertTrue(layers & {"VOC_CETAK_CD", "VOC_CETAK_GM"}, cl["claim_id"])

    def test_causality_tests_enforce_f3_hawkes_block_and_d6_bilateral_rule(self):
        by_test = {}
        for row in self.causal:
            by_test[row["test_id"]] = row
            self.assertEqual(row["hawkes_fit_authorized"], "false", row["test_id"])
            for eid in row["supporting_evidence_ids"].split(";"):
                self.assertIn(eid, self.by_id, f"{row['test_id']} unknown evidence {eid}")
        self.assertIn("D-6", by_test["CT-01"]["hypothesis"])
        self.assertIn("reciprocal_breach", by_test["CT-01"]["d6_bilateral_check"])
        self.assertIn("contractual_dispute", by_test["CT-01"]["d6_bilateral_check"])
        self.assertEqual(by_test["CT-01"]["verdict"], "TERDUKUNG_D6_CONTRACTUAL_DISPUTE")
        self.assertEqual(by_test["CT-02"]["verdict"], "TERFALSIFIKASI_SEBAGAI_KEBIJAKAN_PUSAT_VOC")
        self.assertEqual(by_test["CT-05"]["verdict"], "TERDUKUNG_PARSIAL_INTERAKTIF")
        self.assertEqual(by_test["CT-06"]["verdict"], "TIDAK_DIOTORISASI_F3_BLOCKED")
        self.assertIn("A_Hawkes_historical_fit = 0", by_test["CT-06"]["hawkes_boundary_note"])

    def test_i2_v2_1_ontology_passes_official_validator_and_non_identity_rules(self):
        self.assertEqual(
            ONTOLOGY_JSON.read_bytes(),
            MIGRATED_ONTOLOGY_JSON.read_bytes(),
            "Migrated I2 V2.1 JSON diverged from data/power_relations copy",
        )
        res = self.validator_mod.validate_artifact(self.ontology, ONTOLOGY_JSON)
        counts = res.to_dict()["counts"]
        self.assertTrue(res.passed, f"Ontology validation failed: {res.to_dict()}")
        self.assertEqual(res.ontology_version, "V2.1")
        self.assertEqual(counts["CRITICAL"], 0)
        self.assertEqual(counts["ERROR"], 0)
        self.assertEqual(counts["WARNING"], 0)

        self.assertGreater(len(self.ontology.get("commercial_rights", [])), 0)
        self.assertGreater(len(self.ontology.get("right_modifications", [])), 0)
        self.assertGreater(len(self.ontology.get("command_observations", [])), 0)
        self.assertGreater(len(self.ontology.get("operation_participations", [])), 0)

        # Verify symmetric explicit_non_identity_with among the 3 Indrapura sultans
        sultans = {
            "ACTOR_SULTHAN_MAMETCHIA_INDRAPURA",
            "ACTOR_SULTHAN_MANGSOR_SJAH_INDRAPURA",
            "ACTOR_SULTHAN_RADJA_PASSISIR_BARAT",
        }
        actors_by_id = {a["actor_id"]: a for a in self.ontology["actors"]}
        for sid in sultans:
            non_ids = {x["actor_id"] for x in actors_by_id[sid]["explicit_non_identity_with"]}
            self.assertEqual(non_ids, sultans - {sid}, sid)

    def test_zero_overclaim_and_promotion_to_linimasa_ranji_and_graph_prototype(self):
        for p in (CORPUS_CSV, VEEVERS_CSV, CAUSAL_CSV, REPORT_MD, ONTOLOGY_JSON):
            txt = p.read_text(encoding="utf-8")
            m = BANNED_OVERCLAIM_RE.search(txt)
            if m:
                self.fail(f"Banned overclaim word {m.group(0)!r} in {p.name}")

        with LINIMASA_CSV.open(encoding="utf-8", newline="") as f:
            lin_rows = list(csv.DictReader(f))
        promoted_lin = [r for r in lin_rows if "[indrapura_kerinci_track2]" in r["notes"]]
        self.assertEqual(len(promoted_lin), 11)
        self.assertTrue(all(r["source_document"] in {"GM4", "GM5", "GM6", "GM7", "GM12"} for r in promoted_lin))
        for r in promoted_lin:
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(r["title"] + " " + r["notes"]), r["title"])
        # Secondary Veevers and Tambo must never enter linimasa_events.csv via Track 2
        self.assertEqual(len([r for r in lin_rows if "the-origins-of-the-british-empire" in r["text_asli"]]), 0)
        self.assertEqual(len([r for r in promoted_lin if "Tambo" in r["notes"]]), 0)

        sys.path.insert(0, str(ROOT / "tools"))
        from adat_tree import schema as S  # noqa: E402
        seed = json.loads(SEED_JSON.read_text(encoding="utf-8"))
        self.assertEqual(S.validate(seed), [])
        promoted_h = [h for h in seed["holders"] if "[indrapura_kerinci_track2]" in (h.get("note") or "")]
        self.assertEqual(len(promoted_h), 8)
        for h in promoted_h:
            self.assertEqual(h["identity_status"], "UNRESOLVED", h["holder_id"])
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(h["note"]), h["holder_id"])

        viz = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        places = {p["id"]: p for p in viz["places"]}
        self.assertIn("PLACE:KERINCI", places)
        self.assertGreaterEqual(places["PLACE:KERINCI"]["n_holders"], 3)
        self.assertIn("Songy Pagy", places["PLACE:SUNGAI_PAGU"]["variants"])

        by_hid = {h["holder_id"]: h for h in promoted_h}
        self.assertIn("12 Depati Kerinci ?", by_hid["H:DUA_BELAS_DEPATI_CORINCIEN_1668"]["note"])
        self.assertIn("Corintise = Kerinci", by_hid["H:CORINTISE_BERGVOLKEREN_1712"]["note"])
        self.assertIn("Songy Pagy = ejaan lain dari Sungai Pagu", by_hid["H:EMPAT_HOOFTREGENTEN_SONGY_PAGY_1713"]["note"])
        self.assertIn("Crintjesse = ejaan lain dari Kerinci", by_hid["H:CRINTJESSE_VOLKEREN_1715"]["note"])

        proc = subprocess.run([sys.executable, str(PROTO_VALIDATOR_PY)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("CHECKS PASSED: 29/29", proc.stdout)
        self.assertIn("VALIDATION RESULT: PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()
