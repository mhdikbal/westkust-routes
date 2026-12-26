"""Pemodelan Batipuah (4/14 regent), 5 Kepala Nagari Agam (26 Apr 1714), & Wilayah Penyangga (1686-1757).

Prinsip:
- Gelar != nama personal; pemegang lintas waktu/tempat tidak pernah disatukan (identity_status = UNRESOLVED).
- Ejaan mesin HTR (orankana nang gadang, datou giddang, Radja Akkat, Sanjule/paniale, dijanila/Dijomba) dipertahankan verbatim
  apa adanya dengan penanda [HTR_UNCHECKED] dan CANDIDATE_READING.
- Idempoten: python3 -B tools/adat_tree/add_batipuah_penyangga_1686_1759.py
"""
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
LINIMASA = ROOT / "data/research/linimasa_events.csv"
MARK = "[batipuah_penyangga_1686_1759]"

HTR_8491_0288 = "data/research/htr_extracts/NL-HaNA_1.04.02_8491_0288.txt"
HTR_8491_0290 = "data/research/htr_extracts/NL-HaNA_1.04.02_8491_0290.txt"
HTR_1557_1225 = "data/research/htr_extracts/NL-HaNA_1.04.02_1557_1225.txt"
HTR_8366_0090 = "data/research/htr_extracts/NL-HaNA_1.04.02_8366_0090.txt"
HTR_8502_0218 = "data/research/htr_extracts/NL-HaNA_1.04.02_8502_0218.txt"
HTR_8502_0278 = "data/research/htr_extracts/NL-HaNA_1.04.02_8502_0278.txt"
HTR_8503_0339 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0339.txt"
HTR_8503_0357 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0357.txt"
HTR_8504_0106 = "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0106.txt"
HTR_8377_0153 = "data/research/htr_extracts/NL-HaNA_1.04.02_8377_0153.txt"
HTR_8377_0154 = "data/research/htr_extracts/NL-HaNA_1.04.02_8377_0154.txt"
HTR_8553_0209 = "data/research/htr_extracts/NL-HaNA_1.04.02_8553_0209.txt"
HTR_8553_0451 = "data/research/htr_extracts/NL-HaNA_1.04.02_8553_0451.txt"


def ev(f, a, b, vol, q):
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(hid, kind, form, place, period, title, evidence, note):
    return {
        "holder_id": hid,
        "holder_kind": kind,
        "identity_status": "UNRESOLVED",
        "period": period,
        "place_hint": place,
        "source_form": form,
        "title_line_id": title,
        "polity": "MINANGKABAU",
        "evidence": evidence,
        "note": f"{MARK} {note}",
    }


HOLDERS = [
    H("H:DATOU_BANDARA_PANJANG_BATIPO_1686", "NAMED_UNBOUND", "datou bandara Panjang gouverneur van d' negorij Batipo (1686)", "Batipo", "1686", None,
      [ev(HTR_8491_0288, 24, 26, "NA8491", "Aan datou bandara Panjang gouverneur van d’ negorij Batipo.")],
      "[HTR_UNCHECKED] Alamat surat Commandeur Jacobus Couper (10 Okt 1686). Dipisahkan dari Bandhara Panjang 1676 dan 1711 agar tidak menyatukan tahun."),
    H("H:ORANGKAIJA_NANG_GADANG_BATIPO_1686", "NAMED_UNBOUND", "oran kana nang gadang (Batipo, 1686)", "Batipo", "1686", None,
      [ev(HTR_8491_0290, 6, 8, "NA8491", "mitsgaders de poungleus van batipo oran„ kana nang gadang, datou sontanmoeda dat ou satij, en datou giddang")],
      "[HTR_UNCHECKED] Bacaan mesin HTR ('orankana nang gadang', 'datou giddang') perlu cek citra scan NA 8491_0290. Dipisahkan dari 1711 dan dari gelar tradisi Tuan Gadang Batipuah."),
    H("H:DATOU_BANDHARA_NANG_PANJANG_BATIPO_1711", "TITLED_AT_TIME", "datou bandhara nang panjang (Batipo, 1711)", "Batipo", "1711", "TITLE:REGENT",
      [ev(HTR_8502_0218, 6, 7, "NA8502", "aan de vierhooft regenten hot batipoe daton bandhara panjang")],
      "[HTR_UNCHECKED] Salah satu dari 4 kepala regent Batipuah (Mei & Jul 1711, NA 8502_0218 & 0278)."),
    H("H:DATOU_ORANGKAIJA_NANG_GADANG_BATIPO_1711", "TITLED_AT_TIME", "datou orangkaija nang gadang (Batipo, 1711)", "Batipo", "1711", "TITLE:REGENT",
      [ev(HTR_8502_0278, 25, 26, "NA8502", "daton orang kaija nanggadang ende mindere regenten van bativoe")],
      "[HTR_UNCHECKED] Salah satu dari 4 hoofdregenten Batipuah (1711). Dipisahkan dari 1686 dan dari istilah tradisi Tuan Gadang (0 hit di korpus VOC)."),
    H("H:DATOU_ORANGKAIJA_MAHARADJA_BATIPO_1711", "NAMED_UNBOUND", "datou orangcaija maharadja (Batipo, 1711)", "Batipo", "1711", None,
      [ev(HTR_8502_0278, 11, 13, "NA8502", "door datou bandhara nang parjang, daton orangcaija maharadja,")],
      "[HTR_UNCHECKED] Kepala regent Batipuah (Jul 1711, juga muncul pada surat 1713 NA 8504_0145)."),
    H("H:DATOU_RADJA_API_BATIPO_1711", "NAMED_UNBOUND", "datou radja api (Batipo, 1711)", "Batipo", "1711", None,
      [ev(HTR_8502_0278, 12, 13, "NA8502", "dat on radja opi,")],
      "[HTR_UNCHECKED] Kepala regent Batipuah pada surat 2 Jul 1711 (NA 8502_0235 'datou radja api', NA 8502_0278 'dat on radja opi')."),
    H("H:BATIPOE_14_REGENTEN_1712", "COLLECTIVE_SPEAKER", "seeyen regenten boven en seeven regenten beneeden batipoe (1712)", "Batipo", "1712", None,
      [ev(HTR_8503_0339, 6, 7, "NA8503", "door de seeven regenten boven en seeven regenten beneeden de negorije batijooe,")],
      "[HTR_UNCHECKED] Majelis 7 regent atas + 7 regent bawah (14 regent) Batipuah dalam surat ke Padang (25 Nov 1712)."),
    H("H:RADJA_BATIPOE_BROEDER_MACOUTA_1712", "NAMED_UNBOUND", "radja batipoe, broeder van radjamacouta (Toedjou Cottas, 1712)", "Toedjou Cottas", "1712", None,
      [ev(HTR_8503_0357, 27, 28, "NA8503", "quam radja batipoe, broeder van radjamacouta hooft der tondjou Cottas,")],
      "[HTR_UNCHECKED] Saudara (broeder) kepala VII Koto Radja Macouta; dipisahkan dari Datou Bandhara Panjang."),
    H("H:DATOE_BANDHARA_POETIE_COTTA_GADANG_1714", "NAMED_UNBOUND", "datoe bandhara poetie hooft van Cotta Gadang (Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8377_0153, 41, 43, "NA8377", "aan datoe bandhara poetie hooft van Cotta Gadang,")],
      "[HTR_UNCHECKED] Kepala Nagari Koto Gadang (5 Nagari Agam, 26 Apr 1714). Dipisahkan dari Bandaro Putiah Sungai Tarab."),
    H("H:TOUANKALIE_SIANOK_1714", "NAMED_UNBOUND", "Touankalie van Sianok (Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8377_0153, 43, 43, "NA8377", "Touankalie van Sianok,")],
      "[HTR_UNCHECKED] Pemuka Sianok (5 Nagari Agam, 26 Apr 1714). Dipisahkan dari Touan Kali Padang Ganting (1702)."),
    H("H:DATOU_BONGSOE_GOEGOE_1714", "NAMED_UNBOUND", "datou bongsoe van goegoe (Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8377_0153, 43, 44, "NA8377", "datou bongsoe van goegoe,")],
      "[HTR_UNCHECKED] Kepala Guguak (5 Nagari Agam, 26 Apr 1714)."),
    H("H:DATOU_MOEDA_TABIT_SARODJA_1714", "NAMED_UNBOUND", "datou moeda van Tabit Sarodja (Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8377_0153, 44, 45, "NA8377", "datou moeda van Tabit Sarodja")],
      "[HTR_UNCHECKED] Kepala Tabek Sarojo (5 Nagari Agam, 26 Apr 1714)."),
    H("H:SIRI_BANDHARA_COTTA_TOEA_1714", "NAMED_UNBOUND", "siri bandhara van Cotta [Toea] (Agam, 1714)", "Agam", "1714", None,
      [ev(HTR_8377_0153, 46, 47, "NA8377", "siri bandhara van Cotta in't district van Agamn")],
      "[HTR_UNCHECKED] Kepala Koto Tuo (5 Nagari Agam, 26 Apr 1714; nama lengkap 'cotta toea' di 8377_0018). Dipisahkan dari Siri Nara Salido."),
    H("H:SOUTAN_JBRAHIM_LIMA_COTTA_1714", "NAMED_UNBOUND", "soutan Jbrahim hooft der lima Cotta (1714)", "Lima Cotta", "1714", None,
      [ev(HTR_8377_0154, 29, 30, "NA8377", "met soutan Jbrahim hooft der lima Cotta,")],
      "[HTR_UNCHECKED] Kepala V Koto yang diminta beraliansi oleh kelima kepala nagari Agam pada 1714."),
    H("H:RADJA_AKKAT_5_SOEKOE_1757", "NAMED_UNBOUND", "Radja Akkat & 5 Penghulu Suku (Salappan Cottas, 1757)", "Salappan Cottas", "1757", None,
      [ev(HTR_8553_0209, 3, 5, "NA8553", "Radja Akkat, sig aande Generaale hoop afgekomen Berg volkeren off 't leger vanden Vorst van Paggerroeijang"),
       ev(HTR_8553_0451, 9, 12, "NA8553", "dato de paniale, Paducca Maget dato Dijomba dato dintanjong dato Dijomba dato Ditanjong, Dato Sicombang")],
      "[HTR_UNCHECKED] CANDIDATE_READING: 'Radja Akkat' sebagai kemungkinan bacaan untuk Raja Adat; 5 gelar suku (Panyalai, Magek, Jambak, Tanjuang, Sikumbang) di VIII Koto-Pakandangan (header HTR terbaca 1751/1734 dalam bundel 1757)."),
]

LCOLS = "source_document,source_page,book_page,event_date_raw,year,event_type,ruler_actor,title,text_asli,notes,era_slug,fort_name,dominion_status,tags".split(",")
LIN = [
    ("8491", "0288;0290;0292", "", "10 Oktober 1686", "1686", "diplomasi",
     "Datou Bandara Panjang (Batipuah); Orangkaija Nang Gadang; Datou Sontan Moeda; Datou Satij; Datou Giddang; Commandeur Jacobus Couper",
     "Surat Commandeur Couper ke Datou Bandara Panjang (gouverneur Batipuah) dan sumpah penghulu Batipuah di Pariaman",
     "Aan datou bandara Panjang gouverneur van d’ negorij Batipo ... mitsgaders de poungleus van batipo oran„ kana nang gadang, datou sontanmoeda dat ou satij, en datou giddang [NL-HaNA_1.04.02_8491_0288.txt L24-26; _0290.txt L6-8]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; ejaan orankana nang gadang & datou giddang perlu cek citra scan NA.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|batipuah|bandhara-panjang|nang-gadang|1686"),
    ("1557", "1225-1226", "", "4 Desember 1694", "1694", "konflik",
     "Sompoe (Sumpur); Batipoe; Bungo Tanjuang; Pitalah; Saloeboe Agam; Radja Makoeta (VII Koto)",
     "Perang pegunungan Sumpur (memakai granat tangan) vs Batipuah–Bungo Tanjuang–Pitalah & hasutan Saloeboe Agam",
     "doorloge die in 't gebergte, tussen de negorije sompoe aldaar, met die van Batipoe, Bongitanjon, en Bittella is ... dat die van laloe bolagam zijn aangeseth, om hem van sijne te berooven [NL-HaNA_1.04.02_1557_1225.txt L6-8; _1226.txt L6-7]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; juga menyinggung dakwaan bahwa orang Sumpur memakai granat tangan ('hand granaten').",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|batipuah|sumpur|pitalah|saloeboe-agam|1694"),
    ("8366", "0090", "", "27 Oktober 1695", "1695", "administratif",
     "Batipo (4.000 jiwa pedagang); Bonjetonij; Sompo; Limo Kaum (30.000 jiwa, 5 kepala)",
     "Laporan geografi-demografi VOC dari Pariaman melewati VIII–IX Koto ke Batipuah (4.000 jiwa) dan Limo Kaum (30.000 jiwa)",
     "werd gevonden in het gebergte agter Priaman de Salappan, en Sambilang Cosaf, de Eerse plaats boven gekomen zijnde werd genaamd Batipo heeft met zijn onderhorige plaatsen Bonjetonij, en Sompo vier duijsend koppen, en welcke meest uijt kooplieden bestaan. [NL-HaNA_1.04.02_8366_0090.txt L45-50]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; menggambarkan Batipuah sebagai gerbang dagang pertama di atas VIII–IX Koto.",
     "pengusiran-penataan", "Pariaman", "", "htr|batipuah|viii-koto|ix-koto|limo-kaum|sensus|1695"),
    ("8502", "0218;0235;0278", "", "27 Mei & 2 Juli 1711", "1711", "diplomasi",
     "Datou Bandhara Nang Panjang; Datou Orangkaija Maharadja; Datou Radja Api; Datou Orangkaija Nang Gadang; Datou Bandhara Gommok; Datou Smarra",
     "Surat 4 Kepala Regent Batipuah mendamaikan Pitalah–Bungo Tanjuang–Gunuang Rajo–Tanjuang Barulak vs Sumpur–Malalo",
     "van daton bandhara nang, panjang daton orangcaija maharadja, daton radja api, daton orang kaija nanggadang ende mindere regenten van bativoe van sabo bandalas af tot Sompoe malalatoe [NL-HaNA_1.04.02_8502_0278.txt L23-27]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; cakupan teritorial Sabu–Andaleh hingga Sumpur–Malalo dan pemisahan Orangkaija Nang Gadang dari tradisi Tuan Gadang.",
     "pengusiran-penataan", "Padang", "voc_alliance", "htr|batipuah|hoofdregenten|nang-gadang|malalo|1711"),
    ("8503", "0339;0357;0376", "", "25 November 1712", "1712", "diplomasi",
     "7 Regent Bawah + 7 Regent Atas Batipuah (14 Regent); Radja Batipoe (saudara Radja Macouta VII Koto); Radja Majo",
     "Surat 14 Regent Batipuah (7 Bawah + 7 Atas) ke Padang dan kunjungan Radja Batipoe (saudara Radja Macouta VII Koto)",
     "van de seeven regenten beneeden en seeven regenten van boven de negorije batipoe ... quam radja batipoe, broeder van radjamacouta hooft der tondjou Cottas [NL-HaNA_1.04.02_8503_0339.txt L12-13; _0357.txt L27-28]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; struktur 7+7 regent Batipuah sejajar catatan 14 Ninik Batipuah Atas–Baruh serta tautan kerabat ke VII Koto.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|batipuah|14-regent|vii-koto|radja-batipoe|1712"),
    ("8504", "0106-0107;0145-0148;0165", "", "18 Januari – 22 Maret 1713", "1713", "diplomasi",
     "Datou Bandhara Panjang; Datou Orangkaija Maharadja; Orangkaija Baginda Moelano; 9 nagari Batipuah–Singkarak; IX Koto; Loubou Agam",
     "Koalisi surat Batipuah–9 nagari X Koto/Singkarak–IX Koto–Loubou Agam & rincian jumlah suku per nagari",
     "aan datou bandhara Panjang en datou orangcaija, Maharadja tot batipoe ... de Lima souccos tot petala, ampat soeccos tot boenga tonjong ... alsoo die van batipoe als gemagtigde en opsigters sijn van die van 't gebergte [NL-HaNA_1.04.02_8504_0106.txt L20-25; _0165.txt L9-11]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; melengkapi NA 8504_0107 dengan rincian jumlah suku Pitalah–Sabu–Andaleh serta mandat pengawas pegunungan.",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|batipuah|x-koto|suku|agam|1713"),
    ("8377", "0153-0154;0020", "", "26 April 1714", "1714", "diplomasi",
     "Datoe Bandhara Poetie (Koto Gadang); Touankalie (Sianok); Datou Bongsoe (Guguak); Datou Moeda (Tabek Sarojo); Siri Bandhara (Koto Tuo); Soutan Jbrahim (V Koto)",
     "Surat Padang ke 5 Kepala Nagari Agam atas kekalahan Chieq van Sijoenjong dan rencana aliansi V Koto",
     "missive van den gesaghebb„e en Raad aan datoe bandhara poetie hooft van Cotta Gadang, Touankalie van Sianok, datou bongsoe van goegoe, datou moeda van Tabit Sarodja en siri bandhara van Cotta in't district van Agamn afgegaen den 26=en april 1714. [NL-HaNA_1.04.02_8377_0153.txt L40-48]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; menamai kelima kepala nagari Agam serta persetujuan VOC atas aliansi dengan Soutan Jbrahim (V Koto).",
     "pengusiran-penataan", "Pariaman", "voc_alliance", "htr|agam|5-nagari|v-koto|sijoenjang|1714"),
    ("8553", "0209-0210;0214;0451", "", "27 Desember 1757 (header HTR 1751/1734)", "1757", "konflik",
     "Radja Akkat (CANDIDATE_READING: Raja Adat?); Vorst van Paggerroeijang; Dato de Paniale; Paducca Maget; Dato Dijomba; Dato Ditanjong; Dato Sicombang; Bagindo Malim; Radja Macoeto; Radja Angin",
     "Episode Radja Akkat & 5 penghulu suku Pariaman–Pakandangan–VIII Koto (Panyalai, Magek, Jambak, Tanjuang, Sikumbang)",
     "Radja Akkat, sig aande Generaale hoop afgekomen Berg volkeren off 't leger vanden Vorst van Paggerroeijang gescheijden hadde ... namens dato de paniale, Paducca Maget dato Dijomba dato dintanjong ... Dato Sicombang [NL-HaNA_1.04.02_8553_0209.txt L3-5; _0451.txt L9-11]",
     "[HTR_UNCHECKED] Teks mesin HTR, BELUM_DIPERIKSA_PENELITI; perbandingan 8553_0209 vs 0451 menampilkan varian mesin Sanjule/paniale, dijanila/Dijomba, serta kandidat bacaan Radja Akkat = Raja Adat.",
     "pengusiran-penataan", "Pariaman", "internal_conflict", "htr|radja-akkat|pagaruyung|suku|sikumbang|pakandangan|1757"),
]


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def verify_verbatim():
    for h in HOLDERS:
        for e in h["evidence"]:
            loc = e["locator"]
            p = ROOT / loc["file"]
            assert p.exists(), f"Missing locator file: {p}"
            lines = [re.sub(r"^L\d+\t", "", x) for x in p.read_text(encoding="utf-8", errors="replace").splitlines()]
            seg = _norm(" ".join(lines[loc["line_start"] - 1: loc["line_end"]]))
            q = _norm(e["quote"])
            assert q in seg, f"Quote mismatch in {h['holder_id']} ({loc['file']} L{loc['line_start']}-{loc['line_end']}):\n  Q: {q}\n  S: {seg}"


def run():
    verify_verbatim()
    doc = json.loads(SEED.read_text(encoding="utf-8"))
    old_count = len(doc["holders"])
    doc["holders"] = [h for h in doc["holders"] if MARK not in (h.get("note") or "")]
    existing_ids = {h["holder_id"] for h in doc["holders"]}
    for h in HOLDERS:
        assert h["holder_id"] not in existing_ids, f"Duplicate holder_id {h['holder_id']}"
        doc["holders"].append(h)
    doc["holders"].sort(key=lambda h: h["holder_id"])

    errs = S.validate(doc)
    assert not errs, f"Schema validation errors: {errs}"
    SEED.write_text(S.canonical_dumps(doc), encoding="utf-8")

    raw_text = LINIMASA.read_text(encoding="utf-8")
    raw_lines = raw_text.splitlines(keepends=True)
    header_line = raw_lines[0]
    new_keys = {(x[0], x[1], x[3]) for x in LIN}
    kept_raw = [header_line]
    for line in raw_lines[1:]:
        if not line.strip():
            continue
        parsed = next(csv.reader([line]))
        key = (parsed[0], parsed[1], parsed[3]) if len(parsed) >= 4 else None
        if key not in new_keys:
            kept_raw.append(line if line.endswith("\n") else line + "\n")

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=LCOLS, lineterminator="\n")
    for row_tup in LIN:
        w.writerow(dict(zip(LCOLS, row_tup)))
    LINIMASA.write_text("".join(kept_raw) + buf.getvalue(), encoding="utf-8")

    with LINIMASA.open(newline="", encoding="utf-8") as f:
        final_rows = list(csv.DictReader(f))
    print(f"OK: seed holders {old_count} -> {len(doc['holders'])}; linimasa {len(raw_lines) - 1} -> {len(final_rows)} rows")


if __name__ == "__main__":
    run()
