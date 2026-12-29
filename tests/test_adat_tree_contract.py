"""Kontrak skema pohon adat: garis gelar bukan orang; kerabat hanya antar Holder; istilah Belanda = lapisan sumber.
Stdlib unittest: python3 -B -m unittest tests.test_adat_tree_contract -v
Hanya membaca data terlacak; tidak menulis apa pun."""
import copy, csv, json, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"


def ev(quote="kutipan uji", vol="DR1663", a=1, b=1):
    return {"quote": quote, "locator": {"volume": vol, "file": f"docs/DR/{vol}.md", "line_start": a, "line_end": b}}


def tl(i, layer="LOCAL_GELAR"):
    return {"title_line_id": f"TITLE:{i}", "label": i.title(), "source_forms": [i.title()], "layer": layer,
            "holder_model": "UNKNOWN_SUCCESSIVE_HOLDERS", "individual_identity_claimed": False}


def holder(i, line, period="1663", **kw):
    h = {"holder_id": f"H:{i}", "holder_kind": "TITLED_AT_TIME", "title_line_id": f"TITLE:{line}",
         "source_form": i.title(), "period": period, "place_hint": None, "identity_status": "UNRESOLVED",
         "evidence": [ev()]}
    h.update(kw)
    return h


def kin(i, a, b, rel="SIBLING", term="broeder", **kw):
    e = {"edge_id": f"K:{i}", "from_id": a, "to_id": b, "relation_type": rel, "kin_term_source": term,
         "interpretation_caveat": None, "quote": "kutipan uji",
         "locator": {"volume": "DR1663", "file": "docs/DR/DR1663.md", "line_start": 1, "line_end": 1},
         "confidence": "MEDIUM", "attested_by_source": True}
    e.update(kw)
    return e


def base():
    return {"schema": "adat_tree/1", "title_lines": [tl("AAA"), tl("BBB")],
            "holders": [holder("A1", "AAA"), holder("B1", "BBB"), holder("A2", "AAA", "1673")],
            "kin_edges": [], "alias_statements": [], "place_notes": []}


def codes(doc, **kw):
    return {e.split(":")[0] for e in S.validate(doc, **kw)}


class Invariants(unittest.TestCase):
    def test_base_is_valid(self):
        self.assertEqual(S.validate(base()), [])

    def test_a_kin_without_quote_or_locator_rejected(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", quote="")]
        self.assertIn("E_KIN_NO_QUOTE", codes(d))
        d = base(); e = kin(1, "H:A1", "H:B1"); del e["locator"]; d["kin_edges"] = [e]
        self.assertIn("E_KIN_NO_LOCATOR", codes(d))
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator={"volume": "DR1663", "file": "x", "line_start": 5, "line_end": 2})]
        self.assertIn("E_KIN_NO_LOCATOR", codes(d))

    def test_a_attested_by_source_must_be_true(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", attested_by_source=False)]
        self.assertIn("E_KIN_NOT_ATTESTED", codes(d))

    def test_b_no_kin_between_title_lines(self):
        d = base(); d["kin_edges"] = [kin(1, "TITLE:AAA", "TITLE:BBB", rel="SIBLING")]
        self.assertIn("E_KIN_TITLELINE_TITLELINE", codes(d))
        d["kin_edges"] = [kin(1, "TITLE:AAA", "TITLE:BBB", rel="SUCCESSION_WITHIN_KIN")]
        self.assertIn("E_KIN_TITLELINE_TITLELINE", codes(d))

    def test_b_holder_to_titleline_only_via_succession(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "TITLE:BBB", rel="SIBLING")]
        self.assertIn("E_KIN_TITLELINE_ENDPOINT", codes(d))
        d["kin_edges"] = [kin(1, "H:A1", "TITLE:BBB", rel="SUCCESSION_WITHIN_KIN")]
        self.assertNotIn("E_KIN_TITLELINE_ENDPOINT", codes(d))
        self.assertNotIn("E_KIN_TITLELINE_TITLELINE", codes(d))

    def test_b_unknown_endpoint(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:NOPE")]
        self.assertIn("E_REF_MISSING", codes(d))

    def test_c_holder_confirmed_rejected(self):
        d = base(); d["holders"][0]["identity_status"] = "CONFIRMED"
        self.assertIn("E_HOLDER_CONFIRMED", codes(d))

    def test_d_soon_zoon_dochter_need_caveat(self):
        for term in ("soon", "zoon", "dochter", "Soon"):
            d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", rel="PARENT_CHILD", term=term)]
            self.assertIn("E_CAVEAT_MISSING", codes(d), term)
            d["kin_edges"][0]["interpretation_caveat"] = "Istilah Belanda L1; bukan bukti garis lurus."
            self.assertNotIn("E_CAVEAT_MISSING", codes(d), term)

    def test_d_lineage_direction_only_if_source_states(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", lineage_direction="PATRILINEAL")]
        self.assertIn("E_LINEAGE_DIRECTION_UNATTESTED", codes(d))
        d["kin_edges"][0].update(lineage_direction_attested=True, lineage_direction_quote="sumber menyatakan")
        self.assertNotIn("E_LINEAGE_DIRECTION_UNATTESTED", codes(d))

    def test_d_uncle_nephew_not_from_single_word(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", rel="UNCLE_NEPHEW", term="kemenakan")]
        self.assertIn("E_UNCLE_NEPHEW_SINGLE_TERM", codes(d))

    def test_e_parent_child_cycle_rejected(self):
        d = base()
        cav = "Istilah Belanda; bukan garis lurus."
        d["kin_edges"] = [kin(1, "H:A1", "H:B1", "PARENT_CHILD", "soon", interpretation_caveat=cav),
                          kin(2, "H:B1", "H:A2", "PARENT_CHILD", "soon", interpretation_caveat=cav),
                          kin(3, "H:A2", "H:A1", "PARENT_CHILD", "soon", interpretation_caveat=cav)]
        self.assertIn("E_PC_CYCLE", codes(d))
        d["kin_edges"] = d["kin_edges"][:2]
        self.assertNotIn("E_PC_CYCLE", codes(d))
        d["kin_edges"] = [kin(1, "H:A1", "H:A1", "PARENT_CHILD", "soon", interpretation_caveat=cav)]
        self.assertIn("E_PC_CYCLE", codes(d))

    def test_f_holder_single_title_line_per_period(self):
        d = base(); d["holders"][0]["additional_bindings"] = [{"title_line_id": "TITLE:BBB", "period": "1663"}]
        self.assertIn("E_HOLDER_MULTI_BINDING", codes(d))
        d = base(); d["holders"][0]["additional_bindings"] = [{"title_line_id": "TITLE:BBB", "period": "1670-1671"}]
        self.assertNotIn("E_HOLDER_MULTI_BINDING", codes(d))
        d = base(); d["holders"][0]["period"] = "1663-1670"
        d["holders"][0]["additional_bindings"] = [{"title_line_id": "TITLE:BBB", "period": "1666"}]
        self.assertIn("E_HOLDER_MULTI_BINDING", codes(d))

    def test_f_duplicate_ids_rejected(self):
        d = base(); d["holders"].append(copy.deepcopy(d["holders"][0]))
        self.assertIn("E_DUP_ID", codes(d))

    def test_g_alias_scope(self):
        a = {"alias_id": "AL:1", "holder_id": "H:A1", "alias_forms": ["X", "Y"], "scope": "HOLDER_AT_TIME", "evidence": [ev()]}
        d = base(); d["alias_statements"] = [a]
        self.assertEqual(S.validate(d), [])
        for bad in ("WHOLE_TITLE_LINE", None, "PERSON"):
            d = base(); d["alias_statements"] = [dict(a, scope=bad)]
            self.assertIn("E_ALIAS_SCOPE", codes(d), bad)
        d = base(); d["alias_statements"] = [dict(a, holder_id="TITLE:AAA")]
        self.assertIn("E_ALIAS_SCOPE", codes(d))

    def test_i_no_person_from_title_alone(self):
        d = base(); d["holders"][0]["title_line_id"] = None
        self.assertIn("E_PERSON_FROM_TITLE", codes(d))
        d = base(); d["title_lines"][0]["individual_identity_claimed"] = True
        self.assertIn("E_PERSON_FROM_TITLE", codes(d))
        d = base(); d["persons"] = [{"id": "P:1", "name": "Aaa"}]
        self.assertIn("E_PERSON_FROM_TITLE", codes(d))
        d = base(); d["holders"][0]["evidence"] = []
        self.assertIn("E_PERSON_FROM_TITLE", codes(d))

    def test_j_hypothesis_never_confirmed(self):
        pn = {"place_note_id": "PLACE:X", "source_form": "Xx", "gloss": "Yy", "gloss_status": "HYPOTHESIS_RESEARCHER",
              "evidence": [ev()]}
        d = base(); d["place_notes"] = [pn]
        self.assertEqual(S.validate(d), [])
        d = base(); d["place_notes"] = [dict(pn, gloss_status="CONFIRMED")]
        self.assertIn("E_HYPOTHESIS_CONFIRMED", codes(d))
        d = base(); d["place_notes"] = [dict(pn, hypothesis=True, confirmed=True)]
        self.assertIn("E_HYPOTHESIS_CONFIRMED", codes(d))

    def test_k_named_unbound_holder(self):
        h = {"holder_id": "H:N1", "holder_kind": "NAMED_UNBOUND", "title_line_id": None, "source_form": "Radja Dewi",
             "period": "1673", "place_hint": None, "identity_status": "UNRESOLVED", "evidence": [ev()]}
        d = base(); d["holders"].append(h)
        self.assertEqual(S.validate(d), [])
        d = base(); d["holders"].append(dict(h, evidence=[]))
        self.assertIn("E_NAMED_NO_EVIDENCE", codes(d))
        d = base(); d["holders"].append(dict(h, title_line_id="TITLE:AAA"))
        self.assertIn("E_ENUM", codes(d))

    def test_l_exonym_of(self):
        d = base(); d["title_lines"][1].update(layer="L1_VOC_EXONYM", exonym_of="TITLE:AAA")
        self.assertEqual(S.validate(d), [])
        d = base(); d["title_lines"][1].update(exonym_of="TITLE:AAA")  # lapisan lokal tidak boleh exonym_of
        self.assertIn("E_EXONYM_LAYER", codes(d))
        d = base(); d["title_lines"][1].update(layer="L1_VOC_EXONYM", exonym_of="TITLE:ZZZ")
        self.assertIn("E_REF_MISSING", codes(d))
        d = base(); d["title_lines"][0].update(layer="L1_VOC_EXONYM"); d["title_lines"][1].update(layer="L1_VOC_EXONYM", exonym_of="TITLE:AAA")
        self.assertIn("E_EXONYM_LAYER", codes(d))  # target harus garis lokal

    def test_m_possible_same_holder_link_is_candidate_only(self):
        lk = {"link_id": "L:1", "link_type": "POSSIBLE_SAME_HOLDER", "a": "H:A1", "b": "H:A2", "status": "CANDIDATE", "basis": "uji"}
        d = base(); d["holder_links"] = [lk]
        self.assertEqual(S.validate(d), [])
        d = base(); d["holder_links"] = [dict(lk, status="CONFIRMED")]
        self.assertIn("E_HOLDER_LINK", codes(d))
        d = base(); d["holder_links"] = [dict(lk, b="H:A1")]
        self.assertIn("E_HOLDER_LINK", codes(d))
        d = base(); d["holder_links"] = [dict(lk, b="H:ZZ")]
        self.assertIn("E_REF_MISSING", codes(d))
        d = base(); d["holder_links"] = [dict(lk, link_type="SAME_PERSON")]
        self.assertIn("E_ENUM", codes(d))

    def test_n_dr166_volume_locator(self):
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator={"volume": "DR166", "file": "docs/DR/DR166.md", "line_start": 7037, "line_end": 7038})]
        self.assertEqual(S.validate(d), [])

    def test_o_locator_cd_and_gm(self):
        cd = {"volume": "CD3", "file": "docs/cd/CD3.md", "line_start": 10104, "line_end": 10105}
        gm = {"volume": "GM05", "file": "docs/thesis/GM/gm_corpus.csv", "letter_id": "05/p0024.xml", "line_start": 599, "line_end": 601}
        for loc in (cd, gm):
            d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=loc)]
            self.assertEqual(S.validate(d), [], loc)
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator={k: v for k, v in gm.items() if k != "letter_id"})]
        self.assertIn("E_KIN_NO_LOCATOR", codes(d))  # GM wajib letter_id
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=dict(cd, volume="XX3"))]
        self.assertIn("E_KIN_NO_LOCATOR", codes(d))
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=dict(cd, volume="CD7"))]
        self.assertIn("E_KIN_NO_LOCATOR", codes(d))

    def test_o2_locator_gm_coolhaas_text_file_allowed_with_matching_volume(self):
        ok = {"volume": "GM03", "file": "docs/GM/GeneraleMissiven_3.md", "line_start": 42830, "line_end": 42831}
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=ok)]
        self.assertEqual(S.validate(d), [])                                   # teks Coolhaas (PDF Anda) tanpa letter_id
        for bad in (dict(ok, volume="GM04"),                                  # volume tidak cocok dengan nomor berkas
                    dict(ok, file="docs/GM/GeneraleMissiven_3.pdf"),
                    dict(ok, file="docs/GM/GLOBALISE/GM_4.txt")):
            d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=bad)]
            self.assertIn("E_KIN_NO_LOCATOR", codes(d), bad)
        glob = {"volume": "GM10", "file": "docs/GM/GLOBALISE/GM_10.txt", "line_start": 6762, "line_end": 6762}
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", locator=glob)]
        self.assertEqual(S.validate(d), [])                                   # transkripsi GLOBALISE juga sah dan dicocokkan nomor volumenya

    def test_layers_and_enums(self):
        d = base(); d["title_lines"][0]["layer"] = "OFFICIAL"
        self.assertIn("E_ENUM", codes(d))
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", rel="ANAK")]
        self.assertIn("E_ENUM", codes(d))
        d = base(); d["kin_edges"] = [kin(1, "H:A1", "H:B1", confidence="CERTAIN")]
        self.assertIn("E_ENUM", codes(d))


class Seed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SEED.read_text(encoding="utf-8")
        cls.d = json.loads(cls.text)

    def test_h_seed_passes_validator(self):
        self.assertEqual(S.validate(self.d), [])

    def test_h_seed_deterministic(self):
        self.assertEqual(self.text, S.canonical_dumps(self.d))
        for k in ("title_lines", "holders", "kin_edges", "alias_statements", "place_notes"):
            ids = [next(v for kk, v in x.items() if kk.endswith("_id")) for x in self.d[k]]
            self.assertEqual(ids, sorted(ids), k)
            self.assertEqual(len(ids), len(set(ids)))

    def test_seed_no_confirmed_anywhere(self):
        self.assertNotIn('"CONFIRMED"', self.text)

    def test_seed_expected_content(self):
        rels = {(e["relation_type"], e["kin_term_source"]) for e in self.d["kin_edges"]}
        self.assertTrue({("PARENT_CHILD", "soon"), ("SIBLING", "broeder"), ("SUCCESSION_WITHIN_KIN", "broeder"),
                         ("MARRIAGE_ALLIANCE", "dochter")} <= rels)
        self.assertGreaterEqual(len(self.d["alias_statements"]), 2)
        self.assertTrue(any(p["gloss"] == "Koto Tangah" and p["gloss_status"] == "HYPOTHESIS_RESEARCHER"
                            for p in self.d["place_notes"]))
        self.assertTrue(any(t["layer"] == "L1_VOC_EXONYM" for t in self.d["title_lines"]))
        self.assertTrue(all("lineage_direction" not in e for e in self.d["kin_edges"]))

    def test_seed_option1_carbou_is_exonym_of_samporna(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}
        self.assertEqual(t["TITLE:RADJA_CARBOU"]["layer"], "L1_VOC_EXONYM")
        self.assertEqual(t["TITLE:RADJA_CARBOU"]["exonym_of"], "TITLE:SAMPORNA")
        self.assertEqual(t["TITLE:SAMPORNA"]["layer"], "LOCAL_GELAR")
        links = [l for l in self.d.get("holder_links", []) if l["link_type"] == "POSSIBLE_SAME_HOLDER"]
        pairs = {frozenset((l["a"], l["b"])) for l in links}
        self.assertIn(frozenset(("H:SOUTAN_SAMPORNA_1661", "H:SULTAN_SAMPORNA_1663")), pairs)
        self.assertIn(frozenset(("H:SULTAN_SAMPORNA_1663", "H:SULTAN_SAMPORNA_1681")), pairs)
        self.assertTrue(all(l["status"] == "CANDIDATE" for l in links))
        # orang tua Radja Panjang menempel pada pemegang 1661-63, bukan 1681
        pc = {(e["from_id"], e["to_id"]) for e in self.d["kin_edges"] if e["relation_type"] == "PARENT_CHILD"}
        self.assertIn(("H:SOUTAN_SAMPORNA_1661", "H:RADJA_VAN_PANDJANG_1661"), pc)
        self.assertFalse(any(a == "H:SULTAN_SAMPORNA_1681" for a, _ in pc))

    def test_seed_new_lineages_from_review(self):
        e = {x["edge_id"]: x for x in self.d["kin_edges"]}
        for k in ("K:MALAPHAR_MAMETCHIA_1663", "K:MALAPHAR_SILLEMAN_SCHOONSOON_1663", "K:OULOBALANGH_BALEY_MESIANGH_1666",
                  "K:MAMOELIA_RADJA_DEWI_1673", "K:MAGOL_DEWI_MARRIAGE_1673", "K:DEWI_GROOTMOEDER_MAHOMETSIA_1673"):
            self.assertIn(k, e)
        self.assertNotIn("K:ZEYCHIE_ZALAM_QUITCHIL", e)  # P10 ditolak: satu kutipan, Aceh
        links = {frozenset((l["a"], l["b"])) for l in self.d.get("holder_links", [])}
        self.assertIn(frozenset(("H:RADJA_DEWI_1673", "H:DEWI_GROOTMOEDER_1673")), links)

    def test_seed_place_note_bonga_passan_is_researcher_gloss(self):
        pn = {x["place_note_id"]: x for x in self.d["place_notes"]}
        x = pn["PLACE:BONGA_PASSAN"]
        self.assertEqual(x["source_form"], "Bonga Passan")
        self.assertIn("Bungo Pasang", x["gloss"])
        self.assertIn("Banda", x["gloss"])
        self.assertEqual(x["gloss_status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("Bonga Passan", x["evidence"][0]["quote"])

    def test_seed_cross_corpus_title_lines(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}
        for k in ("TITLE:KEYSER_MINANCABO", "TITLE:CONINCK_MINANCABO"):
            self.assertEqual(t[k]["layer"], "L1_VOC_EXONYM", k)
            self.assertNotIn("exonym_of", t[k])          # padanan lokal belum ditetapkan peneliti
        self.assertEqual(t["TITLE:KEYSER_MINANCABO"]["exonym_candidate_of"], ["TITLE:JANG_DE_PERTUAN"])
        self.assertEqual(t["TITLE:JANG_DE_PERTUAN"]["layer"], "LOCAL_GELAR")
        self.assertEqual(t["TITLE:ACHMET_CHIA_MINANGKABAU"]["layer"], "LOCAL_GELAR")
        self.assertIn("garis nama", t["TITLE:ACHMET_CHIA_MINANGKABAU"]["note"].lower())
        self.assertTrue(all(x["individual_identity_claimed"] is False for x in t.values()))

    def test_seed_achmetchia_clusters_and_bayang_homonym(self):
        h = {x["holder_id"]: x for x in self.d["holders"]}
        clusters = ["H:ACHMETCHIA_SEAL_1667", "H:AGHA_METCHA_LETTER_1667", "H:AGMETTHA_LETTER_1669", "H:ARDIMANTCHIE_1680", "H:ACHMETCHIA_SEAL_1681"]
        for k in clusters:
            self.assertEqual(h[k]["title_line_id"], "TITLE:ACHMET_CHIA_MINANGKABAU", k)
            self.assertEqual(h[k]["identity_status"], "UNRESOLVED")
        self.assertEqual(h["H:ACHMETCHIA_BAYANG_1681"]["title_line_id"], "TITLE:JANG_DE_PERTUAN")  # regent Bayang, bukan raja Minangkabau
        self.assertIn("homonim", h["H:ACHMETCHIA_BAYANG_1681"]["note"].lower())
        links = [l for l in self.d["holder_links"] if l["link_type"] == "POSSIBLE_SAME_HOLDER"]
        self.assertTrue(all(l["status"] == "CANDIDATE" for l in links))
        touching = {frozenset((l["a"], l["b"])) for l in links}
        for a, b in zip(clusters, clusters[1:]):
            self.assertIn(frozenset((a, b)), touching)
        self.assertFalse(any("H:ACHMETCHIA_BAYANG_1681" in (l["a"], l["b"]) for l in links))  # homonim tidak ditautkan
        # surat Agha Metcha tidak menyamakan penulis dengan "Coning van de Manicabo"
        self.assertIn("tidak menyamakan", h["H:AGHA_METCHA_LETTER_1667"]["note"].lower())

    def test_seed_1679_succession_statements(self):
        e = {x["edge_id"]: x for x in self.d["kin_edges"]}
        a = e["K:KEYSER_ADOPTED_SON_1679"]; b = e["K:KEYSER_NEVE_1679"]
        self.assertEqual((a["relation_type"], b["relation_type"]), ("PARENT_CHILD", "OTHER"))  # neve bukan UNCLE_NEPHEW (satu kutipan)
        self.assertEqual({a["from_id"], b["from_id"]}, {"H:KEYSER_LAMA_1679"})
        for x in (a, b):
            self.assertTrue(x["interpretation_caveat"])
            self.assertNotIn("lineage_direction", x)
            self.assertEqual(x["locator"]["volume"], "DR1679")
        h = {x["holder_id"]: x for x in self.d["holders"]}
        self.assertEqual(h["H:KEYSER_LAMA_1679"]["title_line_id"], "TITLE:KEYSER_MINANCABO")
        self.assertEqual(h["H:GEADOPTEERDE_SOON_1679"]["holder_kind"], "UNNAMED_RELATIVE")
        self.assertEqual(h["H:NEVE_1679"]["holder_kind"], "UNNAMED_RELATIVE")

    def test_seed_jang_de_pertuan_holders_and_pretender(self):
        h = {x["holder_id"]: x for x in self.d["holders"]}
        for k in ("H:JDP_NANG_SATIE_1687", "H:JDP_NANG_MOEDA_1687", "H:JDP_PRETENDER_1686"):
            self.assertEqual(h[k]["title_line_id"], "TITLE:JANG_DE_PERTUAN", k)
        self.assertEqual(h["H:JDP_NANG_SATIE_1687"]["evidence"][0]["locator"]["volume"], "CD3")
        self.assertEqual(h["H:JDP_PRETENDER_1686"]["evidence"][0]["locator"]["volume"], "GM05")
        self.assertIn("gewaand", h["H:JDP_PRETENDER_1686"]["note"].lower())
        self.assertIn("editor", h["H:JDP_NANG_SATIE_1687"]["note"].lower())  # oudste/jongste = terjemahan editor
        al = {x["alias_id"]: x for x in self.d["alias_statements"]}
        self.assertEqual(al["AL:DR1680_KEYSER_JDP_ARDIMANTCHIE"]["holder_id"], "H:ARDIMANTCHIE_1680")
        self.assertEqual(al["AL:GM1686_KONINK_JDP_PRETENDER"]["holder_id"], "H:JDP_PRETENDER_1686")
        # pretender tidak ditautkan ke Keyser/Achmetchia
        links = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any("H:JDP_PRETENDER_1686" in pair for pair in links))

    def test_seed_resolved_unclear_rows_jamby_agha_metcha_poeti(self):
        h = {x["holder_id"]: x for x in self.d["holders"]}
        e = {x["edge_id"]: x for x in self.d["kin_edges"]}
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}
        # KIN00103: Radja Jamby, soon des Indrapourisen Keysers (dibaca penuh pada halaman PDF 307, cetak 298)
        self.assertEqual(t["TITLE:KEYSER_INDRAPOERA"]["layer"], "L1_VOC_EXONYM")
        self.assertEqual(h["H:KEYSER_INDRAPOERA_1680"]["title_line_id"], "TITLE:KEYSER_INDRAPOERA")
        self.assertEqual(h["H:RADJA_JAMBY_1680"]["holder_kind"], "NAMED_UNBOUND")
        k = e["K:INDRAPURA_KEYSER_JAMBY_1680"]
        self.assertEqual((k["from_id"], k["to_id"], k["relation_type"], k["kin_term_source"]), ("H:KEYSER_INDRAPOERA_1680", "H:RADJA_JAMBY_1680", "PARENT_CHILD", "soon"))
        self.assertIn("PDF 307", h["H:RADJA_JAMBY_1680"]["note"])
        # KIN00051: pernyataan penulis surat Agha Metcha; pemetaan anak/cucu tidak dinyatakan teks
        for who in ("MONGHAMETSA", "MALASHARSA", "SULEMAN"):
            self.assertEqual(h[f"H:{'SULTHAN' if who=='MONGHAMETSA' else 'RADJA'}_{who}_1667"]["holder_kind"], "NAMED_UNBOUND")
            x = e[f"K:AGHA_METCHA_INDRAPURA_{who}_1667"]
            self.assertEqual((x["from_id"], x["relation_type"], x["confidence"]), ("H:AGHA_METCHA_LETTER_1667", "OTHER", "LOW"))
            self.assertTrue(x["interpretation_caveat"])
            self.assertNotEqual(x["relation_type"], "PARENT_CHILD")
        links = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        for hid in ("H:SULTHAN_MONGHAMETSA_1667", "H:RADJA_MALASHARSA_1667"):
            self.assertFalse(any(hid in pair for pair in links), hid)  # tetap dilarang tanpa glosa penyatu
        suleman_links = [l for l in self.d["holder_links"] if "H:RADJA_SULEMAN_1667" in (l["a"], l["b"])]   # dilonggarkan sempit 2026-12-09 (memo opsi a)
        self.assertTrue(all(l["status"] == "CANDIDATE" and l["link_type"] == "POSSIBLE_SAME_HOLDER" for l in suleman_links))
        self.assertEqual(h["H:RADJA_SULEMAN_1667"]["holder_kind"], "NAMED_UNBOUND")
        # Poeti 1677 (CD3): gouverneur Cottatenga dan 'oom van nachoda Poeti'
        p = h["H:POETI_1677"]
        self.assertEqual((p["title_line_id"], p["evidence"][0]["locator"]["volume"]), ("TITLE:POETY", "CD3"))
        self.assertIn("Cottatenga", p["place_hint"])
        o = e["K:BONGSOE_POETI_OOM_1677"]
        self.assertEqual((o["from_id"], o["to_id"], o["relation_type"], o["kin_term_source"]), ("H:BONGSOE_1677", "H:POETI_1677", "OTHER", "oom"))
        self.assertNotIn("lineage_direction", o)

    def test_seed_researcher_gloss_ahmad_syah(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}
        g = t["TITLE:ACHMET_CHIA_MINANGKABAU"]["researcher_gloss"]
        self.assertIn("Ahmad Syah", g["gloss"]); self.assertEqual(g["status"], "HYPOTHESIS_RESEARCHER")
        self.assertTrue(all(h["identity_status"] == "UNRESOLVED" for h in self.d["holders"] if h.get("title_line_id") == "TITLE:ACHMET_CHIA_MINANGKABAU"))

    def test_seed_quotes_found_at_locators(self):
        """Kutipan harus ada (abaikan spasi/huruf besar) pada rentang baris yang dirujuk."""
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        items = [(e["quote"], e["locator"]) for e in self.d["kin_edges"]]
        for k in ("holders", "alias_statements", "place_notes"):
            for x in self.d[k]:
                if not x.get("evidence"):
                    continue
                items += [(v["quote"], v["locator"]) for v in x["evidence"]]
        cache = {}
        for q, loc in items:
            p = ROOT / loc["file"]
            if not p.exists():
                self.skipTest("korpus tidak ada")
            if "letter_id" in loc:   # surat GM: baris teks_asli dari CSV
                key = (loc["file"], loc["letter_id"])
                if key not in cache:
                    csv.field_size_limit(10 ** 9)
                    with open(p, newline="", encoding="utf-8", errors="replace") as fh:
                        cache[key] = next(r["text_asli"] for r in csv.DictReader(fh) if r["surat_id"] == loc["letter_id"]).split("\n")
                lines = cache[key]
            else:
                lines = cache.setdefault(loc["file"], p.read_text(encoding="utf-8").split("\n"))  # bukan splitlines (\x0c dsb.)
            if loc["file"].startswith("data/research/htr_extracts/"):   # berkas ekstrak HTR: buang penanda 'L<n><tab>'
                lines = [re.sub(r"^L\d+\t", "", x) for x in lines]
            seg = "".join(lines[loc["line_start"] - 1:loc["line_end"]])
            self.assertIn(norm(q), norm(seg), (q, loc))


def structured():
    d = base()
    d["structures"] = [{"structure_id": "STRUCT:X", "label": "X", "evidence": [ev()]}, {"structure_id": "STRUCT:Y", "label": "Y", "evidence": [ev()]}]
    d["seats"] = [{"seat_id": "SEAT:X:1", "structure_id": "STRUCT:X", "label": "Kursi 1", "designation_kind": "DESIGNASI_TOPONIMIK",
                   "individual_identity_claimed": False, "source_forms": ["Plangey"], "evidence": [ev()]}]
    d["structure_edges"] = [{"edge_id": "SE:1", "kind": "MEMBAWAHI", "from_id": "H:A1", "to_id": "SEAT:X:1", "quote": "kutipan uji",
                             "locator": ev()["locator"], "confidence": "MEDIUM"},
                            {"edge_id": "SE:2", "kind": "ASAL_USUL_WILAYAH", "from_id": "STRUCT:X", "to_id": "STRUCT:Y", "quote": "kutipan uji",
                             "locator": ev()["locator"], "confidence": "MEDIUM"}]
    return d


class Structures(unittest.TestCase):
    def test_structured_doc_valid(self):
        self.assertEqual(S.validate(structured()), [])

    def test_seat_must_be_toponymic_designation_not_person_or_title(self):
        d = structured(); d["seats"][0]["designation_kind"] = "GELAR"
        self.assertIn("E_SEAT_AS_TITLE", codes(d))
        d = structured(); d["seats"][0]["individual_identity_claimed"] = True
        self.assertIn("E_SEAT_AS_TITLE", codes(d))
        d = structured(); d["seats"][0]["structure_id"] = "STRUCT:NONE"
        self.assertIn("E_REF_MISSING", codes(d))

    def test_structure_edge_needs_quote_locator_and_known_kind(self):
        d = structured(); d["structure_edges"][0]["quote"] = ""
        self.assertIn("E_STRUCT_EDGE_NO_QUOTE", codes(d))
        d = structured(); del d["structure_edges"][0]["locator"]
        self.assertIn("E_STRUCT_EDGE_NO_QUOTE", codes(d))
        d = structured(); d["structure_edges"][0]["kind"] = "PARENT_CHILD"
        self.assertIn("E_ENUM", codes(d))

    def test_asal_usul_only_between_structures_and_membawahi_never_between_structures(self):
        d = structured(); d["structure_edges"][1]["from_id"] = "H:A1"
        self.assertIn("E_STRUCT_EDGE_ENDPOINT", codes(d))
        d = structured(); d["structure_edges"][0].update(from_id="STRUCT:X", to_id="STRUCT:Y")
        self.assertIn("E_STRUCT_EDGE_ENDPOINT", codes(d))
        d = structured(); d["structure_edges"][0]["to_id"] = "SEAT:NONE"
        self.assertIn("E_REF_MISSING", codes(d))

    def test_multi_polity_title_requires_holder_polity(self):
        d = base(); d["title_lines"][0]["multi_polity"] = True
        self.assertIn("E_POLITY_REQUIRED", codes(d))
        d["holders"][0]["polity"] = "INDRAGIRI"; d["holders"][2]["polity"] = "BAYANG"
        self.assertNotIn("E_POLITY_REQUIRED", codes(d))
        d["holders"][0]["polity"] = "ATLANTIS"
        self.assertIn("E_ENUM", codes(d))


class SeedStructures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))

    def test_bandar_x_four_seats_toponymic_with_researcher_gloss(self):
        seats = {x["seat_id"]: x for x in self.d["seats"] if x["structure_id"] == "STRUCT:BANDAR_X"}
        self.assertEqual(set(seats), {"SEAT:BANDAR_X:PALANGAI", "SEAT:BANDAR_X:KAMBANG", "SEAT:BANDAR_X:BUNGO_PASANG", "SEAT:BANDAR_X:AIR_HAJI"})
        for x in seats.values():
            self.assertEqual(x["structure_id"], "STRUCT:BANDAR_X")
            self.assertEqual(x["designation_kind"], "DESIGNASI_TOPONIMIK")
            self.assertFalse(x["individual_identity_claimed"])
            self.assertEqual(x["gloss_status"], "HYPOTHESIS_RESEARCHER")
        self.assertEqual(seats["SEAT:BANDAR_X:BUNGO_PASANG"]["researcher_gloss"], "Raja Bungo Pasang")
        self.assertEqual(seats["SEAT:BANDAR_X:AIR_HAJI"]["researcher_gloss"], "Raja Air Haji")
        self.assertTrue({"STRUCT:BANDAR_X", "STRUCT:SUNGAI_PAGU"} <= {x["structure_id"] for x in self.d["structures"]})

    def test_origin_edge_sungai_pagu_is_territorial_not_kin(self):
        e_all = [x for x in self.d["structure_edges"] if x["kind"] == "ASAL_USUL_WILAYAH"]
        self.assertGreaterEqual(len(e_all), 2)
        e = [x for x in e_all if x["from_id"] == "STRUCT:BANDAR_X"]
        self.assertEqual(len(e), 1)
        self.assertEqual((e[0]["from_id"], e[0]["to_id"]), ("STRUCT:BANDAR_X", "STRUCT:SUNGAI_PAGU"))
        self.assertEqual(e[0]["locator"]["volume"], "DR1663")
        sal = [x for x in e_all if x["from_id"] == "STRUCT:SALIDO_HOOGE_RAAD"]
        self.assertEqual(len(sal), 1)
        self.assertEqual(sal[0]["to_id"], "STRUCT:BANDAR_X")
        self.assertEqual(sal[0]["locator"]["volume"], "NA8492")
        self.assertFalse(any(k["relation_type"] == "PARENT_CHILD" and ("STRUCT" in k["from_id"] or "SEAT" in k["from_id"]) for k in self.d["kin_edges"]))

    def test_membawahi_chain_samporna_under_pongelou_under_palangai(self):
        ed = {(x["from_id"], x["to_id"]) for x in self.d["structure_edges"] if x["kind"] == "MEMBAWAHI"}
        self.assertIn(("H:PONGELOU_KENDE_MARADJE_1663", "SEAT:BANDAR_X:PALANGAI"), ed)
        self.assertIn(("H:SULTAN_SAMPORNA_1663", "H:PONGELOU_KENDE_MARADJE_1663"), ed)

    def test_jang_de_pertuan_is_multi_polity_with_indragiri_holders(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}["TITLE:JANG_DE_PERTUAN"]
        self.assertTrue(t["multi_polity"])
        h = {x["holder_id"]: x for x in self.d["holders"] if x["title_line_id"] == "TITLE:JANG_DE_PERTUAN"}
        self.assertEqual(h["H:ACHMETCHIA_BAYANG_1681"]["polity"], "BAYANG")
        self.assertEqual(h["H:JDP_PRETENDER_1686"]["polity"], "MINANGKABAU")
        ind = {k: v for k, v in h.items() if v["polity"] == "INDRAGIRI"}
        self.assertEqual(set(ind), {"H:JDP_INDRAGIRI_1664", "H:JDP_INDRAGIRI_1668", "H:JDP_INDRAGIRI_1680"})
        self.assertEqual(ind["H:JDP_INDRAGIRI_1664"]["evidence"][0]["locator"]["volume"], "CD2")

    def test_ahmad_syah_indragiri_named_holder_not_linked_to_minangkabau_or_bayang(self):
        hs = {x["holder_id"]: x for x in self.d["holders"]}
        a = hs["H:AGAMATH_SAGH_INDRAGIRI_1664"]
        self.assertEqual((a["holder_kind"], a["polity"], a["identity_status"]), ("NAMED_UNBOUND", "INDRAGIRI", "UNRESOLVED"))
        al = {x["alias_id"]: x for x in self.d["alias_statements"]}["AL:AGAMATH_INDRAGIRI_1664_1758"]
        self.assertEqual(al["holder_id"], "H:AGAMATH_SAGH_INDRAGIRI_1664")
        self.assertEqual({e["locator"]["volume"] for e in al["evidence"]}, {"CD2", "CD6"})
        self.assertFalse(any("H:AGAMATH_SAGH_INDRAGIRI_1664" in (l["a"], l["b"]) for l in self.d["holder_links"]))
        self.assertFalse(any("H:AGAMATH_SAGH_INDRAGIRI_1664" in (k["from_id"], k["to_id"]) for k in self.d["kin_edges"]))

    def test_structure_quotes_found_at_locators(self):
        norm = lambda s: re.sub(r"\s+", "", s).lower()
        cache = {}
        items = [(v["quote"], v["locator"]) for k in ("structures", "seats") for x in self.d[k] for v in x["evidence"]]
        items += [(x["quote"], x["locator"]) for x in self.d["structure_edges"]]
        self.assertGreaterEqual(len(items), 10)
        for q, loc in items:
            p = ROOT / loc["file"]
            if not p.exists():
                self.skipTest("korpus tidak ada")
            lines = cache.setdefault(loc["file"], p.read_text(encoding="utf-8").split("\n"))
            self.assertIn(norm(q), norm("".join(lines[loc["line_start"] - 1:loc["line_end"]])), (q, loc))


class SeedMamoulia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}

    def test_mamoulia_title_line_multi_polity_not_a_person(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}["TITLE:MAMOULIA"]
        self.assertTrue(t["multi_polity"])
        self.assertFalse(t["individual_identity_claimed"])
        self.assertIn("belum diketahui", t["note"].lower())              # gelar/nama/sebutan belum ditetapkan
        mine = {k: v for k, v in self.h.items() if v.get("title_line_id") == "TITLE:MAMOULIA"}
        self.assertEqual({v["polity"] for v in mine.values()}, {"ACEH", "BAYANG", "BANDAR_X"})
        self.assertEqual(set(mine), {"H:MAMOLIA_ACEH_1640", "H:SULTAN_MAMOULIA_BAYANG_1663", "H:RADJA_MAMOULIA_SILLIDA_1663", "H:SULTAN_MAMOULIA_BAYANG_1681"})
        self.assertEqual(mine["H:RADJA_MAMOULIA_SILLIDA_1663"]["period"], "1663-1664")

    def test_vermaegschapt_edges_are_other_with_caveat_not_marriage(self):
        ke = {k["edge_id"]: k for k in self.d["kin_edges"]}
        for eid in ("K:MAMOULIA_SILLIDA_VERMAEGSCHAPT_INDRAPURA_1664", "K:MAMOULIA_SILLIDA_VERMAEGSCHAPT_BAYANG_1664"):
            k = ke[eid]
            self.assertEqual(k["relation_type"], "OTHER")                 # maagschap = kerabat umum; bukan perkawinan atau arah garis
            self.assertEqual(k["kin_term_source"], "vermaegschapt")
            self.assertTrue(k["interpretation_caveat"])
            self.assertEqual(k["from_id"], "H:RADJA_MAMOULIA_SILLIDA_1663")
            self.assertEqual(k["locator"]["volume"], "DR1664")
        self.assertEqual(self.h["H:KONING_INDRAPURA_1664"]["holder_kind"], "UNNAMED_RELATIVE")
        self.assertEqual(self.h["H:KONING_BAYANG_1664"]["holder_kind"], "UNNAMED_RELATIVE")

    def test_sillida_and_batangcapas_mamoulia_only_candidate_link(self):
        lk = [l for l in self.d["holder_links"] if {l["a"], l["b"]} == {"H:RADJA_MAMOULIA_SILLIDA_1663", "H:RADJA_MAMOELIA_1673"}]
        self.assertEqual(len(lk), 1)
        self.assertEqual((lk[0]["link_type"], lk[0]["status"]), ("POSSIBLE_SAME_HOLDER", "CANDIDATE"))
        self.assertIn("bukan bukti", lk[0]["basis"].lower())
        # Bayang dan Aceh tidak ditautkan ke Sillida
        pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        for other in ("H:SULTAN_MAMOULIA_BAYANG_1663", "H:SULTAN_MAMOULIA_BAYANG_1681", "H:MAMOLIA_ACEH_1640"):
            self.assertFalse(any(other in p for p in pairs), other)


class SeedSusterszone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}

    def test_susterszone_1674_holders_and_edge(self):
        k = self.h["H:KEYSER_MANICABO_1674"]
        self.assertEqual((k["holder_kind"], k["title_line_id"], k["period"]), ("TITLED_AT_TIME", "TITLE:KEYSER_MINANCABO", "1674"))
        z = self.h["H:SUSTERSZONE_KEYSER_1674"]
        self.assertEqual((z["holder_kind"], z["identity_status"]), ("UNNAMED_RELATIVE", "UNRESOLVED"))
        ke = {e["edge_id"]: e for e in self.d["kin_edges"]}["K:KEYSER_SUSTERSZONE_1674"]
        self.assertEqual((ke["from_id"], ke["to_id"], ke["relation_type"]), ("H:KEYSER_MANICABO_1674", "H:SUSTERSZONE_KEYSER_1674", "SUCCESSION_WITHIN_KIN"))
        self.assertEqual(ke["kin_term_source"], "susterszone")
        self.assertEqual(ke["locator"]["volume"], "GM03")
        self.assertIn("geruchten", ke["interpretation_caveat"].lower())      # kabar, bukan konfirmasi
        self.assertNotEqual(ke["relation_type"], "UNCLE_NEPHEW")              # satu istilah tidak cukup untuk mamak-kemenakan
        self.assertNotIn("lineage_direction", ke)

    def test_1674_successor_not_linked_to_other_holders_by_name(self):
        pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any("H:SUSTERSZONE_KEYSER_1674" in p for p in pairs))
        self.assertEqual({p for p in pairs if "H:KEYSER_MANICABO_1674" in p}, {frozenset({"H:KEYSER_MANICABO_1674", "H:KEYSER_OVERLEDEN_1676"}), frozenset({"H:KEYSER_MANICABO_1674", "H:AGMETCHIA_OVERLEDEN_1680"})})   # hanya kandidat ke Keyser wafat 1676 dan Agmet-chia wafat 1680
        al = [a for a in self.d["alias_statements"] if a["holder_id"] in ("H:SUSTERSZONE_KEYSER_1674", "H:KEYSER_MANICABO_1674")]
        self.assertEqual(al, [])


class WestenenkStructure(unittest.TestCase):
    def test_lit_westenenk_locator_and_rantau_edge(self):
        loc = {"volume": "LIT-WESTENENK", "file": "docs/westenenk_nagari.md", "line_start": 1549, "line_end": 1549}
        d = structured(); d["structure_edges"][0]["locator"] = loc
        self.assertEqual(S.validate(d), [])
        d = structured(); d["structure_edges"][0]["locator"] = dict(loc, file="docs/other.md")
        self.assertIn("E_STRUCT_EDGE_NO_QUOTE", codes(d))
        d = structured(); d["seats"][0]["designation_kind"] = "JABATAN_ADAT_BERTEMPAT"
        self.assertEqual(S.validate(d), [])
        d = structured(); d["structure_edges"].append({"edge_id": "SE:3", "kind": "RANTAU_PENGARUH", "from_id": "SEAT:X:1", "to_id": "STRUCT:Y",
                                                       "quote": "kutipan uji", "locator": ev()["locator"], "confidence": "LOW"})
        self.assertEqual(S.validate(d), [])
        d["structure_edges"][-1]["from_id"] = "H:A1"
        self.assertIn("E_STRUCT_EDGE_ENDPOINT", codes(d))                      # rantau hanya dari kursi ke struktur


class SeedBasaAmpekBalai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.seats = {x["seat_id"]: x for x in cls.d["seats"]}
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}

    def test_basa_ampek_balai_seats_from_westenenk(self):
        bab = {k: v for k, v in self.seats.items() if v["structure_id"] == "STRUCT:BASA_AMPEK_BALAI"}
        self.assertEqual(set(bab), {"SEAT:BAB:BANDAHARO_TITAH", "SEAT:BAB:KALI", "SEAT:BAB:MACHOEDOEM", "SEAT:BAB:INDOMO", "SEAT:BAB:TOEAN_GADANG"})
        for v in bab.values():
            self.assertEqual(v["designation_kind"], "JABATAN_ADAT_BERTEMPAT")
            self.assertFalse(v["individual_identity_claimed"])
            self.assertEqual(v["evidence"][0]["locator"]["volume"], "LIT-WESTENENK")
        self.assertIn("Soengai", bab["SEAT:BAB:BANDAHARO_TITAH"]["source_forms"][0] + " ".join(bab["SEAT:BAB:BANDAHARO_TITAH"]["source_forms"]))
        st = {x["structure_id"]: x for x in self.d["structures"]}["STRUCT:BASA_AMPEK_BALAI"]
        self.assertIn("overlevering", st["note"].lower())                    # tradisi dicatat Westenenk, bukan atestasi sezaman

    def test_titah_rantau_reaches_banda_sapuluh_and_bayang_not_padang(self):
        r = [e for e in self.d["structure_edges"] if e["kind"] == "RANTAU_PENGARUH" and e["from_id"] == "SEAT:BAB:BANDAHARO_TITAH"]
        self.assertEqual({e["to_id"] for e in r}, {"STRUCT:BANDAR_X", "STRUCT:BAYANG"})
        self.assertFalse(any("PADANG" in e["to_id"] for e in r))             # Padang termasuk rantau Indomo menurut teks, bukan Titah
        indomo = [e for e in self.d["structure_edges"] if e["from_id"] == "SEAT:BAB:INDOMO"]
        self.assertTrue(indomo and all(e["kind"] == "RANTAU_PENGARUH" for e in indomo))

    def test_gm_editor_notes_confirm_bandaharo_titah_and_bandar_nan_sapuloh(self):
        e = {x["edge_id"]: x for x in self.d["structure_edges"]}["SE:TITAH_RANTAU_BANDAR_NAN_SAPULOH_GM4"]
        self.assertEqual((e["kind"], e["from_id"], e["to_id"], e["locator"]["volume"]), ("RANTAU_PENGARUH", "SEAT:BAB:BANDAHARO_TITAH", "STRUCT:BANDAR_X", "GM04"))
        self.assertIn("catatan editor", e["note"].lower())                 # Coolhaas (abad ke-20), bukan atestasi sezaman
        ev = self.seats["SEAT:BAB:BANDAHARO_TITAH"]["evidence"]
        self.assertTrue(any(v["locator"]["volume"] == "GM07" for v in ev))  # 1714: Bandaharo atau Tuanku Tilah van Sungai Tarap
        self.assertTrue(any("Tilah" in v["quote"] or "Soungy Trap" in v["quote"] for v in ev))

    def test_siry_nara_title_line_with_researcher_gloss_and_no_forced_link(self):
        t = {x["title_line_id"]: x for x in self.d["title_lines"]}["TITLE:SIRY_NARA"]
        self.assertFalse(t["individual_identity_claimed"])
        self.assertEqual(t["researcher_gloss"]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("Sutan Sinaro", t["researcher_gloss"]["gloss"])
        self.assertIn("Wangsa", t["note"])                                   # 'Siry Nara Wangsa' (utusan Aceh 1659) dicatat sebagai bentuk lain yang tidak disatukan
        mine = {k: v for k, v in self.h.items() if v.get("title_line_id") == "TITLE:SIRY_NARA"}
        self.assertEqual({v["polity"] for v in mine.values()}, {"BANDAR_X"})
        self.assertEqual({k for k in mine}, {"H:SIRE_NARE_BONGE_PASSANG_1663", "H:SIERE_NARA_SILLIDA_1667", "H:SIERI_NARA_SILLIDA_1669", "H:SIRY_NARA_SILLIDA_1672", "H:SIRRE_NARRA_SILLIDA_1680", "H:SIRRENARRA_SILLIDA_1682", "H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671", "H:DATON_SIRI_NARA_SILLIDA_1687", "H:PANGLIMA_SIRI_NARA_SALIDO_1759"})  # 1682: NA 8488; 1687: Daton Sirij Narra (NA 8492 f.0275, terpisah dari Radja Carbouw); 1759: Panglima Siri Nara Salido
        self.assertEqual(mine["H:SIRE_NARE_BONGE_PASSANG_1663"]["place_hint"], "Bonge Passang (dekat Sillida)")
        pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any(k in p for k in mine for p in pairs))           # tidak ada tautan otomatis antar-tahun; hanya garis gelar yang sama


class SeedKeyserSuccession1676(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}
        cls.k = {x["edge_id"]: x for x in cls.d["kin_edges"]}

    def test_1676_four_bandhaars_agreement_son_and_cousin(self):
        d = self.h["H:KEYSER_OVERLEDEN_1676"]; s = self.h["H:SOON_KEYSER_1676"]; c = self.h["H:COUSIJN_KEYSER_1676"]
        self.assertEqual((d["title_line_id"], s["holder_kind"], c["holder_kind"]), ("TITLE:KEYSER_MINANCABO", "UNNAMED_RELATIVE", "UNNAMED_RELATIVE"))
        for x in (d, s, c):
            self.assertEqual(x["evidence"][0]["locator"]["volume"], "GM04")
            self.assertEqual(x["identity_status"], "UNRESOLVED")
        son = self.k["K:KEYSER_SOON_1676"]; cz = self.k["K:KEYSER_COUSIJN_1676"]
        self.assertEqual((son["relation_type"], son["kin_term_source"]), ("PARENT_CHILD", "soon"))
        self.assertTrue(son["interpretation_caveat"])                       # soon wajib caveat
        self.assertEqual((cz["relation_type"], cz["kin_term_source"]), ("OTHER", "cousijn"))
        self.assertIn("geruchten", (son["interpretation_caveat"] + cz["interpretation_caveat"]).lower())
        self.assertIn("kabar", self.h["H:KEYSER_OVERLEDEN_1676"]["note"].lower())

    def test_1676_deceased_only_candidate_link_to_1674(self):
        lk = [l for l in self.d["holder_links"] if {l["a"], l["b"]} == {"H:KEYSER_OVERLEDEN_1676", "H:KEYSER_MANICABO_1674"}]
        self.assertEqual(len(lk), 1)
        self.assertEqual((lk[0]["link_type"], lk[0]["status"]), ("POSSIBLE_SAME_HOLDER", "CANDIDATE"))
        pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any("H:SUSTERSZONE_KEYSER_1674" in p for p in pairs))   # susterszone 1674 tidak ditautkan ke anak/sepupu 1676 maupun 1679


class SeedKeyser1679Division(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}

    def test_1676_and_1679_divisions_only_candidate_links(self):
        want = {("H:SOON_KEYSER_1676", "H:GEADOPTEERDE_SOON_1679"), ("H:COUSIJN_KEYSER_1676", "H:NEVE_1679"), ("H:KEYSER_OVERLEDEN_1676", "H:KEYSER_LAMA_1679")}
        got = {(l["a"], l["b"]) for l in self.d["holder_links"] if (l["a"], l["b"]) in want}
        self.assertEqual(got, want)
        for l in self.d["holder_links"]:
            if (l["a"], l["b"]) in want:
                self.assertEqual((l["link_type"], l["status"]), ("POSSIBLE_SAME_HOLDER", "CANDIDATE"))
                self.assertIn("bukan bukti", l["basis"].lower())
        basis = " ".join(l["basis"] for l in self.d["holder_links"] if (l["a"], l["b"]) in want).lower()
        self.assertIn("buytenkant", basis); self.assertIn("binnenkant", basis)       # sisi luar/dalam sebagai dasar kecocokan

    def test_califatoela_1679_vassal_of_old_keyser_not_the_keyser(self):
        c = self.h["H:CALIFATOELA_1679"]
        self.assertEqual((c["holder_kind"], c["identity_status"]), ("NAMED_UNBOUND", "UNRESOLVED"))
        self.assertEqual(c["evidence"][0]["locator"]["volume"], "DR1679")
        e = {x["edge_id"]: x for x in self.d["structure_edges"]}["SE:CALIFATOELA_VASSAL_KEYSER_LAMA_1679"]
        self.assertEqual((e["kind"], e["from_id"], e["to_id"]), ("MEMBAWAHI", "H:CALIFATOELA_1679", "H:KEYSER_LAMA_1679"))
        a = self.h["H:AHHMADSCHAAH_1679"]
        self.assertEqual((a["title_line_id"], a["period"]), ("TITLE:ACHMET_CHIA_MINANGKABAU", "1679"))
        lk = [l for l in self.d["holder_links"] if {l["a"], l["b"]} == {"H:AHHMADSCHAAH_1679", "H:CALIFATOELA_1679"}]
        self.assertEqual(len(lk), 1); self.assertEqual(lk[0]["status"], "CANDIDATE")
        pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any("H:AHHMADSCHAAH_1679" in p and "H:KEYSER_LAMA_1679" in p for p in pairs))      # Ahhmadschaah bukan Keyser yang wafat


class SeedContract1680(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}

    def test_cdxxxix_1680_names_deceased_king_agmetchia_and_four_bandares_at_war(self):
        a = self.h["H:AGMETCHIA_OVERLEDEN_1680"]
        self.assertEqual((a["title_line_id"], a["period"], a["identity_status"]), ("TITLE:ACHMET_CHIA_MINANGKABAU", "1680", "UNRESOLVED"))
        self.assertEqual(a["evidence"][0]["locator"]["volume"], "CD3")
        self.assertIn("overlyden", a["evidence"][0]["quote"])
        lk = {frozenset((l["a"], l["b"])): l for l in self.d["holder_links"]}
        for other in ("H:KEYSER_MANICABO_1674", "H:KEYSER_OVERLEDEN_1676"):
            l = lk[frozenset(("H:AGMETCHIA_OVERLEDEN_1680", other))]
            self.assertEqual((l["link_type"], l["status"]), ("POSSIBLE_SAME_HOLDER", "CANDIDATE"))
            self.assertIn("bukan bukti", l["basis"].lower())
        self.assertFalse(any("H:AHHMADSCHAAH_1679" in p and "H:AGMETCHIA_OVERLEDEN_1680" in p for p in lk))   # Ahhmadschaah 1679 bukan yang wafat

    def test_sirre_narra_signs_1680(self):
        s = self.h["H:SIRRE_NARRA_SILLIDA_1680"]
        self.assertEqual((s["title_line_id"], s["polity"], s["period"]), ("TITLE:SIRY_NARA", "BANDAR_X", "1680"))
        self.assertEqual(s["evidence"][0]["locator"]["volume"], "CD3")


class SeedBatangKapasSungaiPagu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}
        cls.st = {x["structure_id"]: x for x in cls.d.get("structures", [])}
        cls.seats = {x["seat_id"]: x for x in cls.d.get("seats", [])}
        cls.se = {x["edge_id"]: x for x in cls.d.get("structure_edges", [])}

    def test_batang_kapas_and_sungai_pagu_structures_and_seats(self):
        self.assertIn("STRUCT:BATANG_KAPAS", self.st)
        self.assertIn("de spijskamer van de Zuijd", self.st["STRUCT:BATANG_KAPAS"]["researcher_gloss"])
        bk_seats = {k for k, v in self.seats.items() if v["structure_id"] == "STRUCT:BATANG_KAPAS"}
        self.assertEqual(bk_seats, {
            "SEAT:BATANG_KAPAS:KENDE_MARADJA",
            "SEAT:BATANG_KAPAS:RADJA_CONTO",
            "SEAT:BATANG_KAPAS:EMPAT_HOOFDPONGHOULOUS",
        })
        self.assertIn("Pangulu Kando Marajo", self.seats["SEAT:BATANG_KAPAS:KENDE_MARADJA"]["researcher_gloss"])
        self.assertIn("Rajo Koto", self.seats["SEAT:BATANG_KAPAS:RADJA_CONTO"]["researcher_gloss"])
        self.assertIn("SEAT:SUNGAI_PAGU:PONGLOUS", self.seats)
        self.assertTrue(all(v["individual_identity_claimed"] is False for v in self.seats.values()))

    def test_four_bandar_x_1663_branches_complete_and_no_kende_kanda_merge(self):
        pairs = {(e["kind"], e["from_id"], e["to_id"]) for e in self.se.values()}
        expected_membawahi = {
            ("MEMBAWAHI", "H:PONGELOU_KENDE_MARADJE_1663", "SEAT:BANDAR_X:PALANGAI"),
            ("MEMBAWAHI", "H:SIRE_INDRA_PALAWANG_1663", "H:PONGELOU_KENDE_MARADJE_1663"),
            ("MEMBAWAHI", "H:SULTAN_SAMPORNA_1663", "H:PONGELOU_KENDE_MARADJE_1663"),
            ("MEMBAWAHI", "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663", "SEAT:BANDAR_X:KAMBANG"),
            ("MEMBAWAHI", "H:RADJA_MAMET_SILLIDA_1663", "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663"),
            ("MEMBAWAHI", "H:PONGELOU_DATTO_SATTY_LAKITHAN_1663", "SEAT:BANDAR_X:BUNGO_PASANG"),
            ("MEMBAWAHI", "H:SIRE_NARE_BONGE_PASSANG_1663", "H:PONGELOU_DATTO_SATTY_LAKITHAN_1663"),
            ("MEMBAWAHI", "H:PONGELOU_RADJA_INDRA_MOEDA_1663", "SEAT:BANDAR_X:AIR_HAJI"),
            ("MEMBAWAHI", "H:RADJA_LILLA_SITTIA_SILLIDA_1663", "H:PONGELOU_RADJA_INDRA_MOEDA_1663"),
            ("MEMBAWAHI", "H:TOMBESIE_SILLIDA_1663", "H:PONGELOU_RADJA_INDRA_MOEDA_1663"),
        }
        self.assertTrue(expected_membawahi <= pairs)
        self.assertIn(("ASAL_USUL_WILAYAH", "STRUCT:BATANG_KAPAS", "STRUCT:BANDAR_X"), pairs)
        self.assertIn(("ASAL_USUL_WILAYAH", "STRUCT:BATANG_KAPAS", "STRUCT:SUNGAI_PAGU"), pairs)
        self.assertIn(("RANTAU_PENGARUH", "SEAT:SUNGAI_PAGU:PONGLOUS", "STRUCT:BANDAR_X"), pairs)

        k63 = self.h["H:PONGELOU_KENDE_MARADJE_1663"]
        k86 = self.h["H:PONGELOU_KANDA_MARADJA_BATANG_KAPAS_1686"]
        self.assertEqual((k63["period"], k63["identity_status"]), ("1663", "UNRESOLVED"))
        self.assertEqual((k86["period"], k86["identity_status"]), ("1686", "UNRESOLVED"))
        link_pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertNotIn(frozenset(("H:PONGELOU_KENDE_MARADJE_1663", "H:PONGELOU_KANDA_MARADJA_BATANG_KAPAS_1686")), link_pairs)
        self.assertEqual(self.h["H:EMPAT_HOOFDPONGHOULOUS_BATANG_KAPAS_1755"]["evidence"][0]["locator"]["volume"], "CD6")
        self.assertEqual(self.h["H:KOLEKTIF_REGENT_BATANG_KAPAS_1756"]["evidence"][0]["locator"]["volume"], "GM13")


class SeedLimoKaumDuachelasIndermasyah(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}
        cls.st = {x["structure_id"]: x for x in cls.d.get("structures", [])}
        cls.seats = {x["seat_id"]: x for x in cls.d.get("seats", [])}
        cls.se = {x["edge_id"]: x for x in cls.d.get("structure_edges", [])}

    def test_limo_kaum_and_suruaso_structures_and_holders(self):
        self.assertIn("STRUCT:LIMO_KAUM", self.st)
        self.assertIn("STRUCT:PAGARUYUNG_SURUASO", self.st)
        self.assertIn("SEAT:LIMO_KAUM:NEGERI_BAWAHAN", self.seats)
        self.assertIn("SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN", self.seats)
        self.assertTrue(all(v["individual_identity_claimed"] is False for v in self.seats.values()))

        new_ids = (
            "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687",
            "H:JDP_INDERMASYAH_SURUASO_1687",
            "H:RADJA_PIAMAN_PARA_BANDAR_X_1686",
            "H:RADJA_CHELEMAN_MAJUTTA_1687",
            "H:KOLEKTIF_LIMO_KAUM_1721",
        )
        for hid in new_ids:
            self.assertEqual(self.h[hid]["identity_status"], "UNRESOLVED", hid)

        pairs = {(e["kind"], e["from_id"], e["to_id"]) for e in self.se.values()}
        for edge in (
            ("MEMBAWAHI", "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687", "SEAT:LIMO_KAUM:NEGERI_BAWAHAN"),
            ("MEMBAWAHI", "H:KOLEKTIF_LIMO_KAUM_1721", "SEAT:LIMO_KAUM:NEGERI_BAWAHAN"),
            ("MEMBAWAHI", "H:JDP_INDERMASYAH_SURUASO_1687", "SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN"),
            ("MEMBAWAHI", "H:RADJA_SOEROEASSA_MINANGKABAU_1721", "SEAT:PAGARUYUNG_SURUASO:JANG_DEPERTUAN"),
        ):
            self.assertIn(edge, pairs)

        link_pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertNotIn(frozenset(("H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687", "H:JDP_PRETENDER_1686")), link_pairs)
        self.assertNotIn(frozenset(("H:JDP_INDERMASYAH_SURUASO_1687", "H:RADJA_SOEROEASSA_MINANGKABAU_1721")), link_pairs)


class SeedMultiClaimKeyserPainanIndrapura(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(SEED.read_text(encoding="utf-8"))
        cls.h = {x["holder_id"]: x for x in cls.d["holders"]}
        cls.st = {x["structure_id"]: x for x in cls.d.get("structures", [])}
        cls.seats = {x["seat_id"]: x for x in cls.d.get("seats", [])}
        cls.se = {x["edge_id"]: x for x in cls.d.get("structure_edges", [])}
        cls.links = {x["link_id"]: x for x in cls.d.get("holder_links", [])}

    def test_indrapura_menjuta_and_painan_structures_and_links(self):
        self.assertIn("STRUCT:INDRAPURA_MENJUTA_1680_1692", self.st)
        self.assertIn("STRUCT:PAINAN_AKTA_1687", self.st)
        for sid in (
            "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA",
            "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA",
            "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP",
        ):
            self.assertIn(sid, self.seats)
            self.assertIs(self.seats[sid]["individual_identity_claimed"], False)

        for hid in (
            "H:KEYSER_MAMETCHIA_MAJUTTE_1689",
            "H:RADJA_ADIL_INDRAPURA_1689",
            "H:JDP_MAJUTTE_1689",
            "H:SIRY_PADO_PIAMANPARE_1687",
        ):
            self.assertEqual(self.h[hid]["identity_status"], "UNRESOLVED", hid)

        pairs = {(e["kind"], e["from_id"], e["to_id"]) for e in self.se.values()}
        for edge in (
            ("MEMBAWAHI", "H:KEYSER_INDRAPOERA_1680", "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA"),
            ("MEMBAWAHI", "H:SULTHAN_MAMET_CHIA_INDRAPURA_1681", "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA"),
            ("MEMBAWAHI", "H:KEYSER_MAMETCHIA_MAJUTTE_1689", "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA"),
            ("MEMBAWAHI", "H:SULTHAN_INDRAPOERA_AFGEWEKEN_1692", "SEAT:INDRAPURA_MENJUTA:KEYSER_INDRAPURA"),
            ("MEMBAWAHI", "H:RADJA_CHELEMAN_MAJUTTA_1687", "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA"),
            ("MEMBAWAHI", "H:JDP_MAJUTTE_1689", "SEAT:INDRAPURA_MENJUTA:MENJUTA_PERANTARA"),
            ("MEMBAWAHI", "H:JDP_NANG_SATIE_1687", "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP"),
            ("MEMBAWAHI", "H:JDP_NANG_MOEDA_1687", "SEAT:PAINAN_AKTA_1687:KONTRAK_JDP"),
        ):
            self.assertIn(edge, pairs)

        for lid in (
            "LK:DUACHELAS_1687_JDP_NANG_SATIE_PAINAN",
            "LK:DUACHELAS_1687_JDP_NANG_MOEDA_PAINAN",
            "LK:PIAMAN_PARA_1686_SIRY_PADO_1687",
            "LK:SULTHAN_MAMET_CHIA_1681_KEYSER_MAMETCHIA_1689",
        ):
            self.assertEqual(self.links[lid]["status"], "CANDIDATE", lid)

        link_pairs = {frozenset((l["a"], l["b"])) for l in self.d["holder_links"]}
        self.assertFalse(any("H:JDP_PRETENDER_1686" in p for p in link_pairs))
        self.assertNotIn(frozenset(("H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687", "H:JDP_INDERMASYAH_SURUASO_1687")), link_pairs)
        self.assertNotIn(frozenset(("H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687", "H:JDP_MAJUTTE_1689")), link_pairs)

    def test_na8492_verification_and_multiclaim_viz_export(self):
        import csv
        import zipfile

        scans = ("0068", "0069", "0070", "0077", "0078", "0079", "0080", "0218")
        zip_path = ROOT / "docs/HTR results VOC TXT/8492.zip"
        zf = zipfile.ZipFile(zip_path) if zip_path.exists() else None
        try:
            for sc in scans:
                p = ROOT / f"data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_{sc}.txt"
                lines = p.read_text(encoding="utf-8").splitlines()
                self.assertEqual(lines[1], "# source_kind=HTR_MESIN status=HTR_DIVERIFIKASI_PENELITI", sc)
                if zf is not None:
                    raw = zf.read(f"NL-HaNA_1.04.02_8492_{sc}.txt").decode("utf-8").splitlines()
                    self.assertEqual(lines[3:], [f"L{i}\t{ln}" for i, ln in enumerate(raw, 1)], sc)
        finally:
            if zf is not None:
                zf.close()

        def norm_txt(s):
            return re.sub(r"\s+", "", s.replace("\u00ad", "").replace("- ", "").replace("’", "'")).lower()

        with open(ROOT / "data/research/adat_tree/na8492_htr_verification_audit.csv", encoding="utf-8") as fh:
            audit_rows = list(csv.DictReader(fh))
        self.assertEqual(len(audit_rows), 10)
        for r in audit_rows:
            cpath = ROOT / r["corroborating_file"]
            if cpath.exists():
                clines = cpath.read_text(encoding="utf-8", errors="ignore").split("\n")
                seg = " ".join(clines[int(r["corroborating_line_start"]) - 1:int(r["corroborating_line_end"])])
                self.assertIn(norm_txt(r["corroborating_quote"]), norm_txt(seg), r["audit_id"])

        with open(ROOT / "data/research/adat_tree/multiclaim_keyser_jdp_1680_1692.csv", encoding="utf-8") as fh:
            mc_rows = list(csv.DictReader(fh))
        self.assertEqual(len(mc_rows), 6)
        for r in mc_rows:
            lpath = ROOT / r["locator_file"]
            if lpath.exists():
                llines = lpath.read_text(encoding="utf-8", errors="ignore").split("\n")
                if "htr_extracts/" in r["locator_file"]:
                    llines = [re.sub(r"^L\d+\t", "", x) for x in llines]
                seg = " ".join(llines[int(r["locator_line_start"]) - 1:int(r["locator_line_end"])])
                self.assertIn(norm_txt(r["quote"]), norm_txt(seg), r["arena_id"])

        viz = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))
        mc = viz["multiclaim_keyser"]
        self.assertEqual(len(mc["arenas"]), 6)
        self.assertEqual(len(mc["na8492_audit"]), 10)
        self.assertNotRegex(json.dumps(mc, ensure_ascii=False), r"(terbukti|dikonfirmasi|membuktikan|CONFIRMED|\bdominan\b)")


if __name__ == "__main__":
    unittest.main()
