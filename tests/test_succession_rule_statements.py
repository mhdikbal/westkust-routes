"""Pernyataan aturan peralihan gelar dan takhta (Bagian 10 metode) dari empat sumber:
Tambo Inderapura (L435-9371), UU Adat Lembaga (L206-5058), Westenenk, dan Winstedt 1953.
Semua pernyataan berstatus gejala (bukan bukti aturan adat); log pencarian wajib mencakup
seluruh 19 kata pencari tetap untuk keempat sumber termasuk hasil 0 kemunculan.
python3 -B -m unittest tests.test_succession_rule_statements -v"""
import csv
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CSV = D / "succession_rule_statements.csv"
LOG = D / "succession_rule_search_log.csv"

SOURCES = {
    "tambo": (ROOT / "docs" / "TAMBO INDERAPURA_2023.md", 435, 9371),
    "uu": (ROOT / "docs" / "UndangAdatLembagaMinang.md", 206, 5058),
    "westenenk": (ROOT / "docs" / "westenenk_nagari.md", 1, None),
    "winstedt": (ROOT / "docs" / "winstedt1953.md", 1, None),
}

SEARCH_WORDS = [
    "turun temurun",
    "temurun",
    "pusaka",
    "pusako",
    "sunduik",
    "sunduak",
    "sunduk",
    "basunduk",
    "basunduik",
    "bersunduk",
    "diganti",
    "menggantikan",
    "kemenakan",
    "mamak",
    "opvolg",
    "erft",
    "moeder",
    "zuster",
    "successie",
]

COLS = [
    "id",
    "source",
    "line_start",
    "line_end",
    "trigger_word",
    "quote",
    "route_class",
    "route_basis",
    "statement_kind",
    "status",
    "caveat",
]
LOG_COLS = ["source", "search_word", "hit_count", "recorded_count"]
ROUTE_CLASSES = {
    "LEWAT_IBU",
    "LEWAT_AYAH",
    "LEWAT_SAUDARA",
    "DALAM_SATU_GARIS_TANPA_JALUR",
    "TIDAK_DISEBUT",
}
STATEMENT_KINDS = {"ATURAN_UMUM", "PRAKTIK_TERTENTU"}
CAVEAT_EXACT = "Pernyataan satu sumber; himpunan gejala, bukan bukti aturan adat."


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


def _norm_westenenk(s):
    # Untuk OCR Westenenk, izinkan penyambungan kata terpotong tanda hubung / soft-hyphen di akhir baris
    t = re.sub(r"[-\u00ad]\s+", "", (s or ""))
    t = t.replace("\u00ad", "")
    return re.sub(r"\s+", " ", t).strip()


class SuccessionRuleStatementsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(LOG, encoding="utf-8", newline="") as fh:
            cls.log_rows = list(csv.DictReader(fh))

    def test_statements_columns_ids_vocab_and_status(self):
        self.assertGreater(len(self.rows), 0)
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        expected_ids = [f"SR{i:03d}" for i in range(1, len(self.rows) + 1)]
        self.assertEqual([r["id"] for r in self.rows], expected_ids)
        for r in self.rows:
            self.assertIn(r["source"], SOURCES, r["id"])
            self.assertIn(r["trigger_word"], SEARCH_WORDS, r["id"])
            self.assertIn(r["route_class"], ROUTE_CLASSES, r["id"])
            self.assertTrue(r["route_basis"].strip(), r["id"])
            self.assertIn(r["statement_kind"], STATEMENT_KINDS, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])

    def test_quotes_verified_at_source_locators(self):
        cache = {}
        for src, (path, lo, hi) in SOURCES.items():
            if path.exists():
                cache[src] = (path.read_text(encoding="utf-8").split("\n"), lo, hi)
        if not cache:
            self.skipTest("tidak ada berkas sumber yang tersedia")
        for r in self.rows:
            src = r["source"]
            if src not in cache:
                continue
            lines, lo, hi = cache[src]
            max_line = hi if hi is not None else len(lines)
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(lo <= a <= b <= max_line, (r["id"], src, a, b, lo, max_line))
            seg = _norm(" ".join(lines[a - 1:b]))
            q = _norm(r["quote"])
            if q in seg:
                continue
            if src == "westenenk" and _norm_westenenk(r["quote"]) in _norm_westenenk(" ".join(lines[a - 1:b])):
                continue
            self.fail(f"kutipan tidak cocok: {r['id']} ({src} L{a}-{b})")

    def test_search_log_covers_all_sources_and_words(self):
        self.assertEqual(list(self.log_rows[0]), LOG_COLS)
        expected_pairs = {(s, w) for s in SOURCES for w in SEARCH_WORDS}
        actual_pairs = [(r["source"], r["search_word"]) for r in self.log_rows]
        self.assertEqual(len(actual_pairs), len(set(actual_pairs)), "duplikat pada log pencarian")
        self.assertEqual(set(actual_pairs), expected_pairs)
        stmt_counts = Counter((r["source"], r["trigger_word"]) for r in self.rows)
        for r in self.log_rows:
            h = int(r["hit_count"])
            rec = int(r["recorded_count"])
            self.assertGreaterEqual(h, 0, r)
            self.assertGreaterEqual(rec, 0, r)
            if h == 0:
                self.assertEqual(rec, 0, f"recorded_count harus 0 bila hit_count 0: {r}")
            self.assertEqual(
                rec,
                stmt_counts[(r["source"], r["search_word"])],
                f"recorded_count tidak cocok dengan jumlah baris SR untuk {r['source']}/{r['search_word']}",
            )

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")
        for r in self.log_rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada log: {blob}")


if __name__ == "__main__":
    unittest.main()
