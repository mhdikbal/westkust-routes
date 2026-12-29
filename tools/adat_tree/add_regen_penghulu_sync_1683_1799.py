"""Sinkronisasi simpul pemegang kunci Regen x Penghulu (1683-1799) & Rantau Timur ke adat_tree_seed.json.

Prinsip:
- Gelar != nama personal; seluruh pemegang baru berstatus `UNRESOLVED`.
- Tidak menambah `kin_edges` baru dan tidak melakukan penyatuan identitas lintas tahun.
- Kutipan diverifikasi verbatim terhadap berkas sumber lokal sebelum menulis seed.
- Idempoten: .venv/bin/python -B tools/adat_tree/add_regen_penghulu_sync_1683_1799.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[regen_penghulu_sync_1683_1799]"

HTR_8589_0076 = "data/research/htr_extracts/NL-HaNA_1.04.02_8589_0076.txt"
HTR_8490_0346 = "data/research/htr_extracts/NL-HaNA_1.04.02_8490_0346.txt"
HTR_8503_0020 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0020.txt"
HTR_8526_0080 = "data/research/htr_extracts/NL-HaNA_1.04.02_8526_0080.txt"
HTR_8553_0174 = "data/research/htr_extracts/NL-HaNA_1.04.02_8553_0174.txt"
HTR_8564_0133 = "data/research/htr_extracts/NL-HaNA_1.04.02_8564_0133.txt"
GM_08 = "docs/GM/GLOBALISE/GM_8.txt"
NETSCHER_1881 = "docs/Padang in het laatst der XVIIIe.md"


def ev(f, a, b, vol, q):
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(hid, kind, form, place, period, title, polity, evidence, note):
    return {
        "holder_id": hid,
        "holder_kind": kind,
        "identity_status": "UNRESOLVED",
        "period": period,
        "place_hint": place,
        "source_form": form,
        "title_line_id": title,
        "polity": polity,
        "evidence": evidence,
        "note": f"{MARK} {note}",
    }


HOLDERS = [
    H(
        "H:DATO_BENDAHARA_PATAPAHAN_1683",
        "TITLED_AT_TIME",
        "den dato bhandara tot patapahan (1683)",
        "Patapahan (Siak-Kampar)",
        "1683",
        "TITLE:BENDAHARA",
        "MINANGKABAU",
        [ev(HTR_8589_0076, 11, 14, "NA8589", "te brengen met den dato bhandara als gebieder aldaer onder en van hoger afkomst dan paducca Radja magt hebbende")],
        "Penguasa Patapahan pada jalur Rantau Timur (1683) yang menolak surat Johor dan hanya melapor kepada penguasa Pagaruyung.",
    ),
    H(
        "H:NACHODA_INTCHE_ALAM_AIR_HAJI_1685",
        "NAMED_UNBOUND",
        "nachoda Jntche alam onder den naam van radia aijerhadje + 4 mantrijs (1685)",
        "Air Haji",
        "1685",
        None,
        "BANDAR_X",
        [ev(HTR_8490_0346, 6, 8, "NA8490", "daar als radia overtestellen, nachoda Jntche alam onder denaam. van radia aijerhadje, en hem 4. mantrijs toegevoeght")],
        "Diangkat atas usul Banda Sapuluah dan Sultan Indrapura dengan persetujuan Komisaris Laurens Pit pada 1685 sebagai Radja Air Haji bersama empat mantri.",
    ),
    H(
        "H:SOUTAN_TJAJA_LADING_PAINAN_1712",
        "TITLED_AT_TIME",
        "soutantjajalading hooft regent in de pijnang (1712)",
        "Painan",
        "1712",
        "TITLE:REGENT",
        "MINANGKABAU",
        [ev(HTR_8503_0020, 37, 44, "NA8503", "soutantjajaladingwesen hooft regent in de pijnang genaamd")],
        "Diangkat pada 1712 sebagai hoofdregent di Painan dengan alasan kerabat terdekat (uijt hoofde de naaste) almarhum Sultan Samporna.",
    ),
    H(
        "H:PRINS_BAGENDA_RADJA_ALAM_PAGARUYUNG_1726",
        "NAMED_UNBOUND",
        "Prins Bagenda Radja Alam als affgezant van Jang Depertuan Pagaruyung (1726)",
        "Pagaruyung",
        "1726",
        None,
        "MINANGKABAU",
        [ev(HTR_8526_0080, 18, 21, "NA8526", "minang cabosen vol den Prins Bagenda Radja Alam als affgezant van den minang Cabosen vorst Jang Depertuam")],
        "Utusan resmi Jang Depertuan Pagaruyung ke Benteng Padang pada 25 November 1726; berbeda tempat dan jabatan dari Panglima Balaimansiang Padang.",
    ),
    H(
        "H:RADJA_PARAMPOAN_PADANG_1726",
        "TITLED_AT_TIME",
        "Radja Parampoan, weduwe van den vorige Padangse panglima (1726)",
        "Padang (terkait koalisi penghulu Pauh)",
        "1726",
        "TITLE:RADJA_PARAMPOWAN",
        "PADANG",
        [ev(GM_08, 2197, 2201, "GM08", "Radja Parampoan, weduwe van den vorige Padangse panglima, den gesaghebber")],
        "Atestasi korpus cetak GM VIII hlm. 50 (sejajar catatan harian Padang 22 Jan 1726, NA 8515_0379): melapor secara rahasia kepada Gezaghebber Buyk mengenai rapat malam Panglima Diradja dan Dathu Bandhara di tengah mobilisasi penghulu Pauh (uytgewekene Pauwse pongoulous). Gelar multi-pemegang; tidak disamakan dengan pemegang 1710-1711 maupun Indrapura.",
    ),
    H(
        "H:RADJA_ADIEL_RADJA_KITJIK_SALIDO_1752",
        "COLLECTIVE_SPEAKER",
        "radja Adiel en radja Kitjik (vacante Ponghouls plaatsen in't rijk van Sillida, 1751-1752)",
        "Sillida",
        "1752",
        None,
        "BANDAR_X",
        [ev(HTR_8553_0174, 8, 12, "NA8553", "van radja Adiel en radja Kitjik vacant ge= raakte Ponghouls plaatsen in’t rijk van Sillida")],
        "Dua kursi penghulu Salido yang lowong karena wafatnya Radja Adiel dan Radja Kitjik; dewan mencari dua pengganti yang dinilai bequame subjecten.",
    ),
    H(
        "H:PANGLIMA_SIRI_NARA_SALIDO_1759",
        "TITLED_AT_TIME",
        "Panglima siri Nara en de agt Panghoeloe tot Salida (1759)",
        "Sillida",
        "1759",
        "TITLE:SIRY_NARA",
        "BANDAR_X",
        [ev(HTR_8564_0133, 8, 10, "NA8564", "gesz: door, den Langlima siri Nara en de agt Panghoeloe tot Salida aan")],
        "Panglima Siri Nara bersama delapan penghulu Salido menulis surat ke Batavia pada 10 Mei 1759 memohon pemulangan elite Salido dari Sungai Pagu.",
    ),
    H(
        "H:DATOE_MOEDA_BANDAHARA_HITAM_SUNGAI_PAGU_1759",
        "COLLECTIVE_SPEAKER",
        "Datoe Moeda, Bandahara Hitam en de Huijstrouw van Radja Alam in Soengi Pagoe (1759)",
        "Sungai Pagu",
        "1759",
        None,
        "SUNGAI_PAGU",
        [ev(HTR_8564_0133, 27, 29, "NA8564", "dat Datoe Moeda en den Bandahara Hitam mitsg=s de Huijstrouw van Radja Alam weederom tot salida mogen te rug gesonden")],
        "Elite Salido dan lingkaran keluarga Radja Alam yang menetap di pengasingan Sungai Pagu pada 1759 menurut permohonan Panglima Siri Nara dan 8 penghulu Salido.",
    ),
    H(
        "H:PANGLIMA_RADJA_DJALIL_PADANG_1781_1782",
        "TITLED_AT_TIME",
        "Panglima of Koning van Padang, Radja Djalil (1781-1782)",
        "Padang",
        "1781-1782",
        "TITLE:PANGLIMA_RADJA_PADANG",
        "PADANG",
        [ev(NETSCHER_1881, 1000, 1002, "LIT-NETSCHER1881", "verscheen de Panglima of Koning van Padang, Ra- //dja Djalil")],
        "Panglima atau raja pribumi Padang pada masa penyerahan Padang kepada Inggris (1781) menurut rekaman Netscher (1881).",
    ),
    H(
        "H:TENGKU_BENDAHARA_RADJA_DJOHAN_PADANG_1781",
        "TITLED_AT_TIME",
        "hoofd-Panghoeloe of Regent Radja Djohan (Padang & Pauh, 1781-1785)",
        "Padang",
        "1781-1785",
        "TITLE:REGENT",
        "PADANG",
        [ev(NETSCHER_1881, 1518, 1520, "LIT-NETSCHER1881", "door het Engelsche bestuur aan- gestelden panglima of hoofdregent van Padang, Radja Djohan")],
        "Hoofd-panghoeloe Pauh yang pada masa pendudukan Inggris diangkat menjadi panglima/hoofdregent Padang sebelum ditangkap ke Batavia pada November 1785.",
    ),
    H(
        "H:PANGLIMA_RADJA_DI_ILIR_PADANG_1793",
        "TITLED_AT_TIME",
        "panglima (hoofdregent) Radja di Ilir & panghoeloe's der XIII Kota's (1793)",
        "Padang",
        "1793",
        "TITLE:REGENT",
        "PADANG",
        [ev(NETSCHER_1881, 3574, 3579, "LIT-NETSCHER1881", "panglima (hoofdregent) Radja di llir, in den avond van 6 December een briefje had")],
        "Panglima/hoofdregent Padang pada Desember 1793 ketika Padang diduduki Prancis, disertai sengketa dengan para penghulu XIII Kota menurut Netscher (1881).",
    ),
]


def _verify_verbatim():
    for h in HOLDERS:
        for e in h["evidence"]:
            loc = e["locator"]
            fp = ROOT / loc["file"]
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            chunk = " ".join(
                l.split("\t", 1)[-1].strip() if "\t" in l else l.strip()
                for l in lines[loc["line_start"] - 1 : loc["line_end"]]
            )
            q_norm = " ".join(e["quote"].split())
            c_norm = " ".join(chunk.split())
            if q_norm not in c_norm:
                raise AssertionError(f"Kutipan tidak cocok verbatim untuk {h['holder_id']} di {loc['file']}:{loc['line_start']}-{loc['line_end']}\n  quote: {q_norm}\n  chunk: {c_norm}")


def main():
    _verify_verbatim()
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    by_id = {h["holder_id"]: i for i, h in enumerate(seed["holders"])}
    added = updated = 0
    for h in HOLDERS:
        if h["holder_id"] in by_id:
            seed["holders"][by_id[h["holder_id"]]] = h
            updated += 1
        else:
            seed["holders"].append(h)
            added += 1
    seed["holders"].sort(key=lambda h: h["holder_id"])
    errs = S.validate(seed)
    if errs:
        raise SystemExit("Schema validation failed:\n" + "\n".join(errs))
    SEED.write_text(S.canonical_dumps(seed), encoding="utf-8")
    print(f"OK: added={added}, updated={updated}, total_holders={len(seed['holders'])}, kin_edges={len(seed['kin_edges'])}")


if __name__ == "__main__":
    main()
