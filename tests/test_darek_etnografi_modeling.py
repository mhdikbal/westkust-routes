"""Uji kontrak pemodelan 8 simpul Darek tipis, etnografi sebaran suku, dan antrean verifikasi paleografi HTR."""
import csv
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from graph_v2 import build_graph_v2 as G2  # noqa: E402

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)


class DarekEtnografiModelingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gv2 = json.loads((ROOT / "tools/graph_v2/web/data/graph_v2_data.json").read_text(encoding="utf-8"))
        cls.seed = json.loads((ROOT / "data/research/adat_tree/adat_tree_seed.json").read_text(encoding="utf-8"))
        cls.glosses = json.loads((ROOT / "data/research/graph/adjudication/researcher_glosses_v2.json").read_text(encoding="utf-8"))
        cls.deg = Counter()
        for e in cls.gv2["edges"]:
            cls.deg[e["source"]] += 1
            cls.deg[e["target"]] += 1

    def test_eight_darek_places_meet_target_degrees(self):
        targets = {
            "PL-DANAU": 4,
            "PL-PADANG_GANTING": 6,
            "PL-KERINCI": 8,
            "PL-LIMO_KAUM": 10,
            "PL-V_KOTO": 8,
            "PL-SUNGAI_TARAB": 10,
            "PL-XIII_KOTO": 10,
            "PL-SURUASO": 12,
        }
        for pid, minimum in targets.items():
            self.assertGreaterEqual(self.deg[pid], minimum, f"{pid} degree={self.deg[pid]} < {minimum}")

    def test_ethnography_soekoe_and_population_bundles(self):
        with (ROOT / "data/research/etnografi_swk/swk_soekoe_distribution.csv").open(encoding="utf-8", newline="") as f:
            s_rows = list(csv.DictReader(f))
        s_ids = {r["record_id"] for r in s_rows}
        for i in range(14, 21):
            self.assertIn(f"ETN-SOEKOE-{i:03d}", s_ids)

        with (ROOT / "data/research/etnografi_swk/swk_population_households.csv").open(encoding="utf-8", newline="") as f:
            p_rows = list(csv.DictReader(f))
        p_ids = {r["record_id"] for r in p_rows}
        self.assertIn("ETN-POP-009", p_ids)
        self.assertIn("ETN-POP-010", p_ids)

    def test_glosses_and_paleography_queue_epistemic_guards(self):
        g_ids = {g["gloss_id"] for g in self.glosses["glosses"]}
        self.assertIn("GLOSS-010", g_ids)
        self.assertIn("GLOSS-011", g_ids)
        for g in self.glosses["glosses"]:
            if g["gloss_id"] in ("GLOSS-010", "GLOSS-011"):
                self.assertFalse(g["identity_confirmed"])
                self.assertEqual(g["effect"], "GLOSS_DISPLAY_ONLY")

        q_path = ROOT / "data/research/paleography_verification_queue.csv"
        with q_path.open(encoding="utf-8", newline="") as f:
            q_rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(q_rows), 16)
        for r in q_rows:
            self.assertIn(r["verification_status"], ("VERIFIED_MATCH", "VERIFIED_CORRECTED"))
            self.assertIsNone(BANNED_RE.search(" ".join(r.values())), f"Overclaim in {r['packet_id']}")

        # Seluruh 16 paket terverifikasi dipromosikan oleh _load_verified_paleography_scans
        verified_set = G2._load_verified_paleography_scans(q_path)
        self.assertEqual(len(verified_set), len(q_rows))
        self.assertEqual(
            G2._infer_ranji_tier({"file": "data/research/htr_extracts/8553_0209.txt", "volume": "NA8553"}),
            "HTR_DIVERIFIKASI_PENELITI",
        )

        # Simulasi berkas antrean sementara dengan status VERIFIED_MATCH
        with tempfile.NamedTemporaryFile("w+", suffix=".csv", encoding="utf-8", newline="") as tf:
            writer = csv.writer(tf)
            writer.writerow(["packet_id", "inv_scan", "verification_status"])
            writer.writerow(["TEST-1", "8553_0209", "VERIFIED_MATCH"])
            writer.writerow(["TEST-2", "8491_0290", "PENDING_IMAGE_CHECK"])
            tf.flush()
            verified = G2._load_verified_paleography_scans(Path(tf.name))
            self.assertEqual(verified, {"8553_0209"})
            self.assertEqual(
                G2._infer_ranji_tier({"file": "8553_0209.txt", "volume": "NA8553"}, verified_scans=verified),
                "HTR_DIVERIFIKASI_PENELITI",
            )


if __name__ == "__main__":
    unittest.main()
