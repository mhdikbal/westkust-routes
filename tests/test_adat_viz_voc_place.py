"""Keterangan hubungan dengan VOC (voc) pada pemegang/garis gelar dan garis tempat (PLACE_LINK) bagi nama tanpa garis gelar."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = json.loads((ROOT / "tools/adat_viz/data/viz_data.json").read_text(encoding="utf-8"))
HM = {h["id"]: h for h in V["holders"]}
TM = {t["id"]: t for t in V["title_lines"]}


class VocAffiliation(unittest.TestCase):
    def test_passisir_crowned_with_voc_consent(self):
        v = HM["H:RADJA_PASSISIR_INDRAPURA_1706_1707"]["voc"]
        self.assertEqual(v["relation"], "DINOBATKAN_PERSETUJUAN_VOC")
        self.assertIn("toegekroont", v["explain"])
        self.assertIn("8499_0296", v["explain"])

    def test_nangsatti_installed_by_voc_commandeur(self):
        self.assertEqual(TM["TITLE:RADJA_NANGSATTI"]["voc"]["relation"], "DILANTIK_VOC")
        self.assertEqual(HM["H:RADJA_NANGSATTI_MORO_TAMBANG_1671"]["voc"]["relation"], "DILANTIK_VOC")

    def test_exonym_lines_and_empty_lines_flagged_automatically(self):
        for t in V["title_lines"]:
            if t["layer"] == "L1_VOC_EXONYM":
                self.assertIn(t["voc"]["relation"], ("LABEL_VOC", "TANPA_PEMEGANG"), t["id"])
        empty = {t["id"] for t in V["title_lines"] if not any(h["title_line_id"] == t["id"] for h in V["holders"])}
        self.assertTrue({"TITLE:CONINCK_MINANCABO", "TITLE:KONINCQ_VAN_INDRAPOERA"} <= empty)
        for tid in empty:
            self.assertEqual(TM[tid]["voc"]["relation"], "TANPA_PEMEGANG", tid)

    def test_tsiaya_is_local_title_decision(self):
        v = TM["TITLE:PANGLIMA_TSIAYA_RADJA"]["voc"]
        self.assertEqual(v["relation"], "GELAR_LOKAL_UNTUK_PEJABAT_VOC")
        self.assertIn("peneliti", v["explain"])


class PlaceLinks(unittest.TestCase):
    def test_place_links_only_between_untitled_same_place_holders(self):
        pl = [e for e in V["edges"] if e["type"] == "PLACE_LINK"]
        self.assertGreater(len(pl), 40)
        for e in pl:
            a, b = HM[e["from"]], HM[e["to"]]
            self.assertIsNone(a["title_line_id"]); self.assertIsNone(b["title_line_id"])
            self.assertEqual(a["place_id"], b["place_id"])
            self.assertNotEqual(a["place_id"], "PLACE:UMUM")
            self.assertLessEqual(a["period"][0], b["period"][0])
            self.assertIn("bukan kerabat", e["note"])
            self.assertNotIn("relation_type", e)

    def test_untitled_isolates_with_place_peers_are_connected(self):
        touched = set()
        for e in V["edges"]:
            if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER", "TITLE_CHAIN", "PLACE_LINK"):
                touched |= {e["from"], e["to"]}
        kin = set()
        for e in V["edges"]:
            if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER"):
                kin |= {e["from"], e["to"]}
        by = {}
        for h in V["holders"]:
            if not h["title_line_id"] and h["id"] not in kin and h["place_id"] != "PLACE:UMUM":
                by.setdefault(h["place_id"], []).append(h["id"])
        for pid, ids in by.items():
            if len(ids) > 1:
                for i in ids:
                    self.assertIn(i, touched, i)


if __name__ == "__main__":
    unittest.main()


class PlaceContextAndPassage(unittest.TestCase):
    def test_radja_perempuan_1721_placed_in_padang_by_context(self):
        h = HM["H:RADJA_PEREMPUAN_NOPLACE_1721"]
        self.assertEqual(h["place_id"], "PLACE:PADANG")
        self.assertEqual(h["place_context"]["status"], "KONTEKS_KALIMAT")
        self.assertIn("weduwe van panglima Radja Alam", h["place_context"]["basis"])
        self.assertEqual(HM["H:SRI_NARA_NOPLACE_1718"]["place_id"], "PLACE:SILLIDA")

    def test_natter_and_kottas_stay_unmapped_by_policy(self):
        self.assertEqual(HM["H:BAGINDA_MAHARADJA_LELLO_NATTER_1760"]["place_id"], "PLACE:UMUM")      # keputusan peneliti belum ada (gazetteer)
        self.assertEqual(HM["H:RADJA_ANGKE_VII_KOTTAS_1755"]["place_id"], "PLACE:UMUM")
        self.assertEqual(HM["H:RADJA_SURUASO_SURUASO_1721"]["place_id"], "PLACE:SURUASO")      # keputusan peneliti 13 Des 2026: Suruaso dan Sungai Tarap dipetakan (Ayer Bangis tetap menunggu)
        for hid in ("H:RADJA_SURUASSO_SURUASSO_1720", "H:RADJA_PASISIR_SURUASO_1718"):
            self.assertEqual(HM[hid]["place_id"], "PLACE:SURUASO", hid)

    def test_same_passage_links_for_remaining_isolates(self):
        sp = [e for e in V["edges"] if e["type"] == "SAME_PASSAGE"]
        self.assertTrue(sp)
        for e in sp:
            self.assertIn("bukan kerabat", e["note"])
            self.assertNotIn("relation_type", e)
        ends = {x for e in sp for x in (e["from"], e["to"])}
        self.assertTrue({"H:SULTAN_NENWEDA_1682", "H:SULTAN_LANGIT_1682", "H:RADJA_ADIL_1682", "H:RADJA_CARBOU_1682"} <= ends)

    def test_few_true_singletons_remain(self):
        touched = set()
        for e in V["edges"]:
            if e["type"] in ("KIN", "CANDIDATE_SAME_HOLDER", "TITLE_CHAIN", "PLACE_LINK", "SAME_PASSAGE", "ALIAS"):
                touched |= {e["from"], e["to"]}
        left = [
            h["id"] for h in V["holders"]
            if h["id"] not in touched and h.get("title_line_id") != "TITLE:RADJA_NANGSATTI"
        ]
        self.assertLessEqual(len(left), 10, left)

    def test_nangsatti_chained_strictly_within_same_place(self):
        self.assertEqual(HM["H:RADJA_NANGSATTI_SEGOENTOR_1707"]["place_id"], "PLACE:SIGUNTUR")
        self.assertEqual(HM["H:RADJA_NANG_SATIJ_SIGOUNTOR_1725"]["place_id"], "PLACE:SIGUNTUR")
        tc_ns = [e for e in V["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"]
        self.assertTrue(tc_ns)
        pairs = {(e["from"], e["to"]) for e in tc_ns}
        self.assertIn(("H:RADJA_NANGSATTI_SEGOENTOR_1707", "H:RADJA_NANSATTIJ_SIGOENTAR_1710"), pairs)
        self.assertIn(("H:RADJA_NANSATTIJ_SIGOENTAR_1710", "H:RADJA_NANG_SATIJ_SIGOUNTOR_1725"), pairs)
        for e in tc_ns:
            self.assertEqual(HM[e["from"]]["place_id"], HM[e["to"]]["place_id"])
            self.assertNotEqual(HM[e["from"]]["place_id"], "PLACE:UMUM")
