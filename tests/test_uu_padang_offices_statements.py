"""Tests for Tugas 30: UU Adat Lembaga Padang offices and rule statements."""

import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UU_PATH = ROOT / "docs" / "UndangAdatLembagaMinang.md"
STATEMENTS_CSV = ROOT / "data" / "research" / "adat_tree" / "uu_padang_offices_statements.csv"
SEARCH_LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "uu_padang_offices_search_log.csv"

EXPECTED_STATEMENTS_COLUMNS = [
    "id",
    "line_start",
    "line_end",
    "folio",
    "name_as_written",
    "role_as_written",
    "statement_kind",
    "marker_nearby",
    "quote",
    "status",
    "caveat",
]

EXPECTED_LOG_COLUMNS = [
    "search_term",
    "hit_count",
    "recorded_count",
    "note",
]

ALLOWED_STATEMENT_KIND = {
    "JABATAN_DEWAN",
    "JABATAN_PASANGAN",
    "JABATAN_TURUN_KELUARGA",
    "ATURAN_WARIS",
    "ATURAN_PERKAWINAN",
    "PEREMPUAN_PENGUASA",
    "JABATAN_LAIN",
}

ALLOWED_MARKER_NEARBY = {
    "maka",
    "syahdan",
    "baramulo",
    "fasal",
    "pasal",
    "alkisah",
    "adapun",
    "TIDAK_ADA",
}

EXPECTED_STATUS = "GEJALA_BELUM_TERKONFIRMASI"
EXPECTED_CAVEAT = (
    "Pernyataan naskah adalah gejala; transliterasi tanpa tanda baca asli; "
    "bukan bukti identitas."
)

REQUIRED_SEARCH_TERMS = [
    "panglimo",
    "panglima",
    "bandaharo",
    "bandahara",
    "bendahara",
    "maharaja basa",
    "basa",
    "penghulu dua belas",
    "penghulu nan dua belas",
    "datuak nan salapan",
    "Raja Darat",
    "rajo",
    "Tuanku",
    "di hilir",
    "kerajaan",
    "bergelar",
    "menjadi penghulu",
    "mamak",
    "kemenakan",
    "pusaka",
    "sako",
    "turun",
    "waris",
    "mewarisi",
    "bapak",
    "ayah",
    "anak",
    "kakak",
    "adik",
    "saudara",
    "suami",
    "isteri",
    "beranak",
    "sumando",
    "semenda",
    "perempuan",
]

FORBIDDEN_WORDS = ("terbukti", "dikonfirmasi", "membuktikan")
MIN_LINE = 206
MAX_LINE = 5058


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


class TestUUPadangOfficesStatements(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        self.assertTrue(SEARCH_LOG_CSV.exists(), f"Missing {SEARCH_LOG_CSV}")

    def test_statements_schema_and_vocabulary(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_STATEMENTS_COLUMNS)
            rows = list(reader)

        self.assertGreater(len(rows), 0, "Statements CSV must not be empty")
        seen_ids = set()
        for idx, row in enumerate(rows, start=1):
            expected_id = f"UO{idx:03d}"
            self.assertEqual(row["id"], expected_id, f"Row {idx} id mismatch")
            self.assertNotIn(row["id"], seen_ids)
            seen_ids.add(row["id"])

            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, MIN_LINE, f"{row['id']} line_start < {MIN_LINE}")
            self.assertLessEqual(le, MAX_LINE, f"{row['id']} line_end > {MAX_LINE}")
            self.assertLessEqual(ls, le, f"{row['id']} line_start > line_end")

            self.assertTrue(row["folio"].strip(), f"{row['id']} empty folio")
            self.assertTrue(row["name_as_written"].strip(), f"{row['id']} empty name_as_written")
            self.assertTrue(row["role_as_written"].strip(), f"{row['id']} empty role_as_written")
            self.assertIn(row["statement_kind"], ALLOWED_STATEMENT_KIND, f"{row['id']} bad statement_kind")
            self.assertIn(row["marker_nearby"], ALLOWED_MARKER_NEARBY, f"{row['id']} bad marker_nearby")
            self.assertTrue(row["quote"].strip(), f"{row['id']} empty quote")
            self.assertEqual(row["status"], EXPECTED_STATUS, f"{row['id']} bad status")
            self.assertEqual(row["caveat"], EXPECTED_CAVEAT, f"{row['id']} bad caveat")

    def test_statements_quotes_verified_in_uu(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        self.assertTrue(UU_PATH.exists(), f"Missing {UU_PATH}")
        lines = UU_PATH.read_text(encoding="utf-8").split("\n")  # penomoran baris seperti grep -n dan seluruh register lain (splitlines menggeser nomor)

        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            ls = int(row["line_start"])
            le = int(row["line_end"])
            excerpt = normalize_text("\n".join(lines[ls - 1 : le]))
            quote_norm = normalize_text(row["quote"])
            self.assertIn(
                quote_norm,
                excerpt,
                f"{row['id']} quote not found at L{ls}-{le}:\nQuote: {quote_norm!r}\nExcerpt: {excerpt!r}",
            )

    def test_search_log_completeness_and_schema(self):
        self.assertTrue(SEARCH_LOG_CSV.exists(), f"Missing {SEARCH_LOG_CSV}")
        with SEARCH_LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_LOG_COLUMNS)
            rows = list(reader)

        terms = [r["search_term"] for r in rows]
        self.assertEqual(len(terms), len(set(terms)), "Duplicate search_term in log")
        for req in REQUIRED_SEARCH_TERMS:
            self.assertIn(req, terms, f"Missing required search_term: {req}")

        for row in rows:
            hc = int(row["hit_count"])
            rc = int(row["recorded_count"])
            self.assertGreaterEqual(hc, 0)
            self.assertGreaterEqual(rc, 0)
            self.assertLessEqual(rc, hc, f"{row['search_term']} recorded_count > hit_count")

    def test_no_forbidden_words(self):
        for path in (STATEMENTS_CSV, SEARCH_LOG_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} found in {path.name}")


if __name__ == "__main__":
    unittest.main()
