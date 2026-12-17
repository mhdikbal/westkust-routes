"""Pembangun & validator deterministik untuk:
1. data/research/adat_tree/na8492_htr_verification_audit.csv
   (audit verifikasi silang NA 1.04.02 inv. 8492 scan 0068, 0069, 0070, 0077, 0078, 0079, 0080, 0218 terhadap 8492.zip dan korpus cetak)
2. data/research/adat_tree/multiclaim_keyser_jdp_1680_1692.csv
   (lapisan komparatif 6 arena multi-klaim Keyser / Jang de Pertuan 1680-1692)

Idempoten: python3 -B tools/adat_tree/build_na8492_verification_audit.py"""
import csv
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIP_8492 = ROOT / "docs/HTR results VOC TXT/8492.zip"
AUDIT_CSV = ROOT / "data/research/adat_tree/na8492_htr_verification_audit.csv"
MULTICLAIM_CSV = ROOT / "data/research/adat_tree/multiclaim_keyser_jdp_1680_1692.csv"

FORBIDDEN_RE = re.compile(r"(terbukti|dikonfirmasi|membuktikan|CONFIRMED|\bdominan\b)")
_FILE_CACHE = {}


def _nz(s):
    return re.sub(r"\s+", "", s.replace("\u00ad", "").replace("- ", "").replace("’", "'")).lower()


def _lines(rel):
    if rel not in _FILE_CACHE:
        lines = (ROOT / rel).read_text(encoding="utf-8", errors="ignore").split("\n")
        if "htr_extracts/" in rel:
            lines = [re.sub(r"^L\d+\t", "", x) for x in lines]
        _FILE_CACHE[rel] = lines
    return _FILE_CACHE[rel]


def _verify_quote(rel, ls, le, quote):
    lines = _lines(rel)
    assert 1 <= ls <= le <= len(lines), f"Rentang baris tidak sah di {rel}: {ls}-{le} (total {len(lines)})"
    window = " ".join(lines[ls - 1:le])
    assert _nz(quote) in _nz(window), f"Kutipan tidak ditemukan di {rel}:{ls}-{le}: {quote!r} dalam {window!r}"


def _verify_zip_parity(scan_id, htr_rel):
    stem = f"NL-HaNA_1.04.02_{scan_id}"
    with zipfile.ZipFile(ZIP_8492) as zf:
        raw_lines = zf.read(f"{stem}.txt").decode("utf-8").splitlines()
    disk_lines = (ROOT / htr_rel).read_text(encoding="utf-8").splitlines()
    assert disk_lines[1] == "# source_kind=HTR_MESIN status=HTR_DIVERIFIKASI_PENELITI", (htr_rel, disk_lines[1])
    expected = [f"L{i}\t{line}" for i, line in enumerate(raw_lines, 1)]
    assert disk_lines[3:] == expected, f"Paritas zip gagal pada {htr_rel}"
    return "TRUE"


def build_audit_rows():
    rows = [
        {
            "audit_id": "NA8492-A01",
            "scan_id": "8492_0068",
            "key_phrase_group": "limo kouwen",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt",
            "htr_line_start": 6,
            "htr_line_end": 11,
            "htr_quote_verbatim": "negorijen limo kouwen sorteeren ... het tegen wigt htout van minancabou",
            "corroborating_source": "GM VII (31 Mar 1721, hlm. 540)",
            "corroborating_file": "docs/GM/GeneraleMissiven_7.md",
            "corroborating_line_start": 24396,
            "corroborating_line_end": 24396,
            "corroborating_quote": "schen sijne volkeren en die van Limacaon ').",
            "cross_corpus_status": "KOROBORASI_PARSIAL_POLARITAS_GM7",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Polaritas struktural Limo Kaum vs Suruaso sejajar dengan GM VII 1721; ejaan spesifik 'limo kouwen' dan ungkapan 'het tegen wigt' tahun 1687 hanya muncul di HTR dan citra scan folio NA belum diperiksa.",
        },
        {
            "audit_id": "NA8492-A02",
            "scan_id": "8492_0068",
            "key_phrase_group": "Jang depertuan inder matchahij & sekutu",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt",
            "htr_line_start": 16,
            "htr_line_end": 18,
            "htr_quote_verbatim": "zijn die Jang depertuan inder matchahij (dat is den keijser ... de Negorijen padang-=ganting songj trap en batipo zijn",
            "corroborating_source": "GM V (23 Des 1687, hlm. 135)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 6472,
            "corroborating_line_end": 6473,
            "corroborating_quote": "van den wettigen en waren Manicabosen Vorst bij brieven en gesanten",
            "cross_corpus_status": "HTR_ONLY_BELUM_CEK_CITRA_NA",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Keberadaan raja Minangkabau yang sah selaras GM V hlm. 135, namun ejaan nama 'inder matchahij' dan daftar tiga sekutu (Padang Ganting, Sungai Tarab, Batipuah) hanya terdapat di HTR dan citra scan folio NA belum diperiksa.",
        },
        {
            "audit_id": "NA8492-A03",
            "scan_id": "8492_0068",
            "key_phrase_group": "radja piaman para & aliansi Indrapura-EIC",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt",
            "htr_line_start": 22,
            "htr_line_end": 29,
            "htr_quote_verbatim": "den radja piaman para een strand Heer ... Piaman Para de radjas druackelas aengesogt en inde benede",
            "corroborating_source": "GM V (23 Des 1687, hlm. 135)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 6466,
            "corroborating_line_end": 6468,
            "corroborating_quote": "Door instigatie van eenen Siry Pado, Koningsken van Piamanpare, onder [de] thinhandelplaatsen gerekent",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Peran penguasa Piamanpare mengundang Radjas Duachelas ke pesisir selaras dengan GM V hlm. 135; penyamaan langsung nama diri 'Siry Pado' tetap diperlakukan sebagai CANDIDATE.",
        },
        {
            "audit_id": "NA8492-A04",
            "scan_id": "8492_0068",
            "key_phrase_group": "keysers van minaucabou & penghormatan rakyat",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0068.txt",
            "htr_line_start": 33,
            "htr_line_end": 38,
            "htr_quote_verbatim": "radjas duactelas als gooden, en oppervoogden Erkenden ... Contracten gemaeckt, haer Erkennen de voor keysers van minaucabou",
            "corroborating_source": "GM V (23 Des 1687, hlm. 135)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 6469,
            "corroborating_line_end": 6471,
            "corroborating_quote": "bij de gemene man voor goden geëcrt werdende, door de Engelse voor de Keysers van Manicabo ook zijn aangenomen en erkent geworden",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Kedua frasa inti ('als gooden' dan 'voor keysers van minaucabou') cocok langsung dengan teks cetak GM V hlm. 135; ortografi rinci baris L30-L35 menunggu cek citra scan NA.",
        },
        {
            "audit_id": "NA8492-A05",
            "scan_id": "8492_0069",
            "key_phrase_group": "surat dari songij pago penolak radjas duachelas",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0069.txt",
            "htr_line_start": 5,
            "htr_line_end": 16,
            "htr_quote_verbatim": "datter een brief van den radje minangcabou, direct uijt songij pago aengekomen was",
            "corroborating_source": "GM V (13 Des 1686, hlm. 52)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 2709,
            "corroborating_line_end": 2717,
            "corroborating_quote": "onder 't voorgeven dat se daartoe last en qualiteyt van den Manicabosen Keyser hadden, 'tgeen onwaaragtig was",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Penolakan keabsahan oleh penguasa Minangkabau selaras dengan GM V hlm. 52 & hlm. 135; rute khusus surat 'direct uijt songij pago' dan kesaksian Radja Lakitan/Air Haji hanya ada di HTR (citra scan NA belum dicek).",
        },
        {
            "audit_id": "NA8492-A06",
            "scan_id": "8492_0070",
            "key_phrase_group": "bazar Batang Kapas & kontrak EIC",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0070.txt",
            "htr_line_start": 34,
            "htr_line_end": 39,
            "htr_quote_verbatim": "dat de Englssz. aen de radjas dnachelas een geschenck hadden gegeven ... waer op de radjas duachelas de Engelssz een bazaar off handel plaats op batang capas beloofden te doen hebben",
            "corroborating_source": "GM V (13 Des 1686, hlm. 52)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 2705,
            "corroborating_line_end": 2707,
            "corroborating_quote": "ten koste van 1000 rd.'^ aan se henkagi egoede ren opdragt daarvan hebben geprocureert, hoewel van twee zoogenoemde Radjas Dua Selas')",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Hadiah EIC dan penyerahan hak dagang di Batang Kapas/Painan selaras dengan GM V hlm. 52; nama duta 'chidt mack koedoen' dan tanggal-tanggal perantara menunggu cek citra scan NA.",
        },
        {
            "audit_id": "NA8492-A07",
            "scan_id": "8492_0077",
            "key_phrase_group": "denda Ponglous van songij pago & radjas cheleman van majutta",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt",
            "htr_line_start": 26,
            "htr_line_end": 41,
            "htr_quote_verbatim": "Ponglous van songij pago deradjas duachelas en de sapolaboa bandaers in een boete gecondemneerd ... dat de radjas cheleman van majutta bij hem Was gekomen met een ringetje vande radjas duackelas",
            "corroborating_source": "GM V (13 Des 1686, hlm. 52 - konteks denda & Batang Kapas)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 2706,
            "corroborating_line_end": 2709,
            "corroborating_quote": "twee zoogenoemde Radjas Dua Selas'), die uyt Manincabo aldaar aangekomen, nadat de oude Coninkjes waren afgeset",
            "cross_corpus_status": "HTR_ONLY_BELUM_CEK_CITRA_NA",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Tindakan penghulu Sungai Pagu menjatuhkan denda dan kehadiran 'radjas cheleman van majutta' sebagai pembawa cincin hanya terekam di HTR f.0077; citra scan folio NA belum diperiksa.",
        },
        {
            "audit_id": "NA8492-A08",
            "scan_id": "8492_0078",
            "key_phrase_group": "inde pijnang (radja caroou) & penangkapan 27 Jan di Salido",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0078.txt",
            "htr_line_start": 13,
            "htr_line_end": 19,
            "htr_quote_verbatim": "den 20:e quamen de radjas duachelas met een gevolg van 500 â 600 gewapende Inlan„ders, inde pijnang logerende in 't huijs van radja caroou ... den 27 smorgens raeckten de radjas driackelas ... in handen van d’ Comp:e",
            "corroborating_source": "CD III CDXCVII (23 Jan 1687, hlm. 425) & GM V (hlm. 135)",
            "corroborating_file": "docs/cd/CD3.md",
            "corroborating_line_start": 18908,
            "corroborating_line_end": 18908,
            "corroborating_quote": "Lager stond: Als getuygen dit van Radja Carbauw,",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Kehadiran di Painan bersama 'radja caroou / Radja Carbauw' (20-26 Jan 1687, tepat melingkupi akta 23 Jan 1687) dan penangkapan di Salido selaras dengan CD3 & GM V hlm. 135; angka '500 â 600' menunggu cek citra scan NA.",
        },
        {
            "audit_id": "NA8492-A09",
            "scan_id": "8492_0079",
            "key_phrase_group": "kontrak tipuan geveijnsdelijck & pencabutan kontrak EIC",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0079.txt",
            "htr_line_start": 9,
            "htr_line_end": 34,
            "htr_quote_verbatim": "en geveijns delijck met haer een contract maecken ... voor stede houders vant manicabonse hoff erkennen ... revocerende ende te niet doende alle contracten in prejuditie van d’ Eomp:s gemaeckt",
            "corroborating_source": "CD III CDXCVII (Akta Painan 23 Jan 1687, hlm. 424-425)",
            "corroborating_file": "docs/cd/CD3.md",
            "corroborating_line_start": 18875,
            "corroborating_line_end": 18881,
            "corroborating_quote": "Ende bygevolge revoceren, annulleren, doden, ende doen sy, vorsten, te niet alle contracten",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Korelasi klausa-demi-klausa antara instruksi kontrak tipuan VOC di f.0079 dan akta CDXCVII 23 Jan 1687 di Painan (Jang de pertuang nang satie & nang moeda) sangat erat; penetapan apakah kedua pasangan nama itu orang yang sama tetap CANDIDATE dan citra scan NA belum dicek.",
        },
        {
            "audit_id": "NA8492-A10",
            "scan_id": "8492_0218",
            "key_phrase_group": "cap hitam iskander zoulcarnaim, Indermatsiha, cegam gam en celikan",
            "htr_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt",
            "htr_line_start": 13,
            "htr_line_end": 32,
            "htr_quote_verbatim": "een ronde circkel met swarten grond en witte letters Sulthan van geslagte van iskander zoulcarnaim Minangcabo Aen Jang de pertuan Indermatsiha ... de persoonen cegam gam en celikan gevangen genomen",
            "corroborating_source": "GM V (13 Des 1686, hlm. 52 & 23 Des 1687, hlm. 135)",
            "corroborating_file": "docs/GM/GeneraleMissiven_5.md",
            "corroborating_line_start": 2727,
            "corroborating_line_end": 2729,
            "corroborating_quote": "daar *) het geen gebruyk der Manicabose Vorsten is een ander als een swarte met witte letteren op haar brieven en andere publ. geschriften te setten.",
            "cross_corpus_status": "TERKOROBORASI_KORPUS_CETAK",
            "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
            "paleographic_caveat": "Ciri cap hitam bertulis putih dan penangkapan atas perintah kaisar selaras dengan GM V hlm. 52 & 135; pembacaan nama diri 'cegam gam en celikan' serta ejaan 'Indermatsiha' tetap berstatus menunggu inspeksi citra scan folio NA.",
        },
    ]

    # Validasi otomatis semua baris
    checks = {
        "NA8492-A01": [("negorijen limo kouwen sorteeren", 6, 6), ("het tegen wigt htout van minancabou", 11, 11)],
        "NA8492-A02": [("zijn die Jang depertuan inder matchahij (dat is den keijser", 16, 16), ("de Negorijen padang-=ganting songj trap en batipo zijn", 18, 18)],
        "NA8492-A03": [("den radja piaman para een strand Heer", 22, 22), ("Piaman Para de radjas druackelas aengesogt en inde benede", 29, 29)],
        "NA8492-A04": [("radjas duactelas als gooden, en oppervoogden Erkenden", 33, 33), ("Contracten gemaeckt, haer Erkennen de voor keysers van minaucabou", 37, 38)],
        "NA8492-A05": [("datter een brief van den radje minangcabou, direct uijt songij pago aengekomen was", 5, 6)],
        "NA8492-A06": [("dat de Englssz. aen de radjas dnachelas een geschenck hadden gegeven", 34, 35), ("waer op de radjas duachelas de Engelssz een bazaar off handel plaats op batang capas beloofden te doen hebben", 38, 39)],
        "NA8492-A07": [("Ponglous van songij pago deradjas duachelas en de sapolaboa bandaers in een boete gecondemneerd", 26, 27), ("dat de radjas cheleman van majutta bij hem Was gekomen met een ringetje vande radjas duackelas", 40, 41)],
        "NA8492-A08": [("den 20:e quamen de radjas duachelas met een gevolg van 500 â 600 gewapende Inlan„ders, inde pijnang logerende in 't huijs van radja caroou", 13, 15), ("den 27 smor„gens raeckten de radjas driackelas", 17, 18)],
        "NA8492-A09": [("en geveijns delijck met haer een contract maecken", 9, 10), ("voor stede houders vant manicabonse hoff erkennen", 27, 29), ("revocerende ende te niet doende alle contracten in prejuditie van d’ Eomp:s gemaeckt", 30, 32)],
        "NA8492-A10": [("een ronde circkel met swarten grond en witte letters Sulthan van geslagte van iskander zoulcarnaim Minangcabo Aen Jang de pertuan Indermatsiha", 13, 18), ("de persoonen cegam gam en celikan gevangen genomen", 30, 31)],
    }

    for r in rows:
        r["zip_parity_ok"] = _verify_zip_parity(r["scan_id"], r["htr_file"])
        for q, ls, le in checks[r["audit_id"]]:
            _verify_quote(r["htr_file"], ls, le, q)
        _verify_quote(r["corroborating_file"], r["corroborating_line_start"], r["corroborating_line_end"], r["corroborating_quote"])
        assert not FORBIDDEN_RE.search(" ".join(str(v) for v in r.values())), f"Kata terlarang pada {r['audit_id']}"
    return rows


def build_multiclaim_rows():
    rows = [
        {
            "arena_id": "MC01",
            "arena_label": "Poros Minangkabau–Suruaso (Jang depertuan Indermasyah & sekutu)",
            "period": "1687",
            "places": "Suruaso; Minangkabau; Sungai Tarap; Padang Ganting; Batipuah",
            "polity_scope": "MINANGKABAU",
            "title_forms_source": "Jang depertuan inder matchahij (dat is den keijser van minaucabou); Jang de pertuan Indermatsiha",
            "holder_ids": "H:JDP_INDERMASYAH_SURUASO_1687",
            "epistemic_layer": "HTR_DIVERIFIKASI_PENELITI + KORPUS_CETAK",
            "relation_to_pagaruyung_claim": "Poros pewaris langsung Minangkabau–Suruaso yang menolak keabsahan Radjas Duachelas lewat surat dari Sungai Pagu dan duta Masaradja Laxamana.",
            "quote": "geslagte van iskander zoulcarnaim",
            "locator_file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0218.txt",
            "locator_line_start": 15,
            "locator_line_end": 15,
            "caution": "Nama dan daftar tiga sekutu di 8492_0068 masih menunggu pemeriksaan citra scan folio NA; tidak digabung otomatis dengan Radja Soeroeassa 1721.",
        },
        {
            "arena_id": "MC02",
            "arena_label": "Poros Limo Kaum → Batang Kapas–Painan–Salido (Radjas Duachelas / Rajo Duo Selo)",
            "period": "1686-1687",
            "places": "Limo Kaum; Batang Kapas; Palangai; Painan; Salido; Bandar X",
            "polity_scope": "MINANGKABAU; BANDAR_X",
            "title_forms_source": "Radjas Dua Selas; radjas duachelas; keysers van minaucabou; cegam gam en celikan",
            "holder_ids": "H:RADJAS_DUACHELAS_LIMO_KAUM_1686_1687;H:RADJA_PIAMAN_PARA_BANDAR_X_1686;H:SIRY_PADO_PIAMANPARE_1687",
            "epistemic_layer": "KORPUS_CETAK + HTR_DIVERIFIKASI_PENELITI",
            "relation_to_pagaruyung_claim": "Dua varian asal di korpus VOC (twee neven izin atas Jambi di GM V vs bawahan induk penyeimbang 'limo kouwen' di NA 8492); mengklaim gelar 'Keysers van Manicabo' bersama EIC sebelum ditangkap VOC di Salido.",
            "quote": "door de Engelse voor de Keysers van Manicabo ook zijn aangenomen en erkent geworden",
            "locator_file": "docs/GM/GeneraleMissiven_5.md",
            "locator_line_start": 6469,
            "locator_line_end": 6470,
            "caution": "Padanan leksikal 'Rajo Duo Selo' adalah hipotesis peneliti; penamaan individu cegam gam & celikan menunggu cek citra scan NA 8492 f.0218.",
        },
        {
            "arena_id": "MC03",
            "arena_label": "Akta Painan 23 Jan 1687 (CDXCVII: Jang de pertuang nang satie & nang moeda)",
            "period": "1687",
            "places": "Painan; Bandar X",
            "polity_scope": "BANDAR_X",
            "title_forms_source": "Jang de pertuang nang satie; Jang du pertuang nang moeda",
            "holder_ids": "H:JDP_NANG_SATIE_1687;H:JDP_NANG_MOEDA_1687;H:RADJA_CARBOU_PAINAN_1687",
            "epistemic_layer": "KORPUS_CETAK + KORELASI_HTR_DIVERIFIKASI",
            "relation_to_pagaruyung_claim": "Akta CDXCVII menyebut dua pemegang 'Jang de pertuang' bersama saksi Radja Carbauw di Painan; instruksi NA 8492 f.0079 menyingkap bahwa VOC merancang kontrak tipuan pencabut perjanjian EIC bagi Radjas Duachelas pada hari-hari yang sama.",
            "quote": "sloten tusschen Jang de pertuang nang satie, Jang",
            "locator_file": "docs/cd/CD3.md",
            "locator_line_start": 18819,
            "locator_line_end": 18819,
            "caution": "Korelasi antara pasangan 'nang satie / nang moeda' dan 'cegam gam / celikan' berstatus CANDIDATE; oudste/jongste pada catatan kaki CD3 adalah glosa editor.",
        },
        {
            "arena_id": "MC04",
            "arena_label": "Poros Indrapura–Menjuta (Keyser van Indrapoura, suaka Majutte, & perantara)",
            "period": "1680-1692",
            "places": "Indrapura; Menjuta (Majutte)",
            "polity_scope": "INDRAPURA; OTHER",
            "title_forms_source": "des Indrapourisen Keysers; Jang de Pertuan Sultan Mamet-chia, keyser van Indrapoura; Keyser Mametchia; de radjas cheleman van majutta; afgeweken Sulthan van Indrapoura",
            "holder_ids": "H:KEYSER_INDRAPOERA_1680;H:SULTHAN_MAMET_CHIA_INDRAPURA_1681;H:RADJA_CHELEMAN_MAJUTTA_1687;H:KEYSER_MAMETCHIA_MAJUTTE_1689;H:RADJA_ADIL_INDRAPURA_1689;H:SULTHAN_INDRAPOERA_AFGEWEKEN_1692",
            "epistemic_layer": "KORPUS_CETAK + HTR_DIVERIFIKASI_PENELITI",
            "relation_to_pagaruyung_claim": "Sultanat pesisir selatan yang memakai gelar 'Keyser van Indrapoura' dan 'Jang de Pertuan' sendiri; tahun 1686 menopang EIC & Radja Piaman Para di Bandar X, 1687 simpul Menjuta mengirim perantara ke Batang Kapas, lalu 1689–1692 terbelah antara Keyser Mametchia (di Majutte) dan Radja Adil.",
            "quote": "Den Keyser Mametchia blijft nog op Majutte en Radja Adil neemt de regeringe waar op Indrapoura.",
            "locator_file": "docs/GM/GeneraleMissiven_5.md",
            "locator_line_start": 15146,
            "locator_line_end": 15147,
            "caution": "Kemiripan gelar Mamet-chia (1681) dan Mametchia (1689) hanya ditautkan sebagai CANDIDATE; nama dan gelar di Indrapura tidak digabung menjadi satu individu.",
        },
        {
            "arena_id": "MC05",
            "arena_label": "Gelar Jang de Pertuan lokal Pesisir (Bayang & Troesang)",
            "period": "1681",
            "places": "Bayang; Tarusan (Troesang)",
            "polity_scope": "BAYANG; OTHER",
            "title_forms_source": "Jang de Pertuan Sultan Achmet-chia tot Bajangh; Jang de Pertuan Sulthan Besaar, coning van Troesang",
            "holder_ids": "H:ACHMETCHIA_BAYANG_1681;H:SULTHAN_BESAAR_TROESANG_1681",
            "epistemic_layer": "KORPUS_CETAK",
            "relation_to_pagaruyung_claim": "Menunjukkan gelar 'Jang de Pertuan' juga dipakai penguasa lokal Bayang dan Tarusan pada akta 27 Feb 1681 berdampingan dengan Indrapura, tanpa menautkannya sebagai satu orang dengan raja Pagaruyung.",
            "quote": "Achmet-chia tot Ba jang, Jang de Pertuan Sultan Mamet-chia, keyser van Indrapoura, en Jang de Pertuan Sulthan Besaar,",
            "locator_file": "docs/cd/CD3.md",
            "locator_line_start": 11683,
            "locator_line_end": 11684,
            "caution": "Homonim Achmet-chia Bayang dipisahkan secara tegas dari Achmet-chia Minangkabau oleh indeks CD3 dan skema benih.",
        },
        {
            "arena_id": "MC06",
            "arena_label": "Lintasan Ahmad Shah / Raja Sakti (Belitung–Lampung–Bengkulu–Menjuta)",
            "period": "1686-1689",
            "places": "Belitung; Lampung; Bengkulu; Menjuta",
            "polity_scope": "MINANGKABAU; OTHER",
            "title_forms_source": "titulairen Konink van Manicabo, genaamt Jang de Pertuan; Jang di Pertuan (van Zillebar na Majutte)",
            "holder_ids": "H:JDP_PRETENDER_1686;H:JDP_MAJUTTE_1689",
            "epistemic_layer": "KORPUS_CETAK + SEKUNDER_WELLS_1970",
            "relation_to_pagaruyung_claim": "Sezaman dengan Radjas Duachelas (1686–1687), namun bergerak di lintasan selatan-timur (Belitung–Tulang Bawang–Bengkulu) sebelum tiba di Majutte 1689; dipisahkan dari Radjas Duachelas maupun Indermasyah.",
            "quote": "Majutte met eenige Bouginesen en Macassaren etc. aangekomen en bij den Keyser Mametchia ende de mantrys van Majutte genegentlyk ontfangen was.",
            "locator_file": "docs/GM/GeneraleMissiven_5.md",
            "locator_line_start": 15138,
            "locator_line_end": 15139,
            "caution": "Identifikasi Wells (1970) bahwa tokoh ini adalah Ahmad Shah ibn Iskandar dicatat sebagai konteks literatur sekunder; H:JDP_PRETENDER_1686 tidak ditautkan di holder_links.",
        },
    ]

    for r in rows:
        _verify_quote(r["locator_file"], r["locator_line_start"], r["locator_line_end"], r["quote"])
        assert not FORBIDDEN_RE.search(" ".join(str(v) for v in r.values())), f"Kata terlarang pada {r['arena_id']}"
    return rows


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


if __name__ == "__main__":
    audit_rows = build_audit_rows()
    audit_fields = [
        "audit_id", "scan_id", "key_phrase_group", "htr_file", "htr_line_start", "htr_line_end",
        "htr_quote_verbatim", "zip_parity_ok", "cross_corpus_status", "corroborating_source",
        "corroborating_file", "corroborating_line_start", "corroborating_line_end",
        "corroborating_quote", "epistemic_status", "paleographic_caveat",
    ]
    write_csv(AUDIT_CSV, audit_fields, audit_rows)

    mc_rows = build_multiclaim_rows()
    mc_fields = [
        "arena_id", "arena_label", "period", "places", "polity_scope", "title_forms_source",
        "holder_ids", "epistemic_layer", "relation_to_pagaruyung_claim", "quote",
        "locator_file", "locator_line_start", "locator_line_end", "caution",
    ]
    write_csv(MULTICLAIM_CSV, mc_fields, mc_rows)
    print(f"wrote {AUDIT_CSV.relative_to(ROOT)} ({len(audit_rows)} rows) and {MULTICLAIM_CSV.relative_to(ROOT)} ({len(mc_rows)} rows)")
