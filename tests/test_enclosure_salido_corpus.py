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
SETTLEMENT_4_CSV = DIR / "salido_settlement_intermarriage_4layers.csv"
RVJ_CSV = DIR / "salido_raad_justitie_verdicts.csv"
MISCONDUCT_CSV = DIR / "salido_voc_misconduct_corpus.csv"
PAYROLL_CSV = DIR / "salido_payroll_expense_ledgers.csv"
MISCONDUCT_MD = ROOT / "docs/kasus-koruptif-manipulatif-eksploitatif-pegawai-voc-westkust.md"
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
    "HTR_VERIFIED",
    "TRANSKRIPSI_PENELITI_DOCX",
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
        elif layer == "HTR_VERIFIED":
            self.assertEqual(row["verification_status"], "DIVERIFIKASI_PENELITI", row_id)
            self.assertTrue(row["file_path"].startswith("data/research/enclosure_salido/htr_extracts/"), row_id)
        elif layer == "GT_PAGEXML_NA":
            self.assertEqual(row["verification_status"], "GT_PAGEXML_NA", row_id)
        elif layer == "TRANSKRIPSI_PENELITI_DOCX":
            self.assertEqual(row["verification_status"], "TRANSKRIPSI_MANUAL_PENELITI", row_id)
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
        if layer in ("HTR_UNCHECKED", "HTR_VERIFIED", "GT_PAGEXML_NA"):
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
        for p in (CORPUS_CSV, MANIFESTS_CSV, CLAIMS_CSV, SETTLEMENT_4_CSV, RVJ_CSV, MISCONDUCT_CSV, MISCONDUCT_MD, NOTES_MD):
            txt = p.read_text(encoding="utf-8")
            m = BANNED_OVERCLAIM_RE.search(txt)
            self.assertIsNone(m, f"Banned overclaim word found in {p.name}: {m.group(0) if m else ''}")

    def test_settlement_4layers_verbatim_and_json_parity(self):
        self.assertTrue(SETTLEMENT_4_CSV.exists(), f"Missing {SETTLEMENT_4_CSV}")
        with open(SETTLEMENT_4_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 39)
        seen_layers = set()
        verified_cases = 0
        file_cache = {}
        expected_epi = {
            "1": ("LAPIS_1_ANTAR_BUDAK", "TERDOKUMENTASI_LANGSUNG"),
            "2": ("LAPIS_2_RUMAH_TANGGA_CAMPURAN", "TERDOKUMENTASI_LANGSUNG"),
            "3": ("LAPIS_3_AKULTURASI_DOMESTIK", "INDIKASI_TIDAK_LANGSUNG"),
            "4": ("LAPIS_4_BATAS_BUKTI_ADAT", "BELUM_ADA_BUKTI_LANGSUNG"),
        }
        for r in rows:
            cid = r["case_id"]
            lnum = r["layer_num"]
            self.assertIn(lnum, expected_epi, cid)
            seen_layers.add(lnum)
            self.assertEqual((r["layer_code"], r["epistemic_status"]), expected_epi[lnum], cid)
            for excl in ("8584_0062", "8584_0149", "6849_0421"):
                self.assertNotIn(excl, r["file_path"], cid)
            slayer = r["source_layer"]
            if slayer == "HTR_UNCHECKED":
                self.assertEqual(r["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", cid)
            elif slayer == "HTR_VERIFIED":
                self.assertEqual(r["verification_status"], "DIVERIFIKASI_PENELITI", cid)
                verified_cases += 1
            elif slayer == "TRANSKRIPSI_PENELITI_DOCX":
                self.assertEqual(r["verification_status"], "TRANSKRIPSI_MANUAL_PENELITI", cid)
            elif slayer == "GT_PAGEXML_NA":
                self.assertEqual(r["verification_status"], "GT_PAGEXML_NA", cid)
            else:
                self.assertEqual(r["verification_status"], "KORPUS_CETAK", cid)
            fp = ROOT / r["file_path"]
            self.assertTrue(fp.exists(), f"{cid}: missing {fp}")
            lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
            ls, le = int(r["line_start"]), int(r["line_end"])
            seg_raw = lines[ls - 1 : le]
            if slayer in ("HTR_UNCHECKED", "HTR_VERIFIED"):
                seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in seg_raw]
            seg = _norm("".join(seg_raw))
            for frag in r["verbatim_quote"].split(" ... "):
                self.assertIn(_norm(frag), seg, f"{cid}: quote mismatch at {r['file_path']}:{ls}-{le}")
        self.assertEqual(seen_layers, {"1", "2", "3", "4"})
        self.assertGreaterEqual(verified_cases, 31)

        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertIn("settlement_4layers", data)
        s4 = data["settlement_4layers"]
        self.assertEqual(len(s4["layers"]), 4)
        self.assertEqual(len(s4["pathways"]), 5)
        self.assertEqual(len(s4["cases"]), len(rows))
        self.assertEqual(data["summary"]["total_settlement_cases"], len(rows))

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

    def test_raad_justitie_verdicts_verbatim_and_json_parity(self):
        self.assertTrue(RVJ_CSV.exists(), f"Missing {RVJ_CSV}")
        with open(RVJ_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 24)
        allowed_cats = {
            "BAKAR_HIDUP_HIDUP",
            "TANG_MEMBARA_RODA",
            "CAMBUK_CAP_PANAS_RANTAI",
            "RANTAI_TAMBANG_SALIDO",
            "GANTUNG_DAN_PEMBANDING",
        }
        seen_cats = set()
        verified_ids = set()
        file_cache = {}
        for r in rows:
            vid = r["verdict_id"]
            self.assertIn(r["punishment_category"], allowed_cats, vid)
            seen_cats.add(r["punishment_category"])
            for excluded in ("8584_0062", "8584_0149", "Calicoilan", "Tolintok"):
                self.assertNotIn(excluded, r["file_path"] + r["place_context"], vid)
            slayer = r["source_layer"]
            if slayer == "HTR_UNCHECKED":
                self.assertEqual(r["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", vid)
            elif slayer == "HTR_VERIFIED":
                self.assertEqual(r["verification_status"], "DIVERIFIKASI_PENELITI", vid)
                verified_ids.add(vid)
            elif slayer == "TRANSKRIPSI_PENELITI_DOCX":
                self.assertEqual(r["verification_status"], "TRANSKRIPSI_MANUAL_PENELITI", vid)
            elif slayer == "GT_PAGEXML_NA":
                self.assertEqual(r["verification_status"], "GT_PAGEXML_NA", vid)
            else:
                self.assertEqual(r["verification_status"], "KORPUS_CETAK", vid)
            fp = ROOT / r["file_path"]
            self.assertTrue(fp.exists(), f"{vid}: missing {fp}")
            lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
            ls, le = int(r["line_start"]), int(r["line_end"])
            seg_raw = lines[ls - 1 : le]
            if slayer in ("HTR_UNCHECKED", "HTR_VERIFIED"):
                seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in seg_raw]
            seg = _norm("".join(seg_raw))
            for frag in r["verbatim_quote"].split(" ... "):
                self.assertIn(_norm(frag), seg, f"{vid}: quote mismatch at {r['file_path']}:{ls}-{le}")
        self.assertEqual(seen_cats, allowed_cats)
        self.assertGreaterEqual(len(verified_ids), 22)
        self.assertTrue({"RVJ-01", "RVJ-19", "RVJ-20", "RVJ-21", "RVJ-22", "RVJ-23", "RVJ-24"}.issubset(verified_ids))

        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertIn("raad_justitie", data)
        rvj = data["raad_justitie"]
        self.assertEqual(len(rvj["categories"]), 5)
        self.assertEqual(len(rvj["verdicts"]), len(rows))
        self.assertEqual(data["summary"]["total_raad_verdicts"], len(rows))

    def test_voc_misconduct_verbatim_and_json_parity(self):
        self.assertTrue(MISCONDUCT_CSV.exists(), f"Missing {MISCONDUCT_CSV}")
        with open(MISCONDUCT_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 23)
        allowed_cats = {
            "KOLUSI_DAN_SELEKSI_BUDAK",
            "PEMERASAN_DAN_EKSPLOITASI",
            "MORSHANDEL_DAN_KORUPSI_KAS",
            "MANIPULASI_TAKARAN_DAN_KADAR",
            "PELAMPAUAN_WEWENANG_HUKUM_POLITIK",
        }
        seen_cats = set()
        file_cache = {}
        for r in rows:
            mcid = r["misconduct_id"]
            self.assertIn(r["category"], allowed_cats, mcid)
            seen_cats.add(r["category"])
            slayer = r["source_layer"]
            if slayer == "HTR_UNCHECKED":
                self.assertEqual(r["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", mcid)
            elif slayer == "HTR_VERIFIED":
                self.assertEqual(r["verification_status"], "DIVERIFIKASI_PENELITI", mcid)
            elif slayer == "GT_PAGEXML_NA":
                self.assertEqual(r["verification_status"], "GT_PAGEXML_NA", mcid)
            else:
                self.assertEqual(r["verification_status"], "KORPUS_CETAK", mcid)
            fp = ROOT / r["file_path"]
            self.assertTrue(fp.exists(), f"{mcid}: missing {fp}")
            lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
            ls, le = int(r["line_start"]), int(r["line_end"])
            seg_raw = lines[ls - 1 : le]
            if slayer in ("HTR_UNCHECKED", "HTR_VERIFIED", "GT_PAGEXML_NA"):
                seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in seg_raw]
            seg = _norm("".join(seg_raw))
            for frag in r["verbatim_quote"].split(" ... "):
                self.assertIn(_norm(frag), seg, f"{mcid}: quote mismatch at {r['file_path']}:{ls}-{le}")
        self.assertEqual(seen_cats, allowed_cats)

        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertIn("voc_misconduct", data)
        vmc = data["voc_misconduct"]
        self.assertEqual(len(vmc["categories"]), 5)
        self.assertEqual(len(vmc["cases"]), len(rows))
        self.assertEqual(data["summary"]["total_voc_misconduct"], len(rows))

    def test_payroll_ledgers_verbatim_epistemic_and_json_parity(self):
        self.assertTrue(PAYROLL_CSV.exists(), f"Missing {PAYROLL_CSV}")
        with open(PAYROLL_CSV, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 23)
        allowed_periods = {
            "SALIDO_FASE_1_1680_1687",
            "SALIDO_FASE_2_1688_1735",
            "SALIDO_LIKUIDASI_1736_1738",
            "PADANG_BENCHMARK_1791_1792",
        }
        allowed_layers = {
            "MAANDGELD_SOLDIJ",
            "KOSTPENNINGEN_RANDSOEN",
            "PROVISIE_NATURA",
            "MIJNS_CONSUMPTIE_AUDIT",
            "ONKOSTEN_HUIJSHUUR_ESSAI",
        }
        seen_periods = set()
        seen_layers = set()
        file_cache = {}
        for r in rows:
            pid = r["ledger_id"]
            self.assertIn(r["period_group"], allowed_periods, pid)
            self.assertIn(r["account_layer"], allowed_layers, pid)
            seen_periods.add(r["period_group"])
            seen_layers.add(r["account_layer"])
            self.assertEqual(r["source_layer"], "HTR_UNCHECKED", pid)
            self.assertEqual(r["verification_status"], "HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI", pid)
            analytical = " ".join([
                r["date_label"],
                r["site_scope"],
                r["ranks_or_actors"],
                r["recorded_amount_raw"],
                r["accounting_mechanism"],
                r["critical_accounting_note"],
            ])
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(analytical), f"{pid}: overclaim in {analytical}")
            fp = ROOT / r["file_path"]
            self.assertTrue(fp.exists(), f"{pid}: missing {fp}")
            lines = file_cache.setdefault(fp, fp.read_text(encoding="utf-8").splitlines())
            ls, le = int(r["line_start"]), int(r["line_end"])
            seg_raw = [re.sub(r"^L\d+\t", "", ln) for ln in lines[ls - 1 : le]]
            seg = _norm("".join(seg_raw))
            for frag in r["verbatim_quote"].split(" ... "):
                self.assertIn(_norm(frag), seg, f"{pid}: quote mismatch at {r['file_path']}:{ls}-{le}")
        self.assertEqual(seen_periods, allowed_periods)
        self.assertEqual(seen_layers, allowed_layers)

        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        self.assertIn("payroll_ledgers", data)
        pay = data["payroll_ledgers"]
        self.assertEqual(len(pay["period_groups"]), 4)
        self.assertEqual(len(pay["account_layers"]), 5)
        self.assertEqual(len(pay["rows"]), len(rows))
        self.assertEqual(data["summary"]["total_payroll_ledgers"], len(rows))

    def test_accounting_e1_to_e6_corpus_and_json_parity(self):
        data = json.loads(VIZ_JSON.read_text(encoding="utf-8"))
        # E1: mine_economics >= 20
        self.assertGreaterEqual(len(data["mine_economics"]), 20)
        self.assertEqual(data["summary"]["total_mine_economics"], len(data["mine_economics"]))

        # E2: 20 visum acts verbatim matched
        vis_csv = ROOT / "data/research/enclosure_salido/salido_visum_afschrijving_1736_1737.csv"
        self.assertTrue(vis_csv.exists())
        with open(vis_csv, newline="", encoding="utf-8") as fh:
            vis_rows = list(csv.DictReader(fh))
        self.assertEqual(len(vis_rows), 20)
        self.assertEqual(len(data["visum_afschrijving"]), 20)
        self.assertEqual(data["summary"]["total_visum_afschrijving"], 20)
        salida_lines = (ROOT / "docs/transkripsi-1682-1738/md/salida-1738.md").read_text(encoding="utf-8").splitlines()
        for r in vis_rows:
            ls, le = int(r["line_start"]), int(r["line_end"])
            seg = _norm("".join(salida_lines[ls - 1 : le]))
            self.assertIn(_norm(r["verbatim_excerpt"]), seg, f"{r['visum_id']}: excerpt mismatch")
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(json.dumps(r, ensure_ascii=False)), r["visum_id"])

        # E3: local_elite_debts >= 8
        self.assertGreaterEqual(len(data["local_elite_debts"]), 8)
        self.assertEqual(data["summary"]["total_local_elite_debts"], len(data["local_elite_debts"]))
        for d in data["local_elite_debts"]:
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(json.dumps(d, ensure_ascii=False)), d.get("debt_id"))

        # E4: assets_consumptie >= 10
        self.assertGreaterEqual(len(data["assets_consumptie"]), 10)
        self.assertEqual(data["summary"]["total_assets_consumptie"], len(data["assets_consumptie"]))
        for a in data["assets_consumptie"]:
            self.assertIsNone(BANNED_OVERCLAIM_RE.search(json.dumps(a, ensure_ascii=False)), a.get("asset_id"))

        # E5: assay_currency_standards
        std = data["assay_currency_standards"]
        self.assertGreaterEqual(len(std["monetary_conversions"]), 6)
        self.assertGreaterEqual(len(std["assay_weights_standards"]), 5)
        self.assertIsNone(BANNED_OVERCLAIM_RE.search(json.dumps(std, ensure_ascii=False)))

        # E6: NA 1369 updated to TERSEDIA_LOKAL; outside batch drops from 6 to 5; Tier 2 doc exists
        inv_1369 = next(x for x in data["inventory_matrix"] if x["inventory"] == "1369")
        self.assertEqual(inv_1369["local_status"], "TERSEDIA_LOKAL")
        self.assertEqual(data["summary"]["inventories_outside_batch"], 5)
        self.assertTrue((ROOT / "docs/lembar-verifikasi-citra-tier2-buku-gaji-enclosure.md").exists())

        # UI HTML/JS checks: no banned overclaim words & Akuntansi/Bifurkasi tabs present
        app_js = (ROOT / "tools/enclosure_salido/web/app.js").read_text(encoding="utf-8")
        idx_html = (ROOT / "tools/enclosure_salido/web/index.html").read_text(encoding="utf-8")
        self.assertIn('data-tab="akuntansi"', idx_html)
        self.assertIn("Akuntansi &amp; Soldijboek", idx_html)
        self.assertIn('id="panel-dewan"', idx_html)
        self.assertIn('id="chartAlluvial"', idx_html)
        self.assertIn('id="chartTimeline"', idx_html)
        self.assertIn('id="chartWages"', idx_html)
        self.assertIn('id="panel-bifurkasi"', idx_html)
        v5c_js = (ROOT / "tools/enclosure_salido/web/js/enclave_v5c.js").read_text(encoding="utf-8")
        self.assertIn("Bifurkasi dari Bawah", v5c_js)
        self.assertIn("Dewan Tambang & Cingkuk", v5c_js)
        self.assertIsNone(BANNED_OVERCLAIM_RE.search(v5c_js))
        self.assertIn('id="panel-akuntansi"', idx_html)
        for marker in ("sankeyEnslavedSvg", "m5bWaterfallUnitDotSvg", "m5bCounterTornadoSvg", "Radja Sillibo", "Binnewijsend", "SUB-1681-PETISI", "SUB-1691-KLEY", "SUB-1728-1782-EMANSIPASI"):
            self.assertIn(marker, app_js)
        self.assertIsNone(BANNED_OVERCLAIM_RE.search(app_js))

        # Model 5B Counter-Accounting & Afschrijving contract
        m5b_path = ROOT / "tools/enclosure_salido/web/data/model5b_counter_accounting.json"
        self.assertTrue(m5b_path.exists(), f"Missing {m5b_path}")
        m5b_raw = m5b_path.read_text(encoding="utf-8")
        self.assertIsNone(BANNED_OVERCLAIM_RE.search(m5b_raw))
        m5b = json.loads(m5b_raw)
        self.assertEqual(m5b["unit_dot_strip"]["named_or_recorded_subjects"], 24)
        self.assertEqual(m5b["unit_dot_strip"]["archival_silence_unvisumed_deaths"], 13)
        self.assertEqual(m5b["unit_dot_strip"]["total_dots"], 37)
        self.assertGreaterEqual(len(m5b["waterfall_episodes"]), 7)
        self.assertGreaterEqual(len(m5b["counter_accounting_tornado"]["episodes"]), 8)
        self.assertGreater(
            m5b["counter_accounting_tornado"]["epistemic_sensitivity_bootstrap"]["verified_and_printed_only"]["observed_asymmetry_ratio"],
            1.5,
        )


if __name__ == "__main__":
    unittest.main()
