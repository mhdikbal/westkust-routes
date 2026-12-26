"""Pemodelan 8 Simpul Darek Inti, Penyangga (XIII Koto, V Koto, Kerinci, Danau), & Suku (1668-1780).

Prinsip:
- Gelar != nama personal; seluruh pemegang baru berstatus `UNRESOLVED`.
- Kutipan diverifikasi verbatim terhadap berkas lokal (mengupas awalan `L<n>\t`).
- Idempoten: python3 -B tools/adat_tree/add_darek_core_1670_1780.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[darek_core_1670_1780]"

HTR_7936_0012 = "data/research/htr_extracts/7936_0012.txt"
HTR_8083_0415 = "data/research/htr_extracts/8083_0415.txt"
HTR_8083_0487 = "data/research/htr_extracts/8083_0487.txt"
HTR_8368_0186 = "data/research/htr_extracts/8368_0186.txt"
HTR_8368_0448 = "data/research/htr_extracts/8368_0448.txt"
HTR_8436_0667 = "data/research/htr_extracts/8436_0667.txt"
HTR_8539_0302 = "data/research/htr_extracts/8539_0302.txt"
HTR_8545_0131 = "data/research/htr_extracts/8545_0131.txt"
CD2_FILE = "docs/CD/CD2.md"
GM6_FILE = "docs/GM/GeneraleMissiven_6.md"
GM7_FILE = "docs/GM/GeneraleMissiven_7.md"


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
    H(
        "H:12_DEPAUS_CORINCIEN_1668",
        "COLLECTIVE_SPEAKER",
        "de 12 depaus off outsten van Corincien (1668)",
        "Kerinci",
        "1668",
        None,
        [ev(CD2_FILE, 18629, 18633, "CD2", "met de 12 depaus 4) off outsten van Corincien")],
        "Dewan 12 depati/tetua Kerinci yang mengikat perjanjian pemasaran emas ke Manjuta bersama Radja Adil dan tommagon Katip Moeda (1668).",
    ),
    H(
        "H:TOMMAGON_KATIP_MOEDA_1668",
        "NAMED_UNBOUND",
        "tommagon Katip Moeda (dienaer van d'E. Comp. & Maningcabousen Coninx, 1668)",
        "Kerinci",
        "1668",
        None,
        [ev(CD2_FILE, 18650, 18653, "CD2", "sweeren de 12 outsten van Corencien in ’t bijwesen van radja Adil ende 18 mentris van Majutta, 3) aen den tommagon Katip Moeda,")],
        "Utusan ganda VOC dan Raja Minangkabau yang menandatangani kontrak emas Kerinci–Manjuta (1668).",
    ),
    H(
        "H:TOUAN_KALI_MAHAMEDSA_PADANG_GANTING_1702",
        "NAMED_UNBOUND",
        "Touan kali machamedsa ende ponglous lima jangs in de negorije padang ganting (1702)",
        "Padang Ganting",
        "1702",
        None,
        [ev(HTR_8368_0448, 18, 22, "NA8368", "desen brieff van Touan kali machamedsa ende ponglous lima jangs in de negorije padang ganting,")],
        "[HTR_UNCHECKED] Pemimpin keagamaan & penghulu Padang Ganting (26 Jul 1702) yang merumuskan kesetaraan kuasa (een gelijck gesag) antara raja darat dan Panglima pesisir.",
    ),
    H(
        "H:RADJA_SOUCCO_AMPAT_SONGI_PAGOU_1702",
        "NAMED_UNBOUND",
        "radja soucco ampat & 4 geslagten (Maleijo, Panij, Tigalaras, Campij, 1702)",
        "Sungai Pagu",
        "1702",
        None,
        [ev(HTR_8368_0186, 15, 21, "NA8368", "is Malim Samporna alam. in songij pagou en de gemagtigdens van ons vande geslagten maleijo Cattip alam mede in songij pagou; en die van panij sulthan")],
        "[HTR_UNCHECKED] Korespondensi Sungai Pagu kepada Panglima & 8 penghulu Salido (5 Feb 1702) dengan wakil empat suku: Maleijo, Panij, Tigalaras, dan Campij.",
    ),
    H(
        "H:AFGESANTEN_SOUROUASSA_SONGITARAP_1707",
        "COLLECTIVE_SPEAKER",
        "de affgesanten van de Huijsen Sourouassa en Songitarap (1707)",
        "Suruaso",
        "1707",
        None,
        [ev(HTR_7936_0012, 20, 22, "NA7936", "ten van de Huijsen Sourouassa en Songitarap. in de maand Augt:")],
        "[HTR_UNCHECKED] Delegasi resmi bersama Rumah Suruaso dan Sungai Tarab ke Padang pada Agustus 1707.",
    ),
    H(
        "H:RADJA_MANGHOUSY_TANNA_MERA_1710",
        "NAMED_UNBOUND",
        "Radja Manghousy, hoofdregent van Tanna Mera (koalisi V Koto–Tiku–Pariaman, 1710)",
        "V Koto",
        "1710",
        None,
        [ev(GM6_FILE, 38596, 38600, "GM06", "aangeset door het goede officie van Radja Manghousy, hoofdregent van Tanna Mera,")],
        "Kepala regent Tanah Merah yang menghimpun kembali Pariaman, Tiku, Lima Koto (Limacotta), Sunur, Bintongan Tinggi, dan Ulakan ke bawah VOC.",
    ),
    H(
        "H:DATO_BHANDARA_PRIANGAN_1715",
        "NAMED_UNBOUND",
        "dato bhandara van priangan (bevorens nooijt afgeweest, 1715)",
        "Suruaso",
        "1715",
        None,
        [ev(HTR_8083_0415, 55, 58, "NA8083", "vandara van Tongi trapenden dato bhandara van priangan bevorensnooijt afgeweest")],
        "[HTR_UNCHECKED] Delegasi perdana Dato Bandhara dari Pariangan (bersama putra Bandhara Sungai Tarab dan kemenakan Poeteij) ke Padang pada Feb 1715.",
    ),
    H(
        "H:SULTAN_GAGARALAM_RADJA_SEEROEASSA_1715",
        "NAMED_UNBOUND",
        "Sultans radja gagaralam & prince radja seeroeassa (1715)",
        "Suruaso",
        "1715",
        None,
        [ev(HTR_8083_0487, 43, 45, "NA8083", "E: Comp: aan d’ eene zijde enden Sultans radja gagaralam den prince radja seeroeassa,")],
        "[HTR_UNCHECKED] Perjanjian 3 Desember 1715 antara VOC dan Sultan Raja Gagar Alam bersama Pangeran Raja Suruaso serta para pembesar gunung.",
    ),
    H(
        "H:REGENTEN_TICOU_JAMBAK_1725",
        "COLLECTIVE_SPEAKER",
        "de regenten van Ticou & die van Jambak (sengketa pasar Masang, 1725)",
        "Tiku",
        "1725",
        None,
        [ev(GM7_FILE, 31341, 31345, "GM07", "seker hevig verschil tusschen de regenten van Ticou onder den anderen ont- staen soo wegens het oprigten van een bazaar tot Massang ^) ten eynde de nagelegene berg volkeren aldaer ten handel aan te locken als over het afsetten van een wilde buffelsjagt, de welke die van Jambak niet hadden willen gedogen.")],
        "Sengketa para regen Tiku terkait pembangunan pasar di Masang untuk menarik penduduk gunung dan penolakan Suku Jambak atas perburuan kerbau liar (1725).",
    ),
    H(
        "H:OULARGADAN_TIGABLAS_COTTA_1740",
        "NAMED_UNBOUND",
        "Oulargadan van tigablas Cotta (1740)",
        "XIII Koto",
        "1740",
        None,
        [ev(HTR_8539_0302, 38, 40, "NA8539", "Wijdert maakte den heer Commandeur bekend, dat er twee gualijent in name Oulargadan van tigablas Cotta en Orang Caijo Niole van baijang,")],
        "[HTR_UNCHECKED] Tokoh asal XIII Koto ('tigablas Cotta') yang tercatat dalam sidang Politie Padang 4 Juni 1739 / 14 Jan 1740.",
    ),
    H(
        "H:PONGHOULS_13_COTTAS_1740S",
        "COLLECTIVE_SPEAKER",
        "Ponghouls van de 13 Cottas (korespondensi kapuk Indrapura–Batang Kapas)",
        "XIII Koto",
        "1740",
        None,
        [ev(HTR_8436_0667, 13, 15, "NA8436", "een van de Ponghouls van de 13 Cottas /: die hier zijn:/ mij zeggen dat het van een van zijn kinderen is,")],
        "[HTR_UNCHECKED] Penghulu XIII Koto yang memediasi perkara 7 pikol kapuk asal Indrapura yang tertahan di Batang Kapas.",
    ),
    H(
        "H:MENTRIE_CADSA_BATIPOE_LIMOKAUM_1743",
        "NAMED_UNBOUND",
        "mentrie cadsa, als wackiel van balipoe, en limo Caum (1743)",
        "Limo Kaum",
        "1743",
        None,
        [ev(HTR_8545_0131, 32, 34, "NA8545", "ontfangen haar brieff door mentrie cadsa, als wackiel van balipoe, en limo Caum alhier aangebragt.")],
        "[HTR_UNCHECKED] Utusan gabungan Batipuah ('balipoe') dan Limo Kaum ke Padang pada 27 Feb 1743 untuk menjemput Prins Radja Alam.",
    ),
]


def verify_verbatim():
    cache = {}
    for h in HOLDERS:
        for e in h["evidence"]:
            loc = e["locator"]
            fp = ROOT / loc["file"]
            if fp not in cache:
                cache[fp] = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = cache[fp]
            a, b = max(1, loc["line_start"]), min(len(lines), loc["line_end"])
            stripped = [re.sub(r"^L\d+\t", "", ln) for ln in lines[a - 1 : b]]
            chunk = " ".join(" ".join(stripped).split())
            q = " ".join(e["quote"].split())
            if q not in chunk:
                raise AssertionError(
                    f"Verbatim mismatch in {h['holder_id']} ({loc['file']}:{a}-{b})\n"
                    f"  quote: {q}\n  chunk: {chunk}"
                )


def main():
    verify_verbatim()
    doc = json.loads(SEED.read_text(encoding="utf-8"))
    by_id = {h["holder_id"]: h for h in doc["holders"]}
    added = 0
    updated = 0
    for h in HOLDERS:
        if h["holder_id"] in by_id:
            by_id[h["holder_id"]] = h
            updated += 1
        else:
            by_id[h["holder_id"]] = h
            added += 1
    doc["holders"] = sorted(by_id.values(), key=lambda x: x["holder_id"])
    SEED.write_text(S.canonical_dumps(doc), encoding="utf-8")
    print(f"add_darek_core_1670_1780: added={added}, updated={updated}, total={len(doc['holders'])}")


if __name__ == "__main__":
    main()
