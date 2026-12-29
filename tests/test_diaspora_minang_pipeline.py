"""Kontrak integrasi modul mandiri Diaspora Minangkabau Abad XVII-XVIII (Python ETL -> Rust Bundler -> AstroJS).
Jalankan: python3 -B -m unittest tests.test_diaspora_minang_pipeline -v
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/research/diaspora_minang"
OUT_DIR = ROOT / "tools/diaspora_minang/out"
WEB_DIR = ROOT / "tools/diaspora_minang/web"
DIST_DIR = WEB_DIR / "dist"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas)\b",
    re.IGNORECASE,
)


class DiasporaMinangPipelineTests(unittest.TestCase):
    def test_python_etl_transcriptions_and_rantau_index(self):
        trans = json.loads((DATA_DIR / "diaspora_transcriptions.json").read_text(encoding="utf-8"))
        self.assertEqual(trans["total_scans"], 34)
        self.assertEqual(len(trans["items"]), 34)
        doc_ids = {it["doc_id"] for it in trans["items"]}
        self.assertIn("NL-HaNA_1.04.02_7623_0210", doc_ids)
        self.assertIn("NL-HaNA_1.04.02_7995_0140", doc_ids)
        self.assertIn("NL-HaNA_1.04.02_8498_0711", doc_ids)

        rantau = json.loads((DATA_DIR / "rantau_letters_index.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(rantau["total"], 100)

    def test_rust_bundler_passes_and_produces_deterministic_outputs(self):
        res = subprocess.run(
            ["cargo", "test", "--manifest-path", str(ROOT / "tools/diaspora_minang/rs/Cargo.toml")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

        bundle = json.loads((OUT_DIR / "diaspora_bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["summary"]["nodes_count"], 33)
        self.assertEqual(bundle["summary"]["persons_count"], 41)
        self.assertEqual(bundle["summary"]["voyages_count"], 35)
        self.assertEqual(bundle["summary"]["ledger_count"], 10)

        for p in bundle["persons"]:
            self.assertIsNone(BANNED_RE.search(p["fate_status"] + " " + p["disambiguation_note"]), p["person_id"])

        geo = json.loads((OUT_DIR / "voyages.geojson").read_text(encoding="utf-8"))
        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertEqual(len(geo["features"]), 68)

    def test_astro_dist_built_with_bundle_and_geojson(self):
        self.assertTrue((DIST_DIR / "index.html").is_file(), "Astro dist/index.html missing")
        self.assertTrue((DIST_DIR / "data/diaspora_bundle.json").is_file(), "Astro dist data/diaspora_bundle.json missing")
        self.assertTrue((DIST_DIR / "data/voyages.geojson").is_file(), "Astro dist data/voyages.geojson missing")
        html = (DIST_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("Diaspora Minangkabau", html)
        self.assertIn("Berbangsa Diradja", html)


if __name__ == "__main__":
    unittest.main()
