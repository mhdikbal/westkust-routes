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

        file_cache = {}
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) if DB_PATH.exists() else None
        try:
            for r in rows:
                loc_file = r["file"]
                line_no = int(r["line_no"])
                quote = r["quote"]
                self.assertTrue(loc_file and line_no >= 1 and quote, r["hit_id"])
                if loc_file.startswith("docs/thesis/GM/gm_corpus.csv#"):
                    if con is None:
                        self.skipTest("corpus.sqlite tidak ada untuk memverifikasi baris GM")
                    vol = loc_file.split("#", 1)[1]
                    row = con.execute(
                        "SELECT text FROM lines WHERE corpus='GM' AND volume=? AND line_no=?",
                        (vol, line_no),
                    ).fetchone()
                    self.assertIsNotNone(row, r["hit_id"])
                    self.assertIn(quote, row[0], r["hit_id"])
                else:
                    p = ROOT / loc_file
                    if not p.exists():
                        self.skipTest(f"korpus tidak ada: {loc_file}")
                    lines = file_cache.setdefault(loc_file, p.read_text(encoding="utf-8", errors="replace").split("\n"))
                    self.assertTrue(1 <= line_no <= len(lines), r["hit_id"])
                    self.assertIn(quote, lines[line_no - 1], r["hit_id"])
        finally:
            if con is not None:
                con.close()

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


if __name__ == "__main__":
    unittest.main()
