"""Radja Parampoan 1692-1717 pada benih ranji: pemegang, orang yang disebut, sisi kerabat, glosa peneliti; tanpa tautan identitas."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
MARK = "[parampoan_1692_1717]"


def _n(t):
    return re.sub(r"\W+", "", t.lower())


class ParampoanSeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = {h["holder_id"]: h for h in SEED["holders"] if MARK in (h.get("note") or "")}
        cls.k = {k["edge_id"]: k for k in SEED["kin_edges"] if k["edge_id"].startswith("K:PARAMPOAN_")}

    def test_counts_and_kinds(self):
        self.assertEqual(len(self.h), 16)
        titled = [h for h in self.h.values() if h["holder_kind"] == "TITLED_AT_TIME"]
        self.assertEqual(len(titled), 8)
        self.assertTrue(all(h["title_line_id"] == "TITLE:RADJA_PARAMPOWAN" and h["identity_status"] == "UNRESOLVED" for h in titled))
        self.assertEqual(len(self.k), 6)

    def test_evidence_verbatim_in_extracts(self):
        for h in list(self.h.values()) + list(self.k.values()):
            for e in (h.get("evidence") or [{"quote": h["quote"], "locator": h["locator"]}]):
                loc = e["locator"]
                self.assertTrue(loc["volume"].startswith("NA"))
                lines = (ROOT / loc["file"]).read_text(encoding="utf-8").splitlines()
                txt = " ".join(re.sub(r"^L\d+\t", "", x) for x in lines[loc["line_start"] - 1:loc["line_end"]])
                self.assertIn(_n(e["quote"]), _n(txt), h.get("holder_id") or h["edge_id"])

    def test_no_identity_links_and_oom_not_kin(self):
        ids = set(self.h)
        for lk in SEED["holder_links"]:
            self.assertFalse({lk["a"], lk["b"]} & ids)
        self.assertFalse([k for k in self.k.values() if k["relation_type"] == "UNCLE_NEPHEW"])
        self.assertFalse([k for k in self.k.values() if "H:RADJA_SITTIA_INDRA_PAMAN_1710" in (k["from_id"], k["to_id"])])

    def test_gloss_is_hypothesis_and_sources_flagged(self):
        t = {x["title_line_id"]: x for x in SEED["title_lines"]}["TITLE:RADJA_PARAMPOWAN"]
        self.assertEqual(t["researcher_gloss"]["status"], "HYPOTHESIS_RESEARCHER")
        self.assertIn("sultanah", t["researcher_gloss"]["gloss"])
        self.assertIn("tidak ada satu orang yang berkesinambungan", t["note"])
        for h in self.h.values():
            self.assertIn("HTR_UNCHECKED", h["note"])

    def test_widow_and_siblings(self):
        w = self.k["K:PARAMPOAN_1710_JANDA_RADJA_ALAM"]
        self.assertEqual((w["relation_type"], w["from_id"]), ("MARRIAGE_ALLIANCE", "H:PANGLIMA_RADJA_ALAM_ALMARHUM_1710"))
        self.assertEqual(self.k["K:PARAMPOAN_1711_SAUDARA_TICOU"]["relation_type"], "SIBLING")
        self.assertEqual(self.h["H:RADJA_PARAMPOAN_PAUH_1710_1711"]["period"], "1710-1711")


if __name__ == "__main__":
    unittest.main()
