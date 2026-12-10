"""Algoritma jabatan dan atribusi lokasi (tools/adat_tree/office_place.py). Kasus nyata dari ranji_1700_1790_statements.csv dan CSV Padang/pesisir.
Ini uji perilaku algoritma pada contoh yang diperiksa tangan; akurasi terhadap anotasi peneliti (gold, Tugas 40) diukur terpisah.
python3 -B -m unittest tests.test_office_place_algorithm -v"""
import csv, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import office_place as O  # noqa: E402

AT = ROOT / "data/research/adat_tree"


def classes(a):
    return [(o["class"], o["count"]) for o in a["offices"]]


def seats(a):
    return {x["place"]: (x["scope"], x["confidence"]) for x in a["places"]}


class OfficeAlgorithm(unittest.TestCase):
    def test_collective_office_with_count(self):
        self.assertEqual(classes(O.analyse("den panglima en de twaalf panghoulous van Padang", "Padang")), [("PANGLIMA", 1), ("PENGHULU", 12)])
        self.assertEqual(classes(O.analyse("syne 20 mantrijs", "Indrapoera")), [("MANTRI", 20)])
        self.assertEqual(classes(O.analyse("den Manca-boemie en twintig mentries van Indrapoura", "Indrapoura"))[-1], ("MANTRI", 20))
        self.assertEqual(classes(O.analyse("tweepenghutus te Tiku", "Tiku")), [("PENGHULU", 2)])
        self.assertEqual(classes(O.analyse("den radja en 6 panghulus van Ulaka", "Ulaka")), [("RADJA", 1), ("PENGHULU", 6)])

    def test_panglima_radja_is_one_office_and_relative_is_not_an_office_holder(self):
        a = O.analyse("weduwe van panglima radja", "Padang")
        self.assertTrue(a["relative"])
        self.assertEqual(classes(a), [("PANGLIMA", 1)])
        self.assertEqual(classes(O.analyse("panglima-radja en verdere Padangse regenten", "Padang")), [("PANGLIMA", 1), ("REGENT", None)])

    def test_exonym_and_external_ruler_are_flagged_not_local_office(self):
        a = O.analyse("de koning van Atchin", "Atchin; Padang")
        self.assertEqual(classes(a), [("KEYSER_KONING", 1)])
        self.assertEqual(seats(a)["Atchin"][0], "EXTERNAL")
        self.assertEqual(seats(a)["Padang"][0], "MENTIONED")

    def test_sultan_and_dutch_labels_are_separate_classes(self):
        """sultan/sulthan/sutan (istilah Melayu-Arab) dipisah dari keyser/koning/vorst/prins (label Belanda, L1)."""
        self.assertEqual([o["class"] for o in O.classify_office("Sulthan van Indrapoura")["offices"]], ["SULTAN"])
        self.assertEqual([o["class"] for o in O.classify_office("de sutan en de 10 panghulus van de V Kotta's")["offices"]], ["SULTAN", "PENGHULU"])
        self.assertEqual([o["class"] for o in O.classify_office("de „keyser” en zijn „ponglous”")["offices"]], ["KEYSER_KONING", "PENGHULU"])
        self.assertEqual([o["class"] for o in O.classify_office("den Koning van Atjeh")["offices"]], ["KEYSER_KONING"])
        self.assertEqual([o["class"] for o in O.classify_office("Maningcaboese prins")["offices"]], ["KEYSER_KONING"])

    def test_conferral_comes_only_from_source_verbs(self):
        """'pemberian' hanya dari kata kerja yang tertulis pada kutipan; pelaku pemilihan atau pengangkatan tidak disimpulkan."""
        q133 = "maar hadde deselve unanimiter en met con currentie der ouderlingen des volks bij provisie en op onse approbatie tot sijn successeur verkoren den daiou bandhara Radja Manuwassa"
        self.assertEqual(O.conferral(q133), ["DIPILIH", "DISETUJUI_VOC"])
        self.assertEqual(O.conferral("Aldus gedaan, verbonden en beëedigd in de negory Pauw, den 3 Maart 1755"), ["DISUMPAH"])
        self.assertEqual(O.conferral("daarom weder hersteld waren op onse nadere approbatie"), ["DISETUJUI_VOC"])
        self.assertEqual(O.conferral("is door de Padangse ponglous tot panglima aengestelt en bevestigd"), ["DIANGKAT", "DIKUKUHKAN"])
        self.assertEqual(O.conferral("de panglima werd afgezet en naar de Kaap verbannen"), ["DIPECAT_DIBUANG"])
        self.assertEqual(O.conferral("de regenten van Padang kwamen bijeen"), [])  # tidak dinyatakan: kosong, tidak diisi

    def test_events(self):
        self.assertEqual(O.analyse("de afgevallen regenten", "Padang")["events"], ["DISINGKIRKAN"])
        self.assertIn("WAFAT", O.analyse("Radja Baros (overleden)", "Baros")["events"])
        self.assertIn("DIANGKAT", O.analyse("nieuwe Panglima-radja van Padang", "Padang")["events"])

    def test_place_scope_preposition_demonym_designation(self):
        self.assertEqual(seats(O.analyse("alle de ponglous van Chincol", "Chincol; Baros")), {"Chincol": ("SEAT", "HIGH"), "Baros": ("MENTIONED", "LOW")})
        self.assertEqual(seats(O.analyse("de Padangse regenten", "Padang"))["Padang"][0], "SEAT")
        a = O.analyse("Panglima Tiku", "Indrapura")  # tempat hanya ada pada teks jabatan, bukan pada kolom tempat
        self.assertEqual(seats(a), {"Tiku": ("SEAT", "HIGH"), "Indrapura": ("MENTIONED", "LOW")})

    def test_anaphora_and_region_and_multi_seat(self):
        a = O.analyse("regenten van genoemde plaats", "Singkel; Baros")
        # gold independen: rujukan anafora umumnya di luar jendela baca, jadi tidak dijadikan kedudukan (hanya disebut)
        self.assertEqual(seats(a), {"Singkel": ("MENTIONED", "LOW"), "Baros": ("MENTIONED", "LOW")})
        self.assertEqual(seats(O.analyse("de gezamenlijke regenten en inwoonders van de Tigablas Cottas", "Tigablas Cottas; Padang"))["Tigablas Cottas"][0], "REGION")
        m = seats(O.analyse("regenten van Cottatenga, Priaman, Bayang en Troussang", "Cottatenga; Priaman; Bayang; Troussang"))
        self.assertEqual({v[0] for v in m.values()}, {"SEAT"})  # lokasi berpori: satu jabatan, beberapa tempat
        self.assertEqual(len(m), 4)

    def test_no_place_is_invented(self):
        self.assertEqual(O.analyse("den panglima", "TIDAK_ADA")["places"], [])
        self.assertEqual(O.attribute_places("regenten", ""), [])

    def test_unmapped_places_are_explicit_not_forced(self):
        a = O.analyse("alle de ponglous van Chincol", "Chincol; Baros")
        ids = {x["place"]: x["place_id"] for x in a["places"]}
        self.assertTrue(ids["Chincol"].startswith("UNMAPPED:"))
        self.assertEqual(ids["Baros"], "PLACE:BAROS")

    def test_all_unnamed_rows_are_processed_without_error_and_mostly_classified(self):
        rows = []
        for f in ("ranji_1700_1790_statements", "padang_offices_1698_1715", "coastal_head_successions_1666_1715"):
            for r in csv.DictReader(open(AT / f"{f}.csv", newline="", encoding="utf-8")):
                if r["form_as_written"] == "TANPA_NAMA" and r["year"].isdigit() and int(r["year"]) >= 1700:
                    rows.append(r)
        self.assertEqual(len(rows), 138)
        unc = 0
        for r in rows:
            a = O.analyse(r["role_as_written"], r.get("place_as_written") or r.get("negeri", ""))
            unc += a["unclassified"]
            for x in a["places"]:
                self.assertIn(x["scope"], ("SEAT", "REGION", "MENTIONED", "EXTERNAL"))
                self.assertIn(x["confidence"], ("HIGH", "MEDIUM", "LOW"))
                self.assertTrue(x["rule"])
        self.assertLessEqual(unc, 3)  # RS018 'eernaam van Siri-nara' bukan jabatan: sengaja tidak terklasifikasi


if __name__ == "__main__":
    unittest.main()
