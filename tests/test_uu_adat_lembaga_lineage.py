"""Silsilah garis raja Padang pada UU Adat Lembaga (salinan Solok 1856) sebagai gejala: kutipan pada baris, uji silang berkosakata tetap,
istilah kerabat tidak dijadikan sisi kerabat di benih, kemiripan nama/angka bukan konfirmasi.
python3 -B -m unittest tests.test_uu_adat_lembaga_lineage -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
SRC = ROOT / "docs" / "UndangAdatLembagaMinang.md"
COLS = ["id", "symptom_type", "folio", "line_start", "line_end", "quote", "claim", "status", "cross_evidence", "cross_quote", "cross_result", "note", "caveat"]
RES = {"PERLU_UJI", "BERBEDA", "SEJALAN", "TIDAK_ADA_PADANAN"}


def _n(s):
    return re.sub(r"\s+", "", s.replace("- ", "")).lower()


class UULineage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "uu_adat_lembaga_lineage_symptoms.csv", encoding="utf-8", newline="") as fh:
            cls.R = list(csv.DictReader(fh))
        cls.by = {r["id"]: r for r in cls.R}

    def test_shape_status_vocab(self):
        self.assertEqual(list(self.R[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.R}), len(self.R))
        for r in self.R:
            self.assertEqual(r["status"], "GEJALA_BELUM_TERKONFIRMASI", r["id"])
            self.assertIn(r["cross_result"], RES, r["id"])
            self.assertIn("BUKAN bukti", r["caveat"], r["id"])
            self.assertTrue(206 <= int(r["line_start"]) <= 5058, r["id"])

    def test_quotes_and_cross_quotes(self):
        if not SRC.exists():
            self.skipTest("sumber tidak ada")
        L = SRC.read_text(encoding="utf-8").split("\n")
        for r in self.R:
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(_n(r["quote"]), _n(" ".join(L[a - 1:b])), r["id"])
            if r["cross_evidence"]:
                f, lines = r["cross_evidence"].rsplit(":", 1)
                p = ROOT / f
                if not p.exists():
                    continue
                x, y = [int(v) for v in lines.split("-")]
                O = p.read_text(encoding="utf-8").split("\n")
                self.assertIn(_n(r["cross_quote"]), _n(" ".join(O[x - 1:y])), r["id"])

    def test_key_findings(self):
        self.assertEqual(self.by["LS04"]["cross_result"], "SEJALAN")        # Bandaharo di Padang: jabatan ada pada CD
        self.assertEqual(self.by["LS05"]["cross_result"], "SEJALAN")        # penghulu dua belas ~ 12 raedtsheeren
        self.assertEqual(self.by["LS02"]["cross_result"], "TIDAK_ADA_PADANAN")
        self.assertIn("kemiripan gelar bukan bukti", self.by["LS03"]["note"])
        self.assertIn("independensi kedua naskah belum diketahui", self.by["LS09"]["note"])   # tambo dan UU: nama sama, asal bersama belum diketahui
        self.assertIn("tidak menjadi bukti penghulu yang sama", self.by["LS05"]["note"])

    def test_no_kin_edges_in_seed_and_no_confirmation(self):
        seed = json.loads((D / "adat_tree_seed.json").read_text(encoding="utf-8"))
        text = json.dumps(seed, ensure_ascii=False)
        for name in ("Ampang Limo", "Tuanku nan Suluah", "Sutan Lenggang Alam", "Sigindo Aceh"):
            self.assertNotIn(name, text, name)                                 # gejala tidak masuk benih
        for r in self.R:
            self.assertNotRegex((r["note"] + r["claim"]).lower(), r"(terbukti|dikonfirmasi|membuktikan|adalah orang yang sama)", r["id"])


if __name__ == "__main__":
    unittest.main()
