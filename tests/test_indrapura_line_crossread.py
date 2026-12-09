"""Pembacaan silang garis raja Indrapura (surat DR1673) dengan sumber lain: kutipan ada di baris/klaim, relasi dari kosakata tetap,
ketidakindependenan sumber dinyatakan, hasil negatif tidak dibaca sebagai bukti ketiadaan, tidak ada klaim identitas.
python3 -B -m unittest tests.test_indrapura_line_crossread -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "research" / "adat_tree"
COLS = ["id", "topic", "letter_line_start", "letter_line_end", "letter_quote", "other_source", "other_kind", "other_file_or_claim",
        "other_line_start", "other_line_end", "other_quote", "relation", "independence", "note"]
REL = {"SESUAI", "BERBEDA", "TIDAK_ADA_PADANAN", "KONTEKS_TAMBAHAN"}
KIND = {"SEKUNDER_LITERATUR", "REISBERICHT_SEZAMAN", "SEKUNDER_KLAIM_TERCATAT", "PENCARIAN"}


def _n(s):
    return re.sub(r"\s+", "", s.replace("­", "").replace("- ", "")).lower()


class IndrapuraCrossread(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(D / "indrapura_line_crossread.csv", encoding="utf-8", newline="") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.claims = {c["claim_id"]: c for c in json.loads((D / "secondary_claims.json").read_text(encoding="utf-8"))["claims"]}

    def test_shape_and_vocab(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        for r in self.rows:
            self.assertIn(r["relation"], REL, r["id"])
            self.assertIn(r["other_kind"], KIND, r["id"])
            self.assertTrue(r["independence"].strip() and r["note"].strip(), r["id"])
            for bad in ("skor", "score", "weight", "bobot", "peringkat"):
                self.assertNotIn(bad, " ".join(COLS))

    def test_letter_quotes_and_other_quotes_at_locator(self):
        letter = ROOT / "docs/DR/DR1673.md"
        if not letter.exists():
            self.skipTest("korpus tidak ada")
        L = letter.read_text(encoding="utf-8").split("\n")
        for r in self.rows:
            seg = " ".join(L[int(r["letter_line_start"]) - 1:int(r["letter_line_end"])])
            self.assertIn(_n(r["letter_quote"]), _n(seg), r["id"])
            if r["other_kind"] in ("SEKUNDER_LITERATUR", "REISBERICHT_SEZAMAN"):
                f = ROOT / r["other_file_or_claim"]
                if not f.exists():
                    continue
                O = f.read_text(encoding="utf-8").split("\n")
                seg2 = " ".join(O[int(r["other_line_start"]) - 1:int(r["other_line_end"])])
                self.assertIn(_n(r["other_quote"]), _n(seg2), r["id"])
            elif r["other_kind"] == "SEKUNDER_KLAIM_TERCATAT":
                self.assertIn(r["other_file_or_claim"], self.claims, r["id"])
                self.assertEqual(r["other_quote"], self.claims[r["other_file_or_claim"]]["quote"], r["id"])

    def test_dependence_and_negative_results_labeled(self):
        for r in self.rows:
            if r["other_kind"] == "SEKUNDER_KLAIM_TERCATAT":
                self.assertIn("Tidak diverifikasi independen", r["independence"], r["id"])
            if r["other_kind"] == "SEKUNDER_LITERATUR" and "De Leeuw" in r["other_source"]:
                self.assertIn("Tidak independen dari DR", r["independence"], r["id"])
            if r["relation"] == "TIDAK_ADA_PADANAN" and r["other_kind"] == "PENCARIAN":
                self.assertIn("bukan bukti", r["independence"].lower() + r["note"].lower(), r["id"])
                self.assertEqual(r["other_quote"], "")

    def test_known_findings_present_and_no_identity_claims(self):
        by = {r["id"]: r for r in self.rows}
        self.assertEqual(by["CR03"]["relation"], "BERBEDA")            # Sillida/'Pago' vs Batangkapas
        self.assertEqual(by["CR06"]["relation"], "SESUAI")             # Boedjongh/Bujang
        self.assertEqual(by["CR07"]["relation"], "BERBEDA")            # Mamoelia di Batangcapas vs Wells
        self.assertEqual(by["CR12"]["relation"], "TIDAK_ADA_PADANAN")  # Sacomback, Zeychie Zalam
        self.assertIn("Songy Pagoe", by["CR04"]["other_quote"] + by["CR04"]["note"])
        for r in self.rows:
            self.assertNotRegex((r["note"] + r["independence"]).lower(), r"(adalah orang yang sama|identik dengan)", r["id"])
        self.assertIn("tidak ditautkan", by["CR11"]["note"])             # Sinaro Bengkulu 1765 bukan Sillida


if __name__ == "__main__":
    unittest.main()
