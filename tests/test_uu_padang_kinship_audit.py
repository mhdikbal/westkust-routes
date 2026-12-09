"""Audit atas ekstraksi kekerabatan UU Adat Lembaga (Neon, Tugas 13): masalah arah, tebakan urutan kalimat, daftar anak digabung.
python3 -B -m unittest tests.test_uu_padang_kinship_audit -v"""
import csv
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "data" / "research" / "adat_tree"


class KinshipAudit(unittest.TestCase):
    def test_audit_refers_to_existing_statements(self):
        ids = {r["id"] for r in csv.DictReader(open(D / "uu_padang_kinship_statements.csv", encoding="utf-8"))}
        A = list(csv.DictReader(open(D / "uu_padang_kinship_audit.csv", encoding="utf-8")))
        self.assertGreaterEqual(len(A), 5)
        for r in A:
            self.assertIn(r["statement_id"], ids)
            self.assertIn(r["issue"], {"PARSE_INFERRED", "ARAH_TIDAK_TERCATAT", "DAFTAR_ANAK_DIGABUNG", "ARAH_LINGKUP_SUBJEK_AMBIGU", "ARAH_PEMBACAAN_LEMAH"})
            self.assertTrue(r["explanation"] and r["handling"])
        self.assertIn("PK010", {r["statement_id"] for r in A})

    def test_direction_review_flags(self):
        A = {(r["statement_id"], r["issue"]) for r in csv.DictReader(open(D / "uu_padang_kinship_audit.csv", encoding="utf-8"))}
        self.assertIn(("PK050", "ARAH_LINGKUP_SUBJEK_AMBIGU"), A)
        self.assertIn(("PK062", "ARAH_PEMBACAAN_LEMAH"), A)

    def test_every_directional_term_flagged(self):
        S = list(csv.DictReader(open(D / "uu_padang_kinship_statements.csv", encoding="utf-8")))
        flagged = {r["statement_id"] for r in csv.DictReader(open(D / "uu_padang_kinship_audit.csv", encoding="utf-8"))}
        for r in S:
            if r["term_class"] == "lainnya" and r["term_as_written"].lower().split()[0] in ("ayah", "bapak", "anduang", "sampu", "saudara"):
                self.assertIn(r["id"], flagged, r["id"])


if __name__ == "__main__":
    unittest.main()
