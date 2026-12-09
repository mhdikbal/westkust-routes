"""Pemetaan kandidat ranji <-> graf 8089: hanya kandidat, makna tautan dipisah, kunci nyata di benih dan sumber graf.
python3 -B -m unittest tests.test_ranji_graph_candidates -v"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
SEED = json.loads((D / "adat_tree_seed.json").read_text(encoding="utf-8"))
GRAPH = json.loads((ROOT / "data/research/graph/person_place_graph_source.json").read_text(encoding="utf-8"))


def _rows(name):
    with open(D / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class RanjiGraphCandidates(unittest.TestCase):
    def test_passage_overlap_is_not_identity(self):
        rows = _rows("ranji_graph_candidates.csv")
        self.assertEqual(len(rows), 13)
        ids = {h["holder_id"] for h in SEED["holders"]} | {k["edge_id"] for k in SEED["kin_edges"]} | {e["edge_id"] for e in SEED.get("structure_edges", [])}
        edges = {e["id"]: e for e in GRAPH["edges"]}
        for r in rows:
            self.assertIn(r["ranji_id"], ids)
            self.assertIn(r["graph_edge"], edges)
            self.assertEqual(edges[r["graph_edge"]]["source"], r["graph_actor"])
            self.assertEqual(r["mapping_status"], "KANDIDAT")
            self.assertTrue(r["join_semantics"].startswith("DISEBUT_DALAM_BAGIAN_YANG_SAMA"))
            self.assertIn("bukan kandidat identitas", r["join_semantics"])
            self.assertIn(r["graph_status"], {"UNRESOLVED", "WEAK_CANDIDATE"})   # tidak ada yang disetujui

    def test_title_form_candidates_labeled_hypothesis(self):
        rows = _rows("title_form_candidates.csv")
        self.assertGreaterEqual(len(rows), 3)
        titles = {t["title_line_id"] for t in SEED["title_lines"]}
        actors = {n["id"] for n in GRAPH["nodes"]}
        for r in rows:
            self.assertIn(r["title_line"], titles)
            self.assertIn(r["graph_actor"], actors)
            self.assertEqual(r["join_semantics"], "BENTUK_GELAR_SAMA")
            self.assertEqual(r["mapping_status"], "KANDIDAT")
            self.assertIn("identitas individu tidak ditetapkan", r["note"])
            self.assertIn("hipotesis", r["note"].lower())

    def test_no_forbidden_columns_or_confirmed(self):
        for name in ("ranji_graph_candidates.csv", "title_form_candidates.csv"):
            text = (D / name).read_text(encoding="utf-8")
            head = text.split("\n", 1)[0].lower()
            for bad in ("skor", "score", "weight", "bobot", "peringkat"):
                self.assertNotIn(bad, head)
            self.assertNotIn("CONFIRMED", text)


if __name__ == "__main__":
    unittest.main()
