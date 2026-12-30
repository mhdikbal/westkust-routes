import csv
import json
import re
import unittest
from pathlib import Path

from tools.research import build_early_westkust_3sources_model as m3s

ROOT = Path(__file__).resolve().parents[1]
MODEL_JSON = ROOT / "data/research/early_westkust_3sources_model.json"
PANEL_CSV = ROOT / "data/research/early_westkust_3sources_panel_1529_1621.csv"
FIG_SVG = ROOT / "docs/journal_figures/fig_aceh_westkust_1529_1616.svg"
FIG_PNG = ROOT / "docs/journal_figures/fig_aceh_westkust_1529_1616.png"

BANNED_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas)\b",
    re.I,
)


class EarlyWestkust3SourcesModelTests(unittest.TestCase):
    def test_deterministic_model_json_matches_builder(self):
        self.assertTrue(MODEL_JSON.is_file())
        self.assertTrue(PANEL_CSV.is_file())
        self.assertTrue(FIG_SVG.is_file())
        self.assertTrue(FIG_PNG.is_file())
        on_disk = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
        self.assertEqual(on_disk, m3s.build_payload())

    def test_verbatim_anchors_across_five_primary_sources(self):
        pires = re.sub(
            r"\s+", " ",
            (ROOT / "docs/tome_pires_1515_sumatra_extract.txt").read_text(encoding="utf-8", errors="ignore"),
        )
        self.assertIn("The kings of Menangkabau are three", pires)
        self.assertIn("key to the land of Menangkabau", pires)
        self.assertIn("Pate Rodim", pires)

        parm = (ROOT / "docs/lediscoursdelana00parm.md").read_text(encoding="utf-8", errors="ignore").splitlines()
        parm_primary = "\n".join(parm[3129:3965])
        self.assertIn("Chabandaire de Ticou", parm_primary)
        self.assertIn("seigneurie de la ville de Ticou", parm_primary)
        self.assertIn("Andripour", parm_primary)
        self.assertIn("Priame", parm_primary)
        self.assertEqual(len(re.findall(r"\b(achem|achin|atchin|aceh)\b", parm_primary, re.I)), 0)

        lanc = re.sub(
            r"\s+", " ",
            (ROOT / "docs/voyagesofsirjame00markrich.md").read_text(encoding="utf-8", errors="ignore"),
        )
        self.assertIn("THE SUSAN SENT TO PRIAMAN", lanc)
        self.assertIn("Governor and principal men ofTecoa", lanc)
        self.assertEqual(len(re.findall(r"\b(indrap\w*|andrap\w*|indop\w*)\b", lanc, re.I)), 0)
        self.assertEqual(len(re.findall(r"\b(padang|salido|baros|barus|baruse)\b", lanc, re.I)), 0)

        kerr11 = re.sub(
            r"\s+", " ",
            (ROOT / "docs/gutenberg_13055_chapter3_11_extract.md").read_text(encoding="utf-8", errors="ignore"),
        )
        self.assertIn("not under the dominion of the king of Acheen", kerr11)
        self.assertIn("commands the people of Tecoo", kerr11)

        beau = re.sub(
            r"\s+", " ",
            (ROOT / "docs/beaulieu_1619_1622_harris_extract.txt").read_text(encoding="utf-8", errors="ignore"),
        )
        self.assertIn("Kingdom of Manimcabo", beau)
        self.assertIn("Andripoura", beau)
        self.assertIn("Padang", beau)

        dias = re.sub(
            r"\s+", " ",
            (ROOT / "docs/kisah_kapal_karam_sumatra.txt").read_text(encoding="utf-8", errors="ignore"),
        )
        self.assertIn("ouro muito fino de Monancabo", dias)
        self.assertIn("doze e quinze quintaes", dias)
        self.assertIn("os temem como a próprios", dias)
        self.assertIn("outenta almadias", dias)
        self.assertIn("por terra a Malaca", dias)
        self.assertIn("Xabandar da terra", dias)
        self.assertIn("seu Bendara", dias)
        self.assertIn("Baleus d'El Rei", dias)

    def test_concordance_counts_and_zero_overclaim(self):
        data = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
        c16 = data["claim_vs_eyewitness_concordance_1615_1616"]
        self.assertEqual(c16["surat_emas_1615_claimed_count"], 7)
        self.assertEqual(len(c16["corroborated_operational_by_1616"]), 4)
        self.assertEqual(c16["directly_falsified_by_1616_eyewitness"], ["Jambi (Jambo)"])

        c21 = data["claim_vs_eyewitness_concordance_1615_1621"]
        self.assertEqual(len(c21["corroborated_operational_by_1621"]), 4)
        self.assertEqual(c21["unattested_operational_by_1621"], ["Salido (Salida)"])
        self.assertEqual(c21["directly_falsified_by_1616_1621_eyewitness"], ["Indrapura (Andripour)", "Jambi (Jambo)"])

        dias_meta = data["sources_verified"]["henrique_dias_1561"]
        self.assertEqual(dias_meta["gold_to_malacca_quintais_per_year"], "12-15")
        self.assertTrue(dias_meta["banda_de_fora_unnavigated_blindspot"])
        self.assertTrue(dias_meta["aceh_reputational_terror_bluff"])
        self.assertEqual(dias_meta["menencabo_campar_river_war_almadias"], 80)
        self.assertEqual(dias_meta["coastal_days_to_sunda_banten"], 10)

        self.assertIsNone(BANNED_RE.search(MODEL_JSON.read_text(encoding="utf-8")))
        self.assertIsNone(BANNED_RE.search(PANEL_CSV.read_text(encoding="utf-8")))

        with PANEL_CSV.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)


if __name__ == "__main__":
    unittest.main()
