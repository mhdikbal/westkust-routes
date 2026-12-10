"""Batas bawah capaian office_place.py terhadap anotasi emas independen (Tugas 40). Ini 'ratchet': angka hanya boleh naik. Target rencana (kelas >= 95%, SEAT >= 90%)
BELUM tercapai; test ini mencegah kemunduran dan menjaga hal yang paling berbahaya (mengisi kedudukan yang tidak tersurat) tetap nyaris nol.
python3 -B -m unittest tests.test_office_place_vs_gold -v"""
import sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import eval_office_place as E  # noqa: E402


class VsGold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = E.compare(*E.load())

    def frac(self, key, sel=lambda r: True):
        xs = [r for r in self.rows if sel(r) and r[key] is not None]
        return sum(1 for r in xs if r[key][0]) / len(xs)

    def test_gold_is_complete(self):
        self.assertEqual(len(self.rows), 198)

    def test_floors(self):
        un = lambda r: r["kind"] == "TANPA_NAMA"
        self.assertGreaterEqual(self.frac("classes"), 0.89)
        self.assertGreaterEqual(self.frac("classes", un), 0.90)
        self.assertGreaterEqual(self.frac("counts"), 0.95)
        self.assertGreaterEqual(self.frac("relative"), 0.94)
        self.assertGreaterEqual(self.frac("events"), 0.88)
        self.assertGreaterEqual(self.frac("seat"), 0.78)
        self.assertGreaterEqual(self.frac("seat", un), 0.80)
        self.assertGreaterEqual(self.frac("region"), 0.97)
        self.assertEqual(self.frac("external"), 1.0)

    def test_does_not_invent_seats_that_the_text_does_not_state(self):
        self.assertLessEqual(sum(1 for r in self.rows if r["invented"]), 5)
        self.assertLessEqual(sum(1 for r in self.rows if r["invented"] and r["kind"] == "TANPA_NAMA"), 2)


if __name__ == "__main__":
    unittest.main()
