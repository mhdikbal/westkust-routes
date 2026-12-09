"""Varian ejaan Panglima Tsiaya/Taya/Tsjaja Radja (kandidat pembacaan 'Caya/Kaya', belum diputuskan) dan daftar penanda tangan Padang
(Dato Bandhara dan Maharadja besaar sebagai dua penanda tangan terpisah).
python3 -B -m unittest tests.test_panglima_tsiaya_and_padang_lists -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "")).lower()


def _rows(name):
    with open(D / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class TsiayaAndPadang(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.V = _rows("panglima_tsiaya_radja_variants.csv")
        cls.P = _rows("padang_signatory_lists.csv")
        cls.vb = {r["id"]: r for r in cls.V}
        cls.pb = {r["id"]: r for r in cls.P}

    def test_variants_shape_and_quotes(self):
        self.assertEqual(list(self.V[0]), ["id", "variant_spelling", "file", "line_start", "line_end", "quote", "role_stated", "year_context", "note", "status", "caveat"])
        for r in self.V:
            self.assertEqual(r["status"], "KANDIDAT_PEMBACAAN_BELUM_DIPUTUSKAN", r["id"])
            self.assertIn("bukan bukti", r["caveat"].lower(), r["id"])
            p = ROOT / r["file"]
            if not p.exists():
                continue
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])

    def test_four_spellings_one_office_and_orthography_pair(self):
        spellings = {r["variant_spelling"] for r in self.V}
        self.assertTrue({"Tsiaya", "'t Siaya", "Taya", "Tsjaja", "ORTOGRAFI"} <= spellings)
        self.assertIn("Tsjinko", self.vb["PV07"]["quote"])                                # satu pulau, dua ejaan
        self.assertIn("Cinco", self.vb["PV08"]["quote"])
        self.assertIn("payung putih", self.vb["PV02"]["role_stated"])
        self.assertIn("gemachtigde Jan Depertuan", self.vb["PV05"]["role_stated"])
        self.assertIn("Bintara Radja", self.vb["PV04"]["quote"])
        self.assertIn("paling dekat dengan bunyi", self.vb["PV06"]["note"])
        for r in self.V:
            self.assertNotRegex((r["note"] + r["role_stated"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama)", r["id"])

    def test_padang_lists(self):
        self.assertEqual([r["id"] for r in self.P], ["PS01", "PS02", "PS03"])
        for r in self.P:
            names = [x.strip() for x in r["names"].split(";")]
            self.assertEqual(int(r["n_names"]), len(names), r["id"])
        self.assertEqual(int(self.pb["PS01"]["n_names"]), 19)
        names = [x.strip() for x in self.pb["PS01"]["names"].split(";")]
        self.assertIn("Dato Bandhara Padang", names)
        self.assertIn("Maharadja besaar", names)                                           # dua penanda tangan terpisah
        self.assertIn("dua jabatan", self.pb["PS01"]["note"])
        p = ROOT / self.pb["PS01"]["file"]
        if p.exists():
            L = p.read_text(encoding="utf-8").split("\n")
            seg = _n(" ".join(L[int(self.pb["PS01"]["line_start"]) - 1:int(self.pb["PS01"]["line_end"]) + 6]))
            for nm in names:
                self.assertIn(_n(nm.replace("de wackiel ", "")), seg, nm)

    def test_uu_ug04_corrected_to_two_offices(self):
        uu = {r["id"]: r for r in _rows("uu_adat_lembaga_padang_symptoms.csv")}
        n = uu["UG04"]["note"]
        self.assertIn("dua jabatan", n)
        self.assertIn("Maharadja besaar", n)
        self.assertIn("dikoreksi 2026-12-09", n)
        self.assertEqual(uu["UG04"]["cross_result"], "SEJALAN")


if __name__ == "__main__":
    unittest.main()
