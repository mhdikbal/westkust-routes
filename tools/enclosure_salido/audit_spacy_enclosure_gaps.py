#!/usr/bin/env python3
"""Audit cakupan pemodelan Enclosure Enclave Salido terhadap temuan Gelombang 4 IIIF dan hasil spaCy NLP.

Read-only terhadap korpus utama; menghasilkan:
data/research/enclosure_salido/spacy_enclosure_gap_audit.json
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENCLOSURE_JSON = ROOT / "tools/enclosure_salido/web/data/enclosure_data.json"
SPACY_COMMODITIES_CSV = ROOT / "data/research/spacy_westkust_full_commodities.csv"
SPACY_TRIPLETS_CSV = ROOT / "data/research/spacy_westkust_full_triplets.csv"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"
OUT_JSON = ROOT / "data/research/enclosure_salido/spacy_enclosure_gap_audit.json"

SALIDO_KW = (
    "salido",
    "sillida",
    "zilida",
    "goudmijn",
    "goud mijn",
    "mijnwerk",
    "bergwerk",
    "beneden pagger",
    "boven pagger",
    "cingkuk",
    "chinco",
)
HIGH_SIGNAL_COMMODITIES = {
    "slaven",
    "slavinnen",
    "slaaf",
    "slavin",
    "erts",
    "goud",
    "gout",
    "buskruit",
    "kruit",
    "rijst",
}


def main() -> None:
    enc = json.loads(ENCLOSURE_JSON.read_text(encoding="utf-8"))
    enc_text = json.dumps(enc, ensure_ascii=False).lower()

    enc_folios: set[str] = set()
    for p in enc.get("htr_packets", []):
        enc_folios.add(f"{p.get('inventory')}_{p.get('scan')}")
    for ev in enc.get("evidence", []):
        blob = f"{ev.get('file_path', '')} {ev.get('source_citation', '')}"
        for m in re.findall(r"(\d{4}_\d{4})", blob):
            enc_folios.add(m)

    wave4_folios = []
    if WAVE4_CSV.is_file():
        with WAVE4_CSV.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                fol = f"{row.get('inventory', '').strip()}_{row.get('scan', '').strip()}"
                wave4_folios.append(
                    {
                        "folio": fol,
                        "theme": row.get("theme", ""),
                        "status": row.get("verification_status", ""),
                        "in_enclosure": fol in enc_folios or fol.lower() in enc_text,
                    }
                )

    recent_checks_spec = [
        ("Thomas de Lima (DeLima.docx 1681 / Bantal 1687)", ["de lima", "7619_0557", "8492_0322"]),
        ("Amping Parak 1705 (8498_0393)", ["8498_0393", "piaman parak", "pramanparak"]),
        ("Lakitan-Pelangai 1686 (8491_0266)", ["8491_0266"]),
        ("Panglima Zilida / Kepala Kerbau 1705 (8498_0357)", ["8498_0357"]),
        ("Ulakan 1751 (8553_0447-0453)", ["8553_0447", "8553_0451"]),
        ("Natal Matrilineal 1751 (8553_0445-0446)", ["8553_0446", "sapuluboa"]),
    ]
    recent_discoveries = []
    for label, pats in recent_checks_spec:
        hits = [p for p in pats if p in enc_text]
        recent_discoveries.append(
            {
                "topic": label,
                "matched_tokens": hits,
                "status": "TERCAKUP_SEBAGIAN" if hits else "BELUM_MASUK",
            }
        )

    unseen_comm_by_type: Counter[str] = Counter()
    unseen_comm_folios: set[str] = set()
    high_signal_candidates = []
    seen_high: set[str] = set()

    with SPACY_COMMODITIES_CSV.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            snip = r.get("sentence_snippet", "")
            low = f"{snip} {r.get('commodity', '')}".lower()
            comm = r.get("commodity", "")
            if not any(w in low for w in SALIDO_KW + ("slaaf", "slavin", "slaven", "erts")):
                continue
            m = re.search(r"(\d{4}_\d{4})", r.get("folio", "") or r.get("doc_id", ""))
            if not m or m.group(1) in enc_folios:
                continue
            fol = m.group(1)
            unseen_comm_by_type[comm] += 1
            unseen_comm_folios.add(fol)

            if comm in HIGH_SIGNAL_COMMODITIES and any(w in snip.lower() for w in SALIDO_KW) and fol not in seen_high:
                seen_high.add(fol)
                high_signal_candidates.append(
                    {
                        "folio": fol,
                        "inventory": fol.split("_")[0],
                        "commodity": comm,
                        "quantity_raw": r.get("quantity_raw", ""),
                        "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
                        "source_tier": "HTR_UNCHECKED",
                        "snippet": snip[:220],
                    }
                )

    unseen_triplet_folios: set[str] = set()
    unseen_triplets_count = 0
    with SPACY_TRIPLETS_CSV.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            blob = f"{r.get('sentence_snippet', '')} {r.get('source_actor', '')} {r.get('target_actor', '')}".lower()
            if not any(w in blob for w in ("salido", "sillida", "zilida", "goudmijn", "mijnwerk", "cingkuk", "chinco", "slaven", "slaaf", "slavin")):
                continue
            m = re.search(r"(\d{4}_\d{4})", r.get("folio", "") or r.get("doc_id", ""))
            if not m or m.group(1) in enc_folios:
                continue
            unseen_triplets_count += 1
            unseen_triplet_folios.add(m.group(1))

    priority_clusters = [
        {
            "cluster_id": "LEDGER_1685_1686_INV_8360",
            "title": "Buku Besar Tambang Emas Salido 1685–1686 (inv. 8360)",
            "folios": ["8360_0028", "8360_0030", "8360_0060", "8360_0063", "8360_0127", "8360_0157", "8360_0171", "8360_0174"],
            "relevance": "Menutup celah neraca 1685–1686 pada E1 (termasuk catatan 440 lb erts f 236:12:14 dan Zuijder werk 1e zoort).",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
        {
            "cluster_id": "RUNAWAY_SLAVE_TREATY_INV_7663",
            "title": "Pasal Ekstradisi Budak Pelarian Cingkuk–Salido–Tambang (inv. 7663_0309)",
            "folios": ["7663_0309"],
            "relevance": "Klausa perjanjian pelarian budak dan pegawai VOC dari Pulau Cingkuk, Salido, dan tambang emas.",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
        {
            "cluster_id": "ASSAY_REPORTS_1690_INV_8494",
            "title": "Laporan Uji Kadar Bijih Salido kepada Commandeur Salomon Lesage (1690, inv. 8494)",
            "folios": ["8494_0368", "8494_0370", "8494_0371"],
            "relevance": "Memperkaya E5 (standar assay centenaar / 100 pond bijih tambang Salido).",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
        {
            "cluster_id": "MINE_LEASE_1712_INV_8503",
            "title": "Penurunan Sewa Tambang Salido ke 80 Rx (1712, inv. 8503_0321)",
            "folios": ["8503_0321"],
            "relevance": "Memperpanjang jejak sewa tambang Salido 8 tahun lebih awal daripada catatan sewa 1720 di E1.",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
        {
            "cluster_id": "PRE_LIQUIDATION_PROVISIONS_1736_INV_8463",
            "title": "Pasokan 60 Lasten Beras & 20 Tong Bir Salido (9 Apr 1736, inv. 8463_0059)",
            "folios": ["8463_0059"],
            "relevance": "Menambah data logistik pangan dan minuman menjelang fase likuidasi Salido 1737–1738 (E4 / Buku Gaji).",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
        {
            "cluster_id": "BENEDEN_PAGGER_SLAVES_INV_7531",
            "title": "Budak di Beneden Pagger & Interaksi Kapal Inggris–Mardijker (inv. 7531_0417)",
            "folios": ["7531_0417"],
            "relevance": "Menambah potret mikro interaksi budak Beneden Pagger dengan orang Inggris dan mardijker.",
            "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        },
    ]

    report = {
        "schema": "spacy_enclosure_gap_audit/1",
        "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        "enclosure_summary": {
            "covered_unique_folios": len(enc_folios),
            "htr_packets_total": len(enc.get("htr_packets", [])),
            "evidence_total": len(enc.get("evidence", [])),
            "mine_economics_rows": len(enc.get("mine_economics", [])),
            "visum_acts": len(enc.get("visum_afschrijving", [])),
        },
        "recent_discoveries_coverage": recent_discoveries,
        "wave4_htr_checked_in_enclosure": {
            "total": len(wave4_folios),
            "present": sum(1 for w in wave4_folios if w["in_enclosure"]),
            "missing": sum(1 for w in wave4_folios if not w["in_enclosure"]),
            "items": wave4_folios,
        },
        "spacy_unseen_summary": {
            "unseen_commodity_rows": sum(unseen_comm_by_type.values()),
            "unseen_commodity_unique_folios": len(unseen_comm_folios),
            "top_unseen_commodities": dict(unseen_comm_by_type.most_common(12)),
            "high_signal_salido_mine_folios_count": len(high_signal_candidates),
            "unseen_triplet_rows": unseen_triplets_count,
            "unseen_triplet_unique_folios": len(unseen_triplet_folios),
        },
        "priority_enclosure_clusters": priority_clusters,
        "high_signal_candidates": high_signal_candidates,
    }

    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"WROTE {OUT_JSON.relative_to(ROOT)} | covered={len(enc_folios)} | "
        f"wave4_missing={report['wave4_htr_checked_in_enclosure']['missing']}/{len(wave4_folios)} | "
        f"high_signal_spacy={len(high_signal_candidates)} | "
        f"unseen_comm={report['spacy_unseen_summary']['unseen_commodity_rows']} | "
        f"unseen_triplets={unseen_triplets_count}"
    )


if __name__ == "__main__":
    main()
