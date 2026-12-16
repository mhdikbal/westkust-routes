"""Ejaan OCR tempat yang jelas dari pernyataan jabatan 1700-1790 harus tertangkap oleh PLACE_DEFS; tempat tanpa simpul (Chincol, Natal, Natter, dan lain-lain)
TIDAK ditambahkan di sini (butuh keputusan peneliti). python3 -B -m unittest tests.test_place_gazetteer_variants -v"""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import office_place as O  # noqa: E402

CASES = {
    "PLACE:SILLIDA": ["Zillida", "Zilida", "Sillida", "Selida", "Salida"],
    "PLACE:INDRAPURA": ["fndrapura", "ïndrapura", "Indrapoura", "Indrapoera", "Indrapura"],
    "PLACE:BAYANG": ["Bqjang", "Bayang", "Bajang"],
    "PLACE:PADANG": ["Padatig", "Padaug", "Padangh", "Padang"],
    "PLACE:BATANGCAPAS": ["Batang Kapas", "Batangcapas", "Batan Capas", "Battang Cappas"],
    "PLACE:MENJUTA": ["Mandjuta", "Manjuta", "Menjuta", "Majulte", "Majulle"],
    # kelompok A usulan simpul (ejaan jelas dari simpul yang sudah ada; diterapkan 2026-12-10 atas arahan peneliti "lakukan itu")
    "PLACE:MINANGKABAU": ["Menangkabau", "Manangcaboe", "Maningcabou", "Minangcaboe", "Manincabou", "Minangkabau"],
    "PLACE:ULAKAN": ["Ulaka", "Oulacca", "Oulaccan", "Oulacka", "Ulakan"],
    "PLACE:PAUH": ["Paeuw", "Pauw", "Pauh", "Paoeh"],
    # keputusan peneliti 13 Des 2026: Saruaso dan Sungai Tarap ramai disebut, masuk sebagai simpul tempat (pedalaman Minangkabau)
    "PLACE:SURUASO": ["Suruaso", "Suruasso", "Saruaso", "Soeroeaso"],
    "PLACE:SUNGAI_TARAP": ["Sungai Tarap", "Songy Tarap", "Sungai Tarab", "Soungy Trap"],
    # keputusan peneliti 16 Des 2026: Segoentor = Siguntur (Pesisir Selatan) & Lubuk Alung = Loubou-Alang; Sieronkam = Sirukam (Kubuang Tigo Baleh)
    "PLACE:SIGUNTUR": ["Segoentor", "Sigountor", "Sigoentor", "Siguntur", "Sagounter"],
    "PLACE:LUBUK_ALUNG": ["Lubuk Alung", "Loubou-Alang", "Louboualong", "Lubukalam"],
    "PLACE:KUBUANG_TIGO_BALEH": ["Sierokam", "Sieronkam", "Solock", "Tigablas"],
}
NEGATIVE = {"Chincol": "UNMAPPED", "Natal": "UNMAPPED", "Natter": "UNMAPPED", "Sikilang": "UNMAPPED", "Vlakan": "UNMAPPED", "Pankandang": "UNMAPPED", "Piesang": "UNMAPPED", "Surasoan": "UNMAPPED", "Ayerbangis": "UNMAPPED", "Tarusan": "PLACE:TARUSAN", "Baros": "PLACE:BAROS",
            "Priaman": "PLACE:PRIAMAN", "Tiku": "PLACE:TIKU", "Atchin": "PLACE:LUAR"}


class GazetteerVariants(unittest.TestCase):
    def test_ocr_spelling_variants_map_to_existing_places(self):
        for pid, names in CASES.items():
            for n in names:
                self.assertEqual(O.canonical_place(n), pid, n)

    def test_places_needing_a_researcher_decision_are_not_forced(self):
        for n, exp in NEGATIVE.items():
            got = O.canonical_place(n)
            self.assertTrue(got.startswith(exp) if exp == "UNMAPPED" else got == exp, (n, got))


if __name__ == "__main__":
    unittest.main()
