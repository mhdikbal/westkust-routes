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
        self.assertEqual(sorted(self.h), sorted(x["holder_id"] for x in SEED["holders"] if x["holder_kind"] != "EUROPEAN_BESTOWED"))   # pejabat VOC (EUROPEAN_BESTOWED) tidak di pohon; lihat voc_excluded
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

    def test_cluster_layout_places_have_slots_and_every_node_has_cluster_coords(self):
        order = [p["id"] for p in sorted(self.v["places"], key=lambda p: p["slot_x"])]
        # urutan utara ke selatan pesisir: Barus, Tiku, Priaman, Padang, ..., Painan, Sillida, ..., Indrapura, Menjuta
        for a, b in (("PLACE:BAROS", "PLACE:TIKU"), ("PLACE:TIKU", "PLACE:PRIAMAN"), ("PLACE:PRIAMAN", "PLACE:PADANG"), ("PLACE:PADANG", "PLACE:PAINAN"),
                     ("PLACE:PAINAN", "PLACE:SILLIDA"), ("PLACE:SILLIDA", "PLACE:INDRAPURA"), ("PLACE:INDRAPURA", "PLACE:MENJUTA")):
            self.assertLess(order.index(a), order.index(b), (a, b))
        pl = {p["id"]: p for p in self.v["places"]}
        self.assertLess(pl["PLACE:SUNGAI_PAGU"]["lane_z"], pl["PLACE:PAINAN"]["lane_z"])      # pedalaman di belakang jalur pesisir
        self.assertLess(pl["PLACE:MINANGKABAU"]["lane_z"], pl["PLACE:PAINAN"]["lane_z"])
        self.assertGreater(pl["PLACE:UMUM"]["slot_x"], max(p["slot_x"] for p in self.v["places"] if p["id"] != "PLACE:UMUM"))
        pos = set()
        for x in list(self.v["attestations"]) + list(self.v["holders"]):
            c = x["cluster"]
            want = x["y"] if "year" in x else x["period"][0] - self.v["years"]["min"]
            self.assertAlmostEqual(c["y"], want, places=3)
            key = (round(c["x"], 3), round(c["y"], 3), round(c["z"], 3))
            self.assertNotIn(key, pos, x["id"]); pos.add(key)
            p = pl[x["place_id"]]
            self.assertLessEqual(abs(c["x"] - p["slot_x"]), 4.5, x["id"])     # anggota tetap dalam klaster tempatnya
            self.assertLessEqual(abs(c["z"] - p["lane_z"]), 4.5, x["id"])

    def test_cluster_cards_one_per_place_year(self):
        cards = self.v["cluster_cards"]
        keys = [(c["place_id"], c["year"]) for c in cards]
        self.assertEqual(len(keys), len(set(keys)))
        total = sum(c["n"] for c in cards)
        self.assertEqual(total, len(self.v["attestations"]) + sum(1 for h in self.v["holders"]))
        c = next(x for x in cards if x["place_id"] == "PLACE:SILLIDA" and x["year"] == 1680)
        self.assertGreaterEqual(c["n"], 2)
        self.assertTrue(all(i in {a["id"] for a in self.v["attestations"]} | set(self.h) for i in c["ids"]))
        self.assertLessEqual(len(c["names"]), 6)

    def test_political_relations_attached_and_summarised(self):
        pol = [a for a in self.v["attestations"] if a.get("pol")]
        self.assertGreaterEqual(len(pol), 400)
        for a in pol:
            self.assertIn(a["pol"]["polity"], ("ACEH", "VOC", "MINANGKABAU_KING", "SUNGAI_PAGU", "BANDA_X", "INDRAPURA", "PADANG_LOCAL", "PRIAMAN_LOCAL",
                                               "PAINAN_LOCAL", "TIKU_LOCAL", "OTHER_LOCAL", "JAMBI", "BANTEN", "OTHER", "NONE"))
            self.assertEqual(a["pol"]["political"], a["pol"]["relation_class"] in ("SUBORDINATION", "OVERLORDSHIP_TRIBUTE", "APPOINTMENT_REPRESENTATION", "ALLIANCE_AGREEMENT", "HOSTILITY_CONFLICT"))
        ps = self.v["political_summary"]
        self.assertEqual([x["period"] for x in ps["periods"]], ["<1660", "1660-1663", "1664-1669", "1670-1681"])
        first, second = ps["periods"][0], ps["periods"][1]
        self.assertGreater(first["aceh_share"], 0.7)
        self.assertLess(second["aceh_share"], first["aceh_share"])
        self.assertGreater(second["voc_political"], first["voc_political"])
        self.assertIn("hipotesis", ps["note"].lower())
        self.assertIn("1664", ps["caveats"][0])                 # surat 1664 mendominasi hitungan Aceh periode 1664-1669
        self.assertEqual(sum(x["n_political"] for x in ps["periods"]), sum(1 for a in pol if a["pol"]["political"]))

    def test_polity_anchors_for_cluster_lines(self):
        an = {a["polity"]: a for a in self.v["polity_anchors"]}
        for k in ("ACEH", "VOC", "MINANGKABAU_KING", "SUNGAI_PAGU", "BANDA_X", "INDRAPURA", "OTHER"):
            self.assertIn(k, an)
        self.assertLess(an["ACEH"]["x"], 0)                                    # Aceh di utara (kiri) pesisir
        self.assertGreater(an["VOC"]["z"], 0)                                  # VOC di depan jalur pesisir
        pl = {p["id"]: p for p in self.v["places"]}
        self.assertEqual(an["SUNGAI_PAGU"]["x"], pl["PLACE:SUNGAI_PAGU"]["slot_x"])
        self.assertEqual(an["MINANGKABAU_KING"]["x"], pl["PLACE:MINANGKABAU"]["slot_x"])

    def test_place_trace_fixes_pattern_gaps_and_adds_new_places(self):
        at = {a["id"]: a for a in self.v["attestations"]}
        self.assertEqual(at["R2-1664-062"]["place_id"], "PLACE:MENJUTA")      # 'Majuta' (ejaan tanpa tt) tadinya jatuh ke tak tentu
        self.assertEqual(at["R4-1669-17"]["place_id"], "PLACE:TIKU")          # 'Tykou sampai Passaman'
        pl = {p["id"]: p for p in self.v["places"]}
        for pid in ("PLACE:PAUH", "PLACE:PASAMAN", "PLACE:ULAKAN", "PLACE:LUAR"):
            self.assertIn(pid, pl)
        self.assertGreaterEqual(pl["PLACE:PAUH"]["n_attestations"], 4)
        self.assertGreaterEqual(pl["PLACE:PASAMAN"]["n_attestations"], 1)
        self.assertGreaterEqual(pl["PLACE:LUAR"]["n_attestations"], 3)
        self.assertLess(pl["PLACE:PASAMAN"]["slot_x"], pl["PLACE:TIKU"]["slot_x"])
        self.assertLess(pl["PLACE:PADANG"]["slot_x"], pl["PLACE:PAUH"]["slot_x"]); self.assertLess(pl["PLACE:PAUH"]["slot_x"], pl["PLACE:COTTATENGA"]["slot_x"])
        self.assertLessEqual(pl["PLACE:UMUM"]["n_attestations"], 40)             # dari 57

    def test_no_attestation_with_matchable_place_text_stays_unplaced(self):
        for a in self.v["attestations"]:
            if a["place_id"] == "PLACE:UMUM":
                self.assertEqual(X._place_of(a["place"], a["actor"]), "PLACE:UMUM", a["id"])

    def test_structural_alliance_edges_carry_evidence_and_layers(self):
        ed = {e["id"]: e for e in self.v["alliance_edges"]}
        self.assertGreaterEqual(len(ed), 6)
        pair = {(e["from"], e["to"], e["kind"]) for e in ed.values()}
        self.assertIn(("SUNGAI_PAGU", "BANDA_X", "DESCENT_CLAIM"), pair)
        self.assertIn(("BANDA_X", "VOC", "ALLIANCE"), pair)
        self.assertIn(("BANDA_X", "ACEH", "HOSTILE"), pair)
        self.assertIn(("INDRAPURA", "BANDA_X", "PLAN"), pair)
        for e in ed.values():
            self.assertTrue(e["evidence"], e["id"])
            self.assertIn(e["layer"], ("PRIMER", "SEKUNDER"))
            self.assertIn(e["from"], {a["polity"] for a in self.v["polity_anchors"]})
            self.assertIn(e["to"], {a["polity"] for a in self.v["polity_anchors"]})
            self.assertIn("y", e)
        plan = next(e for e in ed.values() if e["kind"] == "PLAN")
        self.assertEqual(plan["layer"], "SEKUNDER")                       # rencana VOC 1667 dari Wells, bukan atestasi primer
        self.assertIn("W-ADILAS-INDRAPURA-PLAN", plan["claim_ids"])
        desc = next(e for e in ed.values() if e["kind"] == "DESCENT_CLAIM")
        self.assertEqual(desc["layer"], "PRIMER")
        self.assertTrue(any("Songypagouers" in q["quote"] for q in desc["evidence"]))

    def test_no_sungai_pagu_indrapura_edge_without_evidence(self):
        for e in self.v["alliance_edges"]:
            self.assertNotEqual({e["from"], e["to"]}, {"SUNGAI_PAGU", "INDRAPURA"})
        self.assertIn("SUNGAI_PAGU_INDRAPURA", {g["id"] for g in self.v["evidence_gaps"]})

    def test_bandar_x_node_collects_ten_bandar_places_and_four_kings(self):
        pl = {p["id"]: p for p in self.v["places"]}
        self.assertIn("PLACE:BANDAR_X", pl)
        self.assertGreaterEqual(pl["PLACE:BANDAR_X"]["n_attestations"], 12)
        self.assertLess(pl["PLACE:PAINAN"]["slot_x"], pl["PLACE:BANDAR_X"]["slot_x"]); self.assertLess(pl["PLACE:BANDAR_X"]["slot_x"], pl["PLACE:SILLIDA"]["slot_x"])
        at = {a["id"]: a for a in self.v["attestations"]}
        for rid in ("R1-0074", "R1-0076", "R1-0152", "R3-064", "R3-065", "R3-102", "R7-058", "R8-0023", "R4-1669-21", "R3-012"):
            self.assertEqual(at[rid]["place_id"], "PLACE:BANDAR_X", rid)
        for rid in ("R3-103", "R1-0120", "R2-1664-036"):                # tetap tak tentu: tidak ada bukti tempat
            self.assertEqual(at[rid]["place_id"], "PLACE:UMUM", rid)
        self.assertLessEqual(pl["PLACE:UMUM"]["n_attestations"], 28)
        self.assertEqual(at["R1-0073"]["place_id"], "PLACE:BONGA_PASSAN")      # Bonge Passang tidak dirampas node Bandar X
        self.assertEqual({a["polity"]: a for a in self.v["polity_anchors"]}["BANDA_X"]["x"], pl["PLACE:BANDAR_X"]["slot_x"])

    def test_researcher_place_glosses_and_kubuang_tigo_baleh(self):
        pl = {p["id"]: p for p in self.v["places"]}
        self.assertIn("PLACE:KUBUANG_TIGO_BALEH", pl)
        at = {a["id"]: a for a in self.v["attestations"]}
        for rid in ("R3-061", "R3-067", "R3-068"):
            self.assertEqual(at[rid]["place_id"], "PLACE:KUBUANG_TIGO_BALEH", rid)
        self.assertEqual(at["R3-066"]["place_id"], "PLACE:TARUSAN")                     # Troushan = Tarusan (peneliti)
        self.assertLessEqual(pl["PLACE:UMUM"]["n_attestations"], 23)
        self.assertEqual(at["R3-012"]["place_id"], "PLACE:BANDAR_X")                    # 'Tigablas' kedua tidak merebut baris Bandar X
        gl = {(g["form"], g["place_id"]): g for p in self.v["places"] for g in p["researcher_glosses"]}
        for form, modern in (("Lakithan", "Langkitan"), ("Ajerhadgy", "Air Haji"), ("Cambang", "Kambang"), ("Plangey", "Palangai"), ("Serante", "Surantiah")):
            self.assertEqual(gl[(form, "PLACE:BANDAR_X")]["modern"], modern)
            self.assertEqual(gl[(form, "PLACE:BANDAR_X")]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertEqual(gl[("Gougo", "PLACE:KUBUANG_TIGO_BALEH")]["modern"], "Guguak")
        self.assertEqual(gl[("Moorha Panas", "PLACE:KUBUANG_TIGO_BALEH")]["modern"], "Muaro Paneh")
        bp = gl[("Radja Bonge Passang", "PLACE:BONGA_PASSAN")]
        self.assertEqual(bp["kind"], "DESIGNASI_TOPONIMIK")                            # bukan gelar dan bukan nama kecil
        self.assertIn("bukan gelar", bp["note"])
        self.assertTrue(all(g["source"] for g in gl.values()))

    def test_tanckas_researcher_placement_and_bayang_war_edges(self):
        at = {a["id"]: a for a in self.v["attestations"]}
        for rid in ("R6-054", "R6-055", "R6-056", "R6-057"):
            self.assertEqual(at[rid]["place_id"], "PLACE:PRIAMAN", rid)
            self.assertEqual(at[rid]["place_status"], "HYPOTHESIS_RESEARCHER", rid)
        self.assertNotIn("place_status", at["R1-0074"])                                # penempatan lain tidak diberi label hipotesis
        ed = {e["id"]: e for e in self.v["alliance_edges"]}
        trip = {(e["from"], e["to"], e["kind"]) for e in ed.values()}
        for t in (("KUBUANG_TIGO_BALEH", "BAYANG_LOCAL", "HOSTILE"), ("SUNGAI_PAGU", "BAYANG_LOCAL", "HOSTILE"), ("PADANG_LOCAL", "BAYANG_LOCAL", "HOSTILE")):
            self.assertIn(t, trip)
        k = next(e for e in ed.values() if e["from"] == "KUBUANG_TIGO_BALEH")
        self.assertTrue(k["identity_hypothesis"])                                      # '13 forten' = Tigablas Kota adalah hipotesis peneliti
        self.assertTrue(any("13 forten" in q["quote"] for q in k["evidence"]))
        self.assertEqual(k["year"], 1667)
        self.assertIn("KUBUANG_BAYANG_MOBILITY", {g["id"] for g in self.v["evidence_gaps"]})
        e65 = ed["AL:BAYANG_SONGY_1665"]
        self.assertEqual((e65["from"], e65["to"], e65["kind"], e65["year"]), ("SUNGAI_PAGU", "BAYANG_LOCAL", "HOSTILE", 1665))
        self.assertTrue(any("berggasten" in q["quote"] for q in e65["evidence"]))
        gap = next(g for g in self.v["evidence_gaps"] if g["id"] == "KUBUANG_BAYANG_MOBILITY")
        self.assertIn("1683", gap["note"])                                            # GM IV: Tigablas Cottas sudah dipakai 1683-1684
        self.assertIn("1738", gap["note"])                                            # GM X: ponguls Tigablas Cottas bersengketa di Bayang 1738
        self.assertIn("Cotte Anoe", gap["note"])
        tw = next(g for g in self.v["evidence_gaps"] if g["id"] == "TWO_AHMAD_SYAH_MINANGKABAU")
        for k in ("Wells 1970", "Wells 1976", "Andaya", "Agmettha", "Califatoela", "Raja Sakti", "hipotesis"):
            self.assertIn(k, tw["note"])
        kd = next(g for g in self.v["evidence_gaps"] if g["id"] == "KEYSER_DEATH_DATE")
        for k in ("1674", "1676", "1680", "Marsden", "Bickmore", "Wells", "Alif"):
            self.assertIn(k, kd["note"])                                             # tiga tanggal wafat yang tidak cocok dicatat, tidak didamaikan
        self.assertIn("1681", kd["note"])                                            # akta 27 Feb 1681 ditandatangani sultan Bayang, bukan bukti Minangkabau
        self.assertIn("Morepane", gap["note"])                                       # GM IV 1683: dua regent Morepane dan dua Cotta Anou "die voor desen Bajang beheerscht hebben"
        self.assertIn("Tigabelas", gap["note"])
        anc = {a["polity"] for a in self.v["polity_anchors"]}
        self.assertTrue({"BAYANG_LOCAL", "KUBUANG_TIGO_BALEH"} <= anc)

    def test_ahmad_syah_contexts_exported_without_merging_identity(self):
        a = self.v["ahmad_syah"]
        self.assertEqual(len(a["contexts"]), 13)
        groups = {g["id"]: g for g in a["groups"]}
        for k in ("INDRAGIRI_1664", "BAYANG", "MINANGKABAU_1679", "MINANGKABAU_1680"):
            self.assertIn(k, groups)
        self.assertEqual(groups["INDRAGIRI_1664"]["n"], 2)
        self.assertIn("belum disatukan", a["note"])
        self.assertTrue(all(c["locator"]["line_start"] > 0 for c in a["contexts"]))

    def test_structure_and_cross_place_titles_exported(self):
        st = self.v["structure"]
        bx = [x for x in st["seats"] if x["structure_id"] == "STRUCT:BANDAR_X"]
        self.assertEqual(len(bx), 4)
        self.assertEqual(len([x for x in st["seats"] if x["structure_id"] == "STRUCT:BASA_AMPEK_BALAI"]), 5)
        self.assertEqual({x["gloss"] for x in bx}, {"Raja Palangai", "Raja Kambang", "Raja Bungo Pasang", "Raja Air Haji"})
        self.assertTrue(any(e["kind"] == "ASAL_USUL_WILAYAH" for e in st["edges"]))
        cp = {x["title_line_id"]: x for x in self.v["cross_place_titles"]}
        jdp = cp["TITLE:JANG_DE_PERTUAN"]
        self.assertGreaterEqual(jdp["n_places"], 4)
        self.assertTrue({"INDRAGIRI", "BAYANG", "MINANGKABAU"} <= {x["polity"] for x in jdp["holders"] if x["polity"]})
        sam = cp["TITLE:SAMPORNA"]
        self.assertTrue({"PLACE:PAINAN", "PLACE:SILLIDA"} <= set(sam["place_ids"]))
        self.assertIn("belum", jdp["caution"].lower())                                # sebaran tempat bukan bukti satu garis
        self.assertTrue(all(x["n_places"] >= 2 for x in cp.values()))

    def test_aceh_appointment_of_mamoulia_only_from_cau_report_not_dagh_register(self):
        ed = {e["id"]: e for e in self.v["alliance_edges"]}
        e = ed["AL:ACEH_ANGKAT_MAMOULIA_1665"]
        self.assertEqual((e["from"], e["to"], e["kind"], e["year"]), ("ACEH", "BANDA_X", "OVERLORDSHIP", 1665))
        q = " ".join(x["quote"] for x in e["evidence"])
        self.assertIn("door de Corunghin van Atchin daer tot Coning gestelt", q)
        self.assertTrue(all(x["locator"]["volume"] == "HetPainanschContract" for x in e["evidence"][:1]))
        self.assertIn("bukan di DR1663", e["label"])                                   # DR1663-1664 tidak menyatakan pengangkatan

    def test_mamoulia_flagged_as_probable_honorific_epithet(self):
        cp = {x["title_line_id"]: x for x in self.v["cross_place_titles"]}
        c = cp["TITLE:MAMOULIA"]
        self.assertIn("sebutan kehormatan", c["caution"].lower())
        self.assertIn("Djajadiningrat", c["caution"])
        self.assertIn("bukan bukti satu garis", c["caution"].lower())

    def test_generic_forms_across_places_are_flagged_not_linked(self):
        gf = {x["id"]: x for x in self.v["generic_forms"]}
        for k in ("POETY", "MARADJA", "RADJA_LELA", "RADJA_BESAER", "MOEDA", "PANGLIMA", "PONGELOU", "ORANGKAYA", "DATO", "PADUCCA"):
            self.assertIn(k, gf, k)
            self.assertGreaterEqual(gf[k]["n_places"], 3, k)
            self.assertIn("jangan ditautkan", gf[k]["caution"].lower())
        self.assertEqual(gf["POETY"]["status"], "JABATAN_TANPA_NAMA_KECIL")             # pernyataan peneliti
        self.assertEqual(gf["MARADJA"]["status"], "BELUM_DIKLASIFIKASI")
        self.assertGreaterEqual(gf["POETY"]["n_places"], 6)
        self.assertGreaterEqual(gf["MARADJA"]["n_places"], 8)
        self.assertTrue(all(sum(x["places"].values()) == x["n"] for x in gf.values()))
        mo = gf["MOEDA"]
        self.assertIn("muda", mo["note"].lower())                                       # Moeda = muda; bukan jabatan Raja Muda abad ke-19
        self.assertIn("Raja Muda", mo["note"])

    def test_size_budget(self):
        # Batas 2.000.000 -> 2.500.000 (2026-12-10), lalu 2.500.000 -> 3.000.000 pretty / 2.500.000 kompak (2026-12-16):
        # gelombang audit Nangsatti menambah pemegang 400 -> 428 dan linimasa 293 -> 322 baris.
        # gelombang pemodelan Agam, Batipuah, & Darek (2026-12-26) menambah pemegang 450 -> 494 dan linimasa 371 -> 406 baris.
        # gelombang Paket A+B kekerabatan & Pagaruyung 1641-1754 (2026-12-29) menambah pemegang 519 -> 550 & kin_edges 56 -> 77.
        self.assertLess(len(X.dumps(self.v).encode("utf-8")), 3_650_000)
        self.assertLess(len(json.dumps(self.v, ensure_ascii=False, separators=(",", ":")).encode("utf-8")), 3_050_000)

    def test_offices_layer_exported_with_three_evidence_classes_and_no_descent_fields(self):
        self.assertIn("offices", self.v)
        offices = self.v["offices"]
        self.assertIsInstance(offices, dict)
        self.assertTrue({"Aceh", "Johor", "Indragiri", "Padang", "Barus", "Melaka", "Indrapura", "Perak", "Tiku", "Pesisir barat (kerajaan tidak ditetapkan)"} <= set(offices))
        counts = {"SEZAMAN": 0, "TRADISI": 0, "SEKUNDER": 0}
        note_ids = set()
        forbidden_keys = {"derived_from", "descends_from", "model_of"}

        def check_no_forbidden(obj):
            if isinstance(obj, dict):
                self.assertFalse(forbidden_keys & set(obj), f"kunci terlarang ditemukan: {forbidden_keys & set(obj)}")
                for val in obj.values():
                    check_no_forbidden(val)
            elif isinstance(obj, list):
                for val in obj:
                    check_no_forbidden(val)

        check_no_forbidden(offices)
        for polity, entries in offices.items():
            self.assertIsInstance(entries, list, polity)
            self.assertTrue(len(entries) >= 1, polity)
            for ent in entries:
                for key in ("evidence_class", "quote", "file", "line_start", "line_end", "polity"):
                    self.assertIn(key, ent, ent)
                self.assertIn(ent["evidence_class"], counts)
                self.assertTrue(ent["quote"].strip(), ent)
                self.assertTrue(ent["file"].strip(), ent)
                self.assertIsInstance(ent["line_start"], int)
                self.assertIsInstance(ent["line_end"], int)
                self.assertGreaterEqual(ent["line_end"], ent["line_start"])
                self.assertEqual(ent["polity"], polity)
                counts[ent["evidence_class"]] += 1
                if ent["evidence_class"] == "SEZAMAN":   # sezaman hanya dari korpus abad ke-17/18 (CD, DR, GM), bukan literatur modern
                    self.assertRegex(ent["file"], r"^docs/(cd|DR|GM)/", ent["id"])
                if ent["file"].startswith("docs/Kerajaan"):   # Lombard (literatur modern) tidak boleh berlabel sezaman
                    self.assertEqual(ent["evidence_class"], "SEKUNDER", ent["id"])
                if ent.get("note_or_comparison"):
                    note_ids.add(ent.get("id"))
                    self.assertIsNone(ent.get("holder_id"))
        # 38/5/7 -> 36/5/9: dua catatan editor modern (BM02 GM IV, BM12 CD3) dipindah ke SEKUNDER agar konsisten dengan CM25 (pengantar editor)
        self.assertEqual(counts, {"SEZAMAN": 36, "TRADISI": 5, "SEKUNDER": 9})
        self.assertEqual(note_ids, {"BM02", "BM09", "BM12", "BM13", "BM14", "CM25"})
        by_id = {e["id"]: e for ents in offices.values() for e in ents}
        for i in ("BM02", "BM12", "BM13", "BM14", "CM25"):      # teks editor/literatur modern bukan bukti sezaman
            self.assertEqual(by_id[i]["evidence_class"], "SEKUNDER", i)
        self.assertEqual(by_id["BM09"]["evidence_class"], "SEZAMAN")
        # Tidak boleh menautkan Bendahara dengan Bandaharo Sungai Tarab atau Sri Naradi Raja dengan TITLE:SIRY_NARA
        bendahara_ids = {"TITLE:BENDAHARA"} | {h["id"] for h in self.v["holders"] if h.get("title_line_id") == "TITLE:BENDAHARA"}
        for e in self.v["edges"]:
            pair = {e["from"], e["to"]}
            if pair & bendahara_ids:
                self.assertNotIn("TITLE:SIRY_NARA", pair)
                self.assertNotIn("SEAT:BASA_BANDAHARO", pair)
        for e in self.v["structure"]["edges"]:
            pair = {e["from"], e["to"]}
            if pair & bendahara_ids:
                self.assertNotIn("TITLE:SIRY_NARA", pair)
                self.assertNotIn("SEAT:BASA_BANDAHARO", pair)

    def test_cd_manual_office_entries_exported_with_groups_and_badges(self):
        offices = self.v["offices"]
        by_id = {ent["id"]: (pol, ent) for pol, entries in offices.items() for ent in entries}
        for i in range(1, 26):
            cid = f"CM{i:02d}"
            self.assertIn(cid, by_id, f"{cid} belum diekspor ke offices")
            pol, ent = by_id[cid]
            for k in ("id", "quote", "file", "line_start", "line_end", "polity", "badges", "doc_id", "polity_reading", "reading_basis", "title", "role_note"):
                self.assertIn(k, ent, (cid, k))
            self.assertEqual(ent["polity"], pol)
            self.assertIsInstance(ent["badges"], list)
            self.assertNotEqual(ent.get("holder_id"), "TITLE:SIRY_NARA")

        # Kelas dan lencana CM25 (pengantar editor -> SEKUNDER + catatan/pembanding)
        pol25, cm25 = by_id["CM25"]
        self.assertEqual(pol25, "Johor")
        self.assertEqual(cm25["evidence_class"], "SEKUNDER")
        self.assertTrue(cm25["note_or_comparison"])
        self.assertIn("catatan/pembanding", cm25["badges"])

        # CM08 & CM11: tommagon = juru tulis VOC
        for cid in ("CM08", "CM11"):
            pol, ent = by_id[cid]
            self.assertEqual(pol, "Padang")
            self.assertTrue(any("tommagon = juru tulis VOC" in b for b in ent["badges"]), (cid, ent["badges"]))

        # CM02: header tidak cocok
        pol02, cm02 = by_id["CM02"]
        self.assertEqual(pol02, "Perak")
        self.assertTrue(any("header berkas tidak cocok dengan isi" in b for b in cm02["badges"]), cm02["badges"])

        # CM07, CM14, CM21: bentuk Siry/Siri/Sira Nara -> TIDAK ditautkan
        for cid in ("CM07", "CM14", "CM21"):
            _, ent = by_id[cid]
            self.assertTrue(any("tidak ditautkan" in b.lower() for b in ent["badges"]), (cid, ent["badges"]))

        # CM12 dan CM23 di kelompok Pesisir barat (kerajaan tidak ditetapkan), bukan Padang atau Barus
        for cid in ("CM12", "CM23"):
            pol, ent = by_id[cid]
            self.assertEqual(pol, "Pesisir barat (kerajaan tidak ditetapkan)")
            self.assertNotIn(cid, {e["id"] for e in offices.get("Padang", [])})
            self.assertNotIn(cid, {e["id"] for e in offices.get("Barus", [])})

        # Hitungan kelompok baru Perak (5) dan Tiku (1)
        self.assertEqual(len(offices["Perak"]), 5)
        self.assertEqual(len(offices["Tiku"]), 1)
        self.assertEqual(len(offices["Pesisir barat (kerajaan tidak ditetapkan)"]), 2)

    def test_offices_quotes_verified_when_corpus_present(self):
        self.assertIn("offices", self.v)
        for entries in self.v["offices"].values():
            for ent in entries:
                p = ROOT / ent["file"]
                if not p.exists():
                    self.skipTest(f"korpus tidak ada: {ent['file']}")
                lines = p.read_text(encoding="utf-8").split("\n")
                a, b = ent["line_start"], ent["line_end"]
                self.assertTrue(1 <= a <= b <= len(lines), ent.get("id"))
                seg_raw = "".join(lines[a - 1:b])
                seg_clean = re.sub(r"\s+", " ", " ".join(lines[a - 1:b])).replace("- ", "")
                nq = re.sub(r"\s+", "", ent["quote"]).lower()
                self.assertTrue(
                    nq in re.sub(r"\s+", "", seg_raw).lower() or nq in re.sub(r"\s+", "", seg_clean).lower(),
                    f"kutipan tidak cocok: {ent.get('id')} di {ent['file']}:{a}-{b}",
                )

    def test_graph_links_exported_with_two_semantics_and_verified_endpoints(self):
        self.assertIn("graph_links", self.v, "viz_data.json harus punya kunci graph_links")
        gl = self.v["graph_links"]
        self.assertIsInstance(gl, dict)
        passage = gl.get("passage", [])
        title_form = gl.get("title_form", [])
        self.assertEqual(len(passage), 13)
        self.assertEqual(len(title_form), 4)

        forbidden = {"same_person", "identity", "score", "confirmed", "skor", "bobot", "weight", "peringkat"}

        def check_no_forbidden(obj):
            if isinstance(obj, dict):
                self.assertFalse(forbidden & {k.lower() for k in obj}, f"kunci terlarang: {forbidden & {k.lower() for k in obj}}")
                for val in obj.values():
                    check_no_forbidden(val)
            elif isinstance(obj, list):
                for val in obj:
                    check_no_forbidden(val)

        check_no_forbidden(gl)

        seed_holders = {h["holder_id"] for h in SEED["holders"]}
        seed_kin = {k["edge_id"] for k in SEED["kin_edges"]}
        seed_titles = {t["title_line_id"] for t in SEED["title_lines"]}

        for ent in passage:
            self.assertEqual(ent["mapping_status"], "KANDIDAT")
            self.assertEqual(ent["join_semantics"], "DISEBUT_DALAM_BAGIAN_YANG_SAMA (bukan kandidat identitas)")
            self.assertIn(ent["graph_status"], ("UNRESOLVED", "WEAK_CANDIDATE"))
            self.assertIn(ent["ranji_id"], seed_holders | seed_kin, ent["ranji_id"])
            for k in ("graph_actor", "graph_actor_label", "graph_edge", "ranji_locator"):
                self.assertTrue(ent.get(k), (ent["ranji_id"], k))
            loc = ent["ranji_locator"]
            self.assertTrue(loc.get("volume") and loc.get("line_start") and loc.get("line_end"))

        for ent in title_form:
            self.assertEqual(ent["mapping_status"], "KANDIDAT")
            self.assertEqual(ent["join_semantics"], "BENTUK_GELAR_SAMA")
            self.assertIn(ent["graph_status"], ("UNRESOLVED", "WEAK_CANDIDATE"))
            self.assertIn(ent["title_line"], seed_titles, ent["title_line"])
            for k in ("graph_actor", "graph_actor_label", "ranji_locator"):
                self.assertTrue(ent.get(k), (ent["title_line"], k))

        cov = gl.get("coverage", {})
        self.assertEqual(cov.get("passage_pairs"), 13)
        self.assertEqual(cov.get("edges_with_lines"), 70)
        self.assertEqual(cov.get("edges_without_locator"), 31)
        self.assertEqual(cov.get("total_edges"), 101)
        self.assertEqual(cov.get("total_nodes"), 70)

        graph_src = ROOT / "data/research/graph/person_place_graph_source.json"
        if not graph_src.exists():
            self.skipTest("sumber graf tidak ada")
        g = json.loads(graph_src.read_text(encoding="utf-8"))
        g_nodes = {n["id"] for n in g["nodes"]}
        g_edges = {e["id"] for e in g["edges"]}
        for ent in passage:
            self.assertIn(ent["graph_actor"], g_nodes, ent["graph_actor"])
            self.assertIn(ent["graph_edge"], g_edges, ent["graph_edge"])
        for ent in title_form:
            self.assertIn(ent["graph_actor"], g_nodes, ent["graph_actor"])

    def test_timeline_and_period_matched_links_exported(self):
        import csv
        self.assertIn("timeline", self.v, "viz_data.json harus punya kunci timeline")
        self.assertIn("timeline_links", self.v, "viz_data.json harus punya kunci timeline_links")
        self.assertIn("timeline_unmapped_volumes", self.v, "viz_data.json harus punya kunci timeline_unmapped_volumes")

        csv_path = ROOT / "data/research/linimasa_events.csv"
        with open(csv_path, newline="", encoding="utf-8") as fh:
            expected_total = sum(1 for _ in csv.DictReader(fh))
        self.assertEqual(expected_total, 437)  # +21 Agam + 8 Batipuah/5 Nagari/NA8553 + 6 Darek/Suku + 6 Pasisia/Rantau + 12 Padang + 7 Regen Selatan + 6 Utara/Rantau Timur

        tl = self.v["timeline"]
        self.assertIsInstance(tl, dict)
        all_evs = {}
        forbidden = {"same_person", "identity", "score", "confirmed", "skor", "bobot", "weight", "peringkat"}
        for yr_s, evs in tl.items():
            yr = int(yr_s)
            for ev in evs:
                self.assertFalse(forbidden & {k.lower() for k in ev}, ev)
                for k in ("id", "source_document", "source_page", "year", "title", "event_type"):
                    self.assertIn(k, ev, ev)
                self.assertEqual(ev["year"], yr)
                all_evs[ev["id"]] = ev
        self.assertEqual(len(all_evs), expected_total)
        self.assertTrue(any(1600 <= int(y) <= 1700 for y in tl))

        vol_map = X.TIMELINE_VOLUME_MAP
        tlinks = self.v["timeline_links"]
        self.assertIsInstance(tlinks, dict)
        self.assertTrue(len(tlinks) > 0)
        for hid, rec in tlinks.items():
            self.assertIn(hid, self.h, hid)
            self.assertEqual(rec["basis"], "KECOCOKAN_PERIODE")
            h = self.h[hid]
            lo, hi = h["period"][0] - 1, h["period"][1] + 1
            h_docs = {vol_map[ev["locator"]["volume"]] for ev in h["evidence"] if ev["locator"].get("volume") in vol_map}
            self.assertTrue(h_docs, f"{hid} tidak punya volume berpadanan")
            self.assertTrue(len(rec["event_ids"]) > 0, hid)
            for eid in rec["event_ids"]:
                self.assertIn(eid, all_evs, eid)
                ev = all_evs[eid]
                self.assertIn(ev["source_document"], h_docs, (hid, eid))
                self.assertTrue(lo <= ev["year"] <= hi, (hid, eid, ev["year"], lo, hi))

        unmapped = set(self.v["timeline_unmapped_volumes"])
        for vol in ("DR166", "DR1679", "DR1680", "GM03"):
            self.assertIn(vol, unmapped)
        self.assertFalse(unmapped & set(vol_map))
        self.assertIn("zones", self.v)
        self.assertEqual(len(self.v["zones"]), 5)
        self.assertTrue(len(self.v["places"]) >= 48)
        self.assertIn("graph_v2", self.v["graph_links"])
        for hid, h in self.h.items():
            vols = {ev["locator"].get("volume") for ev in h["evidence"] if ev["locator"].get("volume")}
            if vols and not (vols & set(vol_map)):
                self.assertNotIn(hid, tlinks, f"{hid} hanya punya volume tanpa padanan {vols}")

    def test_crossread_exported_with_explicit_links_and_verified_quotes(self):
        self.assertIn("crossread", self.v, "viz_data.json harus punya kunci crossread")
        rows = self.v["crossread"]
        self.assertIsInstance(rows, list)
        self.assertEqual(len(rows), 15)

        forbidden = {"score", "rank", "same_person", "skor", "bobot", "weight", "peringkat", "confirmed"}

        def check_no_forbidden(obj):
            if isinstance(obj, dict):
                self.assertFalse(forbidden & {k.lower() for k in obj}, f"kunci terlarang: {forbidden & {k.lower() for k in obj}}")
                for val in obj.values():
                    check_no_forbidden(val)
            elif isinstance(obj, list):
                for val in obj:
                    check_no_forbidden(val)

        check_no_forbidden(rows)

        seed_ids = (
            {h["holder_id"] for h in SEED["holders"]}
            | {t["title_line_id"] for t in SEED["title_lines"]}
            | {p["place_note_id"] for p in SEED.get("place_notes", [])}
        )
        valid_rel = {"SESUAI", "BERBEDA", "TIDAK_ADA_PADANAN", "KONTEKS_TAMBAHAN"}
        by_id = {}
        for r in rows:
            for k in ("id", "topic", "letter_quote", "letter_locator", "other_source", "other_kind", "other_quote", "relation", "independence", "note", "links"):
                self.assertIn(k, r, (r.get("id"), k))
            self.assertIn(r["relation"], valid_rel, r["id"])
            self.assertTrue(r["letter_quote"].strip(), r["id"])
            self.assertTrue(r["independence"].strip(), r["id"])
            self.assertIsInstance(r["links"], list, r["id"])
            for lid in r["links"]:
                self.assertIn(lid, seed_ids, (r["id"], lid))
            ll = r["letter_locator"]
            self.assertEqual(ll.get("file"), "docs/DR/DR1673.md")
            self.assertIsInstance(ll.get("line_start"), int)
            self.assertIsInstance(ll.get("line_end"), int)
            self.assertGreaterEqual(ll["line_end"], ll["line_start"])
            if r["other_kind"] == "PENCARIAN":
                self.assertEqual(r["other_quote"], "", r["id"])
            elif r["other_kind"] == "SEKUNDER_KLAIM_TERCATAT":
                self.assertTrue(r.get("claim_id"), r["id"])
                self.assertTrue(r["other_quote"].strip(), r["id"])
            else:
                ol = r.get("other_locator")
                self.assertIsInstance(ol, dict, r["id"])
                self.assertTrue(ol.get("file") and ol.get("line_start") and ol.get("line_end"), r["id"])
                self.assertTrue(r["other_quote"].strip(), r["id"])
            by_id[r["id"]] = r

        self.assertEqual(len(by_id), 15)
        linked_to = lambda target: sorted(r["id"] for r in rows if target in r["links"])
        # Tabel penautan eksplisit (Bagian A1):
        # TITLE:SIRY_NARA = 8 baris (CR01, CR02, CR04, CR05, CR10, CR11, CR14, CR15)
        self.assertEqual(linked_to("TITLE:SIRY_NARA"), ["CR01", "CR02", "CR04", "CR05", "CR10", "CR11", "CR14", "CR15"])
        # PLACE:REVIER_PAGO = 5 baris (CR01, CR02, CR03, CR04, CR10)
        self.assertEqual(linked_to("PLACE:REVIER_PAGO"), ["CR01", "CR02", "CR03", "CR04", "CR10"])
        self.assertEqual(linked_to("H:RADJA_MAMOELIA_1673"), ["CR07"])
        self.assertEqual(linked_to("H:BENDAHARA_INDRAPURA_SACOMBACK_1673"), ["CR12"])
        self.assertEqual(linked_to("H:BENDAHARA_INDRAPURA_ZEYCHIE_ZALAM_1673"), ["CR12"])
        for cid in ("CR06", "CR08", "CR09", "CR13"):
            self.assertEqual(by_id[cid]["links"], [], cid)

        # Verifikasi kutipan pada berkas bila korpus ada (skip bila tidak)
        letter_path = ROOT / "docs/DR/DR1673.md"
        if not letter_path.exists():
            self.skipTest("korpus DR1673 tidak ada")
        norm = lambda s: re.sub(r"\s+", "", s.replace("\u00ad", "").replace("- ", "")).lower()
        L = letter_path.read_text(encoding="utf-8").split("\n")
        claims = {c["claim_id"]: c for c in self.v["secondary"]["claims"]}
        for r in rows:
            ll = r["letter_locator"]
            seg = " ".join(L[ll["line_start"] - 1:ll["line_end"]])
            self.assertIn(norm(r["letter_quote"]), norm(seg), f"kutipan surat tidak cocok: {r['id']}")
            if r["other_kind"] in ("SEKUNDER_LITERATUR", "REISBERICHT_SEZAMAN"):
                ol = r["other_locator"]
                op = ROOT / ol["file"]
                if not op.exists():
                    continue
                O = op.read_text(encoding="utf-8").split("\n")
                seg2 = " ".join(O[ol["line_start"] - 1:ol["line_end"]])
                self.assertIn(norm(r["other_quote"]), norm(seg2), f"kutipan sumber lain tidak cocok: {r['id']}")
            elif r["other_kind"] == "SEKUNDER_KLAIM_TERCATAT":
                self.assertIn(r["claim_id"], claims, r["id"])
                self.assertEqual(r["other_quote"], claims[r["claim_id"]]["quote"], r["id"])

    def test_network_metrics_and_paksi_corridor_exported(self):
        nm = self.v["network_metrics"]
        pc = self.v["paksi_corridor"]
        self.assertEqual(len(pc), 7)
        self.assertEqual([p["order"] for p in pc], [1, 2, 3, 4, 5, 6, 7])
        self.assertIn("Sri Nara", pc[2]["summary"])

        forbidden = {"same_person", "identity", "score", "confirmed", "skor", "bobot", "weight", "peringkat"}

        def check_no_forbidden(obj):
            if isinstance(obj, dict):
                self.assertFalse(forbidden & {k.lower() for k in obj}, f"kunci terlarang: {forbidden & {k.lower() for k in obj}}")
                for val in obj.values():
                    check_no_forbidden(val)
            elif isinstance(obj, list):
                for val in obj:
                    check_no_forbidden(val)

        check_no_forbidden({"nm": nm, "pc": pc})
        ei_pol = nm["ei_index"]["political_overall"]
        ei_kin = nm["ei_index"]["kin_by_place"]
        self.assertTrue(-1.0 <= ei_pol["ei_index"] <= 1.0)
        self.assertTrue(-1.0 <= ei_kin["ei_index"] <= 1.0)
        self.assertGreater(ei_pol["total_ties"], 0)
        self.assertGreater(ei_kin["total_ties"], 0)
        for row in nm["shannon_entropy"]["geo_by_decade"]:
            self.assertGreaterEqual(row["shannon_entropy_bits"], 0.0)
            self.assertTrue(0.0 <= row["evenness_j"] <= 1.0)
        mc = nm["shannon_entropy"]["multiclaim_keyser_1680_1692"]
        self.assertEqual(mc["n_arenas"], 6)
        self.assertGreater(mc["shannon_entropy_bits"], 0.0)

    def test_cluster_card_dedup_ocr_clean_and_northern_place_routing(self):
        tiku_1648 = next(c for c in self.v["cluster_cards"] if c["place_id"] == "PLACE:TIKU" and c["year"] == 1648)
        self.assertEqual(tiku_1648["n_unique"], 2)
        self.assertEqual(len(tiku_1648["names"]), 2)
        pl = {p["id"]: p for p in self.v["places"]}
        for pid in ("PLACE:NATAL", "PLACE:AIR_BANGIS", "PLACE:SINGKIL", "PLACE:AIR_HAJI", "PLACE:ULAKAN"):
            self.assertGreaterEqual(pl[pid]["n_holders"], 1, pid)
        for hid in ("H:SOUIAN_ABDUI_JAHL_PADANG_1717", "H:RAC_A_PASISIR_BARAT_NOPLACE_1718"):
            self.assertIn("[OCR:", self.h[hid]["label"])
            self.assertIn("raw_label", self.h[hid])
        self.assertIn("PLACE:AGAM", pl)
        self.assertEqual(pl["PLACE:AGAM"]["zone"], "DAREK")
        self.assertEqual(pl["PLACE:AGAM"]["graf_v2_place_id"], "PL-AGAM")
        self.assertGreaterEqual(pl["PLACE:AGAM"]["n_graf_v2"], 5)


if __name__ == "__main__":
    unittest.main()
