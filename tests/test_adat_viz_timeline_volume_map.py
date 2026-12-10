"""Pemetaan volume DR ke dokumen linimasa untuk tautan KECOCOKAN_PERIODE (tools/adat_viz/export_viz.py).
Hanya volume yang punya dokumen linimasa bernama sama yang boleh dipetakan (DR1663 -> 1663, DR1664 -> 1664, DR1681 -> 1681).
Volume tanpa event linimasa sendiri (celah ekstraksi) TIDAK boleh dipetakan ke dokumen lain: itu menciptakan tautan menyesatkan.
python3 -B -m unittest tests.test_adat_viz_timeline_volume_map -v. Hanya membaca data terlacak."""
import csv, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from adat_viz import export_viz as X  # noqa: E402

GAP_VOLUMES = ["DR1673", "DR1679", "DR1680", "DR1668-1669", "DR1670-1671", "DR1672", "DR1640-1641", "GM03", "GM06"]


class TimelineVolumeMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = X.build()
        with open(ROOT / "data/research/linimasa_events.csv", newline="", encoding="utf-8") as fh:
            cls.events = {f"LM-{i:03d}": r for i, r in enumerate(csv.DictReader(fh), 1)}

    def test_same_name_volumes_are_mapped(self):
        self.assertEqual(X.TIMELINE_VOLUME_MAP.get("DR1663"), "1663")
        self.assertEqual(X.TIMELINE_VOLUME_MAP.get("DR1664"), "1664")
        self.assertEqual(X.TIMELINE_VOLUME_MAP.get("DR1681"), "1681")
        self.assertEqual(X.TIMELINE_VOLUME_MAP.get("NA8488"), "na-8488")  # dua borgtocht 1682 (Nationaal Archief 1.04.02 inv. 8488)

    def test_gap_volumes_are_not_mapped(self):
        for vol in GAP_VOLUMES:
            self.assertNotIn(vol, X.TIMELINE_VOLUME_MAP, vol)
            self.assertIn(vol, self.v["timeline_unmapped_volumes"], vol)

    def test_holders_of_dr1663_with_matching_events_get_links(self):
        for vol, doc in (("DR1663", "1663"), ("DR1664", "1664"), ("DR1681", "1681"), ("NA8488", "na-8488")):
            for h in self.v["holders"]:
                vols = {e["locator"].get("volume") for e in h.get("evidence", [])}
                if vol not in vols:
                    continue
                lo, hi = h["period"][0] - 1, h["period"][1] + 1
                expect = {i for i, r in self.events.items() if r["source_document"] == doc and lo <= int(r["year"]) <= hi}
                if expect:
                    got = self.v["timeline_links"].get(h["id"], {}).get("event_ids", [])
                    self.assertTrue(expect <= set(got), (h["id"], vol, sorted(expect - set(got))))

    def test_links_stay_period_match_not_identity(self):
        for hid, link in self.v["timeline_links"].items():
            self.assertEqual(link["basis"], "KECOCOKAN_PERIODE", hid)
            for eid in link["event_ids"]:
                self.assertIn(self.events[eid]["source_document"], link["source_documents"], (hid, eid))


if __name__ == "__main__":
    unittest.main()
