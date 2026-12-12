"""Pemegang pesisir 1700-1712 (Indrapura, Priaman, Baros, Tiku) dari bacaan coastal_head_successions_1666_1715.csv yang sudah ada.
Pemetaan eksplisit per baris di tools/adat_tree/add_coastal_1700_1715.py (HOLDERS). Tanpa penyatuan identitas, tanpa sisi kerabat baru.
python3 -B -m unittest tests.test_ranji_1700_coastal_holders -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_coastal_1700_1715 as M  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/coastal_head_successions_1666_1715.csv"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)
POLITY = {"INDRAPURA": "INDRAPURA", "PRIAMAN": "OTHER", "BAROS": "OTHER", "TIKU": "OTHER"}
HINT = {"INDRAPURA": "Indrapura", "PRIAMAN": "Priaman", "BAROS": "Baros", "TIKU": "Tiku"}


class Coastal1700Holders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}

    def test_schema_validates_without_errors(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_mapped_holders_present_and_rows_used_once(self):
        self.assertEqual(len(M.HOLDERS), 15)
        used = [r for s in M.HOLDERS for r in s["rows"]]
        self.assertEqual(len(used), 16)
        self.assertEqual(len(used), len(set(used)))
        for s in M.HOLDERS:
            self.assertIn(s["holder_id"], self.h)
        ids = [s["holder_id"] for s in M.HOLDERS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_fields_follow_csv_rows(self):
        for s in M.HOLDERS:
            h = self.h[s["holder_id"]]
            rs = [self.rows[r] for r in s["rows"]]
            self.assertEqual({r["year"] for r in rs}, {str(s["year"])}, s["holder_id"])
            self.assertEqual({r["negeri"] for r in rs}, {s["negeri"]}, s["holder_id"])
            self.assertEqual({r["form_as_written"] for r in rs}, {s["source_form"]}, s["holder_id"])
            self.assertEqual(h["period"], str(s["year"]))
            self.assertEqual(h["polity"], POLITY[s["negeri"]])
            self.assertEqual(h["place_hint"], HINT[s["negeri"]])
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertEqual(h["holder_kind"], "NAMED_UNBOUND")
            self.assertIsNone(h.get("title_line_id"))
            self.assertEqual(h["source_form"], s["source_form"])
            self.assertEqual(len(h["evidence"]), len(rs))
            for e, r in zip(h["evidence"], rs):
                self.assertEqual(e["quote"], r["quote"], r["id"])
                self.assertEqual((e["locator"]["file"], e["locator"]["line_start"], e["locator"]["line_end"]), (r["file"], int(r["line_start"]), int(r["line_end"])), r["id"])
                self.assertEqual(e["locator"]["volume"], "GM06" if "GeneraleMissiven_6" in r["file"] else "CD4", r["id"])

    def test_no_new_links_no_merge_flags(self):
        self.assertEqual(len(self.seed["kin_edges"]), 54)  # 36 lama + 7 dari add_kin_1700_1790 (modul pemegang ini tidak menambah sisi)
        for s in M.HOLDERS:
            h = self.h[s["holder_id"]]
            self.assertIn("tidak ditautkan", h["note"].lower(), s["holder_id"])
            self.assertFalse(FORBIDDEN.search(h["note"]), s["holder_id"])
            if any(self.rows[r]["status"] == "CATATAN_EDITOR" for r in s["rows"]):
                self.assertIn("catatan editor", h["note"].lower(), s["holder_id"])

    def test_distinct_spellings_stay_separate(self):
        ids = {s["holder_id"] for s in M.HOLDERS}
        self.assertIn("H:RADJA_MINUASSA_BAROS_1712", ids)
        self.assertIn("H:RADJA_MINUASA_BAROS_1712", ids)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
