"""Uji kontrak penebalan 8 simpul Pasisia/Rantau, integrasi UI tab Etnografi & Paleografi, dan CLI record_paleography_check."""
import csv
import json
import re
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from graph_v2 import record_paleography_check as RPC  # noqa: E402

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)


class PasisiaRantauAndUIIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gv2 = json.loads((ROOT / "tools/graph_v2/web/data/graph_v2_data.json").read_text(encoding="utf-8"))
        cls.deg = Counter()
        for e in cls.gv2["edges"]:
            cls.deg[e["source"]] += 1
            cls.deg[e["target"]] += 1

    def test_eight_pasisia_rantau_places_meet_target_degrees(self):
        targets = {
            "PL-KROONENBURG": 7,
            "PL-BUNGO_PASANG": 8,
            "PL-KAMBANG": 8,
            "PL-LUBUK_ALUNG": 9,
            "PL-SIAK_KUANTAN": 11,
            "PL-PASAMAN": 12,
            "PL-SINGKIL": 12,
            "PL-AIR_BANGIS": 12,
        }
        for pid, minimum in targets.items():
            self.assertGreaterEqual(self.deg[pid], minimum, f"{pid} degree={self.deg[pid]} < {minimum}")

    def test_web_bundle_etnografi_and_paleography_assets_and_django_allowlist(self):
        etn_path = ROOT / "tools/graph_v2/web/data/etnografi_data.json"
        pq_path = ROOT / "tools/graph_v2/web/data/paleography_queue.json"
        self.assertTrue(etn_path.is_file())
        self.assertTrue(pq_path.is_file())

        etn = json.loads(etn_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(etn["counts"]["soekoe_rows"], 24)
        self.assertGreaterEqual(etn["counts"]["population_rows"], 14)
        self.assertGreaterEqual(etn["counts"]["cultural_practices_rows"], 60)
        themes = {r["domain_theme"] for r in etn["cultural_practices_rows"]}
        self.assertEqual(
            themes,
            {
                "RITUAL_MEMBANTAI_KERBAU",
                "MAKANAN_PANGAN_JAMUAN",
                "ADAT_SUMPAH_HUKUM",
                "ARSITEKTUR_RUANG_NAGARI",
                "DAUR_HIDUP_PERHELATAN",
                "BUSANA_TEKSTIL_SENJATA",
                "MARITIM_PERTANIAN_NAFKAH",
                "KESENIAN_PERMAINAN_BUDAYA",
            },
        )
        for row in etn["soekoe_rows"] + etn["population_rows"] + etn["cultural_practices_rows"]:
            self.assertNotEqual(row.get("source_layer"), "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI")

        pq = json.loads(pq_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(pq["total"], 20)
        self.assertGreaterEqual(pq["verified_count"], 16)
        self.assertEqual(
            pq["verified_count"] + pq["pending_count"] + pq["needs_visual_check_count"],
            pq["total"],
        )
        self.assertEqual(pq["pending_count"], 0)

        html = (ROOT / "tools/graph_v2/web/index.html").read_text(encoding="utf-8")
        etn_html = (ROOT / "tools/graph_v2/web/etnografi.html").read_text(encoding="utf-8")
        etn_js = (ROOT / "tools/graph_v2/web/etnografi.js").read_text(encoding="utf-8")
        self.assertNotIn('data-view="ethnography"', html)
        self.assertIn('href="./etnografi.html"', html)
        self.assertIsNone(BANNED_RE.search(html), "Overclaim term in index.html")
        self.assertIsNone(BANNED_RE.search(etn_html), "Overclaim term in etnografi.html")
        self.assertIsNone(BANNED_RE.search(etn_js), "Overclaim term in etnografi.js")
        self.assertIn("./api/config", etn_js)
        self.assertIn("carto_basemap_key", etn_js)
        self.assertIn("basemaps.cartocdn.com", etn_js)

        views_py = (ROOT / "frontend/map_app/views.py").read_text(encoding="utf-8")
        urls_py = (ROOT / "frontend/map_app/urls.py").read_text(encoding="utf-8")
        self.assertIn("def riset_etnografi_index", views_py)
        self.assertIn('"data/etnografi_data.json"', views_py)
        self.assertIn('"data/paleography_queue.json"', views_py)
        self.assertIn('name="riset_etnografi"', urls_py)
        self.assertIn("riset/etnografi/api/config", urls_py)
        self.assertIn(r"d3\.min\.js", urls_py)

    def test_record_paleography_check_cli_helper_on_temp_copy(self):
        src = ROOT / "data/research/paleography_verification_queue.csv"
        with tempfile.TemporaryDirectory() as td:
            tmp_csv = Path(td) / "queue.csv"
            shutil.copy2(src, tmp_csv)

            with self.assertRaises(ValueError):
                RPC.update_packet_status(tmp_csv, "PALEO-001", "VERIFIED_CORRECTED", reading="terbukti Raja Adat")

            updated = RPC.update_packet_status(
                tmp_csv,
                "PALEO-001",
                "VERIFIED_CORRECTED",
                reading="Raja Adat",
                verified_by="Peneliti Uji",
                verified_date="2026-12-26",
            )
            self.assertEqual(updated["verification_status"], "VERIFIED_CORRECTED")
            self.assertEqual(updated["verified_reading"], "Raja Adat")

            with tmp_csv.open(encoding="utf-8", newline="") as f:
                rows = {r["packet_id"]: r for r in csv.DictReader(f)}
            self.assertEqual(rows["PALEO-001"]["verification_status"], "VERIFIED_CORRECTED")
            self.assertEqual(rows["PALEO-002"]["verification_status"], "VERIFIED_MATCH")


if __name__ == "__main__":
    unittest.main()
