"""Naskah Undang-Undang Adat Lembaga (salinan Solok 1856; transliterasi Riza 2023) sebagai himpunan gejala: kodikologi dan gejala Padang,
kutipan pada baris, uji silang berkosakata tetap, kecocokan nama/angka tidak dibaca sebagai konfirmasi.
python3 -B -m unittest tests.test_uu_adat_lembaga_register -v"""
import csv
import datetime
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
SRC = ROOT / "docs" / "UndangAdatLembagaMinang.md"
RES = {"PERLU_UJI", "BERBEDA", "SEJALAN", "TIDAK_ADA_PADANAN"}


def _n(s):
    return re.sub(r"\s+", "", s.replace("- ", "")).lower()


class UURegister(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "uu_adat_lembaga_codicology.csv", encoding="utf-8", newline="") as fh:
            cls.K = list(csv.DictReader(fh))
        with open(D / "uu_adat_lembaga_padang_symptoms.csv", encoding="utf-8", newline="") as fh:
            cls.S = list(csv.DictReader(fh))
        cls.kb = {r["id"]: r for r in cls.K}
        cls.sb = {r["id"]: r for r in cls.S}

    def test_shapes_and_status(self):
        self.assertEqual(list(self.K[0]), ["id", "layer", "fact_type", "folio", "line_start", "line_end", "quote", "note"])
        self.assertEqual(list(self.S[0]), ["id", "symptom_type", "folio", "line_start", "line_end", "quote", "claim", "status", "cross_evidence", "cross_quote", "cross_result", "note", "caveat"])
        for r in self.S:
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertIn(r["cross_result"], RES, r["id"])
            self.assertIn("BUKAN bukti", r["caveat"], r["id"])
            self.assertTrue(206 <= int(r["line_start"]) <= 5058, r["id"])               # hanya lapisan transliterasi, bukan pengantar editor
        for r in self.K:
            self.assertIn(r["layer"], {"PENGANTAR_EDITOR", "NASKAH"}, r["id"])

    def test_quotes_at_locator(self):
        if not SRC.exists():
            self.skipTest("sumber tidak ada")
        L = SRC.read_text(encoding="utf-8").split("\n")
        for r in self.K + self.S:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])
        for r in self.S:
            if r["cross_evidence"]:
                f, lines = r["cross_evidence"].rsplit(":", 1)
                p = ROOT / f
                if not p.exists():
                    continue
                a, b = [int(x) for x in lines.split("-")]
                O = p.read_text(encoding="utf-8").split("\n")
                self.assertIn(_n(r["cross_quote"]), _n(" ".join(O[a - 1:b])), r["id"])

    def test_colophon_weekday_and_layer(self):
        k = self.kb["UK04"]
        self.assertEqual(k["layer"], "NASKAH")
        self.assertEqual(k["fact_type"], "KOLOFON")
        self.assertEqual(datetime.date(1856, 7, 6).strftime("%A"), "Sunday")            # kolofon: hari Ahad
        self.assertIn("tarikh SALINAN, bukan tarikh teks asal", k["note"])
        self.assertIn("Or. 12.182", self.kb["UK01"]["quote"])

    def test_name_and_number_matches_are_not_confirmation(self):
        self.assertEqual(self.sb["UG09"]["cross_result"], "BERBEDA")                    # Melchior Hurt tercatat 1678, bukan sesudah 1667
        self.assertIn("sebelas tahun", self.sb["UG09"]["note"])
        self.assertIn("Sejalan hanya bila", self.sb["UG02"]["note"])
        self.assertIn("kemiripan nama bukan bukti", self.sb["UG01"]["note"])
        self.assertIn("bukan bukti", self.sb["UG08"]["note"])
        self.assertEqual(self.sb["UG05"]["cross_result"], "TIDAK_ADA_PADANAN")
        self.assertIn("bukan bukti keliru", self.sb["UG05"]["note"])
        for r in self.S:
            self.assertNotRegex(r["note"].lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama)", r["id"])

    def test_pits_row_matches_dr_office_title(self):
        r = self.sb["UG07"]
        self.assertEqual(r["cross_result"], "SEJALAN")
        self.assertIn("opperhooft", r["note"])                                           # DR menyebut opperhooft, naskah komondor


if __name__ == "__main__":
    unittest.main()
