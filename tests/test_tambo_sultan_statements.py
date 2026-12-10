import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAMBO_FILE = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
MENTIONS_CSV = ROOT / "data" / "research" / "adat_tree" / "tambo_sultan_statements.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "tambo_sultan_search_log.csv"

MIN_LINE = 435
MAX_LINE = 9371

EXPECTED_MENTIONS_COLS = [
    "id",
    "line_start",
    "line_end",
    "naskah_page",
    "name_as_written",
    "role_as_written",
    "kin_statement",
    "marker_nearby",
    "year_stated",
    "quote",
    "status",
    "caveat",
]
EXPECTED_LOG_COLS = ["search_term", "hit_count", "recorded_count", "note"]

ALLOWED_KIN_STATEMENTS = {
    "ANAK",
    "SAUDARA",
    "MAMAK_KEMENAKAN",
    "SUAMI_ISTRI",
    "PENGGANTIAN",
    "PEREMPUAN_PENGUASA",
    "ATURAN_UMUM",
    "KERABAT_LAIN",
    "TIDAK_ADA",
}

ALLOWED_MARKERS = {
    "maka",
    "syahdan",
    "baramulo",
    "fasal",
    "pasal",
    "alkisah",
    "adapun",
    "TIDAK_ADA",
}

EXACT_STATUS = "GEJALA_BELUM_TERKONFIRMASI"
EXACT_CAVEAT = (
    "Pernyataan tambo adalah gejala; belum terkonfirmasi, "
    "tidak berurutan waktu, dan bukan bukti identitas."
)

EXPECTED_SEARCH_TERMS = [
    "Muhammad Syah",
    "Mansur",
    "Melapar Syah",
    "Alim",
    "Inayah Syah",
    "Firmansyah",
    "Kandam Syah",
    "Tuanku Bumi",
    "Sidi Alam Syah",
    "Tunggal Alam",
    "Zainul",
    "Sultan Pulang",
    "Raja Pasisir",
    "Putri",
    "Puti",
    "Sultan",
    "Raja",
    "Yang Dipertuan",
    "diganti",
    "menggantikan",
    "mamak",
    "kemenakan",
    "anak",
    "saudara",
    "adik",
    "kakak",
    "bapak",
    "ibu",
    "beristeri",
    "bersuami",
    "suami",
    "isteri",
]

FORBIDDEN_WORDS = (
    "terbukti",
    "dikonfirmasi",
    "membuktikan",
    "adalah orang yang sama",
    "identik",
)

FORBIDDEN_COL_FRAGMENTS = ("score", "skor", "weight", "bobot", "rank", "peringkat")


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


class TestTamboSultanStatements(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(MENTIONS_CSV.exists(), f"Missing {MENTIONS_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")

    def test_mentions_schema_and_vocabulary(self):
        self.assertTrue(MENTIONS_CSV.exists(), f"Missing {MENTIONS_CSV}")
        with MENTIONS_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_MENTIONS_COLS)
            for col in reader.fieldnames:
                low = col.lower()
                for frag in FORBIDDEN_COL_FRAGMENTS:
                    self.assertNotIn(frag, low, f"Forbidden column name: {col}")
            rows = list(reader)

        self.assertGreater(len(rows), 0, "Mentions CSV must not be empty")
        seen_ids = set()
        for idx, row in enumerate(rows, start=1):
            expected_id = f"TSU{idx:03d}"
            self.assertEqual(row["id"], expected_id, f"Unexpected id at row {idx}")
            self.assertNotIn(row["id"], seen_ids)
            seen_ids.add(row["id"])

            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, MIN_LINE, f"line_start < {MIN_LINE} in {row['id']}")
            self.assertLessEqual(le, MAX_LINE, f"line_end > {MAX_LINE} in {row['id']}")
            self.assertGreaterEqual(le, ls, f"line_end < line_start in {row['id']}")

            self.assertTrue(row["naskah_page"].strip(), f"Empty naskah_page in {row['id']}")
            self.assertTrue(row["name_as_written"].strip(), f"Empty name_as_written in {row['id']}")
            self.assertTrue(row["role_as_written"].strip(), f"Empty role_as_written in {row['id']}")
            self.assertIn(row["kin_statement"], ALLOWED_KIN_STATEMENTS, f"Bad kin_statement in {row['id']}")
            self.assertIn(row["marker_nearby"], ALLOWED_MARKERS, f"Bad marker_nearby in {row['id']}")
            self.assertTrue(row["year_stated"].strip(), f"Empty year_stated in {row['id']}")
            self.assertEqual(row["status"], EXACT_STATUS, f"Bad status in {row['id']}")
            self.assertEqual(row["caveat"], EXACT_CAVEAT, f"Bad caveat in {row['id']}")

    def test_mentions_quotes_verified_in_tambo(self):
        self.assertTrue(MENTIONS_CSV.exists(), f"Missing {MENTIONS_CSV}")
        if not TAMBO_FILE.exists():
            self.skipTest(f"Source file not present: {TAMBO_FILE}")
        lines = TAMBO_FILE.read_text(encoding="utf-8").split("\n")
        with MENTIONS_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertLessEqual(le, len(lines), f"line_end out of bounds in {row['id']}")
            excerpt = "\n".join(lines[ls - 1 : le])
            norm_excerpt = normalize_text(excerpt)
            norm_quote = normalize_text(row["quote"])
            self.assertTrue(norm_quote, f"Empty quote in {row['id']}")
            self.assertIn(
                norm_quote,
                norm_excerpt,
                f"Quote not found at L{ls}-{le} for {row['id']}\n"
                f"Quote:   {norm_quote!r}\nExcerpt: {norm_excerpt!r}",
            )

    def test_search_log_completeness_and_schema(self):
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")
        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_LOG_COLS)
            rows = list(reader)

        seen_terms = set()
        for row in rows:
            term = row["search_term"]
            self.assertNotIn(term, seen_terms, f"Duplicate search_term: {term}")
            seen_terms.add(term)
            hc = int(row["hit_count"])
            rc = int(row["recorded_count"])
            self.assertGreaterEqual(hc, 0)
            self.assertGreaterEqual(rc, 0)
            self.assertLessEqual(rc, hc, f"recorded_count > hit_count for {term} ({rc} > {hc})")
            if hc > rc:
                self.assertTrue(row["note"].strip(), f"Missing note for {term}")

        self.assertEqual(seen_terms, set(EXPECTED_SEARCH_TERMS))

    def test_no_forbidden_words(self):
        for path in (MENTIONS_CSV, LOG_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} in {path.name}")


if __name__ == "__main__":
    unittest.main()
