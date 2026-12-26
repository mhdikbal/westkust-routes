"""Pemegang 1700-1790 dari ranji_1700_1790_statements.csv (Tugas 37). Pengelompokan ketat: satu pemegang = satu ejaan, satu tahun, satu polity/tempat;
tanpa penyatuan lintas tahun, ejaan, atau dokumen; tanpa sisi kerabat baru; daftar beberapa nama dalam satu kolom DILEWATI (bukan dipecah).
python3 -B -m unittest tests.test_ranji_1700_1790_holders -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_ranji_1700_1790 as M  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/ranji_1700_1790_statements.csv"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)


def _rows():
    with open(CSV, newline="", encoding="utf-8") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


class Ranji1700To1790Holders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.rows = _rows()
        cls.specs = M.build_specs(cls.rows, M.taken_ids(cls.seed))

    def test_schema_validates_without_errors(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_every_eligible_row_used_once_and_lists_skipped(self):
        elig = [r for r in self.rows.values() if r["form_as_written"] not in ("TANPA_NAMA", "TIDAK_ADA") and r["year"].isdigit()]
        listy = sorted(r["id"] for r in elig if ";" in r["form_as_written"])
        self.assertEqual(sorted(M.SKIPPED_LISTS), listy)
        self.assertEqual(len(listy), 17)
        used = [rid for s in self.specs for rid in s["rows"]]
        self.assertEqual(len(used), len(set(used)))
        self.assertEqual(sorted(used), sorted(r["id"] for r in elig if ";" not in r["form_as_written"]))
        self.assertEqual(len(used), 110)

    def test_spec_invariants_no_merge_across_year_spelling_polity(self):
        ids = [s["holder_id"] for s in self.specs]
        self.assertEqual(len(ids), len(set(ids)))
        for s in self.specs:
            rs = [self.rows[r] for r in s["rows"]]
            self.assertEqual({M.canonical_form_of(r["year"], r["form_as_written"]) for r in rs}, {s["source_form"]}, s["holder_id"])
            self.assertEqual({r["year"] for r in rs}, {str(s["year"])}, s["holder_id"])
            self.assertEqual({M.polity_of(r["place_as_written"]) for r in rs}, {s["polity"]}, s["holder_id"])
            self.assertEqual({M.place_first(r["place_as_written"]) for r in rs}, {s["place_hint"]}, s["holder_id"])

    def test_seed_holders_follow_specs(self):
        for s in self.specs:
            h = self.h[s["holder_id"]]
            self.assertEqual(h["period"], str(s["year"]))
            self.assertEqual(h["polity"], s["polity"])
            self.assertEqual(h["place_hint"], s["place_hint"])
            self.assertEqual(h["source_form"], s["source_form"])
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertEqual(h["holder_kind"], s["kind"])
            self.assertEqual(h.get("title_line_id"), s["title_line_id"])
            self.assertEqual(len(h["evidence"]), len(s["rows"]))
            for e, rid in zip(h["evidence"], s["rows"]):
                r = self.rows[rid]
                nz = lambda s: re.sub(r"\s+", "", s).replace("\u00ad", "").lower()
                self.assertEqual(nz(e["quote"]), nz(r["quote"]), rid)  # sama dengan CSV bacaan, modulo spasi dan soft-hyphen
                self.assertEqual(e["locator"]["file"], r["file"], rid)
                self.assertLessEqual(abs(e["locator"]["line_start"] - int(r["line_start"])), 10, rid)  # rentang dipersempit ke yang memuat kutipan
                L = (ROOT / r["file"]).read_text(encoding="utf-8").split("\n")
                seg = re.sub(r"\s+", "", " ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])).lower()
                self.assertIn(re.sub(r"\s+", "", e["quote"]).lower(), seg, rid)  # aturan kontrak benih: tanpa normalisasi soft-hyphen
                self.assertEqual(e["locator"]["volume"], M.volume_of(r["volume"]), rid)

    def test_only_padang_panglima_rows_are_titled(self):
        self.assertEqual(sorted(M.PANGLIMA_ROWS), ["RS099", "RS112", "RS117", "RS125"])
        for s in self.specs:
            titled = s["kind"] == "TITLED_AT_TIME"
            self.assertEqual(titled, all(r in M.PANGLIMA_ROWS for r in s["rows"]), s["holder_id"])
            if titled:
                self.assertEqual(s["title_line_id"], "TITLE:PANGLIMA_RADJA_PADANG")
                self.assertEqual(s["polity"], "PADANG")
            else:
                self.assertEqual(s["kind"], "NAMED_UNBOUND")
                self.assertIsNone(s["title_line_id"])

    def test_polity_rules(self):
        by_row = {r: s for s in self.specs for r in s["rows"]}
        self.assertEqual(by_row["RS102"]["polity"], "INDRAPURA")   # Radja Passissir Barai, Sulthan van Indrapoura
        self.assertEqual(by_row["RS100"]["polity"], "MINANGKABAU")  # Radja Gagaralam, Manangcaboe
        self.assertEqual(by_row["RS099"]["polity"], "PADANG")
        self.assertEqual(by_row["RS190"]["polity"], "OTHER")        # Radja Baros
        self.assertIsNone(by_row["RS163"]["place_hint"])            # tanpa tempat tertulis

    def test_no_new_links_and_notes(self):
        self.assertEqual(len(self.seed["kin_edges"]), 54)  # 36 lama + 7 dari add_kin_1700_1790 (modul pemegang ini tidak menambah sisi)
        for s in self.specs:
            h = self.h[s["holder_id"]]
            self.assertIn("tidak ditautkan", h["note"].lower(), s["holder_id"])
            self.assertFalse(FORBIDDEN.search(h["note"]), s["holder_id"])
            if any(self.rows[r]["status"] == "CATATAN_EDITOR" for r in s["rows"]):
                self.assertIn("catatan editor", h["note"].lower(), s["holder_id"])
            self.assertFalse(h.get("additional_bindings"))

    def test_never_overwrites_other_holders(self):
        taken = M.taken_ids(self.seed)
        self.assertFalse({s["holder_id"] for s in self.specs} & taken)
        for hid in ("H:RADJA_MINUASSA_BAROS_1707", "H:RADJA_MINUASSA_BAROS_1712", "H:RADJA_MINUASA_BAROS_1712"):
            self.assertIn(hid, taken, hid)  # milik modul pesisir; tidak ditimpa
        self.assertEqual(self.h["H:RADJA_MINUASSA_BAROS_1707"]["source_form"], "radja Minuassa")
        # 1718 GM07:15567-15569 eksplisit menyebut dua Radja Pasisir berbeda: wajib tetap terpisah
        self.assertIn("H:RAC_A_PASISIR_BARAT_NOPLACE_1718", self.h)
        self.assertIn("H:RADJA_PASISIR_SURUASO_1718", self.h)
        self.assertNotIn("H:RADJA_LINGANG_PADANG_1755_2", self.h)
        self.assertNotIn("H:RADJA_I_INGANG_PADANG_1755", self.h)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
