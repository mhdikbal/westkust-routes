import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "frontend") not in sys.path:
    sys.path.insert(0, str(ROOT / "frontend"))

from map_app import letter_corpus_b6  # noqa: E402

BANNED_RE = re.compile(
    r"\b(?:terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat|orang yang sama)\b",
    re.I,
)
AI_SLOP_RE = re.compile(
    r"(?:protes sopan|sidik jari retoris|valensi diplomatik|monograf interaktif|sintesis naratif langsung)",
    re.I,
)


class SuratSwkNlpAndUiTests(unittest.TestCase):
    def test_batch6_frozen_contract_intact(self):
        b6_data = letter_corpus_b6.load_letter_corpus()
        self.assertEqual(len(b6_data["records"]), 13)
        self.assertEqual(len(b6_data["networkNodes"]), 230)
        self.assertEqual(len(b6_data["networkEdges"]), 340)

    def test_letters_corpus_csv_coverage_and_no_overclaim(self):
        csv_path = ROOT / "data/research/surat_swk/swk_letters_corpus.csv"
        self.assertTrue(csv_path.is_file(), f"Missing {csv_path}")
        raw_text = csv_path.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(raw_text), "Banned overclaim word found in swk_letters_corpus.csv")
        with csv_path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 180)
        zones = {r["zone"] for r in rows}
        self.assertEqual(zones, {"DAREK", "RANTAU", "PASISIA"})
        doc_types = {r["document_type"] for r in rows}
        self.assertEqual(doc_types, {"SURAT_MELAYU_TERJEMAHAN", "KONTRAK_DAGANG_CD"})

    def test_glossary_and_surat_data_json(self):
        gl_path = ROOT / "data/research/surat_swk/epistolary_glossary_wnt.json"
        self.assertTrue(gl_path.is_file())
        gl_text = gl_path.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(gl_text))
        gl_data = json.loads(gl_text)
        self.assertGreaterEqual(gl_data["total_entries"], 70)

        out_path = ROOT / "tools/graph_v2/web/data/surat_data.json"
        self.assertTrue(out_path.is_file(), f"Missing {out_path}")
        out_text = out_path.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(out_text), "Banned overclaim word found in surat_data.json")
        self.assertIsNone(AI_SLOP_RE.search(out_text), "AI slop phrase found in surat_data.json")
        data = json.loads(out_text)
        self.assertGreaterEqual(data["counts"]["total_letters"], 180)
        self.assertGreaterEqual(data["counts"]["by_document_type"]["SURAT_MELAYU_TERJEMAHAN"], 80)
        self.assertGreaterEqual(data["counts"]["by_document_type"]["KONTRAK_DAGANG_CD"], 100)
        place_ids = {p["place_id"] for p in data.get("network_places", [])}
        for pid in ("PL-PALEMBANG", "PL-JOHOR_RIAU", "PL-NANING_REMBAU"):
            self.assertIn(pid, place_ids)
        self.assertGreaterEqual(data["counts"]["polite_protest_paradox_count"], 1)
        self.assertTrue(len(data.get("stance_cross_matrix", [])) >= 1)
        self.assertIn("KOOPERATIF_ALIANSI", data.get("dimension_top_triggers", {}))
        aliansi_terms = {x["term"] for x in data["dimension_top_triggers"]["KOOPERATIF_ALIANSI"]}
        self.assertNotIn("kompeni", aliansi_terms)
        self.assertEqual(
            data["metadata"]["nlp_pipeline"]["gysbert_v2_meta"]["model"],
            "emanjavacas/GysBERT-v2",
        )
        gys_classes = {rec["gysbert_top_discourse"] for rec in data["letters"]}
        self.assertGreaterEqual(len(gys_classes), 4, f"GysBERT collapsed to {gys_classes}")
        for z in ("DAREK", "RANTAU", "PASISIA"):
            terms = {t["term"] for t in data["zone_summary"][z]["distinctive_terms"]}
            self.assertTrue(terms.isdisjoint({"en", "de", "can", "l01", "compagnie"}), f"Stopwords leaked in {z}: {terms}")
        for rec in data["letters"]:
            self.assertIn("sem_x", rec)
            self.assertIn("sem_y", rec)
            self.assertEqual(len(rec["nearest_neighbors"]), 3)
            self.assertIn("epistolary_stance", rec)
            self.assertIn("gysbert_prototype_similarity", rec)

    def test_ui_assets_carto_nav_and_django_routes(self):
        web_dir = ROOT / "tools/graph_v2/web"
        surat_html = (web_dir / "surat.html").read_text(encoding="utf-8")
        surat_js = (web_dir / "surat.js").read_text(encoding="utf-8")
        self.assertIsNone(BANNED_RE.search(surat_html))
        self.assertIsNone(BANNED_RE.search(surat_js))
        self.assertIsNone(AI_SLOP_RE.search(surat_html), "AI slop phrase found in surat.html")
        self.assertIsNone(AI_SLOP_RE.search(surat_js), "AI slop phrase found in surat.js")
        self.assertIn("surat.js", surat_html)
        self.assertIn("applySurBasemap", surat_js)
        self.assertIn("./api/config", surat_js)
        self.assertIn("../enclosure/api/config", surat_js)
        for field in (
            "sender_label",
            "recipient_label",
            "KOOPERATIF_ALIANSI",
            "PROTES_KELUHAN_AUDIT",
            "lemma_modern",
            "cosine_similarity",
            "renderTimelineChart",
            "renderSankeyChart",
            "renderRadarChart",
            "renderTopicHeatmap",
            "renderReadingSheet",
            "buildNarrativeSynthesis",
            "SURAT_MELAYU_TERJEMAHAN",
            "KONTRAK_DAGANG_CD",
            "crossPairFilter",
            "triggerWordFilter",
            "sur-radar-chord",
        ):
            self.assertIn(field, surat_js)

        for nav_file in ("index.html", "etnografi.html", "surat.html"):
            content = (web_dir / nav_file).read_text(encoding="utf-8")
            self.assertIn('id="link-surat"', content)

        urls_py = (ROOT / "frontend/map_app/urls.py").read_text(encoding="utf-8")
        views_py = (ROOT / "frontend/map_app/views.py").read_text(encoding="utf-8")
        self.assertIn('path("riset/surat/", views.riset_surat_index', urls_py)
        self.assertIn('path("riset/surat/api/config", views.enclosure_config', urls_py)
        self.assertIn("def riset_surat_index(request):", views_py)
        self.assertIn('"data/surat_data.json"', views_py)


if __name__ == "__main__":
    unittest.main()
