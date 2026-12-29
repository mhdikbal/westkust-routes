"""Integrasi Temuan Opsi A + Opsi B (Gallop 2015, Drakard 1999, & GLOBALISE v2 1645-1789) ke adat_tree_seed.json.

Menambahkan 9 pemegang gelar/aktor terverifikasi verbatim (0 'CONFIRMED') dan 2 relasi:
  - 1645 Jambi (GLOBALISE v2 inv. 1155): Radia Pagger Oedjongh & pemberontak dorp Sitijongh (Sitiung)
  - 1664 Malaka/Naning (GLOBALISE v2 inv. 1245): Radija Mera & Radija Sittia Wangsa (Manicabers)
  - 1706-1712 Jambi/Palembang: Mangunjaya, Pangeran Pringgabaya, & Dato Poetij
  - 1712 Padang: Regenten van't Corintische gebergte (Kerinci)
  - 1716-1717 Padang (NA 8505/8506): Soutan Abdul Jalil (Suruaso — menjawab misteri Gallop 2015!)
  - 1716 GM VII: Sultan Gulemat & volkeren van Anak Songije (Anak Sungai, Mukomuko)
  - 1732-1737 Siak/Batu Bara: Radja Kitjel (Sirij Sulthan Abdul Jalil Rahametsa uijt bolantang)
  - 1779-1789 Padang (GLOBALISE v2 inv. 8303 & 3908): Afgezanten Huijzen Soeroeasse & Songetrap

Idempoten: `.venv/bin/python -B tools/adat_tree/add_gallop_globalise_enrichment.py`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[gallop_globalise_opsiAB]"

F_1155 = "data/research/htr_extracts/GLOBALISE_V2_1155_1645_SITIJONGH.txt"
F_1245 = "data/research/htr_extracts/GLOBALISE_V2_1245_1664_NANING_MANICABERS.txt"
F_8303 = "data/research/htr_extracts/GLOBALISE_V2_8303_1779_SOEROEASSE_SONGETRAP.txt"
F_3908 = "data/research/htr_extracts/GLOBALISE_V2_3908_1788_SOUROUASSA_SONGITRAP.txt"
F_8505_0164 = "data/research/htr_extracts/NL-HaNA_1.04.02_8505_0164.txt"
F_8506_0157 = "data/research/htr_extracts/NL-HaNA_1.04.02_8506_0157.txt"
F_8503_0103 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0103.txt"
F_8618_0046 = "data/research/htr_extracts/NL-HaNA_1.04.02_8618_0046.txt"
F_8534_0342 = "data/research/htr_extracts/NL-HaNA_1.04.02_8534_0342.txt"
F_8078_0140 = "data/research/htr_extracts/NL-HaNA_1.04.02_8078_0140.txt"
F_8375_0133 = "data/research/htr_extracts/NL-HaNA_1.04.02_8375_0133.txt"
GM_07 = "docs/GM/GeneraleMissiven_7.md"


def ev(f: str, a: int, b: int, vol: str, q: str) -> dict:
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(
    hid: str,
    kind: str,
    form: str,
    place: str,
    period: str,
    evidence: list[dict],
    note: str,
) -> dict:
    return {
        "holder_id": hid,
        "holder_kind": kind,
        "identity_status": "UNRESOLVED",
        "period": period,
        "place_hint": place,
        "source_form": form,
        "title_line_id": None,
        "polity": "MINANGKABAU",
        "evidence": evidence,
        "note": f"{MARK} {note}",
    }


NEW_HOLDERS: list[dict] = [
    H(
        "H:RADJA_PAGGER_OEDJONGH_SITIJONGH_1645",
        "NAMED_UNBOUND",
        "den radia pagger Oedjongh ofte manicabousen Coninck (1645)",
        "Pagaruyung",
        "1645",
        [
            ev(
                F_1155,
                14,
                20,
                "NA1155",
                "den radia pagger Oedjongh ofte manica„ bousen Coninck heeft geschickt",
            )
        ],
        "Temuan GLOBALISE v2 pra-1681 (inv. 1155, Jambi 1645): Pangeran Jambi mengirim surat & hadiah kepada Raja Pagaruyung ('hun Heere die verre van daer telande woont'), namun dicegat pemberontak di dorp Sitijongh — 20 tahun sebelum VOC masuk Padang.",
    ),
    H(
        "H:REBELLEN_SITIJONGH_QUAMANGH_1645",
        "COLLECTIVE_SPEAKER",
        "de rebellen boven quaman jnt dorp sitijongh (Sitiung, 1645)",
        "Sitiung & Batang Hari (Dharmasraya)",
        "1645",
        [
            ev(
                F_1155,
                13,
                18,
                "NA1155",
                "derebellen bouen quaman jnt dorp sitijongh hebben den pangeran syn brieff",
            )
        ],
        "Temuan GLOBALISE v2 (inv. 1155, Jambi 1645): Atestasi paling awal Sitiung (dorp sitijongh) di hulu Kuamang (63 tahun sebelum Triad 1708) yang mencegat surat ke Pagaruyung sehingga niaga lada beralih ke Indragiri.",
    ),
    H(
        "H:RADIJA_SITTIA_WANGSA_MERA_NANING_1664",
        "NAMED_UNBOUND",
        "Radija Mera & Radija Sittia Wangsa (Nanningsche Opperhooffden, 1664)",
        "Rantau Timur (Naning / Malaka)",
        "1664",
        [
            ev(
                F_1245,
                5,
                12,
                "NA1245",
                "Radija Mera en Radija sittia Wangsa voor eenigen tijt ontslaan, weesende alle manicabers",
            )
        ],
        "Temuan GLOBALISE v2 (inv. 1245, Malaka 1664): Intervensi VOC Malaka memakzulkan pemimpin Minangkabau Naning Radija Sittia Wangsa — sejajar dengan pola pemakzulan regenten di Pantai Barat.",
    ),
    H(
        "H:DATO_POETIJ_MANGUNJAYA_PRINGGABAYA_1709_1712",
        "NAMED_UNBOUND",
        "Dato Poetij (kurir surat Mangondjaja & Pringgabaya, 1709–1712)",
        "Hulu Batang Hari (Dharmasraya)",
        "1709",
        [
            ev(
                F_8078_0140,
                3,
                7,
                "NA8078",
                "Coning tot mangondjaja, waar by voorn: Iangde pertuan",
            ),
            ev(
                F_8375_0133,
                47,
                53,
                "NA8375",
                "met namen dato poetij",
            ),
        ],
        "Uji silang Gallop (2015 hlm. 286–287) & HTR Palembang/Jambi: Dato Poetij sudah membawa surat langsung dari Mangunjaya pada era Pangeran Pringgabaya jauh sebelum penahanannya di Loji Jambi 1729.",
    ),
    H(
        "H:REGENTEN_CORINTISCHE_GEBERGTE_1712",
        "COLLECTIVE_SPEAKER",
        "de regenten van't Corintische gebergte (Kerinci, 1712)",
        "Sungai Pagu & Kerinci",
        "1712",
        [
            ev(
                F_8503_0103,
                31,
                35,
                "NA8503",
                "de regenten van’t Corintische gebergte",
            )
        ],
        "OBP Padang 1712 (NA 8503_0103): Para regent pegunungan Kerinci menyatakan siap turun berdagang; sejajar dengan sirkuit surat cap pusaka Kerinci dalam Gallop (2015, #1409 & #1414).",
    ),
    H(
        "H:SOUTAN_ABDUL_JALIL_SURUASO_1716_1717",
        "NAMED_UNBOUND",
        "Soutan Abdul Jalil (Radja Soeroeasa / onder broeder, 1716–1717)",
        "Suruaso",
        "1717",
        [
            ev(
                F_8505_0164,
                43,
                46,
                "NA8505",
                "radja Soeroeasa, gen=t Soutan abdul jalil",
            ),
            ev(
                F_8506_0157,
                56,
                59,
                "NA8506",
                "dog Eijgentlijk gen:t soutan abdul jalil",
            ),
        ],
        "Temuan terobosan menjawab misteri Annabel Teh Gallop (2015 hlm. 289–290): nama regnal 'Soutan Abdul Jalil' ternyata muncul nyata pada pangeran istana Suruaso yang berkunjung ke Padang Nov 1716 – Jan 1717.",
    ),
    H(
        "H:SULTAN_GULEMAT_ANAK_SUNGAI_1716",
        "NAMED_UNBOUND",
        "Sultan Gulemat & volkeren van Anak Songije (Anak Sungai, 1716)",
        "Indrapura & Anak Sungai (Mukomuko)",
        "1716",
        [
            ev(
                GM_07,
                12212,
                12215,
                "GM07",
                "en de volkeren van Anak Songije",
            ),
            ev(
                GM_07,
                17447,
                17450,
                "GM07",
                "oorlog tussen de Engelsen en de streek van Anak Sungai",
            ),
        ],
        "Saksi paralel cetak (KORPUS_CETAK, GM VII hlm. 270 & 387) yang menguatkan Gallop (2015 Fig. 3, #623) mengenai Sultan Gulemat & Raja Makota Anak Sungai (Mukomuko) pemegang cap patronase Minangkabau.",
    ),
    H(
        "H:RADJA_KITJEL_ABDUL_JALIL_SIAK_1732_1737",
        "NAMED_UNBOUND",
        "Radja Kitjel / Sirij Sulthan Abdul Jalil Rahametsa (Buantan–Batu Bara, 1732–1737)",
        "Siak & Patapahan (Rantau Timur)",
        "1732",
        [
            ev(
                F_8618_0046,
                15,
                18,
                "NA8618",
                "sulthan Abdul Jalil Rahametsa uijt bolantang",
            ),
            ev(
                F_8534_0342,
                7,
                11,
                "NA8534",
                "vervoegen bij seekere bekende Radja kitjel",
            ),
        ],
        "Menguatkan Gallop (2015 hlm. 287–290): Raja Kecil memakai gelar regnal Sultan Abdul Jalil Rahmat Syah di Buantan (1732) dan dikaitkan langsung dengan Batu Bara dalam laporan OBP Padang 1737.",
    ),
    H(
        "H:AFGEZANTEN_SOUROUASSA_SONGITRAP_1779_1789",
        "COLLECTIVE_SPEAKER",
        "de afgezanten van de Huijzen Soeroeasse & Songetrap (Padang, 1779–1789)",
        "Suruaso",
        "1788",
        [
            ev(
                F_8303,
                8,
                13,
                "NA8303",
                "afgezanten van de Huijzen soeroeasse",
            ),
            ev(
                F_3908,
                8,
                14,
                "NA3908",
                "Affgesanten van 't Huijs van Sourouas",
            ),
        ],
        "Temuan GLOBALISE v2 pasca-1780 (inv. 8303 & 3908): kunjungan tahunan dan kontrak bersumpah Al-Qur'an utusan Suruaso & Sungai Tarap bersama Panglima & Penghulu Padang berlanjut hingga 1789.",
    ),
]

NEW_KIN_EDGES: list[dict] = [
    {
        "edge_id": "KIN:SITIJONGH_SUBORDINATE_PAGGER_OEDJONGH_1645",
        "from_id": "H:REBELLEN_SITIJONGH_QUAMANGH_1645",
        "to_id": "H:RADJA_PAGGER_OEDJONGH_SITIJONGH_1645",
        "relation_type": "OTHER",
        "kin_term_source": "hun Heere die verre van daer telande woont",
        "attested_by_source": True,
        "confidence": "MEDIUM",
        "locator": {"file": F_1155, "line_start": 16, "line_end": 20, "volume": "NA1155"},
        "quote": "hun Heere die verre van daer telande woont",
        "interpretation_caveat": "GLOBALISE v2 HTR_UNCHECKED (inv. 1155, Jambi 1645): Menunjukkan pengakuan subordinasi simbolis Sitiung terhadap Raja Pagaruyung jauh di pedalaman, bukan klaim hubungan darah.",
    },
    {
        "edge_id": "KIN:SOUTAN_ABDUL_JALIL_ONDERBROEDER_SURUASO_1717",
        "from_id": "H:SOUTAN_ABDUL_JALIL_SURUASO_1716_1717",
        "to_id": "H:AFGEZANTEN_SOUROUASSA_SONGITRAP_1779_1789",
        "relation_type": "OTHER",
        "kin_term_source": "onder broeder van den radja tot sourouassa",
        "attested_by_source": True,
        "confidence": "MEDIUM",
        "locator": {"file": F_8506_0157, "line_start": 56, "line_end": 59, "volume": "NA8506"},
        "quote": "dog Eijgentlijk gen:t soutan abdul jalil",
        "interpretation_caveat": "HTR_UNCHECKED (NA 8506_0157, 1717): Menautkan garis institusional istana Suruaso 1717 dengan keberlanjutan utusan Huijs van Sourouassa 1779-1789; bukan identitas personal lintas abad.",
    },
]


def main() -> None:
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    new_hids = {h["holder_id"] for h in NEW_HOLDERS}
    new_eids = {k["edge_id"] for k in NEW_KIN_EDGES}

    seed["holders"] = [
        h
        for h in seed["holders"]
        if h["holder_id"] not in new_hids and MARK not in (h.get("note") or "")
    ]
    seed["kin_edges"] = [
        k for k in seed["kin_edges"] if k["edge_id"] not in new_eids
    ]

    seed["holders"].extend(NEW_HOLDERS)
    seed["kin_edges"].extend(NEW_KIN_EDGES)
    seed["holders"].sort(key=lambda x: x["holder_id"])
    seed["kin_edges"].sort(key=lambda x: x["edge_id"])

    errs = S.validate(seed)
    if errs:
        print("SCHEMA ERRORS:", errs)
        sys.exit(1)

    SEED.write_text(S.canonical_dumps(seed), encoding="utf-8")
    print(
        f"OK: added {len(NEW_HOLDERS)} Gallop/GLOBALISE holders & {len(NEW_KIN_EDGES)} edges | "
        f"total holders={len(seed['holders'])}, kin_edges={len(seed['kin_edges'])}"
    )


if __name__ == "__main__":
    main()
