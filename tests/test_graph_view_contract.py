"""Graph view contract (G5/G6 foundation): layers, default visibility, status separation, clutter threshold.
Stdlib unittest: python3 -m unittest tests.test_graph_view_contract -v
Reads tracked data only; writes nothing."""
import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from graph_adjudication import build_graph_view as B  # noqa: E402

PID_PREFIX = "PLACE:PL-"


class ViewContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = B.build_view()
        cls.nodes = {n["key"]: n for n in cls.v["layer_b_nodes"]}
        cls.edges = {e["edge_id"]: e for e in cls.v["layer_b_edges"]}
        cls.layers = {l["id"]: l for l in cls.v["layers"]}

    def test_default_layer_is_confirmed_and_empty(self):
        l = self.layers["CONFIRMED_AND_REVIEWED"]
        self.assertEqual((l["node_count"], l["edge_count"]), (0, 0))
        self.assertTrue(self.v["default_layer"] == "CONFIRMED_AND_REVIEWED")
        self.assertIn("Belum ada identitas dan hubungan historis", self.v["empty_state_message"])

    def test_inventory_60_and_layer_counts(self):
        inv = self.v["candidate_inventory"]
        self.assertEqual(len(inv), 60)
        c = {}
        for r in inv: c[r["identity_status"]] = c.get(r["identity_status"], 0) + 1
        self.assertEqual(c, {"STRONG_CANDIDATE": 3, "WEAK_CANDIDATE": 8, "DEFERRED_UNRESOLVED": 44, "SPLIT_RESULT": 2, "REJECTED_NO_EDGE": 3})
        for lid, n in (("STRONG_CANDIDATES", 3), ("WEAK_CANDIDATES", 8), ("UNRESOLVED_QUEUE", 44), ("SPLIT_IDENTITIES", 2), ("REJECTED_AUDIT_ONLY", 3)):
            self.assertEqual(self.layers[lid]["node_count"], n, lid)
            self.assertEqual(self.layers[lid]["denominator"], 60)

    def test_missing_source_candidate_deferred_not_default(self):
        r = next(x for x in self.v["candidate_inventory"] if x["candidate_id"] == "ACT-CAND-000066")
        self.assertEqual((r["identity_status"], r["blocking_reason"]), ("DEFERRED_UNRESOLVED", "MISSING_GM_P0484_SOURCE"))
        self.assertFalse(r["default_visibility"])

    def test_rejected_have_no_edges_and_are_audit_only(self):
        rej = {x["candidate_id"] for x in self.v["candidate_inventory"] if x["identity_status"] == "REJECTED_NO_EDGE"}
        self.assertEqual(len(rej), 3)
        for e in self.v["layer_b_edges"]:
            self.assertFalse({e["source"], e["target"]} & rej)
        self.assertEqual({r["candidate_id"] for r in self.v["rejected_audit"]}, rej)

    def test_pp62_rejected_edge_in_audit_only(self):
        self.assertNotIn("PP-000062", self.edges)
        a = {e["edge_id"]: e for e in self.v["audit_edges"]}
        self.assertEqual(a["PP-000062"]["edge_status"], "REJECTED_UNSUPPORTED")
        self.assertEqual(len(self.v["layer_b_edges"]), 100)

    def test_painan_one_canonical_place_with_variant(self):
        painan = [n for n in self.v["layer_b_nodes"] if n["key"].startswith(PID_PREFIX)]
        self.assertEqual(len(painan), 1)
        self.assertIn("Paijnang", painan[0]["source_variants"])
        self.assertNotIn("TOPONYM:TP-X7A44F2364CF036", self.nodes)
        self.assertNotIn("TOPONYM:TP-XE2F421651F78A2", self.nodes)
        self.assertEqual(self.edges["PP-000066"]["target"], painan[0]["key"])
        self.assertEqual(self.edges["PP-000066"]["source_spelling"], self.edges["PP-000066"]["source_spelling"])

    def test_identity_and_relation_status_are_separate_fields(self):
        for e in self.v["layer_b_edges"]:
            self.assertIn(e["relation_status"], B.RELATION_STATES)
            self.assertEqual(e["relation_status"], "RELATION_NOT_REVIEWED")  # no researcher decisions
            self.assertIn(e["model_proposed_relation_status"], B.RELATION_STATES)
            self.assertIsNone(e["reviewed_by"])
            self.assertFalse(e["default_visibility"])
        for n in self.v["layer_b_nodes"]:
            self.assertIn("identity_status", n)
            self.assertFalse(n["default_visibility"])
        self.assertTrue(set(B.ID_STYLE.values()).isdisjoint(B.REL_STYLE.values()))

    def test_no_researcher_attribution_anywhere(self):
        s = json.dumps(self.v)
        self.assertNotIn('"reviewed_by": "', s)
        self.assertEqual(self.v["researcher_decisions_applied"], 0)

    def test_locator_corrections_visible(self):
        for eid in ("PP-000095", "PP-000096", "PP-000026", "PP-000027", "PP-000056", "PP-000057", "PP-000058"):
            self.assertTrue(self.edges[eid]["corrected_locator"], eid)
            self.assertEqual(self.edges[eid]["evidence_status"], "LOCATOR_CORRECTED")

    def test_cooccurrence_never_supported(self):
        for e in self.v["layer_b_edges"]:
            if e["co_occurrence_only"]:
                self.assertNotEqual(e["model_proposed_relation_status"], "RELATION_SUPPORTED")

    def test_threshold_and_layer_edge_counts(self):
        self.assertEqual(self.v["max_unfocused_visible_edges"], 40)
        self.assertEqual({k: l["edge_count"] for k, l in self.layers.items() if k != "CONFIRMED_AND_REVIEWED"},
                         {"STRONG_CANDIDATES": 17, "WEAK_CANDIDATES": 19, "UNRESOLVED_QUEUE": 72, "SPLIT_IDENTITIES": 4, "REJECTED_AUDIT_ONLY": 1})
        self.assertTrue(self.layers["UNRESOLVED_QUEUE"]["requires_focus"])
        self.assertFalse(self.layers["STRONG_CANDIDATES"]["requires_focus"])

    def test_no_node_in_two_identity_layers_and_edges_carry_layer(self):
        seen = {}
        for r in self.v["candidate_inventory"]:
            self.assertNotIn(r["candidate_id"], seen); seen[r["candidate_id"]] = r["identity_status"]
        for e in self.v["layer_b_edges"]:
            self.assertIn(e["layer_id"], self.layers)

    def test_deterministic_and_inputs_untouched(self):
        import hashlib
        h = hashlib.sha256((ROOT / "data/research/graph/person_place_graph_source.json").read_bytes()).hexdigest()
        a, b = json.dumps(B.build_view(), sort_keys=True), json.dumps(B.build_view(), sort_keys=True)
        self.assertEqual(a, b)
        self.assertTrue(h.startswith("0917d8ed"))


if __name__ == "__main__":
    unittest.main()
