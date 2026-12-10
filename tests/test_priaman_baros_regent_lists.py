"""Tests for Priaman and Baros regent/headman lists (1668-1698, Tugas 23)."""

from __future__ import annotations

import csv
import re
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTS_CSV = ROOT / "data" / "research" / "adat_tree" / "priaman_baros_regent_lists.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "priaman_baros_regent_search_log.csv"

EXPECTED_LIST_COLUMNS = [
    "id",
    "file",
    "line_start",
    "line_end",
    "year",
    "polity",
    "document",
    "position_as_written",
    "name_as_written",
    "position_order",
    "list_size_stated",
    "quote",
    "status",
    "caveat",
]

EXPECTED_LOG_COLUMNS = [
    "file",
    "search_term",
    "hit_count",
    "recorded_count",
    "note",
]

EXPECTED_FILES = [
    "docs/cd/CD2.md",
    "docs/cd/CD3.md",
    "docs/cd/CD4.md",
    "docs/DR/DR1668-1669.md",
    "docs/DR/DR1670-1671.md",
    "docs/DR/DR1672.md",
    "docs/DR/DR1673.md",
    "docs/DR/DR1674.md",
    "docs/DR/DR1675.md",
    "docs/DR/DR1676.md",
    "docs/DR/DR1677.md",
    "docs/DR/DR1678.md",
    "docs/DR/DR1679.md",
    "docs/DR/DR1680.md",
    "docs/DR/DR1681.md",
    "docs/GM/GeneraleMissiven_4.md",
    "docs/GM/GeneraleMissiven_5.md",
]

FIXED_SEARCH_TERMS = [
    "priaman",
    "pr[iy]aman",
    "pariaman",
    "baros",
    "barus",
    "bandara",
    "bandhara",
    "tommongon",
    "tumenggung",
    "orangcaya",
    "radja",
    "panglima",
    "regent",
    "regenten",
    "hoofden",
]

VALID_POLITIES = {"PRIAMAN", "BAROS"}
VALID_STATUSES = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
EXPECTED_CAVEAT = (
    "Daftar satu dokumen; nama dan jabatan seperti ditulis; "
    "tidak ada penggabungan tokoh antar dokumen."
)
FORBIDDEN_WORDS = (
    "terbukti",
    "dikonfirmasi",
    "membuktikan",
    "adalah orang yang sama",
    "identik",
)
FORBIDDEN_COL_SUBSTRS = ("score", "skor", "weight", "bobot", "rank", "peringkat")


def _norm(text: str) -> str:
    text = re.sub(r"\u00ad\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


class TestPriamanBarosRegentLists(unittest.TestCase):
    def test_files_exist(self) -> None:
        self.assertTrue(LISTS_CSV.exists(), f"Missing {LISTS_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")

    def test_exact_columns_and_no_score_columns(self) -> None:
        list_cols, list_rows = _load_csv(LISTS_CSV)
        log_cols, log_rows = _load_csv(LOG_CSV)
        self.assertEqual(list_cols, EXPECTED_LIST_COLUMNS)
        self.assertEqual(log_cols, EXPECTED_LOG_COLUMNS)
        self.assertGreater(len(list_rows), 0)
        self.assertGreater(len(log_rows), 0)
        for col in list_cols + log_cols:
            for bad in FORBIDDEN_COL_SUBSTRS:
                self.assertNotIn(bad, col.lower())

    def test_ids_vocab_years_and_caveat(self) -> None:
        _, rows = _load_csv(LISTS_CSV)
        seen_ids: set[str] = set()
        seen_polities: set[str] = set()
        for idx, r in enumerate(rows, start=1):
            expected_id = f"PB{idx:03d}"
            self.assertEqual(r["id"], expected_id)
            self.assertNotIn(r["id"], seen_ids)
            seen_ids.add(r["id"])

            self.assertIn(r["file"], EXPECTED_FILES, f"Unexpected source file in {r['id']}")
            self.assertIn(r["polity"], VALID_POLITIES, f"Bad polity in {r['id']}")
            seen_polities.add(r["polity"])
            self.assertIn(r["status"], VALID_STATUSES, f"Bad status in {r['id']}")
            self.assertEqual(r["caveat"], EXPECTED_CAVEAT, f"Bad caveat in {r['id']}")

            year = int(r["year"])
            self.assertGreaterEqual(year, 1668, f"Year < 1668 in {r['id']}")
            self.assertLessEqual(year, 1698, f"Year > 1698 in {r['id']}")

            for field in ("document", "position_as_written", "name_as_written", "quote"):
                self.assertTrue(r[field].strip(), f"Empty {field} in {r['id']}")

            ls = r["list_size_stated"].strip()
            if ls != "TIDAK_DISEBUT":
                self.assertTrue(ls.isdigit() and int(ls) > 0, f"Bad list_size_stated in {r['id']}: {ls}")

            ls_no = int(r["line_start"])
            le_no = int(r["line_end"])
            self.assertGreaterEqual(ls_no, 1)
            self.assertGreaterEqual(le_no, ls_no)

        self.assertEqual(seen_polities, VALID_POLITIES)

    def test_position_order_consecutive_per_list(self) -> None:
        _, rows = _load_csv(LISTS_CSV)
        groups: dict[tuple[str, str, str], list[int]] = defaultdict(list)
        for r in rows:
            key = (r["file"], r["document"], r["polity"])
            groups[key].append(int(r["position_order"]))

        self.assertGreater(len(groups), 0)
        for key, orders in groups.items():
            expected = list(range(1, len(orders) + 1))
            self.assertEqual(
                orders,
                expected,
                f"Non-consecutive position_order for {key}: {orders}",
            )

    def test_quotes_verified_on_full_source_files(self) -> None:
        _, rows = _load_csv(LISTS_CSV)
        cache: dict[str, list[str]] = {}
        verified = 0
        for r in rows:
            rel = r["file"]
            src_path = ROOT / rel
            if not src_path.exists():
                continue
            if rel not in cache:
                cache[rel] = src_path.read_text(encoding="utf-8", errors="replace").split("\n")
            lines = cache[rel]
            ls = int(r["line_start"])
            le = int(r["line_end"])
            self.assertLessEqual(le, len(lines), f"line_end out of range in {r['id']}")
            snippet = _norm(" ".join(lines[ls - 1 : le]))
            quote = _norm(r["quote"])
            self.assertIn(
                quote,
                snippet,
                f"Quote mismatch in {r['id']} ({rel}:{ls}-{le}):\n  quote={quote!r}\n  text ={snippet!r}",
            )
            verified += 1
        if any((ROOT / f).exists() for f in EXPECTED_FILES):
            self.assertEqual(verified, len(rows))

    def test_search_log_complete_all_files_and_terms(self) -> None:
        _, rows = _load_csv(LOG_CSV)
        expected_pairs = {(f, t) for f in EXPECTED_FILES for t in FIXED_SEARCH_TERMS}
        actual_pairs: set[tuple[str, str]] = set()
        for r in rows:
            pair = (r["file"], r["search_term"])
            self.assertNotIn(pair, actual_pairs, f"Duplicate log pair: {pair}")
            actual_pairs.add(pair)
            hc = int(r["hit_count"])
            rc = int(r["recorded_count"])
            self.assertGreaterEqual(hc, 0)
            self.assertGreaterEqual(rc, 0)
            self.assertTrue(r["note"].strip(), f"Empty note in log {pair}")
        self.assertEqual(actual_pairs, expected_pairs)

    def test_no_forbidden_words_or_raddeen_conflation(self) -> None:
        for path in (LISTS_CSV, LOG_CSV):
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} in {path.name}")
        lists_text = LISTS_CSV.read_text(encoding="utf-8").lower()
        self.assertNotIn("raddeen", lists_text)
        self.assertNotIn("tamonggon", lists_text)


if __name__ == "__main__":
    unittest.main()
