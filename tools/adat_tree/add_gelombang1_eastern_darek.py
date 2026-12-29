"""Integrasi Temuan Gelombang 1 — Sapuan Penuh 2.012 ZIP HTR VOC (Darek Timur, Jambi, & Barus).

Prinsip epistemik ketat:
- Seluruh entri berasal dari ekstrak verbatim Zenodo 11209325 (`data/research/htr_extracts/`)
  dan ditandai eksplisit `[gelombang1_eastern_darek_htr] [HTR_UNCHECKED]` hingga diverifikasi
  terhadap citra pindai Nationaal Archief (Gelombang 3).
- Memisahkan secara tegas homonim toponim:
  * Kerajaan Siguntur (Dharmasraya, Hulu Batang Hari — OBP Jambi 1708-1723: Baginda Ratoe)
    vs Negorij Siguntur (Pesisir Tarusan/Bayang — OBP Padang: Radja Nangsatti).
  * Soutan di Jamboe (ipar/wakil Radja Baros 1705-1726, NA 8499_0288)
    vs Kerajaan Jambu Lipo (0 hit di 1.055.539 halaman VOC 1681-1780).
- Idempoten: `.venv/bin/python -B tools/adat_tree/add_gelombang1_eastern_darek.py`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[gelombang1_eastern_darek_htr] [HTR_UNCHECKED]"

HTR_8466_0176 = "data/research/htr_extracts/NL-HaNA_1.04.02_8466_0176.txt"
HTR_8466_0177 = "data/research/htr_extracts/NL-HaNA_1.04.02_8466_0177.txt"
HTR_8450_0087 = "data/research/htr_extracts/NL-HaNA_1.04.02_8450_0087.txt"
HTR_8372_0091 = "data/research/htr_extracts/NL-HaNA_1.04.02_8372_0091.txt"
HTR_8504_0096 = "data/research/htr_extracts/NL-HaNA_1.04.02_8504_0096.txt"
HTR_8499_0288 = "data/research/htr_extracts/NL-HaNA_1.04.02_8499_0288.txt"
HTR_8377_0069 = "data/research/htr_extracts/NL-HaNA_1.04.02_8377_0069.txt"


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
        "note": f"{MARK} {note}",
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
    # 1. Rajo Tigo Selo (Pagaruyung - Sumpur Kudus - Buo) di OBP Jambi 1740 (NA 8466_0176-0177)
    H(
        "H:KEIZER_PAGARUYUNG_JAMBI_1740",
        "NAMED_UNBOUND",
        "den manacabosen keijser (paggerCoejong)",
        "Pagaruyung",
        "1740",
        "MINANGKABAU",
        [
            ev(
                HTR_8466_0177,
                7,
                11,
                "NA8466",
                "het manocabise rijk, in 3. vorstendommen bestond, in Name paggerCoejong, sompoe, en boeo: waar van het Eerst gem: den manacabosen keijser",
            )
        ],
        "Kesaksian Dato Melokang di Loji VOC Jambi (2 Feb 1740, fol. 152; verifikasi scan IIIF NA): raja pertama dari tiga kerajaan Minangkabau (Pagaruyung–Sumpur Kudus–Buo; jarak 'van hier veertig ... van elkander 2. dag reijsens', koreksi HTR 'stingen'→'stonden'), 44 tahun sebelum Marsden (1784).",
    ),
    H(
        "H:JDP_BEGINDE_DULJAWAL_SOMPOE_1740",
        "NAMED_UNBOUND",
        "Jan dipertuan begindo duljawal (vorstendom Sompoe)",
        "Sumpur Kudus (Sompoe) / Pagaruyung",
        "1740",
        "MINANGKABAU",
        [
            ev(
                HTR_8466_0176,
                23,
                25,
                "NA8466",
                "Bunnendese Loge van dipertuan beginde duljawal",
            ),
            ev(
                HTR_8466_0177,
                9,
                11,
                "NA8466",
                "paggerCoejong, sompoe, en boeo: waar van het Eerst gem: den manacabosen keijser, het 2=de den hier zijnde",
            ),
        ],
        "Pangeran kedua ('het 2=de den hier zijnde', Sompoe = Sumpur Kudus) yang berkunjung langsung ke Loji VOC Jambi 21 Jan 1740 sebelum pulang via Limun (scan IIIF NA: 'binnen dese Loge jan dipertuan begindo duljawal', koreksi HTR 'beginde'; barter 'ruijlden ... 31. thailen' emas).",
    ),
    H(
        "H:JDP_BOEO_MINANGKABAU_1740",
        "NAMED_UNBOUND",
        "Jan dipertuan di Boeo (vorstendom boeo)",
        "Buo (Boeo) / Pagaruyung",
        "1740",
        "MINANGKABAU",
        [
            ev(
                HTR_8466_0177,
                9,
                14,
                "NA8466",
                "het derde weederom een ander, jan dipertuan inbesitting had",
            )
        ],
        "Pangeran ketiga dari tiga kerajaan Minangkabau (Boeo = Buo, dalam skema Rajo Tigo Selo) yang sama-sama menyandang gelar Yang Dipertuan dan berhak menggantikan Kaisar Pagaruyung bila mangkat tanpa pewaris.",
    ),
    H(
        "H:DATO_MELOKANG_JAMBI_1740",
        "NAMED_UNBOUND",
        "Dato Melokang",
        "Pagaruyung",
        "1740",
        "MINANGKABAU",
        [
            ev(
                HTR_8466_0177,
                5,
                9,
                "NA8466",
                "quam dato melokang indese Log E: voor Contant eenige kleeden coopen",
            )
        ],
        "Informan Minangkabau di Loji VOC Jambi (2 Feb 1740) yang menjelaskan pembagian tiga kerajaan Pagaruyung–Sompoe–Boeo kepada residen VOC.",
    ),
    # 2. Kerajaan Siguntur (Dharmasraya, Hulu Batang Hari) di OBP Jambi 1708 & 1723
    H(
        "H:BAGINDA_RATOE_SIGUNTUR_DHARMASRAYA_1708",
        "NAMED_UNBOUND",
        "Baginda Ratoe (hooft van Sigontor, Dharmasraya)",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1708",
        "MINANGKABAU",
        [
            ev(
                HTR_8372_0091,
                11,
                14,
                "NA8372",
                "baginda ratoe, hooft van sigontor",
            ),
        ],
        "Penguasa Kerajaan Siguntur di hulu Batang Hari (Dharmasraya; gelar dinasti lokal Tuanku Bagindo Ratu) pada 5 Apr 1708 (fol. 83, scan IIIF NA: daftar 3 baris menjorok 'Baginda ratoe, hooft van sigontor' bersama Sitiung & Batoedjingi). BUKAN Siguntur Pesisir (Tarusan/Bayang).",
    ),
    H(
        "H:BAGINDA_RATOE_SIGUNTUR_DHARMASRAYA_1723",
        "NAMED_UNBOUND",
        "Baginda Ratoe (besitter van den Coningl. throon in Sigoentor)",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1723",
        "MINANGKABAU",
        [
            ev(
                HTR_8450_0087,
                21,
                24,
                "NA8450",
                "bagindaratoe besitter van den Coningl throon in de negorije sigoentor",
            ),
        ],
        "Penguasa Kerajaan Siguntur di hulu Batang Hari (Dharmasraya) pada 23 Mar / 28 Jun 1723 (fol. 75, scan IIIF NA) di bawah mandat Yang Dipertuan Pagaruyung (drie bovenlandse regenten unaniem; koreksi kritis HTR 'niet'→'met' pada cap bersama). Atestasi terpisah dari 1708 demi disiplin identitas.",
    ),
    H(
        "H:TOEAN_MOEHAMET_GAGAH_SIGUNTUR_1723",
        "NAMED_UNBOUND",
        "Toean Moehamet Gagah",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1723",
        "MINANGKABAU",
        [
            ev(
                HTR_8450_0087,
                23,
                25,
                "NA8450",
                "van sijn hoogh:t tou mahamet gagah",
            )
        ],
        "Rekan penguasa/pemegang cap bersama Baginda Ratoe di Siguntur (Dharmasraya) dalam surat 23 Mar / 28 Jun 1723 ke Pangeran Nattaningrat Jambi (scan IIIF NA fol. 75: 'Even als Een en tselve zegel is met [koreksi HTR: niet] dat van sijn hooght: bagindaratoe ... unaniem geworden sijnde').",
    ),
    H(
        "H:RADJA_MAHOMETH_BATOEDJINGI_SATION_1708",
        "NAMED_UNBOUND",
        "Radja Mahometh (Batoedjingi) & Sation [Sitiung]",
        "Sitiung & Batang Hari (Dharmasraya)",
        "1708",
        "MINANGKABAU",
        [
            ev(
                HTR_8372_0091,
                12,
                15,
                "NA8372",
                "radja mahometh d„o batoedjingi, en",
            )
        ],
        "Sekutu hulu Batang Hari yang dicatat bersama Baginda Ratoe (Siguntur Dharmasraya) dan Sation (Sitiung) dalam daftar pemimpin Minangkabau hulu di OBP Jambi 1708.",
    ),
    # 3. Padang Sibusuk (Sijunjung) 1712 & Syeikh Sijoenjong 1714
    H(
        "H:SOUTAN_MAHARADJA_PADANG_SIBUSUK_1712",
        "NAMED_UNBOUND",
        "Soutan Maharadja & ponglous van Padang Siboessoe",
        "Padang Sibusuk (Padang Siboessoe)",
        "1712",
        "MINANGKABAU",
        [
            ev(
                HTR_8504_0096,
                26,
                28,
                "NA8504",
                "ponglous van Padang siboessoe",
            )
        ],
        "Penerima/pengirim surat tertanggal 22 Des 1712 di OBP Padang; Padang Sibusuk juga muncul dalam daftar Koto Piliang pada memorandum adat 1716 (NA 8505_0025).",
    ),
    H(
        "H:SYEIKH_SIJOENJONG_1714",
        "NAMED_UNBOUND",
        "den priester / Touan Chieq Sijoenjong",
        "Minangkabau (pedalaman)",
        "1714",
        "MINANGKABAU",
        [
            ev(
                HTR_8377_0069,
                24,
                26,
                "NA8377",
                "den verwaanden priester sijoenjong, welke de uijtvoering op sig genomen",
            )
        ],
        "Tokoh keagamaan anti-VOC yang berulang kali disebut di OBP 1713-1735 (NA 8504, 8377, 8521, 8530). Keterkaitan nama 'Sijoenjong' dengan nagari Sijunjung belum diverifikasi paleografis.",
    ),
]

NEW_KIN_EDGES: list[dict] = [
    K(
        "KIN:BAROS_BEHUWDEN_BROEDER_SOUTAN_JAMBOE_1707",
        "H:RADJA_BAROS_BAROS_1707",
        "H:SUTAN_DJAMBU_BAROS_1707",
        "MARRIAGE_ALLIANCE",
        "sijnen behuwden, broeder",
        HTR_8499_0288,
        3,
        6,
        "NA8499",
        "uijtverkoren heeft radja baros sijnen behuwden, broeder soutan jamboe",
        "HTR_UNCHECKED: Istilah Belanda 'behuwden broeder' (ipar/saudara semenda) menegaskan relasi afinal Soutan di Jamboe sebagai wakil Radja Baros; BUKAN Kerajaan Jambu Lipo Sijunjung.",
        conf="MEDIUM",
    ),
    K(
        "KIN:TRIO_VORSTENDOMMEN_PAGARUYUNG_SOMPOE_1740",
        "H:KEIZER_PAGARUYUNG_JAMBI_1740",
        "H:JDP_BEGINDE_DULJAWAL_SOMPOE_1740",
        "SUCCESSION_WITHIN_KIN",
        "by afsterving van d=o keijser zonder Erven, geen Ander als een van haar beijde",
        HTR_8466_0177,
        9,
        17,
        "NA8466",
        "vermits by afsterving van d=o keijser zonder Erven, geen Ander als een van haar beijde, tot dat oppergezag tsoude benoemd worden",
        "HTR_UNCHECKED: Kesaksian Dato Melokang (OBP Jambi, 2 Feb 1740) menyatakan hak suksesi takhta Kaisar Pagaruyung berada di antara kedua Yang Dipertuan (Sompoe & Boeo).",
        conf="MEDIUM",
    ),
    K(
        "KIN:TRIO_VORSTENDOMMEN_PAGARUYUNG_BOEO_1740",
        "H:KEIZER_PAGARUYUNG_JAMBI_1740",
        "H:JDP_BOEO_MINANGKABAU_1740",
        "SUCCESSION_WITHIN_KIN",
        "by afsterving van d=o keijser zonder Erven, geen Ander als een van haar beijde",
        HTR_8466_0177,
        9,
        17,
        "NA8466",
        "vermits by afsterving van d=o keijser zonder Erven, geen Ander als een van haar beijde, tot dat oppergezag tsoude benoemd worden",
        "HTR_UNCHECKED: Kesaksian Dato Melokang (OBP Jambi, 2 Feb 1740) mengenai kedudukan Boeo (Buo) sebagai poros ketiga Rajo Tigo Selo yang berhak mewarisi oppergezag.",
        conf="MEDIUM",
    ),
    K(
        "KIN:SIGUNTUR_DHARMASRAYA_COSEAL_1723",
        "H:BAGINDA_RATOE_SIGUNTUR_DHARMASRAYA_1723",
        "H:TOEAN_MOEHAMET_GAGAH_SIGUNTUR_1723",
        "OTHER",
        "Even als Een en tselve zegel / drie bovenlandse regenten",
        HTR_8450_0087,
        32,
        43,
        "NA8450",
        "Even als Een en tselve zegel is",
        "HTR_UNCHECKED: Relasi kolegalitas cap bersama di bawah mandat Yang Dipertuan Pagaruyung (drie bovenlandse regenten di Siguntur Dharmasraya); bukan klaim hubungan darah.",
        conf="MEDIUM",
    ),
]


def main() -> None:
    seed = json.loads(SEED.read_text(encoding="utf-8"))

    # Remove prior runs of this script (idempotency)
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
