"""Pohon ranji: (1) pejabat VOC / orang Eropa tidak masuk pohon (hanya daftar pengecualian); (2) garis gelar yang sama dihubungkan berurutan
menurut tahun (TITLE_CHAIN), bukan sebagai suksesi."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))
SEED = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))


class RanjiClean(unittest.TestCase):
    def test_no_european_in_tree_but_kept_in_seed(self):
        euro = {h["holder_id"] for h in SEED["holders"] if h["holder_kind"] == "EUROPEAN_BESTOWED"}
        self.assertEqual(len(euro), 3)
        self.assertFalse(euro & {h["id"] for h in V["holders"]})
        self.assertEqual({x["id"] for x in V["voc_excluded"]}, euro)
        for x in V["voc_excluded"]:
            self.assertEqual(x["reason"], "EUROPEAN_BESTOWED")
        for e in V["edges"]:
            self.assertFalse({e["from"], e["to"]} & euro)

    def test_title_chain_connects_each_line_in_year_order(self):
        per_place_lines = {"TITLE:RADJA_NANGSATTI"}
        by = {}
        for h in V["holders"]:
            tid = h["title_line_id"]
            if not tid:
                continue
            if tid in per_place_lines:
                if h["place_id"] != "PLACE:UMUM":
                    by.setdefault((tid, h["place_id"]), []).append(h)
            else:
                by.setdefault((tid, None), []).append(h)
        chain = [e for e in V["edges"] if e["type"] == "TITLE_CHAIN"]
        self.assertEqual(len(chain), sum(len(v) - 1 for v in by.values() if len(v) > 1))
        hm = {h["id"]: h for h in V["holders"]}
        for e in chain:
            a, b = hm[e["from"]], hm[e["to"]]
            self.assertEqual(a["title_line_id"], b["title_line_id"])
            self.assertLessEqual(a["period"][0], b["period"][0])
            self.assertIn("bukan suksesi", e["note"])
            self.assertNotIn("relation_type", e)
            if a["title_line_id"] in per_place_lines:
                self.assertEqual(a["place_id"], b["place_id"])
                self.assertNotEqual(a["place_id"], "PLACE:UMUM")

    def test_no_titled_holder_is_isolated_when_line_has_two_or_more(self):
        per_place_lines = {"TITLE:RADJA_NANGSATTI"}
        cnt = {}
        for h in V["holders"]:
            tid = h["title_line_id"]
            if not tid:
                continue
            key = (tid, h["place_id"]) if tid in per_place_lines else (tid, None)
            if tid in per_place_lines and h["place_id"] == "PLACE:UMUM":
                continue
            cnt[key] = cnt.get(key, 0) + 1
        touched = set()
        for e in V["edges"]:
            if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER", "TITLE_CHAIN"):
                touched |= {e["from"], e["to"]}
        for h in V["holders"]:
            tid = h["title_line_id"]
            if not tid:
                continue
            if tid in per_place_lines and h["place_id"] == "PLACE:UMUM":
                continue
            key = (tid, h["place_id"]) if tid in per_place_lines else (tid, None)
            if cnt.get(key, 0) > 1:
                self.assertIn(h["id"], touched, h["id"])

    def test_chain_is_not_a_kin_or_link_in_seed(self):
        self.assertFalse([e for e in SEED["kin_edges"] if e["edge_id"].startswith("TC:")])


if __name__ == "__main__":
    unittest.main()
