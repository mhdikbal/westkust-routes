import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MENTIONS_CSV = ROOT / "data" / "research" / "adat_tree" / "coastal_head_successions_1666_1715.csv"
LOG_CSV = ROOT / "data" / "research" / "adat_tree" / "coastal_head_successions_1666_1715_search_log.csv"

EXPECTED_MENTIONS_COLS = [
    "id",
    "file",
    "line_start",
    "line_end",
    "year",
    "negeri",
    "form_as_written",
    "role_as_written",
    "kin_statement",
    "quote",
    "status",
    "caveat",
]
EXPECTED_LOG_COLS = ["file", "search_term", "hit_count", "recorded_count", "note"]

ALLOWED_FILES = {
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
}

ALLOWED_NEGERI = {
    "INDRAPURA",
    "PRIAMAN",
    "BAROS",
    "TIKU",
    "TIDAK_JELAS",
}

ALLOWED_KIN_STATEMENTS = {
    "AYAH_ANAK",
    "SAUDARA",
    "KEMENAKAN_OOM",
    "ANAK_DARI_ANAK_PEREMPUAN",
    "PENGGANTIAN",
    "KERABAT_LAIN",
    "TIDAK_ADA",
}

ALLOWED_STATUS = {
    "PERNYATAAN_SUMBER_VOC",
    "CATATAN_EDITOR",
}

EXACT_CAVEAT = (
    "Penyebutan satu dokumen; ejaan dan jabatan seperti ditulis; "
    "tidak ada penyatuan lintas dokumen."
)

EXPECTED_SEARCH_TERMS = [
    "indrapoer",
    "indrapoera",
    "indrapura",
    "majutte",
    "priaman",
    "pariaman",
    "baros",
    "barus",
    "ticou",
    "tiko",
    "tiku",
    "tycou",
    "ticcu",
    "keyser",
    "kayser",
    "sultan",
    "sulthan",
    "radja",
    "koning",
    "konink",
    "conincq",
    "hooft-regent",
    "hoofdregent",
    "hooftpounglou",
    "maharadja",
    "d'ilheer",
    "d'oulou",
    "radja besaer",
    "wachil",
    "overleden",
    "gestorven",
    "afgetreden",
    "afgezet",
    "in plaats",
    "in sijn plaatse",
    "opvolger",
    "successie",
    "verkoren",
    "aangesteld",
    "gesubstitueerd",
    "zoon",
    "soon",
    "zoone",
    "broeder",
    "neef",
    "nicht",
    "oom",
    "nigt",
    "susters soon",
    "sustera soon",
    "dogters zoon",
    "dochter",
    "schoonsoon",
    "swager",
    "vermaegtschapt",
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


class TestCoastalHeadSuccessions1666To1715(unittest.TestCase):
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
            expected_id = f"CH{idx:03d}"
            self.assertEqual(row["id"], expected_id, f"Unexpected id at row {idx}")
            self.assertNotIn(row["id"], seen_ids)
            seen_ids.add(row["id"])

            self.assertIn(row["file"], ALLOWED_FILES, f"Unexpected file in {row['id']}")
            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, 1, f"line_start < 1 in {row['id']}")
            self.assertGreaterEqual(le, ls, f"line_end < line_start in {row['id']}")

            yr = int(row["year"])
            self.assertGreaterEqual(yr, 1666, f"year < 1666 in {row['id']}")
            self.assertLessEqual(yr, 1715, f"year > 1715 in {row['id']}")

            self.assertIn(row["negeri"], ALLOWED_NEGERI, f"Bad negeri in {row['id']}")
            self.assertTrue(row["form_as_written"].strip(), f"Empty form_as_written in {row['id']}")
            self.assertTrue(row["role_as_written"].strip(), f"Empty role_as_written in {row['id']}")
            self.assertIn(row["kin_statement"], ALLOWED_KIN_STATEMENTS, f"Bad kin_statement in {row['id']}")
            self.assertIn(row["status"], ALLOWED_STATUS, f"Bad status in {row['id']}")
            self.assertEqual(row["caveat"], EXACT_CAVEAT, f"Bad caveat in {row['id']}")

    def test_mentions_quotes_verified_in_full_files(self):
        self.assertTrue(MENTIONS_CSV.exists(), f"Missing {MENTIONS_CSV}")
        file_lines_cache = {}
        with MENTIONS_CSV.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for row in rows:
            rel_path = row["file"]
            full_path = ROOT / rel_path
            if not full_path.exists():
                self.skipTest(f"Source file not present: {rel_path}")
            if rel_path not in file_lines_cache:
                file_lines_cache[rel_path] = full_path.read_text(encoding="utf-8").split("\n")
            lines = file_lines_cache[rel_path]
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
                f"Quote not found at {rel_path}:{ls}-{le} for {row['id']}\n"
                f"Quote:   {norm_quote!r}\nExcerpt: {norm_excerpt!r}",
            )

    def test_search_log_completeness_and_schema(self):
        self.assertTrue(LOG_CSV.exists(), f"Missing {LOG_CSV}")
        with LOG_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_LOG_COLS)
            rows = list(reader)

        seen_pairs = set()
        for row in rows:
            pair = (row["file"], row["search_term"])
            self.assertNotIn(pair, seen_pairs, f"Duplicate search log row: {pair}")
            seen_pairs.add(pair)
            hc = int(row["hit_count"])
            rc = int(row["recorded_count"])
            self.assertGreaterEqual(hc, 0, f"Negative hit_count in {pair}")
            self.assertGreaterEqual(rc, 0, f"Negative recorded_count in {pair}")
            self.assertLessEqual(rc, hc, f"recorded_count > hit_count in {pair} ({rc} > {hc})")
            if hc > rc:
                self.assertTrue(
                    row["note"].strip(),
                    f"Missing note explaining unrecorded hits for {pair} (hits={hc}, recorded={rc})",
                )

        expected_pairs = {(f, t) for f in ALLOWED_FILES for t in EXPECTED_SEARCH_TERMS}
        self.assertEqual(seen_pairs, expected_pairs, "Search log must cover all 19 files x 55 search terms")

    def test_no_forbidden_words(self):
        for path in (MENTIONS_CSV, LOG_CSV):
            self.assertTrue(path.exists(), f"Missing {path}")
            content = path.read_text(encoding="utf-8").lower()
            for word in FORBIDDEN_WORDS:
                self.assertNotIn(word, content, f"Forbidden word {word!r} in {path.name}")


if __name__ == "__main__":
    unittest.main()
