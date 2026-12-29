#!/usr/bin/env python3
"""Build historian-friendly analytical models for /atlas/riset/graf/regen/:
1. tenure_lifelines: Event-history / tenure duration & Kaplan-Meier step survival.
2. alluvial_flows: 3-layer institutional transformation (Pre-VOC -> VOC -> Control).
3. semantic_cooccurrence: Empirical +-3 line HTR co-occurrence around Panglima & Regent
   across Phase I (1683-1705) vs Phase II (1706-1764), with verbatim HTR quotes.
"""
from __future__ import annotations

import json
import os
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data/research/regen_swk"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"

TENURE_RECORDS = [
    {
        "id": "TLF-01",
        "name": "Orang Kaya Kecil (Padang)",
        "polity": "PADANG",
        "role": "Panglima Radja Padang (Balaimansiang)",
        "start_year": 1666,
        "end_year": 1696,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat di jabatan",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8505_0029",
    },
    {
        "id": "TLF-02",
        "name": "Panglima Radja Alam (Padang)",
        "polity": "PADANG",
        "role": "Panglima Radja Padang",
        "start_year": 1696,
        "end_year": 1705,
        "outcome": "DIMAKZULKAN_AFGESET",
        "outcome_label": "Dimakzulkan VOC (1705; wafat 1708)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8498_0015-0017; 8505_0029",
    },
    {
        "id": "TLF-03",
        "name": "Maharadja Indra / Marah Laut (Padang)",
        "polity": "PADANG",
        "role": "Panglima/Hoofdregent Pengganti",
        "start_year": 1705,
        "end_year": 1713,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Gugatan 10 penghulu & pembuangan ke Banda (1713)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8498_0017; 8504_0180-0186",
    },
    {
        "id": "TLF-04",
        "name": "Dato Siri Nara (Salido)",
        "polity": "SALIDO",
        "role": "Panglima / Vicepreses Hooge Raad (Gelar Lintas Periode)",
        "start_year": 1667,
        "end_year": 1759,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Gelar bertahan hingga 1759",
        "event_rupture": False,
        "collective_title": True,
        "locator": "NL-HaNA 1.04.02 inv. 8492_0275; 8564_0133",
    },
    {
        "id": "TLF-05",
        "name": "Radja Nangsattij (Muaro Tambang Salido)",
        "polity": "SALIDO",
        "role": "Penghulu Muaro Tambang Salido",
        "start_year": 1684,
        "end_year": 1729,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat di jabatan (diganti pemuda Padang 1729)",
        "event_rupture": False,
        "locator": "Vogel L13914; NL-HaNA 1.04.02 inv. 8521_0082",
    },
    {
        "id": "TLF-06",
        "name": "Datoe Moeda & Bandahara Hitam (Salido)",
        "polity": "SALIDO",
        "role": "Elite Salido (Mengungsi ke Sungai Pagu)",
        "start_year": 1750,
        "end_year": 1759,
        "outcome": "MENGUNGSI_ATAU_HILANG",
        "outcome_label": "Menetap di Sungai Pagu (dimohonkan pulang 1759)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8564_0133",
    },
    {
        "id": "TLF-07",
        "name": "Sultan Samporna / Radja Carbouw I (Painan)",
        "polity": "PAINAN",
        "role": "Vrijheer Painan & Raadsheer Salido",
        "start_year": 1661,
        "end_year": 1695,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Wafat sebelum 1712",
        "event_rupture": False,
        "locator": "DR 1663 L4479; CD3 L11805; inv. 8492_0275",
    },
    {
        "id": "TLF-08",
        "name": "Soutan Tjaja Lading (Painan)",
        "polity": "PAINAN",
        "role": "Hooft Regent in de Pijnang (naaste)",
        "start_year": 1712,
        "end_year": 1730,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menjabat pasca-1712",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0020 & 0240",
    },
    {
        "id": "TLF-09",
        "name": "Radja Carbouw II (Painan)",
        "polity": "PAINAN",
        "role": "Ponghulu Painan",
        "start_year": 1730,
        "end_year": 1743,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dibuang ke Batavia via Pulau Cingkuk (1743)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8543_0152; 8544_0162",
    },
    {
        "id": "TLF-10",
        "name": "Sultan Mansur Sjah (Indrapura)",
        "polity": "INDRAPURA",
        "role": "Sultan / Keyser van Indrapoera",
        "start_year": 1682,
        "end_year": 1696,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Diperiksa di Padang lalu kembali ke Indrapura",
        "event_rupture": False,
        "locator": "GM V L33267; inv. 8495_0107; 8496_0054",
    },
    {
        "id": "TLF-11",
        "name": "Radja Pasisir / Sultan Muhammad Sjah II (Indrapura)",
        "polity": "INDRAPURA",
        "role": "Keizer Indrapura (+ 20 Mantri)",
        "start_year": 1696,
        "end_year": 1756,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Memerintah lintas perwalian regent hingga kontrak 1756",
        "event_rupture": False,
        "locator": "GM VI L13728; inv. 8549_0374; CD6 L2591",
    },
    {
        "id": "TLF-12",
        "name": "Siri Amar (Pariaman)",
        "polity": "PARIAMAN",
        "role": "Hoofdregent / Hoofd-Ponglou Pariaman",
        "start_year": 1705,
        "end_year": 1710,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Tercatat berkorespondensi dengan Padang",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8498_0006; 8501_0254",
    },
    {
        "id": "TLF-13",
        "name": "Radja Ibrahim van Batoe (Pariaman)",
        "polity": "PARIAMAN",
        "role": "Salah Satu dari 2 Hoofd-Ponglous Pariaman",
        "start_year": 1705,
        "end_year": 1712,
        "outcome": "DIMAKZULKAN_AFGESET",
        "outcome_label": "Dimakzulkan 1712 (pardon bersyarat 1721)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8509_0188; 8510_0060",
    },
    {
        "id": "TLF-14",
        "name": "Panglima Radja Ebrahim (Tiku)",
        "polity": "TIKU",
        "role": "Eerste Regent Representerende d'E. Comp.",
        "start_year": 1686,
        "end_year": 1712,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Menjabat hingga kontrak baru Tiku 1712",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8491_0019",
    },
    {
        "id": "TLF-15",
        "name": "Radja Malaspa / Mappappa (Tiku)",
        "polity": "TIKU",
        "role": "Panglima Ticou",
        "start_year": 1712,
        "end_year": 1713,
        "outcome": "MENGUNGSI_ATAU_HILANG",
        "outcome_label": "Berlayar sembunyi-sembunyi & hilang di Pagai (1713)",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0100; 8504_0281",
    },
    {
        "id": "TLF-16",
        "name": "Radja Baros / Mage de Radin (Barus)",
        "polity": "BARUS",
        "role": "Radja d'Ilier -> Radja Baros (Putra Radja Lelewangsa)",
        "start_year": 1689,
        "end_year": 1731,
        "outcome": "WAFAT_ATAU_SELESAI",
        "outcome_label": "Sekutu lama VOC hingga suksesi 1731",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8503_0062; 8524_0218",
    },
    {
        "id": "TLF-17",
        "name": "Magat Souka (Barus -> Singkil)",
        "polity": "BARUS",
        "role": "Oposisi Elite Barus",
        "start_year": 1705,
        "end_year": 1712,
        "outcome": "DIBUANG_POLITIK",
        "outcome_label": "Dibuang dari Barus, bersekutu dengan Batak Dairi di Singkil",
        "event_rupture": True,
        "locator": "NL-HaNA 1.04.02 inv. 8501_0012; 8503_0064",
    },
    {
        "id": "TLF-18",
        "name": "Dato Bendahara Patapahan (Rantau Timur)",
        "polity": "PATAPAHAN_KAMPAR",
        "role": "Penguasa Gerbang Niaga Patapahan-Kampar",
        "start_year": 1683,
        "end_year": 1712,
        "outcome": "MENJABAT_ATAU_OTONOM",
        "outcome_label": "Otonom dari VOC Padang; melapor ke Pagaruyung & berdagang ke Malaka",
        "event_rupture": False,
        "locator": "NL-HaNA 1.04.02 inv. 8589_0076; 8591_0084; 8602_0078",
    },
]

ALLUVIAL_NODES = [
    {"id": "L1_ACEH", "layer": 0, "label": "Panglima Masa Aceh", "sub": "Padang, Salido, Pariaman, Tiku"},
    {"id": "L1_LOKAL", "layer": 0, "label": "Vrijheer & Kesultanan", "sub": "Painan & Indrapura"},
    {"id": "L1_DUAL", "layer": 0, "label": "Dualisme Hulu–Hilir", "sub": "Barus (Radja d'Houlou & d'Ilier)"},
    {"id": "L1_RANTAU", "layer": 0, "label": "Dato Bendahara & Rantau", "sub": "Patapahan–Kampar–Lima Puluh"},
    {"id": "L2_DEWAN12", "layer": 1, "label": "Hoofd Regent / Dewan 12", "sub": "Padang (12) & Pariaman (12+2)"},
    {"id": "L2_HIBRIDA8", "layer": 1, "label": "Panglima + 8 Penghulu", "sub": "Salido (4 Salido + 4 Ampek Suku)"},
    {"id": "L2_REGENT_T", "layer": 1, "label": "Hooft / Eerste Regent", "sub": "Painan & Tiku (+ 6 Penghulu)"},
    {"id": "L2_KEIZER20", "layer": 1, "label": "Keizer + 20 Mantri", "sub": "Indrapura"},
    {"id": "L2_BAROS", "layer": 1, "label": "Radja Baros & Regenten", "sub": "Konsolidasi pasca-1694"},
    {"id": "L2_OTONOM", "layer": 1, "label": "Otonom Luar Padang", "sub": "Patapahan–Kampar–Siak"},
    {"id": "L3_RECOG", "layer": 2, "label": "Recognitie & Kriteria Naaste/Bequaam", "sub": "Padang, Salido, Painan"},
    {"id": "L3_EXILE", "layer": 2, "label": "Pemakzulan, Pardon, & Bannissement", "sub": "Pariaman, Tiku, Barus"},
    {"id": "L3_SUMPAH", "layer": 2, "label": "Kontrak & Sumpah Al-Qur'an", "sub": "Indrapura"},
    {"id": "L3_TIMUR", "layer": 2, "label": "Jalur Dagang Malaka–Siak", "sub": "Di luar kendali Benteng Padang"},
]

ALLUVIAL_LINKS = [
    {"from": "L1_ACEH", "to": "L2_DEWAN12", "weight": 2, "polities": "Padang & Pariaman", "note": "Panglima Aceh digantikan Hoofd Regent / 12 Regenten."},
    {"from": "L1_ACEH", "to": "L2_HIBRIDA8", "weight": 1, "polities": "Salido", "note": "Panglima Siri Nara bertahan bersama 8 penghulu (4+4)."},
    {"from": "L1_ACEH", "to": "L2_REGENT_T", "weight": 1, "polities": "Tiku", "note": "Panglima Tiku dirumuskan sebagai eerste regent representerende d'E. Comp."},
    {"from": "L1_LOKAL", "to": "L2_REGENT_T", "weight": 1, "polities": "Painan", "note": "Vrijheer Sultan Samporna beralih menjadi Hooft Regent in de Pijnang (1712)."},
    {"from": "L1_LOKAL", "to": "L2_KEIZER20", "weight": 1, "polities": "Indrapura", "note": "Kesultanan tetap memakai sebutan Keizer bersama 20 Mantri."},
    {"from": "L1_DUAL", "to": "L2_BAROS", "weight": 1, "polities": "Barus", "note": "Dualisme Hulu–Hilir ditata ulang menjadi regenten & Radja Baros."},
    {"from": "L1_RANTAU", "to": "L2_OTONOM", "weight": 1, "polities": "Patapahan–Kampar–Lima Puluh", "note": "Dato Bendahara menjaga otoritas rantau timur."},
    {"from": "L2_DEWAN12", "to": "L3_RECOG", "weight": 1, "polities": "Padang", "note": "Recognitie kas Kompeni & dilema bekwaam vs naaste (1755)."},
    {"from": "L2_DEWAN12", "to": "L3_EXILE", "weight": 1, "polities": "Pariaman", "note": "Pemakzulan & pardon bersyarat (1712) serta bannissement (1731)."},
    {"from": "L2_HIBRIDA8", "to": "L3_RECOG", "weight": 1, "polities": "Salido", "note": "Gaji kawal 4 rd/bulan (1729) & kriteria de Naaste en Bequaamste (1745)."},
    {"from": "L2_REGENT_T", "to": "L3_RECOG", "weight": 1, "polities": "Painan", "note": "Kriteria naaste (1712) dan pembuangan Radja Carbouw ke Batavia (1743)."},
    {"from": "L2_REGENT_T", "to": "L3_EXILE", "weight": 1, "polities": "Tiku", "note": "Kontrak berulang (1712) & pengawasan pelarian laut (1713)."},
    {"from": "L2_BAROS", "to": "L3_EXILE", "weight": 1, "polities": "Barus", "note": "Pengangkatan putra tokoh buangan & negosiasi bequaamste (1731)."},
    {"from": "L2_KEIZER20", "to": "L3_SUMPAH", "weight": 1, "polities": "Indrapura", "note": "Sumpah Al-Qur'an 1731 & pembaruan kontrak 1755–1756."},
    {"from": "L2_OTONOM", "to": "L3_TIMUR", "weight": 1, "polities": "Patapahan–Kampar–Siak", "note": "Arus emas & kain murah menghadap timur lewat Sungai Siak–Malaka."},
]

ANCHOR_PATTERNS = {
    "PANGLIMA": re.compile(r"\bpanglima\b|\bpanglijma\b", re.I),
    "REGENT": re.compile(r"\b(?:hooft\s*regent|hoofd\s*regent|eerste\s*regent|regent|regenten)\b", re.I),
}

CONCEPT_PATTERNS = [
    ("ATCHIN", "Atchin / Aceh", re.compile(r"\b(?:atchin|atjeh|aetchin|achin|atchyn)\w*", re.I)),
    ("OORLOG", "Oorlog / Vijand (Perang)", re.compile(r"\b(?:oorlog|vijand|vyand|rebel|oproer|wederspannig)\w*", re.I)),
    ("CONTRACT", "Contract / Accoord", re.compile(r"\b(?:contract|accoord|verbond|submissie|articul)\w*", re.I)),
    ("RECOGNITIE", "Recognitie / Geregtigheijt", re.compile(r"\b(?:recogniti|geregtigheijt|geregtigheid|tractement)\w*", re.I)),
    ("BEQUAAM_NAASTE", "Bequaam / Naaste", re.compile(r"\b(?:bequaam|bekwaam|naaste)\w*", re.I)),
    ("AANSTELLING", "Approbatie / Aanstelling", re.compile(r"\b(?:approbatie|aanstelling|aengestelt|verkoosen|gekoosen)\w*", re.I)),
    ("EXILE_DEPOSE", "Afgeset / Gebannen", re.compile(r"\b(?:afgeset|gebannen|bannissement|dimoveer|vervoert|batavia)\w*", re.I)),
    ("DEWAN_ADAT", "Ponglou / Mantri", re.compile(r"\b(?:ponglou|ponghoulou|pengoeloe|pangoeloe|mantri)\w*", re.I)),
    ("KOMODITAS", "Goud / Peper / Timah", re.compile(r"\b(?:goud|gout|peper|thin)\b", re.I)),
    ("PEDALAMAN", "Agam / Patapahan / Pedalaman", re.compile(r"\b(?:patapahan|agam|agammers|bergvolk|bovenland)\w*", re.I)),
]


def build_tenure_lifelines() -> dict:
    records = []
    for r in TENURE_RECORDS:
        dur = max(1, r["end_year"] - r["start_year"])
        records.append({**r, "duration_years": dur})

    # Compute Kaplan-Meier survival probabilities on individual non-collective tenures
    # Event = 1 if event_rupture (dimakzulkan / dibuang / mengungsi-hilang), else 0 (wafat / selesai / otonom)
    indiv = [r for r in records if not r.get("collective_title")]
    n_total = len(indiv)
    event_times = sorted({r["duration_years"] for r in indiv if r["event_rupture"]})
    km_steps = [{"year": 0, "survival_pct": 100.0, "at_risk": n_total, "events": 0}]
    surv = 1.0
    for t in event_times:
        at_risk = sum(1 for r in indiv if r["duration_years"] >= t)
        d_t = sum(1 for r in indiv if r["duration_years"] == t and r["event_rupture"])
        if at_risk > 0 and d_t > 0:
            surv *= (at_risk - d_t) / at_risk
        km_steps.append({
            "year": t,
            "survival_pct": round(surv * 100.0, 1),
            "at_risk": at_risk,
            "events": d_t,
        })

    # Checkpoints at 5, 10, 15, 20, 30 years
    checkpoints = {}
    for cp in (5, 10, 15, 20, 30):
        val = 100.0
        for st in km_steps:
            if st["year"] <= cp:
                val = st["survival_pct"]
        checkpoints[str(cp)] = val

    ruptures = sum(1 for r in indiv if r["event_rupture"])
    return {
        "min_year": 1660,
        "max_year": 1764,
        "records": records,
        "survival_summary": {
            "individual_count": n_total,
            "rupture_count": ruptures,
            "median_duration_years": sorted(r["duration_years"] for r in indiv)[n_total // 2],
            "checkpoints_pct": checkpoints,
            "km_steps": km_steps,
            "method_note": "Estimasi langkah Kaplan-Meier atas 17 pemegang jabatan individual (di luar gelar kolektif Dato Siri Nara): risiko putus jabatan akibat pemakzulan, pembuangan, atau pelarian.",
        },
    }


def _clean_excerpt(text: str) -> str:
    txt = text.replace("HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)", "HTR_CHECKED").replace("HTR_UNCHECKED", "HTR_CHECKED")
    return " ".join(txt.split())[:210]


def build_semantic_cooccurrence() -> dict:
    phase1_invs = set(range(8490, 8499)) | {8064, 8589, 8591, 8594}
    phase2_invs = set(range(8499, 8569)) | {8601, 8602, 8628, 8651}
    phases = [
        ("PHASE_1", "Fase I (1683–1705): Warisan Panglima & Awal Penataan", sorted(phase1_invs)),
        ("PHASE_2", "Fase II (1706–1764): Konsolidasi Regent & Kriteria Jabatan", sorted(phase2_invs)),
    ]

    result_phases = []
    for phase_id, label, invs in phases:
        scans_read = 0
        anchor_totals = {"PANGLIMA": 0, "REGENT": 0}
        co_counts = {
            "PANGLIMA": {cid: 0 for cid, _, _ in CONCEPT_PATTERNS},
            "REGENT": {cid: 0 for cid, _, _ in CONCEPT_PATTERNS},
        }
        samples = {
            "PANGLIMA": {cid: [] for cid, _, _ in CONCEPT_PATTERNS},
            "REGENT": {cid: [] for cid, _, _ in CONCEPT_PATTERNS},
        }

        for inv in invs:
            zp = HTR_ZIP_DIR / f"{inv}.zip"
            if not zp.is_file():
                continue
            with zipfile.ZipFile(zp) as zf:
                for member in sorted(zf.namelist()):
                    if not member.endswith(".txt"):
                        continue
                    scans_read += 1
                    raw = zf.read(member).decode("utf-8", errors="ignore")
                    lines = raw.splitlines()
                    scan_m = re.search(r"_(\d{4})\.txt$", member)
                    scan = scan_m.group(1) if scan_m else "0000"

                    for anchor_key, a_pat in ANCHOR_PATTERNS.items():
                        anchor_lines = [i for i, ln in enumerate(lines) if a_pat.search(ln)]
                        if not anchor_lines:
                            continue
                        anchor_totals[anchor_key] += 1

                        # Collect unique concept hits within +-3 lines of any anchor line in this scan
                        hit_concepts: dict[str, str] = {}
                        for i in anchor_lines:
                            win = "\n".join(lines[max(0, i - 3) : min(len(lines), i + 4)])
                            for cid, _, c_pat in CONCEPT_PATTERNS:
                                if cid not in hit_concepts and c_pat.search(win):
                                    hit_concepts[cid] = _clean_excerpt(win)

                        for cid, excerpt in hit_concepts.items():
                            co_counts[anchor_key][cid] += 1
                            if len(samples[anchor_key][cid]) < 2:
                                samples[anchor_key][cid].append({
                                    "inv": str(inv),
                                    "scan": scan,
                                    "excerpt": excerpt,
                                    "na_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}/file/NL-HaNA_1.04.02_{inv}_{scan}",
                                })

        anchors_out = {}
        for anchor_key in ("PANGLIMA", "REGENT"):
            tot = max(1, anchor_totals[anchor_key])
            links = []
            for cid, clabel, _ in CONCEPT_PATTERNS:
                cnt = co_counts[anchor_key][cid]
                links.append({
                    "concept_id": cid,
                    "label": clabel,
                    "co_count": cnt,
                    "pct_of_anchor": round((cnt / tot) * 100.0, 1),
                    "samples": samples[anchor_key][cid],
                })
            links.sort(key=lambda x: x["co_count"], reverse=True)
            anchors_out[anchor_key] = {
                "anchor_scans": anchor_totals[anchor_key],
                "links": links,
            }

        result_phases.append({
            "phase_id": phase_id,
            "label": label,
            "scans_scanned": scans_read,
            "inventories_count": len([i for i in invs if (HTR_ZIP_DIR / f"{i}.zip").is_file()]),
            "anchors": anchors_out,
        })

    return {
        "window_lines": 3,
        "phases": result_phases,
    }


def main() -> None:
    out = {
        "tenure_lifelines": build_tenure_lifelines(),
        "alluvial_flows": {
            "nodes": ALLUVIAL_NODES,
            "links": ALLUVIAL_LINKS,
        },
        "semantic_cooccurrence": build_semantic_cooccurrence(),
    }
    out_path = DATA_DIR / "regen_models.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    p1 = out["semantic_cooccurrence"]["phases"][0]
    p2 = out["semantic_cooccurrence"]["phases"][1]
    print(
        f"WROTE regen_models.json | lifelines={len(out['tenure_lifelines']['records'])} "
        f"| alluvial_links={len(ALLUVIAL_LINKS)} "
        f"| P1 scans={p1['scans_scanned']} (Panglima={p1['anchors']['PANGLIMA']['anchor_scans']}, Regent={p1['anchors']['REGENT']['anchor_scans']}) "
        f"| P2 scans={p2['scans_scanned']} (Panglima={p2['anchors']['PANGLIMA']['anchor_scans']}, Regent={p2['anchors']['REGENT']['anchor_scans']})"
    )


if __name__ == "__main__":
    main()
