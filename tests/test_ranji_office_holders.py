"""Pemegang jabatan KOLEKTIF 1700-1790 di benih, dari lapisan turunan office_statements dan place_attributions (algoritma office_place.py).
Satu pemegang = satu (kelas jabatan, tempat kedudukan, tahun); ia BUKAN satu orang. Hanya kedudukan berkeyakinan tinggi atau sedang, bukan baris kerabat,
dan hanya lima kelas (penghulu, regent, mantri; panglima dan bendahara hanya di Padang). Tanpa sisi kerabat, tanpa penyatuan.
python3 -B -m unittest tests.test_ranji_office_holders -v"""
import collections, csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_office_holders_1700_1790 as M  # noqa: E402

AT = ROOT / "data/research/adat_tree"
SEED = AT / "adat_tree_seed.json"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|pasti|skor|peringkat|orang yang sama|identik", re.I)
TITLE = {"PENGHULU": "TITLE:PENGHULU_PONGLOU", "REGENT": "TITLE:REGENT", "MANTRI": "TITLE:MANTRI", "PANGLIMA": "TITLE:PANGLIMA_RADJA_PADANG", "BENDAHARA": "TITLE:BENDAHARA"}


def _csv(n):
    with open(AT / n, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def expected_groups():
    pa = collections.defaultdict(list)
    for a in _csv("place_attributions_1700_1790.csv"):
        pa[(a["source_csv"], a["row_id"])].append(a)
    g = collections.defaultdict(list)
    for o in _csv("office_statements_1700_1790.csv"):
        if o["relative"] == "YA" or o["unclassified"] == "YA":
            continue
        for a in pa[(o["source_csv"], o["row_id"])]:
            if a["scope"] != "SEAT" or a["confidence"] not in ("HIGH", "MEDIUM"):
                continue
            for c in o["classes"].split("|"):
                if c in TITLE and (c in ("PENGHULU", "REGENT", "MANTRI") or a["place_id"] == "PLACE:PADANG"):
                    g[(c, a["place_id"], o["year"])].append(o["id"])
    return g


class OfficeHolders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.tl = {x["title_line_id"]: x for x in cls.seed["title_lines"]}
        cls.specs = M.build_specs()
        cls.exp = expected_groups()

    def test_schema_validates(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_three_new_title_lines(self):
        for tid, layer in (("TITLE:PENGHULU_PONGLOU", "LOCAL_GELAR"), ("TITLE:MANTRI", "LOCAL_GELAR"), ("TITLE:REGENT", "L1_VOC_EXONYM")):
            t = self.tl[tid]
            self.assertEqual(t["layer"], layer)
            self.assertIs(t["individual_identity_claimed"], False)
            self.assertIs(t.get("multi_polity"), True)
        self.assertEqual(self.tl["TITLE:REGENT"].get("exonym_candidate_of"), ["TITLE:PENGHULU_PONGLOU"])  # 'ponglous ofte mederegenten' (PO016, PO035): usulan, bukan penyatuan
        self.assertNotIn("exonym_of", self.tl["TITLE:REGENT"])

    def test_groups_match_independent_recomputation(self):
        got = {(s["cls"], s["place_id"], s["year"]): sorted(s["statements"]) for s in self.specs}
        self.assertEqual(got, {k: sorted(set(v)) for k, v in self.exp.items()})  # satu pernyataan bisa punya beberapa atribusi SEAT untuk tempat yang sama
        self.assertGreater(len(self.specs), 50)
        self.assertEqual(len({s["holder_id"] for s in self.specs}), len(self.specs))
        self.assertTrue(all(s["holder_id"].startswith("H:KOLEKTIF_") for s in self.specs))

    def test_only_reliable_seats_padang_only_for_panglima_and_bendahara(self):
        for s in self.specs:
            if s["cls"] in ("PANGLIMA", "BENDAHARA"):
                self.assertEqual(s["place_id"], "PLACE:PADANG")
            self.assertGreaterEqual(int(s["year"]), 1700)

    def test_holder_fields_and_evidence(self):
        for s in self.specs:
            h = self.h[s["holder_id"]]
            self.assertEqual(h["holder_kind"], "TITLED_AT_TIME")
            self.assertEqual(h["title_line_id"], TITLE[s["cls"]])
            self.assertEqual(h["period"], s["year"])
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertEqual(len(h["evidence"]), len(s["statements"]))
            n = h["note"].lower()
            for k in ("bukan satu orang", "tidak ditautkan", "kedudukan", "algoritma"):
                self.assertIn(k, n, s["holder_id"])
            self.assertFalse(FORBIDDEN.search(h["note"]), s["holder_id"])
            for e in h["evidence"]:
                L = (ROOT / e["locator"]["file"]).read_text(encoding="utf-8").split("\n")
                seg = re.sub(r"\s+", "", " ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])).lower()
                self.assertIn(re.sub(r"\s+", "", e["quote"]).lower(), seg, s["holder_id"])

    def test_regent_is_flagged_as_voc_term_and_editor_notes_are_flagged(self):
        for s in self.specs:
            n = self.h[s["holder_id"]]["note"].lower()
            if s["cls"] == "REGENT":
                self.assertIn("istilah voc (l1)", n)
            if any(st["status"] == "CATATAN_EDITOR" for st in s["rows"]):
                self.assertIn("catatan editor", n)

    def test_no_kin_edges_added(self):
        self.assertEqual(len(self.seed["kin_edges"]), 56)  # modul ini tidak menambah sisi kerabat

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)

    def test_collective_source_forms_unique_and_ocr_clean(self):
        seen = {}
        for s in self.specs:
            h = self.h[s["holder_id"]]
            sf = h["source_form"]
            for bad in ("penghu/us", "pangUma", "depanglima", "tweepenghutus", "Vlakan"):
                self.assertNotIn(bad, sf, s["holder_id"])
            key = (s["place_id"], s["year"], sf)
            self.assertNotIn(key, seen, f"duplikat label kolektif: {key}")
            seen[key] = s["holder_id"]


if __name__ == "__main__":
    unittest.main()
