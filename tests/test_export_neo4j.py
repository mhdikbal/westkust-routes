"""Ekspor benih pohon adat ke Neo4j (Cypher): setara isi benih, bukti ikut terbawa, tidak ada klaim yang tidak tertulis.
python3 -B -m unittest tests.test_export_neo4j -v"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import export_neo4j as N  # noqa: E402

SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
CLAIMS = ROOT / "data" / "research" / "adat_tree" / "secondary_claims.json"


class ExportNeo4j(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.claims = json.loads(CLAIMS.read_text(encoding="utf-8"))
        cls.g = N.build_graph(cls.seed, cls.claims)
        cls.cy = N.to_cypher(cls.g)

    def nodes(self, label):
        return [n for n in self.g["nodes"] if n["label"] == label]

    def rels(self, typ):
        return [r for r in self.g["rels"] if r["type"] == typ]

    def test_node_counts_equal_seed(self):
        s = self.seed
        self.assertEqual(len(self.nodes("TitleLine")), len(s["title_lines"]))
        self.assertEqual(len(self.nodes("Holder")), len(s["holders"]))
        self.assertEqual(len(self.nodes("Structure")), len(s["structures"]))
        self.assertEqual(len(self.nodes("Seat")), len(s["seats"]))
        self.assertEqual(len(self.nodes("PlaceNote")), len(s["place_notes"]))
        self.assertEqual(len(self.nodes("SecondaryClaim")), len(self.claims["claims"]))

    def test_relationship_counts_equal_seed(self):
        s = self.seed
        self.assertEqual(len(self.rels("KIN")), len(s["kin_edges"]))
        self.assertEqual(len(self.rels("POSSIBLE_SAME_HOLDER")), len(s["holder_links"]))
        self.assertEqual(sum(len(self.rels(k)) for k in ("MEMBAWAHI", "ASAL_USUL_WILAYAH", "RANTAU_PENGARUH")), len(s["structure_edges"]))
        self.assertEqual(len(self.rels("SEAT_IN")), len(s["seats"]))
        titled = [h for h in s["holders"] if h["holder_kind"] == "TITLED_AT_TIME"]
        self.assertEqual(len(self.rels("HOLDS_TITLE")), len(titled))
        self.assertEqual(len(self.rels("EXONYM_OF")), sum(1 for t in s["title_lines"] if t.get("exonym_of")))

    def test_every_evidence_bearing_relationship_carries_quote_and_locator(self):
        for typ in ("KIN", "MEMBAWAHI", "ASAL_USUL_WILAYAH"):
            for r in self.rels(typ):
                p = r["props"]
                self.assertTrue(p["quote"].strip(), r)
                self.assertTrue(p["volume"] and p["line_start"] > 0, r)
        for r in self.rels("ATTESTED_BY"):
            self.assertIn(r["end_label"], ("Evidence",))
        ev = self.nodes("Evidence")
        self.assertTrue(ev)
        for n in ev:
            self.assertTrue(n["props"]["quote"].strip() and n["props"]["volume"])

    def test_no_confirmed_identity_and_candidate_links_only(self):
        for n in self.nodes("Holder"):
            self.assertNotEqual(n["props"]["identity_status"], "CONFIRMED")
        for r in self.rels("POSSIBLE_SAME_HOLDER"):
            self.assertEqual(r["props"]["status"], "CANDIDATE")
        self.assertNotRegex(self.cy, r'(identity_status|status|gloss_status): "CONFIRMED"')   # catatan "tidak pernah CONFIRMED" boleh
        g = {n["id"]: n for n in self.nodes("TitleLine")}["TITLE:ACHMET_CHIA_MINANGKABAU"]["props"]
        self.assertEqual(g["researcher_gloss_status"], "HYPOTHESIS_RESEARCHER")
        self.assertTrue(g["researcher_gloss"].startswith("Ahmad Syah"))

    def test_no_invented_relationship_types(self):
        allowed = {"HOLDS_TITLE", "KIN", "POSSIBLE_SAME_HOLDER", "EXONYM_OF", "EXONYM_CANDIDATE_OF", "SEAT_IN", "MEMBAWAHI",
                   "ASAL_USUL_WILAYAH", "RANTAU_PENGARUH", "ATTESTED_BY", "ALIAS_OF", "ABOUT"}
        self.assertTrue({r["type"] for r in self.g["rels"]} <= allowed)
        self.assertNotIn("MAMAK_DARI", self.cy)          # mamak-kemenakan tidak pernah disimpulkan tanpa pernyataan sumber
        self.assertNotIn("MEMVALIDASI", self.cy)
        self.assertNotIn("confidence_score", self.cy)    # tidak ada skor buatan; hanya confidence HIGH/MEDIUM/LOW dari benih

    def test_kin_keeps_dutch_term_and_caveat(self):
        k = {r["props"]["edge_id"]: r for r in self.rels("KIN")}["K:MAMOELIA_RADJA_DEWI_1673"]
        self.assertEqual((k["start"], k["end"]), ("H:RADJA_MAMOELIA_1673", "H:RADJA_DEWI_1673"))
        self.assertEqual(k["props"]["relation_type"], "PARENT_CHILD")
        self.assertEqual(k["props"]["kin_term_source"], "dochter")
        self.assertTrue(k["props"]["interpretation_caveat"])

    def test_multi_polity_and_polity_property(self):
        t = {n["id"]: n for n in self.nodes("TitleLine")}["TITLE:JANG_DE_PERTUAN"]
        self.assertTrue(t["props"]["multi_polity"])
        h = {n["id"]: n for n in self.nodes("Holder")}
        self.assertEqual(h["H:JDP_INDRAGIRI_1664"]["props"]["polity"], "INDRAGIRI")
        self.assertEqual((h["H:RADJA_MAMOULIA_SILLIDA_1663"]["props"]["period_start"], h["H:RADJA_MAMOULIA_SILLIDA_1663"]["props"]["period_end"]), (1663, 1664))

    def test_secondary_claims_keep_relation_to_primary(self):
        c = {n["id"]: n for n in self.nodes("SecondaryClaim")}["W-MAMULIA-INDERAPURA-DEWI"]
        self.assertEqual(c["props"]["relation_to_primary"], "BERBEDA")
        about = [r for r in self.rels("ABOUT") if r["start"] == "W-MAMULIA-INDERAPURA-DEWI"]
        self.assertIn("H:RADJA_MAMOELIA_1673", {r["end"] for r in about})

    def test_cypher_is_deterministic_and_well_formed(self):
        self.assertEqual(self.cy, N.to_cypher(N.build_graph(self.seed, self.claims)))
        self.assertIn("CREATE CONSTRAINT", self.cy)
        stmts = [s for s in self.cy.split(";\n") if s.strip() and not s.strip().startswith("//")]
        self.assertGreater(len(stmts), 100)
        # semua literal string dibuat oleh json.dumps; setelah dibuang, tidak boleh ada tanda kutip tersisa
        stripped = re.sub(r'"(?:[^"\\]|\\.)*"', "S", self.cy)
        self.assertNotIn('"', stripped)
        self.assertNotIn("'", re.sub(r"//[^\n]*", "", stripped))

    def test_cli_writes_cypher_and_csv(self):
        with tempfile.TemporaryDirectory() as td:
            N.main(["--out", td])
            out = Path(td)
            self.assertTrue((out / "adat_tree.cypher").read_text(encoding="utf-8").startswith("// "))
            for name in ("nodes.csv", "relationships.csv", "README.md"):
                self.assertTrue((out / name).exists(), name)
            self.assertIn("validator", (out / "README.md").read_text(encoding="utf-8").lower())


if __name__ == "__main__":
    unittest.main()
