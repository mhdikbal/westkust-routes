"""Tests for Dato Bandara/Bandhara Padang mentions and kin statements (1666-1699, Tugas 25)."""

from __future__ import annotations

import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MENTIONS_CSV = ROOT / "data" / "research" / "adat_tree" / "dato_bandara_mentions.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "dato_bandara_search_log.csv"

EXPECTED_MENTION_COLUMNS = [
    "id",
    "file",
    "line_start",
    "line_end",
    "year",
    "form_as_written",
    "place_as_written",
    "role_as_written",
    "kin_statement",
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
    "docs/GM/GeneraleMissiven_4.md",
    "docs/GM/GeneraleMissiven_5.md",
    "docs/GM/GeneraleMissiven_6.md",
    "docs/cd/CD2.md",
    "docs/cd/CD3.md",
    "docs/cd/CD4.md",
    "docs/DR/DR1666-1667.md",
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
]

FIXED_SEARCH_TERMS = [
    "bandara",
    "bandhara",
    "bandaro",
    "bandaharo",
    "bendahara",
    "dato bandara",
    "datoe bandara",
    "bandara/bandhara + broeder",
    "bandara/bandhara + soon",
    "bandara/bandhara + soone",
    "bandara/bandhara + zoon",
    "bandara/bandhara + zoons",
    "bandara/bandhara + dochter",
    "bandara/bandhara + neef",
    "bandara/bandhara + nicht",
    "bandara/bandhara + oom",
    "bandara/bandhara + swager",
    "bandara/bandhara + schoonsoon",
    "bandara/bandhara + vader",
    "bandara/bandhara + kinderen",
    "bandara/bandhara + panglima radja",
    "bandara/bandhara + padang",
    "bandara/bandhara + padangh",
    "bandara/bandhara + indrapoer",
    "bandara/bandhara + baros",
    "bandara/bandhara + priaman",
    "bandara/bandhara + tico",
    "bandara/bandhara + ticou",
]

VALID_KIN_STATEMENTS = {
    "BROER_PANGLIMA_RADJA",
    "ANAK_BANDARA",
    "KEMENAKAN_OOM",
    "KERABAT_LAIN",
    "TIDAK_ADA",
}
VALID_STATUSES = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
EXPECTED_CAVEAT = (
    "Penyebutan satu dokumen; ejaan dan tempat seperti ditulis; "
    "tidak ada penyatuan lintas dokumen."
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


class TestDatoBandaraMentions(unittest.TestCase):
    def test_files_exist(self) -> None:
        self.assertTrue(MENTIONS_CSV.exists(), f"Missing {MENTIONS_CSV}")
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")

    def test_exact_columns_and_no_score_columns(self) -> None:
        m_cols, m_rows = _load_csv(MENTIONS_CSV)
        l_cols, l_rows = _load_csv(LOG_CSV)
        self.assertEqual(m_cols, EXPECTED_MENTION_COLUMNS)
        self.assertEqual(l_cols, EXPECTED_LOG_COLUMNS)
        self.assertGreater(len(m_rows), 0)
        self.assertGreater(len(l_rows), 0)
        for col in m_cols + l_cols:
            for bad in FORBIDDEN_COL_SUBSTRS:
                self.assertNotIn(bad, col.lower())

    def test_ids_vocab_years_and_caveat(self) -> None:
        _, rows = _load_csv(MENTIONS_CSV)
        seen_ids: set[str] = set()
        for idx, r in enumerate(rows, start=1):
            expected_id = f"DB{idx:03d}"
            self.assertEqual(r["id"], expected_id)
            self.assertNotIn(r["id"], seen_ids)
            seen_ids.add(r["id"])

            self.assertIn(r["file"], EXPECTED_FILES, f"Unexpected file in {r['id']}")
            self.assertIn(r["kin_statement"], VALID_KIN_STATEMENTS, f"Bad kin_statement in {r['id']}")
            self.assertIn(r["status"], VALID_STATUSES, f"Bad status in {r['id']}")
            self.assertEqual(r["caveat"], EXPECTED_CAVEAT, f"Bad caveat in {r['id']}")

            year = int(r["year"])
            self.assertGreaterEqual(year, 1666, f"Year < 1666 in {r['id']}")
            self.assertLessEqual(year, 1699, f"Year > 1699 in {r['id']}")

            for field in ("form_as_written", "place_as_written", "role_as_written", "quote"):
                self.assertTrue(r[field].strip(), f"Empty {field} in {r['id']}")

            # Padang context only in mentions CSV
            self.assertIn(
                "padang",
                r["place_as_written"].lower(),
                f"Non-Padang row in mentions CSV: {r['id']} -> {r['place_as_written']}",
            )

            ls = int(r["line_start"])
            le = int(r["line_end"])
            self.assertGreaterEqual(ls, 1)
            self.assertGreaterEqual(le, ls)

    def test_quotes_verified_on_full_source_files(self) -> None:
        _, rows = _load_csv(MENTIONS_CSV)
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

    def test_no_forbidden_words(self) -> None:
        for path in (MENTIONS_CSV, LOG_CSV):
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} in {path.name}")


if __name__ == "__main__":
    unittest.main()
