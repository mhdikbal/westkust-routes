"""Lapisan `reading_markers` di viz_data (jembatan bacaan ranji ke sumbu waktu). Rencana: docs/plan-jembatan-bacaan-ranji-linimasa.md.
Penanda diturunkan dari baris CSV bacaan apa adanya; TIDAK ditulis ke linimasa_events.csv. Hanya gejala, tanpa klaim identitas.
python3 -B -m unittest tests.test_adat_viz_reading_markers -v. Hanya membaca data terlacak."""
import csv, hashlib, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_viz import export_viz as X  # noqa: E402

AT = ROOT / "data/research/adat_tree"
SOURCES = ["padang_offices_1666_1697", "padang_offices_1698_1715", "coastal_head_successions_1666_1715",
           "indrapura_1693_1699_gm", "padang_office_successions"]
FORBIDDEN_KEYS = {"same_person", "identity", "score", "skor", "bobot", "weight", "peringkat", "confirmed"}
FORBIDDEN_WORDS = re.compile(r"terbukti|dikonfirmasi|membuktikan|aturan terbukti|skor|peringkat", re.I)
PATTERN_GROUP = "POLA_LINTAS_DUA_TEMPAT"
PATTERN_STATUS = "gejala, belum uji"
PATTERN_ROWS = {  # baris tabel docs/lintas-dua-tempat.jpg -> id penanda anggota
    "Indrapura 1692": ["CH017", "PQ111"],
    "Padang 1700": ["PO005", "PO006", "PS02"],
    "Padang 1698": ["PO002"],
    "Padang 1689": ["PQ100", "PQ102"],
    "Padang 1701": ["PO008"],
}


def _n(s):
    return re.sub(r"\s+", "", s).replace("­", "").lower()


def _rows(name):
    with open(AT / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class ReadingMarkers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = X.build()
        cls.m = cls.v.get("reading_markers")
        cls.by_id = {x["id"]: x for x in (cls.m or [])}
        cls.src = {name: _rows(name) for name in SOURCES}

    def test_layer_exists(self):
        self.assertIsInstance(self.m, list)
        self.assertTrue(self.m)

    def test_count_and_ids_match_source_rows(self):
        ids = [r["id"] for rows in self.src.values() for r in rows]
        self.assertEqual(len(ids), len(set(ids)), "id sumber tidak unik lintas CSV")
        self.assertEqual(sorted(self.by_id), sorted(ids))
        self.assertEqual(len(self.m), len(ids))

    def test_fields_and_values_preserved_from_csv(self):
        for name, rows in self.src.items():
            for r in rows:
                x = self.by_id[r["id"]]
                self.assertEqual(x["source_csv"], f"{name}.csv", r["id"])
                self.assertEqual(x["layer"], "BACAAN_RANJI", r["id"])
                self.assertEqual(x["year"], int(r["year"]), r["id"])
                self.assertEqual(x["status"], r["status"], r["id"])
                self.assertEqual(x["quote"], r["quote"], r["id"])
                self.assertEqual(x["caveat"], r["caveat"], r["id"])
                for k in ("quote", "caveat", "status"):
                    self.assertTrue(x[k].strip(), (r["id"], k))
                loc = x["locator"]
                for k in ("file", "line_start", "line_end"):
                    self.assertIn(k, loc, r["id"])
                if "file" in r:
                    self.assertEqual((loc["file"], loc["line_start"], loc["line_end"]), (r["file"], int(r["line_start"]), int(r["line_end"])), r["id"])
                else:  # padang_office_successions: locator "berkas:awal-akhir"
                    f, rng = r["locator"].rsplit(":", 1)
                    a, b = rng.split("-")
                    self.assertEqual((loc["file"], loc["line_start"], loc["line_end"]), (f, int(a), int(b)), r["id"])

    def test_quote_present_at_locator(self):
        for x in self.m:
            p = ROOT / x["locator"]["file"]
            if not p.exists():
                self.skipTest(f"korpus tidak ada: {x['locator']['file']}")
            L = p.read_text(encoding="utf-8").split("\n")
            a, b = x["locator"]["line_start"], x["locator"]["line_end"]
            self.assertIn(_n(x["quote"])[:60], _n(" ".join(L[max(0, a - 3):b + 2])), x["id"])

    def test_no_identity_or_score_keys_and_no_forbidden_words(self):
        for x in self.m:
            self.assertFalse(FORBIDDEN_KEYS & {k.lower() for k in x}, x["id"])
            for k in ("label", "place"):
                self.assertFalse(FORBIDDEN_WORDS.search(x.get(k, "")), (x["id"], k))

    def test_links_only_by_locator_overlap_and_never_period_match(self):
        seed = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
        ev = {h["holder_id"]: [(e["locator"]["file"], int(e["locator"]["line_start"]), int(e["locator"]["line_end"])) for e in h.get("evidence") or []] for h in seed["holders"]}
        for x in self.m:
            for ln in x.get("holder_links", []):
                self.assertEqual(ln["basis"], "TUMPANG_LOKATOR", x["id"])
                a, b, f = x["locator"]["line_start"], x["locator"]["line_end"], x["locator"]["file"]
                self.assertTrue(any(ff == f and s <= b and a <= e for ff, s, e in ev[ln["holder_id"].removeprefix("H:") if ln["holder_id"].removeprefix("H:") in ev else ln["holder_id"]]),
                                (x["id"], ln["holder_id"]))
        for rec in self.v["timeline_links"].values():
            self.assertEqual(rec["basis"], "KECOCOKAN_PERIODE")

    def test_editor_notes_keep_their_own_status(self):
        n_src = sum(1 for rows in self.src.values() for r in rows if r["status"] == "CATATAN_EDITOR")
        self.assertEqual(sum(1 for x in self.m if x["status"] == "CATATAN_EDITOR"), n_src)
        self.assertGreater(n_src, 0)

    def test_linimasa_events_csv_untouched(self):
        raw = (ROOT / "data/research/linimasa_events.csv").read_text(encoding="utf-8")
        self.assertEqual(len(list(csv.DictReader(raw.splitlines()))), 333)   # +10 Aceh, +17 HTR, +11 Track 2 Indrapura-Kerinci GM
        self.assertNotIn("BACAAN_RANJI", raw)
        self.assertEqual(len(self.v["timeline"] and [e for l in self.v["timeline"].values() for e in l]), 333)

    def test_pattern_group_is_exactly_the_five_rows(self):
        members = {x["id"] for x in self.m if x.get("pattern_group") == PATTERN_GROUP}
        expected = {i for ids in PATTERN_ROWS.values() for i in ids}
        self.assertEqual(members, expected)
        for x in self.m:
            if x.get("pattern_group"):
                self.assertEqual(x["pattern_status"], PATTERN_STATUS, x["id"])
                self.assertIn("pattern_row", x, x["id"])
        got = {}
        for x in self.m:
            if x.get("pattern_group"):
                got.setdefault(x["pattern_row"], []).append(x["id"])
        self.assertEqual({k: sorted(v) for k, v in got.items()}, {k: sorted(v) for k, v in PATTERN_ROWS.items()})
        for x in self.m:
            if not x.get("pattern_group"):
                self.assertNotIn("pattern_status", x, x["id"])

    def test_pattern_wording_is_symptom_not_rule(self):
        for x in self.m:
            if x.get("pattern_group"):
                self.assertFalse(FORBIDDEN_WORDS.search(json.dumps({k: v for k, v in x.items() if k not in ("quote", "caveat")}, ensure_ascii=False)), x["id"])

    def test_deterministic_and_matches_tracked_file(self):
        self.assertEqual(X.dumps(X.build()), X.dumps(self.v))
        tracked = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))
        self.assertEqual(tracked.get("reading_markers"), self.m)


if __name__ == "__main__":
    unittest.main()
