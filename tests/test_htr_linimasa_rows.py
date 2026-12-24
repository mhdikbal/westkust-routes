"""17 baris linimasa dari surat Melayu HTR (8366 tahun 1695, 8368 tahun 1702, 8491 tahun 1686).

Aturan yang dikunci:
- setiap baris bertanda [HTR_UNCHECKED] dan bertag 'htr' (teks mesin, belum diperiksa peneliti);
- locator = berkas ekstrak di data/research/htr_extracts; setiap potongan kutipan (dipisah ' ... ')
  harus ada di ekstrak halaman yang disebut (huruf/angka saja, tanpa tanda baca);
- seeder backend mengizinkan source_document baru;
- tidak ada baris yang menautkan Sirij/Siri Narra Sillida dengan 'Sermarra'/Baros, dan tidak ada
  perubahan pada seed ranji (hanya linimasa);
- kolom linimasa tidak berubah.

python3 -B -m unittest tests.test_htr_linimasa_rows -v"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINIMASA = ROOT / "data/research/linimasa_events.csv"
BATCHES = sorted((ROOT / "data/research").glob("linimasa_htr_batch_*.csv"))
EXTRACTS = ROOT / "data/research/htr_extracts"
SEEDER = ROOT / "backend/seed_linimasa_events.py"
SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"


def _read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _norm(s):
    return re.sub(r"[\W_]+", "", s.lower().replace("&amp;", ""))


def _pages(spec):
    out = []
    for part in spec.split(";"):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += [f"{n:04d}" for n in range(int(a), int(b) + 1)]
        else:
            out.append(part)
    return out


class HtrLinimasa(unittest.TestCase):
    @staticmethod
    def key(r):
        return (r["source_document"], r["source_page"], r["year"], r["title"])

    @classmethod
    def setUpClass(cls):
        cls.batch = [r for b in BATCHES for r in _read(b)]
        cls.lin = _read(LINIMASA)

    def test_batch_rows_per_inventory(self):
        self.assertEqual(len(BATCHES), 20)
        self.assertEqual(len(self.batch), 120)
        inv = {}
        for r in self.batch:
            inv[r["source_document"]] = inv.get(r["source_document"], 0) + 1
        self.assertEqual(inv, {"7612": 1, "8064": 1, "8366": 6, "8368": 8, "8463": 2, "8490": 1, "8491": 10, "8488": 4, "8492": 8, "8493": 1, "8497": 3, "8498": 6, "7619": 1, "8495": 4, "8496": 1, "8499": 8, "8506": 1, "8507": 1, "8509": 3, "8511": 1, "8515": 3, "8530": 1, "8533": 1, "8534": 1, "8535": 2, "8536": 1, "8537": 1, "8500": 1, "8514": 1, "8520": 1, "8521": 1, "8527": 1, "8539": 2, "8542": 1, "8543": 1, "8545": 1, "8547": 1, "8548": 2, "8552": 1, "8553": 1, "8557": 1, "8569": 1, "8577": 1, "8580": 1, "8589": 1, "8501": 5, "8502": 2, "8504": 3, "8503": 3, "8505": 2, "8494": 4})

    def test_batch_columns_equal_linimasa_columns(self):
        with open(LINIMASA, encoding="utf-8", newline="") as f:
            a = next(csv.reader(f))
        for bp in BATCHES:
            with open(bp, encoding="utf-8", newline="") as f:
                self.assertEqual(a, next(csv.reader(f)), bp.name)

    def test_all_batch_rows_are_in_linimasa(self):
        have = {self.key(r) for r in self.lin}
        for r in self.batch:
            self.assertIn(self.key(r), have, r["title"][:60])
        self.assertEqual(len(self.lin), 361)

    def test_rows_flag_unchecked_htr(self):
        for r in self.batch:
            self.assertTrue(r["notes"].startswith("[HTR_UNCHECKED]"), r["title"][:60])
            self.assertIn("htr", r["tags"].split("|"))
            self.assertIn("BELUM_DIPERIKSA_PENELITI", r["notes"])

    def test_quote_fragments_exist_in_extract_pages(self):
        for r in self.batch:
            pages = _pages(r["source_page"])
            text = ""
            for p in pages:
                f = EXTRACTS / f"NL-HaNA_1.04.02_{r['source_document']}_{p}.txt"
                self.assertTrue(f.exists(), f"ekstrak hilang: {f.name}")
                body = "\n".join(re.sub(r"^L\d+\t", "", ln) for ln in f.read_text(encoding="utf-8").splitlines() if not ln.startswith("#"))
                text += _norm(body)
            for frag in r["text_asli"].split(" ... "):
                frag = re.sub(r"\s*\[[^\]]*\]\s*$", "", frag)  # penanda locator di ujung potongan
                self.assertRegex(r["text_asli"], r"\[\d{4}_\d{4} L\d+-L\d+\]")
                n = _norm(frag)
                if len(n) < 12:
                    continue
                self.assertIn(n, text, f"{r['source_document']}_{r['source_page']}: {frag[:70]}")

    def test_extract_files_marked_unchecked(self):
        files = list(EXTRACTS.glob("NL-HaNA_1.04.02_*.txt"))
        self.assertGreaterEqual(len(files), 46)
        for f in files:
            self.assertIn("HTR_UNCHECKED", f.read_text(encoding="utf-8")[:300], f.name)

    def test_seeder_allows_new_source_documents(self):
        src = SEEDER.read_text(encoding="utf-8")
        allowed = set(re.findall(r'"([^"]+)"', re.search(r"ALLOWED_SOURCE_DOCUMENTS = \{([^}]*)\}", src).group(1)))
        for doc in {r["source_document"] for r in self.lin}:
            self.assertIn(doc, allowed, f"seeder menolak source_document {doc}")

    def test_fort_names_are_known_or_empty(self):
        known = {r["fort_name"] for r in self.lin if r not in self.batch}
        for r in self.batch:
            self.assertTrue(r["fort_name"] == "" or r["fort_name"] in known, r["fort_name"])

    def test_event_type_era_and_dominion_values_allowed(self):
        src = SEEDER.read_text(encoding="utf-8")
        types = set(re.findall(r'"([^"]+)"', re.search(r"ALLOWED_EVENT_TYPES = \{([^}]*)\}", src).group(1)))
        dom = set(re.findall(r'"([^"]+)"', re.search(r"ALLOWED_DOMINION_STATUS = \{([^}]*)\}", src, re.S).group(1)))
        for r in self.batch:
            self.assertIn(r["event_type"], types)
            self.assertIn(r["dominion_status"], dom | {""})

    def test_researcher_glosses_are_labelled_not_asserted_as_identity(self):
        by = {(r["source_document"], r["source_page"]): r for r in self.batch}
        r = by[("8491", "0268")]
        self.assertIn("hipotesis peneliti", r["notes"])
        self.assertIn("belum diputuskan", r["notes"])
        r = by[("8491", "0266")]
        self.assertIn("Nan Sati", r["notes"])
        self.assertIn("hipotesis peneliti", r["notes"])

    def test_sermarra_not_linked_to_siry_nara_and_hijri_not_converted(self):
        r = next(x for x in self.batch if x["source_page"] == "0124-0125")
        self.assertIn("tidak ditautkan ke Siry Nara", r["notes"])
        self.assertIn("1107 H", r["event_date_raw"])
        self.assertIn("Valentijn", r["notes"])

    def test_oom_not_turned_into_kin_edge(self):
        r = next(x for x in self.batch if x["source_document"] == "8368" and x["source_page"] == "0376")
        self.assertIn("jangan dijadikan kin edge", r["notes"])

    def test_8488_1682_rows(self):
        rows = {r["source_page"]: r for r in self.batch if r["source_document"] == "8488"}
        self.assertEqual(set(rows), {"0090;0116", "0411", "0428", "0505-0507"})
        for r in rows.values():
            self.assertEqual(r["year"], "1682")
        h = rows["0090;0116"]
        self.assertIn("1093 H", h["event_date_raw"])
        self.assertIn("melengkapi CD3 301", h["notes"])
        self.assertIn("selisih satu hari", h["notes"])
        c = rows["0411"]
        self.assertIn("melengkapi CD3 309", c["notes"])
        self.assertIn("radia Seliman", c["text_asli"])
        sirae = rows["0428"]
        self.assertIn("siere narri", sirae["text_asli"])
        self.assertIn("DAFTAR ISI", sirae["notes"])
        pr = rows["0505-0507"]
        self.assertIn("soungij trab", pr["text_asli"])
        self.assertIn("Sungai Tarab", pr["notes"])
        self.assertIn("sulthan maas", pr["text_asli"].lower())
        self.assertIn("tidak disamakan", pr["notes"])

    def test_8492_1687_rows(self):
        rows = {r["source_page"]: r for r in self.batch if r["source_document"] == "8492"}
        self.assertTrue({"0176", "0177", "0216-0217;0288", "0123", "0357"} <= set(rows))
        self.assertEqual(rows["0216-0217;0288"]["year"], "1686")
        for k in ("0176", "0177", "0123", "0357"):
            self.assertEqual(rows[k]["year"], "1687")
        s = rows["0176"]
        self.assertIn("pagger roedjong", s["text_asli"])
        self.assertIn("Pagaruyung", s["notes"])
        p = rows["0177"]
        self.assertIn("kitzil", p["text_asli"].lower())
        self.assertIn("Kecil", p["notes"])
        k = rows["0216-0217;0288"]
        self.assertIn("onsen commandeur en panglima", k["text_asli"])
        self.assertIn("identitas pengirim tidak dinyatakan", k["notes"])
        t = rows["0123"]
        self.assertIn("melengkapi CD3 436", t["notes"])
        self.assertIn("1098", t["notes"])
        self.assertIn("nangsattij", t["text_asli"])
        n = rows["0357"]
        self.assertIn("unsur gelar", n["notes"])
        self.assertIn("nangsattij", n["text_asli"])

    def test_8497_8498_1704_1705_rows(self):
        rows = {(r["source_document"], r["source_page"]): r for r in self.batch if r["source_document"] in ("8497", "8498")}
        self.assertTrue({("8497", "0054"), ("8497", "0056"), ("8498", "0157"), ("8498", "0071"), ("8498", "0079"), ("8498", "0085")} <= set(rows))
        for k in (("8497", "0054"), ("8497", "0056")):
            self.assertEqual(rows[k]["year"], "1704")
        for k in (("8498", "0157"), ("8498", "0071"), ("8498", "0079"), ("8498", "0085")):
            self.assertEqual(rows[k]["year"], "1705")
        r = rows[("8497", "0054")]
        self.assertIn("sapoeloh bandaer", r["text_asli"])
        r = rows[("8497", "0056")]
        self.assertIn("1709", r["notes"])  # tahun header mesin, dikoreksi dari konteks inventaris
        r = rows[("8498", "0157")]
        self.assertIn("pagar oedjong", r["text_asli"])
        self.assertIn("tidak disamakan", r["notes"])
        self.assertIn("Muhammad Syah", r["notes"])
        r = rows[("8498", "0071")]
        self.assertIn("bendahara moeda", r["text_asli"].lower())
        r = rows[("8498", "0079")]
        self.assertIn("radzja kitsjil", r["text_asli"])
        self.assertEqual(r["event_type"], "suksesi")
        r = rows[("8498", "0085")]
        self.assertIn("afgegaanen panglima", r["text_asli"])
        self.assertIn("BELUM diputuskan", r["notes"])

    def test_carbouw_and_parampoan_rows(self):
        tg = lambda t: [r for r in self.batch if t in r["tags"].split("|")]
        carb, para = tg("radja-carbouw"), tg("radja-parampoan")
        self.assertEqual(len(carb), 5)
        self.assertEqual(len(para), 14)
        for r in carb + para:
            self.assertIn("tidak ditautkan", r["notes"])
        by = {r["source_page"]: r for r in carb}
        self.assertIn("5. coijangs aen radja carbouw hooft vande pijnangh", by["0281"]["text_asli"])
        self.assertIn("kepala kerbau", by["0357"]["notes"])
        self.assertIn("Cousijn van radja Carbo", by["0357"]["text_asli"])
        self.assertIn("Patuanan", by["0230"]["notes"])  # dipertuan (peneliti), bukan tambang
        self.assertIn("eksonim", by["0088;0089"]["notes"])
        pb = {r["source_page"]: r for r in para}
        self.assertIn("syn vrouw radja parampoan", pb["0077;0078;0079;0081"]["text_asli"])
        self.assertIn("moeder en dogter", pb["0118"]["text_asli"] + pb["0118"]["notes"])
        self.assertIn("gelar", pb["0256;0257"]["notes"])
        self.assertNotIn("Pauh", pb["0077;0078;0079;0081"]["fort_name"])
        for r in para:
            self.assertIn("salah baca HTR", r["notes"])
        w = pb["0006;0324"]
        self.assertEqual(w["year"], "1711")
        self.assertIn("wed: van den", w["text_asli"])
        self.assertIn("radja alam", w["text_asli"].lower())
        self.assertIn("hipotesis", w["notes"].lower())

    def test_parampoan_1710_1717_pauh_and_lineage(self):
        rows = {(r["source_document"], r["source_page"]): r for r in self.batch if r["source_document"] in ("8501", "8502", "8504", "8505")}
        a = rows[("8501", "0211;0212")]
        self.assertIn("datou tommagon", a["text_asli"])
        self.assertIn("radja Sittia indra", a["text_asli"])
        self.assertEqual(a["fort_name"], "Pauh")
        self.assertIn("radja poeti", a["text_asli"])
        b = rows[("8501", "0263;0265")]
        self.assertIn("vader van radja parampoean", b["text_asli"])
        self.assertEqual(b["fort_name"], "Pauh")
        c = rows[("8502", "0191")]
        self.assertIn("radja passisir barat", c["text_asli"])
        self.assertIn("panglima ticon", c["text_asli"])
        self.assertIn("hipotesis", c["notes"].lower())
        self.assertIn("radja parampouan van minangcabou", rows[("8504", "0328")]["text_asli"])
        self.assertIn("parampoewan dogter", rows[("8505", "0179")]["text_asli"])
        self.assertEqual(rows[("8505", "0179")]["year"], "1717")

    def test_8494_8495_1690_1691_rows(self):
        g = [r for r in self.batch if r["source_document"] == "8494"][0]
        self.assertEqual(g["year"], "1690")
        self.assertIn("panglima Radja kachil", g["text_asli"])
        self.assertIn("Kecil", g["notes"])
        h = [r for r in self.batch if r["source_document"] == "8495" and r["source_page"] == "0243"][0]
        self.assertEqual(h["year"], "1691")
        self.assertIn("peper thuijnen", h["text_asli"])

    def test_8499_wali_passisir_and_achmetchia(self):
        rows = {r["source_page"]: r for r in self.batch if r["source_document"] == "8499" and "wali-passisir" in r["tags"].split("|")}
        self.assertEqual(set(rows), {"0086;0087", "0254", "0272", "0283", "0296", "0302;0303;0304", "0259"})
        self.assertEqual(rows["0086;0087"]["year"], "1706")
        self.assertIn("overleden", rows["0086;0087"]["text_asli"])
        self.assertIn("datou bandara", rows["0086;0087"]["text_asli"].lower() + rows["0086;0087"]["notes"].lower())
        self.assertIn("soons van den overleden ouden sulthan muhametchia", rows["0283"]["text_asli"])
        self.assertIn("toegekroont", rows["0296"]["text_asli"])
        self.assertIn("radja makota", rows["0302;0303;0304"]["text_asli"].lower())
        self.assertIn("BUKAN", rows["0259"]["notes"])      # Magat Achmetchia Baros bukan Radja Achmetchia Indrapura
        self.assertEqual(rows["0259"]["fort_name"], "Barus")
        for r in rows.values():
            self.assertIn("tidak ditautkan", r["notes"])

    def test_parampoan_1718_1738_after_pauh(self):
        rows = {(r["source_document"], r["source_page"]): r for r in self.batch if "parampoan-1718-1738" in r["tags"].split("|")}
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[("8507", "0158")]["year"], "1718")
        self.assertIn("dogter van den ouden", rows[("8507", "0158")]["text_asli"])
        self.assertEqual(rows[("8515", "0379")]["year"], "1726")
        self.assertIn("datoh bandara", rows[("8515", "0379")]["text_asli"])
        self.assertIn("Datuk Bandaro", rows[("8515", "0379")]["notes"])      # glosa peneliti 13 Des 2026, hipotesis
        self.assertIn("overlijden van radja Parampouang", rows[("8530", "0595")]["text_asli"])
        self.assertIn("radja Passistir", rows[("8535", "0323")]["text_asli"])
        for r in rows.values():
            self.assertIn("tidak ditautkan", r["notes"])
            self.assertTrue(r["text_asli"].count("[8") >= 1)

    def test_8495_1691_row(self):
        r = [x for x in self.batch if x["source_document"] == "8495" and x["source_page"] == "0242"][0]
        self.assertEqual(r["year"], "1691")
        self.assertIn("radja aijerhadje", r["text_asli"].lower())

    def test_seed_only_parampoan_holders_carry_htr_unchecked(self):
        # keputusan peneliti 12 Des 2026: bahan berpenanda HTR_UNCHECKED di seed mengikuti daftar skrip resmi (Parampoan, Nangsatti, PaksiSelatan2026)
        import json
        seed = json.loads(SEED.read_text(encoding="utf-8"))
        marked = [h["holder_id"] for h in seed["holders"] if "HTR_UNCHECKED" in json.dumps(h, ensure_ascii=False)]
        self.assertEqual(len(marked), 58)
        for h in seed["holders"]:
            if h["holder_id"] in marked:
                self.assertTrue("[parampoan_1692_1717]" in h["note"] or "[seed_8499_nangsatti]" in h["note"] or "[nangsatti_audit_waves]" in h["note"] or "[PaksiSelatan2026]" in h["note"])
        rest = {k: v for k, v in seed.items() if k not in ("holders",)}
        self.assertNotIn("HTR_UNCHECKED", json.dumps(rest, ensure_ascii=False))

    def test_pagaruyung_tapan_batch_1663_1736(self):
        by = {(r["source_document"], r["source_page"]): r for r in self.batch}
        self.assertIn(("7612", "0404-0405"), by)
        self.assertIn(("8589", "0103"), by)
        self.assertIn(("8064", "0178"), by)
        self.assertIn(("8491", "0295;0298-0299"), by)
        self.assertIn(("8491", "0323-0324"), by)
        self.assertIn(("8492", "0194-0195"), by)
        self.assertIn(("8495", "0262"), by)
        self.assertIn(("8368", "0445-0446;0448-0449"), by)
        self.assertIn(("8497", "0148;0150"), by)
        self.assertIn(("8504", "0165-0167;0285;0331-0332"), by)
        self.assertIn(("8463", "0019;0022;0031"), by)
        self.assertIn("quantam", by[("8064", "0178")]["text_asli"].lower())
        self.assertIn("een gelijck gesag", by[("8368", "0445-0446;0448-0449")]["text_asli"].lower())
        vogel_1682 = [r for r in self.lin if r["source_document"] == "buku-vogel-1690" and r["year"] == "1682"]
        self.assertEqual(len(vogel_1682), 1)
        self.assertEqual(vogel_1682[0]["fort_name"], "Pulau Cingkuak")

    def test_nangsatti_1724_1729_1740_corrections(self):
        for fn in ("NL-HaNA_1.04.02_8514_0107.txt", "NL-HaNA_1.04.02_8521_0081.txt", "NL-HaNA_1.04.02_8521_0154.txt"):
            p = EXTRACTS / fn
            self.assertTrue(p.exists(), f"ekstrak hilang: {fn}")
            self.assertIn("HTR_UNCHECKED", p.read_text(encoding="utf-8")[:300], fn)

        by = {(r["source_document"], r["source_page"]): r for r in self.batch}
        r8514 = by[("8514", "0100;0101;0102;0107")]
        self.assertIn("27 September 1724", r8514["event_date_raw"])
        self.assertIn("25 Desember 1724", r8514["event_date_raw"])
        self.assertNotIn("174x", r8514["event_date_raw"])
        self.assertIn("27:' September A=o 1724", r8514["text_asli"])
        self.assertIn("8514_0107", r8514["notes"])
        self.assertIn("pongoulou-kouwel", r8514["notes"])

        r8520 = by[("8520", "0119;0158")]
        self.assertIn("10 Januari 1729", r8520["notes"])
        self.assertIn("8521_0081;0082", r8520["notes"])
        self.assertNotIn("Maret 1729 (8521_0082)", r8520["notes"])

        r8521 = by[("8521", "0081;0082")]
        self.assertIn("9-10 Januari 1729", r8521["event_date_raw"])
        self.assertIn("dog alsoo den hooft pougelen deser negorije", r8521["text_asli"])
        self.assertIn("qualificatie", r8521["text_asli"])
        for tok in ("8521_0081", "8521_0154", "ponghoulou Cawel", "Penghulu Kawal", "tidak dinyatakan"):
            self.assertIn(tok, r8521["notes"])

        r8539 = by[("8539", "0268")]
        self.assertIn("den Eerstgem", r8539["notes"])
        self.assertIn("Malim Soetan", r8539["notes"])

    def test_kroonenburg_salido_1721_1742_batch(self):
        by = {(r["source_document"], r["source_page"]): r for r in self.batch}
        for key in (
            ("8511", "0114"),
            ("8463", "0009;0012"),
            ("8536", "0039;0040;0041;0042"),
            ("8539", "0116;0123"),
            ("8542", "0568;0758"),
        ):
            self.assertIn(key, by)
        gm10 = [r for r in self.lin if r["source_document"] == "GM10" and r["year"] == "1741"]
        self.assertEqual(len(gm10), 1)
        self.assertIn("Cronenburg", gm10[0]["text_asli"])
        self.assertEqual(gm10[0]["fort_name"], "Padang")


if __name__ == "__main__":
    unittest.main()
