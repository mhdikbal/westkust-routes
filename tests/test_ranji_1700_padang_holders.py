"""Pemegang Padang 1700-1715 dari bacaan yang sudah ada (padang_offices_1698_1715.csv), tanpa penyatuan identitas.
Pemetaan eksplisit per baris ada di tools/adat_tree/add_padang_1700_1715.py (HOLDERS). Hanya membaca data terlacak.
python3 -B -m unittest tests.test_ranji_1700_padang_holders -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_padang_1700_1715 as M  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/padang_offices_1698_1715.csv"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)
N_BEFORE = 118


class Padang1700Holders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}

    def test_schema_validates_without_errors(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_exactly_the_mapped_holders_were_added(self):
        self.assertEqual(len(M.HOLDERS), 31)
        self.assertGreaterEqual(len(self.seed["holders"]), N_BEFORE + len(M.HOLDERS))  # total pasti dikunci di test_dr1673_holder_evidence
        for spec in M.HOLDERS:
            self.assertIn(spec["holder_id"], self.h)
        for yr_id in ("H:MAHARA_LAUWT_PADANG_1705", "H:MARAH_LAUT_PADANG_1706", "H:MARALAUT_PADANG_1711", "H:MOARA_LAOUT_PADANG_1712"):
            self.assertIn(yr_id, self.h)  # kronologi per tahun tetap terpisah

    def test_every_mapped_row_is_used_once_and_exists_in_csv(self):
        used = [rid for spec in M.HOLDERS for rid in spec["rows"]]
        self.assertEqual(len(used), len(set(used)))
        self.assertEqual(len(used), 41)
        for rid in used:
            self.assertIn(rid, self.rows)
            self.assertNotEqual(self.rows[rid]["form_as_written"], "TANPA_NAMA")

    def test_holder_fields_follow_csv_rows(self):
        for spec in M.HOLDERS:
            h = self.h[spec["holder_id"]]
            years = {self.rows[r]["year"] for r in spec["rows"]}
            self.assertEqual(years, {str(spec["year"])}, spec["holder_id"])
            self.assertEqual(h["period"], str(spec["year"]))
            self.assertEqual(h["polity"], "PADANG")
            self.assertEqual(h["place_hint"], "Padang")
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertEqual(h["source_form"], spec["source_form"])
            parts = {p.strip() for p in spec["source_form"].split("/")}
            self.assertTrue({self.rows[r]["form_as_written"] for r in spec["rows"]} <= parts, spec["holder_id"])
            self.assertEqual(len(h["evidence"]), len(spec["rows"]))
            for e, rid in zip(h["evidence"], spec["rows"]):
                r = self.rows[rid]
                self.assertEqual(e["quote"], r["quote"], rid)
                self.assertEqual((e["locator"]["file"], e["locator"]["line_start"], e["locator"]["line_end"]), (r["file"], int(r["line_start"]), int(r["line_end"])), rid)
                self.assertEqual(e["locator"]["volume"], "GM06" if "GeneraleMissiven_6" in r["file"] else "CD4", rid)

    def test_kinds_and_title_lines(self):
        for spec in M.HOLDERS:
            h = self.h[spec["holder_id"]]
            self.assertEqual(h["holder_kind"], spec["kind"])
            if spec["kind"] == "TITLED_AT_TIME":
                self.assertIn(spec["title_line_id"], ("TITLE:PANGLIMA_RADJA_PADANG", "TITLE:BENDAHARA", "TITLE:RADJA_NANGSATTI"))
                self.assertEqual(h["title_line_id"], spec["title_line_id"])
            else:
                self.assertEqual(spec["kind"], "NAMED_UNBOUND")
                self.assertIsNone(h.get("title_line_id"))
        # kandidat tidak boleh menjadi pemegang bergelar
        for spec in M.HOLDERS:
            if any("kandidaat" in self.rows[r]["role_as_written"] for r in spec["rows"]):
                self.assertEqual(spec["kind"], "NAMED_UNBOUND", spec["holder_id"])

    def test_no_new_links_and_no_cross_year_merge(self):
        self.assertEqual(len(self.seed["kin_edges"]), 54)  # 36 lama + 7 dari add_kin_1700_1790 (modul pemegang ini tidak menambah sisi)
        ids = [s["holder_id"] for s in M.HOLDERS]
        self.assertEqual(len(ids), len(set(ids)))
        for spec in M.HOLDERS:
            h = self.h[spec["holder_id"]]
            self.assertIn("tidak ditautkan", h["note"].lower(), spec["holder_id"])
            self.assertFalse(FORBIDDEN.search(h["note"]), spec["holder_id"])
            self.assertFalse(h.get("additional_bindings"), spec["holder_id"])

    def test_editor_note_rows_are_flagged(self):
        for spec in M.HOLDERS:
            h = self.h[spec["holder_id"]]
            if any(self.rows[r]["status"] == "CATATAN_EDITOR" for r in spec["rows"]):
                self.assertIn("catatan editor", h["note"].lower(), spec["holder_id"])

    def test_original_holders_untouched(self):
        for hid in ("H:PANGLIMA_RADJA_PADANG_1700", "H:RADJA_ALAM_PADANG_1700", "H:RADJA_DARAT_BENDAHARA_PADANG_1705"):
            self.assertIn(hid, self.h)
            self.assertEqual(len(self.h[hid]["evidence"]), 1)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
