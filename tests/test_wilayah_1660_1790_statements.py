import csv
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSHEET_CSV = ROOT / "docs" / "lembar_kerja_wilayah_kambang_airhaji_salido_indrapura.csv"
STATEMENTS_CSV = ROOT / "data" / "research" / "adat_tree" / "wilayah_1660_1790_statements.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "wilayah_1660_1790_search_log.csv"

EXPECTED_STATEMENTS_COLS = [
    "id",
    "passage_no",
    "wilayah",
    "volume",
    "file",
    "line_start",
    "line_end",
    "year",
    "form_as_written",
    "role_as_written",
    "place_as_written",
    "kin_statement",
    "quote",
    "status",
    "caveat",
]

EXPECTED_LOG_COLS = [
    "passage_no",
    "wilayah",
    "volume",
    "line_start",
    "line_end",
    "statement_count",
    "note",
]

ALLOWED_WILAYAH = {"KAMBANG", "AIR_HAJI", "SALIDO", "INDRAPURA"}
ALLOWED_STATUS = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
EXACT_CAVEAT = "Penyebutan satu dokumen; ejaan dan jabatan seperti ditulis; tidak ada penyatuan lintas dokumen."
FORBIDDEN_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|membuktikan|skor|peringkat|identik)\b|adalah orang yang sama",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def has_exact_disk_case(root: Path, rel_path: str) -> bool:
    parts = Path(rel_path).parts
    if not parts:
        return False
    cur = root
    for part in parts:
        if not cur.is_dir():
            return False
        if part not in os.listdir(cur):
            return False
        cur = cur / part
    return cur.is_file()


class TestWilayah16601790Statements(unittest.TestCase):
    def _load_worksheet(self) -> dict[str, dict[str, str]]:
        with WORKSHEET_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        return {row["no"]: row for row in rows}

    def test_files_exist_with_expected_columns(self) -> None:
        self.assertTrue(WORKSHEET_CSV.is_file(), f"Missing worksheet: {WORKSHEET_CSV}")
        self.assertTrue(STATEMENTS_CSV.is_file(), f"Missing statements CSV: {STATEMENTS_CSV}")
        self.assertTrue(LOG_CSV.is_file(), f"Missing search log CSV: {LOG_CSV}")

        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            st_reader = csv.DictReader(f)
            self.assertEqual(st_reader.fieldnames, EXPECTED_STATEMENTS_COLS)

        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            log_reader = csv.DictReader(f)
            self.assertEqual(log_reader.fieldnames, EXPECTED_LOG_COLS)

    def test_search_log_covers_all_68_passages(self) -> None:
        ws_by_no = self._load_worksheet()
        self.assertEqual(len(ws_by_no), 68)

        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            statements = list(csv.DictReader(f))
        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            log_rows = list(csv.DictReader(f))

        self.assertEqual(len(log_rows), 68)
        self.assertEqual([r["passage_no"] for r in log_rows], [str(i) for i in range(1, 69)])

        counts_by_passage: dict[str, int] = {}
        for row in statements:
            pno = row["passage_no"]
            counts_by_passage[pno] = counts_by_passage.get(pno, 0) + 1

        for row in log_rows:
            pno = row["passage_no"]
            ws = ws_by_no[pno]
            self.assertIn(row["wilayah"], ALLOWED_WILAYAH)
            self.assertEqual(row["wilayah"], ws["wilayah"])
            self.assertEqual(row["volume"], ws["volume"])
            self.assertEqual(row["line_start"], ws["line_start"])
            self.assertEqual(row["line_end"], ws["line_end"])

            st_count = int(row["statement_count"])
            self.assertEqual(st_count, counts_by_passage.get(pno, 0), f"Mismatch for passage {pno}")

            note = row["note"].strip()
            self.assertTrue(note, f"Empty note for passage {pno}")
            if st_count == 0:
                self.assertIn("TIDAK_ADA_PERNYATAAN", note, f"Missing marker for passage {pno}")
                after = note.replace("TIDAK_ADA_PERNYATAAN", "").strip(" :-|;")
                self.assertTrue(after, f"Missing reason after TIDAK_ADA_PERNYATAAN for passage {pno}")

    def test_statement_rows_metadata_and_schema(self) -> None:
        ws_by_no = self._load_worksheet()
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            statements = list(csv.DictReader(f))

        self.assertGreater(len(statements), 0)

        for idx, row in enumerate(statements, start=1):
            self.assertEqual(row["id"], f"WL{idx:03d}")
            pno = row["passage_no"]
            self.assertIn(pno, ws_by_no)
            ws = ws_by_no[pno]

            self.assertIn(row["wilayah"], ALLOWED_WILAYAH)
            self.assertEqual(row["wilayah"], ws["wilayah"])
            self.assertEqual(row["volume"], ws["volume"])
            self.assertIn(row["status"], ALLOWED_STATUS)
            self.assertEqual(row["caveat"], EXACT_CAVEAT)

            year = row["year"]
            self.assertTrue(
                year == "TIDAK_TERLIHAT" or re.fullmatch(r"\d{4}", year) is not None,
                f"{row['id']} invalid year: {year!r}",
            )

            for field in ("form_as_written", "role_as_written", "place_as_written", "kin_statement", "quote"):
                self.assertTrue(row[field].strip(), f"{row['id']} empty field {field}")

            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, 1)
            self.assertGreaterEqual(le, ls)

    def test_quotes_match_corpus_with_exact_disk_case(self) -> None:
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            statements = list(csv.DictReader(f))

        file_cache: dict[str, list[str]] = {}
        for row in statements:
            rel_file = row["file"]
            self.assertTrue(
                has_exact_disk_case(ROOT, rel_file),
                f"{row['id']} file path case mismatch or missing: {rel_file}",
            )
            if rel_file not in file_cache:
                file_cache[rel_file] = (ROOT / rel_file).read_text(encoding="utf-8").split("\n")

            lines = file_cache[rel_file]
            ls = int(row["line_start"])
            le = int(row["line_end"])
            window_start = max(0, ls - 6)
            window_end = min(len(lines), le + 5)
            window_text = normalize_text("\n".join(lines[window_start:window_end]))
            quote_norm = normalize_text(row["quote"])
            self.assertIn(
                quote_norm,
                window_text,
                f"{row['id']} quote not found near {rel_file}:{ls}-{le}",
            )

    def test_no_forbidden_claims_in_either_csv(self) -> None:
        for csv_path in (STATEMENTS_CSV, LOG_CSV):
            content = csv_path.read_text(encoding="utf-8")
            match = FORBIDDEN_RE.search(content)
            if match is not None:
                self.fail(f"Forbidden word {match.group(0)!r} in {csv_path}")


if __name__ == "__main__":
    unittest.main()
