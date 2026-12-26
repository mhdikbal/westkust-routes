"""Lapisan jabatan Aceh di pantai barat 1640-1705 dan Radja Alam Padang (benih ranji + linimasa).
Prinsip: panglima = jabatan wakil raja Aceh (GM I 9 Des 1637, catatan Coolhaas), bukan gelar adat; nama dari surat 1673 adalah TUTURAN pihak Indrapura
tanpa tahun jabatan; kesamaan ejaan tidak menyatukan orang; orang Belanda yang diberi gelar bukan pemegang adat.
python3 -B -m unittest tests.test_aceh_office_layer -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
LINIMASA = ROOT / "data/research/linimasa_events.csv"
import sys
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

NEW_TITLES = {"TITLE:PANGLIMA_ACEH_PESISIR", "TITLE:RADJA_SWARRA"}
TITLED = {
    "H:PADUCCA_SIRY_PANGLIMA_TIKU_1641", "H:SIRIBIDJ_PANGLIMA_PRIAMAN_1641", "H:INDRA_WANGHSA_PANGLIMA_INDRAPURA_1641",
    "H:BENDHARA_SEGOL_KSELAM_PANGLIMA_PADANG_1641", "H:SIRIJ_PADUCCA_MARADJA_PANGLIMA_TIKU_1648", "H:MARADJA_DEESSA_PANGLIMA_PRIAMAN_1648",
    "H:SWARRA_RADJA_GALIFFA_1648", "H:ZIRIBIEJE_DE_RADJA_SILLIDA_TUTURAN_1673",
    "H:ZIRY_INDRA_PHALAWAN_PANGLIMA_TUTURAN_1673",
}
EUROPEAN = {"H:GROENEWEGEN_OULEBALANG_RADJA_TUTURAN_1673", "H:MOOR_RADJA_AMAT_TIMOR_TUTURAN_1673", "H:DOLINGH_PANGLIMA_VOC_TUTURAN_1673"}
MARK = "[aceh_office_1633_1707]"
NEW_LINKS = {
    "L:BENDHARA_SEGOL_KSELAM_1641__ZEYCHIE_ZALAM_1673", "L:SIRIBIDJ_1641__ZIRIBIEJE_1673",
}
LINIMASA_NEW_YEARS = {"1633", "1640", "1641", "1648", "1661", "1673", "1687", "1705"}


def _n(s):
    return re.sub(r"\W+", "", s.lower())


class AcehOfficeLayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.t = {x["title_line_id"]: x for x in cls.seed["title_lines"]}
        cls.links = {x["link_id"]: x for x in cls.seed["holder_links"]}

    def test_schema_enums_allow_new_layer_and_kind(self):
        self.assertIn("ACEH_OFFICE_OBSERVED", S.LAYERS)
        self.assertIn("EUROPEAN_BESTOWED", S.HOLDER_KINDS)

    def test_seed_validates(self):
        self.assertEqual(S.validate(self.seed), [])

    def test_title_lines(self):
        self.assertTrue(NEW_TITLES <= set(self.t))
        p = self.t["TITLE:PANGLIMA_ACEH_PESISIR"]
        self.assertEqual((p["layer"], p["individual_identity_claimed"], p["multi_polity"]), ("ACEH_OFFICE_OBSERVED", False, True))
        self.assertIn("bukan gelar adat", p["note"])
        self.assertIn("vertegenwoordigers", p["note"])
        sw = self.t["TITLE:RADJA_SWARRA"]
        self.assertNotIn("Warca", sw["label"])
        self.assertIn("vier genoemde steeden", sw["note"])

    def test_holders_present_unresolved_and_kinds(self):
        for hid in TITLED:
            self.assertEqual(self.h[hid]["holder_kind"], "TITLED_AT_TIME", hid)
            self.assertEqual(self.h[hid]["identity_status"], "UNRESOLVED", hid)
        for hid in EUROPEAN:
            self.assertEqual(self.h[hid]["holder_kind"], "EUROPEAN_BESTOWED", hid)
            self.assertIsNone(self.h[hid].get("title_line_id"), hid)

    def test_tuturan_holders_marked_and_undated(self):
        for hid in [x for x in TITLED | EUROPEAN if "TUTURAN" in x]:
            self.assertIn("TUTURAN", self.h[hid]["note"], hid)
            self.assertIn("tahun", self.h[hid]["note"], hid)
        self.assertNotIn("1636", json.dumps(self.h["H:ZIRY_INDRA_PHALAWAN_PANGLIMA_TUTURAN_1673"], ensure_ascii=False))

    def test_quotes_at_locators(self):
        for hid in TITLED | EUROPEAN:
            for e in self.h[hid]["evidence"]:
                loc = e["locator"]
                f = ROOT / loc["file"]
                if not f.exists():
                    self.skipTest("korpus tidak ada")
                lines = f.read_text(encoding="utf-8").split("\n")
                seg = _n(" ".join(lines[loc["line_start"] - 1: loc["line_end"]]))
                self.assertIn(_n(e["quote"]), seg, hid)

    def test_radja_alam_not_duplicated(self):
        """Radja Alam 1700/1705 dan Zeychie Zalam 1673 sudah ada pada benih sebelumnya; lapisan ini hanya menautkan, tidak menggandakan."""
        for hid in ("H:RADJA_ALAM_PADANG_1700", "H:RADJA_ALAM_PADANG_1705", "H:PANGLIMA_RADJA_PADANG_1700", "H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673"):
            self.assertIn(hid, self.h)
            self.assertNotIn(MARK, self.h[hid]["note"], hid)
        self.assertNotIn("TITLE:RADJA_ALAM", self.t)

    def test_no_new_links_only_notes(self):
        """Konvensi: pemegang bandara Indrapura tanpa tautan (tes bendahara); kemiripan nama hanya pada note."""
        self.assertFalse(NEW_LINKS & set(self.links))
        self.assertIn("HANYA catatan", self.h["H:BENDHARA_SEGOL_KSELAM_PANGLIMA_PADANG_1641"]["note"])
        self.assertIn("HANYA catatan", self.h["H:SIRIBIDJ_PANGLIMA_PRIAMAN_1641"]["note"])

    def test_counts(self):
        self.assertEqual(len(self.seed["title_lines"]), 28)
        self.assertEqual(len(self.seed["holders"]), 501)
        self.assertEqual(len(self.seed["holder_links"]), 22)
        self.assertEqual(len(self.seed["kin_edges"]), 54)

    def test_linimasa_rows_added(self):
        rows = list(csv.DictReader(open(LINIMASA, newline="", encoding="utf-8")))
        self.assertEqual(len(rows), 412)
        by = {(r["source_document"], r["event_date_raw"]): r for r in rows}
        for k in [("GM1", "15 Desember 1633"), ("1673", "20 Juni 1673"), ("CD3", "9 Juni 1687"), ("1661", "5 Desember 1661")]:
            self.assertIn(k, by)
        self.assertTrue(LINIMASA_NEW_YEARS <= {r["year"] for r in rows})
        t = by[("1673", "20 Juni 1673")]
        self.assertIn("TUTURAN", t["notes"])
        self.assertEqual(list(rows[0].keys()), "source_document,source_page,book_page,event_date_raw,year,event_type,ruler_actor,title,text_asli,notes,era_slug,fort_name,dominion_status,tags".split(","))


if __name__ == "__main__":
    unittest.main()
