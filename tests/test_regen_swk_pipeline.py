"""Kontrak integrasi modul mandiri Panglima -> Regen SWK (Python ETL -> Rust Bundler -> AstroJS).
Jalankan: python3 -B -m unittest tests.test_regen_swk_pipeline -v
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/research/regen_swk"
OUT_DIR = ROOT / "tools/regen_swk/out"
WEB_DIR = ROOT / "tools/regen_swk/web"
DIST_DIR = ROOT / "tools/graph_v2/web/regen"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas)\b",
    re.IGNORECASE,
)


class RegenSwkPipelineTests(unittest.TestCase):
    def test_python_etl_transcriptions_and_sweep(self):
        trans = json.loads((DATA_DIR / "regen_transcriptions.json").read_text(encoding="utf-8"))
        self.assertEqual(trans["total_scans"], 23)
        self.assertEqual(trans["translated_scans_count"], 23)
        doc_ids = {it["doc_id"] for it in trans["items"]}
        self.assertIn("NL-HaNA_1.04.02_8505_0029", doc_ids)
        self.assertIn("NL-HaNA_1.04.02_8526_0080", doc_ids)
        self.assertIn("NL-HaNA_1.04.02_8564_0133", doc_ids)

        sweep = json.loads((DATA_DIR / "regen_htr_sweep.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(sweep["total_scans"], 200)
        self.assertGreaterEqual(sweep["distinct_inventories"], 5)

    def test_rust_bundler_passes_and_produces_deterministic_outputs(self):
        res = subprocess.run(
            ["cargo", "test", "--manifest-path", str(ROOT / "tools/regen_swk/rs/Cargo.toml")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

        bundle = json.loads((OUT_DIR / "regen_bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["summary"]["nodes_count"], 22)
        self.assertEqual(bundle["summary"]["transitions_count"], 93)
        self.assertEqual(bundle["summary"]["elites_count"], 53)
        self.assertEqual(bundle["summary"]["councils_count"], 16)
        self.assertEqual(bundle["summary"]["mechanisms_count"], 18)

        self.assertIn("models", bundle)
        self.assertEqual(len(bundle["models"]["tenure_lifelines"]["records"]), 42)
        self.assertEqual(bundle["models"]["tenure_lifelines"]["survival_summary"]["individual_count"], 31)
        self.assertEqual(len(bundle["models"]["alluvial_flows"]["links"]), 18)
        self.assertGreater(
            bundle["models"]["local_roles_and_resistance"]["smuggling_resistance"]["stats"]["routes_total"]["east_patapahan_siak"],
            0,
        )
        self.assertEqual(len(bundle["models"]["semantic_cooccurrence"]["phases"]), 2)
        self.assertEqual(len(bundle["models"]["semantic_cooccurrence"]["prevalence_stats"]), 6)
        self.assertEqual(len(bundle["models"]["local_roles_and_resistance"]["council_counts"]), 14)
        self.assertEqual(len(bundle["models"]["local_roles_and_resistance"]["smuggling_resistance"]["cases"]), 10)

        for tr in bundle["transitions"]:
            self.assertIsNone(BANNED_RE.search(tr["title"] + " " + tr["summary"]), tr["event_id"])

        geo = json.loads((OUT_DIR / "regen_map.geojson").read_text(encoding="utf-8"))
        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertEqual(len(geo["features"]), 22)

    def test_astro_dist_built_with_bundle_and_geojson(self):
        self.assertTrue((DIST_DIR / "index.html").is_file(), "Astro dist/index.html missing")
        self.assertTrue((DIST_DIR / "data/regen_bundle.json").is_file(), "Astro dist data/regen_bundle.json missing")
        self.assertTrue((DIST_DIR / "data/regen_map.geojson").is_file(), "Astro dist data/regen_map.geojson missing")
        html = (DIST_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("Balaimansiang", html)
        self.assertIn("Soutan Tjaja Lading", html)
        self.assertIn("20 Mantri", html)
        self.assertIn("Linimasa Terpadu", html)
        self.assertIn("Rincian Masa Jabatan", html)
        self.assertIn("KAPLAN–MEIER", html)
        self.assertIn("Aliran Kelembagaan", html)
        self.assertIn("Konteks Kata HTR", html)
        self.assertIn("Peran Lokal", html)
        self.assertNotIn("model-panel-lifelines", html)
        self.assertIn("8→12 Penghulu", html)
        self.assertIn("9→5→4 Regenten", html)
        self.assertIn("4 Hoofdregenten", html)
        self.assertIn("Tarusan", html)
        self.assertIn("Air Haji", html)
        self.assertIn("Kampar Kiri", html)
        self.assertNotIn("10 menggugat", html)
        self.assertNotIn('stroke-dasharray="4 3"', html)
        self.assertIn("escapeHtml(p.name)", html)
        self.assertNotIn("HTR_UNCHECKED", html)
        self.assertIn("regen-miniblog-modal", html)
        self.assertIn("mb-close-top", html)
        self.assertIn("mb-jump-htr", html)
        self.assertIn("Buka Bacaan Penuh HTR", html)
        self.assertIn("DATUK / PENGHULU", html)
        self.assertIn("Radja Darat", html)
        self.assertIn("Panglima Diradja", html)
        self.assertIn("Radja Alam II", html)
        self.assertIn("Radja Lingang", html)
        self.assertIn("Radja Mangsor", html)
        self.assertIn("Soetan Basar", html)
        self.assertIn("Panglima→Regent", html)
        self.assertIn("Gouverneur Siri Nara", html)
        self.assertIn("Orang Kaya Kecil", html)
        self.assertIn("Sultan Samporna", html)
        self.assertIn("Sultan Mansur Sjah", html)
        self.assertIn("Radja Pasisir", html)
        self.assertIn("Siri Amar", html)
        self.assertIn("Radja Baros", html)
        self.assertIn("Radja Lelewangsa", html)
        self.assertIn("Radja Air Haji", html)
        self.assertIn("Radja Tarusan", html)
        self.assertIn("Dato Bendahara", html)
        self.assertIn("Rajo Duo Selo", html)
        self.assertIn("Limo Kaum", html)
        self.assertIn("Indermasyah", html)
        self.assertIn("Gagar Alam", html)
        self.assertIn("Puteri Jamilan", html)
        self.assertIn("Radja Suruaso", html)
        self.assertIn("Touan Kali", html)
        self.assertIn("1799", html)
        self.assertIn("Radja Djalil", html)
        self.assertIn("Dato Nansatie", html)
        self.assertIn("1775", html)
        self.assertIn("sankey-grad-", html)
        self.assertIn("tl-floating-tip", html)
        self.assertIn("Klik untuk buka Mini-Blog", html)
        self.assertIn("SUMATRA (1631–1799)", html)

        yr_tags = re.findall(r'<text\b([^>]*class="[^"]*tl-yr-lbl[^"]*"[^>]*)>\s*(\d{4})\s*</text>', html)
        self.assertGreater(len(yr_tags), 30)
        by_lane = {}
        for attrs, yr_s in yr_tags:
            xm = re.search(r'\bx="([0-9.]+)"', attrs)
            ym = re.search(r'\by="([0-9.]+)"', attrs)
            lm = re.search(r'\bdata-lane-key="([^"]+)"', attrs)
            self.assertTrue(xm and ym and lm, attrs)
            by_lane.setdefault(lm.group(1), []).append((float(xm.group(1)), float(ym.group(1)), yr_s))
        for lane_k, pts in by_lane.items():
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    x1, y1, yr1 = pts[i]
                    x2, y2, yr2 = pts[j]
                    self.assertFalse(
                        abs(x1 - x2) < 21.0 and abs(y1 - y2) < 7.0,
                        f"Overlapping year labels in {lane_k}: {yr1}@({x1},{y1}) vs {yr2}@({x2},{y2})",
                    )


if __name__ == "__main__":
    unittest.main()
