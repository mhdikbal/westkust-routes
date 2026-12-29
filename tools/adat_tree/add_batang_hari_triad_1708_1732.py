"""Integrasi Triad Hulu Batang Hari (1708-1732) & Aktor Dagang Pantai Timur ke Ranji 3D.

Prinsip epistemik & metodologis ketat:
- Tambo dianalisis sebagai gejala (symptom), bukan kronologi peristiwa.
- Seluruh entri berasal dari ekstrak verbatim OBP Jambi (Zenodo 11209325)
  dan diberi penanda eksplisit `[batang_hari_triad_htr] [HTR_UNCHECKED]`.
- Setiap tahun atestasi disimpan sebagai simpul Holder terpisah (`UNRESOLVED`)
  agar tidak menyamakan individu lintas tahun tanpa bukti identitas eksplisit.
- Idempoten: `.venv/bin/python -B tools/adat_tree/add_batang_hari_triad_1708_1732.py`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[batang_hari_triad_htr] [HTR_UNCHECKED]"

HTR_8444_0360 = "data/research/htr_extracts/NL-HaNA_1.04.02_8444_0360.txt"
HTR_8452_0013 = "data/research/htr_extracts/NL-HaNA_1.04.02_8452_0013.txt"
HTR_8459_0179 = "data/research/htr_extracts/NL-HaNA_1.04.02_8459_0179.txt"
HTR_8459_0180 = "data/research/htr_extracts/NL-HaNA_1.04.02_8459_0180.txt"
HTR_8484_0071 = "data/research/htr_extracts/NL-HaNA_1.04.02_8484_0071.txt"
HTR_8485_0186 = "data/research/htr_extracts/NL-HaNA_1.04.02_8485_0186.txt"
HTR_8485_0191 = "data/research/htr_extracts/NL-HaNA_1.04.02_8485_0191.txt"
HTR_8486_0061 = "data/research/htr_extracts/NL-HaNA_1.04.02_8486_0061.txt"


def ev(f: str, a: int, b: int, vol: str, q: str) -> dict:
    return {"quote": q, "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol}}


def H(
    hid: str,
    form: str,
    place: str,
    period: str,
    evidence: list[dict],
    note: str,
) -> dict:
    return {
        "holder_id": hid,
        "holder_kind": "NAMED_UNBOUND",
        "identity_status": "UNRESOLVED",
        "period": period,
        "place_hint": place,
        "source_form": form,
        "title_line_id": None,
        "polity": "MINANGKABAU",
        "evidence": evidence,
        "note": f"{MARK} {note}",
    }


def K(
    eid: str,
    from_id: str,
    to_id: str,
    term: str,
    f: str,
    a: int,
    b: int,
    vol: str,
    q: str,
    caveat: str,
) -> dict:
    return {
        "edge_id": eid,
        "from_id": from_id,
        "to_id": to_id,
        "relation_type": "OTHER",
        "kin_term_source": term,
        "attested_by_source": True,
        "confidence": "MEDIUM",
        "locator": {"file": f, "line_start": a, "line_end": b, "volume": vol},
        "quote": q,
        "interpretation_caveat": caveat,
    }


NEW_HOLDERS: list[dict] = [
    # 1. Utusan Minangkabau di Hulu Batang Hari 1711 (NA 8444_0360)
    H(
        "H:RADJA_DIBALIK_GOENONG_HIDJOE_1711",
        "Radja dibalik goenonghidjoe",
        "Hulu Batang Hari (Dharmasraya / Mangondjaja)",
        "1711",
        [
            ev(
                HTR_8444_0360,
                11,
                14,
                "NA8444",
                "komt van radja Jbrahim, die de beveelen van Radja dibalik goe„ „nonghidjoe naarkomt",
            )
        ],
        "Otoritas pedalaman Minangkabau hulu Batang Hari (pendiri Mangondjaja) yang perintahnya dijalankan utusan Radja Jbrahim kepada Residen VOC Jambi Abraham Patras (scan IIIF NA fol. 94: tarikh asli '14: Julij Ao 1711', koreksi HTR '10 Julij' & 'goenong hidjoe' bukan 'Bidjoe').",
    ),
    H(
        "H:RADJA_JBRAHIM_BATANG_HARI_1711",
        "Radja Jbrahim (manicaber)",
        "Hulu Batang Hari (Dharmasraya / Mangondjaja)",
        "1711",
        [
            ev(
                HTR_8444_0360,
                7,
                15,
                "NA8444",
                "van Radja Jbrahim, manicaber",
            )
        ],
        "Utusan Minangkabau yang menyurati Kapten Abraham Patras (VOC Jambi, 14 Jul 1711 fol. 94, scan IIIF NA) atas nama seluruh penduduk hulu Batang Hari (bovenlandse volkeren) demi kelancaran perdagangan.",
    ),
    # 2. Poetri Renno Boulakan 1727 (NA 8452_0013)
    H(
        "H:POETRI_RENNO_BOULAKAN_MINANGKABAU_1727",
        "Poetri Renno Boulakan (Coninginne der maning Cabors)",
        "Pagaruyung",
        "1727",
        [
            ev(
                HTR_8452_0013,
                9,
                13,
                "NA8452",
                "Poetri Renno Boulakan Coninginne der maning Cabors aan Jang dipertuan mede koning",
            )
        ],
        "Ratu Minangkabau ('Coninginne der maning Cabors') yang tercatat di OBP Jambi 1727 menugaskan Jang Dipertuan memediasi pangeran-pangeran Jambi yang mengungsi ke pedalaman Minangkabau.",
    ),
    # 3. Bagindo Siri Zulthan 1728 (NA 8484_0071)
    H(
        "H:BAGINDO_SIRI_ZULTHAN_BATANG_HARI_1728",
        "Bagindo Siri Zulthan (boovenlandse prins)",
        "Hulu Batang Hari (Dharmasraya)",
        "1728",
        [
            ev(
                HTR_8484_0071,
                6,
                10,
                "NA8484",
                "Verscheijnd de boovenlandse prins Maandag den 24 d:o verscheininge in de loge Bagindo Siri zulthan",
            )
        ],
        "Pangeran pedalaman hulu Batang Hari (juga disebut alias Radja Batsipat pada NA 8455_0013, 1729) yang hadir langsung di Loji VOC Jambi merundingkan perdagangan lada (20 pikul).",
    ),
    # 4. Triad Batang Hari 1729 + Dato Poetij (NA 8485_0186, 8485_0191, 8486_0061)
    H(
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1729",
        "Baginda Rathoe (Manongcabosse onderconing, Siguntur Dharmasraya)",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1729",
        [
            ev(
                HTR_8485_0186,
                13,
                16,
                "NA8485",
                "aan de bovenlandse of Manongcabosse Coningen radja Itam, zulthan Machomet en bagindo rathoe",
            ),
            ev(
                HTR_8485_0191,
                23,
                26,
                "NA8485",
                "geschreeven aan d’ Manong„ cabosse onderconingen radja Stam zulthan machomat, en Baginda Rathoe",
            ),
        ],
        "Penguasa Siguntur Dharmasraya dalam Triad Hulu Batang Hari 1729 (drie Manongcabosse onderconingen) yang disurati VOC & Sultan Jambi terkait penahanan Dato Poetij (9 Jun 1729 fol. 183; scan IIIF NA menyelesaikan teka-teki HTR 'radja Stam'→'radja Itam').",
    ),
    H(
        "H:ZULTHAN_MACHOMET_BATANG_HARI_1729",
        "Zulthan Machomet (Manongcabosse onderconing, Hulu Batang Hari)",
        "Hulu Batang Hari (Dharmasraya / Batoedjingi)",
        "1729",
        [
            ev(
                HTR_8485_0186,
                13,
                16,
                "NA8485",
                "Coningen radja Itam, zulthan Machomet en bagindo rathoe",
            )
        ],
        "Anggota kedua Triad Hulu Batang Hari 1729 (drie Manongcabosse onderconingen) bersama Baginda Rathoe dan Radja Itam / Bagindo Radjo Ietaen (NA 8485_0186, 8486_0061).",
    ),
    H(
        "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1729",
        "Radja Itam / Bagindo Radjo Ietaen (Manongcabosse onderconing, Sitiung)",
        "Sitiung & Batang Hari (Dharmasraya)",
        "1729",
        [
            ev(
                HTR_8485_0186,
                13,
                15,
                "NA8485",
                "Coningen radja Itam, zulthan Machomet en",
            ),
            ev(
                HTR_8486_0061,
                14,
                17,
                "NA8486",
                "manongCabosse regenten baginda rathoeul„ „than machometh en bagindo radjo ietaen",
            ),
        ],
        "Anggota ketiga Triad Hulu Batang Hari 1729 (Sitiung / Sation) yang aktif di muara Sungai Tabir–Tambesi untuk mengawal arus pedagang pedalaman (bovenlandse cooplieden) ke Jambi.",
    ),
    H(
        "H:DATO_POETIJ_BATANG_HARI_1729",
        "Dato Poetij (bovenlander Minangkabau di Loji Jambi)",
        "Hulu Batang Hari (Dharmasraya)",
        "1729",
        [
            ev(
                HTR_8485_0191,
                21,
                24,
                "NA8485",
                "concernerende dato poetij en zijne dententie binnen dese loge",
            )
        ],
        "Tokoh pedalaman Minangkabau yang ditahan di Loji VOC Jambi Mei 1729 (memicu surat diplomatik ke Triad Batang Hari) dan pada 1730 mengganggu jalur niaga di Sungai Tambesi.",
    ),
    # 5. Triad Batang Hari 1732 (NA 8459_0179-0180)
    H(
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1732",
        "Baginda Rathoe (drie manongCabosse regenten, Siguntur Dharmasraya)",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1732",
        [
            ev(
                HTR_8459_0179,
                17,
                21,
                "NA8459",
                "regenten van manong Cabo namendlijk Baginda Rathoe zulthan machometh radja Itam",
            )
        ],
        "Kesinambungan 24 tahun Triad Hulu Batang Hari (1708–1732/1733): Baginda Rathoe bersama Zulthan Machometh dan Radja Itam aktif di poros Sungai Tambesi–Limun (scan IIIF NA fol. 165, 2 Mar 1733 / Nov 1732; koreksi HTR 'Pourba nagara en natta mancoe nagara').",
    ),
    H(
        "H:ZULTHAN_MACHOMETH_BATANG_HARI_1732",
        "Zulthan Machometh (drie manongCabosse regenten, Hulu Batang Hari)",
        "Hulu Batang Hari (Dharmasraya / Batoedjingi)",
        "1732",
        [
            ev(
                HTR_8459_0179,
                18,
                21,
                "NA8459",
                "Baginda Rathoe zulthan machometh radja Itam",
            )
        ],
        "Anggota kedua Triad Hulu Batang Hari pada 1732 di OBP Jambi (NA 8459_0179).",
    ),
    H(
        "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1732",
        "Radja Itam (drie manongCabosse regenten, Sitiung)",
        "Sitiung & Batang Hari (Dharmasraya)",
        "1732",
        [
            ev(
                HTR_8459_0179,
                18,
                21,
                "NA8459",
                "Baginda Rathoe zulthan machometh radja Itam",
            )
        ],
        "Anggota ketiga Triad Hulu Batang Hari pada 1732 di OBP Jambi (NA 8459_0179).",
    ),
]

NEW_KIN_EDGES: list[dict] = [
    K(
        "KIN:BATANG_HARI_DELEGATION_JBRAHIM_1711",
        "H:RADJA_DIBALIK_GOENONG_HIDJOE_1711",
        "H:RADJA_JBRAHIM_BATANG_HARI_1711",
        "die de beveelen van Radja dibalik goenonghidjoe naarkomt",
        HTR_8444_0360,
        11,
        14,
        "NA8444",
        "komt van radja Jbrahim, die de beveelen van Radja dibalik goe„ „nonghidjoe naarkomt",
        "HTR_UNCHECKED: Relasi mandat/perutusan diplomatik hulu Batang Hari (1711); bukan klaim hubungan darah.",
    ),
    K(
        "KIN:TRIAD_BATANG_HARI_1729_MACHOMET",
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1729",
        "H:ZULTHAN_MACHOMET_BATANG_HARI_1729",
        "Manongcabosse onderconingen (triad hulu Batang Hari)",
        HTR_8485_0186,
        13,
        16,
        "NA8485",
        "aan de bovenlandse of Manongcabosse Coningen radja Itam, zulthan Machomet en bagindo rathoe",
        "HTR_UNCHECKED: Relasi kolegalitas triad penguasa hulu Batang Hari 1729 (Siguntur–Batoedjingi–Sitiung); bukan klaim hubungan darah.",
    ),
    K(
        "KIN:TRIAD_BATANG_HARI_1729_ITAM",
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1729",
        "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1729",
        "Manongcabosse onderconingen (triad hulu Batang Hari)",
        HTR_8485_0186,
        13,
        16,
        "NA8485",
        "aan de bovenlandse of Manongcabosse Coningen radja Itam, zulthan Machomet en bagindo rathoe",
        "HTR_UNCHECKED: Relasi kolegalitas triad penguasa hulu Batang Hari 1729 (Siguntur–Batoedjingi–Sitiung); bukan klaim hubungan darah.",
    ),
    K(
        "KIN:TRIAD_BATANG_HARI_1732_MACHOMETH",
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1732",
        "H:ZULTHAN_MACHOMETH_BATANG_HARI_1732",
        "drie manongCabosse regenten (triad hulu Batang Hari)",
        HTR_8459_0179,
        17,
        21,
        "NA8459",
        "regenten van manong Cabo namendlijk Baginda Rathoe zulthan machometh radja Itam",
        "HTR_UNCHECKED: Relasi kolegalitas triad penguasa hulu Batang Hari 1732; bukan klaim hubungan darah.",
    ),
    K(
        "KIN:TRIAD_BATANG_HARI_1732_ITAM",
        "H:BAGINDA_RATHOE_SIGUNTUR_DHARMASRAYA_1732",
        "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1732",
        "drie manongCabosse regenten (triad hulu Batang Hari)",
        HTR_8459_0179,
        17,
        21,
        "NA8459",
        "regenten van manong Cabo namendlijk Baginda Rathoe zulthan machometh radja Itam",
        "HTR_UNCHECKED: Relasi kolegalitas triad penguasa hulu Batang Hari 1732; bukan klaim hubungan darah.",
    ),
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
        f"OK: added {len(NEW_HOLDERS)} holders & {len(NEW_KIN_EDGES)} kin_edges | "
        f"total holders={len(seed['holders'])}, kin_edges={len(seed['kin_edges'])}"
    )


if __name__ == "__main__":
    main()
