"""Bukti jabatan Bendahara/Bandara di kerajaan-kerajaan abad ke-17: kutipan harus muncul pada baris yang dirujuk.
python3 -B -m unittest tests.test_bendahara_offices_evidence -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "bendahara_offices_evidence.csv"
NEED = ["id", "polity", "file", "line_start", "line_end", "header", "quote", "claim"]


def _norm(s):
    return re.sub(r"\s+", "", s).lower()


class BendaharaOffices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_columns_and_unique_ids(self):
        self.assertEqual(list(self.rows[0].keys()), NEED)
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 14)

    def test_quotes_found_at_locator(self):
        for r in self.rows:
            p = ROOT / r["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {r['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(1 <= a <= b <= len(L), r["id"])
            self.assertIn(_norm(r["quote"]), _norm("".join(L[a - 1:b])), r["id"])

    def test_covers_polities_and_keeps_editor_caveat(self):
        pols = {r["polity"] for r in self.rows}
        self.assertTrue({"Aceh", "Johor", "Indragiri", "Padang"} <= pols)
        self.assertTrue(any("dikoreksi" in r["claim"] or "dooreen" in r["quote"] or "dooreen" in r["claim"] or "dikoreksi" in r["claim"] or "gelar atau nama" in r["claim"] for r in self.rows))

    def test_no_claim_of_derivation(self):
        # tidak ada baris yang menyatakan Bendahara Minangkabau/Padang 'berasal dari' Aceh/Johor tanpa dasar
        for r in self.rows:
            self.assertNotRegex(r["claim"].lower(), r"berasal dari (aceh|johor)")

    def test_indrapura_radja_bandara_rows_from_dr1673(self):
        by = {r["id"]: r for r in self.rows}
        for i in ("BM15", "BM16"):
            self.assertEqual(by[i]["polity"], "Indrapura")
            self.assertEqual(by[i]["file"], "docs/DR/DR1673.md")
            self.assertIn("pernyataan satu pihak", by[i]["claim"].lower())
        self.assertIn("Sacomback", by["BM15"]["quote"])
        self.assertIn("Zeychie Zalam", by["BM16"]["quote"])
        self.assertIn("tidak dijadikan sisi kerabat", by["BM16"]["claim"])      # "oom" tidak diperinci
        self.assertNotRegex(by["BM16"]["claim"].lower(), r"(berasal dari|menurunkan|identik dengan)")

    def test_indrapura_bandara_holders_in_seed_without_kin_or_links(self):
        import json
        seed = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
        h = {x["holder_id"]: x for x in seed["holders"]}
        ids = ("H:BENDAHARA_INDRAPURA_SACOMBACK_1673", "H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673")
        for i in ids:
            x = h[i]
            self.assertEqual((x["holder_kind"], x["title_line_id"], x["polity"], x["identity_status"]),
                             ("TITLED_AT_TIME", "TITLE:BENDAHARA", "INDRAPURA", "UNRESOLVED"))
            self.assertIn("pernyataan satu pihak", x["note"].lower())
            self.assertIn("waktu menjabat tidak diketahui", x["note"].lower())
            self.assertEqual(x["evidence"][0]["locator"]["volume"], "DR1673")
        self.assertIn("Sacomback", h[ids[0]]["evidence"][0]["quote"])
        self.assertIn("Zeychie Zalam", h[ids[1]]["evidence"][0]["quote"])
        for e in seed["kin_edges"]:
            self.assertNotIn(e["from_id"], ids)
            self.assertNotIn(e["to_id"], ids)
        for lk in seed.get("holder_links", []):
            self.assertNotIn(lk["a"], ids)
            self.assertNotIn(lk["b"], ids)

    def test_seed_has_office_without_descent_claims(self):
        import json
        seed = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
        tl = {x["title_line_id"]: x for x in seed["title_lines"]}["TITLE:BENDAHARA"]
        self.assertTrue(tl["multi_polity"])
        mine = {h["holder_id"] for h in seed["holders"] if h.get("title_line_id") == "TITLE:BENDAHARA"}
        self.assertGreaterEqual(len(mine), 7)
        for h in seed["holders"]:
            if h["holder_id"] in mine:
                self.assertEqual(h["identity_status"], "UNRESOLVED")
        linked = [lk for lk in seed.get("holder_links", []) if lk["a"] in mine or lk["b"] in mine]
        self.assertEqual(linked, [])
        edges = [e for e in seed.get("structure_edges", []) if e["from_id"] in mine or e["to_id"] in mine]
        self.assertEqual(edges, [])


if __name__ == "__main__":
    unittest.main()
