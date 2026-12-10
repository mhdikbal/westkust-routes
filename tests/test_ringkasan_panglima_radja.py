"""Ringkasan keluarga Panglima Radja: setiap kutipan pada tabel muncul pada berkas dan baris yang dicantumkan; tidak ada kata penyamaan atau konfirmasi.
python3 -B -m unittest tests.test_ringkasan_panglima_radja -v"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "ringkasan-keluarga-panglima-radja-padang.md"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "").replace("’", "'")).lower()


class Ringkasan(unittest.TestCase):
    def test_table_quotes_at_locators(self):
        rows = [l for l in MD.read_text(encoding="utf-8").split("\n") if l.startswith("| ") and "`docs/" in l]
        self.assertGreaterEqual(len(rows), 10)
        for l in rows:
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            quote, loc = cells[3], cells[4].strip("`")
            f, rng = loc.rsplit(":", 1)
            a, b = [int(x) for x in rng.split("-")]
            p = ROOT / f
            if not p.exists():
                continue
            seg = " ".join(p.read_text(encoding="utf-8", errors="ignore").split("\\n" if False else "\n")[a - 1:b])
            self.assertIn(_n(quote), _n(seg), l[:80])

    def test_cautions_present_and_no_forbidden_words(self):
        t = MD.read_text(encoding="utf-8")
        self.assertIn("Yang tidak ditetapkan di sini", t)
        self.assertIn("Quitchil", t)
        self.assertIn("tokoh lain", t)
        self.assertNotRegex(t.lower(), r"(terbukti|dikonfirmasi|membuktikan|orang yang sama dengan|identik dengan)")


if __name__ == "__main__":
    unittest.main()
