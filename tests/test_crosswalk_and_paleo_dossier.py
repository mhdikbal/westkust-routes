"""Uji kontrak matriks uji silang suku per nagari, dossier paleografi 16 folio, dan audit checkpoint git."""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)


class CrosswalkAndPaleoDossierTests(unittest.TestCase):
    def test_nagari_soekoe_crosswalk_csv_and_json_bundle(self):
        csv_path = ROOT / "data/research/etnografi_swk/swk_nagari_soekoe_crosswalk.csv"
        json_path = ROOT / "tools/graph_v2/web/data/nagari_soekoe_crosswalk.json"
        self.assertTrue(csv_path.is_file())
        self.assertTrue(json_path.is_file())

        with csv_path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 10)
        allowed_overlap = {
            "PARTIAL_CLAN_OVERLAP",
            "COUNT_ONLY_IN_VOC",
            "VOC_SILENT_TRADITION_ONLY",
            "VOC_AND_TRADITION_ALIGNED_STRUCTURE",
        }
        for r in rows:
            self.assertIn(r["overlap_status"], allowed_overlap)
            self.assertIsNone(BANNED_RE.search(" ".join(r.values())), f"Overclaim in {r['crosswalk_id']}")

        payload = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], "nagari_soekoe_crosswalk/1")
        self.assertEqual(payload["total"], len(rows))

        views_py = (ROOT / "frontend/map_app/views.py").read_text(encoding="utf-8")
        urls_py = (ROOT / "frontend/map_app/urls.py").read_text(encoding="utf-8")
        self.assertIn('"data/nagari_soekoe_crosswalk.json"', views_py)
        self.assertIn("data/nagari_soekoe_crosswalk\\.json", urls_py)

    def test_paleography_dossier_and_checkpoint_audit_no_overclaim(self):
        dossier = (ROOT / "docs/dossier-paleografi-htr-16-folio.md").read_text(encoding="utf-8")
        for i in range(1, 17):
            self.assertIn(f"PALEO-{i:03d}", dossier)
        self.assertIsNone(BANNED_RE.search(dossier), "Overclaim found in paleography dossier")

        chk = (ROOT / "docs/checkpoint-git-audit-2026-12-26.md").read_text(encoding="utf-8")
        self.assertIn("Wave 1:", chk)
        self.assertIsNone(BANNED_RE.search(chk), "Overclaim found in checkpoint audit")

    def test_graph_v2_promotes_all_verified_paleography_scans(self):
        with (ROOT / "data/research/paleography_verification_queue.csv").open(encoding="utf-8", newline="") as f:
            verified_scans = {
                r["inv_scan"].strip()
                for r in csv.DictReader(f)
                if r.get("verification_status", "").strip().upper() in ("VERIFIED_MATCH", "VERIFIED_CORRECTED")
                and r.get("inv_scan", "").strip()
            }
        self.assertGreaterEqual(len(verified_scans), 16)
        gv2 = json.loads((ROOT / "tools/graph_v2/web/data/graph_v2_data.json").read_text(encoding="utf-8"))

        bad_nodes = [
            n["key"]
            for n in gv2["nodes"]
            if n.get("epistemic_tier") == "HTR_UNCHECKED"
            and any(sc in f"{n.get('source_locator', '')} {n.get('quote', '')} {n.get('anti_conflation_note', '')}" for sc in verified_scans)
        ]
        bad_edges = [
            e["edge_id"]
            for e in gv2["edges"]
            if e.get("epistemic_tier") == "HTR_UNCHECKED"
            and any(sc in f"{e.get('source_locator', '')} {e.get('quote', '')} {e.get('anti_conflation_note', '')}" for sc in verified_scans)
        ]
        bad_tl = [
            t["id"]
            for t in gv2.get("timeline", [])
            if t.get("epistemic_tier") == "HTR_UNCHECKED"
            and any(sc in f"{t.get('locator', '')} {t.get('title', '')}" for sc in verified_scans)
        ]
        self.assertEqual(bad_nodes, [], f"Nodes still HTR_UNCHECKED despite verified scan: {bad_nodes}")
        self.assertEqual(bad_edges, [], f"Edges still HTR_UNCHECKED despite verified scan: {bad_edges}")
        self.assertEqual(bad_tl, [], f"Timeline still HTR_UNCHECKED despite verified scan: {bad_tl}")


if __name__ == "__main__":
    unittest.main()
