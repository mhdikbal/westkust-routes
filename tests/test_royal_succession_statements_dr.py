"""Peristiwa pergantian raja dengan istilah kekerabatan dari Dagh-Register (DR) 1650-1681
(Bagian 11 metode): kutipan terverifikasi pada docs/DR/<volume>.md, log pencarian mencakup
semua 18 volume x 12 istilah tetap termasuk 0 kemunculan, tanpa kata terlarang.
python3 -B -m unittest tests.test_royal_succession_statements_dr -v"""
import csv
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
CSV = D / "royal_succession_statements_dr.csv"
LOG = D / "royal_succession_search_log_dr.csv"
DR_DIR = ROOT / "docs" / "DR"

VOLUMES = [
    "DR1656-57",
    "DR166",
    "DR1663",
    "DR1664",
    "DR1665",
    "DR1666-1667",
    "DR1668-1669",
    "DR1670-1671",
    "DR1672",
    "DR1673",
    "DR1674",
    "DR1675",
    "DR1676",
    "DR1677",
    "DR1678",
    "DR1679",
    "DR1680",
    "DR1681",
]

SEARCH_TERMS = [
    "zoon",
    "soon",
    "dochter",
    "kind",
    "kinderen",
    "erfgenaam",
    "broeder",
    "broer",
    "zuster",
    "neef",
    "nicht",
    "oom",
]

COLS = [
    "id",
    "volume",
    "file",
    "line_start",
    "line_end",
    "year",
    "polity",
    "person_predecessor",
    "person_successor",
    "kin_term_source",
    "route_class",
    "claim_status",
    "quote",
    "status",
    "caveat",
]
LOG_COLS = ["volume", "search_term", "hit_count", "recorded_count"]
ROUTE_CLASSES = {"ANAK", "SAUDARA", "KEMENAKAN"}
CLAIM_STATUSES = {"DINYATAKAN", "KLAIM_DIBANTAH"}
CAVEAT_EXACT = "Pernyataan sumber VOC; istilah Eropa; bukan bukti aturan adat."


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00ad", "")).strip()


def _norm_ocr(s):
    t = re.sub(r"[-\u00ad]\s+", "", (s or "")).replace("\u00ad", "")
    return re.sub(r"\s+", " ", t).strip()


class RoyalSuccessionStatementsDrTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CSV, encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        with open(LOG, encoding="utf-8", newline="") as fh:
            cls.log_rows = list(csv.DictReader(fh))

    def test_columns_ids_vocab_year_and_status(self):
        self.assertGreater(len(self.rows), 0)
        self.assertEqual(list(self.rows[0]), COLS)
        for bad in ("skor", "score", "weight", "bobot", "peringkat"):
            self.assertNotIn(bad, " ".join(COLS).lower())
        expected_ids = [f"RD{i:03d}" for i in range(1, len(self.rows) + 1)]
        self.assertEqual([r["id"] for r in self.rows], expected_ids)
        for r in self.rows:
            self.assertIn(r["volume"], VOLUMES, r["id"])
            self.assertEqual(r["file"], f"docs/DR/{r['volume']}.md", r["id"])
            yr = int(r["year"])
            self.assertTrue(1650 <= yr <= 1681, (r["id"], yr))
            self.assertTrue(r["polity"].strip(), r["id"])
            self.assertTrue(r["person_predecessor"].strip(), r["id"])
            self.assertTrue(r["person_successor"].strip(), r["id"])
            self.assertTrue(r["kin_term_source"].strip(), r["id"])
            self.assertIn(r["route_class"], ROUTE_CLASSES, r["id"])
            self.assertIn(r["claim_status"], CLAIM_STATUSES, r["id"])
            self.assertTrue(r["quote"].strip(), r["id"])
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertEqual(r["caveat"], CAVEAT_EXACT, r["id"])

    def test_quotes_verified_in_dr_files(self):
        cache = {}
        for vol in VOLUMES:
            p = DR_DIR / f"{vol}.md"
            if p.exists():
                cache[vol] = p.read_text(encoding="utf-8").split("\n")
        if not cache:
            self.skipTest("berkas docs/DR/*.md tidak tersedia")
        for r in self.rows:
            vol = r["volume"]
            if vol not in cache:
                continue
            lines = cache[vol]
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertTrue(1 <= a <= b <= len(lines), (r["id"], vol, a, b, len(lines)))
            raw = " ".join(lines[a - 1:b])
            if _norm(r["quote"]) in _norm(raw):
                continue
            if _norm_ocr(r["quote"]) in _norm_ocr(raw):
                continue
            self.fail(f"kutipan tidak cocok: {r['id']} ({vol} L{a}-{b})")

    def test_search_log_covers_all_volumes_and_terms(self):
        self.assertEqual(list(self.log_rows[0]), LOG_COLS)
        expected_pairs = {(v, t) for v in VOLUMES for t in SEARCH_TERMS}
        actual_pairs = [(r["volume"], r["search_term"]) for r in self.log_rows]
        self.assertEqual(len(actual_pairs), len(set(actual_pairs)), "duplikat pada log pencarian")
        self.assertEqual(set(actual_pairs), expected_pairs)
        vol_stmt_counts = Counter(r["volume"] for r in self.rows)
        vol_log_rec = Counter()
        for r in self.log_rows:
            h = int(r["hit_count"])
            rec = int(r["recorded_count"])
            self.assertGreaterEqual(h, 0, r)
            self.assertGreaterEqual(rec, 0, r)
            if h == 0:
                self.assertEqual(rec, 0, f"recorded_count harus 0 bila hit_count 0: {r}")
            vol_log_rec[r["volume"]] += rec
        for v in VOLUMES:
            self.assertEqual(vol_log_rec[v], vol_stmt_counts[v], f"jumlah recorded_count log != CSV untuk {v}")

    def test_no_forbidden_words(self):
        forb = re.compile(r"(terbukti|dikonfirmasi|membuktikan)", re.I)
        for r in self.rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada {r['id']}: {blob}")
        for r in self.log_rows:
            blob = " ".join(r.values())
            self.assertIsNone(forb.search(blob), f"kata terlarang pada log: {blob}")


if __name__ == "__main__":
    unittest.main()
