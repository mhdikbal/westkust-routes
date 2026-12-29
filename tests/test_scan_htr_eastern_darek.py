"""Unit tests for tools/research/scan_htr_eastern_darek.py."""

import unittest

from tools.research.scan_htr_eastern_darek import (
    compute_asymmetry_matrix,
    scan_single_page,
)


class TestEasternDarekScanner(unittest.TestCase):
    def test_catches_jambu_lipo_exact_and_fuzzy_ocr(self) -> None:
        txt_exact = "De gesanten van Djamboe Lipo en Loebook Tarok kwamen uit Minangkabau."
        hits = scan_single_page(txt_exact, "8500", "p1.txt", "JAMBI", True, "1720")
        ents = {h["entity"] for h in hits}
        self.assertIn("JAMBU_LIPO", ents)
        self.assertIn("LUBUK_TAROK", ents)

        txt_noisy = "Uit de bovenlanden van Sumatra kwam een brief van diamboe lipa naar Jambi."
        hits_noisy = scan_single_page(txt_noisy, "8500", "p2.txt", "JAMBI", True, "1720")
        fuzzy_ents = {
            h["entity"] for h in hits_noisy if h["match_type"] == "FUZZY_OCR"
        }
        self.assertIn("JAMBU_LIPO", fuzzy_ents)

    def test_catches_sumpur_kudus_makhudum_batang_hari(self) -> None:
        txt = (
            "Volgens brieven van Soempoer Koedoes en den Machedoem van Soemanik "
            "langhs de rivier Batangharie tot Tambessi in Jambi."
        )
        hits = scan_single_page(txt, "8444", "p3.txt", "JAMBI", True, "1715")
        ents = {h["entity"] for h in hits}
        self.assertIn("SUMPUR_KUDUS", ents)
        self.assertIn("MAKHUDUM_SUMANIK", ents)
        self.assertIn("BATANG_HARI", ents)

    def test_rejects_known_false_positives(self) -> None:
        # Chinese name Sitiong in Batavia
        txt_sitiong = "Den Chinees Pan Sitiong woonachtig tot Batavia en boedelm."
        hits1 = scan_single_page(txt_sitiong, "8100", "p4.txt", "OTHER_VOC", False, "1710")
        self.assertEqual(hits1, [])

        # Fruit/Ceylon boea/buo
        txt_boea = "Tot Trincomale op Ceijlon werden nooten en boea pala gelevert."
        hits2 = scan_single_page(txt_boea, "8100", "p5.txt", "PADANG_WESTKUST", True, "1710")
        self.assertNotIn("BUO_LINTAU", {h["entity"] for h in hits2})

        # Dutch rauwe zijde
        txt_rauw = "Drie balen rauwe zijde uijt Bengale en Coromandel."
        hits3 = scan_single_page(txt_rauw, "8100", "p6.txt", "OTHER_VOC", False, "1710")
        self.assertEqual(hits3, [])

    def test_asymmetry_index_bounds(self) -> None:
        fake_zips = [
            {
                "inv_no": "1",
                "page_count": 1000,
                "zip_residency": "PADANG_WESTKUST",
                "entity_hit_counts": {"SURUASO": 10},
                "entity_page_counts": {"SURUASO": 10},
            },
            {
                "inv_no": "2",
                "page_count": 1000,
                "zip_residency": "JAMBI",
                "entity_hit_counts": {"BATANG_HARI": 10},
                "entity_page_counts": {"BATANG_HARI": 10},
            },
        ]
        res = compute_asymmetry_matrix(fake_zips)
        by_ent = {r["entity"]: r for r in res["summary_rows"]}
        self.assertEqual(by_ent["SURUASO"]["archival_optics_asymmetry_index"], -1.0)
        self.assertEqual(by_ent["BATANG_HARI"]["archival_optics_asymmetry_index"], 1.0)
        self.assertIsNone(by_ent["JAMBU_LIPO"]["archival_optics_asymmetry_index"])


if __name__ == "__main__":
    unittest.main()
