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

    def test_researcher_glosses_display_only(self):
        g = {n["key"]: n for n in self.v["layer_b_nodes"]}
        for k, text in (("ACT-CAND-000039", "Orang Sungai Pagu"), ("ACT-CAND-000049", "Orang Sungai Pagu"), ("ACT-CAND-000056", "Maharajo Lelo")):
            self.assertIn(text, g[k]["researcher_gloss"]["gloss"], k)
            self.assertFalse(g[k]["researcher_gloss"]["identity_confirmed"])
            self.assertNotEqual(g[k]["identity_status"], "CONFIRMED_IDENTITY")
            self.assertIsNone(g[k]["reviewed_by"])
        # ejaan sumber tidak diganti oleh glosa
        self.assertIn("Songy Pangouwers", g["ACT-CAND-000039"]["label"])
        self.assertIn("Maharadja Leyla", g["ACT-CAND-000056"]["label"])
        self.assertEqual(sorted(k for k, n in g.items() if "researcher_gloss" in n),
                         sorted(["ACT-CAND-000039", "ACT-CAND-000049", "ACT-CAND-000056", "ACT-CAND-000014", "ACT-CAND-000030", "ACT-CAND-000046", "ACT-CAND-000047", "ACT-CAND-000054",
                                  "ACT-CAND-000017", "ACT-CAND-000032", "TOPONYM:TP-X00A67C86BF43DE"]))

    def test_researcher_hypothesis_glosses_magsorssa_and_cottatenga(self):
        g = {n["key"]: n for n in self.v["layer_b_nodes"]}
        for k in ("ACT-CAND-000017", "ACT-CAND-000032"):
            x = g[k]["researcher_gloss"]
            self.assertEqual(x["gloss_kind"], "NAME_FORM_HYPOTHESIS")
            self.assertIn("Mansur Syah", x["gloss"])
            self.assertIn("hipotesis", x["gloss"].lower())
            self.assertFalse(x["identity_confirmed"])
            self.assertNotEqual(g[k]["identity_status"], "CONFIRMED_IDENTITY")
            self.assertIn("Magsorssa", g[k]["label"])
        # dua kandidat bernama sama tetap terpisah (PP-000071 UNSUPPORTED = soal identitas)
        self.assertIn("ACT-CAND-000017", g); self.assertIn("ACT-CAND-000032", g)
        c = g["TOPONYM:TP-X00A67C86BF43DE"]["researcher_gloss"]
        self.assertEqual(c["gloss_kind"], "PLACE_IDENTIFICATION")
        self.assertIn("Koto Tangah", c["gloss"])
        self.assertEqual(g["TOPONYM:TP-X00A67C86BF43DE"]["label"], "Cottatenga")  # ejaan sumber tetap

    def test_title_line_and_office_glosses(self):
        g = {n["key"]: n for n in self.v["layer_b_nodes"]}
        for k in ("ACT-CAND-000014", "ACT-CAND-000030", "ACT-CAND-000046", "ACT-CAND-000047"):
            x = g[k]["researcher_gloss"]
            self.assertEqual(x["gloss_kind"], "TITLE_LINE", k)
            self.assertIn("garis gelar", x["gloss"].lower())
            self.assertFalse(x["identity_confirmed"])
        self.assertEqual(g["ACT-CAND-000054"]["researcher_gloss"]["gloss_kind"], "OFFICE")
        # Poety bukan nama orang tunggal; label sumber tetap
        self.assertIn("Poety", g["ACT-CAND-000030"]["label"])
        self.assertIn("Radja Carbou", g["ACT-CAND-000047"]["label"])

    def test_title_lines_are_not_persons(self):
        tl = {x["title_line_id"]: x for x in self.v["title_lines"]}
        self.assertEqual(sorted(tl), ["TITLE:POETY", "TITLE:RADJA_CARBOU"])
        for x in tl.values():
            self.assertEqual(x["kind"], "TITLE_LINE")
            self.assertEqual(x["holder_model"], "UNKNOWN_SUCCESSIVE_HOLDERS")
            self.assertFalse(x["individual_identity_claimed"])
            self.assertIn("bukan orang", self.v["title_lines_note"].lower())
            for cid in x["member_candidates"]:
                self.assertIn(cid, self.nodes)
                self.assertEqual(self.nodes[cid]["title_line_id"], x["title_line_id"])
                self.assertNotEqual(self.nodes[cid]["identity_status"], "CONFIRMED_IDENTITY")
        self.assertEqual((tl["TITLE:POETY"]["attestation_count"], tl["TITLE:RADJA_CARBOU"]["attestation_count"]), (63, 21))
        self.assertEqual(tl["TITLE:POETY"]["member_candidates"], ["ACT-CAND-000014", "ACT-CAND-000030", "ACT-CAND-000046"])
        self.assertIn("Assenina Poety", tl["TITLE:POETY"]["excluded_homonym"])
        self.assertEqual(tl["TITLE:POETY"]["location_status"], "OPEN_TRACING")

    def test_alias_links_one_holder_at_a_time_not_whole_line(self):
        c = next(x for x in self.v["title_lines"] if x["title_line_id"] == "TITLE:RADJA_CARBOU")
        self.assertEqual({a["year"] for a in c["alias_statements"]}, {1663, 1681})
        for a in c["alias_statements"]:
            self.assertEqual(a["scope"], "HOLDER_AT_TIME")
            self.assertIn("alias", a["quote"])
        self.assertEqual(c["exonym_origin"]["layer"], "L1_VOC_EXONYM")
        self.assertIn("buffels", c["exonym_origin"]["statement"])
        self.assertGreaterEqual(len(c["succession_hints"]), 1)
        poety = next(x for x in self.v["title_lines"] if x["title_line_id"] == "TITLE:POETY")
        self.assertEqual(poety["succession_hints"][0]["kind"], "SUCCESSION_WITHIN_KIN")
        self.assertEqual(len(self.v["candidate_inventory"]), 60)
        self.assertFalse([n for n in self.v["layer_b_nodes"] if n["key"].startswith("TITLE:")])

    def test_deterministic_and_inputs_untouched(self):
        import hashlib
        h = hashlib.sha256((ROOT / "data/research/graph/person_place_graph_source.json").read_bytes()).hexdigest()
        a, b = json.dumps(B.build_view(), sort_keys=True), json.dumps(B.build_view(), sort_keys=True)
        self.assertEqual(a, b)
        self.assertTrue(h.startswith("0917d8ed"))


class DecisionApplication(unittest.TestCase):
    """Opt-in application of researcher decisions (fixture CSV, never the researcher's working file)."""
    HEAD = ["decision_id", "decision_domain", "target_id", "model_recommendation", "researcher_decision", "researcher_identifier",
            "researcher_decision_date", "researcher_evidence_locator", "researcher_note", "authority_status"]

    @classmethod
    def setUpClass(cls):
        import csv, tempfile
        E, P = "EXPLICIT_RESEARCHER_DECISION", "PENDING_RESEARCHER_DECISION"
        rows = [
            ["D-1", "GRAPH_IDENTITY", "ACT-CAND-000039", "KEEP_STRONG", "ACCEPT", "Peneliti", "2026-12-02", "loc039", "n039", E],
            ["D-2", "GRAPH_IDENTITY", "ACT-CAND-000052", "PROMOTE_TO_STRONG", "ACCEPT", "Peneliti", "2026-12-02", "loc052", "n052", E],
            ["D-3", "GRAPH_IDENTITY", "ACT-CAND-000064", "KEEP_WEAK", "MODIFY", "Peneliti", "2026-12-02", "same person as 052", "n064", E],
            ["D-4", "GRAPH_SPLIT_MERGE", "ACT-CAND-000049", "PROPOSE_SPLIT", "ACCEPT", "Peneliti", "2026-12-02", "loc049", "n049", E],
            ["D-5", "GRAPH_IDENTITY", "ACT-CAND-000054", "KEEP_STRONG", "", "", "", "", "", P],
            ["D-6", "GRAPH_IDENTITY", "ACT-CAND-000014", "DEFER_NEW_EVIDENCE_REQUIRED", "ACCEPT", "Peneliti", "2026-12-02", "x", "x", P],
            ["D-7", "GRAPH_RELATION", "PP-000005", "RELATION_NOT_TESTABLE", "ACCEPT", "Peneliti", "2026-12-02", "x", "x", E],
        ]
        cls.tmp = tempfile.TemporaryDirectory()
        cls.csv = Path(cls.tmp.name) / "d.csv"
        with open(cls.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(cls.HEAD); w.writerows(rows)
        cls.base = B.build_view()
        cls.v = B.build_view(decisions_csv=cls.csv)
        cls.n = {n["key"]: n for n in cls.v["layer_b_nodes"]}
        cls.layers = {l["id"]: l for l in cls.v["layers"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_default_build_unchanged(self):
        self.assertEqual(self.base["researcher_decisions_applied"], 0)

    def test_only_explicit_identity_and_split_decisions_applied(self):
        self.assertEqual(self.v["researcher_decisions_applied"], 4)
        self.assertEqual(self.v["researcher_decisions_ignored"], {"NOT_EXPLICIT": 1, "UNSUPPORTED_DOMAIN": 1})
        self.assertEqual(self.n["ACT-CAND-000039"]["researcher_decision"]["decision_id"], "D-1")
        self.assertNotIn("researcher_decision", self.n["ACT-CAND-000054"])
        self.assertNotIn("researcher_decision", self.n["ACT-CAND-000014"])

    def test_accept_never_confirms_identity(self):
        self.assertNotIn("CONFIRMED_IDENTITY", {n.get("identity_status") for n in self.v["layer_b_nodes"]})
        self.assertEqual(self.n["ACT-CAND-000039"]["identity_status"], "STRONG_CANDIDATE")
        self.assertEqual((self.layers["CONFIRMED_AND_REVIEWED"]["node_count"], self.layers["CONFIRMED_AND_REVIEWED"]["edge_count"]), (0, 0))
        self.assertEqual(self.n["ACT-CAND-000039"]["reviewed_by"], "Peneliti")

    def test_promote_moves_052_to_strong_layer(self):
        self.assertEqual(self.n["ACT-CAND-000052"]["identity_status"], "STRONG_CANDIDATE")
        self.assertEqual((self.layers["STRONG_CANDIDATES"]["node_count"], self.layers["WEAK_CANDIDATES"]["node_count"]), (4, 7))
        self.assertEqual(sum(l["node_count"] for k, l in self.layers.items() if k != "CONFIRMED_AND_REVIEWED"), 60)

    def test_same_person_is_link_not_merge(self):
        self.assertEqual(self.n["ACT-CAND-000064"]["same_person_candidate_of"], "ACT-CAND-000052")
        self.assertEqual(self.n["ACT-CAND-000052"]["same_person_candidate_of"], "ACT-CAND-000064")
        self.assertIn("ACT-CAND-000064", self.n)
        self.assertEqual(self.n["ACT-CAND-000064"]["identity_status"], "WEAK_CANDIDATE")

    def test_split_accepted_but_not_applied_to_structure(self):
        self.assertEqual(self.n["ACT-CAND-000049"]["split_decision"], "ACCEPTED_NOT_YET_APPLIED")
        self.assertEqual(self.n["ACT-CAND-000049"]["identity_status"], "STRONG_CANDIDATE")
        self.assertEqual(len(self.v["layer_b_edges"]), len(self.base["layer_b_edges"]))

    def test_notice_reflects_applied_count_and_inventory(self):
        self.assertNotIn("masih kosong", self.v["adjudication_notice"])
        inv = {i["candidate_id"]: i for i in self.v["candidate_inventory"]}
        self.assertEqual(inv["ACT-CAND-000039"]["researcher_decision"]["decision"], "ACCEPT")
        self.assertIsNone(inv["ACT-CAND-000054"]["researcher_decision"])
        self.assertIn("masih kosong", self.base["adjudication_notice"])


if __name__ == "__main__":
    unittest.main()
