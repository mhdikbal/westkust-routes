"""Integrasi temuan paksi Pesisir Selatan (2026) ke Ranji 3D:
1. Standardisasi label kanonis 'Sri Nara' pada TITLE:SIRY_NARA & PLACE:REVIER_PAGO (dengan glosa filologis bahwa 'Mamma' pada DR1673 L8420 adalah transkripsi VOC untuk 'Mamak', bukan nama diri).
2. Pembaruan & penambahan pemegang pada koridor Salido–Painan–Banda Sapuluah–Indrapura:
   - H:RADJA_PINTU_LANGIT_SILLIDA_1687 (substituut by onderstelling dari Sri Nara, NA 8492_0239 & 8496_0224)
   - H:SIRI_NARA_ORANCAIJA_BALEIJ_1687 (homonim utara 24 Jun 1687, NA 7619_0355 — dipisah tegas dari TITLE:SIRY_NARA Salido)
   - H:RADJA_CARBOU_CINGKUK_KREDIT_1762 (kesinambungan gelar Radja Carbouw di daftar kredit Pulau Cingkuk 18 Apr 1762, NA 6855_0613)
   - H:RADJA_PARAMPOAN_AIRBANGIS_BORGE_1713 (penjamin 'als borge voor ons' atas poros Air Bangis 22 Mar 1713, NA 8504_0139)
3. Pengayaan bukti pada H:RADJA_CARBOU_PAINAN_1687, H:DATON_SIRI_NARA_SILLIDA_1687, H:RADJA_PARAMPOAN_AYERHAJI_1692, dan H:ACHMETCHIA_SEAL_1667.

Idempoten: python3 -B tools/adat_tree/add_pesisir_selatan_paksi_findings_2026.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[PaksiSelatan2026]"

_FILE_CACHE = {}


def _nz(s):
    return re.sub(r"\s+", "", s).lower()


def _lines(rel):
    if rel not in _FILE_CACHE:
        _FILE_CACHE[rel] = (ROOT / rel).read_text(encoding="utf-8").split("\n")
    return _FILE_CACHE[rel]


def _loc(volume, rel, quote):
    lines = _lines(rel)
    q = _nz(quote)
    matches = [n for n, line in enumerate(lines, 1) if q in _nz(line)]
    assert len(matches) == 1, f"Kutipan harus tepat satu baris di {rel}: {quote!r} -> {matches}"
    return {"file": rel, "line_start": matches[0], "line_end": matches[0], "volume": volume}


def _ev_single(volume, rel, quote):
    return {"quote": quote, "locator": _loc(volume, rel, quote)}


def _ev_htr_lines(volume, rel, l_start, l_end, quote):
    lines = _lines(rel)
    rows = {}
    for i, ln in enumerate(lines, 1):
        m = re.match(r"L(\d+)\t(.*)", ln)
        if m:
            rows[int(m.group(1))] = (i, m.group(2))
    seg = " ".join(rows[n][1] for n in range(l_start, l_end + 1))
    assert _nz(quote) in _nz(seg), f"Kutipan HTR tidak cocok di {rel} L{l_start}-L{l_end}: {quote!r}"
    return {
        "quote": quote,
        "locator": {
            "volume": volume,
            "file": rel,
            "line_start": rows[l_start][0],
            "line_end": rows[l_end][0],
        },
    }


def _append_unique_ev(ev_list, new_ev):
    seen = {(e["locator"]["file"], e["locator"]["line_start"], _nz(e["quote"])) for e in ev_list}
    key = (new_ev["locator"]["file"], new_ev["locator"]["line_start"], _nz(new_ev["quote"]))
    if key not in seen:
        ev_list.append(new_ev)


def new_holders():
    return [
        {
            "holder_id": "H:RADJA_PINTU_LANGIT_SILLIDA_1687",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Sillida",
            "polity": "BANDAR_X",
            "source_form": "radja pinto langit (substituut panglima)",
            "title_line_id": None,
            "evidence": [
                _ev_htr_lines(
                    "NA8492",
                    "data/research/htr_extracts/NL-HaNA_1.04.02_8492_0239.txt",
                    13,
                    17,
                    "substit panglima desselfs neest radja pinto langit",
                ),
                _ev_htr_lines(
                    "NA8496",
                    "data/research/htr_extracts/NL-HaNA_1.04.02_8496_0224.txt",
                    15,
                    16,
                    "aan eenen pintoelangit, in plaats van siri narra by onderstelling, en niet absoluijt",
                ),
            ],
            "note": (
                f"{MARK} HTR_UNCHECKED (BELUM_DIPERIKSA_CITRA_NA). Kemenakan ('neeff') Panglima Sri Nara yang diangkat VOC pada 24 Jun 1687 "
                "sebagai pengganti sementara ('als substit panglima') selama pamannya hidup karena Sri Nara sudah renta ('oudman, en alkinds'). "
                "NA 8496_0224 (5 Mei 1692) menegaskan mandat itu bersifat bersyarat ('by onderstelling, en niet absoluijt')."
            ),
        },
        {
            "holder_id": "H:SIRI_NARA_ORANCAIJA_BALEIJ_1687",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1687",
            "place_hint": "Baros",
            "polity": "OTHER",
            "source_form": "sirij narra (in plaats van sijn vader)",
            "title_line_id": None,
            "evidence": [
                _ev_htr_lines(
                    "NA7619",
                    "data/research/htr_extracts/NL-HaNA_1.04.02_7619_0355.txt",
                    62,
                    65,
                    "dtaenstelling van sirij narra inplaets van sijn vader",
                ),
            ],
            "note": (
                f"{MARK} HTR_UNCHECKED (BELUM_DIPERIKSA_CITRA_NA). Homonim pesisir utara (surat 24 Jun 1687 di jalur Baros/Koto Lama) yang diusulkan "
                "menggantikan ayahnya; dipisah tegas dan tidak ditautkan ke TITLE:SIRY_NARA maupun Panglima Sri Nara Salido (NA 8492_0239)."
            ),
        },
        {
            "holder_id": "H:RADJA_CARBOU_CINGKUK_KREDIT_1762",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1762",
            "place_hint": "Painan / Pulau Cingkuk",
            "polity": "OTHER",
            "source_form": "Radja Carbouw",
            "title_line_id": "TITLE:RADJA_CARBOU",
            "evidence": [
                {
                    "quote": "Radja Carbouw",
                    "locator": {
                        "volume": "NA6855",
                        "file": "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_6855_0613.txt",
                        "line_start": 41,
                        "line_end": 41,
                    },
                },
            ],
            "note": (
                f"{MARK} HTR_UNCHECKED (BELUM_DIPERIKSA_CITRA_NA). Daftar piutang/kredit komisi Pulau Cingkuk tertanggal 18 Apr 1762 mencatat "
                "nama gelar 'Radja Carbouw' dengan pos 21.13.14 bersama D' konining van Zillida dan D' Koning van Troujang; tidak disamakan dengan pemegang abad ke-17."
            ),
        },
        {
            "holder_id": "H:RADJA_PARAMPOAN_AIRBANGIS_BORGE_1713",
            "holder_kind": "TITLED_AT_TIME",
            "identity_status": "UNRESOLVED",
            "period": "1713",
            "place_hint": "Padang / Air Bangis",
            "polity": "PADANG",
            "source_form": "onse ponglou radja parampouan (als borge voor ons)",
            "title_line_id": "TITLE:RADJA_PARAMPOWAN",
            "evidence": [
                _ev_htr_lines(
                    "NA8504",
                    "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0139.txt",
                    18,
                    24,
                    "onse ponglou radja parampouan, als borge voor ons",
                ),
            ],
            "note": (
                f"{MARK} HTR_UNCHECKED (BELUM_DIPERIKSA_CITRA_NA). Surat tertanggal 22 Mar 1713 di poros Air Bangis/utara yang menempatkan "
                "Panglima Radja Padang beserta 'onse ponglou radja parampouan' sebagai penjamin hukum ('als borge voor ons'); dicatat terpisah dari pemegang tahun lain."
            ),
        },
    ]


def apply(raw):
    seed = json.loads(raw)

    # 1. Standardize Sri Nara label & Mamma = Mamak gloss on TITLE:SIRY_NARA
    siri_note_add = (
        f" {MARK} Penulisan kanonis dibakukan menjadi 'Sri Nara'. Kata 'Mamma' pada DR1673 L8420 ('het geslaghte van Mamma Siry Narra') "
        "adalah transkripsi VOC untuk gelar 'Mamak' Minangkabau, bukan nama diri (lihat 'Ziri Narra' L8429 dan 'Siry Narra' L8437 pada surat sama). "
        "Kandidat gejala tradisi lokal: Sjahbandar Dt. St. Sinaro Adun-adun (Darwis Thaib 1965 hlm. 116). Dipisah dari homonim Sirij Narra putra Orancaija Baleij (NA 7619_0355)."
    )
    for t in seed["title_lines"]:
        if t["title_line_id"] == "TITLE:SIRY_NARA":
            t["label"] = "Sri Nara (Siry Nara / Sire Nare / Sierinara)"
            base_note = t["note"].split(f" {MARK}")[0]
            t["note"] = base_note + siri_note_add

    # 2. Update PLACE:REVIER_PAGO prose note (keep verbatim Dutch quote intact)
    for pn in seed.get("place_notes", []):
        if pn.get("place_note_id") == "PLACE:REVIER_PAGO":
            pn["note"] = (
                "Hipotesis peneliti, bukan temuan sumber; tidak pernah CONFIRMED. Ditetapkan atas delegasi peneliti (2026-12-09) mengikuti rekomendasi memo docs/memo-keputusan-pago-dan-ejaan.md; "
                "peneliti dapat membatalkan. Konteks DR1673: keturunan ('geslacht') Sri Nara (tertulis 'Mamma Siry Narra' di L8420 di mana 'Mamma' = Mamak, bukan nama diri) "
                "disebut dari orang gunung di sungai 'Pago' yang pindah ke Sillida, dan pada surat sama Sri Nara disebut pelayan 'Radja Zongipago'. "
                "Sejalan dengan praktik terjemahan 'revier Pagoe' (DR1663 L7019-7020), 'Songy' = sungai, dan saksi independen Vogel (Songy Pagoe)."
            )

    # 3. Enrich existing holders with new verified evidence/notes
    ev_8492_0078_painan = _ev_htr_lines(
        "NA8492",
        "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0078.txt",
        10,
        12,
        "inde pijnang logerende in 't huijs van radja caroou;",
    )
    ev_8492_0078_salido = _ev_htr_lines(
        "NA8492",
        "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0078.txt",
        13,
        13,
        "vertrocken de radjas duackelas nasillida",
    )
    ev_8496_0078 = _ev_htr_lines(
        "NA8496",
        "data/research/htr_extracts/NL-HaNA_1.04.02_8496_0078.txt",
        17,
        20,
        "tot pijt van panglima radja, om gem: radja parampoan op de beschuldinge van den resident boxel, haar huijs soo schandelijk tevisiteeren",
    )

    for h in seed["holders"]:
        hid = h["holder_id"]
        if hid == "H:RADJA_CARBOU_PAINAN_1687":
            _append_unique_ev(h["evidence"], ev_8492_0078_painan)
            if MARK not in (h.get("note") or ""):
                h["note"] = (h.get("note") or "") + f" {MARK} Menjadi tuan rumah rombongan bersenjata Radjas Duachelas (500-600 orang) di Painan pada 20 Jan 1687 (NA 8492_0078)."
        elif hid == "H:DATON_SIRI_NARA_SILLIDA_1687":
            h["evidence"] = [e for e in h["evidence"] if e["locator"]["file"] != "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0078.txt"]
            _append_unique_ev(h["evidence"], ev_8492_0078_salido)
            if MARK not in (h.get("note") or ""):
                h["note"] = (h.get("note") or "") + f" {MARK} Penulisan kanonis: Sri Nara ('Mamma' di DR1673 L8420 = Mamak); rumahnya di Salido menjadi tempat persinggahan terakhir Radjas Duachelas pada 26 Jan 1687 sebelum penyergapan VOC (NA 8492_0078)."
        elif hid == "H:RADJA_PARAMPOAN_AYERHAJI_1692":
            _append_unique_ev(h["evidence"], ev_8496_0078)
            if MARK not in (h.get("note") or ""):
                h["note"] = (h.get("note") or "") + f" {MARK} Menulis pengaduan atas penggeledahan rumahnya oleh Residen Air Haji Joannes Boxel ('vjong beloit' 5 Mei 1692, NA 8496_0078)."
        elif hid == "H:ACHMETCHIA_SEAL_1667":
            if MARK not in (h.get("note") or ""):
                h["note"] = (h.get("note") or "") + (
                    f" {MARK} Pembanding literatur abad ke-19: Marsden (1811:335) & Bickmore (1868:470) mencatat wafatnya 'Sultan Alif' pada tahun 1680 tanpa pewaris langsung "
                    "(bukan tahun 1660-an). Di korpus primer VOC 1660-1691 tidak ditemukan raja bernama Sultan Alif; cap 1667 mencatat Paducca Siry Sulthan Achmet Chia."
                )

    # 4. Upsert new holders safely
    added = new_holders()
    mine = {h["holder_id"] for h in added}
    clash = {h["holder_id"] for h in seed["holders"] if h["holder_id"] in mine and MARK not in (h.get("note") or "")}
    assert not clash, f"Holder ID bentrok: {clash}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine] + added
    seed["holders"].sort(key=lambda h: h["holder_id"])

    errs = S.validate(seed)
    assert not errs, f"Validasi gagal: {errs[:6]}"
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    d = json.loads(out)
    print(f"holders={len(d['holders'])} title_lines={len(d['title_lines'])} kin_edges={len(d['kin_edges'])}")
