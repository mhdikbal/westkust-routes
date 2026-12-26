"""Kontrak pemodelan Agam (PL-AGAM / PLACE:AGAM), elite adat/lokal, aktor asing, Ranji 3D, dan linimasa.
Jalankan: python3 -B -m unittest tests.test_agam_modeling -v
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from graph_v2 import build_graph_v2 as G2  # noqa: E402

SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
LINIMASA_PATH = ROOT / "data/research/linimasa_events.csv"
BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|pasti|mutlak|tuntas|confirmed|dominan)\b|orang yang sama",
    re.IGNORECASE,
)


class AgamModelingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        cls.holders = {h["holder_id"]: h for h in cls.seed["holders"]}
        cls.viz = json.loads(VIZ_PATH.read_text(encoding="utf-8"))
        cls.viz_holders = {h["id"]: h for h in cls.viz["holders"]}
        cls.gv2 = G2.build_graph_v2(output_path=None)
        cls.gv2_nodes = {n["key"]: n for n in cls.gv2["nodes"]}
        with LINIMASA_PATH.open(newline="", encoding="utf-8") as f:
            cls.linimasa = list(csv.DictReader(f))

    def test_graph_v2_agam_local_and_foreign_actors(self):
        expected_local = [
            "POL:RADJA_IBRAHIM_PRIAMAN_AGAM_1676_1694",
            "POL:RADJA_MACOTA_VII_KOTO_1682_1683",
            "POL:SULTHAN_BECOPIA_XII_KOTO_1683_1687",
            "POL:DATO_SIRINARRA_MAHOROM_AGAM_1694",
            "POL:AGAM_GOLDMINE_OWNERS_1697",
            "POL:RADJA_JOUAN_ULAKAN_LOEBOEAGAM_1711_1713",
            "POL:RADJA_SIJOENJANG_TIJOEN_1714",
            "POL:RADJA_MACOETA_VII_KOTO_1726_1733",
            "POL:RADJA_ANGE_SALOEBOE_AGAM_1733_1742",
            "POL:DATO_PATIA_BAWAN_AGAM_1753",
            "POL:BANDHARA_RADJA_DANAU_AGAM_1759",
        ]
        expected_foreign = [
            "EXT:VOC_AGAM_MEDIATORS_1687_1727",
            "EXT:SISANTI_MAKASSAR_1683_1691",
            "EXT:BUGIS_GARRISON_AGAM_1715_1759",
            "EXT:ACEH_PAAP_SLAVE_CORRIDOR_1686_1736",
            "EXT:VOC_FIPS_TRADING_AGAM_1759",
            "EXT:MOOR_CHINESE_AGAM_1694_1780",
        ]
        for k in expected_local + expected_foreign:
            self.assertIn(k, self.gv2_nodes, k)
            self.assertIn("PL-AGAM", self.gv2_nodes[k]["place_ids"], k)

    def test_anti_conflation_guards_in_ranji_seed_and_viz(self):
        self.assertIn("H:RADJA_MACOTA_TOEDJOE_COTTAS_1683", self.holders)
        self.assertIn("H:RADJA_MACOETA_TOEDJOE_COTTAS_1727", self.holders)
        self.assertNotEqual(
            self.holders["H:RADJA_MACOTA_TOEDJOE_COTTAS_1683"]["period"],
            self.holders["H:RADJA_MACOETA_TOEDJOE_COTTAS_1727"]["period"],
        )
        # Dato Sirinarra Agam tidak diikat ke garis Sri Nara pesisir utara
        self.assertIsNone(self.holders["H:DATO_SIRINARRA_AGAM_1694"]["title_line_id"])
        # Semua 17 pemegang Agam mendarat di PLACE:AGAM pada viz_data.json
        agam_h = [h for h in self.seed["holders"] if "[agam_1676_1780]" in (h.get("note") or "")]
        self.assertEqual(len(agam_h), 17)
        for h in agam_h:
            self.assertEqual(self.viz_holders[h["holder_id"]]["place_id"], "PLACE:AGAM", h["holder_id"])
            self.assertIsNone(BANNED_RE.search(h["note"]), h["holder_id"])

    def test_linimasa_agam_rows_and_htr_markers(self):
        agam_rows = [r for r in self.linimasa if "agam|" in (r.get("tags") or "")]
        self.assertGreaterEqual(len(agam_rows), 21)
        for r in agam_rows:
            if r["source_document"] in {"8488", "8492", "8365", "1557", "8368", "8502", "8503", "8504", "8377", "8528", "8531", "8541", "8556", "8564"}:
                self.assertTrue(r["notes"].startswith("[HTR_UNCHECKED]"), r["source_document"])
            self.assertIsNone(BANNED_RE.search(r["notes"]), r["title"])

    def test_linimasa_csv_clean_14_columns_and_batipuah_buffer(self):
        with LINIMASA_PATH.open(newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            bad = [i for i, r in enumerate(rd, 2) if None in r or len(r) != 14]
            self.assertEqual(bad, [])
        for pid in ("PL-BATIPUAH", "PL-V_KOTO", "PL-VII_KOTO", "PL-IX_KOTO", "PL-DANAU"):
            self.assertIn(pid, {p["place_id"] for p in self.gv2["places"]}, pid)
        for hid in (
            "H:DATOE_BANDHARA_POETIE_COTTA_GADANG_1714",
            "H:TOUANKALIE_SIANOK_1714",
            "H:DATOU_BONGSOE_GOEGOE_1714",
            "H:DATOU_MOEDA_TABIT_SARODJA_1714",
            "H:SIRI_BANDHARA_COTTA_TOEA_1714",
        ):
            self.assertEqual(self.viz_holders[hid]["place_id"], "PLACE:AGAM", hid)
        self.assertEqual(self.viz_holders["H:DATOU_BANDARA_PANJANG_BATIPO_1686"]["place_id"], "PLACE:BATIPUAH")
        self.assertEqual(self.viz_holders["H:ORANGKAIJA_NANG_GADANG_BATIPO_1686"]["place_id"], "PLACE:BATIPUAH")
        self.assertEqual(self.viz_holders["H:SOUTAN_JBRAHIM_LIMA_COTTA_1714"]["place_id"], "PLACE:V_KOTO")
        self.assertEqual(self.viz_holders["H:RADJA_BATIPOE_BROEDER_MACOUTA_1712"]["place_id"], "PLACE:BATIPUAH")
        self.assertEqual(self.viz_holders["H:RADJA_AKKAT_5_SOEKOE_1757"]["place_id"], "PLACE:IX_KOTO")
        # Etnografi sebaran suku
        soekoe_csv = ROOT / "data/research/etnografi_swk/swk_soekoe_distribution.csv"
        with soekoe_csv.open(newline="", encoding="utf-8") as f:
            srows = {r["record_id"]: r for r in csv.DictReader(f)}
        for rid in ("ETN-SOEKOE-010", "ETN-SOEKOE-011", "ETN-SOEKOE-012", "ETN-SOEKOE-013"):
            self.assertIn(rid, srows, rid)
            self.assertIsNone(BANNED_RE.search(srows[rid]["epistemic_note"]), rid)


if __name__ == "__main__":
    unittest.main()
