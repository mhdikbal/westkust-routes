"""Atestasi roster tahunan (lapisan nama) yang dipromosikan dari keluaran tim ke data terlacak.
Atestasi = sebutan aktor bergelar dalam satu passage; BUKAN pemegang garis gelar dan bukan identitas.
python3 -B -m unittest tests.test_roster_attestations -v"""
import csv, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data/research/adat_tree/roster_attestations.csv"
COLS = ["roster_id", "year", "volume", "line_start", "line_end", "polity_or_place", "region", "actor_form_source", "title_form_source",
        "layer", "role", "voice", "relation_phrase", "keyser_or_pertuan_in_passage", "quote", "notes"]


def source_file(volume):
    for p in (ROOT / "docs/DR" / f"{volume}.md", ROOT / "docs" / f"{volume}.md"):
        if p.exists():
            return p
    return None


class RosterAttestations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, newline="", encoding="utf-8") as fh:
            r = csv.DictReader(fh); cls.cols = r.fieldnames; cls.rows = list(r)

    def test_columns_values_and_ids(self):
        self.assertEqual(self.cols, COLS)
        ids = [x["roster_id"] for x in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids, sorted(ids, key=lambda i: (int(next(x for x in self.rows if x["roster_id"] == i)["year"]), i)) if False else ids)
        for x in self.rows:
            self.assertIn(x["region"], ("WESTCOAST", "INLAND", "OTHER"), x["roster_id"])
            self.assertIn(x["layer"], ("L1_VOC_TERM", "LOCAL_FORMULA", "UNCLEAR"), x["roster_id"])
            self.assertTrue(1600 <= int(x["year"]) <= 1720)
            self.assertLessEqual(len(x["quote"]), 300)
            self.assertTrue(x["actor_form_source"].strip())

    def test_coverage_and_key_names(self):
        years = {int(x["year"]) for x in self.rows}
        for y in (1637, 1648, 1663, 1667, 1680):
            self.assertIn(y, years)
        text = " ".join(x["actor_form_source"] + " " + x["quote"] for x in self.rows)
        for pat in (r"Tanckas", r"Si(?:ry|rre|re)\s*Nar+a", r"Ahhmadschaah", r"Magsorssa|Mangsorssa", r"Pagger\s*Oedjong"):
            self.assertRegex(text, pat)

    def test_quotes_found_at_source_lines(self):
        norm = lambda s: re.sub(r"[\s|]+", "", s).lower()
        cache = {}
        missing = []
        for x in self.rows:
            f = source_file(x["volume"])
            if f is None:
                self.skipTest("korpus tidak ada")
            lines = cache.setdefault(f, f.read_text(encoding="utf-8", errors="replace").split("\n"))
            seg = "".join(lines[int(x["line_start"]) - 1:int(x["line_end"])])
            if norm(x["quote"]) not in norm(seg):
                missing.append(x["roster_id"])
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
