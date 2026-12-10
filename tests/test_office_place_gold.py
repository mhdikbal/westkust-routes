import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET_PATH = ROOT / "docs" / "lembar_anotasi_jabatan_lokasi_1700_1790.csv"
GOLD_PATH = ROOT / "data" / "research" / "adat_tree" / "office_place_gold.csv"

EXPECTED_COLUMNS = [
    "no",
    "row_id",
    "office_classes",
    "office_counts",
    "relative",
    "events",
    "seat_places",
    "region_places",
    "external_places",
    "mentioned_places",
    "unresolved",
    "note",
]

ALLOWED_OFFICE_CLASSES = {
    "PANGLIMA",
    "BENDAHARA",
    "PENGHULU",
    "MANTRI",
    "REGENT",
    "HOOFD",
    "RAADSLID",
    "RADJA",
    "SULTAN_KEYSER",
    "UTUSAN",
    "LAIN",
    "TIDAK_ADA",
}

ALLOWED_EVENTS = {
    "DIANGKAT",
    "DISINGKIRKAN",
    "WAFAT",
    "KOSONG",
    "TIDAK_ADA",
}

ALLOWED_YES_NO = {"YA", "TIDAK"}
FORBIDDEN_WORDS = ("terbukti", "dikonfirmasi", "membuktikan", "skor", "peringkat")


def normalize_corpus_window(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"-\s*\n\s*", "", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def normalize_place_token(token: str) -> str:
    token = token.replace("\u00ad", "")
    return re.sub(r"\s+", " ", token).strip().lower()


class TestOfficePlaceGold(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus_cache: dict[str, list[str]] = {}
        with SHEET_PATH.open(encoding="utf-8", newline="") as f:
            cls.sheet_rows = list(csv.DictReader(f))

    def _get_lines(self, rel_path: str) -> list[str]:
        if rel_path not in self.corpus_cache:
            self.corpus_cache[rel_path] = (ROOT / rel_path).read_text(
                encoding="utf-8"
            ).split("\n")
        return self.corpus_cache[rel_path]

    def test_gold_file_exists_and_matches_schema_and_rows(self) -> None:
        self.assertTrue(GOLD_PATH.exists(), f"Missing gold CSV: {GOLD_PATH}")
        with GOLD_PATH.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, EXPECTED_COLUMNS)
            gold_rows = list(reader)

        self.assertEqual(len(self.sheet_rows), 198)
        self.assertEqual(len(gold_rows), 198)

        for idx, (sheet_row, gold_row) in enumerate(
            zip(self.sheet_rows, gold_rows), start=1
        ):
            self.assertEqual(gold_row["no"], str(idx), f"Row {idx} 'no' mismatch")
            self.assertEqual(
                gold_row["row_id"],
                sheet_row["row_id"],
                f"Row {idx} 'row_id' mismatch",
            )

    def test_gold_field_values_and_corpus_places(self) -> None:
        self.assertTrue(GOLD_PATH.exists(), f"Missing gold CSV: {GOLD_PATH}")
        with GOLD_PATH.open(encoding="utf-8", newline="") as f:
            gold_rows = list(csv.DictReader(f))

        self.assertEqual(len(gold_rows), len(self.sheet_rows))

        for sheet_row, gold_row in zip(self.sheet_rows, gold_rows):
            row_tag = f"#{gold_row['no']} ({gold_row['row_id']})"

            for col in EXPECTED_COLUMNS[:-1]:
                self.assertNotEqual(
                    gold_row[col], "", f"{row_tag} column '{col}' must not be empty"
                )

            # Forbidden words across all fields including note
            for col in EXPECTED_COLUMNS:
                val_lower = (gold_row[col] or "").lower()
                for word in FORBIDDEN_WORDS:
                    self.assertNotIn(
                        word,
                        val_lower,
                        f"{row_tag} column '{col}' contains forbidden word '{word}'",
                    )

            # office_classes and office_counts
            classes = gold_row["office_classes"].split("|")
            counts = gold_row["office_counts"].split("|")
            for c in classes:
                self.assertEqual(c, c.strip(), f"{row_tag} whitespace in office_classes")
                self.assertIn(
                    c, ALLOWED_OFFICE_CLASSES, f"{row_tag} invalid office_class '{c}'"
                )
            if "TIDAK_ADA" in classes:
                self.assertEqual(
                    classes,
                    ["TIDAK_ADA"],
                    f"{row_tag} TIDAK_ADA cannot be mixed with other classes",
                )
                self.assertEqual(
                    counts,
                    ["TIDAK_TERTULIS"],
                    f"{row_tag} office_counts must be TIDAK_TERTULIS when office_classes is TIDAK_ADA",
                )
            self.assertEqual(
                len(counts),
                len(classes),
                f"{row_tag} office_counts length mismatch with office_classes",
            )
            for cnt in counts:
                self.assertEqual(
                    cnt, cnt.strip(), f"{row_tag} whitespace in office_counts"
                )
                self.assertTrue(
                    cnt == "TIDAK_TERTULIS" or re.fullmatch(r"[1-9]\d*", cnt),
                    f"{row_tag} invalid office_count '{cnt}'",
                )

            # relative and unresolved
            self.assertIn(
                gold_row["relative"],
                ALLOWED_YES_NO,
                f"{row_tag} invalid relative '{gold_row['relative']}'",
            )
            self.assertIn(
                gold_row["unresolved"],
                ALLOWED_YES_NO,
                f"{row_tag} invalid unresolved '{gold_row['unresolved']}'",
            )

            # events
            events = gold_row["events"].split("|")
            for ev in events:
                self.assertEqual(ev, ev.strip(), f"{row_tag} whitespace in events")
                self.assertIn(ev, ALLOWED_EVENTS, f"{row_tag} invalid event '{ev}'")
            if "TIDAK_ADA" in events:
                self.assertEqual(
                    events,
                    ["TIDAK_ADA"],
                    f"{row_tag} TIDAK_ADA cannot be mixed with other events",
                )
            self.assertEqual(
                len(events), len(set(events)), f"{row_tag} duplicate events"
            )

            # Place columns and corpus verification (+/- 5 lines)
            lines = self._get_lines(sheet_row["file"])
            line_start = int(sheet_row["line_start"])
            line_end = int(sheet_row["line_end"])
            win_start = max(0, line_start - 1 - 5)
            win_end = min(len(lines), line_end + 5)
            corpus_norm = normalize_corpus_window("\n".join(lines[win_start:win_end]))

            for col, empty_sentinel in (
                ("seat_places", "TIDAK_TERSURAT"),
                ("region_places", "TIDAK_ADA"),
                ("external_places", "TIDAK_ADA"),
                ("mentioned_places", "TIDAK_ADA"),
            ):
                val = gold_row[col]
                if val == empty_sentinel:
                    continue
                places = val.split("|")
                self.assertEqual(
                    len(places),
                    len(set(places)),
                    f"{row_tag} duplicate places in {col}: {val}",
                )
                for p in places:
                    self.assertEqual(
                        p, p.strip(), f"{row_tag} whitespace around place in {col}"
                    )
                    self.assertNotIn(
                        p,
                        {"TIDAK_TERSURAT", "TIDAK_ADA", ""},
                        f"{row_tag} invalid mixed sentinel/empty in {col}",
                    )
                    p_norm = normalize_place_token(p)
                    self.assertIn(
                        p_norm,
                        corpus_norm,
                        f"{row_tag} {col} place '{p}' not found in {sheet_row['file']} lines {win_start+1}-{win_end}",
                    )


if __name__ == "__main__":
    unittest.main()
