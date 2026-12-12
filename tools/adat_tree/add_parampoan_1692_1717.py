"""Radja Parampoan 1692-1717 pada benih ranji: 8 pemegang bergelar TITLE:RADJA_PARAMPOWAN, 8 orang yang disebut dalam teksnya (ayah, kakek,
paman, saudara, suami, anak saudara), 6 sisi kerabat dan glosa peneliti pada garis gelar. Bukti = ekstrak HTR (BELUM_DIPERIKSA_PENELITI),
kutipan harfiah dari baris berkas ekstrak. Tanpa tautan identitas; 'oom' tidak dijadikan sisi kerabat. Peneliti (12 Des 2026): Parampoan = Raja
Perempuan; hipotesis: dapat bertindak sebagai sultanah di Pauh dan Indrapura. Idempoten: python3 -B tools/adat_tree/add_parampoan_1692_1717.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[parampoan_1692_1717]"
EXD = "data/research/htr_extracts/NL-HaNA_1.04.02_{inv}_{scan}.txt"
TL = "TITLE:RADJA_PARAMPOWAN"
HTRNOTE = "HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI). "


def ev(inv, scan, a, b, quote=None):
    """Kutipan harfiah dari baris L<a>..L<b> berkas ekstrak; locator = nomor baris berkas."""
    path = ROOT / EXD.format(inv=inv, scan=scan)
    rows = {}
    for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"L(\d+)\t(.*)", ln)
        if m:
            rows[int(m.group(1))] = (i, m.group(2))
    text = " ".join(rows[n][1] for n in range(a, b + 1))
    if quote is not None:
        assert re.sub(r"\W+", "", quote.lower()) in re.sub(r"\W+", "", text.lower()), (inv, scan, quote)
    return {"quote": quote or text, "locator": {"file": EXD.format(inv=inv, scan=scan), "line_start": rows[a][0], "line_end": rows[b][0], "volume": f"NA{inv}"}}


def H(hid, kind, form, place, period, evid, note, polity=None, title=None):
    d = {"holder_id": hid, "holder_kind": kind, "identity_status": "UNRESOLVED", "period": period, "place_hint": place, "source_form": form,
         "title_line_id": title, "evidence": evid, "note": f"{MARK} {HTRNOTE}{note}"}
    if polity:
        d["polity"] = polity
    return d


PN = "Tidak ditautkan dengan pemegang Parampowan lain, ejaan lain, atau tahun lain. "
HOLDERS = [
    H("H:RADJA_PARAMPOAN_AYERHAJI_1692", "TITLED_AT_TIME", "radja parampoan", "Ayer Haji / tanah Indrapura", "1692", [ev("8496", "0077", 22, 23)],
      "Istri Panglima Radja (Padang) dan saudari Sultan Mangsorsa; menulis dari tanah Indrapura. " + PN, "INDRAPURA", TL),
    H("H:RADJA_PARAMPOAN_OUDE_PADANG_1705", "TITLED_AT_TIME", "de oude Radja Parampoang", "Padang", "1705", [ev("8498", "0118", 8, 14)],
      "Ibu (tua) dari dua pemegang gelar yang menulis bersama; istri panglima radja yang wafat. " + PN, "PADANG", TL),
    H("H:RADJA_PARAMPOAN_JONGE_PADANG_1705", "TITLED_AT_TIME", "Jangeradja Parampoang", "Padang", "1705", [ev("8498", "0118", 8, 14)],
      "Putri (muda); judul: istri panglima radja yang sekarang ('van den overleden, enden tegenwoordigen Panglima radia'); bacaan mesin ambigu. " + PN, "PADANG", TL),
    H("H:RADJA_PARAMPOAN_A_INDRAPURA_1707", "TITLED_AT_TIME", "de twee radia parampoans (ibu)", "Indrapura", "1707", [ev("8499", "0256", 22, 25)],
      "Ibu Radja Passisir (muda). " + PN, "INDRAPURA", TL),
    H("H:RADJA_PARAMPOAN_B_INDRAPURA_1707", "TITLED_AT_TIME", "de twee radia parampoans (adik ibu)", "Indrapura", "1707", [ev("8499", "0256", 22, 25)],
      "Adik ibu Radja Passisir (muda); dua pemegang gelar serentak. " + PN, "INDRAPURA", TL),
    H("H:RADJA_PARAMPOAN_PAUH_1710_1711", "TITLED_AT_TIME", "radja parampouan wed: van den gew: panglima radja alam", "Pauh / Padang", "1710-1711",
      [ev("8501", "0211", 12, 16), ev("8501", "0263", 26, 27), ev("8502", "0229", 29, 34)],
      "Janda Panglima Radja Alam; menyebut silsilahnya sendiri; bersengketa soal sawah di tanah Pauh (Rimbo Piatoe); hak pakai diberikan Radja Poeti (kepala penghulu Pauh). " + PN, "PADANG", TL),
    H("H:RADJA_PARAMPOAN_MINANGCABOU_1713", "TITLED_AT_TIME", "radja parampouan van minangcabou", "Padang", "1713", [ev("8504", "0328", 21, 23)],
      "Disapa Gesaghebber dan Raad dengan 'van minangcabou' dan 'hare Hooghijt' (label VOC). Dengan 1710-1711 tidak dinyatakan sama. " + PN, None, TL),
    H("H:RADJA_PARAMPOETAN_PADANG_1717", "TITLED_AT_TIME", "Radja parampoetan van Padang", "Padang", "1717", [ev("8505", "0179", 19, 20), ev("8505", "0179", 31, 32)],
      "Putri orangkaija panglima radja yang wafat; menulis langsung kepada Gubernur Jenderal. " + PN, "PADANG", TL),
    H("H:PANGLIMA_RADJA_ALAM_ALMARHUM_1710", "NAMED_UNBOUND", "gew: panglima radja alam", "Padang", "1710", [ev("8501", "0211", 12, 15)],
      "Suami Radja Parampouan menurut surat 1710. Tidak ditautkan dengan pemegang 'Radja Alam' lain (1700, 1705, 1706, 1709, Toboh 1717).", "PADANG"),
    H("H:DATOU_TOMMAGON_KAKEK_1710", "NAMED_UNBOUND", "datou tommagon (van mijn stamme)", "Padang", "1710", [ev("8501", "0211", 21, 24)],
      "Kakek Radja Parampouan dari sukunya, satu dari 12 penghulu; TUTURAN dalam suratnya (period = tahun dokumen, bukan tahun jabatan). Tidak ditautkan dengan 'tommagon' Priaman/Baros.", "PADANG"),
    H("H:RADJA_SITTIA_INDRA_PAMAN_1710", "NAMED_UNBOUND", "radja Sittia indra (mijn oom)", "Padang", "1710", [ev("8501", "0211", 24, 26)],
      "Paman (oom) menurut tuturan Radja Parampouan, naik ke martabat setelah kakeknya; 'oom' tidak dijadikan sisi kerabat. Tidak ditautkan dengan 'Radia Sittia Jndra' 30 Mar 1705 (8498_0295).", "PADANG"),
    H("H:AYAH_RADJA_PARAMPOAN_PANGLIMA_1710", "UNNAMED_RELATIVE", "mijnvaders regeringe / den ouden overleden panglima (vader van radja parampoean)", "Padang", "1710",
      [ev("8501", "0211", 19, 22), ev("8501", "0265", 27, 28)],
      "Ayah tanpa nama; panglima yang menguasai sawah bekas milik orang Aceh sesudah orang Aceh diusir. Panglima yang mana belum diputuskan."),
    H("H:PANGLIMA_TICOU_SAUDARA_1711", "NAMED_UNBOUND", "panglima ticon, gewesen broeder van radja Parampouang", "Loenang (tanah Indrapura)", "1711", [ev("8502", "0191", 10, 12)],
      "Saudara Radja Parampouang, sakit di Loenang (8501_0324). Tidak ditautkan dengan 'Radja Ebrahim ofte panglima Ticou' 1702.", "INDRAPURA"),
    H("H:RADJA_PASSISIR_BARAT_ANAK_SAUDARA_1711", "NAMED_UNBOUND", "radja passisir barat (haar broeders kind)", "Padang / Indrapura", "1711", [ev("8502", "0191", 4, 7)],
      "Anak saudara Radja Parampouang, bersengketa tentang jenazah dan harta. Tidak ditautkan dengan 'Radja Passisir Barat' 1716 atau Radja Passisir muda 1706-1707.", "INDRAPURA"),
    H("H:SULTAN_MANGSORSA_INDRAPURA_1692", "NAMED_UNBOUND", "sulthan mangsorsa (haar broeder)", "Indrapura", "1692", [ev("8496", "0077", 22, 26)],
      "Saudara Radja Parampoan 1692, hadir di Padang. Tidak ditautkan dengan 'Radja Manorssa' 1705 atau pemegang Mangsor lain.", "INDRAPURA"),
    H("H:PANGLIMA_RADJA_SUAMI_1692", "NAMED_UNBOUND", "panglima Radja (syn vrouw radja parampoan)", "Padang", "1692", [ev("8496", "0077", 22, 23)],
      "Panglima Radja yang beristrikan Radja Parampoan 1692. Tidak ditautkan dengan H:PANGLIMA_RADJA_PADANG_1691 atau pemegang lain.", "PADANG"),
]


def K(eid, a, b, rel, term, evd, conf, cav):
    return {"edge_id": eid, "from_id": a, "to_id": b, "relation_type": rel, "attested_by_source": True, "confidence": conf, "kin_term_source": term,
            "quote": evd["quote"], "locator": evd["locator"], "interpretation_caveat": cav}


KIN = [
    K("K:PARAMPOAN_1710_JANDA_RADJA_ALAM", "H:PANGLIMA_RADJA_ALAM_ALMARHUM_1710", "H:RADJA_PARAMPOAN_PAUH_1710_1711", "MARRIAGE_ALLIANCE", "wed:",
      ev("8501", "0211", 13, 14, "radja parampouan wed: van den gew: panglima radja alam"), "HIGH", "'wed:' = weduwe (janda), disebut sebagai penanda kerabat pada judul surat; bacaan mesin."),
    K("K:PARAMPOAN_1710_AYAH", "H:AYAH_RADJA_PARAMPOAN_PANGLIMA_1710", "H:RADJA_PARAMPOAN_PAUH_1710_1711", "PARENT_CHILD", "vader",
      ev("8501", "0265", 27, 28, "den ouden overleden panglima (vader van radja parampoean)"), "MEDIUM", "'vader' = bahasa penulis Belanda; tuturan sengketa, bukan silsilah resmi; garis keturunan tidak dinyatakan."),
    K("K:PARAMPOAN_1711_SAUDARA_TICOU", "H:PANGLIMA_TICOU_SAUDARA_1711", "H:RADJA_PARAMPOAN_PAUH_1710_1711", "SIBLING", "broeder",
      ev("8502", "0191", 11, 12, "panglima ticon, gewesen broeder van gedagt radja Parampouang"), "MEDIUM", "'broeder' = saudara laki-laki; saudara kandung atau satu garis tidak dinyatakan."),
    K("K:PARAMPOAN_1711_ANAK_SAUDARA", "H:RADJA_PARAMPOAN_PAUH_1710_1711", "H:RADJA_PASSISIR_BARAT_ANAK_SAUDARA_1711", "OTHER", "broeders kind",
      ev("8502", "0191", 6, 6, "radja passisir barat, haar broeders kind"), "MEDIUM", "'broeders kind' = anak saudara laki-lakinya; bukan UNCLE_NEPHEW karena istilah tunggal dan tanpa korroborasi kedua."),
    K("K:PARAMPOAN_1692_SAUDARA_MANGSORSA", "H:SULTAN_MANGSORSA_INDRAPURA_1692", "H:RADJA_PARAMPOAN_AYERHAJI_1692", "SIBLING", "broeder",
      ev("8496", "0077", 22, 26, None), "MEDIUM", "'haar broeder' dalam teks bercampur catatan pinggir; jenis saudara tidak dinyatakan."),
    K("K:PARAMPOAN_1692_SUAMI_PANGLIMA_RADJA", "H:PANGLIMA_RADJA_SUAMI_1692", "H:RADJA_PARAMPOAN_AYERHAJI_1692", "MARRIAGE_ALLIANCE", "syn vrouw",
      ev("8496", "0077", 22, 23, "panglima Radja syn vrouw radja parampoan"), "HIGH", "'syn vrouw' = istrinya; satu kutipan."),
]

GLOSS = {"date": "2026-12-12", "status": "HYPOTHESIS_RESEARCHER",
         "gloss": "Parampoan = Raja Perempuan (pernyataan peneliti). Hipotesis peneliti: pemegang gelar dapat bertindak sebagai sultanah, baik di Pauh maupun di Indrapura; bukti pendukung: menulis kepada saudaranya Sultan Mangsorsa (1692), pemegang bersama dua orang sebagai wali Radja Passisir muda (1707), menggugat hak sawah di Pauh (1710), penjamin (borge) bagi negeri bawahannya dan ikut menyurat bersama Panglima (1712-1713), disapa 'hare Hooghijt' (1713). Bukti belum membuktikan kekuasaan mandiri atas negeri; dalam semua halaman ada panglima laki-laki yang berkuasa."}
TL_NOTE_ADD = (f" {MARK} Atestasi: GM 1688, 1697; HTR 1692, 1705, 1707, 1710-1713, 1717 (lihat holder). Radja Sarampoang (8366_0121, 1695) = salah baca HTR untuk Parampoan (peneliti). "
               "Pemegang berganti (istri, ibu, putri, janda, dua serentak); tidak ada satu orang yang berkesinambungan.")


def apply_seed(raw):
    seed = json.loads(raw)
    for t in seed["title_lines"]:
        if t["title_line_id"] == TL:
            t["note"] = t["note"].replace(" Garis gelar ini hanya memuat satu atestasi.", "").split(f" {MARK}")[0] + TL_NOTE_ADD
            t["researcher_gloss"] = dict(GLOSS)
            t["source_forms"] = sorted(set(t["source_forms"]) | {"Radja Parampoan", "Radja Parampoang", "Radja Parampouan", "Radja Parampoean", "Radja Parampoetan"})
    mine = {h["holder_id"] for h in HOLDERS}
    clash = {h["holder_id"] for h in seed["holders"] if h["holder_id"] in mine and MARK not in (h.get("note") or "")}
    assert not clash, clash
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine] + [dict(h) for h in HOLDERS]
    seed["holders"].sort(key=lambda h: h["holder_id"])
    kids = {k["edge_id"] for k in KIN}
    seed["kin_edges"] = [k for k in seed["kin_edges"] if k["edge_id"] not in kids] + [dict(k) for k in KIN]
    seed["kin_edges"].sort(key=lambda k: k["edge_id"])
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply_seed(raw)
    errs = S.validate(json.loads(out))
    assert not errs, errs[:6]
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    d = json.loads(out)
    print("holders:", len(d["holders"]), "| kin:", len(d["kin_edges"]), "| links:", len(d["holder_links"]), "| title_lines:", len(d["title_lines"]))
