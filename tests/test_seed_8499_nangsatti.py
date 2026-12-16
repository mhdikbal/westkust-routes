"""Seed 8499 (1706-1707: Sultan Muhametchia wafat, Radja Achmetchia, Radja Passisir muda, Radja Itam, Datou Bandara) dan garis gelar
Radja Nangsatti (Moro Tambang/Sillida) + Radja Nang Voetij. Tanpa tautan identitas; hubungan dengan VOC dicatat di voc_affiliation."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
HM = {h["holder_id"]: h for h in SEED["holders"]}
KM = {k["edge_id"]: k for k in SEED["kin_edges"]}
MARK = "[seed_8499_nangsatti]"


class Seed8499(unittest.TestCase):
    def test_holders_present_and_marked(self):
        ids = {h["holder_id"] for h in SEED["holders"] if MARK in (h.get("note") or "")}
        self.assertEqual(ids, {"H:SULTAN_MUHAMETCHIA_WAFAT_1706", "H:RADJA_ACHMETCHIA_INDRAPURA_1707", "H:RADJA_PASSISIR_INDRAPURA_1706_1707", "H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671",
                               "H:RADJA_ITAM_TROUSSANG_1707", "H:DATOU_BANDARA_PADANG_1706", "H:RADJA_NANGSATTI_MORO_TAMBANG_1671",
                               "H:RADJA_NANGSATTI_SILLIDA_1728", "H:RADJA_NANGSATTI_SEGOENTOR_1707", "H:RADJA_NANGSATTI_AYER_BANGIS_1710", "H:DATOU_NANG_SATTIJ_TIGALAROS_1712", "H:RADJA_NANG_SATIJ_SIGOUNTOR_1725", "H:RADJA_NANGSATTI_PRIAMAN_1733", "H:RADJA_NANGSATTI_SILLIDA_1740",
                               "H:RADJA_NANG_VOETIJ_1716_1720", "H:ISTRI_NANG_VOETIJ_1716"})

    def test_kin_edges(self):
        e = KM["K:ACHMETCHIA_1707_ANAK_SULTAN_MUHAMETCHIA"]
        self.assertEqual((e["from_id"], e["to_id"], e["relation_type"]), ("H:SULTAN_MUHAMETCHIA_WAFAT_1706", "H:RADJA_ACHMETCHIA_INDRAPURA_1707", "PARENT_CHILD"))
        self.assertIn("soons van den overleden ouden sulthan muhametchia", e["quote"])
        m = KM["K:PASSISIR_1707_IBU_PARAMPOAN"]
        self.assertEqual((m["from_id"], m["to_id"]), ("H:RADJA_PARAMPOAN_A_INDRAPURA_1707", "H:RADJA_PASSISIR_INDRAPURA_1706_1707"))
        self.assertIn("KM:NANG_VOETIJ_1716_ISTRI", {"KM:" + k.split("K:")[1] for k in KM if k.startswith("K:NANG_VOETIJ")})
        # Achmetchia dan Passisir: hubungan tidak dinyatakan, jadi tidak ada sisi di antara keduanya
        self.assertFalse([k for k in SEED["kin_edges"] if {k["from_id"], k["to_id"]} == {"H:RADJA_ACHMETCHIA_INDRAPURA_1707", "H:RADJA_PASSISIR_INDRAPURA_1706_1707"}])

    def test_nangsatti_title_line(self):
        t = [x for x in SEED["title_lines"] if x["title_line_id"] == "TITLE:RADJA_NANGSATTI"][0]
        self.assertEqual(t["layer"], "LOCAL_GELAR")
        self.assertFalse(t["individual_identity_claimed"])
        self.assertEqual(t["researcher_gloss"]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("Nang Voetij", t["researcher_gloss"]["gloss"])
        on = {h["holder_id"] for h in SEED["holders"] if h["title_line_id"] == "TITLE:RADJA_NANGSATTI"}
        self.assertTrue({"H:RADJA_NANGSATTI_MORO_TAMBANG_1671", "H:RADJA_NANGSATTI_SILLIDA_1728", "H:RADJA_NANGSATTI_PRIAMAN_1733", "H:RADJA_NANGSATTI_SILLIDA_1740", "H:RADJA_NANGSATTI_SEGOENTOR_1707", "H:RADJA_NANGSATTI_AYER_BANGIS_1710", "H:DATOU_NANG_SATTIJ_TIGALAROS_1712", "H:RADJA_NANG_SATIJ_SIGOUNTOR_1725", "H:RADJA_NANGSATTY_PADANG_1705"} <= on)
        self.assertIn("di setiap tempat", t["researcher_gloss"]["gloss"])
        self.assertIn("saudara tiri", t["researcher_gloss"]["gloss"])
        self.assertIn("Westenenk", t["researcher_gloss"]["gloss"])
        self.assertIn("satu lokasi", t["researcher_gloss"]["gloss"])
        self.assertIsNone(HM["H:RADJA_NANG_VOETIJ_1716_1720"]["title_line_id"])     # Nang Voetij = Nangsatti hanya hipotesis peneliti

    def test_datou_bandara_on_bendahara_line_with_gloss(self):
        h = HM["H:DATOU_BANDARA_PADANG_1706"]
        self.assertEqual(h["title_line_id"], "TITLE:BENDAHARA")
        self.assertIn("Datuk Bandaro", h["note"])

    def test_no_identity_links_added(self):
        for l in SEED["holder_links"]:
            self.assertNotIn(MARK, json.dumps(l))
            self.assertFalse({l["a"], l["b"]} & {h for h in HM if MARK in (HM[h].get("note") or "")})

    def test_evidence_is_verbatim_htr(self):
        for h in SEED["holders"]:
            if MARK in (h.get("note") or ""):
                self.assertIn("HTR_UNCHECKED", h["note"])
                self.assertTrue(h["evidence"])

    def test_nangsatti_1724_1729_1740_note_corrections(self):
        self.assertIn("27 September 1724", HM["H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671"]["note"])
        self.assertNotIn("174x", HM["H:SIRI_NARRA_PANGLIMA_ZILLIDA_1671"]["note"])
        self.assertIn("27 September 1724", HM["H:RADJA_NANGSATTI_MORO_TAMBANG_1671"]["note"])
        self.assertIn("8514_0107", HM["H:RADJA_NANGSATTI_MORO_TAMBANG_1671"]["note"])
        self.assertIn("27 September 1724", KM["K:NANGSATTI_1671_SAUDARA_SIRI_NARRA"]["interpretation_caveat"])
        self.assertNotIn("174x", KM["K:NANGSATTI_1671_SAUDARA_SIRI_NARRA"]["interpretation_caveat"])
        self.assertIn("8521_0081;0082", HM["H:RADJA_NANGSATTI_SILLIDA_1728"]["note"])
        self.assertIn("den Eerstgem", HM["H:RADJA_NANGSATTI_SILLIDA_1740"]["note"])
        self.assertIn("Malim Soetan", HM["H:RADJA_NANGSATTI_SILLIDA_1740"]["note"])
        self.assertNotIn("; tinggal di Padang;", HM["H:RADJA_NANGSATTI_SILLIDA_1740"]["note"])
        voc = json.loads((ROOT / "data/research/adat_tree/voc_affiliation.json").read_text(encoding="utf-8"))
        expl = voc["holders"]["H:RADJA_NANGSATTI_MORO_TAMBANG_1671"]["explain"]
        self.assertIn("27 September 1724", expl)
        self.assertNotIn("174x", expl)


if __name__ == "__main__":
    unittest.main()
