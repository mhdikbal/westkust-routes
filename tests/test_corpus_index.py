"""Indeks pencarian korpus lokal (SQLite FTS5, stdlib). Lokator = nomor baris dengan pemisah "\\n" (bukan splitlines).
python3 -B -m unittest tests.test_corpus_index -v. Memakai korpus mini sementara; tidak membaca atau menulis korpus nyata."""
import csv, json, sqlite3, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from corpus_index import index as I  # noqa: E402


class CorpusIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        (t / "DR9001.md").write_text("baris satu\nJang de Pertuan di Indragiri\n\x0cKeyser van Manicabo\nterakhir\n", encoding="utf-8")
        (t / "CD9.md").write_text("niets\nJan de Petuan, Coninck op Jaccatra\n", encoding="utf-8")
        with open(t / "gm.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(["volume", "surat_id", "page", "title", "tempat_asal_surat", "penulis", "tahun_surat", "text", "text_google", "text_asli"])
            # 'text' = cuplikan pendek hasil ekstraksi; teks surat lengkap ada di 'text_asli' dan itulah yang harus diindeks
            w.writerow(["03", "L1", "641", "Missive", "Batavia", "GG", "1669", "uittreksel", "uittreksel", "Manicabers ofte bovenlanders\nKeizer van Minangkabau"])
        cls.db = t / "i.sqlite"
        cls.stats = I.build(cls.db, [("DR", t / "DR9001.md"), ("CD", t / "CD9.md")], gm_csv=t / "gm.csv")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_line_numbers_use_newline_not_splitlines(self):
        r = I.search_regex(self.db, r"Keyser van Manicabo")
        self.assertEqual([(x["corpus"], x["volume"], x["line_no"]) for x in r], [("DR", "DR9001", 3)])  # \x0c tidak memecah baris

    def test_regex_case_insensitive_and_corpus_filter(self):
        r = I.search_regex(self.db, r"ja[n]g? de pe[r]?tuan")
        self.assertEqual(sorted((x["volume"], x["line_no"]) for x in r), [("CD9", 2), ("DR9001", 2)])
        r = I.search_regex(self.db, r"ja[n]g? de pe[r]?tuan", corpus="CD")
        self.assertEqual([x["volume"] for x in r], ["CD9"])

    def test_context_window(self):
        r = I.search_regex(self.db, r"Keyser", context=1)
        self.assertEqual(r[0]["context"], ["Jang de Pertuan di Indragiri", "\x0cKeyser van Manicabo", "terakhir"])

    def test_gm_letters_are_indexed_with_metadata(self):
        r = I.search_regex(self.db, r"Keizer van Minangkabau", corpus="GM")
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]["volume"], r[0]["line_no"]), ("03:L1", 2))
        self.assertEqual(json.loads(r[0]["meta"])["tahun_surat"], "1669")

    def test_gm_short_extract_column_is_not_the_indexed_text(self):
        self.assertEqual(I.search_regex(self.db, r"uittreksel"), [])  # kolom text (cuplikan) tidak diindeks bila text_asli ada

    def test_fts_prefix_match(self):
        r = I.search_fts(self.db, "Pertuan OR Petuan*")
        self.assertEqual(len(r), 2)
        r = I.search_fts(self.db, "Manicab*", corpus="DR")
        self.assertEqual(r[0]["line_no"], 3)

    def test_stats_and_idempotent_rebuild(self):
        self.assertEqual(self.stats["lines"], 10)  # DR 5 (4 baris + akhir kosong) + CD 3 (2 + kosong) + GM 2
        again = I.build(self.db, [("DR", Path(self.tmp.name) / "DR9001.md")], gm_csv=None)
        self.assertEqual(again["lines"], 5)
        self.assertEqual(len(I.search_regex(self.db, r"Jan de Petuan")), 0)  # build menimpa indeks lama

    def test_sources_untouched(self):
        p = Path(self.tmp.name) / "DR9001.md"
        before = p.read_bytes()
        I.build(Path(self.tmp.name) / "x.sqlite", [("DR", p)])
        self.assertEqual(p.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
