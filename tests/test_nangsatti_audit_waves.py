"""Pengujian gelombang audit Nangsatti / Nan Satti (keputusan peneliti 16 Des 2026):
- Gelombang 2: Sirukam/Kubuang Tigo Baleh (1667), Padang (1702, 1717), dan Moro Tambang/Klijn Sillida (1675-1690, 1738-1755).
"""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
LIN_PATH = ROOT / "data/research/linimasa_events.csv"


class NangsattiAuditWaves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        cls.hm_seed = {h["holder_id"]: h for h in cls.seed["holders"]}
        cls.viz = json.loads(VIZ_PATH.read_text(encoding="utf-8"))
        cls.hm_viz = {h["id"]: h for h in cls.viz["holders"]}
        with open(LIN_PATH, newline="", encoding="utf-8") as fh:
            cls.lin = list(csv.DictReader(fh))

    def test_wave2_holders_and_per_place_chains(self):
        want_w2 = {
            "H:NANSATY_SIRUKAM_KUBUANG_1667": "PLACE:KUBUANG_TIGO_BALEH",
            "H:RADJA_NANGSATTI_MORO_TAMBANG_1675_1690": "PLACE:SILLIDA",
            "H:RADJA_NANG_SACKTY_TAMBANG_1689": "PLACE:SILLIDA",
            "H:RADJA_NANGSATT_PADANG_1702": "PLACE:PADANG",
            "H:RADJA_NAN_SATIJ_PADANG_1717": "PLACE:PADANG",
            "H:RADJA_NANGSATTI_KLIJN_SILLIDA_1738": "PLACE:SILLIDA",
            "H:RADJA_NANGSATTI_SILLIDA_1746": "PLACE:SILLIDA",
            "H:RADJA_NANGSATIE_SILLIDA_1751": "PLACE:SILLIDA",
            "H:RADJA_NANGSATTIJ_SILLIDA_1755": "PLACE:SILLIDA",
        }
        for hid, pid in want_w2.items():
            self.assertIn(hid, self.hm_seed, hid)
            self.assertEqual(self.hm_seed[hid]["title_line_id"], "TITLE:RADJA_NANGSATTI", hid)
            self.assertEqual(self.hm_seed[hid]["identity_status"], "UNRESOLVED", hid)
            self.assertEqual(self.hm_viz[hid]["place_id"], pid, hid)

        # Pemegang korpus cetak TIDAK boleh membawa penanda HTR_UNCHECKED
        for hid in ("H:NANSATY_SIRUKAM_KUBUANG_1667", "H:RADJA_NANG_SACKTY_TAMBANG_1689"):
            self.assertNotIn("HTR_UNCHECKED", self.hm_seed[hid]["note"], hid)

        # Rantai Padang: 1702 -> 1705 -> 1717 hanya di dalam PLACE:PADANG
        pairs = {(e["from"], e["to"]) for e in self.viz["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"}
        self.assertIn(("H:RADJA_NANGSATT_PADANG_1702", "H:RADJA_NANGSATTY_PADANG_1705"), pairs)
        self.assertIn(("H:RADJA_NANGSATTY_PADANG_1705", "H:RADJA_NAN_SATIJ_PADANG_1717"), pairs)

        # Semua TITLE_CHAIN TITLE:RADJA_NANGSATTI tetap ketat per lokasi
        for e in self.viz["edges"]:
            if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI":
                self.assertEqual(self.hm_viz[e["from"]]["place_id"], self.hm_viz[e["to"]]["place_id"])

        # Linimasa memuat Sirukam 1667 dan GM5 1689 serta 8494_0042-0044
        keys = {(r["source_document"], r["source_page"], r["year"]) for r in self.lin}
        self.assertIn(("1666-1667", "299-300", "1667"), keys)
        self.assertIn(("GM5", "326", "1689"), keys)
        self.assertIn(("8494", "0042;0043;0044", "1690"), keys)

    def test_wave3_siguntur_holders_and_chain(self):
        want_w3 = [
            "H:RADJA_NANGSATTI_SEGOENTOR_1688",
            "H:RADJA_NANSATTIJ_SEGOENTOR_1690",
            "H:RADJA_NANGSATTI_SEGOENTER_1692",
            "H:RADJA_NANSATTIJ_SIGOENTAR_1710",
            "H:RADJA_NANGSATTI_SEGOENTHOR_1734",
            "H:RADJA_NANGSATTI_SIGOENTOR_1737",
            "H:RADJA_NANGSATTI_SIGOENTOR_1742_1743",
            "H:RADJA_NANGSATTI_SIGUNTUR_1746",
            "H:RADJA_NANGSATIE_SIGUNTUR_1751",
            "H:RADJA_NANG_SATTIE_SIGUNTUR_1767",
        ]
        for hid in want_w3:
            self.assertIn(hid, self.hm_seed, hid)
            self.assertEqual(self.hm_seed[hid]["title_line_id"], "TITLE:RADJA_NANGSATTI", hid)
            self.assertEqual(self.hm_seed[hid]["identity_status"], "UNRESOLVED", hid)
            self.assertEqual(self.hm_viz[hid]["place_id"], "PLACE:SIGUNTUR", hid)

        for hid in ("H:RADJA_NANGSATTI_SEGOENTER_1692", "H:RADJA_NANGSATTI_SEGOENTHOR_1734"):
            self.assertNotIn("HTR_UNCHECKED", self.hm_seed[hid]["note"], hid)

        # Seluruh pemegang PLACE:SIGUNTUR pada TITLE:RADJA_NANGSATTI (12 pemegang: 1688..1767) membentuk rantai ketat per tempat
        sig_ids = want_w3[:3] + ["H:RADJA_NANGSATTI_SEGOENTOR_1707", "H:RADJA_NANSATTIJ_SIGOENTAR_1710", "H:RADJA_NANG_SATIJ_SIGOUNTOR_1725"] + want_w3[4:]
        pairs = {(e["from"], e["to"]) for e in self.viz["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"}
        for a, b in zip(sig_ids, sig_ids[1:]):
            self.assertIn((a, b), pairs)

        keys = {(r["source_document"], r["source_page"], r["year"]) for r in self.lin}
        self.assertIn(("GM5", "413;473-474;540", "1692"), keys)
        self.assertIn(("GM9", "604", "1734"), keys)

    def test_wave4_lubuk_alung_holders_and_chain(self):
        want_w4 = [
            "H:RADJA_NANGSATTY_LUBUK_ALUNG_1700",
            "H:RADJA_NANGSATTY_LUBUK_ALUNG_1701_1702",
            "H:RADJA_NANGSATTIJ_SINTOE_LOUBOUALONG_1702",
        ]
        for hid in want_w4:
            self.assertIn(hid, self.hm_seed, hid)
            self.assertEqual(self.hm_seed[hid]["title_line_id"], "TITLE:RADJA_NANGSATTI", hid)
            self.assertEqual(self.hm_seed[hid]["identity_status"], "UNRESOLVED", hid)
            self.assertEqual(self.hm_viz[hid]["place_id"], "PLACE:LUBUK_ALUNG", hid)

        for hid in want_w4[:2]:
            self.assertNotIn("HTR_UNCHECKED", self.hm_seed[hid]["note"], hid)

        pairs = {(e["from"], e["to"]) for e in self.viz["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"}
        self.assertIn((want_w4[0], want_w4[1]), pairs)
        self.assertIn((want_w4[1], want_w4[2]), pairs)

        keys = {(r["source_document"], r["source_page"], r["year"]) for r in self.lin}
        self.assertIn(("GM6", "107;147;182", "1700"), keys)
        self.assertIn(("8368", "0304", "1702"), keys)

    def test_wave5_bandarx_and_bayang_holders(self):
        want_w5 = {
            "H:SOETANG_NANGSATIJ_PALANGAI_1685": "PLACE:BANDAR_X",
            "H:RADJA_NANGSATIJ_SUNGAI_TUNU_1686": "PLACE:BANDAR_X",
            "H:RADJA_NANSATI_BAYANG_1690": "PLACE:BAYANG",
            "H:SOETTA_NANGSATTIJ_BAYANG_1726": "PLACE:BAYANG",
        }
        for hid, pid in want_w5.items():
            self.assertIn(hid, self.hm_seed, hid)
            self.assertEqual(self.hm_seed[hid]["title_line_id"], "TITLE:RADJA_NANGSATTI", hid)
            self.assertEqual(self.hm_seed[hid]["identity_status"], "UNRESOLVED", hid)
            self.assertEqual(self.hm_viz[hid]["place_id"], pid, hid)
            self.assertIn("HTR_UNCHECKED", self.hm_seed[hid]["note"], hid)

        pairs = {(e["from"], e["to"]) for e in self.viz["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"}
        self.assertIn(("H:SOETANG_NANGSATIJ_PALANGAI_1685", "H:RADJA_NANGSATIJ_SUNGAI_TUNU_1686"), pairs)
        self.assertIn(("H:RADJA_NANSATI_BAYANG_1690", "H:SOETTA_NANGSATTIJ_BAYANG_1726"), pairs)

        keys = {(r["source_document"], r["source_page"], r["year"]) for r in self.lin}
        for k in [("8490", "0344;0347", "1685"), ("8491", "0278", "1686"), ("8494", "0160", "1690"), ("8515", "0261", "1726")]:
            self.assertIn(k, keys)

    def test_wave6_sungai_pagu_and_sungai_tarab(self):
        pagu = "H:DATO_NANSATIE_SUNGAI_PAGU_1779"
        tarab = "H:DATO_BANDHARA_POUTI_NANG_SATTIJ_SUNGAI_TARAB_1757"
        self.assertIn(pagu, self.hm_seed)
        self.assertIn(tarab, self.hm_seed)
        self.assertEqual(self.hm_seed[pagu]["title_line_id"], "TITLE:RADJA_NANGSATTI")
        self.assertEqual(self.hm_seed[tarab]["title_line_id"], "TITLE:RADJA_NANGSATTI")
        self.assertEqual(self.hm_viz[pagu]["place_id"], "PLACE:SUNGAI_PAGU")
        self.assertEqual(self.hm_viz[tarab]["place_id"], "PLACE:SUNGAI_TARAP")

        pairs = {(e["from"], e["to"]) for e in self.viz["edges"] if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI"}
        self.assertIn(("H:DATOU_NANG_SATTIJ_TIGALAROS_1712", pagu), pairs)

        self.assertEqual(len(self.seed["kin_edges"]), 54)
        for e in self.viz["edges"]:
            if e["type"] == "TITLE_CHAIN" and e.get("title_line_id") == "TITLE:RADJA_NANGSATTI":
                self.assertEqual(self.hm_viz[e["from"]]["place_id"], self.hm_viz[e["to"]]["place_id"])
                self.assertNotEqual(self.hm_viz[e["from"]]["place_id"], "PLACE:UMUM")

        keys = {(r["source_document"], r["source_page"], r["year"]) for r in self.lin}
        self.assertIn(("8580", "0010", "1757"), keys)
        self.assertIn(("8577", "0063", "1779"), keys)


if __name__ == "__main__":
    unittest.main()
