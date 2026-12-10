import csv
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSHEET_CSV = ROOT / "docs" / "lembar_kerja_ranji_1700_1790.csv"
STATEMENTS_CSV = ROOT / "data" / "research" / "adat_tree" / "ranji_1700_1790_statements.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "ranji_1700_1790_search_log.csv"

EXPECTED_STATEMENTS_COLS = [
    "id",
    "passage_no",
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
    "volume",
    "line_start",
    "line_end",
    "statement_count",
    "note",
]
ALLOWED_STATUS = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
EXACT_CAVEAT = (
    "Penyebutan satu dokumen; ejaan dan jabatan seperti ditulis; "
    "tidak ada penyatuan lintas dokumen."
)
FORBIDDEN_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|membuktikan|skor|peringkat|identik)\b|adalah orang yang sama",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"\u00ad\s*", "", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def has_exact_disk_case(root: Path, rel_path: str) -> bool:
    cur = root
    for part in Path(rel_path).parts:
        if not cur.is_dir():
            return False
        entries = os.listdir(cur)
        if part not in entries:
            return False
        cur = cur / part
    return cur.is_file()


class TestRanji1700To1790Statements(unittest.TestCase):
    def test_files_exist(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")

    def test_log_matches_worksheet_and_counts(self):
        self.assertTrue(WORKSHEET_CSV.exists(), f"Missing {WORKSHEET_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")

        with WORKSHEET_CSV.open("r", encoding="utf-8", newline="") as f:
            ws_rows = list(csv.DictReader(f))
        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            log_reader = csv.DictReader(f)
            self.assertEqual(log_reader.fieldnames, EXPECTED_LOG_COLS)
            log_rows = list(log_reader)
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            stmt_reader = csv.DictReader(f)
            self.assertEqual(stmt_reader.fieldnames, EXPECTED_STATEMENTS_COLS)
            stmt_rows = list(stmt_reader)

        self.assertEqual(len(log_rows), 105)
        self.assertEqual([int(r["passage_no"]) for r in log_rows], list(range(1, 106)))

        ws_by_no = {int(r["no"]): r for r in ws_rows}
        counts = {i: 0 for i in range(1, 106)}
        for r in stmt_rows:
            pno = int(r["passage_no"])
            self.assertIn(pno, counts, f"Unexpected passage_no {pno} in {r['id']}")
            counts[pno] += 1

        for lr in log_rows:
            pno = int(lr["passage_no"])
            ws = ws_by_no[pno]
            self.assertEqual(lr["volume"], ws["volume"])
            self.assertEqual(lr["line_start"], ws["line_start"])
            self.assertEqual(lr["line_end"], ws["line_end"])
            sc = int(lr["statement_count"])
            self.assertEqual(sc, counts[pno], f"Count mismatch for passage_no {pno}")
            if sc == 0:
                self.assertIn("TIDAK_ADA_PERNYATAAN", lr["note"])
                reason = lr["note"].replace("TIDAK_ADA_PERNYATAAN", "").strip(" :;-")
                self.assertTrue(reason, f"Missing reason for zero-statement passage {pno}")
            else:
                self.assertTrue(lr["note"].strip(), f"Empty note for passage {pno}")

    def test_statements_schema_and_values(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        self.assertGreater(len(rows), 0)
        seen_ids = set()
        for idx, r in enumerate(rows, start=1):
            expected_id = f"RS{idx:03d}"
            self.assertEqual(r["id"], expected_id)
            self.assertNotIn(r["id"], seen_ids)
            seen_ids.add(r["id"])

            self.assertIn(r["status"], ALLOWED_STATUS, f"Bad status in {r['id']}")
            self.assertEqual(r["caveat"], EXACT_CAVEAT, f"Bad caveat in {r['id']}")
            self.assertTrue(
                r["year"] == "TIDAK_TERLIHAT" or re.fullmatch(r"\d{4}", r["year"]),
                f"Bad year {r['year']!r} in {r['id']}",
            )
            for col in ("form_as_written", "role_as_written", "place_as_written", "kin_statement", "quote"):
                self.assertTrue(r[col].strip(), f"Empty {col} in {r['id']}")

    def test_quotes_exist_in_corpus_range_plus_minus_5(self):
        self.assertTrue(STATEMENTS_CSV.exists(), f"Missing {STATEMENTS_CSV}")
        with STATEMENTS_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        cache = {}
        for r in rows:
            rel = r["file"]
            path = ROOT / rel
            self.assertTrue(
                has_exact_disk_case(ROOT, rel),
                f"Corpus file missing or wrong case: {rel}",
            )
            if rel not in cache:
                cache[rel] = path.read_text(encoding="utf-8").split("\n")
            lines = cache[rel]
            ls = int(r["line_start"])
            le = int(r["line_end"])
            self.assertGreaterEqual(ls, 1, f"line_start < 1 in {r['id']}")
            self.assertGreaterEqual(le, ls, f"line_end < line_start in {r['id']}")
            self.assertLessEqual(le, len(lines), f"line_end out of range in {r['id']}")

            lo = max(0, ls - 6)
            hi = min(len(lines), le + 5)
            excerpt = normalize_text("\n".join(lines[lo:hi]))
            quote = normalize_text(r["quote"])
            self.assertIn(
                quote,
                excerpt,
                f"Quote not found in {rel}:{ls}-{le} (+/-5) for {r['id']}\nQuote: {quote!r}\nExcerpt: {excerpt!r}",
            )

    def test_no_forbidden_words(self):
        for path in (STATEMENTS_CSV, LOG_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            txt = path.read_text(encoding="utf-8")
            m = FORBIDDEN_RE.search(txt)
            self.assertIsNone(m, f"Forbidden word {m.group(0)!r} in {path.name}" if m else "")


if __name__ == "__main__":
    unittest.main()
