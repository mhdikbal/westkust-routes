"""Klaim literatur sekunder (Kathirithamby-Wells 1976) yang disandingkan dengan benih pohon adat.
Klaim sekunder BUKAN atestasi primer: tidak mengonfirmasi identitas; hanya disandingkan.
python3 -B -m unittest tests.test_secondary_claims -v"""
import json, re, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "data/research/adat_tree/secondary_claims.json"
SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"


class SecondaryClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(CLAIMS.read_text(encoding="utf-8"))
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.ids = ({x["holder_id"] for x in seed["holders"]} | {x["title_line_id"] for x in seed["title_lines"]}
                   | {x["edge_id"] for x in seed["kin_edges"]} | {x["place_note_id"] for x in seed["place_notes"]})

    def test_source_is_secondary_with_citation(self):
        s = self.d["sources"]["WELLS1976"]
        self.assertEqual(s["source_type"], "SEKUNDER")
        self.assertIn("Inderapura Sultanate", s["title"])
        self.assertEqual((s["journal"], s["year"], s["pages"]), ("Indonesia", 1976, "64-84"))

    def test_claims_link_to_existing_seed_ids_and_never_confirm(self):
        self.assertGreaterEqual(len(self.d["claims"]), 8)
        for c in self.d["claims"]:
            self.assertIn(c["relation_to_primary"], ("SEJALAN", "MEMPERLUAS", "BERBEDA", "KONTEKS"), c["claim_id"])
            for i in c["links"]:
                self.assertIn(i, self.ids, (c["claim_id"], i))
            self.assertFalse(c["identity_confirmed"])
            self.assertTrue(64 <= c["page"] <= 84)
            self.assertLessEqual(len(c["quote"]), 300)
        text = json.dumps(self.d, ensure_ascii=False)
        self.assertNotIn('"CONFIRMED"', text)

    def test_key_juxtapositions_present(self):
        c = {x["claim_id"]: x for x in self.d["claims"]}
        self.assertIn("H:KEYSER_LAMA_1679", c["W-1676-RAJA-ALAM-CONTEST"]["links"])
        self.assertIn("K:KEYSER_NEVE_1679", c["W-1676-RAJA-ALAM-CONTEST"]["links"])
        self.assertEqual(c["W-1676-RAJA-ALAM-CONTEST"]["relation_to_primary"], "SEJALAN")
        self.assertIn("geadopteerden soon", c["W-1676-RAJA-ALAM-CONTEST"]["note"])  # Wells: 'son', DR1679: 'adopted son'
        self.assertIn("PLACE:BONGA_PASSAN", c["W-SRI-NARA-BUNGA-PASANG"]["links"])
        self.assertIn("H:RADJA_MALAPHAR_1663", c["W-MUZAFFAR-MUHAMMAD-SUCCESSION"]["links"])

    def test_quotes_found_in_pdf_text(self):
        pdf = ROOT / self.d["sources"]["WELLS1976"]["file"]
        if not pdf.exists() or not shutil.which("pdftotext"):
            self.skipTest("PDF atau pdftotext tidak tersedia")
        txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        pages = txt.split("\f")
        norm = lambda s: re.sub(r"[\s\-]+", "", s).lower()
        for c in self.d["claims"]:
            pg = pages[c["page"] - 62 - 1]          # halaman cetak = halaman PDF + 62
            self.assertIn(norm(c["quote"]), norm(pg), c["claim_id"])


if __name__ == "__main__":
    unittest.main()
