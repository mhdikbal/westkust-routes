"""Kontrak integrasi Paket 1-4 Padang (Panglima -> Regen, 1665-1757) pada Graf v2, Ranji 3D, Linimasa, dan Antrean Paleografi.
Jalankan: python3 -B -m unittest tests.test_padang_regent_modeling -v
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
PALEO_CSV_PATH = ROOT / "data/research/paleography_verification_queue.csv"
PALEO_JSON_PATH = ROOT / "tools/graph_v2/web/data/paleography_queue.json"
SUCC_EXT_PATH = ROOT / "data/research/adat_tree/padang_office_successions_1713_1762.csv"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan)\b|orang yang sama",
    re.IGNORECASE,
)


class PadangRegentModelingTests(unittest.TestCase):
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
        with PALEO_CSV_PATH.open(newline="", encoding="utf-8") as f:
            cls.paleo_csv = {r["packet_id"]: r for r in csv.DictReader(f)}
        cls.paleo_json = {r["packet_id"]: r for r in json.loads(PALEO_JSON_PATH.read_text(encoding="utf-8")).get("items", [])}

    def test_graph_v2_padang_actors_evidence_and_exile_places(self):
        expected_actors = [
            "POL:MAGESAMPORNA_PADANG_1666",
            "POL:ORANGKAYA_BASAAR_PALAWAN_1666",
            "POL:RADJA_ALAM_I_EXILES_KAAP_1705",
            "POL:BERBANGSA_MARAH_LAUT_BANDA_1713_1715",
            "POL:PANGLIMA_DIRADJA_PADANG_1725_1726",
            "POL:RADJA_JOAN_PADANG_1725_1726",
            "POL:MAGAT_SATTIA_RADJA_PADANG_1730",
            "POL:SYOHOR_PADANG_1742",
            "POL:RADJA_ALAM_II_PADANG_1744_1755",
            "POL:RADJA_MANGSOR_PADANG_1756_1757",
            "POL:MARAH_INDO_PADANG_1756_1757",
            "POL:SOETAN_BASAR_PADANG_1762",
            "EXT:VOC_PADANG_REGENT_ARCHITECTS_1665_1758",
        ]
        expected_evd = [
            "EVD:PADANG_CONSTITUTION_8_TO_12_1666",
            "EVD:PADANG_RECOGNITIE_LEDGER_1667_1753",
            "EVD:PADANG_1705_REFORM_DCXXXII",
            "EVD:PADANG_MARAH_LAUT_BANDA_EXILE_1713_1715",
            "EVD:PADANG_1755_BEKWAAM_VS_NAASTE",
            "EVD:PADANG_1757_OVERVAART_SUSTERS_SOON",
        ]
        for k in expected_actors + expected_evd:
            self.assertIn(k, self.gv2_nodes, k)
            self.assertIn("PL-PADANG", self.gv2_nodes[k]["place_ids"], k)
            self.assertIsNone(BANNED_RE.search(json.dumps(self.gv2_nodes[k], ensure_ascii=False)), k)

        self.assertIn("PL-BANDA", self.gv2_nodes["POL:BERBANGSA_MARAH_LAUT_BANDA_1713_1715"]["place_ids"])
        self.assertIn("PL-KAAP", self.gv2_nodes["POL:RADJA_ALAM_I_EXILES_KAAP_1705"]["place_ids"])

    def test_linimasa_12_padang_regent_events_and_htr_markers(self):
        padang_rows = [r for r in self.linimasa if "padang_regent|" in (r.get("tags") or "")]
        self.assertEqual(len(padang_rows), 12)
        for r in padang_rows:
            if r["source_document"] in {"8505", "8508", "8498", "8504", "8377", "8557"}:
                self.assertTrue(r["notes"].startswith("[HTR_UNCHECKED]"), r["source_document"])
            self.assertIsNone(BANNED_RE.search(r["notes"] + " " + r["title"]), r["title"])

    def test_ranji_padang_10_holders_and_bagian13b_without_touching_bagian13(self):
        self.assertEqual(self.viz["succession_patterns"]["bagian_13"]["n"], 5)
        self.assertTrue(SUCC_EXT_PATH.exists())
        ext_rows = self.viz["padang_successions_1713_1762"]["rows"]
        self.assertEqual(len(ext_rows), 8)
        padang_new = [h for h in self.seed["holders"] if "[padang_regent_1665_1762]" in (h.get("note") or "")]
        self.assertEqual(len(padang_new), 10)
        for h in padang_new:
            self.assertEqual(self.viz_holders[h["holder_id"]]["place_id"], "PLACE:PADANG", h["holder_id"])
            self.assertIsNone(BANNED_RE.search(h["note"]), h["holder_id"])

    def test_20_htr_extracts_and_paleo_017_to_020(self):
        expected_scans = (
            [("8498", f"{s:04d}") for s in range(15, 21)]
            + [("8505", f"{s:04d}") for s in range(28, 32)]
            + [("8508", "0050")]
            + [("8508", f"{s:04d}") for s in range(85, 91)]
            + [("8557", f"{s:04d}") for s in range(293, 296)]
        )
        self.assertEqual(len(expected_scans), 20)
        for inv, sc in expected_scans:
            p = ROOT / f"data/research/htr_extracts/NL-HaNA_1.04.02_{inv}_{sc}.txt"
            self.assertTrue(p.is_file() and p.stat().st_size > 100, str(p))
        for pid in ("PALEO-017", "PALEO-018", "PALEO-019", "PALEO-020"):
            self.assertIn(pid, self.paleo_csv)
            self.assertIn(pid, self.paleo_json)


if __name__ == "__main__":
    unittest.main()
