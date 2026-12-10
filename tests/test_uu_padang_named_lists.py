"""Tests for Tugas 31B: UU Adat Lembaga named and ordered lists."""

import csv
import re
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UU_PATH = ROOT / "docs" / "UndangAdatLembagaMinang.md"
LISTS_CSV = ROOT / "data" / "research" / "adat_tree" / "uu_padang_named_lists.csv"
SUMMARY_CSV = ROOT / "data" / "research" / "adat_tree" / "uu_padang_named_lists_summary.csv"

EXPECTED_LISTS_COLUMNS = [
    "id",
    "list_id",
    "list_label",
    "position",
    "ordinal_as_written",
    "name_as_written",
    "moiety_as_written",
    "role_as_written",
    "line_start",
    "line_end",
    "folio",
    "marker_nearby",
    "quote",
    "status",
    "caveat",
]

EXPECTED_SUMMARY_COLUMNS = [
    "list_id",
    "list_label",
    "n_names",
    "line_start",
    "line_end",
    "ordinals_used",
    "note",
]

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
    "urutan dan pemisah adalah pembacaan transliterator; bukan bukti identitas."
)

FORBIDDEN_WORDS = ("terbukti", "dikonfirmasi", "membuktikan")
MIN_LINE = 206
MAX_LINE = 5058


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()


class TestUUPadangNamedLists(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(LISTS_CSV.exists(), f"Missing {LISTS_CSV}")
        self.assertTrue(SUMMARY_CSV.exists(), f"Missing {SUMMARY_CSV}")

    def test_lists_and_summary_schema_and_consistency(self):
        self.assertTrue(LISTS_CSV.exists(), f"Missing {LISTS_CSV}")
        self.assertTrue(SUMMARY_CSV.exists(), f"Missing {SUMMARY_CSV}")

        with LISTS_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_LISTS_COLUMNS)
            rows = list(reader)

        with SUMMARY_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_SUMMARY_COLUMNS)
            summary_rows = list(reader)

        self.assertGreater(len(rows), 0, "Named lists CSV must not be empty")
        self.assertGreater(len(summary_rows), 0, "Summary CSV must not be empty")

        by_list = defaultdict(list)
        seen_ids = set()
        for idx, row in enumerate(rows, start=1):
            expected_id = f"UL{idx:03d}"
            self.assertEqual(row["id"], expected_id, f"Row {idx} id mismatch")
            self.assertNotIn(row["id"], seen_ids)
            seen_ids.add(row["id"])

            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, MIN_LINE, f"{row['id']} line_start < {MIN_LINE}")
            self.assertLessEqual(le, MAX_LINE, f"{row['id']} line_end > {MAX_LINE}")
            self.assertLessEqual(ls, le, f"{row['id']} line_start > line_end")

            self.assertTrue(row["list_id"].startswith("LST"), f"{row['id']} bad list_id")
            self.assertTrue(row["list_label"].strip(), f"{row['id']} empty list_label")
            self.assertTrue(row["ordinal_as_written"].strip(), f"{row['id']} empty ordinal_as_written")
            self.assertTrue(row["name_as_written"].strip(), f"{row['id']} empty name_as_written")
            self.assertTrue(row["moiety_as_written"].strip(), f"{row['id']} empty moiety_as_written")
            self.assertTrue(row["role_as_written"].strip(), f"{row['id']} empty role_as_written")
            self.assertTrue(row["folio"].strip(), f"{row['id']} empty folio")
            self.assertIn(row["marker_nearby"], ALLOWED_MARKER_NEARBY, f"{row['id']} bad marker_nearby")
            self.assertTrue(row["quote"].strip(), f"{row['id']} empty quote")
            self.assertEqual(row["status"], EXPECTED_STATUS, f"{row['id']} bad status")
            self.assertEqual(row["caveat"], EXPECTED_CAVEAT, f"{row['id']} bad caveat")

            by_list[row["list_id"]].append(row)

        # Verify consecutive 1..n positions per list and summary match
        summary_ids = [s["list_id"] for s in summary_rows]
        self.assertEqual(len(summary_ids), len(set(summary_ids)), "Duplicate list_id in summary")
        self.assertEqual(set(summary_ids), set(by_list.keys()), "Summary and detail list_ids differ")

        for s in summary_rows:
            lid = s["list_id"]
            lrows = by_list[lid]
            positions = [int(r["position"]) for r in lrows]
            self.assertEqual(
                positions,
                list(range(1, len(lrows) + 1)),
                f"{lid} positions not 1..n: {positions}",
            )
            self.assertEqual(int(s["n_names"]), len(lrows), f"{lid} n_names mismatch")
            sls = int(s["line_start"])
            sle = int(s["line_end"])
            self.assertGreaterEqual(sls, MIN_LINE)
            self.assertLessEqual(sle, MAX_LINE)
            self.assertLessEqual(sls, sle)
            for r in lrows:
                self.assertEqual(r["list_label"], s["list_label"], f"{r['id']} list_label != summary")

    def test_quotes_verified_in_uu_newline_indexed(self):
        self.assertTrue(LISTS_CSV.exists(), f"Missing {LISTS_CSV}")
        self.assertTrue(UU_PATH.exists(), f"Missing {UU_PATH}")
        # Strict \n splitting (matching grep -n / sed -n)
        lines = UU_PATH.read_text(encoding="utf-8").split("\n")

        with LISTS_CSV.open("r", encoding="utf-8", newline="") as f:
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

    def test_no_forbidden_words(self):
        for path in (LISTS_CSV, SUMMARY_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} found in {path.name}")


if __name__ == "__main__":
    unittest.main()
