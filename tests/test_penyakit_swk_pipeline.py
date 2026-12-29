"""Kontrak integrasi modul mandiri Sejarah Penyakit, Hospitaal, & Chirurgijn SWK (Python ETL -> Rust Bundler -> AstroJS).
Jalankan: python3 -B -m unittest tests.test_penyakit_swk_pipeline -v
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/research/penyakit_swk"
OUT_DIR = ROOT / "tools/penyakit_swk/out"
WEB_DIR = ROOT / "tools/penyakit_swk/web"
DIST_DIR = WEB_DIR / "dist"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas)\b",
    re.IGNORECASE,
)


class PenyakitSwkPipelineTests(unittest.TestCase):
    def test_python_etl_transcriptions_and_medical_sweep(self):
        trans = json.loads((DATA_DIR / "medical_transcriptions.json").read_text(encoding="utf-8"))
        self.assertEqual(trans["total_scans"], 24)
        self.assertEqual(trans["translated_scans_count"], 24)
        doc_ids = {it["doc_id"] for it in trans["items"]}
        self.assertIn("NL-HaNA_1.04.02_8510_0562", doc_ids)
        self.assertIn("NL-HaNA_1.04.02_8530_0029", doc_ids)

        sweep = json.loads((DATA_DIR / "medical_htr_sweep.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(sweep["total_scans"], 700)
        self.assertGreaterEqual(sweep["distinct_inventories"], 90)

    def test_rust_bundler_passes_and_produces_deterministic_outputs(self):
        res = subprocess.run(
            ["cargo", "test", "--manifest-path", str(ROOT / "tools/penyakit_swk/rs/Cargo.toml")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

        bundle = json.loads((OUT_DIR / "penyakit_bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["summary"]["nodes_count"], 11)
        self.assertEqual(bundle["summary"]["outbreaks_count"], 20)
        self.assertEqual(bundle["summary"]["facilities_count"], 8)
        self.assertEqual(bundle["summary"]["practitioners_count"], 17)
        self.assertEqual(bundle["summary"]["materia_medica_count"], 15)

        for o in bundle["outbreaks"]:
            self.assertIsNone(BANNED_RE.search(o["title"] + " " + o["notes"]), o["outbreak_id"])

        geo = json.loads((OUT_DIR / "penyakit_map.geojson").read_text(encoding="utf-8"))
        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertEqual(len(geo["features"]), 11)

    def test_astro_dist_built_with_bundle_and_geojson(self):
        self.assertTrue((DIST_DIR / "index.html").is_file(), "Astro dist/index.html missing")
        self.assertTrue((DIST_DIR / "data/penyakit_bundle.json").is_file(), "Astro dist data/penyakit_bundle.json missing")
        self.assertTrue((DIST_DIR / "data/penyakit_map.geojson").is_file(), "Astro dist data/penyakit_map.geojson missing")
        html = (DIST_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("Hospitaal", html)
        self.assertIn("Kinderpokken", html)
        self.assertIn("escapeHtml(p.name)", html)
        self.assertNotIn("HTR_UNCHECKED", html)


if __name__ == "__main__":
    unittest.main()
