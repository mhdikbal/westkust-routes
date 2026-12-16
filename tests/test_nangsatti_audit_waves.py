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


if __name__ == "__main__":
    unittest.main()
