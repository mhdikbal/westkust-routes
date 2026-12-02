"""PP-000062 soft removal (Pass G2C1): additive, reversible, physical record preserved.

Stdlib unittest. Run: python3 -m unittest tests.test_pp000062_soft_removal -v
Reads only tracked data (graph source fixture and place-registry data); writes nothing.
"""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from place_registry import registry as R  # noqa: E402
from place_registry import edge_status as ES  # noqa: E402

GRAPH = ROOT / "data/research/graph/person_place_graph_source.json"
EDGE = "PP-000062"
ACTOR = "ACT-CAND-000048"
OTHERS = ["PP-000008", "PP-000017", "PP-000044", "PP-000066"]


class SoftRemoval(unittest.TestCase):
    def setUp(self):
        self.graph = json.loads(GRAPH.read_text(encoding="utf-8"))
        self.reg = R.load_registry()
        self.overlay = ES.load_overlay()
        self.default = ES.resolve_active(self.graph, self.reg, self.overlay, audit=False)
        self.audit = ES.resolve_active(self.graph, self.reg, self.overlay, audit=True)
        self.pid = self.reg.place["place_id"]

    # EDGE-REJECT-001
    def test_001_record_remains_auditable(self):
        self.assertEqual(sum(1 for e in self.graph["edges"] if e["id"] == EDGE), 1)
        self.assertEqual(len(self.default["physical_edges"]), 101)
        self.assertIn(EDGE, [e["id"] for e in self.audit["edges"]])
        rec = ES.get_record(self.overlay, EDGE)
        self.assertEqual((rec["edge_status"], rec["rollback_status"]), ("REJECTED_UNSUPPORTED", "AVAILABLE"))

    # EDGE-REJECT-002
    def test_002_active_flag_false(self):
        rec = ES.get_record(self.overlay, EDGE)
        self.assertIs(rec["active_in_historical_graph"], False)
        self.assertEqual(rec["adjudication_disposition"], "UNSUPPORTED_EDGE_REMOVE")
        self.assertEqual(rec["rejection_reason"], "LOCATOR_AND_SOURCE_DO_NOT_SUPPORT_EDGE")

    # EDGE-REJECT-003
    def test_003_active_edge_count_minus_one(self):
        self.assertEqual(len(self.default["edges"]), len(self.graph["edges"]) - 1)
        self.assertEqual(len(self.default["edges"]), 100)
        self.assertEqual(self.default["rejected_unsupported_count"], 1)

    # EDGE-REJECT-004
    def test_004_supported_painan_degree_four(self):
        self.assertEqual(self.default["painan_supported_degree"], 4)

    # EDGE-REJECT-005
    def test_005_actor_degree_minus_one(self):
        before = sum(1 for e in self.graph["edges"] if e["source"] == ACTOR)
        self.assertEqual(self.default["actor_degree"][ACTOR], before - 1)
        self.assertEqual(self.audit["actor_degree"][ACTOR], before)
        self.assertEqual(before, 4)

    # EDGE-REJECT-006
    def test_006_no_other_edge_changes_status(self):
        inactive = [e["id"] for e in self.audit["edges"] if not e["active_in_historical_graph"]]
        self.assertEqual(inactive, [EDGE])
        for o in OTHERS:
            self.assertTrue(next(e for e in self.audit["edges"] if e["id"] == o)["active_in_historical_graph"])

    # EDGE-REJECT-007
    def test_007_rollback_restores_only_pp62(self):
        before = copy.deepcopy(self.overlay)
        rolled = ES.rollback_soft_removal(self.overlay, EDGE)
        self.assertEqual(self.overlay, before)  # input untouched
        res = ES.resolve_active(self.graph, self.reg, rolled, audit=False)
        self.assertEqual(len(res["edges"]), 101)
        rec = ES.get_record(rolled, EDGE)
        self.assertTrue(rec["active_in_historical_graph"])
        self.assertEqual(rec["edge_status"], rec["supersedes_previous_status"])
        self.assertEqual(rec["rollback_status"], "APPLIED")
        # no other edge, registry, variant, mapping, or namespace changed
        for o in OTHERS:
            a = next(e for e in res["edges"] if e["id"] == o)
            b = next(e for e in self.default["edges"] if e["id"] == o)
            self.assertEqual(a, b)
        self.assertEqual(R.load_registry().edge_evidence, self.reg.edge_evidence)
        self.assertEqual(R.config_sha256(), R.recorded_config_sha256())
        self.assertEqual(len([r for r in rolled["records"]]), len(self.overlay["records"]))

    # EDGE-REJECT-008
    def test_008_malabar_locator_not_painan_evidence(self):
        ev = ES.painan_evidence(self.reg, self.overlay, audit=False)
        self.assertNotIn(EDGE, [x["edge_id"] for x in ev])
        for x in ev:
            for k in ("evidence_locator", "place_form_locator", "source_locator"):
                if k == "source_locator" and x["edge_id"] == "PP-000008":
                    continue  # PP-000008 stored locator is known-misplaced; flagged, never evidence
                self.assertNotIn("11787", x.get(k) or "", (x["edge_id"], k))
        pp8 = next(x for x in ev if x["edge_id"] == "PP-000008")
        self.assertTrue(pp8["source_locator_known_misplaced"])

    # EDGE-REJECT-009
    def test_009_default_resolver_excludes(self):
        self.assertNotIn(EDGE, [e["id"] for e in self.default["edges"]])
        self.assertNotIn(EDGE, [e["id"] for e in self.default["display_edges"]])

    # EDGE-REJECT-010
    def test_010_audit_resolver_includes_with_disposition(self):
        e = next(x for x in self.audit["edges"] if x["id"] == EDGE)
        self.assertEqual(e["adjudication_disposition"], "UNSUPPORTED_EDGE_REMOVE")
        self.assertEqual(e["edge_status"], "REJECTED_UNSUPPORTED")
        self.assertFalse(e["active_in_historical_graph"])
        self.assertEqual(e["source_locator"], self.graph["edges"][[x["id"] for x in self.graph["edges"]].index(EDGE)]["source_locator"])

    # EDGE-REJECT-011
    def test_011_serialization_round_trip(self):
        again = ES.loads_overlay(ES.dumps_overlay(self.overlay))
        self.assertEqual(again, self.overlay)
        self.assertEqual(ES.get_record(again, EDGE)["adjudication_disposition"], "UNSUPPORTED_EDGE_REMOVE")
        self.assertEqual(ES.validate_overlay(again), [])

    # EDGE-REJECT-012
    def test_012_unknown_status_fails_validation(self):
        bad = copy.deepcopy(self.overlay)
        bad["records"][0]["edge_status"] = "MAYBE_REJECTED"
        self.assertTrue(ES.validate_overlay(bad))
        missing = copy.deepcopy(self.overlay)
        del missing["records"][0]["rejection_reason"]
        self.assertTrue(ES.validate_overlay(missing))
        self.assertEqual(ES.validate_overlay(self.overlay), [])


class Safeguards(unittest.TestCase):
    def test_graph_source_untouched_and_overlay_separate(self):
        h = hashlib.sha256(GRAPH.read_bytes()).hexdigest()
        self.assertTrue(h.startswith("0917d8ed"))
        ov = ES.load_overlay()
        self.assertEqual([r["edge_id"] for r in ov["records"]], [EDGE])
        self.assertNotIn("evidence_hold", json.dumps(ov))

    def test_overlay_does_not_affect_registry_resolution(self):
        g = json.loads(GRAPH.read_text(encoding="utf-8"))
        reg = R.load_registry()
        res = R.resolve_graph(g, reg)
        self.assertEqual(len(res["edges"]), 101)
        self.assertEqual(res["lost_edges"], 0)


if __name__ == "__main__":
    unittest.main()
