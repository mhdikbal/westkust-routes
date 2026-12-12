"""Kambang dan Air Haji sebagai bagian Bandar X (penetapan peneliti = hipotesis, bukan temuan sumber) dan empat pemegang dari Tugas 38.
Hanya sebutan 'Radja <tempat>' dan Maharadja Lelo yang menjadi pemegang; penjaga pos, garnisun, dan daftar tidak dijadikan pemegang.
python3 -B -m unittest tests.test_ranji_wilayah_holders -v"""
import csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402
from adat_tree import add_wilayah_1655_1715 as M  # noqa: E402
from adat_viz import export_viz as X  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
CSV = ROOT / "data/research/adat_tree/wilayah_1660_1790_statements.csv"
FORBIDDEN = re.compile(r"terbukti|dikonfirmasi|membuktikan|skor|peringkat|orang yang sama|identik", re.I)


class WilayahHolders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.seed["holders"]}
        cls.rows = {r["id"]: r for r in csv.DictReader(open(CSV, newline="", encoding="utf-8"))}

    def test_schema_validates(self):
        errs = S.validate(self.seed)
        self.assertEqual(errs, [], errs[:5])

    def test_six_holders_from_task_38_rows(self):
        self.assertEqual(len(M.HOLDERS), 6)
        self.assertEqual(sorted(r for s in M.HOLDERS for r in s["rows"]), ["WL012", "WL015", "WL019", "WL039", "WL040", "WL062"])
        for s in M.HOLDERS:
            h = self.h[s["holder_id"]]
            rs = [self.rows[r] for r in s["rows"]]
            if s.get("quote"):  # Radja Cambang: nama ada di dalam kolom daftar pada CSV; kutipan dipersempit, tahun mengikuti volume (tidak tertulis)
                self.assertEqual({r["year"] for r in rs}, {"TIDAK_TERLIHAT"})
                self.assertIn(s["source_form"], rs[0]["form_as_written"])
                self.assertIn(re.sub(r"\s+", "", s["quote"]).lower(), re.sub(r"\s+", "", rs[0]["quote"]).lower())
                self.assertIn("tahun tidak tertulis", h["note"].lower())
            else:
                self.assertEqual({r["year"] for r in rs}, {str(s["year"])})
                self.assertEqual({r["form_as_written"] for r in rs}, {s["source_form"]})
            self.assertEqual(h["period"], str(s["year"]))
            self.assertEqual(h["polity"], "BANDAR_X")
            self.assertEqual(h["holder_kind"], "NAMED_UNBOUND")
            self.assertIsNone(h.get("title_line_id"))
            self.assertEqual(h["identity_status"], "UNRESOLVED")
            self.assertEqual(h["source_form"], s["source_form"])
            self.assertTrue(h["evidence"] and all(e["quote"].strip() for e in h["evidence"]))
            nz = lambda t: re.sub(r"\s+", "", t).replace("­", "").lower()
            for e, r in zip(h["evidence"], rs):
                if not s.get("quote"):
                    self.assertEqual(nz(e["quote"]), nz(r["quote"]), r["id"])
                L = (ROOT / e["locator"]["file"]).read_text(encoding="utf-8").split("\n")
                seg = re.sub(r"\s+", "", " ".join(L[e["locator"]["line_start"] - 1:e["locator"]["line_end"]])).lower()
                self.assertIn(re.sub(r"\s+", "", e["quote"]).lower(), seg, r["id"])

    def test_researcher_decision_is_labelled_hypothesis_with_counter_evidence(self):
        for s in M.HOLDERS:
            n = self.h[s["holder_id"]]["note"].lower()
            self.assertIn("tidak ditautkan", n)
            self.assertFalse(FORBIDDEN.search(n))
            if s["place_hint"] in ("Air Haji", "Airhadji", "Ayer Hadja", "Cambang"):
                self.assertIn("bagian dari bandar x", n)
                self.assertIn("hipotesis peneliti", n)
                self.assertIn("bukan temuan sumber", n)
                self.assertIn("catatan sumber", n)  # 1702 membedakan Ayer Hadje dari Sapouloboabandaars; catatan editor 1675

    def test_porous_polity_note_for_radja_cambang(self):
        n = self.h["H:RADJA_CAMBANG_BANDAR_X_1663"]["note"].lower()
        self.assertIn("batancapas", n)
        self.assertIn("sillida", n)
        self.assertIn("polity hanya penunjuk", n)  # tidak ada batas polity tertutup
        self.assertEqual(self.h["H:RADJA_CAMBANG_BANDAR_X_1663"]["period"], "1663")
        self.assertEqual(self.h["H:RADJA_CAMBANG_BANDAR_X_1667"]["period"], "1667")
        self.assertIn("raetsheeren", self.h["H:RADJA_CAMBANG_BANDAR_X_1667"]["note"].lower())

    def test_no_non_persons_became_holders(self):
        for rid in ("WL013", "WL016", "WL017", "WL020", "WL022", "WL007", "WL003"):
            for s in M.HOLDERS:
                self.assertNotIn(rid, s["rows"])

    def test_spelling_variants_route_to_bandar_x(self):
        pat = next(p for p in X.PLACE_DEFS if p[0] == "PLACE:BANDAR_X")[2]
        for t in ("Ayer Hadja", "Airhadji", "Aijer Hadje", "Ayerhadje", "Air Hadji", "Ajer Hadji", "Kambang", "Cambang", "Radja Cambang"):
            self.assertTrue(re.search(pat, t, re.I), t)
        for t in ("Padang", "Salida", "Indrapoura", "Bandar Calipha"):
            self.assertFalse(re.search(pat, t, re.I), t)

    def test_existing_seats_untouched(self):
        ids = {s["seat_id"] for s in self.seed["seats"]}
        self.assertIn("SEAT:BANDAR_X:KAMBANG", ids)
        self.assertIn("SEAT:BANDAR_X:AIR_HAJI", ids)
        self.assertEqual(len(self.seed["kin_edges"]), 49)  # 36 lama + 7 dari add_kin_1700_1790 (modul pemegang ini tidak menambah sisi)

    def test_apply_is_idempotent(self):
        before = SEED.read_text(encoding="utf-8")
        self.assertEqual(M.apply(before), before)


if __name__ == "__main__":
    unittest.main()
