"""Pengujian korpus Uji Silang Hagerdal (2024) x CD / DR / GM / Plakaatboek / VOC 7964 / HTR.

Menjaga batas epistemik:
- Setiap kutipan verbatum harus ditemukan pada file_path:line_start..line_end (abaikan spasi/kapitalisasi);
- Lapisan sumber cetak (CD_CETAK, DR_CETAK, GM_CETAK, PB_CETAK) TIDAK boleh membawa penanda HTR_UNCHECKED;
- Lapisan pembanding HTR (HTR_UNCHECKED) wajib bertanda HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI;
- Tahun 1681 (DR1681: 214 slaven) dan 1682 (VOC 7964: 244 + 64 Madagaskar) tidak boleh digabung menjadi satu angka gabungan;
- Klaim Hagerdal (2024) terpisah dari bukti korpus primer, dengan tautan evidence_id yang valid.

python3 -B -m unittest tests.test_enclosure_salido_corpus -v"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data/research/enclosure_salido"
CORPUS_CSV = DIR / "salido_slave_circuits_corpus.csv"
MANIFESTS_CSV = DIR / "salido_dr_ship_cargoes.csv"
CLAIMS_CSV = DIR / "hagerdal_claims_cross_test.csv"
NOTES_MD = DIR / "enclosure_salido_notes.md"
VIZ_JSON = ROOT / "tools/enclosure_salido/web/data/enclosure_data.json"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas)\b|orang yang sama",
    re.I,
)
ALLOWED_MANIFEST_CATEGORIES = {
    "SLAVE_IN_CARGO",
    "SLAVE_PROCUREMENT_CARGO",
    "WESTKUST_EXTRACTION_CARGO",
}

ALLOWED_LAYERS = {
    "CD_CETAK",
    "DR_CETAK",
    "GM_CETAK",
    "PB_CETAK",
    "VOC_7964_DOCX",
    "HTR_UNCHECKED",
}
ALLOWED_ORIGINS = {
    "NIAS",
    "MADAGASCAR",
    "MALABAR",
    "MULTI_ORIGIN_TAXONOMY",
    "WESTKUST_ENCLOSURE_REGIME",
}
ALLOWED_DATE_TYPES = {"DOCUMENT_DATE", "ACT_DATE", "REPORTED_EVENT_DATE"}
ALLOWED_VERDICTS = {
    "TERDUKUNG_CD_DR",
    "DILENGKAPI_DR_GM_PB",
    "TIDAK_TERCAKUP_HAGERDAL",
    "PERLU_KEPUTUSAN_PENELITI",
}


def _norm(s):
    return re.sub(r"[\s\xad]+", "", s).lower()


class EnclosureSalidoCorpusTest(unittest.TestCase):
    def _verify_epistemic_and_verbatim(self, row, row_id, file_cache):
        layer = row["source_layer"]
        self.assertIn(layer, ALLOWED_LAYERS, row_id)
        self.assertIn(row["origin_group"], ALLOWED_ORIGINS, row_id)
        if layer == "HTR_UNCHECKED":
            self.assertEqual(row["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", row_id)
            self.assertTrue(row["file_path"].startswith("data/research/enclosure_salido/htr_extracts/"), row_id)
        elif layer == "VOC_7964_DOCX":
            self.assertEqual(row["verification_status"], "DOCX_TIDAK_DIPERIKSA", row_id)
        else:
            self.assertEqual(row["verification_status"], "KORPUS_CETAK", row_id)
            self.assertNotIn("HTR_UNCHECKED", json.dumps(row, ensure_ascii=False), row_id)

        fp = ROOT / row["file_path"]
        self.assertTrue(fp.exists(), f"{row_id}: missing {fp}")
        lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
        ls = int(row["line_start"])
        le = int(row["line_end"])
        self.assertGreaterEqual(ls, 1, row_id)
        self.assertLessEqual(ls, le, row_id)
        self.assertLessEqual(le, len(lines), f"{row_id}: line_end {le} > {len(lines)}")
        seg_raw = lines[ls - 1 : le]
        if layer == "HTR_UNCHECKED":
            seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in seg_raw]
        seg = _norm("".join(seg_raw))
        for frag in row["verbatim_quote"].split(" ... "):
            self.assertIn(_norm(frag), seg, f"{row_id}: quote fragment missing at {row['file_path']}:{ls}-{le} -> {frag[:70]}")

    def test_corpus_files_exist_and_schemas_valid(self):
        self.assertTrue(CORPUS_CSV.exists(), f"Missing {CORPUS_CSV}")
        self.assertTrue(MANIFESTS_CSV.exists(), f"Missing {MANIFESTS_CSV}")
        self.assertTrue(CLAIMS_CSV.exists(), f"Missing {CLAIMS_CSV}")

        with open(CORPUS_CSV, newline="", encoding="utf-8") as fh:
            corpus = list(csv.DictReader(fh))
        with open(MANIFESTS_CSV, newline="", encoding="utf-8") as fh:
            manifests = list(csv.DictReader(fh))
        with open(CLAIMS_CSV, newline="", encoding="utf-8") as fh:
            claims = list(csv.DictReader(fh))

        self.assertGreaterEqual(len(corpus), 35)
        self.assertGreaterEqual(len(manifests), 17)
        self.assertGreaterEqual(len(claims), 11)

        seen_layers = set()
        seen_origins = set()
        by_id = {}
        file_cache = {}
        for row in corpus:
            eid = row["evidence_id"]
            self.assertNotIn(eid, by_id, eid)
            by_id[eid] = row
            self.assertIn(row["date_type"], ALLOWED_DATE_TYPES, eid)
            seen_layers.add(row["source_layer"])
            seen_origins.add(row["origin_group"])
            self._verify_epistemic_and_verbatim(row, eid, file_cache)

        manifest_ids = set()
        seen_mcats = set()
        for m in manifests:
            mid = m["manifest_id"]
            self.assertNotIn(mid, manifest_ids, mid)
            manifest_ids.add(mid)
            self.assertIn(m["manifest_category"], ALLOWED_MANIFEST_CATEGORIES, mid)
            seen_mcats.add(m["manifest_category"])
            self.assertTrue(m["ship_name"].strip(), mid)
            self.assertTrue(m["cargo_value_raw"].strip(), mid)
            int(m["cargo_guilders_approx"])
            int(m["enslaved_in_cargo_count"])
            self._verify_epistemic_and_verbatim(m, mid, file_cache)

        self.assertEqual(seen_mcats, ALLOWED_MANIFEST_CATEGORIES)
        self.assertEqual(seen_layers, ALLOWED_LAYERS)
        self.assertEqual(seen_origins, ALLOWED_ORIGINS)
        self.assertIn("ES-DR1661-MALABAR", by_id)
        self.assertEqual(by_id["ES-DR1661-MALABAR"]["year"], "1661")

        # No silent double counting between 1681 DR and 1682 VOC 7964
        r1681 = by_id["ES-DR1681-MINETAX"]
        r1682 = by_id["ES-VOC7964-244"]
        self.assertEqual(r1681["year"], "1681")
        self.assertEqual(r1682["year"], "1682")
        self.assertNotEqual(r1681["source_layer"], r1682["source_layer"])

        # Claims matrix cross-check
        claim_ids = set()
        verdicts = set()
        for cl in claims:
            cid = cl["claim_id"]
            self.assertNotIn(cid, claim_ids, cid)
            claim_ids.add(cid)
            self.assertIn(cl["verdict"], ALLOWED_VERDICTS, cid)
            verdicts.add(cl["verdict"])
            refs = [x.strip() for x in cl["supporting_evidence_ids"].split(";") if x.strip()]
            self.assertTrue(refs, cid)
            for ref in refs:
                self.assertIn(ref, by_id, f"{cid}: unknown evidence_id {ref}")
            self.assertIn("026-049+Hägerdal.md", cl["hagerdal_locator"], cid)

        self.assertIn("TERDUKUNG_CD_DR", verdicts)
        self.assertIn("DILENGKAPI_DR_GM_PB", verdicts)
        self.assertIn("TIDAK_TERCAKUP_HAGERDAL", verdicts)

    def test_zero_overclaim_across_all_enclosure_salido_files(self):
        for p in (CORPUS_CSV, MANIFESTS_CSV, CLAIMS_CSV, NOTES_MD):
            txt = p.read_text(encoding="utf-8")
            m = BANNED_OVERCLAIM_RE.search(txt)
            self.assertIsNone(m, f"Banned overclaim word found in {p.name}: {m.group(0) if m else ''}")

    def test_exported_enclosure_json_matches_corpus_and_1682_counts(self):
        self.assertTrue(VIZ_JSON.exists(), f"Missing exported JSON: {VIZ_JSON}")
        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], "enclosure_salido/1")
        with open(CORPUS_CSV, newline="", encoding="utf-8") as fh:
            corpus = list(csv.DictReader(fh))
        with open(MANIFESTS_CSV, newline="", encoding="utf-8") as fh:
            manifests = list(csv.DictReader(fh))
        with open(CLAIMS_CSV, newline="", encoding="utf-8") as fh:
            claims = list(csv.DictReader(fh))
        self.assertEqual(data["summary"]["total_evidence"], len(corpus))
        self.assertEqual(data["summary"]["total_ship_manifests"], len(manifests))
        self.assertEqual(len(data["ship_manifests"]), len(manifests))
        self.assertEqual(len(data["voyage_attrition"]), 3)
        self.assertEqual(data["summary"]["total_claims"], len(claims))
        self.assertEqual(data["snapshots"]["dr_1681"]["enslaved_total"], 214)
        self.assertEqual(data["snapshots"]["salido_1682"]["total_base_jan_1682"], 244)
        self.assertEqual(data["snapshots"]["salido_1682"]["madagascar_feb_1682"], 64)


if __name__ == "__main__":
    unittest.main()
