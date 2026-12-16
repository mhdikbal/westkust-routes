"""Lapisan turunan jabatan dan lokasi 1700-1790 (tools/adat_tree/build_office_layer.py): office_statements (pernyataan tak bernama = jabatan) dan
place_attributions (atribusi lokasi per baris bacaan >=1700, bernama maupun tidak). Diturunkan murni dari CSV bacaan lewat office_place.py; benih tidak diubah.
python3 -B -m unittest tests.test_office_place_layer -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import build_office_layer as B  # noqa: E402

AT = ROOT / "data/research/adat_tree"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)


def _csv(p):
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class OfficePlaceLayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.os = _csv(AT / "office_statements_1700_1790.csv")
        cls.pa = _csv(AT / "place_attributions_1700_1790.csv")
        cls.viz = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))

    def test_files_are_reproducible_from_sources(self):
        os_rows, pa_rows = B.build()
        self.assertEqual([dict(r) for r in self.os], [{k: str(v) for k, v in r.items()} for r in os_rows])
        self.assertEqual([dict(r) for r in self.pa], [{k: str(v) for k, v in r.items()} for r in pa_rows])

    def test_one_statement_per_unnamed_row_with_source_quote(self):
        self.assertEqual(len(self.os), 138)
        self.assertEqual(len({r["id"] for r in self.os}), 138)
        src = {}
        for f in B.SOURCES:
            for r in _csv(AT / f"{f}.csv"):
                src[(f + ".csv", r["id"])] = r
        for r in self.os:
            s = src[(r["source_csv"], r["row_id"])]
            self.assertEqual(s["form_as_written"], "TANPA_NAMA")
            self.assertEqual(r["quote"], s["quote"])
            self.assertEqual(r["year"], s["year"])
            self.assertTrue(r["classes"] or r["unclassified"] == "YA", r["id"])
            self.assertIn(r["relative"], ("YA", "TIDAK"))
            self.assertFalse(FORBIDDEN.search(json.dumps(r, ensure_ascii=False)), r["id"])

    def test_place_attributions_only_for_rows_with_place_text_and_few_rows_lost(self):
        """Tempat yang tidak ditemukan pada jendela baca (+/- 5 baris) dianggap tidak tersurat dan dihilangkan; jumlah baris yang hilang dibatasi."""
        keys = {(r["source_csv"], r["row_id"]) for r in self.pa}
        with_place = set()
        for f in B.SOURCES:
            for r in _csv(AT / f"{f}.csv"):
                if r["year"].isdigit() and int(r["year"]) >= 1700:
                    place = r.get("place_as_written") or r.get("negeri", "")
                    if place and place != "TIDAK_ADA":
                        with_place.add((f + ".csv", r["id"]))
        self.assertTrue(keys <= with_place)
        self.assertEqual(len(with_place), 304)
        self.assertLessEqual(len(with_place - keys), 20)  # saat ini 15: ejaan kolom tempat berbeda dari teks atau tempat di luar jendela baca

    def test_conferral_column_matches_the_quote_verbs_independently(self):
        allowed = {"DIPILIH", "DISETUJUI_VOC", "DIKUKUHKAN", "DIANGKAT", "DISUMPAH", "DIPECAT_DIBUANG", "TIDAK_DINYATAKAN"}
        approb = re.compile(r"approb", re.I)
        for r in self.os:
            codes = set(r["pemberian"].split("|"))
            self.assertTrue(codes <= allowed and codes, r["id"])
            self.assertEqual("DISETUJUI_VOC" in codes, bool(approb.search(r["quote"])), r["id"])
            if "TIDAK_DINYATAKAN" in codes:
                self.assertEqual(codes, {"TIDAK_DINYATAKAN"}, r["id"])
        self.assertGreater(sum(1 for r in self.os if "DISETUJUI_VOC" in r["pemberian"]), 0)
        self.assertGreater(sum(1 for r in self.os if "DISUMPAH" in r["pemberian"]), 0)

    def test_scopes_confidence_and_no_invented_place(self):
        for r in self.pa:
            self.assertIn(r["scope"], ("SEAT", "REGION", "EXTERNAL", "MENTIONED"))
            self.assertIn(r["confidence"], ("HIGH", "MEDIUM", "LOW"))
            self.assertTrue(r["rule"])
            self.assertTrue(r["place_id"].startswith("PLACE:") or r["place_id"].startswith("UNMAPPED:"))
        # tidak ada atribusi untuk baris yang tidak punya teks tempat (tidak diisi dari polity)
        none = {(f + ".csv", r["id"]) for f in B.SOURCES for r in _csv(AT / f"{f}.csv")
                if r["year"].isdigit() and int(r["year"]) >= 1700 and (r.get("place_as_written") or r.get("negeri", "")) in ("", "TIDAK_ADA")}
        self.assertFalse(none & {(r["source_csv"], r["row_id"]) for r in self.pa})

    def test_place_attributions_carry_the_source_locator(self):
        """Lokator berkas (file, line_start, line_end) ikut diekspor agar panel pemegang dapat menautkan lewat irisan lokator."""
        src = {}
        for f in B.SOURCES:
            for r in _csv(AT / f"{f}.csv"):
                src[(f + ".csv", r["id"])] = r
        for r in self.pa:
            s = src[(r["source_csv"], r["row_id"])]
            self.assertEqual((r["file"], r["line_start"], r["line_end"]), (s["file"], s["line_start"], s["line_end"]), r["id"])
        for r in self.viz["place_attributions"]:
            self.assertTrue(r["file"].startswith("docs/") and r["line_start"].isdigit() and r["line_end"].isdigit(), r["id"])

    def test_viz_exports_both_layers_with_same_counts(self):
        self.assertEqual(len(self.viz["office_statements"]), len(self.os))
        self.assertEqual(len(self.viz["place_attributions"]), len(self.pa))
        self.assertEqual(self.viz["office_statements"][0]["id"], self.os[0]["id"])

    def test_seed_and_linimasa_untouched(self):
        raw = (ROOT / "data/research/linimasa_events.csv").read_text(encoding="utf-8")
        self.assertEqual(len(list(csv.DictReader(raw.splitlines()))), 333)   # +10 Aceh, +17 HTR, +11 Track 2 Indrapura-Kerinci GM
        self.assertEqual(len(json.loads((AT / "adat_tree_seed.json").read_text(encoding="utf-8"))["kin_edges"]), 54)


if __name__ == "__main__":
    unittest.main()
