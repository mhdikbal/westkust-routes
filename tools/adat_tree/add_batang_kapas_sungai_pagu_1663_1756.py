"""Integrasi pendalaman Batang Kapas (10 Bandar, de voornaemste, de spijskamer van de Zuijd, jalur emas Sungai Pagu),
hierarki penuh 4 Raja x 4 Pongelou 1663 (termasuk Pangulu Kando Marajo & Rajo Koto), dan 4 lapis kesatuan adat
Batang Kapas - Banda Sapuluah - Sungai Pagu (1663-1756) ke Ranji 3D.

Idempoten: python3 -B tools/adat_tree/add_batang_kapas_sungai_pagu_1663_1756.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[BatangKapasSungaiPagu1663-1756]"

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


def _ev(volume, rel, quote):
    return {"quote": quote, "locator": _loc(volume, rel, quote)}


LAPIS_RINGKASAN = (
    "4 lapis pertalian struktural-adat Batang Kapas - Banda Sapuluah - Sungai Pagu: "
    "(1) keempat koning 10 bandar dinyatakan 'afkomstig van de oude songijpagoners' dan mengakui Sungai Pagu sebagai 'vaders' (NA 7612 f.0263; DR1663 L4510-4513); "
    "(2) kawasan Salido hingga Air Haji disebut sebagai 'het geheele gebied van Songipagou' dalam perjanjian 1663 (docs/HetPainanschContract.md L888-890); "
    "(3) jalur adat Tarusan-Salido-Batang Kapas-Bandar nan Sepuluh menuju ranah alam Sungai Pagu serta pola empat unsur (docs/UndangAdatLembagaMinang.md L3607-3627); "
    "(4) wewenang denda yudisial 'Ponglous van songij pago' atas Radjas Duachelas dan Sapoeloeh Boeah Bandar pada 1686 (NA 8492 f.0077), berlanjut ke pembaruan 1755 (CD6 L2028-2030) dan sidang Sapoelouboa Bandhaers 1756 (GM13 L2419-2425)."
)


def build_new_structures():
    return [
        {
            "structure_id": "STRUCT:BATANG_KAPAS",
            "label": "Batang Kapas (de voornaemste 10 Bandar & de spijskamer van de Zuijd)",
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": (
                "Negari paling terkemuka dari 10 Bandar (Sapuluah Buah Banda), lumbung pangan selatan ('de spijskamer van de Zuijd'), "
                "pintu jalur emas Sungai Pagu via Kambang-Batang Kapas, dan kedudukan dua mandataris 1663 (Pangulu Kando Marajo & Rajo Koto)"
            ),
            "note": (
                f"{MARK} Varian korpus 1663: HTR NA 7612 f.0263 mencatat 'batancapas, de voornaemste heeft s vlecken' (bacaan mesin 's' vs '8 vlecken' di DR1663 L4505). "
                "Laporan 11 Mar 1687 (NA 8492 f.0067) menyebut benteng palisade 4 roeden di muara sungai sedalam 7 voet sebagai pintu Sapoeloboabandaers yang dijuluki 'de spijskamer van de Zuijd' (HTR: 'spijstramer'). "
                "Laporan 13 Agu 1687 (NA 7619 f.0536) mencatat emas tambang pedalaman 'Songe pagoe' keluar melalui 'de wegen van cambangen batancapas'. "
                + LAPIS_RINGKASAN
            ),
            "evidence": [
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "batancapas, de voornaemste heeft s vlecken onder sich, en d’andere"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0067.txt", "bandaers heeft gekregen, dewelcke de spijstramer van"),
                _ev("NA7619", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7619_0536.txt", "pagoe, door de wegen van cambangen batancapas"),
            ],
        }
    ]


def enrich_sungai_pagu_structure(existing):
    base_ev = (
        existing["evidence"][0]
        if existing and existing.get("evidence")
        else {"quote": "Songypagouers,", "locator": {"volume": "DR1663", "file": "docs/DR/DR1663.md", "line_start": 4512, "line_end": 4512}}
    )
    ev = [
        base_ev,
        _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "alle afkomstich van de oude songijpagoners, daer van sij oock noch den"),
        _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "Ponglous van songij pago deradjas duachelas en de sapolaboa"),
        _ev("NA7619", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7619_0536.txt", "komen, en het goud uijt de bovenlandse meijnen vanIonge"),
    ]
    return {
        "structure_id": "STRUCT:SUNGAI_PAGU",
        "label": "Sungai Pagu (Songypagou)",
        "gloss_status": "HYPOTHESIS_RESEARCHER",
        "researcher_gloss": "Ranah alam Sungai Pagu — rujukan asal-usul ('oude Songypagouers'/'vaders'), koridor emas, dan otoritas denda adat atas Banda Sapuluah & Batang Kapas",
        "note": f"{MARK} {LAPIS_RINGKASAN}",
        "evidence": ev,
    }


def build_seats():
    return [
        {
            "seat_id": "SEAT:BATANG_KAPAS:KENDE_MARADJA",
            "structure_id": "STRUCT:BATANG_KAPAS",
            "label": "Pongelou Kende Maradja / Kanda Maradja di Batang Kapas (mandataris Palangai)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["pongelou kendemaradja", "Kende Maradje", "Kendie Maradja", "de pongleus kanda maradja", "kanda maradja"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": "Pangulu Kando Marajo (kedudukan penghulu utama di Batang Kapas)",
            "note": (
                f"{MARK} Kursi mandataris di Batang Kapas di bawah Radja Plangey (1663) dan kembali disebut pada krisis 1686 ('kanda maradja', NA 8492 f.0071-0072). "
                "Pemegang 1663 dan 1686 dipisahkan sebagai entitas UNRESOLVED yang berbeda (jarak 23 tahun); kesamaan gelar tidak disimpulkan sebagai satu individu."
            ),
            "evidence": [
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "plangeij, ende heeft onder sich pongelou kendemaradja, resideerende Jn"),
                _ev("DR1663", "docs/DR/DR1663.md", "gecomen waeren ter begeerder plaatse, heeft Kende Maradja, als wel de bestetertale"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0071.txt", "was dat de pongleus kanda maradja orancaija bassaar"),
            ],
        },
        {
            "seat_id": "SEAT:BATANG_KAPAS:RADJA_CONTO",
            "structure_id": "STRUCT:BATANG_KAPAS",
            "label": "Pongelou Radja Conto / Couto di Batang Kapas (mandataris Kambang)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["pongelou radia conto", "pongelou Radja Couto", "Radja Conto"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": "Rajo Koto (kedudukan penghulu di Batang Kapas)",
            "note": (
                f"{MARK} Kursi mandataris di Batang Kapas di bawah Radja Cambang (1663) yang membawahi Radja Mamet di Sillida. "
                "Kehadiran kursi Pangulu Kando Marajo dan Rajo Koto di Batang Kapas memperlihatkan tautan adat Batang Kapas dengan wilayah Sungai Pagu."
            ),
            "evidence": [
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto in batancapas, en radia mamet in sillida woonachtich."),
                _ev("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet,"),
            ],
        },
        {
            "seat_id": "SEAT:BATANG_KAPAS:EMPAT_HOOFDPONGHOULOUS",
            "structure_id": "STRUCT:BATANG_KAPAS",
            "label": "De vier hoofdponghoulous van de negorie Battang Cappas (1755)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["de vier hoofdponghoulous van de negorie Battang Cappas"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": "Empat Hoofdponghoulous Batang Kapas (Dato Cando, Maer-di-radja, Radja Alam, Radja Mangsor)",
            "note": (
                f"{MARK} Empat kepala penghulu Batang Kapas yang memperbarui Acte van Opdracht 1687 pada 9 Feb 1755 di 'groote bale' Batang Kapas (CD6 L2024-2045), "
                "memperlihatkan pola empat unsur di tingkat negari sejalan dengan empat unsur dalam Undang-Undang Adat Lembaga Minangkabau (L3607-3627)."
            ),
            "evidence": [
                _ev("CD6", "docs/CD/CD6.md", "boom, met de vier hoofdponghoulous van de negorie"),
                _ev("CD6", "docs/CD/CD6.md", "Battang Cappas, namens 75) Dato Cando, Maer-di-radja,"),
                _ev("CD6", "docs/CD/CD6.md", "Radja Alam en Radja Mangsor."),
            ],
        },
        {
            "seat_id": "SEAT:SUNGAI_PAGU:PONGLOUS",
            "structure_id": "STRUCT:SUNGAI_PAGU",
            "label": "Ponglous van songij pago (majelis pangulu Sungai Pagu)",
            "designation_kind": "JABATAN_ADAT_BERTEMPAT",
            "individual_identity_claimed": False,
            "source_forms": ["Ponglous van songij pago", "songen Pagoese regenten", "4 hooftregenten van Songy Pagy"],
            "gloss_status": "HYPOTHESIS_RESEARCHER",
            "researcher_gloss": "Para Pangulu Sungai Pagu (otoritas denda adat atas Bandar X & Radjas Duachelas)",
            "note": (
                f"{MARK} Majelis pangulu Sungai Pagu yang menurut surat 2 Des 1686 dari Batang Kapas (NA 8492 f.0077) menjatuhkan denda kepada Radjas Duachelas "
                "dan Sapoeloeh Boeah Bandar ('in een boete gecondemneerd')."
            ),
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "Ponglous van songij pago deradjas duachelas en de sapolaboa"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "bandaers in een boete gecondemneerd, en verdweenen"),
            ],
        },
    ]


def build_struct_edges():
    return [
        {
            "edge_id": "SE:BATANG_KAPAS_BAGIAN_BANDAR_X",
            "kind": "ASAL_USUL_WILAYAH",
            "from_id": "STRUCT:BATANG_KAPAS",
            "to_id": "STRUCT:BANDAR_X",
            "confidence": "HIGH",
            "quote": "batancapas, de voornaemste heeft s vlecken onder sich, en d’andere",
            "locator": _loc("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "batancapas, de voornaemste heeft s vlecken onder sich, en d’andere"),
            "note": f"{MARK} Batang Kapas dinyatakan sebagai negari paling terkemuka ('de voornaemste') di antara sepuluh bandar (NA 7612 f.0263; DR1663 L4505 menulis '8 vlecken').",
        },
        {
            "edge_id": "SE:BATANG_KAPAS_ADAT_SUNGAI_PAGU",
            "kind": "ASAL_USUL_WILAYAH",
            "from_id": "STRUCT:BATANG_KAPAS",
            "to_id": "STRUCT:SUNGAI_PAGU",
            "confidence": "HIGH",
            "quote": "pagoe, door de wegen van cambangen batancapas",
            "locator": _loc("NA7619", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7619_0536.txt", "pagoe, door de wegen van cambangen batancapas"),
            "note": f"{MARK} {LAPIS_RINGKASAN}",
        },
        {
            "edge_id": "SE:SUNGAI_PAGU_DENDA_BANDAR_X",
            "kind": "RANTAU_PENGARUH",
            "from_id": "SEAT:SUNGAI_PAGU:PONGLOUS",
            "to_id": "STRUCT:BANDAR_X",
            "confidence": "HIGH",
            "quote": "bandaers in een boete gecondemneerd, en verdweenen",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "bandaers in een boete gecondemneerd, en verdweenen"),
            "note": f"{MARK} Otoritas yudisial denda adat 'Ponglous van songij pago' atas 'radjas duachelas en de sapolaboa bandaers' yang dilaporkan dari pos Batang Kapas (Des 1686).",
        },
        {
            "edge_id": "SE:RADJA_COUTO_DI_BAWAH_KAMBANG",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663",
            "to_id": "SEAT:BANDAR_X:KAMBANG",
            "confidence": "HIGH",
            "quote": "heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet,",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet,"),
            "note": f"{MARK} Cabang kedua 10 Bandar (1663): Radja Cambang membawahi pongelou Radja Couto / radia conto (glosa peneliti: Rajo Koto) di Batang Kapas.",
        },
        {
            "edge_id": "SE:RADJA_MAMET_DI_BAWAH_COUTO",
            "kind": "MEMBAWAHI",
            "from_id": "H:RADJA_MAMET_SILLIDA_1663",
            "to_id": "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663",
            "confidence": "HIGH",
            "quote": "radia conto in batancapas, en radia mamet in sillida woonachtich.",
            "locator": _loc("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto in batancapas, en radia mamet in sillida woonachtich."),
            "note": f"{MARK} Radja Mamet (tinggal di Sillida) ditempatkan bersama pongelou Radja Couto di bawah Radja Cambang (1663).",
        },
        {
            "edge_id": "SE:DATTO_SATTY_DI_BAWAH_BUNGO_PASANG",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_DATTO_SATTY_LAKITHAN_1663",
            "to_id": "SEAT:BANDAR_X:BUNGO_PASANG",
            "confidence": "HIGH",
            "quote": "heeft onder sich den pongelou Datto Satty, in Lakithan woonachtig, waeronder oock",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Datto Satty, in Lakithan woonachtig, waeronder oock"),
            "note": f"{MARK} Cabang ketiga 10 Bandar (1663): Radja Bonge Passang en Lakithan membawahi pongelou Datto Satty di Lakithan.",
        },
        {
            "edge_id": "SE:SIRE_NARE_DI_BAWAH_DATTO_SATTY",
            "kind": "MEMBAWAHI",
            "from_id": "H:SIRE_NARE_BONGE_PASSANG_1663",
            "to_id": "H:PONGELOU_DATTO_SATTY_LAKITHAN_1663",
            "confidence": "HIGH",
            "quote": "noch staet Dato Sierenare in Sillida, die aldaer wel de vermogenste endoordringenste",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "noch staet Dato Sierenare in Sillida, die aldaer wel de vermogenste endoordringenste"),
            "note": f"{MARK} Dato Sierenare di Sillida dinyatakan berada di bawah pongelou Datto Satty (DR1663 L4522-4524), sembari menjaga daftar pemegang TITLE:SIRY_NARA tetap utuh.",
        },
        {
            "edge_id": "SE:RADJA_INDRA_MOEDA_DI_BAWAH_AIR_HAJI",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_RADJA_INDRA_MOEDA_1663",
            "to_id": "SEAT:BANDAR_X:AIR_HAJI",
            "confidence": "HIGH",
            "quote": "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia"),
            "note": f"{MARK} Cabang keempat 10 Bandar (1663): di bawah Radja Ajerhadgy mengikuti pongelou Radja Indra Moeda.",
        },
        {
            "edge_id": "SE:LILLA_SITTIA_DI_BAWAH_INDRA_MOEDA",
            "kind": "MEMBAWAHI",
            "from_id": "H:RADJA_LILLA_SITTIA_SILLIDA_1663",
            "to_id": "H:PONGELOU_RADJA_INDRA_MOEDA_1663",
            "confidence": "HIGH",
            "quote": "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia"),
            "note": f"{MARK} Radja Lilla Sittia (tinggal di Sillida) mengikuti pongelou Radja Indra Moeda di bawah cabang Air Haji (1663).",
        },
        {
            "edge_id": "SE:TOMBESIE_DI_BAWAH_INDRA_MOEDA",
            "kind": "MEMBAWAHI",
            "from_id": "H:TOMBESIE_SILLIDA_1663",
            "to_id": "H:PONGELOU_RADJA_INDRA_MOEDA_1663",
            "confidence": "HIGH",
            "quote": "en Tombesie, woonende in Sillida. Groenewegen dan, met de gemelte Radja Lille",
            "locator": _loc("DR1663", "docs/DR/DR1663.md", "en Tombesie, woonende in Sillida. Groenewegen dan, met de gemelte Radja Lille"),
            "note": f"{MARK} Tombesie (tinggal di Sillida) mengikuti pongelou Radja Indra Moeda bersama Radja Lilla Sittia di bawah cabang Air Haji (1663).",
        },
        {
            "edge_id": "SE:KENDE_MARADJE_1663_KURSI_BATANG_KAPAS",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_KENDE_MARADJE_1663",
            "to_id": "SEAT:BATANG_KAPAS:KENDE_MARADJA",
            "confidence": "HIGH",
            "quote": "plangeij, ende heeft onder sich pongelou kendemaradja, resideerende Jn",
            "locator": _loc("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "plangeij, ende heeft onder sich pongelou kendemaradja, resideerende Jn"),
            "note": f"{MARK} Menautkan atestasi 1663 ke kursi kedudukan Pongelou Kende Maradja / Pangulu Kando Marajo di Batang Kapas.",
        },
        {
            "edge_id": "SE:KANDA_MARADJA_1686_KURSI_BATANG_KAPAS",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_KANDA_MARADJA_BATANG_KAPAS_1686",
            "to_id": "SEAT:BATANG_KAPAS:KENDE_MARADJA",
            "confidence": "HIGH",
            "quote": "was dat de pongleus kanda maradja orancaija bassaar",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0071.txt", "was dat de pongleus kanda maradja orancaija bassaar"),
            "note": f"{MARK} Atestasi gelar 1686 pada kursi yang sama di Batang Kapas; dipisahkan sebagai pemegang berbeda (jarak 23 tahun dari 1663).",
        },
        {
            "edge_id": "SE:RADJA_COUTO_1663_KURSI_BATANG_KAPAS",
            "kind": "MEMBAWAHI",
            "from_id": "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663",
            "to_id": "SEAT:BATANG_KAPAS:RADJA_CONTO",
            "confidence": "HIGH",
            "quote": "radia conto in batancapas, en radia mamet in sillida woonachtich.",
            "locator": _loc("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto in batancapas, en radia mamet in sillida woonachtich."),
            "note": f"{MARK} Menautkan atestasi 1663 ke kursi Pongelou Radja Conto / Rajo Koto di Batang Kapas.",
        },
        {
            "edge_id": "SE:EMPAT_HOOFDPONGHOULOUS_1755_BATANG_KAPAS",
            "kind": "MEMBAWAHI",
            "from_id": "H:EMPAT_HOOFDPONGHOULOUS_BATANG_KAPAS_1755",
            "to_id": "SEAT:BATANG_KAPAS:EMPAT_HOOFDPONGHOULOUS",
            "confidence": "HIGH",
            "quote": "boom, met de vier hoofdponghoulous van de negorie",
            "locator": _loc("CD6", "docs/CD/CD6.md", "boom, met de vier hoofdponghoulous van de negorie"),
            "note": f"{MARK} Menautkan kolektif 4 hoofdponghoulous Batang Kapas (1755) ke kursi kelembagaan Batang Kapas.",
        },
        {
            "edge_id": "SE:PONGLOUS_SUNGAI_PAGU_1686_KURSI",
            "kind": "MEMBAWAHI",
            "from_id": "H:KOLEKTIF_PONGLOUS_SUNGAI_PAGU_1686",
            "to_id": "SEAT:SUNGAI_PAGU:PONGLOUS",
            "confidence": "HIGH",
            "quote": "Ponglous van songij pago deradjas duachelas en de sapolaboa",
            "locator": _loc("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "Ponglous van songij pago deradjas duachelas en de sapolaboa"),
            "note": f"{MARK} Menautkan atestasi Des 1686 ke kursi Ponglous van songij pago di Sungai Pagu.",
        },
    ]


def enrich_kende_maradje_1663(existing):
    base_ev = (
        existing["evidence"][0]
        if existing and existing.get("evidence")
        else _ev("DR1663", "docs/DR/DR1663.md", "gecomen waeren ter begeerder plaatse, heeft Kende Maradja, als wel de bestetertale")
    )
    ev = [
        base_ev,
        _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "plangeij, ende heeft onder sich pongelou kendemaradja, resideerende Jn"),
        _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "plaetsen gecomen sijnde, vond aldaer de 4: pongelous kendiemaradja,"),
    ]
    return {
        "holder_id": "H:PONGELOU_KENDE_MARADJE_1663",
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": "1663",
        "place_hint": "Batancapas",
        "polity": "BANDAR_X",
        "source_form": "pongelou Kende Maradje",
        "title_line_id": None,
        "evidence": ev,
        "note": (
            f"{MARK} Glosa peneliti: Pangulu Kando Marajo. Pongelou di bawah Radja Plangey, bermukim di Batancapas "
            "(DR1663 L4513-4516; NA 7612 f.0263) dan pembicara utama ('als wel de beste ter tale', DR1663 L4556) pada perundingan Songibongin Mei 1663 "
            "serta delegasi Agustus 1663. Membawahi Sire Indra Palawang dan Sultan Samporna alias Radja Carbou di Sillida. "
            "Sebutan gelar serupa pada krisis 1686 (H:PONGELOU_KANDA_MARADJA_BATANG_KAPAS_1686) dicatat terpisah dan bukan klaim satu individu."
        ),
    }


def build_new_holders():
    return [
        {
            "holder_id": "H:PONGELOU_RADJA_COUTO_BATANG_KAPAS_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Batancapas",
            "polity": "BANDAR_X",
            "source_form": "pongelou Radja Couto / radia conto",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet,"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto in batancapas, en radia mamet in sillida woonachtich."),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto, dato settij, ende radia Jndra moeda, als volle macht"),
            ],
            "note": (
                f"{MARK} Glosa peneliti: Rajo Koto. Salah satu dari empat hoofdpongelou mandataris 4 raja konfederasi 10 Bandar (1663), "
                "bermukim di Batang Kapas di bawah Radja Cambang serta membawahi Radja Mamet di Sillida."
            ),
        },
        {
            "holder_id": "H:RADJA_MAMET_SILLIDA_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Sillida",
            "polity": "BANDAR_X",
            "source_form": "Radja Mamet / radia mamet",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Radja Couto in Batancapas en Radja Mamet,"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto in batancapas, en radia mamet in sillida woonachtich."),
            ],
            "note": f"{MARK} Tokoh di Sillida yang dalam daftar 1663 (DR1663 L4519-4520; NA 7612 f.0263) berada pada cabang Radja Cambang melalui pongelou Radja Couto.",
        },
        {
            "holder_id": "H:PONGELOU_DATTO_SATTY_LAKITHAN_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Lakithan (Bandar X)",
            "polity": "BANDAR_X",
            "source_form": "pongelou Datto Satty / dato settij",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "heeft onder sich den pongelou Datto Satty, in Lakithan woonachtig, waeronder oock"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "radia conto, dato settij, ende radia Jndra moeda, als volle macht"),
            ],
            "note": (
                f"{MARK} Salah satu dari empat hoofdpongelou 10 Bandar (1663): mandataris Radja Bonge Passang en Lakithan, bermukim di Lakithan, "
                "serta membawahi Dato Sierenare di Sillida (DR1663 L4521-4524)."
            ),
        },
        {
            "holder_id": "H:PONGELOU_RADJA_INDRA_MOEDA_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Ajerhadgy (Bandar X)",
            "polity": "BANDAR_X",
            "source_form": "pongelou Radja Indra Moeda / radia Jndra moeda",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia"),
                _ev("DR1663", "docs/DR/DR1663.md", "de saacke alleen met een woord aengeroert hadde, is de pongelou Radja IndraMoeda,"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "ende nae hem volgt radia Jndramoeda, ende nae desen radia lilla"),
            ],
            "note": (
                f"{MARK} Salah satu dari empat hoofdpongelou 10 Bandar (1663): mengikuti Radja Ajerhadgy dan membawahi Radja Lilla Sittia serta Tombesie di Sillida; "
                "bermusyawarah bersama Radja Panjang dan para pongelou Sillida di 'sout wachthuysie' sebelum perundingan di bawah pohon."
            ),
        },
        {
            "holder_id": "H:RADJA_LILLA_SITTIA_SILLIDA_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Sillida",
            "polity": "BANDAR_X",
            "source_form": "Radja Lilla Sittia / radia lilla sittia",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "Ajerhadgy ende nae hem volgt Radja Indra Moeda ende nae desen Radja Lilla Sittia"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "sittia en tombesia, woonende in sillida. Groenewegen dan met de"),
            ],
            "note": f"{MARK} Tokoh di Sillida yang mengikuti Radja Indra Moeda (cabang Air Haji) dan mendampingi Groenewegen menuju perundingan Mei 1663.",
        },
        {
            "holder_id": "H:TOMBESIE_SILLIDA_1663",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1663",
            "place_hint": "Sillida",
            "polity": "BANDAR_X",
            "source_form": "Tombesie / tombesia",
            "title_line_id": None,
            "evidence": [
                _ev("DR1663", "docs/DR/DR1663.md", "en Tombesie, woonende in Sillida. Groenewegen dan, met de gemelte Radja Lille"),
                _ev("NA7612", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_7612_0263.txt", "sittia en tombesia, woonende in sillida. Groenewegen dan met de"),
            ],
            "note": f"{MARK} Tokoh di Sillida yang disebut bersama Radja Lilla Sittia di bawah Radja Indra Moeda (cabang Air Haji, 1663).",
        },
        {
            "holder_id": "H:PONGELOU_KANDA_MARADJA_BATANG_KAPAS_1686",
            "holder_kind": "NAMED_UNBOUND",
            "identity_status": "UNRESOLVED",
            "period": "1686",
            "place_hint": "Batang Capas",
            "polity": "BANDAR_X",
            "source_form": "de pongleus kanda maradja / kanda maradja",
            "title_line_id": None,
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0071.txt", "was dat de pongleus kanda maradja orancaija bassaar"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0072.txt", "24 „ quam kanda maradja uijt de Naem van de radjas duackelas"),
            ],
            "note": (
                f"{MARK} Glosa peneliti: Pangulu Kando Marajo. Atestasi gelar 'de pongleus kanda maradja' (NA 8492 f.0071, 20 Agu 1686) dan 'kanda maradja' "
                "sebagai juru bicara atas nama Radjas Duachelas di Batang Kapas (f.0072, 24 Agu 1686). "
                "Dicatat terpisah dari H:PONGELOU_KENDE_MARADJE_1663 (jarak 23 tahun) sebagai kesinambungan jabatan/gelar tanpa penyatuan individu."
            ),
        },
        {
            "holder_id": "H:KOLEKTIF_PONGLOUS_SUNGAI_PAGU_1686",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1686",
            "place_hint": "Sungai Pagu",
            "polity": "SUNGAI_PAGU",
            "source_form": "de Ponglous van songij pago",
            "title_line_id": None,
            "evidence": [
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "Ponglous van songij pago deradjas duachelas en de sapolaboa"),
                _ev("NA8492", "data/research/enclosure_salido/htr_extracts/NL-HaNA_1.04.02_8492_0077.txt", "bandaers in een boete gecondemneerd, en verdweenen"),
            ],
            "note": (
                f"{MARK} Majelis pangulu Sungai Pagu pada laporan Batang Kapas 2 Des 1686 (NA 8492 f.0077) yang menjatuhkan hukuman denda "
                "terhadap Radjas Duachelas dan Sapoeloeh Boeah Bandar."
            ),
        },
        {
            "holder_id": "H:EMPAT_HOOFDPONGHOULOUS_BATANG_KAPAS_1755",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1755",
            "place_hint": "Batang Capas",
            "polity": "BANDAR_X",
            "source_form": "de vier hoofdponghoulous van de negorie Battang Cappas (Dato Cando, Maer-di-radja, Radja Alam, Radja Mangsor)",
            "title_line_id": None,
            "evidence": [
                _ev("CD6", "docs/CD/CD6.md", "boom, met de vier hoofdponghoulous van de negorie"),
                _ev("CD6", "docs/CD/CD6.md", "Battang Cappas, namens 75) Dato Cando, Maer-di-radja,"),
                _ev("CD6", "docs/CD/CD6.md", "Radja Alam en Radja Mangsor."),
                _ev("CD6", "docs/CD/CD6.md", "Aldus vernieuwt, g’amplieert en be-eedigt in de negorie Bat-"),
            ],
            "note": (
                f"{MARK} Keempat hoofdponghoulous Batang Kapas — Dato Cando, Maer-di-radja, Radja Alam, Radja Mangsor — yang memperbarui dan menyumpah ulang "
                "Acte van Opdracht 1687 pada 9 Feb 1755 di 'de groote bale' Batang Kapas (CD6 L2018-2045)."
            ),
        },
        {
            "holder_id": "H:KOLEKTIF_REGENT_BATANG_KAPAS_1756",
            "holder_kind": "COLLECTIVE_SPEAKER",
            "identity_status": "UNRESOLVED",
            "period": "1756",
            "place_hint": "Batang Capas",
            "polity": "BANDAR_X",
            "source_form": "de regenten van Bajang en Batang Capas",
            "title_line_id": None,
            "evidence": [
                _ev("GM13", "docs/GM/GLOBALISE/GM_13.txt", "dat de regenten van Bajang en Batang Capas, die valschelijk beschuldigd"),
                _ev("GM13", "docs/GM/GLOBALISE/GM_13.txt", "van de Sapoelouboa Bandhaers"),
            ],
            "note": (
                f"{MARK} Para regent Bayang dan Batang Kapas pada 1756 (GM13 L2419-2425): dibebaskan dari tuduhan palsu berunding dengan Inggris "
                "melalui peradilan para penuduh di hadapan sidang 'de Sapoelouboa Bandhaers' menurut hukum adat mereka dan diberi bendera Kompeni."
            ),
        },
    ]


def apply(raw):
    seed = json.loads(raw)

    # 1. Structures: tambah STRUCT:BATANG_KAPAS & perkaya STRUCT:SUNGAI_PAGU tanpa mengubah struktur lain
    cur_structs = seed.get("structures") or []
    existing_sp = next((s for s in cur_structs if s["structure_id"] == "STRUCT:SUNGAI_PAGU"), None)
    new_structs = build_new_structures() + [enrich_sungai_pagu_structure(existing_sp)]
    mine_s = {s["structure_id"] for s in new_structs}
    seed["structures"] = [s for s in cur_structs if s["structure_id"] not in mine_s]
    seed["structures"].extend(new_structs)
    seed["structures"].sort(key=lambda x: x["structure_id"])

    # 2. Seats: tambah 4 kursi baru (STRUCT:BANDAR_X dan STRUCT:BASA_AMPEK_BALAI tetap utuh)
    new_seats = build_seats()
    mine_seats = {s["seat_id"] for s in new_seats}
    seed["seats"] = [s for s in (seed.get("seats") or []) if s["seat_id"] not in mine_seats]
    seed["seats"].extend(new_seats)
    seed["seats"].sort(key=lambda x: x["seat_id"])

    # 3. Structure edges
    new_edges = build_struct_edges()
    mine_se = {e["edge_id"] for e in new_edges}
    seed["structure_edges"] = [e for e in (seed.get("structure_edges") or []) if e["edge_id"] not in mine_se]
    seed["structure_edges"].extend(new_edges)
    seed["structure_edges"].sort(key=lambda x: x["edge_id"])

    # 4. Holders: perkaya H:PONGELOU_KENDE_MARADJE_1663 + upsert 10 holder baru
    existing_kende = next((h for h in seed["holders"] if h["holder_id"] == "H:PONGELOU_KENDE_MARADJE_1663"), None)
    new_holders = [enrich_kende_maradje_1663(existing_kende)] + build_new_holders()
    mine_h = {h["holder_id"] for h in new_holders}
    taken_h = {
        h["holder_id"]
        for h in seed["holders"]
        if h["holder_id"] != "H:PONGELOU_KENDE_MARADJE_1663" and not (h.get("note") or "").startswith(MARK)
    }
    assert not (mine_h & taken_h), f"Holder ID bentrok: {mine_h & taken_h}"
    seed["holders"] = [h for h in seed["holders"] if h["holder_id"] not in mine_h]
    seed["holders"].extend(new_holders)
    seed["holders"].sort(key=lambda x: x["holder_id"])

    errs = S.validate(seed)
    assert not errs, f"Validasi gagal: {errs}"
    return S.canonical_dumps(seed)


if __name__ == "__main__":
    raw = SEED.read_text(encoding="utf-8")
    out = apply(raw)
    if out != raw:
        SEED.write_text(out, encoding="utf-8")
    data = json.loads(out)
    print(f"structures={len(data['structures'])} seats={len(data['seats'])} struct_edges={len(data['structure_edges'])} holders={len(data['holders'])}")
