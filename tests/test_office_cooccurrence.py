"""Tes kontrak untuk ekstraksi hit dan ko-kemunculan gelar jabatan negara (Bagian C).
python3 -B -m unittest tests.test_office_cooccurrence -v"""
import csv
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

DB_PATH = ROOT / "outputs/corpus-index-v1/20261203T070816/corpus.sqlite"
HITS_CSV = ROOT / "data/research/adat_tree/office_hits.csv"
COUNTS_CSV = ROOT / "data/research/adat_tree/office_counts.csv"
SAMPLE_CSV = ROOT / "data/research/adat_tree/office_precision_sample.csv"
ATTR_SAMPLE_CSV = ROOT / "data/research/adat_tree/office_attribution_sample.csv"
ATTR_PREC_CSV = ROOT / "data/research/adat_tree/office_attribution_precision.csv"

FORBIDDEN_COLS = {"skor", "score", "weight", "peringkat", "bobot", "rank"}


def _corpus_available():
    return DB_PATH.exists() or any((ROOT / "docs/cd").glob("CD*.md")) or any((ROOT / "docs/DR").glob("DR*.md"))


class OfficeCooccurrenceContract(unittest.TestCase):
    def test_wilson_known_values(self):
        from adat_tree import office_cooccurrence as OC

        lo, hi = OC.wilson_interval(0, 20)
        self.assertAlmostEqual(lo, 0.000, delta=0.002)
        self.assertAlmostEqual(hi, 0.161, delta=0.002)

        lo, hi = OC.wilson_interval(10, 20)
        self.assertAlmostEqual(lo, 0.299, delta=0.002)
        self.assertAlmostEqual(hi, 0.701, delta=0.002)

        lo, hi = OC.wilson_interval(20, 20)
        self.assertAlmostEqual(lo, 0.839, delta=0.002)
        self.assertAlmostEqual(hi, 1.000, delta=0.002)

    def test_deterministic_csv_output_and_no_forbidden_columns(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        from adat_tree import office_cooccurrence as OC

        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            p1_h, p1_c = Path(d1) / "hits.csv", Path(d1) / "counts.csv"
            p2_h, p2_c = Path(d2) / "hits.csv", Path(d2) / "counts.csv"
            OC.run(ROOT, p1_h, p1_c)
            OC.run(ROOT, p2_h, p2_c)
            self.assertEqual(p1_h.read_bytes(), p2_h.read_bytes(), "office_hits.csv harus byte-identik")
            self.assertEqual(p1_c.read_bytes(), p2_c.read_bytes(), "office_counts.csv harus byte-identik")

            for p in (p1_h, p1_c):
                with open(p, newline="", encoding="utf-8") as fh:
                    cols = next(csv.reader(fh))
                self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in cols}, f"kolom terlarang di {p.name}: {cols}")

        self.assertTrue(HITS_CSV.exists(), "office_hits.csv belum dihasilkan")
        self.assertTrue(COUNTS_CSV.exists(), "office_counts.csv belum dihasilkan")
        with open(HITS_CSV, newline="", encoding="utf-8") as fh:
            h_cols = next(csv.reader(fh))
        self.assertEqual(h_cols, OC.HITS_COLUMNS)
        with open(COUNTS_CSV, newline="", encoding="utf-8") as fh:
            c_cols = next(csv.reader(fh))
        self.assertEqual(c_cols, OC.COUNTS_COLUMNS)

    def test_small_cells_labeled_tidak_dapat_ditafsirkan(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        self.assertTrue(COUNTS_CSV.exists(), "office_counts.csv belum dihasilkan")
        with open(COUNTS_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(len(rows) > 0)
        saw_small = False
        for r in rows:
            n = int(r["n"])
            if n < 5:
                saw_small = True
                self.assertEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)
            else:
                self.assertNotEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)
        self.assertTrue(saw_small, "harus ada sel dengan n < 5 yang berlabel tidak_dapat_ditafsirkan")

    def test_every_hit_quote_matches_source_locator(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        self.assertTrue(HITS_CSV.exists(), "office_hits.csv belum dihasilkan")
        with open(HITS_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(len(rows) > 0)

        from adat_tree import office_cooccurrence as OC

        file_cache = {}
        non_plain = []
        for r in rows:
            loc_file = r["file"]
            line_no = int(r["line_no"])
            quote = r["quote"]
            self.assertTrue(loc_file and line_no >= 1 and quote, r["hit_id"])
            if "#" in loc_file:
                non_plain.append(r)
            else:
                p = ROOT / loc_file
                if not p.exists():
                    self.skipTest(f"korpus tidak ada: {loc_file}")
                lines = file_cache.setdefault(loc_file, p.read_text(encoding="utf-8", errors="replace").split("\n"))
                self.assertTrue(1 <= line_no <= len(lines), r["hit_id"])
                self.assertIn(quote, lines[line_no - 1], r["hit_id"])
        if non_plain:
            gm_csv = ROOT / "docs/thesis/GM/gm_corpus.csv"
            if not gm_csv.exists():
                self.skipTest("korpus tidak ada: docs/thesis/GM/gm_corpus.csv")
            checked = OC.verify_non_plain_text_locators(ROOT, non_plain)
            bad = [c for c in checked if c["status"] != "terverifikasi"]
            self.assertEqual(bad, [], f"hit non-teks-biasa gagal verifikasi: {bad[:5]}")

    def test_precision_sample_has_20_per_title_and_valid_audit(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        self.assertTrue(SAMPLE_CSV.exists(), "office_precision_sample.csv belum dihasilkan")
        with open(HITS_CSV, newline="", encoding="utf-8") as fh:
            hit_by_id = {r["hit_id"]: r for r in csv.DictReader(fh)}
        with open(SAMPLE_CSV, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames or []
            self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in cols}, cols)
            rows = list(reader)
        per_title = {}
        for r in rows:
            hid = r["hit_id"]
            self.assertIn(hid, hit_by_id, hid)
            t = hit_by_id[hid]["title"]
            per_title[t] = per_title.get(t, 0) + 1
            self.assertIn(r["penilaian"], ("benar", "salah"), hid)
            self.assertTrue(r["alasan"].strip(), hid)
        self.assertEqual(per_title, {"Bendahara": 20, "Temenggung": 20, "Laksamana": 20, "Syahbandar": 20})

    def test_non_plain_text_gm_locators_verified_directly_against_source_csv(self):
        gm_csv = ROOT / "docs/thesis/GM/gm_corpus.csv"
        if not gm_csv.exists():
            self.skipTest("korpus tidak ada: docs/thesis/GM/gm_corpus.csv")
        from adat_tree import office_cooccurrence as OC

        self.assertTrue(hasattr(OC, "verify_non_plain_text_locators"), "pemverifikasi lokator non-teks-biasa belum ada")
        with open(HITS_CSV, newline="", encoding="utf-8") as fh:
            hits = list(csv.DictReader(fh))
        non_plain = [h for h in hits if "#" in h["file"] or not h["file"].endswith(".md")]
        self.assertEqual(len(non_plain), 59)
        results = OC.verify_non_plain_text_locators(ROOT, non_plain)
        self.assertEqual(len(results), 59)
        unverified = [r for r in results if r["status"] != "terverifikasi"]
        self.assertEqual(
            len(unverified),
            0,
            f"{len(unverified)} dari {len(non_plain)} hit non-teks-biasa tidak dapat diverifikasi: {unverified[:5]}",
        )
        for r in results:
            self.assertGreaterEqual(int(r["csv_row"]), 2)
            self.assertTrue(r["volume"] and r["surat_id"])

    def test_polity_attribution_sample_and_precision_contract(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        from adat_tree import office_cooccurrence as OC

        self.assertTrue(hasattr(OC, "sample_hits_for_attribution"), "sample_hits_for_attribution belum ada")
        self.assertTrue(hasattr(OC, "build_attribution_precision"), "build_attribution_precision belum ada")
        self.assertTrue(ATTR_SAMPLE_CSV.exists(), "office_attribution_sample.csv belum ada")
        self.assertTrue(ATTR_PREC_CSV.exists(), "office_attribution_precision.csv belum ada")

        with open(HITS_CSV, newline="", encoding="utf-8") as fh:
            hits = list(csv.DictReader(fh))
        hit_by_id = {h["hit_id"]: h for h in hits}
        expected_sample = OC.sample_hits_for_attribution(hits, per_polity=20, seed=20261209)
        expected_ids = [h["hit_id"] for h in expected_sample]
        # Deterministik: panggil dua kali menghasilkan urutan persis sama
        self.assertEqual(expected_ids, [h["hit_id"] for h in OC.sample_hits_for_attribution(hits, per_polity=20, seed=20261209)])

        with open(ATTR_SAMPLE_CSV, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames or []
            self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in cols}, cols)
            for need in ("hit_id", "title", "polity_assigned", "file", "line_no", "quote", "penilaian", "polity_benar_menurut_teks", "alasan"):
                self.assertIn(need, cols)
            srows = list(reader)
        self.assertEqual([r["hit_id"] for r in srows], expected_ids)

        file_cache = {}
        non_plain = []
        for r in srows:
            h = hit_by_id[r["hit_id"]]
            self.assertEqual(r["title"], h["title"])
            self.assertEqual(r["polity_assigned"], h["polity"])
            self.assertEqual(r["file"], h["file"])
            self.assertEqual(r["line_no"], h["line_no"])
            self.assertEqual(r["quote"], h["quote"])
            self.assertIn(r["penilaian"], ("benar", "salah", "ambigu"), r["hit_id"])
            if r["penilaian"] == "salah":
                self.assertTrue(r["polity_benar_menurut_teks"].strip(), r["hit_id"])
            self.assertTrue(r["alasan"].strip(), r["hit_id"])
            if "#" in r["file"]:
                non_plain.append(r)
            else:
                p = ROOT / r["file"]
                if not p.exists():
                    self.skipTest(f"korpus tidak ada: {r['file']}")
                lines = file_cache.setdefault(r["file"], p.read_text(encoding="utf-8", errors="replace").split("\n"))
                self.assertIn(r["quote"], lines[int(r["line_no"]) - 1], r["hit_id"])
        if non_plain:
            gm_csv = ROOT / "docs/thesis/GM/gm_corpus.csv"
            if not gm_csv.exists():
                self.skipTest("korpus tidak ada: docs/thesis/GM/gm_corpus.csv")
            bad = [c for c in OC.verify_non_plain_text_locators(ROOT, non_plain) if c["status"] != "terverifikasi"]
            self.assertEqual(bad, [], bad[:3])

        with open(ATTR_PREC_CSV, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            pcols = reader.fieldnames or []
            self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in pcols}, pcols)
            prows = list(reader)
        pols = {r["polity"] for r in prows}
        self.assertTrue({"Aceh", "Johor", "Melaka", "Indragiri", "Padang", "Barus", "Indrapura", "Painan_Sillida", "Priaman", "Tiku"} <= pols)
        for r in prows:
            n = int(r["n_sampel"])
            k = int(r["benar"])
            lo, hi = OC.wilson_interval(k, n)
            self.assertAlmostEqual(float(r["wilson_lo"]), lo, delta=0.001, msg=r["polity"])
            self.assertAlmostEqual(float(r["wilson_hi"]), hi, delta=0.001, msg=r["polity"])
            if n < 5:
                self.assertEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r["polity"])
            else:
                self.assertNotEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r["polity"])


if __name__ == "__main__":
    unittest.main()
