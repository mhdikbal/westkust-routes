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
CLAIMS_CSV = DIR / "hagerdal_claims_cross_test.csv"
VIZ_JSON = ROOT / "tools/enclosure_salido/web/data/enclosure_data.json"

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
    def test_corpus_files_exist_and_schemas_valid(self):
        self.assertTrue(CORPUS_CSV.exists(), f"Missing {CORPUS_CSV}")
        self.assertTrue(CLAIMS_CSV.exists(), f"Missing {CLAIMS_CSV}")

        with open(CORPUS_CSV, newline="", encoding="utf-8") as fh:
            corpus = list(csv.DictReader(fh))
        with open(CLAIMS_CSV, newline="", encoding="utf-8") as fh:
            claims = list(csv.DictReader(fh))

        self.assertGreaterEqual(len(corpus), 24)
        self.assertGreaterEqual(len(claims), 8)

        seen_layers = set()
        seen_origins = set()
        by_id = {}
        file_cache = {}
        for row in corpus:
            eid = row["evidence_id"]
            self.assertNotIn(eid, by_id, eid)
            by_id[eid] = row
            layer = row["source_layer"]
            origin = row["origin_group"]
            self.assertIn(layer, ALLOWED_LAYERS, eid)
            self.assertIn(origin, ALLOWED_ORIGINS, eid)
            self.assertIn(row["date_type"], ALLOWED_DATE_TYPES, eid)
            seen_layers.add(layer)
            seen_origins.add(origin)

            # Epistemic separation
            if layer == "HTR_UNCHECKED":
                self.assertEqual(row["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", eid)
                self.assertTrue(row["file_path"].startswith("data/research/enclosure_salido/htr_extracts/"), eid)
            elif layer == "VOC_7964_DOCX":
                self.assertEqual(row["verification_status"], "DOCX_TIDAK_DIPERIKSA", eid)
            else:
                self.assertEqual(row["verification_status"], "KORPUS_CETAK", eid)
                self.assertNotIn("HTR_UNCHECKED", json.dumps(row, ensure_ascii=False), eid)

            # Verbatim quote at locator
            fp = ROOT / row["file_path"]
            self.assertTrue(fp.exists(), f"{eid}: missing {fp}")
            lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
            ls = int(row["line_start"])
            le = int(row["line_end"])
            self.assertGreaterEqual(ls, 1, eid)
            self.assertLessEqual(ls, le, eid)
            self.assertLessEqual(le, len(lines), f"{eid}: line_end {le} > {len(lines)}")
            seg_raw = lines[ls - 1 : le]
            if layer == "HTR_UNCHECKED":
                seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in seg_raw]
            seg = _norm("".join(seg_raw))
            for frag in row["verbatim_quote"].split(" ... "):
                self.assertIn(_norm(frag), seg, f"{eid}: quote fragment missing at {row['file_path']}:{ls}-{le} -> {frag[:70]}")

        self.assertEqual(seen_layers, ALLOWED_LAYERS)
        self.assertEqual(seen_origins, ALLOWED_ORIGINS)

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

    def test_exported_enclosure_json_matches_corpus_and_1682_counts(self):
        self.assertTrue(VIZ_JSON.exists(), f"Missing exported JSON: {VIZ_JSON}")
        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertEqual(data["schema_version"], "enclosure_salido/1")
        with open(CORPUS_CSV, newline="", encoding="utf-8") as fh:
            corpus = list(csv.DictReader(fh))
        with open(CLAIMS_CSV, newline="", encoding="utf-8") as fh:
            claims = list(csv.DictReader(fh))
        self.assertEqual(data["summary"]["total_evidence"], len(corpus))
        self.assertEqual(data["summary"]["total_claims"], len(claims))
        self.assertEqual(data["snapshots"]["dr_1681"]["enslaved_total"], 214)
        self.assertEqual(data["snapshots"]["salido_1682"]["total_base_jan_1682"], 244)
        self.assertEqual(data["snapshots"]["salido_1682"]["madagascar_feb_1682"], 64)


if __name__ == "__main__":
    unittest.main()
