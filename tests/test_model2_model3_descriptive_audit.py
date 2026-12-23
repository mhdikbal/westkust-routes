import csv
import json
import re
import unittest
from pathlib import Path

from tools import audit_model2_markov_transitions as m2
from tools import build_model3_descriptive_temporal as m3

ROOT = Path(__file__).resolve().parent.parent
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"
M3_EXPORT = ROOT / "data/export/model3_descriptive_temporal.json"
M3_STATIC = ROOT / "frontend/map_app/static/map_app/data/model3_descriptive_temporal_v1.json"
M2_EXPORT = ROOT / "data/export/model2_markov_audit.json"
M2_STATIC = ROOT / "frontend/map_app/static/map_app/data/model2_markov_audit_v1.json"
DTP_JS = ROOT / "frontend/map_app/static/map_app/js/descriptive_temporal_panel.js"
PEMODELAN_HTML = ROOT / "frontend/map_app/templates/map_app/riset_pemodelan.html"
VIZ_JSON = ROOT / "tools/adat_viz/data/viz_data.json"

BANNED_WORDS = (
    "terbukti",
    "dikonfirmasi",
    "terkonfirmasi",
    "mengonfirmasi",
    "membuktikan",
    "identik",
    "pasti",
    "mutlak",
    "tuntas",
    "confirmed",
    "dominan",
    "orang yang sama",
)


def _find_banned(text: str) -> list[str]:
    low = text.lower()
    hits = []
    for term in BANNED_WORDS:
        if term == "orang yang sama":
            if term in low:
                hits.append(term)
        elif re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low):
            hits.append(term)
    return hits


class Model2Model3DescriptiveAuditTests(unittest.TestCase):
    def test_model3_descriptive_temporal_determinism_and_precision(self):
        self.assertTrue(M3_EXPORT.exists())
        self.assertTrue(M3_STATIC.exists())
        self.assertEqual(M3_EXPORT.read_bytes(), M3_STATIC.read_bytes())

        payload = json.loads(M3_EXPORT.read_text(encoding="utf-8"))
        self.assertEqual(payload, m3.build_payload())
        gov = payload["governance"]
        self.assertEqual(gov["model_id"], "MODEL3_DESCRIPTIVE_TRANSITION")
        self.assertEqual(gov["status"], "ACTIVE_RECOMMENDED_PATH")
        self.assertEqual(gov["hawkes_legacy_status"], "ARCHIVED_EXPLORATORY_DEPRECATED")
        self.assertEqual(gov["hawkes_authorized_rows"], 0)
        self.assertEqual(gov["source_grounded_causal_edges"], 0)
        self.assertIs(gov["jitter_applied"], False)

        with LINIMASA_CSV.open("r", encoding="utf-8", newline="") as fh:
            n_csv = sum(1 for _ in csv.DictReader(fh))

        ov = payload["counts_overview"]
        self.assertEqual(ov["total_rows"], n_csv)
        self.assertEqual(ov["verified_or_printed_rows"] + ov["htr_unchecked_rows"], n_csv)

        for key in ("verified_only", "all_including_htr_unchecked"):
            layer = payload["layers"][key]
            self.assertEqual(sum(layer["precision_counts"].values()), layer["total_events"])
            self.assertEqual(sum(layer["event_type_counts"].values()), layer["total_events"])
            self.assertEqual(sum(d["total"] for d in layer["by_decade"]), layer["total_events"])

    def test_model2_markov_audit_determinism_wilson_and_gates(self):
        self.assertTrue(M2_EXPORT.exists())
        self.assertTrue(M2_STATIC.exists())
        self.assertEqual(M2_EXPORT.read_bytes(), M2_STATIC.read_bytes())

        payload = json.loads(M2_EXPORT.read_text(encoding="utf-8"))
        self.assertEqual(payload, m2.build_payload())
        self.assertEqual(payload["governance"]["model_id"], "MODEL2_MARKOV")
        self.assertEqual(payload["governance"]["status"], "MARKOV_STATUS_AUDIT_PACK_GENERATED")
        self.assertIs(payload["governance"]["causal_claim_authorized"], False)

        leg = payload["datasets"]["legacy_baseline_101"]
        self.assertEqual(leg["transition_gate_audit"]["total_status_rows"], 101)
        all345 = payload["datasets"]["corpus_345_all_including_htr_unchecked"]
        ver345 = payload["datasets"]["corpus_345_verified_only"]
        self.assertGreater(all345["transition_gate_audit"]["total_status_rows"], leg["transition_gate_audit"]["total_status_rows"])
        self.assertGreater(
            all345["transition_gate_audit"]["total_status_rows"],
            ver345["transition_gate_audit"]["total_status_rows"],
        )

        # foreign_orbit muncul pada korpus 345, berbeda dengan baseline 101 yang bernilai 0
        all_states = {s["state"]: s for s in all345["state_stats"]}
        self.assertGreater(all_states["foreign_orbit"]["n_rows"], 0)

        for ds in payload["datasets"].values():
            g = ds["transition_gate_audit"]
            self.assertEqual(g["strictly_ordered_pairs"] + g["same_year_tie_pairs"], g["total_pairs"])
            self.assertEqual(g["self_reaffirmation_pairs"] + g["state_change_pairs"], g["total_pairs"])
            for st in ds["state_stats"]:
                if st["n_outgoing"] == 0:
                    self.assertIsNone(st["p_self"])
                    self.assertIsNone(st["ci95_lo"])
                else:
                    self.assertTrue(0.0 <= st["ci95_lo"] <= st["p_self"] <= st["ci95_hi"] <= 1.0)

    def test_no_banned_overclaim_and_template_guardrails(self):
        for p in (M3_EXPORT, M2_EXPORT, DTP_JS):
            txt = p.read_text(encoding="utf-8")
            self.assertEqual(_find_banned(txt), [], f"kata terlarang pada {p.name}")

        viz = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        nm_txt = json.dumps(viz["network_metrics"], ensure_ascii=False)
        self.assertEqual(_find_banned(nm_txt), [])
        self.assertNotIn("perlawanan vs koersi", nm_txt.lower())
        self.assertIn("model 3", nm_txt.lower())

        html = PEMODELAN_HTML.read_text(encoding="utf-8")
        self.assertIn("ARCHIVED_EXPLORATORY_DEPRECATED", html)
        self.assertIn("MARKOV_STATUS_UNVERIFIED", html)
        self.assertIn("MODEL3_DESCRIPTIVE_TRANSITION", html)
        self.assertIn("ACTIVE_RECOMMENDED_PATH", html)
        self.assertIn("data-model3-descriptive", html)
        self.assertIn("data-model2-audit", html)
        self.assertIn("descriptive_temporal_panel.js", html)
        for old_val in ("0,257", "0,421", "0,622", "0,677"):
            self.assertNotIn(old_val, html)
        self.assertNotIn("hawkes-div", html)
        self.assertNotIn("kaskade defeksi", html.lower())


if __name__ == "__main__":
    unittest.main()
