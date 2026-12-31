"""Kontrak Graf Jejaring Wilayah–Aktor–Bukti v2 (`tools/graph_v2/build_graph_v2.py`).
Jalankan: python3 -m unittest tests.test_graph_v2_contract -v
"""
import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from graph_v2 import build_graph_v2 as G2  # noqa: E402
from graph_v2 import serve_local as SL2  # noqa: E402

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan)\b|orang yang sama",
    re.IGNORECASE,
)


class GraphV2ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = G2.build_graph_v2(output_path=None)
        cls.nodes = {n["key"]: n for n in cls.data["nodes"]}
        cls.places = {p["place_id"]: p for p in cls.data["places"]}
        cls.edges = {e["edge_id"]: e for e in cls.data["edges"]}
        cls.audit = {e["edge_id"]: e for e in cls.data["audit_edges"]}

    def test_deterministic_and_baseline_source_untouched(self):
        a = json.dumps(G2.build_graph_v2(output_path=None), sort_keys=True)
        b = json.dumps(G2.build_graph_v2(output_path=None), sort_keys=True)
        self.assertEqual(a, b)
        src_hash = hashlib.sha256((ROOT / "data/research/graph/person_place_graph_source.json").read_bytes()).hexdigest()
        self.assertTrue(src_hash.startswith("0917d8ed"))

    def test_place_registry_v2_and_tp_c002_resolution(self):
        self.assertGreaterEqual(len(self.data["places"]), 28)
        lmap = self.data["metadata"]["legacy_key_to_place_id"]
        self.assertEqual(lmap["TP-C002"], "PL-TIKU")
        self.assertEqual(lmap["TOPONYM:TP-C002"], "PL-TIKU")
        self.assertEqual(lmap["TP-C005"], "PL-SALIDO")
        self.assertIn("Tico", self.places["PL-TIKU"]["source_variants"])
        self.assertIn("Bandar Chalifah", self.places["PL-TIKU"]["source_variants"])
        self.assertIn("Bandhaer Galiffa", self.places["PL-TIKU"]["source_variants"])
        self.assertEqual(lmap["PL-PIENEN-PENDING"], "PL-PAINAN")

    def test_g6_37_relation_decisions_applied_with_status_separation(self):
        adj = self.data["adjudication_summary"]
        self.assertEqual(adj["g6_relation_decisions_applied"], 37)
        g6_active = [e for e in self.data["edges"] if e["source_corpus"] == "G6"]
        c = Counter(e["relation_status"] for e in g6_active)
        self.assertEqual(c["RELATION_SUPPORTED"], 22)
        self.assertEqual(c["RELATION_PARTIALLY_SUPPORTED"], 2)
        self.assertEqual(c["RELATION_NOT_TESTABLE"], 8)
        # 4 RELATION_UNSUPPORTED + PP-000062 in audit_edges
        self.assertEqual(len(self.data["audit_edges"]), 5)
        for bad in ("PP-000043", "PP-000044", "PP-000062", "PP-000071", "PP-000087"):
            self.assertIn(bad, self.audit)
            self.assertNotIn(bad, self.edges)
        # Identity status stays independent of relation_status
        for n in self.data["nodes"]:
            self.assertNotEqual(n.get("identity_status"), "CONFIRMED_IDENTITY")

    def test_all_20_tier1_salido_packets_verified(self):
        adj = self.data["adjudication_summary"]
        self.assertEqual(adj["tier1_na_verified_count"], 20)
        for pid in G2.TIER1_PACKETS_20:
            n = self.nodes[f"ENC:TIER1:{pid}"]
            self.assertEqual(n["epistemic_tier"], "HTR_DIVERIFIKASI_PENELITI")
            self.assertEqual(n["domain"], "ENCLOSURE_SALIDO")

    def test_anti_conflation_padang_1698_baros_keyser_and_cross_corpus(self):
        for k in (
            "COUNCIL:PADANG_1698_PANGLIMA_RADJA",
            "COUNCIL:PADANG_1698_RADJA_DILIER",
            "COUNCIL:PADANG_1698_RADJA_DE_PADANG",
            "COUNCIL:PADANG_1698_RADJA_DARAT",
            "COUNCIL:BAROS_1690_RADIA_DILHIER",
        ):
            self.assertIn(k, self.nodes)
        # Cross-corpus candidate links never perform identity merge
        xc = [e for e in self.data["edges"] if e["edge_kind"] == "CROSS_CORPUS_CANDIDATE"]
        self.assertGreaterEqual(len(xc), 10)
        for e in xc:
            self.assertFalse(e["is_identity_merge"])
            self.assertTrue(e["source"].startswith("RANJI:"))
            self.assertTrue(e["target"].startswith("ACT-CAND-"))

    def test_zero_banned_overclaim_words_in_v2_authorship(self):
        for section in ("timeline", "title_lines", "researcher_glosses"):
            for item in self.data[section]:
                s = json.dumps(item, ensure_ascii=False)
                self.assertIsNone(BANNED_RE.search(s), f"Overclaim hit in {section}: {s}")
        for g in self.data["adjudication_summary"]["anti_conflation_guards"]:
            s = json.dumps(g, ensure_ascii=False)
            self.assertIsNone(BANNED_RE.search(s), f"Overclaim hit in guard: {s}")

    def test_graph_integrity_and_expanded_corpora(self):
        adj = self.data["adjudication_summary"]
        self.assertEqual(self.data["summary"]["total_places"], 75)
        self.assertIn("PL-AMPING_PARAK", self.places)
        self.assertIn("PL-BANTAL", self.places)
        self.assertIn("PL-KOLANG", self.places)
        self.assertIn("PL-SIGUNTUR_DHARMASRAYA", self.places)
        self.assertIn("PL-SITIUNG", self.places)
        self.assertIn("PL-SIJUNJUNG", self.places)
        self.assertIn("PL-BUO_SUMPUR_KUDUS", self.places)
        self.assertIn("PL-LIMUN_TAMBESI", self.places)
        self.assertIn("PL-AGAM", self.places)
        self.assertIn("PL-BANDA", self.places)
        self.assertIn("PL-KAAP", self.places)
        agam_sources = {e["source"] for e in self.data["edges"] if e["target"] == "PL-AGAM"}
        self.assertGreaterEqual(len(agam_sources), 5)
        self.assertTrue(any("PL-TIKU" in self.nodes[s].get("place_ids", []) for s in agam_sources))
        self.assertTrue(any("PL-PARIAMAN" in self.nodes[s].get("place_ids", []) for s in agam_sources))
        swarra_targets = {e["target"] for e in self.data["edges"] if e["source"] == "RANJI:H:SWARRA_RADJA_GALIFFA_1648"}
        self.assertIn("PL-TIKU", swarra_targets)
        self.assertNotIn("PL-ACEH", swarra_targets)
        self.assertEqual(adj["orphaned_nodes_count"], 0)
        self.assertEqual(adj["dangling_active_edges_count"], 0)
        self.assertEqual(adj["dangling_audit_edges_count"], 0)
        self.assertEqual(adj["empty_places_count"], 0)
        self.assertEqual(adj["gt_pagexml_count"], 17)
        self.assertEqual(adj["voc_misconduct_count"], 23)
        self.assertEqual(adj["raad_justitie_count"], 25)
        self.assertEqual(adj["ship_manifests_count"], 18)
        self.assertEqual(adj["care_individuals_count"], 8)
        self.assertEqual(adj["payroll_ledgers_count"], 23)
        self.assertEqual(adj["local_elite_debts_count"], 8)
        self.assertEqual(adj["settlement_4layers_count"], 48)
        self.assertEqual(adj["visum_afschrijving_count"], 20)
        self.assertEqual(adj["assets_consumptie_count"], 11)
        self.assertEqual(adj["mine_economics_count"], 24)
        self.assertEqual(adj["alliance_edges_count"], 12)
        self.assertEqual(adj["title_form_crosswalk_count"], 4)
        self.assertEqual(adj["tambo_nodes_count"], 3)
        self.assertGreaterEqual(len(self.data["audit_rejected_actors"]), 3)

        for e in self.data["edges"]:
            self.assertIn(e["source"], self.nodes)
            self.assertIn(e["target"], self.nodes)
        for e in self.data["audit_edges"]:
            self.assertIn(e["source"], self.nodes)
            self.assertIn(e["target"], self.nodes)

    def test_painan_indrapura_shared_actor_bridges_visible_in_painan_pasisia(self):
        for actor_key in ("ACT-CAND-000049", "ACT-CAND-000015"):
            actor = self.nodes[actor_key]
            self.assertIn("PAINAN_PASISIA", actor.get("domains", []))
            incident_targets = set()
            for e in self.data["edges"]:
                if e["source"] == actor_key:
                    incident_targets.add(e["target"])
                elif e["target"] == actor_key:
                    incident_targets.add(e["source"])
            self.assertIn("PL-PAINAN", incident_targets)
            self.assertIn("PL-INDRAPURA", incident_targets)

    def test_graph_v2_temporal_metrics_and_no_overclaim(self):
        nm = self.data["network_metrics"]
        self.assertIn("shannon_entropy", nm)
        self.assertIn("ei_index", nm)
        gt = nm.get("graph_v2_temporal")
        self.assertIsInstance(gt, dict)
        by_dec = gt.get("by_decade") or []
        self.assertGreaterEqual(len(by_dec), 10)
        self.assertEqual(gt["peak_entropy_decade"]["decade"], "1680-an")

        for i, row in enumerate(by_dec):
            h = row["shannon_entropy_bits"]
            self.assertGreaterEqual(h, 0.0)
            self.assertFalse(str(h).startswith("-"))
            if row["active_places"] >= 1:
                self.assertGreaterEqual(row["effective_places_n1"], 1.0)
            self.assertGreaterEqual(row["evenness_j"], 0.0)
            self.assertLessEqual(row["evenness_j"], 1.0)
            jsd = row["jsd_from_prev_bits"]
            if i == 0:
                self.assertIsNone(jsd)
            elif jsd is not None:
                self.assertGreaterEqual(jsd, 0.0)
                self.assertLessEqual(jsd, 1.0)

        self.assertGreater(gt["fano_5y"]["fano_factor"], 1.0)
        rho = gt["archival_density_proxy"]["spearman_rho_edges_vs_unique_locators"]
        self.assertIsNotNone(rho)
        self.assertGreaterEqual(rho, -1.0)
        self.assertLessEqual(rho, 1.0)
        self.assertGreater(gt["ei_by_zone"]["total_ties"], 0)

        prose = json.dumps({"caution": gt["caution"], "formulas": gt["formulas"]}, ensure_ascii=False)
        self.assertIsNone(BANNED_RE.search(prose))
        self.assertNotIn("hawkes", prose.lower())

        for geo_name in ("paksi_pesisir_selatan_v1.geojson", "banda_sapuluah_v1.geojson"):
            self.assertTrue((ROOT / "tools/graph_v2/web/data" / geo_name).is_file())

    def test_serve_local_load_carto_key_and_app_js_no_overclaim(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text('# comment\nCARTO_BASEMAP_KEY="dummy-local-key"\n', encoding="utf-8")
            with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "", "PUBLIC_CARTO_BASEMAP_KEY": ""}):
                self.assertEqual(SL2.load_carto_key(env_file), "dummy-local-key")
            with patch.dict(os.environ, {"CARTO_BASEMAP_KEY": "env-override-key"}):
                self.assertEqual(SL2.load_carto_key(env_file), "env-override-key")

        app_src = (ROOT / "tools/graph_v2/web/app.js").read_text(encoding="utf-8")
        m_bif = re.search(r"const BIFURCATION_CHAINS = \[(.*?)\];", app_src, re.DOTALL)
        self.assertIsNotNone(m_bif)
        self.assertIsNone(BANNED_RE.search(m_bif.group(1)))
        m_paradox = re.search(r'<div class="paradox-banner"[^>]*>(.*?)</div>', app_src, re.DOTALL)
        self.assertIsNotNone(m_paradox)
        self.assertIsNone(BANNED_RE.search(m_paradox.group(1)))

    def test_indrapura_actor_connectivity_and_clean_display_labels(self):
        # 3 G6 actors on Indrapura must now connect directly to PL-INDRAPURA
        direct_indra = set()
        for e in self.data["edges"]:
            if e["source"] == "PL-INDRAPURA":
                direct_indra.add(e["target"])
            elif e["target"] == "PL-INDRAPURA":
                direct_indra.add(e["source"])
        for ak in ("ACT-CAND-000057", "ACT-CAND-000061", "ACT-CAND-000065", "ENC:ACTOR:JURA_MEDA_1731"):
            self.assertIn(ak, direct_indra)

        # No non-evidence node may carry HTR/GT/RVJ/MC/CARE code prefixes in display_label
        for n in self.data["nodes"]:
            if n["kind"] == "EVENT_EVIDENCE":
                self.assertTrue(n["is_evidence_node"], n["key"])
            else:
                self.assertFalse(n["is_evidence_node"], n["key"])
                dl = n.get("display_label", "")
                self.assertTrue(dl, n["key"])
                for bad_pref in ("[HTR", "[GT", "[RVJ", "[VOC-MC", "[CARE", "[SM-"):
                    self.assertNotIn(bad_pref, dl, n["key"])

        # Every one of the 49 places must have at least 1 connected human/council actor when evidence nodes are hidden
        for pl in self.data["places"]:
            pid = pl["place_id"]
            has_actor = any(
                (not self.nodes[e["source"]]["is_evidence_node"])
                and (not self.nodes[e["target"]]["is_evidence_node"])
                and (pid in (e.get("place_ids") or []) or e["source"] == pid or e["target"] == pid)
                and (self.nodes[e["source"]]["kind"] in ("ACTOR", "COUNCIL_OFFICE") or self.nodes[e["target"]]["kind"] in ("ACTOR", "COUNCIL_OFFICE"))
                for e in self.data["edges"]
            )
            self.assertTrue(has_actor, f"{pid} has 0 non-evidence actors")

    def test_five_domain_bfs_connectivity_and_northern_pasisia_actors(self):
        from collections import defaultdict, deque
        for pid in ("PL-AIR_BANGIS", "PL-NATAL", "PL-PAUH", "PL-KOTO_TANGAH", "PL-PARIAMAN", "PL-TIKU", "PL-ULAKAN", "PL-PASAMAN", "PL-SINGKIL", "PL-BAROS", "PL-AGAM"):
            self.assertIn(pid, self.nodes, f"Missing place {pid}")
        for ak in ("POL:RADJA_POETI_1680", "POL:ABDUL_JALIL_1740", "POL:SIRIJ_PADUCCA_TIKU_1660", "POL:REGENTEN_AIR_BANGIS_1693", "POL:BAGINDA_MAHARADJA_NATAL_1760", "POL:REGENTEN_SINGKIL_1672_1707"):
            self.assertIn(ak, self.nodes, f"Missing Northern/Central Pasisia actor {ak}")
        for dom in ("ALL", "PAINAN_PASISIA", "ENCLOSURE_SALIDO", "PAGARUYUNG_RANTAU", "G6_BASELINE"):
            for pl in self.data["places"]:
                pid = pl["place_id"]
                adj = defaultdict(set)
                actors = set()
                for e in self.data["edges"]:
                    sn, tn = self.nodes[e["source"]], self.nodes[e["target"]]
                    if sn["is_evidence_node"] or tn["is_evidence_node"]:
                        continue
                    ed = e.get("domains") or [e["domain"]]
                    if dom != "ALL" and dom not in ed:
                        continue
                    if pid not in (e.get("place_ids") or []) and e["source"] != pid and e["target"] != pid:
                        continue
                    adj[e["source"]].add(e["target"])
                    adj[e["target"]].add(e["source"])
                    if sn["kind"] != "PLACE":
                        actors.add(sn["key"])
                    if tn["kind"] != "PLACE":
                        actors.add(tn["key"])
                if not actors:
                    continue
                seen = {pid}
                q = deque([pid])
                while q:
                    cur = q.popleft()
                    for nxt in adj[cur]:
                        if nxt not in seen:
                            seen.add(nxt)
                            q.append(nxt)
                disconnected = [a for a in actors if a not in seen]
                self.assertEqual(disconnected, [], f"{pid} in {dom} has disconnected actors: {disconnected[:5]}")

    def test_v2_1_panglima_regen_integration_and_radja_alam_guards(self):
        self.assertEqual(self.data["schema"], "westkust_graph_v2/2.1.1")
        dom_ids = {d["id"] for d in self.data["metadata"]["domains"]}
        self.assertIn("PANGLIMA_REGEN", dom_ids)

        for key in (
            "POL:SOUTAN_TJAJA_LADING_PAINAN_1712",
            "POL:RADJA_CARBOUW_PAINAN_BATAVIA_1743",
            "POL:RADJA_ADIEL_KITJIK_SALIDO_1752",
            "POL:DATOE_MOEDA_BANDAHARA_HITAM_SUNGAI_PAGU_1759",
            "POL:PONGLOE_RADJA_ALAM_PADANG_1716",
            "POL:PRINS_BAGENDA_RADJA_ALAM_PAGARUYUNG_1726",
            "EVD:SALIDO_RECOGNITIE_NASTE_BEQUAAM_1719_1752",
            "EVD:INDRAPURA_20_MANTRI_CONTRACT_1749_1756",
        ):
            self.assertIn(key, self.nodes)
            self.assertIn("PANGLIMA_REGEN", self.nodes[key].get("domains", []))

        guard_ids = {g["id"] for g in self.data["adjudication_summary"]["anti_conflation_guards"]}
        self.assertIn("GUARD-RADJA-ALAM-5-HOMONYMS", guard_ids)
        self.assertIn("GUARD-COUNCIL-12-8-20", guard_ids)


if __name__ == "__main__":
    unittest.main()
