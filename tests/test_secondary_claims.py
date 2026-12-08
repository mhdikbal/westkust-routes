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
            src = self.d["sources"][c["source"]]
            lo, hi = (int(x) for x in src["pages"].split("-"))
            self.assertTrue(lo <= c["page"] <= hi, c["claim_id"])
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

    def test_wells_mamulia_dewi_bujang_claims(self):
        c = {x["claim_id"]: x for x in self.d["claims"]}
        m = c["W-MAMULIA-INDERAPURA-DEWI"]
        self.assertEqual((m["page"], m["relation_to_primary"]), (67, "BERBEDA"))          # Wells: Mamulia = Sultan Munawar Syah dari Inderapura; DR1673: rumah di Batangcapas
        self.assertIn("H:RADJA_MAMOELIA_1673", m["links"]); self.assertIn("Batangcapas", m["note"])
        b = c["W-RAJA-BUJANG-ACEH"]
        self.assertEqual((b["page"], b["relation_to_primary"]), (68, "SEJALAN"))
        self.assertIn("H:RADJA_DEWI_1673", b["links"])
        g = c["W-DEWI-GRANDSON-MUZZAFFAR-1633"]
        self.assertEqual((g["page"], g["relation_to_primary"]), (70, "BERBEDA"))          # generasi: cucu Dewi (Wells) vs nenek Sultan Mahometsia (DR1673)
        self.assertIn("generasi", g["note"].lower())
        for x in (m, b, g):
            self.assertFalse(x["identity_confirmed"])

    def test_quotes_found_in_pdf_text(self):
        if not shutil.which("pdftotext"):
            self.skipTest("pdftotext tidak tersedia")
        norm = lambda s: re.sub(r"[\s\-]+", "", s).lower()
        cache = {}
        for c in self.d["claims"]:
            src = self.d["sources"][c["source"]]
            pdf = ROOT / src["file"]
            if not pdf.exists():
                self.skipTest("PDF tidak tersedia")
            if c["source"] not in cache:
                cache[c["source"]] = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
            pg = cache[c["source"]][c["page"] - src["pdf_page_offset"] - 1]   # halaman cetak = halaman PDF + offset
            self.assertIn(norm(c["quote"]), norm(pg), c["claim_id"])

    def test_wells1970_source_and_key_claims(self):
        s = self.d["sources"]["WELLS1970"]
        self.assertEqual((s["source_type"], s["journal"], s["year"], s["pages"]), ("SEKUNDER", "JMBRAS", 1970, "48-63"))
        self.assertIn("Ahmad Shah Ibn Iskandar", s["title"])
        c = {x["claim_id"]: x for x in self.d["claims"] if x["source"] == "WELLS1970"}
        for k in ("W70-IDENTITY-RAJA-SAKTI", "W70-1674-SUCCESSION-SON-OR-NEPHEW", "W70-RAJA-ALAM-THREE-SONS", "W70-DATO-GEDANG-1681",
                  "W70-KOTA-TENGAH-COLLUSION", "W70-BONGSU-LETTER", "W70-1690-INDRAPURA-PADANG", "W70-DEATH-REPORT-1691"):
            self.assertIn(k, c)
        self.assertIn("H:JDP_PRETENDER_1686", c["W70-IDENTITY-RAJA-SAKTI"]["links"])
        self.assertIn("K:KEYSER_NEVE_1679", c["W70-1674-SUCCESSION-SON-OR-NEPHEW"]["links"])
        self.assertIn("neve", c["W70-1674-SUCCESSION-SON-OR-NEPHEW"]["note"])
        self.assertIn("TITLE:KEYSER_MINANCABO", c["W70-RAJA-ALAM-THREE-SONS"]["links"])
        self.assertIn("H:AGHA_METCHA_LETTER_1667", c["W70-RAJA-ALAM-THREE-SONS"]["links"])
        self.assertIn("1676", c["W70-1674-SUCCESSION-SON-OR-NEPHEW"]["note"])   # beda tahun wafat 1674 vs 1676 (Wells 1976) dicatat
        self.assertIn("PLACE:COTTATENGA", c["W70-KOTA-TENGAH-COLLUSION"]["links"])


if __name__ == "__main__":
    unittest.main()
