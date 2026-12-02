"""Regression tests: Painan stable place registry (Pass G2C Track A).

Stdlib unittest (also collectable by pytest). Run:
    python3 -m unittest tests.test_place_registry -v
Tests that read untracked source text (docs/*.md) skip when the file is absent.
"""
import copy
import hashlib
import json
import os
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from place_registry import registry as R  # noqa: E402

TEST_ONLY_NAMESPACES = {"711783ec-2fcf-5f13-81ab-653b54d87bf1", "55426bef-408d-5e9a-b9b4-d86b0c6dceae"}
GRAPH = ROOT / "data/research/graph/person_place_graph_source.json"
SEED = "place-registry-record:PAINAN-REGISTRY-000001"
FIVE = ["PP-000008", "PP-000062", "PP-000066", "PP-000017", "PP-000044"]
PAIJNANG_NODE = "TOPONYM:TP-X7A44F2364CF036"
PAINAN_NODE = "TOPONYM:TP-XE2F421651F78A2"
PIENEN_NODE = "TOPONYM:TP-X9ED3CE91AF07DA"


FIXTURE = json.loads((ROOT / "tests/fixtures/place_registry/source_excerpts.json").read_text(encoding="utf-8"))


def fx_text(key):
    return "\n".join(FIXTURE["excerpts"][key]["lines"])


def lines(path, a, b):
    p = ROOT / path
    if not p.exists():
        raise unittest.SkipTest("source text not present: " + path)
    return "\n".join(p.read_text(encoding="utf-8").split("\n")[a - 1:b])


class NamespaceConfig(unittest.TestCase):
    def setUp(self):
        self.cfg = R.load_config()

    def test_single_production_namespace_is_uuid4(self):
        ns = uuid.UUID(self.cfg["place_registry_uuid_namespace"])
        self.assertEqual(ns.version, 4)
        self.assertEqual(sum(1 for k in self.cfg if "namespace" in k and k != "namespace_provenance"), 1)

    def test_differs_from_test_only_namespaces(self):
        self.assertNotIn(self.cfg["place_registry_uuid_namespace"], TEST_ONLY_NAMESPACES)

    def test_required_fields(self):
        self.assertEqual(self.cfg["registry_schema_version"], "1.0")
        self.assertEqual(self.cfg["place_id_algorithm"], "uuid5")
        self.assertEqual(self.cfg["place_id_prefix"], "PLACE:PL-")
        self.assertEqual(self.cfg["seed_prefix"], "place-registry-record:")
        for k in ("created_at", "tool", "process_id"):
            self.assertTrue(self.cfg["namespace_provenance"][k])

    def test_environment_override_ignored(self):
        before = self.cfg["place_registry_uuid_namespace"]
        os.environ["PLACE_REGISTRY_UUID_NAMESPACE"] = str(uuid.uuid4())
        try:
            self.assertEqual(R.load_config()["place_registry_uuid_namespace"], before)
        finally:
            del os.environ["PLACE_REGISTRY_UUID_NAMESPACE"]

    def test_immutability_config_hash_matches_manifest(self):
        self.assertEqual(R.config_sha256(), R.recorded_config_sha256())

    def test_create_refuses_to_overwrite(self):
        with self.assertRaises(FileExistsError):
            R.create_namespace_config(overwrite_guard_dir=R.DATA_DIR)


class PlaceId(unittest.TestCase):
    def setUp(self):
        self.ns = uuid.UUID(R.load_config()["place_registry_uuid_namespace"])

    def test_id_is_uuid5_serialised(self):
        pid = R.compute_place_id(self.ns, SEED)
        self.assertEqual(pid, "PLACE:PL-" + str(uuid.uuid5(self.ns, SEED)))
        self.assertEqual(pid, pid.lower().replace("place:pl-", "PLACE:PL-"))

    def test_metadata_does_not_change_id(self):
        base = R.compute_place_id(self.ns, SEED)
        for meta in ({"label": "Painan (Peynang)"}, {"slug": "x"}, {"legacy": "TOPONYM:Z"}, {"coords": "1,2"}):
            self.assertEqual(R.compute_place_id(self.ns, SEED, **meta), base)

    def test_seed_and_namespace_change_id(self):
        base = R.compute_place_id(self.ns, SEED)
        self.assertNotEqual(R.compute_place_id(self.ns, "place-registry-record:PAINAN-REGISTRY-000002"), base)
        self.assertNotEqual(R.compute_place_id(uuid.UUID("711783ec-2fcf-5f13-81ab-653b54d87bf1"), SEED), base)

    def test_invalid_seeds_rejected(self):
        for bad in ("", " " + SEED, SEED + " ", SEED.replace("PAINAN", "Painan"), SEED[:-1] + "１", "PAINAN-REGISTRY-000001"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                R.compute_place_id(self.ns, bad)

    def test_collision_fails_closed(self):
        reg = R.load_registry()
        with self.assertRaises(ValueError):
            R.assert_no_collision(reg, "place-registry-record:OTHER-000009", reg.place["place_id"])
        with self.assertRaises(ValueError):
            R.assert_no_collision(reg, SEED, "PLACE:PL-00000000-0000-5000-8000-000000000000")


class RegistryRecords(unittest.TestCase):
    def setUp(self):
        self.reg = R.load_registry()

    def test_stored_id_matches_policy(self):
        ns = uuid.UUID(R.load_config()["place_registry_uuid_namespace"])
        self.assertEqual(self.reg.place["place_id"], R.compute_place_id(ns, "place-registry-record:" + self.reg.place["registry_record_key"]))
        self.assertEqual("place-registry-record:" + self.reg.place["registry_record_key"], SEED)

    def test_single_canonical_painan(self):
        p = self.reg.place
        self.assertEqual(p["canonical_label"], "Painan")
        self.assertEqual(p["canonical_label_normalized"], "painan")
        self.assertEqual(p["identity_decision_status"], "OWNER_CONFIRMED")
        self.assertIsNone(p["entity_type"])
        self.assertIsNone(p["latitude"])
        self.assertIsNone(p["longitude"])
        self.assertEqual(p["registry_schema_version"], "1.0")
        self.assertEqual(len(self.reg.places), 1)

    def test_paijnang_variant_only(self):
        self.assertEqual(len(self.reg.variants), 1)
        v = self.reg.variants[0]
        self.assertEqual((v["source_form"], v["variant_type"], v["identity_decision"]), ("Paijnang", "SPELLING_VARIANT", "SAME_PLACE"))
        self.assertTrue(v["is_search_alias"] and v["preserve_in_source_display"])
        self.assertEqual(v["place_id"], self.reg.place["place_id"])

    def test_no_same_place_rows_for_undecided_forms(self):
        forms = {v["source_form_normalized"] for v in self.reg.variants if v["identity_decision"] == "SAME_PLACE"}
        for f in ("pienen", "painen", "peynang"):
            self.assertNotIn(f, forms)

    def test_legacy_mappings(self):
        m = {x["legacy_node_id"]: x for x in self.reg.legacy}
        self.assertEqual(set(m), {PAINAN_NODE, PAIJNANG_NODE})
        self.assertEqual(m[PAINAN_NODE]["mapping_type"], "CANONICAL_NODE")
        self.assertEqual(m[PAIJNANG_NODE]["mapping_type"], "VARIANT_NODE")
        self.assertEqual({x["place_id"] for x in m.values()}, {self.reg.place["place_id"]})
        self.assertEqual((m[PAINAN_NODE]["legacy_edge_count"], m[PAIJNANG_NODE]["legacy_edge_count"]), (2, 3))

    def test_lexical_relation_excluded_from_metrics(self):
        self.assertEqual(len(self.reg.relations), 1)
        r = self.reg.relations[0]
        self.assertEqual(r["relation_type"], "LEXICAL_VARIANT_OF")
        self.assertIs(r["exclude_from_metrics"], True)


class SchemaConformance(unittest.TestCase):
    def test_registry_conforms_to_schema(self):
        self.assertEqual(R.validate_registry(R.load_registry()), [])

    def test_invalid_enum_detected(self):
        reg = R.load_registry()
        reg.variants[0]["identity_decision"] = "MAYBE"
        self.assertTrue(R.validate_registry(reg))


class Search(unittest.TestCase):
    def setUp(self):
        self.reg = R.load_registry()

    def test_alias_and_canonical_resolve_to_same_place(self):
        a, b = R.search(self.reg, "Paijnang"), R.search(self.reg, "Painan")
        self.assertIsNotNone(a)
        self.assertEqual(a, b)
        self.assertEqual(R.search(self.reg, "  PAIJNANG "), a)

    def test_undecided_forms_not_resolved(self):
        for q in ("Pienen", "Painen", "Peynang", "Peinang"):
            self.assertIsNone(R.search(self.reg, q), q)


class EdgeEvidence(unittest.TestCase):
    def setUp(self):
        self.reg = R.load_registry()
        self.ev = {e["edge_id"]: e for e in self.reg.edge_evidence}

    def test_exactly_five_edges(self):
        self.assertEqual(sorted(self.ev), sorted(FIVE))

    def test_required_fields_present(self):
        for e in self.ev.values():
            for k in ("source_locator", "source_passage_id", "source_document_id", "assignment_basis", "literal_form_in_source_passage", "adjudication_disposition", "adjudication_confidence"):
                self.assertNotIn(e.get(k), (None, ""), (e["edge_id"], k))
            self.assertIsInstance(e["literal_form_in_source_passage"], bool)

    def test_locators_not_conflated(self):
        for e in self.ev.values():
            if e["evidence_locator"]:
                self.assertNotEqual(e["evidence_locator"], e["source_locator"])
            if e["place_form_locator"]:
                self.assertNotEqual(e["place_form_locator"], e["source_locator"])

    def test_pp66_and_pp44(self):
        for eid, disp, conf in (("PP-000066", "VALID_EDGE_WITH_PARALLEL_TEXT_EVIDENCE", "HIGH"), ("PP-000044", "VALID_EDGE_CORRECT_LOCATOR_REQUIRED", "MEDIUM")):
            e = self.ev[eid]
            self.assertEqual((e["adjudication_disposition"], e["adjudication_confidence"]), (disp, conf))
            self.assertIn("L11800", e["evidence_locator"])
            self.assertIn("L11819", e["evidence_locator"])
            self.assertTrue(e["place_form_locator"].endswith("L11818"))
            self.assertIn("L11782", e["parallel_document_locator"])
            self.assertIn("L11945", e["parallel_document_locator"])
            self.assertFalse(e["literal_form_in_source_passage"])
            self.assertTrue(e["source_locator"].startswith("DR1663:"))

    def test_pp17_literal_in_dr166(self):
        e = self.ev["PP-000017"]
        self.assertTrue(e["literal_form_in_source_passage"])
        self.assertEqual(e["literal_place_form"], "Painan")
        self.assertEqual(e["source_locator"], "DR166:6992-7020")

    def test_malabar_footnote_never_place_form_evidence(self):
        for eid in ("PP-000008", "PP-000062"):
            e = self.ev[eid]
            self.assertEqual(e["source_locator"], "CD2:11787-11790")
            for k in ("evidence_locator", "place_form_locator"):
                self.assertNotIn("11787", e[k] or "")
            self.assertTrue(e["source_locator_known_misplaced"])

    def test_pp8_valid_with_corrected_actor_locator(self):
        e = self.ev["PP-000008"]
        self.assertEqual(e["adjudication_disposition"], "VALID_EDGE_CORRECT_LOCATOR_REQUIRED")
        self.assertTrue(e["place_form_locator"].endswith("L11818"))
        self.assertEqual(e["migration_status"], "RETARGET")

    def test_pp62_held_not_retargeted(self):
        e = self.ev["PP-000062"]
        self.assertEqual(e["adjudication_disposition"], "UNSUPPORTED_EDGE_REMOVE")
        self.assertEqual(e["migration_status"], "HELD_UNSUPPORTED")
        self.assertIsNone(e["place_form_locator"])

    def test_source_text_checks(self):
        """Uses the tracked bounded fixture (clean-checkout safe); live files are checked by the optional test below."""
        self.assertNotRegex(fx_text("dr1663_17698_17795").lower(), r"paijnang|painan")
        self.assertIn("Paijnang", fx_text("cd2_11818"))
        self.assertRegex(fx_text("dr166_6992_7020"), r"Painan")
        self.assertIn("Colastry", fx_text("cd2_11787_11790"))
        self.assertIn("Cananoor", fx_text("cd2_11740_11781"))

    def test_fixture_matches_live_source_when_available(self):
        """OPTIONAL_EVIDENCE: compares each fixture excerpt with the live source file when it exists."""
        for key, ex in FIXTURE["excerpts"].items():
            p = ROOT / ex["source_file"]
            if not p.exists():
                raise unittest.SkipTest("OPTIONAL_EVIDENCE_SKIP: live source absent: " + ex["source_file"])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), ex["source_sha256"], key)
            self.assertEqual(lines(ex["source_file"], ex["line_start"], ex["line_end"]).split("\n"), ex["lines"], key)


class GraphResolution(unittest.TestCase):
    def setUp(self):
        self.reg = R.load_registry()
        self.graph = json.loads(GRAPH.read_text(encoding="utf-8"))
        self.h0 = hashlib.sha256(GRAPH.read_bytes()).hexdigest()
        self.res = R.resolve_graph(self.graph, self.reg)
        self.pid = self.reg.place["place_id"]

    def test_input_not_mutated(self):
        self.assertEqual(hashlib.sha256(GRAPH.read_bytes()).hexdigest(), self.h0)
        self.assertEqual(R.canonical_hash(self.graph), R.canonical_hash(json.loads(GRAPH.read_text(encoding="utf-8"))))

    def test_edges_preserved_and_five_accounted(self):
        self.assertEqual(len(self.res["edges"]), 101)
        self.assertEqual(self.res["lost_edges"], 0)
        self.assertEqual(sorted(self.res["target_edges_accounted"]), sorted(FIVE))

    def test_retarget_only_paijnang_edges(self):
        e = {x["id"]: x for x in self.res["edges"]}
        for eid in ("PP-000008", "PP-000066"):
            self.assertEqual(e[eid]["target"], self.pid)
        for eid in ("PP-000017", "PP-000044"):
            self.assertEqual(e[eid]["target"], self.pid)
        self.assertEqual(e["PP-000062"]["target"], PAIJNANG_NODE)
        self.assertTrue(e["PP-000062"]["evidence_hold"])
        self.assertNotIn("PP-000062", [x["id"] for x in self.res["display_edges"]])
        self.assertEqual(len(self.res["display_edges"]), 100)

    def test_no_duplicate_composite_keys(self):
        self.assertEqual(self.res["duplicate_composite_keys"], 0)
        keys = {i: self.res["composite_keys"][i] for i in FIVE}
        self.assertEqual(len(set(keys.values())), 5)
        for i, k in keys.items():
            if i == "PP-000062":  # held edge keeps its pre-migration legacy target
                self.assertIn(PAIJNANG_NODE, k)
            else:
                self.assertIn(self.pid, k)

    def test_composite_key_structure_uses_ids_not_labels(self):
        k = self.res["composite_keys"]["PP-000066"]
        parts = k.split("|")
        self.assertEqual(len(parts), 5)
        self.assertEqual(parts[0], "ACT-CAND-000049")
        self.assertEqual(parts[1], self.pid)
        self.assertEqual(parts[2], "PERSON_PLACE_CANDIDATE")
        self.assertNotIn("Painan", k)
        self.assertNotIn("Paijnang", k)

    def test_display_nodes_one_painan_zero_paijnang(self):
        d = self.res["display_nodes"]
        self.assertEqual(sum(1 for n in d if n["id"] == self.pid), 1)
        self.assertNotIn(PAIJNANG_NODE, [n["id"] for n in d])
        self.assertNotIn(PAINAN_NODE, [n["id"] for n in d])
        self.assertEqual(len(d), 69)

    def test_pienen_unmerged(self):
        self.assertIn(PIENEN_NODE, [n["id"] for n in self.res["display_nodes"]])

    def test_source_forms_preserved(self):
        before = {e["id"]: e["provenance"]["source_spelling"] for e in self.graph["edges"]}
        after = {e["id"]: e["provenance"]["source_spelling"] for e in self.res["edges"]}
        self.assertEqual(before, after)
        loc = {e["id"]: e["source_locator"] for e in self.graph["edges"]}
        self.assertEqual(loc, {e["id"]: e["source_locator"] for e in self.res["edges"]})

    def test_lexical_relations_not_in_metrics(self):
        self.assertEqual(self.res["lexical_edges_in_metrics"], 0)
        self.assertEqual(self.res["historical_edges_added"], 0)
        self.assertEqual(self.res["place_degree"][self.pid], 4)
        self.assertEqual(self.res["place_degree_including_held"][self.pid], 4)
        self.assertEqual(self.res["place_degree_including_held"][PAIJNANG_NODE], 1)

    def test_rollback_restores_original(self):
        manifest = R.build_rollback_manifest(self.graph, self.reg)
        restored = R.rollback(self.res, manifest)
        self.assertEqual(R.canonical_hash(restored), R.canonical_hash(self.graph))
        self.assertEqual(manifest["graph_sha256_canonical"], R.canonical_hash(self.graph))

    def test_rollback_does_not_touch_provenance(self):
        manifest = R.build_rollback_manifest(self.graph, self.reg)
        restored = R.rollback(self.res, manifest)
        for e0, e1 in zip(self.graph["edges"], restored["edges"]):
            self.assertEqual(e0["provenance"], e1["provenance"])


if __name__ == "__main__":
    unittest.main()
