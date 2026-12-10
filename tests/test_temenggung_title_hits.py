"""Pemetaan gelar tommongon / tumenggung (Temenggung) pada sumber VOC (CD, DR, GM, PB)
dengan kelas wilayah: kutipan terverifikasi pada berkas penuh, kosakata tetap, log pencarian lengkap
(termasuk 0 kemunculan), ringkasan wilayah identik dengan hitungan data, tanpa kata terlarang.
python3 -B -m unittest tests.test_temenggung_title_hits -v"""
import csv
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
HITS_CSV = D / "temenggung_title_hits.csv"
LOG_CSV = D / "temenggung_title_search_log.csv"
SUM_CSV = D / "temenggung_title_region_summary.csv"

HITS_COLS = [
    "id",
    "corpus",
    "file",
    "line_start",
    "line_end",
    "year",
    "spelling_matched",
    "with_raden",
    "holder_name",
    "place_stated",
    "region_class",
    "quote",
    "basis",
    "status",
    "caveat",
]
LOG_COLS = ["corpus", "search_term", "hit_count", "recorded_count"]
SUM_COLS = ["region_class", "count", "with_raden_count", "distinct_corpora"]

CORPORA = {"CD", "DR", "GM", "PB"}
SPELLINGS = {
    "tommongon",
    "tommongong",
    "tamonggon",
    "tamongon",
    "tumenggung",
    "temenggung",
    "tamanggong",
}
SEARCH_TERMS = [
    "tommongon",
    "tommongong",
    "tamonggon",
    "tamongon",
    "tumenggung",
    "temenggung",
    "tamanggong",
    "raden/radeen+temenggung",
]
REGIONS = [
    "SUMATRA_BARAT",
    "JAWA",
    "MALUKU",
    "NUSA_TENGGARA",
    "SULAWESI",
    "LAIN",
    "TIDAK_JELAS",
]
REGION_SET = set(REGIONS)
STATUSES = {"PERNYATAAN_SUMBER_VOC", "CATATAN_EDITOR"}
CAVEAT_EXACT = "Pernyataan satu sumber VOC; ejaan gelar dicatat apa adanya; tidak ada penggabungan tokoh dengan Raddeen Tamonggon 1781."


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


class TemenggungTitleHits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(HITS_CSV, encoding="utf-8", newline="") as fh:
            cls.hits = list(csv.DictReader(fh))
        with open(LOG_CSV, encoding="utf-8", newline="") as fh:
            cls.log = list(csv.DictReader(fh))
        with open(SUM_CSV, encoding="utf-8", newline="") as fh:
            cls.summary = list(csv.DictReader(fh))

    def test_hits_columns_ids_vocab_and_caveat(self):
        self.assertGreaterEqual(len(self.hits), 50)
        self.assertEqual(list(self.hits[0]), HITS_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(HITS_COLS).lower())
        ids = [r["id"] for r in self.hits]
        self.assertEqual(ids, [f"TM{i:03d}" for i in range(1, len(self.hits) + 1)])
        for r in self.hits:
            self.assertIn(r["corpus"], CORPORA, r["id"])
            self.assertIn(r["spelling_matched"], SPELLINGS, r["id"])
            self.assertIn(r["with_raden"], {"YA", "TIDAK"}, r["id"])
            self.assertIn(r["region_class"], REGION_SET, r["id"])
            self.assertIn(r["status"], STATUSES, r["id"])
            self.assertTrue(r["holder_name"].strip(), r["id"])
            self.assertTrue(r["place_stated"].strip(), r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertTrue(r["basis"].strip(), r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])
            # Ejaan yang dicocokkan harus muncul pada kutipan (abaikan spasi/tanda hubung)
            self.assertIn(r["spelling_matched"], re.sub(r"[\s\-]+", "", _norm(r["quote"]).lower()), r["id"])

    def test_quotes_verified_on_full_files(self):
        cache = {}
        checked = 0
        for r in self.hits:
            p = ROOT / r["file"]
            if not p.exists():
                continue
            checked += 1
            if r["file"] not in cache:
                cache[r["file"]] = p.read_text(encoding="utf-8", errors="ignore").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            lines = cache[r["file"]]
            self.assertTrue(1 <= a <= b <= len(lines), (r["id"], r["file"], a, b))
            seg = _norm(" ".join(lines[a - 1:b]))
            self.assertIn(_norm(r["quote"]), seg, f"kutipan tidak cocok: {r['id']} pada {r['file']}:{a}-{b}")
        if checked == 0:
            self.skipTest("berkas sumber VOC tidak tersedia di lokal")

    def test_search_log_complete(self):
        self.assertEqual(list(self.log[0]), LOG_COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(LOG_COLS).lower())
        self.assertEqual(len(self.log), len(CORPORA) * len(SEARCH_TERMS))
        pairs = {(r["corpus"], r["search_term"]) for r in self.log}
        expected = {(c, t) for c in CORPORA for t in SEARCH_TERMS}
        self.assertEqual(pairs, expected)
        for r in self.log:
            hc = int(r["hit_count"])
            rc = int(r["recorded_count"])
            self.assertGreaterEqual(hc, 0, (r["corpus"], r["search_term"]))
            self.assertGreaterEqual(rc, 0, (r["corpus"], r["search_term"]))

    def test_region_summary_matches_hits_exactly(self):
        self.assertEqual(list(self.summary[0]), SUM_COLS)
        self.assertEqual([r["region_class"] for r in self.summary], REGIONS)
        cnt = Counter(r["region_class"] for r in self.hits)
        rad = Counter(r["region_class"] for r in self.hits if r["with_raden"] == "YA")
        corps = defaultdict(set)
        for r in self.hits:
            corps[r["region_class"]].add(r["corpus"])
        for row in self.summary:
            rc = row["region_class"]
            self.assertEqual(int(row["count"]), cnt[rc], rc)
            self.assertEqual(int(row["with_raden_count"]), rad[rc], rc)
            expected_corps = ";".join(sorted(corps[rc]))
            self.assertEqual(row["distinct_corpora"], expected_corps, rc)

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama|identik)", re.I)
        for name, rows in [("hits", self.hits), ("log", self.log), ("summary", self.summary)]:
            for r in rows:
                blob = " ".join(r.values())
                self.assertIsNone(forb.search(blob), f"kata terlarang pada {name}: {blob}")


if __name__ == "__main__":
    unittest.main()
