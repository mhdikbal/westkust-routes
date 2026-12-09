"""Tes kontrak untuk ekstraksi hit dan ko-kemunculan gelar jabatan negara (Bagian C).
python3 -B -m unittest tests.test_office_cooccurrence -v"""
import csv
import hashlib
import sqlite3
import subprocess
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
PB_HITS_CSV = ROOT / "data/research/adat_tree/office_hits_pb.csv"
PB_COUNTS_CSV = ROOT / "data/research/adat_tree/office_counts_pb.csv"
PB_SENS_CSV = ROOT / "data/research/adat_tree/office_sensitivity.csv"
PB_PREC_CSV = ROOT / "data/research/adat_tree/office_precision_sample_pb.csv"

PB_POLITIES = {
    "Padang", "Priaman", "Tiku", "Barus", "Indrapura",
    "Cottatenga", "Painan_Sillida", "Bayang", "Ulakan", "Pauh", "Pasaman",
}
PEMBANDING_POLITIES = {"Aceh", "Johor", "Melaka", "Indragiri", "Jambi", "Palembang"}
ALLOWED_PB_ALL = PB_POLITIES | PEMBANDING_POLITIES
ALLOWED_POOLED_PERIODS = {"1640-1669", "1670-1699"}
ALLOWED_POOLED_TITLES = {"Bendahara", "Temenggung", "Laksamana", "Syahbandar", "SEMUA_GELAR"}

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

    def test_cli_help_does_not_run_computation_or_modify_csvs(self):
        tracked = [p for p in (HITS_CSV, COUNTS_CSV, SAMPLE_CSV) if p.exists()]
        before = {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in tracked}
        res = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools/adat_tree/office_cooccurrence.py"), "--help"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("usage:", res.stdout.lower(), "CLI --help harus menampilkan bantuan argparse")
        after = {p: (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in tracked}
        self.assertEqual(before, after, "--help tidak boleh menyentuh atau menimpa berkas CSV")

    def test_west_coast_subcorpus_and_sensitivity_contract(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        from adat_tree import office_cooccurrence as OC

        self.assertTrue(hasattr(OC, "run_pb"), "run_pb belum ada di office_cooccurrence.py")
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            p1_h, p1_c, p1_s = Path(d1) / "h.csv", Path(d1) / "c.csv", Path(d1) / "s.csv"
            p2_h, p2_c, p2_s = Path(d2) / "h.csv", Path(d2) / "c.csv", Path(d2) / "s.csv"
            OC.run_pb(ROOT, p1_h, p1_c, p1_s)
            OC.run_pb(ROOT, p2_h, p2_c, p2_s)
            self.assertEqual(p1_h.read_bytes(), p2_h.read_bytes(), "office_hits_pb.csv harus byte-identik")
            self.assertEqual(p1_c.read_bytes(), p2_c.read_bytes(), "office_counts_pb.csv harus byte-identik")
            self.assertEqual(p1_s.read_bytes(), p2_s.read_bytes(), "office_sensitivity.csv harus byte-identik")

        for p in (PB_HITS_CSV, PB_COUNTS_CSV, PB_SENS_CSV):
            self.assertTrue(p.exists(), f"{p.name} belum dihasilkan")
            with open(p, newline="", encoding="utf-8") as fh:
                cols = next(csv.reader(fh))
            self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in cols}, f"kolom terlarang di {p.name}: {cols}")

        with open(PB_HITS_CSV, newline="", encoding="utf-8") as fh:
            hrows = list(csv.DictReader(fh))
        self.assertTrue(len(hrows) > 0)
        for r in hrows:
            self.assertIn(r["polity"], ALLOWED_PB_ALL, f"kerajaan di luar daftar pra-pendaftaran: {r['polity']}")
            expected_grp = "Pantai Barat" if r["polity"] in PB_POLITIES else "Pembanding"
            self.assertEqual(r["kelompok"], expected_grp, r["hit_id"])

        with open(PB_COUNTS_CSV, newline="", encoding="utf-8") as fh:
            crows = list(csv.DictReader(fh))
        self.assertTrue(len(crows) > 0)
        saw_tunggal = saw_gabungan = saw_small = False
        for r in crows:
            js = r["jenis_sel"]
            self.assertIn(js, ("tunggal", "gabungan"), r)
            if js == "tunggal":
                saw_tunggal = True
                self.assertIn(r["polity"], ALLOWED_PB_ALL, r)
            else:
                saw_gabungan = True
                self.assertEqual(r["polity"], "Pantai Barat", f"sel gabungan di luar pra-pendaftaran: {r}")
                self.assertIn(r["periode"], ALLOWED_POOLED_PERIODS, f"periode gabungan dilarang: {r}")
                self.assertIn(r["title"], ALLOWED_POOLED_TITLES, f"gelar gabungan dilarang: {r}")
            n = int(r["n"])
            if n < 5:
                saw_small = True
                self.assertEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)
            else:
                self.assertNotEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)
        self.assertTrue(saw_tunggal and saw_gabungan and saw_small)

        with open(PB_SENS_CSV, newline="", encoding="utf-8") as fh:
            srows = list(csv.DictReader(fh))
        self.assertTrue(len(srows) > 0)
        for r in srows:
            vals = [int(r["n_win2"]), int(r["n_win4"]), int(r["n_win8"]), int(r["n_kepala"])]
            nmax, nmin = max(vals), min(vals)
            rel = 0.0 if nmax == 0 else (nmax - nmin) / nmax
            expected_lbl = "stabil" if rel <= 0.20 + 1e-12 else "peka"
            self.assertEqual(r["label_sensitivitas"], expected_lbl, r)
            if int(r["n_win4"]) < 5:
                self.assertEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)
            else:
                self.assertNotEqual(r["label_tafsir"], "tidak_dapat_ditafsirkan", r)

    def test_west_coast_precision_sample_contract(self):
        if not _corpus_available():
            self.skipTest("korpus tidak ada (clean checkout)")
        from adat_tree import office_cooccurrence as OC

        self.assertTrue(PB_PREC_CSV.exists(), "office_precision_sample_pb.csv belum dihasilkan")
        with open(PB_HITS_CSV, newline="", encoding="utf-8") as fh:
            pb_only = [r for r in csv.DictReader(fh) if r["kelompok"] == "Pantai Barat"]
        hit_by_id = {r["hit_id"]: r for r in pb_only}
        expected = OC.sample_hits_for_precision(pb_only, per_title=20, seed=20261209)
        expected_ids = [r["hit_id"] for r in expected]

        with open(PB_PREC_CSV, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames or []
            self.assertFalse(FORBIDDEN_COLS & {c.lower() for c in cols}, cols)
            rows = list(reader)
        self.assertEqual([r["hit_id"] for r in rows], expected_ids)
        for r in rows:
            self.assertIn(r["hit_id"], hit_by_id)
            self.assertIn(r["penilaian"], ("benar", "salah"), r["hit_id"])
            self.assertTrue(r["alasan"].strip(), r["hit_id"])


if __name__ == "__main__":
    unittest.main()
