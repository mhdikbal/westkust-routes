"""Pengayaan Kekerabatan Terverifikasi (Paket A: KORPUS_CETAK) & Pagaruyung 1683-1754 (Paket B: HTR_UNCHECKED).

Prinsip epistemik ketat:
- Paket A (`[kin_enrichment_paket_a]`): 100% kutipan verbatim dari korpus cetak (DR, GM, CD) dan
  merajut kutipan kekerabatan eksplisit yang sudah ada pada `adat_tree_seed.json` (termasuk asal-usul
  kaum Mamma Siry Narra Salido <-> Radja Zongipago Sungai Pagu di DR1673 L8420-8438).
- Paket B (`[pagaruyung_htr_paket_b]`): temuan Pagaruyung–Suruaso–Sungai Tarap–Padang Ganting 1683-1754
  dari arsip Zenodo 11209325 (`docs/HTR results VOC TXT/`), diberi penanda eksplisit
  `[HTR_UNCHECKED]` agar UI menampilkan lencana epistemik terpisah dari korpus cetak.
- Seluruh pemegang baru berstatus `UNRESOLVED`; seluruh istilah `soon`/`zoon`/`dochter` membawa
  `interpretation_caveat` wajib sesuai `tools/adat_tree/schema.py`.
- Tidak mengubah himpunan pemegang `TITLE:SIRY_NARA` yang dikunci kontrak tes.
- Idempoten: `.venv/bin/python -B tools/adat_tree/add_pagaruyung_kinship_enrichment.py`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK_A = "[kin_enrichment_paket_a]"
MARK_B = "[pagaruyung_htr_paket_b] [HTR_UNCHECKED]"

DR_1640 = "docs/DR/DR1640-1641.md"
DR_1673 = "docs/DR/DR1673.md"
CD_04 = "docs/cd/CD4.md"
GM_04 = "docs/GM/GeneraleMissiven_4.md"
GM_06 = "docs/GM/GeneraleMissiven_6.md"
GM_07 = "docs/GM/GeneraleMissiven_7.md"

HTR_8368_0436 = "data/research/htr_extracts/NL-HaNA_1.04.02_8368_0436.txt"
HTR_8368_0445 = "data/research/htr_extracts/NL-HaNA_1.04.02_8368_0445.txt"
HTR_8368_0448 = "data/research/htr_extracts/NL-HaNA_1.04.02_8368_0448.txt"
HTR_8494_0160 = "data/research/htr_extracts/NL-HaNA_1.04.02_8494_0160.txt"
HTR_8494_0292 = "data/research/htr_extracts/NL-HaNA_1.04.02_8494_0292.txt"
HTR_8497_0215 = "data/research/htr_extracts/NL-HaNA_1.04.02_8497_0215.txt"
HTR_8498_0118 = "data/research/htr_extracts/NL-HaNA_1.04.02_8498_0118.txt"
HTR_8501_0211 = "data/research/htr_extracts/NL-HaNA_1.04.02_8501_0211.txt"
HTR_8503_0357 = "data/research/htr_extracts/NL-HaNA_1.04.02_8503_0357.txt"
HTR_8504_0281 = "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0281.txt"
HTR_8504_0349 = "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0349.txt"
HTR_8511_0302 = "data/research/htr_extracts/NL-HaNA_1.04.02_8511_0302.txt"
HTR_8533_0080 = "data/research/htr_extracts/NL-HaNA_1.04.02_8533_0080.txt"
HTR_8540_0037 = "data/research/htr_extracts/NL-HaNA_1.04.02_8540_0037.txt"
HTR_8545_0096 = "data/research/htr_extracts/NL-HaNA_1.04.02_8545_0096.txt"
HTR_8555_0134 = "data/research/htr_extracts/NL-HaNA_1.04.02_8555_0134.txt"
HTR_8555_0141 = "data/research/htr_extracts/NL-HaNA_1.04.02_8555_0141.txt"
HTR_8556_0243 = "data/research/htr_extracts/NL-HaNA_1.04.02_8556_0243.txt"
HTR_8587_0384 = "data/research/htr_extracts/NL-HaNA_1.04.02_8587_0384.txt"
HTR_8589_0139 = "data/research/htr_extracts/NL-HaNA_1.04.02_8589_0139.txt"


def ev(f: str, a: int, b: int, vol: str, q: str) -> dict:
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(
    hid: str,
    kind: str,
    form: str,
    place: str,
    period: str,
    polity: str,
    evidence: list[dict],
    note: str,
    mark: str = MARK_A,
    title: str | None = None,
) -> dict:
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
        "note": f"{mark} {note}",
    }


def K(
    eid: str,
    from_id: str,
    to_id: str,
    rel: str,
    term: str,
    f: str,
    a: int,
    b: int,
    vol: str,
    q: str,
    caveat: str,
    conf: str = "MEDIUM",
) -> dict:
    return {
        "edge_id": eid,
        "from_id": from_id,
        "to_id": to_id,
        "relation_type": rel,
        "kin_term_source": term,
        "attested_by_source": True,
        "confidence": conf,
        "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol},
        "quote": q,
        "interpretation_caveat": caveat,
    }


NEW_HOLDERS: list[dict] = [
    # ---- PAKET A: KORPUS_CETAK & Counterpart Verbatim Kekerabatan ----
    H(
        "H:MAMMA_SIRY_NARA_SILLIDA_1673",
        "NAMED_UNBOUND",
        "Mamma Siry Narra (geslaghte asal revier Pago / Sungai Pagu, 1673)",
        "Sillida",
        "1673",
        "BANDAR_X",
        [
            ev(
                DR_1673,
                8420,
                8421,
                "DR1673",
                "verders het geslaghte van Mamma Siry Narra is oorspronckelyck van de luyden uyt hetgeberghteaende revierPago,dieopSillidasyngekomen;",
            ),
            ev(
                DR_1673,
                8436,
                8437,
                "DR1673",
                "daer is niemant,die aen Siry Narra een goet herte toe draeght, omdat hy, een dienaervanRadja",
            ),
        ],
        "Atestasi asal-usul kaum (geslacht) Mamma Siry Narra di Salido dari pegunungan Sungai Pagu (revier Pago) serta posisinya semula sebagai dienaer van Radja Zongipago (DR1673 L8420-8438). Tidak disamakan dengan satu individu tunggal lintas dekade.",
        mark=MARK_A,
    ),
    H(
        "H:RADJA_ZONGIPAGO_1673",
        "NAMED_UNBOUND",
        "Radja Zongipago (Sungai Pagu, 1673)",
        "Sungai Pagu",
        "1673",
        "SUNGAI_PAGU",
        [
            ev(
                DR_1673,
                8437,
                8438,
                "DR1673",
                "een dienaervanRadja",
            ),
            ev(
                DR_1673,
                8438,
                8438,
                "DR1673",
                "Zongipago",
            ),
        ],
        "Penguasa Sungai Pagu (Radja Zongipago) yang disebut langsung dalam surat lokal DR1673 L8437-8438 sebagai tuan asal dari Siry Narra di Salido.",
        mark=MARK_A,
    ),
    H(
        "H:SOLTAN_PAGAROYONGH_1641",
        "NAMED_UNBOUND",
        "Soltan Pagaroyongh (Coninck der Manicabersen in Andragirj, 1641)",
        "Pagaruyung",
        "1641",
        "MINANGKABAU",
        [
            ev(
                DR_1640,
                15100,
                15100,
                "DR1640-1641",
                "Desen brieff sende ick, Soltan Pagaroyongh, aenden Capiteyn Gouverneur",
            ),
            ev(
                DR_1640,
                15108,
                15108,
                "DR1640-1641",
                "Pagaroyongh ende Pagaroyongh is Batavia",
            ),
        ],
        "Surat resmi tertua korpus cetak (10 Mei 1641) atas nama Soltan Pagaroyongh yang dikirim ke Batavia lewat koridor Inderagiri.",
        mark=MARK_A,
    ),
    H(
        "H:EMPAT_HOOFDBANDHARES_MINANGKABAU_1675",
        "COLLECTIVE_SPEAKER",
        "de 4 hoofdbandhares of rijxraden (Minangkabau, 1675)",
        "Pagaruyung",
        "1675",
        "MINANGKABAU",
        [
            ev(
                GM_04,
                3224,
                3227,
                "GM04",
                "Waren de 4 hoofdbandhares ^) of rijxraden nogh oneens in 't verkiesen van een",
            )
        ],
        "Dewan empat hoofdbandhares (rijxraden) Minangkabau yang pada Nov 1675 belum sepakat memilih Kaisar Minangkabau baru (GM IV hlm. 66; catatan editor Coolhaas mengaitkannya dengan Basar Ampat Balai).",
        mark=MARK_A,
    ),
    H(
        "H:RADJA_BANDHARE_SUNGAI_TARAP_1714",
        "NAMED_UNBOUND",
        "Radja Bandhare, hoofdregent van Soungy Trap (Sungai Tarap, 1714)",
        "Sungai Tarap",
        "1714",
        "MINANGKABAU",
        [
            ev(
                GM_07,
                4796,
                4797,
                "GM07",
                "Onder d'afgckomene regenten ook is geweest een soon van Radja Bandhare, hooflre-",
            ),
            ev(
                GM_07,
                4799,
                4800,
                "GM07",
                "Bedoeld wordt de Bandaharo of Tuanku Tilah van Sungai Tarap",
            ),
        ],
        "Pemimpin Sungai Tarap (satu dari empat pembesar Minangkabau) yang putranya turun berunding ke Padang pada 1714 (GM VII hlm. 103).",
        mark=MARK_A,
    ),
    H(
        "H:ANAK_RADJA_BANDHARE_SUNGAI_TARAP_1714",
        "UNNAMED_RELATIVE",
        "een soon van Radja Bandhare van Soungy Trap (1714)",
        "Sungai Tarap",
        "1714",
        "MINANGKABAU",
        [
            ev(
                GM_07,
                4796,
                4798,
                "GM07",
                "Onder d'afgckomene regenten ook is geweest een soon van Radja Bandhare, hooflre-",
            )
        ],
        "Putra Radja Bandhare (Sungai Tarap) yang turun bersama regent pedalaman ke Padang pada 1714 (GM VII hlm. 103).",
        mark=MARK_A,
    ),
    H(
        "H:PUTRI_DJAMILAN_GM7_1714",
        "NAMED_UNBOUND",
        "Putri Djamilan (moeder van de Vorsten van Pagarujung en Suruaso, GM VII)",
        "Suruaso",
        "1714",
        "MINANGKABAU",
        [
            ev(
                GM_07,
                4515,
                4516,
                "GM07",
                "1) Pulri Djamilan was de gebruikelijke tilel voor de moeder van de Vorsten van Pagarujung en Suruaso; ze hadden groie Invloed en het recht met het buitenland te corresponderen",
            )
        ],
        "Catatan editor GM VII (hlm. 4515-4516) mengenai gelar Putri Djamilan sebagai ibu para penguasa Pagaruyung dan Suruaso dengan kewenangan korespondensi diplomatik.",
        mark=MARK_A,
    ),
    H(
        "H:DOCHTER_PANGLIMA_PADANG_1718",
        "UNNAMED_RELATIVE",
        "de dochter van den panglima te Padang (1718)",
        "Padang",
        "1718",
        "PADANG",
        [
            ev(
                GM_07,
                15567,
                15569,
                "GM07",
                "een andere Radja Pasisir, neef van Suruaso, trouwde te Padang met de dochter van den panglima:",
            )
        ],
        "Putri Panglima Padang yang dinikahi Radja Pasisir (kemenakan/neef Raja Suruaso) di Padang pada 1718 (GM VII).",
        mark=MARK_A,
    ),
    H(
        "H:SOUTAN_AMAS_PADANG_1711",
        "NAMED_UNBOUND",
        "Soutan Amas (mertua Radja Jamby, Padang, 1711)",
        "Padang",
        "1711",
        "PADANG",
        [
            ev(
                GM_06,
                32102,
                32104,
                "GM06",
                "dat sulx alleen geschied was door kuyporijen om den besoUicitoerden Radja Jamby, schoonzoon van Soutan Amas, tot die bedieninge in te dringen.",
            )
        ],
        "Tokoh berpengaruh Padang (mertua Radja Jamby) dalam persaingan jabatan Padang 1711 (GM VI).",
        mark=MARK_A,
    ),
    H(
        "H:RADJA_ITAM_TARUSAN_1712",
        "NAMED_UNBOUND",
        "Radja Itam, hoofdregent van Tarusan (zwager Panglima Padang, 1712)",
        "Tarusan",
        "1712",
        "BANDAR_X",
        [
            ev(
                GM_06,
                36619,
                36620,
                "GM06",
                "de lastige hoofdregent van Tarusan, Radja Itam, zet zijn zwager, den panglima van Padang, tegen de V.O.C, op;",
            )
        ],
        "Hoofdregent Tarusan yang tercatat sebagai saudara ipar (zwager) Panglima Padang pada 1712 (GM VI).",
        mark=MARK_A,
    ),
    H(
        "H:PANGLIMA_SULTHAN_ABDUL_CACQUIR_1702",
        "NAMED_UNBOUND",
        "den ouden panglima sulthan abdul Cacquir (Padang, 1702)",
        "Padang",
        "1702",
        "PADANG",
        [
            ev(
                HTR_8368_0436,
                23,
                25,
                "NA8368",
                "sijnde de cammanackans vanden ouden panglima sulthan abdul Cacquir en radja Nangsatt",
            )
        ],
        "Panglima tua Padang (Sulthan Abdul Cacquir) yang kemenakannya (cammanackans) disebut bersama Radja Nangsatt pada 1702 (NA8368_0436).",
        mark=MARK_A,
    ),
    H(
        "H:SOETAN_BAYANG_OUD_1690",
        "NAMED_UNBOUND",
        "den ouden soetan van bajang (1690)",
        "Bayang",
        "1690",
        "BAYANG",
        [
            ev(
                HTR_8494_0160,
                8,
                10,
                "NA8494",
                "dat Radja Nansati een soon van den ouden soetan van bajang koninck wert, vermits hij een bajangnees van geboorte is",
            )
        ],
        "Sultan tua Bayang, ayah dari Radja Nansati dalam perdebatan suksesi Bayang 1690 (NA8494_0160).",
        mark=MARK_A,
    ),
    H(
        "H:BANDARA_SEGOENTOR_1690",
        "NAMED_UNBOUND",
        "gemelte Bandara (Segoentor / Siguntur, 1690)",
        "Segoentor",
        "1690-1691",
        "BANDAR_X",
        [
            ev(
                HTR_8494_0292,
                27,
                29,
                "NA8494",
                "onderhouden heeft, en na gemelte Bandara is gesuccedeert desselfs broeder Radja nansattij welke mede alvoren geregeert",
            )
        ],
        "Pemegang jabatan Bandara di Siguntur yang digantikan oleh saudaranya Radja Nansattij (NA8494_0292).",
        mark=MARK_A,
    ),
    H(
        "H:RADJA_MACOUTA_TOEDJOU_COTTAS_1712",
        "NAMED_UNBOUND",
        "radjamacouta, hooft der tondjou Cottas (VII Koto, 1712)",
        "Toedjou Cottas",
        "1712",
        "MINANGKABAU",
        [
            ev(
                HTR_8503_0357,
                27,
                28,
                "NA8503",
                "quam radja batipoe, broeder van radjamacouta hooft der tondjou Cottas,",
            )
        ],
        "Kepala VII Koto (Toedjou Cottas) yang saudaranya bernama Radja Batipoe pada 1712 (NA8503_0357).",
        mark=MARK_A,
    ),
    H(
        "H:GOENONG_AMAR_SIGOENTOR_1737",
        "NAMED_UNBOUND",
        "Goenong amar (oom radja Nangsatti, Sigoentor, 1737)",
        "Sigoentor",
        "1736-1737",
        "BANDAR_X",
        [
            ev(
                HTR_8533_0080,
                30,
                33,
                "NA8533",
                "in desselfs plaats als de wettigste aangesteld zijn oom Goenong amar,",
            )
        ],
        "Paman (oom) dari Radja Nangsatti yang diangkat sebagai pengganti sah di Siguntur pada 6 Agustus 1737 (NA8533_0080).",
        mark=MARK_A,
    ),
    H(
        "H:RADJA_KIETJEL_SIGOENTOR_1742_1743",
        "NAMED_UNBOUND",
        "radja kietjel (broeder van Radja Nangsatti, Sigoentor, 1742-1743)",
        "Sigoentor",
        "1742-1743",
        "BANDAR_X",
        [
            ev(
                HTR_8545_0096,
                35,
                37,
                "NA8545",
                "dat sij met haar mede hadden gebrat eenen radja kietjel sijnde de broeder",
            )
        ],
        "Saudara laki-laki (broeder) dari hoofdregent Radja Nangsatti di Siguntur 1742-1743 (NA8545_0096).",
        mark=MARK_A,
    ),
    # ---- PAKET B: PAGARUYUNG 1683-1754 DARI HTR ZENODO 11209325 (HTR_UNCHECKED) ----
    H(
        "H:SULTHAN_INDERMA_SIRURASSA_1683",
        "NAMED_UNBOUND",
        "den priesterlijcken coning sulthan Inderma uijt Sirurassa (1683)",
        "Suruaso",
        "1683",
        "MINANGKABAU",
        [
            ev(
                HTR_8589_0139,
                13,
                15,
                "NA8589",
                "translaat missive door den priesterlijcken coning sulthan Inderma van manincabou uijt turti Sirurassa.",
            )
        ],
        "Rekaman dini (3 Maret 1683) Sultan Inderma di Suruaso yang disebut VOC sebagai 'priesterlijcken coning' (raja keagamaan/rohani). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:DATOU_BANDHARA_POUTIJ_SUNGAI_TARAP_1683",
        "NAMED_UNBOUND",
        "datou bandhara poutij in Songij Trap (Sungai Tarap, 1683)",
        "Sungai Tarap",
        "1683",
        "MINANGKABAU",
        [
            ev(
                HTR_8589_0139,
                29,
                31,
                "NA8589",
                "Copia translaat brief door den voorn: E: Jaan van Leene en raadt aan datou bandhara poutij in hongij trap",
            )
        ],
        "Atestasi dini (8 Maret 1683) korespondensi Commandeur Joan van Leene dengan Dato Bandhara Putih di Sungai Tarap. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:SULTHAN_ACHMETCHA_AYAH_1702",
        "NAMED_UNBOUND",
        "sulthan achmetcha jouan berdoulat (disebut ayah Indramacha, 1702)",
        "Pagaruyung",
        "1702",
        "MINANGKABAU",
        [
            ev(
                HTR_8368_0445,
                16,
                18,
                "NA8368",
                "jang de perman, paducca sirij sulthan jndramacha, soon van den sulthan achmetcha jouan berdoulat,",
            )
        ],
        "Penguasa pendahulu yang dirujuk dalam silsilah pembuka surat Sultan Indramacha 18 Sep 1702. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:JDP_SULTHAN_INDRAMACHA_1702",
        "NAMED_UNBOUND",
        "jang de pertuan paducca sirij sulthan jndramacha (1702)",
        "Pagaruyung",
        "1702",
        "MINANGKABAU",
        [
            ev(
                HTR_8368_0445,
                26,
                28,
                "NA8368",
                "desen bevel-brieff van jang de pertuan paducca sirij sulthan jndramacha, soon van sulthan achmetcha jouan berdoulat",
            )
        ],
        "Surat resmi Kaisar Minangkabau (18 Sep 1702) menyangkal utusan palsu perang Pauh dan memerintahkan Padang memborgol pembawa surat tanpa mandat. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:TOUAN_KALI_MAHAMEDSA_PADANG_GANTING_1702",
        "NAMED_UNBOUND",
        "Touan Kali Machamedsa, Padang Ganting ('t ligt van jang de pertuan, 1702)",
        "Padang Ganting",
        "1702",
        "MINANGKABAU",
        [
            ev(
                HTR_8368_0448,
                11,
                13,
                "NA8368",
                "negorije padang ganting, aan den orangcaija",
            )
        ],
        "Tuan Kadi Padang Ganting (26 Jul 1702) merumuskan kesetaraan kuasa darat-pantai (een gelijck gesag) dan membongkar pemalsuan surat Radja Pagaroejong di Pauh. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:ZULTHAN_ABDUL_DZJALIL_NEEV_1704",
        "NAMED_UNBOUND",
        "Zulthan Abdul Dzjalil, neev van radja menangcabou (1704)",
        "Pagaruyung",
        "1704",
        "MINANGKABAU",
        [
            ev(
                HTR_8497_0215,
                13,
                13,
                "NA8497",
                "Ook zulthan abdul dzjalil neev van radja menangcabou„",
            )
        ],
        "Tercatat dalam daftar hadir Padang (18 Nov 1704) secara terpisah dari utusan Radja Pagaruyung sebagai kemenakan/neef Raja Minangkabau. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:PRINCESSE_JAMILLAN_PAGARUYUNG_1713",
        "NAMED_UNBOUND",
        "Princesse Jamillan / Portrie Djamilang (Pagaruyung, 1713)",
        "Pagaruyung",
        "1713",
        "MINANGKABAU",
        [
            ev(
                HTR_8504_0281,
                25,
                28,
                "NA8504",
                "de princesse Ja„ „millan, schoon moeder van den regeerenden minangcabousen sulthan radja gagar aham pagaroeijong,",
            )
        ],
        "Putri Jamilan, ibu mertua (schoon moeder) Sultan Radja Gagar Alam Pagaruyung yang bersurat damai ke VOC dan mengangkat Radja Jonhan di Ulakan sebagai anak angkat (Nov 1713). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:SULTHAN_GAGAR_ALAM_PAGARUYUNG_1713",
        "NAMED_UNBOUND",
        "Sulthan Radja Gagar Alam Pagaroeijong (1713)",
        "Pagaruyung",
        "1713",
        "MINANGKABAU",
        [
            ev(
                HTR_8504_0281,
                26,
                28,
                "NA8504",
                "schoon moeder van den regeerenden minangcabousen sulthan radja gagar aham pagaroeijong,",
            )
        ],
        "Penguasa Pagaruyung yang memerintah pada 1713 (menantu Putri Jamilan) dalam laporan Dewan Padang 28 Nov 1713. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:DATO_BANDHARA_MANG_POETI_SUNGAI_TARAP_1713",
        "NAMED_UNBOUND",
        "Dato Bandhara Mang Poeti van Songij Tarap (volmagt Pagaruyung, 1713)",
        "Sungai Tarap",
        "1713",
        "MINANGKABAU",
        [
            ev(
                HTR_8504_0349,
                10,
                13,
                "NA8504",
                "dato bandhara mang poeti van songij kap, nevens de om her leggende negorijen onder minang „cobou sorteerende",
            )
        ],
        "Bandaharo Sungai Tarap yang menyatakan diri sebagai kuasa (volmagt) Raja Pagaruyung pada 14 Maret 1713 (NA8504_0349). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:RADJA_JONHAN_OULACCAN_1713",
        "NAMED_UNBOUND",
        "Radja Jonhan op Oulaccan (anak angkat Putri Jamilan, 1713)",
        "Ulakan",
        "1713",
        "MINANGKABAU",
        [
            ev(
                HTR_8504_0349,
                15,
                18,
                "NA8504",
                "neemt radja Jon han wederom op oulaccan / dewijl portrie djamilang hem als haar Eijgen soon, heeft aangenomen)",
            )
        ],
        "Penguasa Ulakan yang dilaporkan Bandaharo Sungai Tarap telah diangkat Putri Jamilan sebagai anak angkat (als haar eijgen soon) agar dagang Ulakan-Pariaman-Tiku-Padang pulih (1713). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:JDP_SULTHAN_INDRAMA_SOUROUASSA_1722",
        "NAMED_UNBOUND",
        "Jang Dipertuan Padoeca Srij Zulthan Indrama uijt Sourouassa (1722)",
        "Suruaso",
        "1722",
        "MINANGKABAU",
        [
            ev(
                HTR_8511_0302,
                21,
                26,
                "NA8511",
                "Translaat Maleijtse brieff, door Tang Deper„ tuaan padoeca Srij Zulthan Indrama Ri ajadja philialam uijt Sourouassa,",
            )
        ],
        "Surat Melayu Yang Dipertuan Sultan Indrama dari Suruaso kepada Gezaghebber Padang pada 1722 (NA8511_0302). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:ABDUL_JALLIEL_CUCU_PAGARUYUNG_1740",
        "NAMED_UNBOUND",
        "Abdul Jalliel (zoons zoon van radja pagger oejong, 1740)",
        "Pagaruyung",
        "1740",
        "MINANGKABAU",
        [
            ev(
                HTR_8540_0037,
                13,
                14,
                "NA8540",
                "d’ komst van zekeren abdul Jalliel wanende te zijn een zoons zoon van radja",
            ),
            ev(
                HTR_8540_0037,
                16,
                17,
                "NA8540",
                "pagger oejong uit het huijs van manicabi",
            ),
        ],
        "Penuntut yang mengaku cucu laki-laki (zoons zoon) Raja Pagaruyung, turun dari pegunungan ke Indrapura dan Sungai Tunu pada 1740 (NA8540_0037). Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:VORSTEN_DRIE_RIJKEN_PAGARUYUNG_1749",
        "COLLECTIVE_SPEAKER",
        "de vorsten van Paggeroeijong, Songitrop en Sourouassa (1749)",
        "Pagaruyung",
        "1749",
        "MINANGKABAU",
        [
            ev(
                HTR_8587_0384,
                4,
                7,
                "NA8587",
                "dat den teegenswoor „digen rust onder de vorsten van Paggeroeijong Songitrop en Sourouassa zoo volkoomen bestendig",
            )
        ],
        "Rekaman langsung tiga poros istana pedalaman (Pagaruyung, Sungai Tarap, Suruaso) pada 1749 pasca pergolakan Pariaman. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:SULTHAN_ALAM_MARABUT_TOUA_1752",
        "NAMED_UNBOUND",
        "Sulthan di Paggerroeijong (di Suruaso), Jang di Pertuan Sulthan Alam & Radja Marabut Toua (1752)",
        "Suruaso",
        "1752",
        "MINANGKABAU",
        [
            ev(
                HTR_8555_0134,
                3,
                5,
                "NA8555",
                "Sulthan di Paggerroeijong die geseten is op den Troon van Heerschappije in de Negorie Sourouassa.",
            ),
            ev(
                HTR_8555_0134,
                10,
                13,
                "NA8555",
                "vergeselschapt van Jang die Sertuwang sulthan Alam en radja Marabut Toua",
            ),
        ],
        "Surat resmi istana kepada Commandeur Meiert Johan van Idzinga (1752; HTR salah baca tajuk 1702) menyebut Sultan di Pagaruyung bertakhta di Suruaso bersama Yang Dipertuan Sultan Alam dan Radja Marabut Toua. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
    H(
        "H:OUDEN_ZULTHAN_MAHARADJA_ALPHA_MEMORI_1752",
        "NAMED_UNBOUND",
        "den ouden zulthan Maharadja Alpha (memori 3 Rijken: Suruaso, Pagaruyung, Sungai Tarap, 1752)",
        "Pagaruyung",
        "1752",
        "MINANGKABAU",
        [
            ev(
                HTR_8555_0141,
                32,
                39,
                "NA8555",
                "na ’t afsterven van den ouden zulthan, Maharadja Alpha„ in drien gesplist heeft moeten werden door de jammerlijke scheuring die dies tyds onder zijn hoog naageslagt ontstaan is, en de 3. thans bysondere Rijken van Sourouassa Paggerroeijong en Songitrap verooirsaakt hebben",
            )
        ],
        "Temuan kunci 10 Des 1752 (fol. 127, 32 tahun sebelum Marsden 1784; audit scan IIIF NA meluruskan HTR '4: ar: 1732'→'10=en decemr 1752'): surat resmi Commandeur Padang menyebut perpecahan keturunan mendiang 'Maharadja Alpha' (Alif) melahirkan 3 kerajaan terpisah: Suruaso, Pagaruyung, dan Sungai Tarap.",
        mark=MARK_B,
    ),
    H(
        "H:DATO_BANDHARA_PUTHIJ_SUNGAI_TARAP_1754",
        "NAMED_UNBOUND",
        "Dato Bandhara Puthij van Songitrap (bersama Radja Paggeroeijong, 1754)",
        "Sungai Tarap",
        "1754",
        "MINANGKABAU",
        [
            ev(
                HTR_8556_0243,
                4,
                7,
                "NA8556",
                "Dato Bandhara Puthij van Songitrap ook niet dat van Jan dee pertuang Radja Paggeroeijong",
            )
        ],
        "Korespondensi 5 Maret 1754 yang memuji kepemimpinan Dato Bandhara Putih di Sungai Tarap berdampingan dengan Yang Dipertuan Raja Pagaruyung. Status HTR mesin belum cek citra scan.",
        mark=MARK_B,
    ),
]

NEW_KIN_EDGES: list[dict] = [
    # 1. Sri Nara Salido <-> Sungai Pagu (DR1673 KORPUS_CETAK)
    K(
        "K:MAMMA_SIRY_NARA_SUNGAI_PAGU_1673",
        "H:RADJA_ZONGIPAGO_1673",
        "H:MAMMA_SIRY_NARA_SILLIDA_1673",
        "OTHER",
        "geslaghte ... oorspronckelyck van de luyden uyt het geberghte aen de revier Pago; dienaer van Radja Zongipago",
        DR_1673,
        8420,
        8421,
        "DR1673",
        "het geslaghte van Mamma Siry Narra is oorspronckelyck van de luyden uyt hetgeberghteaende revierPago,dieopSillidasyngekomen;",
        "Pernyataan asal-usul kaum (geslacht) dan relasi patronase dari surat lokal DR1673 L8420-8438 (dienaer van Radja Zongipago); bukan silsilah biologis ayah-anak, melainkan jembatan asal-usul Salido <-> Sungai Pagu.",
        conf="HIGH",
    ),
    # 2. Suruaso <-> Padang (1718 KORPUS_CETAK)
    K(
        "K:RADJA_PASISIR_SURUASO_NEEF_1718",
        "H:RADJA_SOUROUASSA_MINANGKABAU_1718",
        "H:RADJA_PASISIR_SURUASO_1718",
        "OTHER",
        "neef van Suruaso",
        GM_07,
        15567,
        15569,
        "GM07",
        "een andere Radja Pasisir, neef van Suruaso, trouwde te Padang met de dochter van den panglima:",
        "Istilah Belanda 'neef' (L1) dapat berarti kemenakan atau sepupu; menyatakan pertalian kerabat dengan Raja Suruaso pada 1718.",
        conf="HIGH",
    ),
    K(
        "K:RADJA_PASISIR_SURUASO_PADANG_MARRIAGE_1718",
        "H:RADJA_PASISIR_SURUASO_1718",
        "H:DOCHTER_PANGLIMA_PADANG_1718",
        "MARRIAGE_ALLIANCE",
        "trouwde te Padang met de dochter van den panglima",
        GM_07,
        15567,
        15569,
        "GM07",
        "een andere Radja Pasisir, neef van Suruaso, trouwde te Padang met de dochter van den panglima:",
        "Aliansi pernikahan langsung antara neef Raja Suruaso dan putri Panglima Padang pada 1718 (GM VII); istilah 'dochter' adalah lapisan terjemahan Belanda.",
        conf="HIGH",
    ),
    # 3. Sungai Tarap 1714 (KORPUS_CETAK)
    K(
        "K:ANAK_RADJA_BANDHARE_SUNGAI_TARAP_1714",
        "H:RADJA_BANDHARE_SUNGAI_TARAP_1714",
        "H:ANAK_RADJA_BANDHARE_SUNGAI_TARAP_1714",
        "PARENT_CHILD",
        "soon",
        GM_07,
        4796,
        4798,
        "GM07",
        "Onder d'afgckomene regenten ook is geweest een soon van Radja Bandhare, hooflre-",
        "Istilah Belanda 'soon' (L1) tidak membedakan anak biologis atau kemenakan dalam adat Minangkabau.",
        conf="HIGH",
    ),
    # 4. Barus (1707 & 1712 KORPUS_CETAK)
    K(
        "K:RADJA_MINUASSA_ZWAGER_RADJA_BAROS_1707",
        "H:RADJA_MINUASSA_BAROS_1707",
        "H:RADJA_BAROS_BAROS_1707",
        "MARRIAGE_ALLIANCE",
        "zwager",
        CD_04,
        11917,
        11919,
        "CD4",
        "Zekereradja Minuassa, schoonzoon vandenafgezettenradjad’Hoeloe en zwager van radja-Baros,",
        "Istilah ipar ('zwager') dari catatan editor/kontrak CD4 untuk relasi Radja Minuassa dan Radja Baros pada 1707.",
        conf="HIGH",
    ),
    K(
        "K:RADJA_MINUASSA_BROEDERSSOON_MAGAT_1712",
        "H:RADJA_BONGSOU_BAROS_1712",
        "H:RADJA_MINUASSA_BAROS_1712",
        "OTHER",
        "oom / oudste broeders-soon",
        GM_06,
        38737,
        38741,
        "GM06",
        "uyt een zedigo eerbiedigheyt van Radja Manuassa jogen zijn oom Radja Bongsou (alias Magat Souccat) , denwelken hij gaarne zoude cederen sijn eerste poungoulouschap,",
        "Relasi paman-keponakan ('oom' / 'oudste broeders-soon') dinyatakan eksplisit pada GM VI hlm. 37669 & 38737.",
        conf="HIGH",
    ),
    # 5. Indrapura / Anak Sungai (1711-1712 KORPUS_CETAK)
    K(
        "K:RADJA_SULAIMAN_ZOON_MAHKOTA_1712",
        "H:KADJA_MAHKUTA_INDRAPURA_1711",
        "H:RADJA_SULAIMAN_INDRAPURA_1712",
        "PARENT_CHILD",
        "zoon",
        GM_06,
        38765,
        38765,
        "GM06",
        "1) Radja Sulaiman, de zoon van Radja Mahkota.",
        "Catatan editor GM VI; istilah 'zoon' (L1) dicatat apa adanya tanpa asumsi garis matrilineal/patrilineal.",
        conf="MEDIUM",
    ),
    K(
        "K:MAHKUTA_STIEFVADER_GULEMAT_1711",
        "H:KADJA_MAHKUTA_INDRAPURA_1711",
        "H:SULTAN_GLOMAT_ANAK_SONGIJE_1717",
        "OTHER",
        "stiefvader",
        GM_06,
        33082,
        33084,
        "GM06",
        "hij wau tevens de stiefvader van Sultan Gulemat.",
        "Relasi ayah tiri ('stiefvader') menurut catatan editor GM VI; menghubungkan poros Manjuto dan Anak Sungai.",
        conf="MEDIUM",
    ),
    # 6. Padang & Tarusan (1702-1712)
    K(
        "K:RADJA_JAMBY_SCHOONZOON_SOUTAN_AMAS_1711",
        "H:SOUTAN_AMAS_PADANG_1711",
        "H:RADJA_JAMBY_PADANG_1711",
        "MARRIAGE_ALLIANCE",
        "schoonzoon",
        GM_06,
        32102,
        32104,
        "GM06",
        "om den besoUicitoerden Radja Jamby, schoonzoon van Soutan Amas, tot die bedieninge in te dringen.",
        "Relasi menantu-mertua ('schoonzoon') di Padang 1711 menurut GM VI; 'schoonzoon' adalah istilah Belanda L1.",
        conf="HIGH",
    ),
    K(
        "K:RADJA_ITAM_ZWAGER_PANGLIMA_PADANG_1712",
        "H:RADJA_ITAM_TARUSAN_1712",
        "H:KOLEKTIF_PANGLIMA_PADANG_1712",
        "MARRIAGE_ALLIANCE",
        "zwager",
        GM_06,
        36619,
        36620,
        "GM06",
        "de lastige hoofdregent van Tarusan, Radja Itam, zet zijn zwager, den panglima van Padang, tegen de V.O.C, op;",
        "Aliansi ipar ('zwager') lintas wilayah Tarusan (Salido–Painan) <-> Padang menurut GM VI (1712).",
        conf="HIGH",
    ),
    K(
        "K:RADJA_PARAMPOAN_OUDE_JONGE_PADANG_1705",
        "H:RADJA_PARAMPOAN_OUDE_PADANG_1705",
        "H:RADJA_PARAMPOAN_JONGE_PADANG_1705",
        "PARENT_CHILD",
        "moeder en dogter",
        HTR_8498_0118,
        11,
        17,
        "NA8498",
        "gesz: door de oude ende jegenwoordige radja parampolang moeder en dogter",
        "Relasi ibu-anak perempuan ('moeder en dogter') pada surat bersama 1705 (NA8498_0118); tetap terpisah sebagai dua individu berbeda (Cannot-Link aman).",
        conf="HIGH",
    ),
    K(
        "K:DATOU_TOMMAGON_OOM_SITTIA_INDRA_1710",
        "H:DATOU_TOMMAGON_KAKEK_1710",
        "H:RADJA_SITTIA_INDRA_PAMAN_1710",
        "SUCCESSION_WITHIN_KIN",
        "grootvader ... nawelkers overlijden mijn oom",
        HTR_8501_0211,
        24,
        29,
        "NA8501",
        "waar onder mijn groot „vader datou tommagon (van mijn stamme) mede een van de 12 pougl: is geweest, nawelkers overlijden mijn oom radja Sittia indra tot diewaardigheijt opgetreden is",
        "Peralihan kursi penghulu 12 Padang dalam satu kaum ('van mijn stamme') dari Datou Tommagon ke Radja Sittia Indra (NA8501_0211).",
        conf="MEDIUM",
    ),
    K(
        "K:RADJA_NANGSATT_CAMMANACKAN_ABDUL_CACQUIR_1702",
        "H:PANGLIMA_SULTHAN_ABDUL_CACQUIR_1702",
        "H:RADJA_NANGSATT_PADANG_1702",
        "OTHER",
        "cammanackans",
        HTR_8368_0436,
        23,
        25,
        "NA8368",
        "sijnde de cammanackans vanden ouden panglima sulthan abdul Cacquir en radja Nangsatt",
        "Istilah kemenakan ('cammanackans') dari sumber HTR Padang 1702; tidak diasumsikan garis pewarisan tunggal.",
        conf="MEDIUM",
    ),
    # 7. Bayang, Siguntur, & VII Koto (Agam-Batipuah)
    K(
        "K:RADJA_NANSATI_SOON_SOETAN_BAYANG_1690",
        "H:SOETAN_BAYANG_OUD_1690",
        "H:RADJA_NANSATI_BAYANG_1690",
        "PARENT_CHILD",
        "soon",
        HTR_8494_0160,
        8,
        10,
        "NA8494",
        "dat Radja Nansati een soon van den ouden soetan van bajang koninck wert",
        "Istilah Belanda 'soon' (L1) dalam surat 1690 (NA8494_0160); bukan bukti patrilineal otomatis.",
        conf="MEDIUM",
    ),
    K(
        "K:RADJA_NANSATTIJ_BROEDER_BANDARA_SEGOENTOR_1690",
        "H:BANDARA_SEGOENTOR_1690",
        "H:RADJA_NANSATTIJ_SEGOENTOR_1690",
        "SIBLING",
        "broeder",
        HTR_8494_0292,
        27,
        29,
        "NA8494",
        "en na gemelte Bandara is gesuccedeert desselfs broeder Radja nansattij",
        "Suksesi antar-saudara ('broeder') di Siguntur pada 1690-1691 (NA8494_0292).",
        conf="MEDIUM",
    ),
    K(
        "K:RADJA_BATIPOE_BROEDER_MACOUTA_1712",
        "H:RADJA_MACOUTA_TOEDJOU_COTTAS_1712",
        "H:RADJA_BATIPOE_BROEDER_MACOUTA_1712",
        "SIBLING",
        "broeder",
        HTR_8503_0357,
        27,
        28,
        "NA8503",
        "quam radja batipoe, broeder van radjamacouta hooft der tondjou Cottas,",
        "Relasi saudara ('broeder') antara Radja Batipoe dan kepala VII Koto pada 1712 (NA8503_0357).",
        conf="MEDIUM",
    ),
    K(
        "K:RADJA_NANGSATTI_OOM_GOENONG_AMAR_1737",
        "H:GOENONG_AMAR_SIGOENTOR_1737",
        "H:RADJA_NANGSATTI_SIGOENTOR_1737",
        "SUCCESSION_WITHIN_KIN",
        "zijn oom",
        HTR_8533_0080,
        30,
        33,
        "NA8533",
        "in desselfs plaats als de wettigste aangesteld zijn oom Goenong amar,",
        "Penggantian hoofdponglou Siguntur 1737 oleh pamannya ('zijn oom') Goenong Amar (NA8533_0080).",
        conf="MEDIUM",
    ),
    K(
        "K:RADJA_NANGSATTI_BROEDER_RADJA_KIETJEL_1742",
        "H:RADJA_NANGSATTI_SIGOENTOR_1742_1743",
        "H:RADJA_KIETJEL_SIGOENTOR_1742_1743",
        "SIBLING",
        "broeder",
        HTR_8545_0096,
        35,
        37,
        "NA8545",
        "dat sij met haar mede hadden gebrat eenen radja kietjel sijnde de broeder",
        "Relasi saudara ('broeder') kepala Siguntur 1742-1743 (NA8545_0096).",
        conf="MEDIUM",
    ),
    # 8. Paket B — Kekerabatan Pagaruyung dari HTR Zenodo 11209325 (HTR_UNCHECKED)
    K(
        "K:INDRAMACHA_SOON_ACHMETCHA_1702",
        "H:SULTHAN_ACHMETCHA_AYAH_1702",
        "H:JDP_SULTHAN_INDRAMACHA_1702",
        "PARENT_CHILD",
        "soon",
        HTR_8368_0445,
        26,
        28,
        "NA8368",
        "jang de pertuan paducca sirij sulthan jndramacha, soon van sulthan achmetcha jouan berdoulat",
        "[HTR_UNCHECKED] Istilah 'soon' (L1) dalam pembuka surat 18 Sep 1702 (NA8368_0445); belum cek citra scan NA.",
        conf="MEDIUM",
    ),
    K(
        "K:JAMILLAN_SCHOONMOEDER_GAGAR_ALAM_1713",
        "H:PRINCESSE_JAMILLAN_PAGARUYUNG_1713",
        "H:SULTHAN_GAGAR_ALAM_PAGARUYUNG_1713",
        "MARRIAGE_ALLIANCE",
        "schoon moeder",
        HTR_8504_0281,
        25,
        28,
        "NA8504",
        "de princesse Ja„ „millan, schoon moeder van den regeerenden minangcabousen sulthan radja gagar aham pagaroeijong,",
        "[HTR_UNCHECKED] Relasi ibu mertua ('schoon moeder') Putri Jamilan terhadap Sultan Radja Gagar Alam pada laporan Padang 28 Nov 1713; belum cek citra scan NA.",
        conf="MEDIUM",
    ),
    K(
        "K:DJAMILANG_AANGENOMEN_SOON_RADJA_JONHAN_1713",
        "H:PRINCESSE_JAMILLAN_PAGARUYUNG_1713",
        "H:RADJA_JONHAN_OULACCAN_1713",
        "PARENT_CHILD",
        "als haar Eijgen soon, heeft aangenomen",
        HTR_8504_0349,
        15,
        18,
        "NA8504",
        "neemt radja Jon han wederom op oulaccan / dewijl portrie djamilang hem als haar Eijgen soon, heeft aangenomen)",
        "[HTR_UNCHECKED] Pengangkatan anak angkat ('als haar eijgen soon') oleh Putri Jamilan atas Radja Jonhan di Ulakan (jembatan Darek <-> Pariaman–Tiku, 1713); istilah 'soon' adalah adopsi politik-adat, bukan biologis.",
        conf="MEDIUM",
    ),
]


def main() -> None:
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    old_h = len(seed["holders"])
    old_k = len(seed["kin_edges"])

    # Idempoten: hapus entri lama dengan ID yang sama sebelum menyisipkan versi bersih
    new_hids = {h["holder_id"] for h in NEW_HOLDERS}
    new_kids = {k["edge_id"] for k in NEW_KIN_EDGES}
    seed["holders"] = sorted(
        [h for h in seed["holders"] if h["holder_id"] not in new_hids] + NEW_HOLDERS,
        key=lambda x: x["holder_id"],
    )
    seed["kin_edges"] = sorted(
        [k for k in seed["kin_edges"] if k["edge_id"] not in new_kids] + NEW_KIN_EDGES,
        key=lambda x: x["edge_id"],
    )

    errs = S.validate(seed)
    if errs:
        print("SCHEMA VALIDATION ERRORS:")
        for e in errs:
            print(" ", e)
        sys.exit(1)

    SEED.write_text(S.canonical_dumps(seed), encoding="utf-8")
    print(
        f"OK: seed updated ({old_h} -> {len(seed['holders'])} holders, "
        f"{old_k} -> {len(seed['kin_edges'])} kin_edges; 0 schema errors)"
    )


if __name__ == "__main__":
    main()
