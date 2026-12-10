"""Indeks baca-saja untuk transkripsi PAGE XML Nationaal Archief (tools/htr_index). Data uji sintetis: tidak menyentuh data 800 MB.
Aturan proyek: transkripsi mesin atau petugas arsip adalah PENUNJUK halaman kandidat, bukan bacaan peneliti; hasil selalu berstatus 'belum diperiksa'.
python3 -B -m unittest tests.test_htr_index -v"""
import csv, io, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from htr_index import pagexml as P  # noqa: E402
from htr_index import search as S  # noqa: E402

NS = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15"


def page_xml(lines, region_text="TEKS WILAYAH JANGAN DIPAKAI"):
    """lines: daftar (id, urutan, teks, titik_baseline)"""
    body = ""
    for lid, idx, text, bl in lines:
        body += (f'<TextLine id="{lid}" custom="readingOrder {{index:{idx};}}"><Coords points="1,1 2,2"/>'
                 f'<Baseline points="{bl}"/><TextEquiv><Unicode>{text}</Unicode></TextEquiv></TextLine>')
    return (f'<?xml version="1.0" encoding="UTF-8"?><PcGts xmlns="{NS}"><Page imageFilename="x.jpg" imageWidth="10" imageHeight="10">'
            f'<TextRegion id="r1"><Coords points="0,0 9,9"/>{body}<TextEquiv><Unicode>{region_text}</Unicode></TextEquiv></TextRegion></Page></PcGts>')


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, xml):
        p = self.dir / name
        p.write_text(xml, encoding="utf-8")
        return p


class TestParse(Fixture):
    def test_scan_id_inventory_and_lines_in_reading_order(self):
        p = self.put("NL-HaNA_1.04.02_8488_0478.xml", page_xml([
            ("r1l2", 1, "tweede regel", "5,50 9,51"), ("r1l1", 0, "eerste regel", "5,10 9,11")]))
        s = P.parse_scan(p)
        self.assertEqual((s["scan_id"], s["inventory"], s["scan"]), ("NL-HaNA_1.04.02_8488_0478", "8488", "0478"))
        self.assertEqual([l["text"] for l in s["lines"]], ["eerste regel", "tweede regel"])
        self.assertEqual(s["lines"][0]["id"], "r1l1")
        self.assertEqual(s["lines"][0]["baseline_start"], (5, 10))

    def test_region_level_text_is_not_used(self):
        s = P.parse_scan(self.put("NL-HaNA_1.04.02_7530_0001.xml", page_xml([("l1", 0, "alleen regel", "1,1 2,2")])))
        self.assertNotIn("JANGAN", " ".join(l["text"] for l in s["lines"]))

    def test_empty_lines_are_dropped(self):
        s = P.parse_scan(self.put("NL-HaNA_1.04.02_7530_0002.xml", page_xml([("l1", 0, "  ", "1,1"), ("l2", 1, "isi", "1,1")])))
        self.assertEqual([l["text"] for l in s["lines"]], ["isi"])

    def test_malformed_and_entity_files_are_skipped_not_fatal(self):
        bad = self.put("NL-HaNA_1.04.02_7530_0003.xml", "<PcGts><oops>")
        ent = self.put("NL-HaNA_1.04.02_7530_0004.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "bom">]><PcGts xmlns="%s"><Page/></PcGts>' % NS)
        self.assertIsNone(P.parse_scan(bad))
        self.assertIsNone(P.parse_scan(ent))  # tidak pernah memproses DOCTYPE/ENTITY dari data tak tepercaya

    def test_iter_scans_counts_skipped(self):
        self.put("NL-HaNA_1.04.02_7530_0010.xml", page_xml([("l1", 0, "a", "1,1")]))
        self.put("NL-HaNA_1.04.02_7530_0011.xml", "bukan xml")
        stats = {}
        scans = list(P.iter_scans(self.dir, stats=stats))
        self.assertEqual(len(scans), 1)
        self.assertEqual(stats, {"read": 1, "skipped": 1})


class TestText(unittest.TestCase):
    def test_dehyphenation_joins_markers_across_lines(self):
        lines = [{"text": "met een groot getal van pe„"}, {"text": "„langit en andere"}]
        self.assertIn("pelangit en andere", P.page_text(lines))
        lines = [{"text": "den radja ponghou„"}, {"text": "lou opgeworpen"}]
        self.assertIn("ponghoulou opgeworpen", P.page_text(lines))

    def test_normal_line_break_is_a_space(self):
        self.assertIn("radja van Baros", P.page_text([{"text": "radja van"}, {"text": "Baros"}]))

    def test_fold_removes_soft_hyphen_and_case(self):
        self.assertEqual(S.fold("Sil­LIBO,  Radja"), "sillibo radja")


class TestSearch(Fixture):
    def scans(self):
        self.put("NL-HaNA_1.04.02_8503_0019.xml", page_xml([
            ("l1", 0, "wegens den radja van Cambang en", "10,10 20,10"), ("l2", 1, "Radja Sillibo is door ons aengestelt", "10,20 20,20"),
            ("l3", 2, "tot regent en bevestigd", "10,30 20,30"), ("l4", 3, "verder niets", "10,40 20,40")]))
        self.put("NL-HaNA_1.04.02_8503_0020.xml", page_xml([("l1", 0, "geen naam hier", "1,1")]))
        return list(P.iter_scans(self.dir))

    def test_variant_regex_hits_with_context_and_locator(self):
        hits = S.search(self.scans(), [{"id": "T1", "label": "Radja Sillibo", "regexes": [r"s[iy]l+[iy]bo"]}])
        self.assertEqual(len(hits), 1)
        h = hits[0]
        self.assertEqual((h["target_id"], h["scan_id"], h["line_id"]), ("T1", "NL-HaNA_1.04.02_8503_0019", "l2"))
        self.assertEqual(h["matched"].lower(), "sillibo")
        self.assertIn("radja van Cambang", h["context"])  # baris sebelum
        self.assertIn("tot regent en bevestigd", h["context"])  # baris sesudah
        self.assertEqual(h["locator"], "NL-HaNA_1.04.02_8503_0019 baris l2")
        self.assertEqual(h["baseline_start"], (10, 20))

    def test_conferral_verbs_are_taken_from_context_only(self):
        h = S.search(self.scans(), [{"id": "T1", "label": "x", "regexes": [r"sillibo"]}])[0]
        self.assertEqual(h["pemberian"], ["DIANGKAT", "DIKUKUHKAN"])

    def test_no_match_gives_no_hits_and_no_invented_rows(self):
        self.assertEqual(S.search(self.scans(), [{"id": "T9", "label": "x", "regexes": [r"mage radia"]}]), [])

    def test_matches_across_a_hyphenated_line_break(self):
        self.put("NL-HaNA_1.04.02_8528_0010.xml", page_xml([("l1", 0, "den radja van Gun„", "1,1"), ("l2", 1, "„ong en Mainiatai", "2,2")]))
        scans = list(P.iter_scans(self.dir))
        hits = S.search(scans, [{"id": "T2", "label": "Goenong", "regexes": [r"gu?o?nong"]}])
        self.assertEqual(len([h for h in hits if h["scan_id"].endswith("8528_0010")]), 1)

    def test_status_is_always_unchecked(self):
        h = S.search(self.scans(), [{"id": "T1", "label": "x", "regexes": [r"sillibo"]}], source_kind="HTR_TANGAN_ARSIP")[0]
        self.assertEqual(h["status"], "BELUM_DIPERIKSA_PENELITI")
        self.assertEqual(h["source_kind"], "HTR_TANGAN_ARSIP")


class TestCsv(Fixture):
    def test_csv_columns_and_roundtrip(self):
        self.put("NL-HaNA_1.04.02_8503_0019.xml", page_xml([("l1", 0, 'Radja "Sillibo" aengestelt, ja', "1,1")]))
        hits = S.search(list(P.iter_scans(self.dir)), [{"id": "T1", "label": "Sillibo", "regexes": [r"sillibo"]}])
        buf = io.StringIO()
        S.write_csv(hits, buf)
        rows = list(csv.DictReader(io.StringIO(buf.getvalue())))
        self.assertEqual(len(rows), 1)
        for col in ("target_id", "label", "scan_id", "inventory", "line_id", "matched", "context", "pemberian", "locator", "source_kind", "status", "keputusan_peneliti"):
            self.assertIn(col, rows[0])
        self.assertEqual(rows[0]["keputusan_peneliti"], "")
        self.assertEqual(rows[0]["pemberian"], "DIANGKAT")
        self.assertIn('"Sillibo"', rows[0]["context"])


class TestTargetsFile(Fixture):
    @staticmethod
    def targets(name):
        import json
        return json.load(open(ROOT / "tools/htr_index" / name, encoding="utf-8"))["targets"]

    def test_all_regexes_compile_and_ids_unique(self):
        import re
        for name in ("targets_celah_1670_1699.json", "targets_regent.json"):
            ts = self.targets(name)
            self.assertEqual(len({t["id"] for t in ts}), len(ts))
            for t in ts:
                self.assertTrue(t["regexes"] and t["label"])
                for r in t["regexes"]:
                    re.compile(r)

    def test_goenong_does_not_match_the_malay_word_for_mountain(self):
        """'goenong' = gunung; kecocokan semu Goenongapij dan Goenong Parang pada ground truth VOC 8497/9052."""
        self.put("NL-HaNA_1.04.02_8497_0364.xml", page_xml([("l1", 0, "stilte na de goenongapij alwaer sij", "1,1"), ("l2", 1, "gereden na den goenong parang", "2,2")]))
        self.put("NL-HaNA_1.04.02_8503_0001.xml", page_xml([("l1", 0, "den radja goenong en radja Mainiatai van Sorkam", "1,1")]))
        t = [x for x in self.targets("targets_celah_1670_1699.json") if x["id"] == "GOENONG_MAINIATAI"]
        hits = S.search(list(P.iter_scans(self.dir)), t)
        self.assertEqual(sorted({h["scan_id"][-9:] for h in hits}), ["8503_0001"])


class TestTxtZip(Fixture):
    """HTR massal Nationaal Archief: satu zip per inventaris, satu .txt per scan (nama memakai backslash pada beberapa zip). Dibaca di memori, tidak diekstrak."""

    def make_zip(self, name, members):
        import zipfile
        p = self.dir / name
        with zipfile.ZipFile(p, "w") as z:
            for n, data in members.items():
                z.writestr(n, data)
        return p

    def test_reads_scans_from_zip_with_backslash_and_slash_names(self):
        z = self.make_zip("8488.zip", {"txt\\NL-HaNA_1.04.02_8488_0412.txt": "regel een\n\n  \nregel twee\n",
                                       "txt/NL-HaNA_1.04.02_8488_0413.txt": "andere pagina\n", "readme.md": "bukan scan"})
        scans = list(P.iter_txt_zip(z))
        self.assertEqual([s["scan_id"] for s in scans], ["NL-HaNA_1.04.02_8488_0412", "NL-HaNA_1.04.02_8488_0413"])
        self.assertEqual([l["text"] for l in scans[0]["lines"]], ["regel een", "regel twee"])
        self.assertEqual((scans[0]["inventory"], scans[0]["scan"]), ("8488", "0412"))
        self.assertEqual(scans[0]["lines"][0]["id"], "L1")
        self.assertIsNone(scans[0]["lines"][0]["baseline_start"])

    def test_oversized_member_and_bad_zip_are_skipped(self):
        big = self.make_zip("9000.zip", {"txt/NL-HaNA_1.04.02_9000_0001.txt": "x" * (P.MAX_TXT_BYTES + 1), "txt/NL-HaNA_1.04.02_9000_0002.txt": "ok\n"})
        self.assertEqual([s["scan_id"][-4:] for s in P.iter_txt_zip(big)], ["0002"])
        bad = self.dir / "1.zip"
        bad.write_bytes(b"bukan zip")
        stats = {}
        self.assertEqual(list(P.iter_txt_zip(bad, stats=stats)), [])
        self.assertEqual(stats["skipped"], 1)

    def test_search_works_on_txt_scans_and_marks_machine_source(self):
        z = self.make_zip("8503.zip", {"txt/NL-HaNA_1.04.02_8503_0019.txt": "wegens den radja van pe„\n„langit en\nRadja Sillibo aengestelt\n"})
        hits = S.search(P.iter_txt_zip(z), [{"id": "T1", "label": "x", "regexes": ["pelangit", "sillibo"]}], source_kind="HTR_MESIN")
        self.assertEqual(sorted(h["matched"] for h in hits), ["pelangit", "sillibo"])
        self.assertTrue(all(h["source_kind"] == "HTR_MESIN" and h["baseline_start"] is None for h in hits))
        buf = io.StringIO()
        S.write_csv(hits, buf)
        self.assertEqual(list(csv.DictReader(io.StringIO(buf.getvalue())))[0]["baseline_x"], "")

    def test_iter_zip_dir_reads_all_and_counts(self):
        self.make_zip("7527.zip", {"txt/NL-HaNA_1.04.02_7527_0001.txt": "a\n"})
        self.make_zip("7528.zip", {"txt/NL-HaNA_1.04.02_7528_0001.txt": "b\n"})
        stats = {}
        scans = list(P.iter_txt_zip_dir(self.dir, stats=stats))
        self.assertEqual(len(scans), 2)
        self.assertEqual(stats, {"read": 2, "skipped": 0, "zips": 2})


class TestTargetPrecision(Fixture):
    """Kecocokan semu yang ditemukan pada 1 juta halaman HTR VOC (10 Des 2026) harus tidak muncul lagi."""

    def hits(self, text, target_id):
        self.put("NL-HaNA_1.04.02_8000_0001.xml", page_xml([("l1", 0, text, "1,1")]))
        ts = [t for t in TestTargetsFile.targets("targets_celah_1670_1699.json") if t["id"] == target_id]
        return S.search(list(P.iter_scans(self.dir)), ts)

    def test_mage_radia_not_magazijn(self):
        self.assertEqual(self.hits("een tot een beter magerazijn gebouwd", "MAGE_RADIA"), [])
        self.assertEqual(len(self.hits("Mage Radia radja d'Ilhier", "MAGE_RADIA")), 1)

    def test_sillibo_needs_radja_not_lampung_pepper(self):
        self.assertEqual(self.hits("Peper van Silliboe palen in Lampong siliboe", "SILLIBO"), [])
        self.assertEqual(len(self.hits("den radja Sillibo ondergebracht", "SILLIBO")), 1)

    def test_gadon_needs_radja_not_javanese_place_names(self):
        self.assertEqual(self.hits("keij patjeth, iilian pasar gadon en Bandjar gadon", "GADON_MANTOGA"), [])
        self.assertEqual(len(self.hits("radja Gadon en Mantoga van Kolang", "GADON_MANTOGA")), 1)  # satu hasil per target per baris


class TestNearRoleAndSummary(Fixture):
    ROLE = ["ra[dj]+i?a\\w{0,2}\\b", "regent\\w*"]

    def scans(self, texts):
        for i, t in enumerate(texts, 1):
            self.put(f"NL-HaNA_1.04.02_8100_{i:04d}.xml", page_xml([("l1", 0, t, "1,1")]))
        return list(P.iter_scans(self.dir))

    def test_near_filter_requires_a_role_word_in_context(self):
        tgt = [{"id": "AH", "label": "Air Haji", "regexes": ["a[yij]{1,2}e?r ?ha[dj]+[ijea]"], "near": self.ROLE}]
        hits = S.search(self.scans(["pepper uit Ayer Hadji geladen", "de radja van Ayer Hadji kwam"]), tgt)
        self.assertEqual([h["scan_id"][-4:] for h in hits], ["0002"])
        self.assertEqual(hits[0]["peran_dekat"], ["radja"])

    def test_target_without_near_is_unfiltered(self):
        tgt = [{"id": "AH", "label": "x", "regexes": ["ayer hadji"]}]
        self.assertEqual(len(S.search(self.scans(["pepper uit Ayer Hadji geladen"]), tgt)), 1)

    def test_estimate_years_from_lines(self):
        scans = self.scans(["Anno 1682 den 5 Junij", "in 1683 en 1682 en 1682", "geen jaartal hier"])
        self.assertEqual(P.estimate_years(scans), (1682, 1682, 1683))
        self.assertIsNone(P.estimate_years([{"lines": [{"text": "geen jaar"}]}]))

    def test_summary_counts_unique_scans_per_target_and_decade(self):
        hits = [{"target_id": "A", "scan_id": "s1", "inventory": "1"}, {"target_id": "A", "scan_id": "s1", "inventory": "1"},
                {"target_id": "A", "scan_id": "s2", "inventory": "2"}, {"target_id": "B", "scan_id": "s3", "inventory": "1"}]
        years = {"1": (1680, 1682, 1684), "2": (1712, 1713, 1715), "3": None}
        rows = S.summarize(hits, years)
        self.assertEqual(rows, [{"target_id": "A", "dekade": "1680", "halaman_unik": 1}, {"target_id": "A", "dekade": "1710", "halaman_unik": 1},
                                {"target_id": "B", "dekade": "1680", "halaman_unik": 1}])


PLACES = {  # id: (contoh positif dengan peran, contoh negatif)
    "BANDA_SAPULUAH": [("den radja van de Sapoulou boabandhaars", "Sapoeloe Boeah Bandar pepper geladen"), ("de regenten der Sapoeloe Boeah Bandar", ""), ("radja Sapulu Buah Banda", "")],
    "AIR_HAJI": [("de radja van Ayer Hadji", "Ayer Hadji pepper"), ("radja Aijer Hadje", ""), ("regent van Ajer Hadjie", "")],
    "BAYANG": [("den radja van Bajang", "Bajang pepper"), ("de regenten der Bayangers", "")],
    "KAMBANG": [("den radja van Cambang", "Cambang pepper"), ("radja Kambangh", "")],
    "SALIDO": [("den radja van Sillida", "Sillida pepper"), ("radja Zillida", ""), ("regenten van Salida", "")],
    "INDRAPURA": [("den radja van Indrapoura", "Indrapoura pepper"), ("de Sulthan van Inderapoura", ""), ("regent Indrapura", "")],
    "PAINAN": [("den radja van Painan", "Painan pepper"), ("radja Paynan", "")],
    "TARUSAN": [("den radja van Troesang", "Troesang pepper"), ("radja Trousang", ""), ("de regenten van Trusan", "")],
    "CINGKUAK": [("den radja van Chinco", "Poulo Chinco pepper"), ("radja Cingkuk", "")],
    "KOTO_TANGAH": [("den radja van Cotatenga", "Cotatenga pepper"), ("de regenten van Koto Tangah", "")],
    "KOLANG_SORKAM": [("den radja van Corlang", "Corlang pepper"), ("radja Coelangh", ""), ("regent van Surcam", ""), ("radja van Sorkam", "")],
}


class TestPlaceTargets(Fixture):
    def targets(self):
        import json
        return {t["id"]: t for t in json.load(open(ROOT / "tools/htr_index/targets_wilayah_selatan.json", encoding="utf-8"))["targets"]}

    def test_every_planned_place_has_a_target(self):
        self.assertEqual(set(PLACES) <= set(self.targets()), True)

    def test_variants_match_with_role_and_not_without(self):
        tg = self.targets()
        for tid, cases in PLACES.items():
            for pos, neg in cases:
                self.put("NL-HaNA_1.04.02_8100_0001.xml", page_xml([("l1", 0, pos, "1,1")]))
                self.assertEqual(len(S.search(list(P.iter_scans(self.dir)), [tg[tid]])), 1, f"{tid}: '{pos}' harus cocok")
                if neg:
                    self.put("NL-HaNA_1.04.02_8100_0001.xml", page_xml([("l1", 0, neg, "1,1")]))
                    self.assertEqual(S.search(list(P.iter_scans(self.dir)), [tg[tid]]), [], f"{tid}: '{neg}' tanpa peran tidak boleh cocok")


class TestPlacePrecision(Fixture):
    """Kecocokan semu yang ditemukan pada HTR VOC wilayah selatan (10 Des 2026), meski ada kata peran di dekatnya."""

    def n(self, tid, text):
        import json
        tg = {t["id"]: t for t in json.load(open(ROOT / "tools/htr_index/targets_wilayah_selatan.json", encoding="utf-8"))["targets"]}
        self.put("NL-HaNA_1.04.02_8100_0001.xml", page_xml([("l1", 0, text, "1,1")]))
        return len(S.search(list(P.iter_scans(self.dir)), [tg[tid]]))

    def test_klang_and_kelang_are_not_kolang(self):
        for w in ("klang", "Kelang", "clang"):
            self.assertEqual(self.n("KOLANG_SORKAM", f"den radja van {w} aangekomen"), 0, w)
        for w in ("Corlangh", "Coelang", "Kolang", "Quelangh"):
            self.assertEqual(self.n("KOLANG_SORKAM", f"den radja van {w} aangekomen"), 1, w)

    def test_kamang_is_not_kambang(self):
        self.assertEqual(self.n("KAMBANG", "den radja van Kamang kwam"), 0)
        self.assertEqual(self.n("KAMBANG", "den radja van Kambangh kwam"), 1)

    def test_salit_is_not_salido(self):
        self.assertEqual(self.n("SALIDO", "den radja salit kwam"), 0)

    def test_painan_spelling_variants_in_htr(self):
        for w in ("Painan", "Paynan", "Painam", "Peynan", "Paijnan"):
            self.assertEqual(self.n("PAINAN", f"den radja van {w} kwam"), 1, w)
        self.assertEqual(self.n("PAINAN", "den radja Elias Pain kwam"), 0)


if __name__ == "__main__":
    unittest.main()
