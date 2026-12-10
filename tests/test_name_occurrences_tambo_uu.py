"""Tests for Tugas 32: occurrences of UU Padang list names in Tambo and elsewhere in UU."""

import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAMBO_PATH = ROOT / "docs" / "TAMBO INDERAPURA_2023.md"
UU_PATH = ROOT / "docs" / "UndangAdatLembagaMinang.md"
OCC_CSV = ROOT / "data" / "research" / "adat_tree" / "name_occurrences_tambo_uu.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "name_occurrences_tambo_uu_search_log.csv"

EXPECTED_OCC_COLUMNS = [
    "id",
    "naskah",
    "search_term",
    "form_as_written",
    "line_start",
    "line_end",
    "naskah_page",
    "role_nearby",
    "kin_nearby",
    "quote",
    "status",
    "caveat",
]

EXPECTED_LOG_COLUMNS = [
    "naskah",
    "search_term",
    "hit_count",
    "recorded_count",
    "note",
]

REQUIRED_SEARCH_TERMS = [
    "Rangkayo Kecil",
    "Rangkayo Kacik",
    "Raja Alam",
    "Rajo Alam",
    "Marah Laut",
    "Rajo Darat",
    "Raja Darat",
    "Rajo Mansyur",
    "Raja Mansur",
    "Sultan Ameh",
    "Sultan Basa",
    "Sultan Bungus",
    "Sultan Mayan",
    "Rajo Johan",
    "Rajo Jalil",
    "Rajo di Hilir",
    "Raja di Hilir",
    "Rajo Jambi",
    "Marah Bayang",
    "Marah Indo",
    "Mandahari",
    "Datuk Kayo",
    "Sutan Batuah",
    "Maharajo Lenggang",
    "Sutan Maharajo",
    "Mansyur",
]

ALLOWED_NASKAH = {"TAMBO", "UU"}
EXPECTED_STATUS = "KEMUNCULAN_NAMA_BELUM_DITAFSIRKAN"
EXPECTED_CAVEAT = (
    "Kemunculan satu naskah; kesamaan bentuk nama bukan identitas dan bukan "
    "konfirmasi; tidak ada penyatuan lintas naskah."
)
FORBIDDEN_WORDS = ("terbukti", "dikonfirmasi", "membuktikan")

RANGES = {
    "TAMBO": (435, 9371),
    "UU": (206, 5058),
}
EXCLUDED_UU_RANGES = ((4823, 4834), (4836, 4844))


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def ranges_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start <= b_end and b_start <= a_end


class TestNameOccurrencesTamboUU(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(OCC_CSV.exists(), f"Missing {OCC_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")

    def test_occurrences_schema_ranges_and_exclusions(self):
        self.assertTrue(OCC_CSV.exists(), f"Missing {OCC_CSV}")
        with OCC_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_OCC_COLUMNS)
            rows = list(reader)

        self.assertGreater(len(rows), 0, "Occurrences CSV must not be empty")
        seen_ids = set()
        for idx, row in enumerate(rows, start=1):
            expected_id = f"NO{idx:03d}"
            self.assertEqual(row["id"], expected_id, f"Row {idx} id mismatch")
            self.assertNotIn(row["id"], seen_ids)
            seen_ids.add(row["id"])

            naskah = row["naskah"]
            self.assertIn(naskah, ALLOWED_NASKAH, f"{row['id']} bad naskah")
            self.assertIn(row["search_term"], REQUIRED_SEARCH_TERMS, f"{row['id']} bad search_term")

            ls = int(row["line_start"])
            le = int(row["line_end"])
            min_l, max_l = RANGES[naskah]
            self.assertGreaterEqual(ls, min_l, f"{row['id']} line_start < {min_l}")
            self.assertLessEqual(le, max_l, f"{row['id']} line_end > {max_l}")
            self.assertLessEqual(ls, le, f"{row['id']} line_start > line_end")

            if naskah == "UU":
                for ex_s, ex_e in EXCLUDED_UU_RANGES:
                    self.assertFalse(
                        ranges_overlap(ls, le, ex_s, ex_e),
                        f"{row['id']} UU line {ls}-{le} overlaps excluded LST range {ex_s}-{ex_e}",
                    )

            for col in ("form_as_written", "naskah_page", "role_nearby", "kin_nearby", "quote"):
                self.assertTrue(row[col].strip(), f"{row['id']} empty {col}")

            self.assertEqual(row["status"], EXPECTED_STATUS, f"{row['id']} bad status")
            self.assertEqual(row["caveat"], EXPECTED_CAVEAT, f"{row['id']} bad caveat")

    def test_quotes_verified_newline_indexed(self):
        self.assertTrue(OCC_CSV.exists(), f"Missing {OCC_CSV}")
        # Strict \n splitting (matching grep -n / sed -n)
        texts = {
            "TAMBO": TAMBO_PATH.read_text(encoding="utf-8").split("\n"),
            "UU": UU_PATH.read_text(encoding="utf-8").split("\n"),
        }

        with OCC_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            ls = int(row["line_start"])
            le = int(row["line_end"])
            excerpt = normalize_text("\n".join(texts[row["naskah"]][ls - 1 : le]))
            quote_norm = normalize_text(row["quote"])
            self.assertIn(
                quote_norm,
                excerpt,
                f"{row['id']} ({row['naskah']} L{ls}-{le}) quote not found:\nQuote: {quote_norm!r}\nExcerpt: {excerpt!r}",
            )

    def test_search_log_complete_52_rows(self):
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")
        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_LOG_COLUMNS)
            rows = list(reader)

        self.assertEqual(len(rows), 52, f"Expected 52 log rows (26 x 2), got {len(rows)}")
        expected_pairs = {(n, t) for n in ("TAMBO", "UU") for t in REQUIRED_SEARCH_TERMS}
        actual_pairs = [(r["naskah"], r["search_term"]) for r in rows]
        self.assertEqual(len(actual_pairs), len(set(actual_pairs)), "Duplicate (naskah, search_term) in log")
        self.assertEqual(set(actual_pairs), expected_pairs, "Missing or extra pairs in log")

        for row in rows:
            hc = int(row["hit_count"])
            rc = int(row["recorded_count"])
            self.assertGreaterEqual(hc, 0)
            self.assertGreaterEqual(rc, 0)
            self.assertLessEqual(rc, hc, f"{row['naskah']} {row['search_term']} recorded > hit")

    def test_no_forbidden_words(self):
        for path in (OCC_CSV, LOG_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} found in {path.name}")


if __name__ == "__main__":
    unittest.main()
