"""Attestasi bentuk 'Siry/Sri Nara' di korpus (daftar perwakilan, dibaca manual): kutipan ada di baris, kelompok bentuk terpisah,
tidak ada penautan identitas, pernyataan asal-usul DR1673 masuk benih sebagai glosa peneliti (hipotesis).
python3 -B -m unittest tests.test_siry_nara_attestations -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "research" / "adat_tree" / "siry_nara_attestations.csv"
SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
COLS = ["id", "form_group", "polity_reading", "year", "file", "line_start", "line_end", "quote", "in_seed", "role_note"]


def _n(s):
    return re.sub(r"\s+", "", s).replace("­", "").lower()


def _seed_locators():
    s = json.loads(SEED.read_text(encoding="utf-8"))
    out = []
    def add(l):
        try:
            out.append((l["file"], int(l["line_start"]), int(l["line_end"])))
        except Exception:
            pass
    for k in ("holders", "structures", "seats", "place_notes", "alias_statements"):
        for x in s.get(k, []):
            for e in x.get("evidence") or []:
                add(e["locator"])
    for k in s["kin_edges"] + s.get("structure_edges", []):
        add(k["locator"])
    return out


class SiryNaraAttestations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))

    def test_shape(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        for r in self.rows:
            for bad in ("skor", "score", "weight", "bobot", "peringkat"):
                self.assertNotIn(bad, " ".join(COLS))
            self.assertTrue(r["quote"].strip() and r["role_note"].strip() and r["polity_reading"].strip(), r["id"])

    def test_quotes_at_locator(self):
        for r in self.rows:
            p = ROOT / r["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {r['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_in_seed_flag_matches_seed(self):
        loc = _seed_locators()
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            inside = any(f == r["file"] and s <= b and a <= e for f, s, e in loc)
            self.assertEqual(r["in_seed"], "ya" if inside else "tidak", r["id"])

    def test_forms_kept_apart_and_nothing_linked(self):
        groups = {r["form_group"] for r in self.rows}
        self.assertTrue({"SIRY_NARA_SILLIDA", "SIRI_NARA_WANGSA_ACEH", "SIRI_NARRA_DIRADJA_JOHOR", "SINARO_SOETAN_MOEDO_PASAMAN", "DILUAR_KELOMPOK"} <= groups)
        for r in self.rows:
            self.assertNotRegex(r["role_note"].lower(), r"(adalah orang yang sama|identik dengan|sama dengan titel)", r["id"])
        wangsa = [r for r in self.rows if r["form_group"] == "SIRI_NARA_WANGSA_ACEH"]
        self.assertTrue(wangsa and all("tidak disatukan" in r["role_note"] or "terpisah" in r["role_note"] for r in wangsa))

    def test_origin_statement_in_seed_as_candidate_reading(self):
        r = next(x for x in self.rows if x["id"] == "SN06")
        self.assertEqual(r["in_seed"], "ya")
        self.assertIn("HYPOTHESIS_RESEARCHER", r["role_note"])
        self.assertIn("hipotesis", r["role_note"])
        self.assertIn("delegasi peneliti", r["role_note"])
        self.assertIn("geslaghte", r["quote"])


if __name__ == "__main__":
    unittest.main()
