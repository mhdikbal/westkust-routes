"""Borgtocht Radja Cambang, gouverneur Sillida, 26 Juni 1682 (Nationaal Archief 1.04.02 inv. 8488 p. 396-397; transkripsi Transkribus diperiksa peneliti).
Pernyataan sumber (hanya gejala) dan enam pemegang bertahun 1682 tanpa penyatuan nama dan tanpa sisi kerabat. Daftar nama tanda tangan tidak dipecah menjadi pemegang.
python3 -B -m unittest tests.test_kambang_1682_borgtogt -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_kambang_1682 as M  # noqa: E402

AT = ROOT / "data/research/adat_tree"
DOC = ROOT / "docs/NL-HaNA_1.04.02_8488_p396-397_transkribus.md"
SEED = AT / "adat_tree_seed.json"
COLS = ["id", "file", "line_start", "line_end", "year", "form_as_written", "role_as_written", "place_as_written", "kin_statement", "quote", "status", "caveat"]
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)
nz = lambda s: re.sub(r"\s+", "", s).lower()


class Kambang1682(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(AT / "kambang_1682_borgtogt_statements.csv", newline="", encoding="utf-8") as fh:
            cls.rows = list(csv.DictReader(fh))
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.lines = DOC.read_text(encoding="utf-8").split("\n")

    def test_columns_ids_and_year(self):
        self.assertEqual(list(self.rows[0]), COLS)
        self.assertEqual(len(self.rows), 16)
        self.assertEqual([r["id"] for r in self.rows], [f"KB{i:02d}" for i in range(1, 17)])
        for r in self.rows:
            self.assertEqual(r["year"], "1682")
            self.assertEqual(r["status"], "PERNYATAAN_SUMBER_VOC")
            self.assertIn("deskripsi arsip", r["caveat"].lower())  # tahun 1682 dari deskripsi arsip, dikuatkan oleh klausa penutup 'Julij1682'
            self.assertIn("klausa penutup", r["caveat"].lower())
            self.assertFalse(FORBIDDEN.search(json.dumps(r, ensure_ascii=False)), r["id"])

    def test_quotes_exist_at_locators_in_the_checked_transcription(self):
        for r in self.rows:
            self.assertEqual(r["file"], "docs/NL-HaNA_1.04.02_8488_p396-397_transkribus.md")
            a, b = int(r["line_start"]), int(r["line_end"])
            self.assertIn(nz(r["quote"]), nz(" ".join(self.lines[a - 1:b])), r["id"])

    def test_documented_facts(self):
        by = {r["id"]: r for r in self.rows}
        self.assertIn("26Junij", by["KB05"]["quote"])
        self.assertIn("nergens anders als tot Sillida off tot Cambangh", by["KB06"]["quote"])
        self.assertIn("stellen ons tot borgen", by["KB08"]["quote"])
        self.assertEqual(by["KB02"]["form_as_written"], "TANPA_NAMA")
        # klausa penutup: pengesahan salinan 8 Juli 1682 oleh jurutulis VOC (ditulis tanpa spasi persis seperti dikirim peneliti)
        self.assertIn("gecollationeert AccordeertPadanghdesen8Julij1682", by["KB10"]["quote"])  # Padangh (d): dikoreksi peneliti setelah memeriksa scan; sebelumnya terbaca Pagangh
        self.assertEqual(by["KB10"]["place_as_written"], "Padangh")
        self.assertNotIn("Pagangh", by["KB10"]["quote"] + by["KB10"]["caveat"].replace("bukan Pagangh", ""))
        self.assertEqual(by["KB10"]["form_as_written"], "Jordaen Tedingh")
        self.assertIn("Eerste Clercq", by["KB10"]["role_as_written"])
        self.assertIn("1682", by["KB10"]["quote"])
        # borgtocht kedua (7 Juli): Sulthan van Indrapoura menjamin Radja Adil; tempat Padang; klausa penutup memakai 'Padangh' (d)
        self.assertIn("tot borgh voor Radja Adil", by["KB12"]["quote"])
        self.assertEqual(by["KB11"]["place_as_written"], "Padang")
        self.assertIn("onlusten of vorwerringh", by["KB13"]["quote"])
        self.assertIn("onder werpenalleschuldigetrouw", by["KB14"]["quote"])
        self.assertEqual(by["KB15"]["form_as_written"], "sultganmametchia")
        self.assertIn("Padanghdesen8Julij1682", by["KB16"]["quote"])
        self.assertEqual(by["KB16"]["form_as_written"], "Joedaen Tedingh")
        for rid in ("KB07", "KB09"):  # daftar tanda tangan: tidak dipecah
            self.assertIn(";", by[rid]["form_as_written"])

    def test_seed_validates_and_has_six_new_holders(self):
        self.assertEqual(S.validate(self.seed), [])
        self.assertEqual(len(M.HOLDERS), 8)
        for s in M.HOLDERS:
            self.assertIn(s["holder_id"], self.h)
        self.assertEqual(len(self.seed["kin_edges"]), 54)

    def test_holder_fields(self):
        for s in M.HOLDERS:
            h = self.h[s["holder_id"]]
            self.assertEqual(h["period"], "1682")
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertIn("tidak ditautkan", h["note"].lower())
            self.assertFalse(FORBIDDEN.search(h["note"]))
            for e in h["evidence"]:
                self.assertEqual(e["locator"]["volume"], "NA8488")
                self.assertEqual(e["locator"]["file"], "docs/NL-HaNA_1.04.02_8488_p396-397_transkribus.md")
                a, b = e["locator"]["line_start"], e["locator"]["line_end"]
                self.assertIn(re.sub(r"\s+", "", e["quote"]).lower(), re.sub(r"\s+", "", " ".join(self.lines[a - 1:b])).lower())

    def test_cambang_holder_carries_researcher_decision_and_porous_residence(self):
        n = self.h["H:RADJA_CAMBANG_BANDAR_X_1682"]["note"].lower()
        self.assertEqual(self.h["H:RADJA_CAMBANG_BANDAR_X_1682"]["polity"], "BANDAR_X")
        for k in ("bagian dari bandar x", "hipotesis peneliti", "bukan temuan sumber", "sillida atau cambangh", "polity hanya penunjuk"):
            self.assertIn(k, n)
        self.assertIn("tidak ditautkan dengan radja cambang 1663", n)

    def test_second_surety_holders_and_no_cross_year_merge(self):
        a = self.h["H:RADJA_ADIL_1682"]
        self.assertIn("tidak ditautkan dengan radja adil majulte 1716", a["note"].lower())
        s = self.h["H:SULTHAN_INDRAPOURA_1682"]
        self.assertEqual(s["polity"], "INDRAPURA")
        self.assertIn("tidak ditautkan dengan sultan mametchia 1663", s["note"].lower())
        self.assertTrue(any("sultganmametchia" in e["quote"] for e in s["evidence"]))

    def test_sirrenarra_is_a_title_line_attestation_not_a_merge(self):
        h = self.h["H:SIRRENARRA_SILLIDA_1682"]
        self.assertEqual((h["holder_kind"], h["title_line_id"], h["polity"]), ("TITLED_AT_TIME", "TITLE:SIRY_NARA", "BANDAR_X"))
        self.assertIn("tidak ditautkan dengan sirre narra sillida 1680", h["note"].lower())

    def test_list_names_and_voc_commandant_are_not_holders(self):
        for forbidden in ("H:JOAN_VAN_LEENE", "H:JORDAEN_TEDINGH", "H:JOEDAEN_TEDINGH", "H:CHATIB_SULLIMAN", "H:RADJA_SAKOTO", "H:RADJA_COPAN", "H:RADJA_LOJA"):
            self.assertFalse(any(k.startswith(forbidden) for k in self.h), forbidden)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
