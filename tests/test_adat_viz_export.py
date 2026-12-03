"""Kontrak ekspor data visualisasi pohon adat (P0). Ekspor dibaca oleh prototipe three.js di tools/adat_viz/.
python3 -B -m unittest tests.test_adat_viz_export -v. Hanya membaca data terlacak."""
import json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_viz import export_viz as X  # noqa: E402

SEED = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))


class VizExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = X.build()
        cls.h = {x["id"]: x for x in cls.v["holders"]}
        cls.t = {x["id"]: x for x in cls.v["title_lines"]}
        cls.e = cls.v["edges"]

    def test_deterministic_and_matches_tracked_file(self):
        self.assertEqual(X.dumps(X.build()), X.dumps(self.v))
        tracked = ROOT / "tools/adat_viz/data/viz_data.json"
        self.assertEqual(tracked.read_text(encoding="utf-8"), X.dumps(self.v))

    def test_every_seed_holder_and_title_line_exported_once(self):
        self.assertEqual(sorted(self.h), sorted(x["holder_id"] for x in SEED["holders"]))
        self.assertEqual(sorted(self.t), sorted(x["title_line_id"] for x in SEED["title_lines"]))

    def test_no_confirmed_identity_anywhere(self):
        self.assertNotIn("CONFIRMED", X.dumps(self.v).replace("NOT_CONFIRMED", ""))
        self.assertTrue(all(x["identity_status"] == "UNRESOLVED" for x in self.v["holders"]))
        self.assertIn("bukan identitas", self.v["notice"].lower())

    def test_every_title_line_has_a_layout_group(self):
        groups = {g["id"] for g in self.v["groups"]}
        for x in self.v["title_lines"]:
            self.assertIn(x["group"], groups, x["id"])

    def test_time_is_vertical_and_positions_unique(self):
        ys = sorted((x["period"][0], x["y"]) for x in self.v["holders"])
        for (y1, p1), (y2, p2) in zip(ys, ys[1:]):
            if y1 < y2:
                self.assertLess(p1, p2)
        pos = [(round(x["x"], 3), round(x["y"], 3), round(x["z"], 3)) for x in self.v["holders"]]
        self.assertEqual(len(pos), len(set(pos)))
        self.assertLessEqual(self.v["years"]["min"], min(x["period"][0] for x in self.v["holders"]))

    def test_exonym_layer_is_separate_plane(self):
        zs_l1 = {x["z"] for x in self.v["title_lines"] if x["layer"] == "L1_VOC_EXONYM"}
        zs_local = {x["z"] for x in self.v["title_lines"] if x["layer"] == "LOCAL_GELAR"}
        self.assertTrue(zs_l1 and zs_local and not (zs_l1 & zs_local))

    def test_kin_edges_carry_evidence_and_valid_endpoints(self):
        ids = set(self.h) | set(self.t)
        kin = [x for x in self.e if x["type"] == "KIN"]
        self.assertEqual(len(kin), len(SEED["kin_edges"]))
        for x in self.e:
            self.assertIn(x["from"], ids, x["id"]); self.assertIn(x["to"], ids, x["id"])
        for x in kin:
            self.assertTrue(x["quote"] and x["locator"]["volume"] and x["locator"]["line_start"], x["id"])
            self.assertIn(x["confidence"], ("HIGH", "MEDIUM", "LOW"))

    def test_alias_candidate_and_exonym_edges(self):
        pairs = {(x["type"], x["from"], x["to"]) for x in self.e}
        self.assertIn(("ALIAS", "H:SULTAN_SAMPORNA_1663", "TITLE:RADJA_CARBOU"), pairs)
        self.assertIn(("ALIAS", "H:ARDIMANTCHIE_1680", "TITLE:KEYSER_MINANCABO"), pairs)
        self.assertIn(("EXONYM_OF", "TITLE:RADJA_CARBOU", "TITLE:SAMPORNA"), pairs)
        self.assertIn(("EXONYM_CANDIDATE", "TITLE:KEYSER_MINANCABO", "TITLE:JANG_DE_PERTUAN"), pairs)
        cand = [x for x in self.e if x["type"] == "CANDIDATE_SAME_HOLDER"]
        self.assertEqual(len(cand), len(SEED["holder_links"]))
        self.assertTrue(all(x["status"] == "CANDIDATE" for x in cand))

    def test_evidence_locators_are_copied_verbatim(self):
        src = {x["holder_id"]: x for x in SEED["holders"]}
        for hid, x in self.h.items():
            self.assertEqual([e["quote"] for e in x["evidence"]], [e["quote"] for e in src[hid].get("evidence", [])])

    def test_secondary_claims_exported_and_linked(self):
        sc = self.v["secondary"]
        self.assertEqual(sc["sources"]["WELLS1976"]["source_type"], "SEKUNDER")
        ids = set(self.h) | set(self.t) | {x["id"] for x in self.e} | {p["id"] for p in self.v["place_notes"]}
        for c in sc["claims"]:
            self.assertFalse(c["identity_confirmed"])
            for i in c["links"]:
                self.assertIn(i, ids, (c["claim_id"], i))
        self.assertIn("W-1676-RAJA-ALAM-CONTEST", sc["by_id"]["H:KEYSER_LAMA_1679"])

    def test_researcher_gloss_ahmad_syah_on_title_line(self):
        g = self.t["TITLE:ACHMET_CHIA_MINANGKABAU"]["researcher_gloss"]
        self.assertIn("Ahmad Syah", g["gloss"])
        self.assertEqual(g["status"], "HYPOTHESIS_RESEARCHER")

    def test_roster_attestation_layer(self):
        import csv
        rows = list(csv.DictReader(open(ROOT / "data/research/adat_tree/roster_attestations.csv", encoding="utf-8")))
        keep = [r for r in rows if r["region"] in ("WESTCOAST", "INLAND")]
        at = self.v["attestations"]
        self.assertEqual(len(at), len(keep))
        groups = {g["id"] for g in self.v["groups"]}
        for a in at:
            self.assertIn(a["group"], groups, a["id"])
            self.assertTrue(a["quote"] and a["locator"]["volume"] and a["locator"]["line_start"])
            self.assertEqual(a["y"], a["year"] - self.v["years"]["min"])
            self.assertGreater(a["z"], self.v["layout"]["z_local"])  # bidang atestasi di depan gelar lokal
        names = " ".join(a["actor"] + " " + a["quote"] for a in at)
        for pat in ("Tanckas", "Ahhmadschaah"):
            self.assertIn(pat, names)
        self.assertLessEqual(self.v["years"]["min"], min(a["year"] for a in at))
        pos = [(a["x"], a["y"], a["z"]) for a in at]
        self.assertEqual(len(pos), len(set(pos)))

    def test_places_every_node_has_a_place(self):
        pl = {p["id"]: p for p in self.v["places"]}
        for pid in ("PLACE:PADANG", "PLACE:COTTATENGA", "PLACE:PRIAMAN", "PLACE:TIKU", "PLACE:PAINAN", "PLACE:SILLIDA", "PLACE:BONGA_PASSAN",
                    "PLACE:INDRAPURA", "PLACE:MENJUTA", "PLACE:BAYANG", "PLACE:TARUSAN", "PLACE:SUNGAI_PAGU", "PLACE:BAROS", "PLACE:MINANGKABAU", "PLACE:UMUM"):
            self.assertIn(pid, pl)
        for x in list(self.v["attestations"]) + list(self.v["holders"]):
            self.assertIn(x["place_id"], pl, x["id"])
        for p in pl.values():
            self.assertEqual(p["n_attestations"], sum(1 for a in self.v["attestations"] if a["place_id"] == p["id"]))
            self.assertEqual(p["n_holders"], sum(1 for h in self.v["holders"] if h["place_id"] == p["id"]))
        self.assertGreaterEqual(sum(p["n_attestations"] for p in pl.values() if p["id"] != "PLACE:UMUM"), 500)  # sebagian besar atestasi punya tempat

    def test_places_key_rulers_land_in_expected_places(self):
        at = self.v["attestations"]
        where = lambda pat: {a["place_id"] for a in at if re.search(pat, a["actor"], re.I)}
        self.assertIn("PLACE:SILLIDA", where(r"si(?:ry|rre|re)\s*nar"))
        self.assertIn("PLACE:COTTATENGA", where(r"poet[iy]"))
        self.assertIn("PLACE:MENJUTA", where(r"radja adil"))
        self.assertIn("PLACE:PADANG", where(r"panglima radja"))
        self.assertIn("PLACE:PRIAMAN", where(r"tanckas"))
        self.assertIn("PLACE:INDRAPURA", where(r"mah?[ao]?metch?s?i?a"))
        self.assertEqual(self.h["H:POETI_1677"]["place_id"], "PLACE:COTTATENGA")
        self.assertEqual(self.h["H:ARDIMANTCHIE_1680"]["place_id"], "PLACE:PADANG")

    def test_place_glosses_are_researcher_hypotheses_with_wells(self):
        pl = {p["id"]: p for p in self.v["places"]}
        self.assertIn("Koto Tangah", pl["PLACE:COTTATENGA"]["gloss"]); self.assertEqual(pl["PLACE:COTTATENGA"]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("Bungo Pasang", pl["PLACE:BONGA_PASSAN"]["gloss"])
        self.assertIn("Paijnang (CD2)", pl["PLACE:PAINAN"]["variants"])
        by = self.v["secondary"]["by_id"]
        self.assertIn("W70-KOTA-TENGAH-COLLUSION", by["PLACE:COTTATENGA"])
        self.assertIn("W-SRI-NARA-BUNGA-PASANG", by["PLACE:BONGA_PASSAN"])
        self.assertTrue(all(p["identity_status"] == "NOT_APPLICABLE" for p in pl.values()) if "identity_status" in next(iter(pl.values())) else True)

    def test_relation_phrases_exported_for_attestations(self):
        n = sum(1 for a in self.v["attestations"] if a["relation_phrase"].strip())
        self.assertGreaterEqual(n, 450)

    def test_size_budget(self):
        self.assertLess(len(X.dumps(self.v).encode("utf-8")), 1_500_000)


if __name__ == "__main__":
    unittest.main()
