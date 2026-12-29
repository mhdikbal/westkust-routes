"""Integrasi Saksi Paralel Cetak (KORPUS_CETAK) Paket 2 untuk Koridor Batang Hari & Tanah Datar.

Menambahkan bukti cetak primer dari Generale Missiven VIII (27 Mar 1726, hlm. 47) dan
Generale Missiven XII (1751, hlm. 107) ke adat_tree_seed.json sebagai penyeimbang
cetak independen atas temuan HTR OBP Jambi 1708-1740.
Idempoten: `.venv/bin/python -B tools/adat_tree/add_paket2_printed_east_witnesses.py`
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data/research/adat_tree/adat_tree_seed.json"
MARK = "[paket2_printed_east_witness]"

GM_08 = "docs/GM/GLOBALISE/GM_8.txt"
GM_12 = "docs/GM/GLOBALISE/GM_12.txt"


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
        "H:BAGINDA_RATOE_SIGUNTUR_DHARMASRAYA_1726_GM8",
        "NAMED_UNBOUND",
        "den Maningcabosen Vorst Baginda Ratoe",
        "Siguntur (Dharmasraya, Hulu Batang Hari)",
        "1726",
        [
            ev(
                GM_08,
                2061,
                2064,
                "GM08",
                "den Maningcabosen Vorst Baginda Ratoe met sijn confrater Radja Itam in oorlog geraakt",
            )
        ],
        "Saksi paralel cetak (KORPUS_CETAK, GM VIII 27 Mar 1726 hlm. 47) atas Baginda Ratoe Siguntur Dharmasraya yang bersengketa dengan confrater-nya Radja Itam soal 4 adik pangeran Jambi.",
    ),
    H(
        "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1726_GM8",
        "NAMED_UNBOUND",
        "sijn confrater Radja Itam",
        "Sitiung & Batang Hari (Dharmasraya)",
        "1726",
        [
            ev(
                GM_08,
                2061,
                2064,
                "GM08",
                "den Maningcabosen Vorst Baginda Ratoe met sijn confrater Radja Itam in oorlog geraakt",
            )
        ],
        "Saksi paralel cetak (KORPUS_CETAK, GM VIII 27 Mar 1726 hlm. 47) atas Radja Itam (Sitiung / Sation) sebagai confrater Baginda Ratoe di hulu Batang Hari.",
    ),
    H(
        "H:POETRI_SMELAN_JAMBI_FORGED_LETTER_1726_GM8",
        "NAMED_UNBOUND",
        "de Maningcabose Vorstin Poetri Smelan (rujukan surat palsu di Jambi)",
        "Pagaruyung",
        "1726",
        [
            ev(
                GM_08,
                2065,
                2067,
                "GM08",
                "omme door een gefingeerden brief van",
            ),
            ev(
                GM_08,
                2066,
                2068,
                "GM08",
                "de Maningcabose Vorstin Poetri Smelan de aldaar remoreerende goudgravers",
            ),
        ],
        "Saksi cetak (KORPUS_CETAK, GM VIII 27 Mar 1726 hlm. 47) mengenai penggunaan surat palsu (gefingeerden brief) mengatasnamakan Putri Jamilan untuk memobilisasi pendulang emas di hulu Jambi.",
    ),
    H(
        "H:VIER_HOOFDEN_TANADATAR_LIMOEN_1751_GM12",
        "COLLECTIVE_SPEAKER",
        "de vier hoofden op Tanadatar",
        "Pagaruyung",
        "1751",
        [
            ev(
                GM_12,
                4984,
                4989,
                "GM12",
                "om het district van Limoen, gelegen onder het Jambijse gebied, aan zijn land te",
            ),
            ev(
                GM_12,
                4986,
                4989,
                "GM12",
                "selfs aan de vier hoofden op Tanadatar eenen brief geschreven",
            ),
        ],
        "Saksi cetak (KORPUS_CETAK, GM XII 1751 hlm. 107) tentang surat Sultan Palembang langsung kepada empat kepala Tanah Datar (padanan Basa Ampek Balai) demi mengalihkan distrik emas Limun dari Jambi.",
    ),
]

NEW_KIN_EDGES: list[dict] = [
    {
        "edge_id": "KIN:GM8_CONFRATER_BAGINDA_RATOE_RADJA_ITAM_1726",
        "from_id": "H:BAGINDA_RATOE_SIGUNTUR_DHARMASRAYA_1726_GM8",
        "to_id": "H:RADJA_ITAM_SITIUNG_BATANG_HARI_1726_GM8",
        "relation_type": "OTHER",
        "kin_term_source": "sijn confrater",
        "attested_by_source": True,
        "confidence": "HIGH",
        "locator": {"file": GM_08, "line_start": 2061, "line_end": 2064, "volume": "GM08"},
        "quote": "den Maningcabosen Vorst Baginda Ratoe met sijn confrater Radja Itam in oorlog geraakt",
        "interpretation_caveat": "KORPUS_CETAK (GM VIII 27 Mar 1726 hlm. 47): Istilah 'confrater' menunjukkan kesejajaran kolegalitas sesama penguasa hulu Batang Hari, bukan klaim hubungan darah.",
    }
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
        f"OK: added {len(NEW_HOLDERS)} printed KORPUS_CETAK holders & {len(NEW_KIN_EDGES)} edge | "
        f"total holders={len(seed['holders'])}, kin_edges={len(seed['kin_edges'])}"
    )


if __name__ == "__main__":
    main()
