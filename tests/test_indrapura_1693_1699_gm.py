"""Ekstraksi pernyataan Indrapura 1693-1699 dari GM5 dan GM6 (berkas penuh, bukan indeks):
kolom tetap, kosakata kind & status, kutipan persis pada lokator (abaikan spasi ganda & soft-hyphen),
caveat wajib, log pencarian mencakup seluruh 38 kata pencari pada kedua berkas, tanpa kata terlarang.
python3 -B -m unittest tests.test_indrapura_1693_1699_gm -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
DATA_CSV = D / "indrapura_1693_1699_gm.csv"
LOG_CSV = D / "indrapura_1693_1699_gm_log.csv"

GM5 = "docs/GM/GeneraleMissiven_5.md"
GM6 = "docs/GM/GeneraleMissiven_6.md"
VALID_FILES = {GM5, GM6}

DATA_COLS = [
    "id",
    "file",
    "line_start",
    "line_end",
    "year",
    "letter_date",
    "actors",
    "kind",
    "quote",
    "reading",
    "status",
    "caveat",
]
LOG_COLS = ["file", "line_range", "search_term", "hit_count", "recorded_count"]

KINDS = {
    "PERISTIWA",
    "KERABAT_SUMBER",
    "TOKOH_PEREMPUAN",
    "PELARIAN",
    "PERALIHAN_TAKHTA",
    "CATATAN_EDITOR",
}
STATUSES = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
VALID_YEARS = {"1693", "1694", "1695", "1696", "1697", "1698", "1699", "TIDAK_JELAS"}
CAVEAT_EXACT = "Pernyataan satu surat GM; nama dan hubungan seperti ditulis sumber; tidak ada penggabungan tokoh."

SEARCH_TERMS = [
    "indrapura",
    "indrapoura",
    "indrapoer",
    "majutte",
    "mandjut",
    "manjuta",
    "silebar",
    "sillebar",
    "ayerhadja",
    "air hadji",
    "parampo",
    "perampu",
    "passysier",
    "mangsor",
    "mangsjor",
    "mansur",
    "mametchia",
    "mamet sjah",
    "radja adil",
    "panglima radja",
    "keyserinne",
    "vorstin",
    "zoon",
    "soon",
    "dochter",
    "broeder",
    "zuster",
    "suster",
    "sustera",
    "neef",
    "nicht",
    "nigt",
    "oom",
    "moeder",
    "vermaegt",
    "bloedvrunden",
    "getrouwt",
    "schoonsoon",
]


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


class Indrapura16931699GM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(DATA_CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(LOG_CSV, encoding="utf-8", newline="") as fh:
            cls.log = list(csv.DictReader(fh))

    def test_data_columns_ids_vocab_and_caveat(self):
        self.assertGreaterEqual(len(self.rows), 20)
        self.assertEqual(list(self.rows[0]), DATA_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(DATA_COLS).lower())
        ids = [r["id"] for r in self.rows]
        self.assertEqual(ids, [f"IG{i:03d}" for i in range(1, len(self.rows) + 1)])
        files_seen = set()
        for r in self.rows:
            self.assertIn(r["file"], VALID_FILES, r["id"])
            files_seen.add(r["file"])
            self.assertIn(r["year"], VALID_YEARS, r["id"])
            self.assertTrue(r["letter_date"].strip(), r["id"])
            self.assertTrue(r["actors"].strip(), r["id"])
            self.assertIn(r["kind"], KINDS, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertTrue(r["reading"].strip(), r["id"])
            self.assertIn(r["status"], STATUSES, r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])
        self.assertEqual(files_seen, VALID_FILES, "harus mencakup baris dari GM5 dan GM6")

    def test_quotes_verified_at_locator_in_range(self):
        cache = {}
        for f in VALID_FILES:
            p = ROOT / f
            if p.exists():
                cache[f] = p.read_text(encoding="utf-8").split("\n")
        if not cache:
            self.skipTest("berkas GM5 dan GM6 tidak tersedia")
        for r in self.rows:
            a, b = int(r["line_start"]), int(r["line_end"])
            if r["file"] == GM5:
                self.assertTrue(25983 <= a <= b <= 39490, (r["id"], a, b))
            else:
                self.assertTrue(350 <= a <= b <= 4518, (r["id"], a, b))
            if r["file"] not in cache:
                continue
            seg = _norm(" ".join(cache[r["file"]][a - 1:b]))
            self.assertIn(_norm(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} pada {r['file']}:{a}-{b}")

    def test_search_log_covers_all_terms_for_both_files(self):
        self.assertEqual(list(self.log[0]), LOG_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(LOG_COLS).lower())
        self.assertEqual(len(self.log), len(SEARCH_TERMS) * 2)
        pairs = {(r["file"], r["search_term"]) for r in self.log}
        expected = {(f, t) for f in VALID_FILES for t in SEARCH_TERMS}
        self.assertEqual(pairs, expected)
        for r in self.log:
            self.assertRegex(r["line_range"], r"^\d+-\d+$", (r["file"], r["search_term"]))
            hc = int(r["hit_count"])
            rc = int(r["recorded_count"])
            self.assertGreaterEqual(hc, 0, (r["file"], r["search_term"]))
            self.assertGreaterEqual(rc, 0, (r["file"], r["search_term"]))

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama|identik)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")
        for r in self.log:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada log: {blob}")


if __name__ == "__main__":
    unittest.main()
