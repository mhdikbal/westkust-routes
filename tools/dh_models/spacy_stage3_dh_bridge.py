#!/usr/bin/env python3
"""Stage 3 DH Integration Bridge: feeds curated spaCy Stage 1-2 & Ulakan 1751 signals into DH models."""
from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
STAGE1_JSON = ROOT / "data/research/spacy_discovery_stage1_summary.json"
STAGE2_TRIPLETS_CSV = ROOT / "data/research/spacy_signed_action_triplets.csv"
STAGE2_COMMODITIES_CSV = ROOT / "data/research/spacy_commodity_quantities.csv"
CURATED_AUDIT_JSON = ROOT / "data/research/spacy_curated_stage12_audit.json"
ULAKAN_CSV = ROOT / "data/research/diaspora_minang/diaspora_ulakan_1751_resistance.csv"
WESTKUST_FULL_JSON = ROOT / "data/research/spacy_westkust_full_summary.json"
OUT_JSON = ROOT / "data/research/dh_models/spacy_stage3_dh_signals.json"

EPISTEMIC_STATUS = "SPACY_CANDIDATE_PENDING_REVIEW"
BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)


def shannon_entropy(counts: Counter[str]) -> float:
    total = sum(counts.values())
    if total == 0:
        return 0.0
    h = 0.0
    for c in counts.values():
        p = c / total
        if p > 0:
            h -= p * math.log2(p)
    return round(h, 4)


def main() -> None:
    stage1 = json.loads(STAGE1_JSON.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_AUDIT_JSON.read_text(encoding="utf-8"))

    with STAGE2_TRIPLETS_CSV.open("r", encoding="utf-8", newline="") as f:
        triplets = list(csv.DictReader(f))
    with STAGE2_COMMODITIES_CSV.open("r", encoding="utf-8", newline="") as f:
        commodities = list(csv.DictReader(f))
    with ULAKAN_CSV.open("r", encoding="utf-8", newline="") as f:
        ulakan_rows = list(csv.DictReader(f))

    # 1. Model 3 (Markov): Local resistance & succession transition candidates
    markov_signals = {
        "ulakan_1751_case": {
            "polity": "Ulakan (Oulaccan)",
            "year": 1751,
            "locators": curated["ulakan_1751_local_resistance_dossier"]["locators"],
            "source_tier": "HTR_CHECKED",
            "transitions": [
                {
                    "actor_or_group": "Southan Abdul Jaliel (Hoofdregent Ulakan)",
                    "from_state": "COOPERATIVE_REGENT",
                    "to_state": "DEPOSED_HONORABLY",
                    "mechanism": "Replaced by Radja Gering ('behoudens zijn fatsoen') on 26 Nov 1751",
                    "cannot_link_guard": "SOUTHAN_ABDUL_JALIEL_ULAKAN_NON_GALLOP_PAGARUYUNG",
                },
                {
                    "actor_or_group": "Bagindo Malim, Radja Macoeto, Pallawan Bassaar",
                    "from_state": "COOPERATIVE_REGENT",
                    "to_state": "LOCAL_RESISTANCE_EXILE_BATAVIA",
                    "mechanism": "Arrested in Fort Padang & exiled to Batavia (26 Nov 1751)",
                    "cannot_link_guard": "PASS",
                },
                {
                    "actor_or_group": "7 Penghulu Suku (Datuak Panyalai, Paduko Magek, Datuak Jambak, Datuak Tanjuang, Datuak Sikumbang, Raja di Hilir, Paduka Sri Indau)",
                    "from_state": "NAGARI_OFFICE_HOLDER",
                    "to_state": "LOCAL_RESISTANCE_PERMANENT_BANISHMENT",
                    "mechanism": "Permanent banishment, house razing, Malay warning pillar (26 Nov 1751)",
                    "cannot_link_guard": "PASS",
                },
            ],
            "diaspora_records_linked": len(ulakan_rows),
        },
        "stage1_new_actor_pool_size": stage1["counts_by_category"].get("CANDIDATE_ELITE_ACTOR", 0),
        "epistemic_status": EPISTEMIC_STATUS,
    }

    # 2. Model 4 (Signed Hawkes): Dyadic signed conflict vs diplomacy counts
    dyad_agg: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"pos": 0, "neg": 0, "total": 0, "guards": set()}
    )
    trigger_counts: Counter[str] = Counter()
    for t in triplets:
        a, b = sorted([t["entity_a"], t["entity_b"]])
        d = dyad_agg[(a, b)]
        d["total"] += 1
        if t["sign"] == "1":
            d["pos"] += 1
        else:
            d["neg"] += 1
        if t["cannot_link_guard"] != "PASS":
            d["guards"].add(t["cannot_link_guard"])
        trigger_counts[t["action_trigger"]] += 1

    hawkes_dyads = [
        {
            "entity_pair": f"{a} <-> {b}",
            "total": st["total"],
            "diplomacy_pos": st["pos"],
            "conflict_neg": st["neg"],
            "net_signed_score": st["pos"] - st["neg"],
            "cannot_link_guards": sorted(st["guards"]),
            "epistemic_status": EPISTEMIC_STATUS,
        }
        for (a, b), st in sorted(dyad_agg.items(), key=lambda x: -x[1]["total"])
    ]

    # 3. Model 6 (Entropy & Semantic Drift): VOC-centric -> Local-centric decentering
    entropy_signals = {
        "trigger_shannon_entropy_bits": shannon_entropy(trigger_counts),
        "unique_action_triggers": len(trigger_counts),
        "total_signed_triplets": len(triplets),
        "voc_centric_to_local_centric_lexicon": [
            {
                "voc_archival_term": "schelmen / verraders",
                "local_centric_recoding": "LOCAL_RESISTANCE_CROSS_SUKU",
                "evidence_folio": "NL-HaNA 1.04.02 inv. 8553 scan 0451",
            },
            {
                "voc_archival_term": "rebell (Rebell Sjakat)",
                "local_centric_recoding": "ANTI_VOC_ARMED_COALITION_PAKANDANGAN_SUNUR",
                "evidence_folio": "NL-HaNA 1.04.02 inv. 8553 scan 0202",
            },
            {
                "voc_archival_term": "troubles met den Vorst van Paggeroeiong",
                "local_centric_recoding": "PAGARUYUNG_ULAMA_COUNTER_ALLIANCE_40_PRIESTERS",
                "evidence_folio": "NL-HaNA 1.04.02 inv. 8553 scans 0208 & 0447",
            },
        ],
        "epistemic_status": EPISTEMIC_STATUS,
    }

    # 4. Model 5 (Calculative Enclosure & Commodity Flows)
    comm_by_type = Counter(c["commodity"] for c in commodities)
    explicit_samples = [
        {
            "qty_id": c["qty_id"],
            "folio": c["folio"],
            "polity_loc": c["polity_loc"],
            "quantity_raw": c["quantity_raw"],
            "unit": c["unit"],
            "commodity": c["commodity"],
        }
        for c in commodities
        if c["commodity"] != "FISCAL_CURRENCY_UNSPECIFIED"
    ]
    commodity_signals = {
        "total_extractions": len(commodities),
        "counts_by_commodity": dict(comm_by_type.most_common()),
        "explicit_commodity_samples": explicit_samples[:20],
        "epistemic_status": EPISTEMIC_STATUS,
    }

    wk_full = json.loads(WESTKUST_FULL_JSON.read_text(encoding="utf-8")) if WESTKUST_FULL_JSON.is_file() else {}
    final_review_path = ROOT / "data/research/review/spacy_final_review_report.json"
    final_review_gate = json.loads(final_review_path.read_text(encoding="utf-8")) if final_review_path.is_file() else None

    payload = {
        "schema": "spacy_stage3_dh_signals_v1",
        "epistemic_status": EPISTEMIC_STATUS,
        "model3_markov_resistance_signals": markov_signals,
        "model4_signed_hawkes_candidates": {
            "total_dyads": len(hawkes_dyads),
            "top20_dyads": hawkes_dyads[:20],
        },
        "model6_entropy_voc_decentering": entropy_signals,
        "model5_commodity_fiscal_signals": commodity_signals,
        "westkust_full_66k_mining": {
            "epistemic_status": EPISTEMIC_STATUS,
            "zips_scanned": wk_full.get("zips_scanned", 0),
            "pages_scanned": wk_full.get("pages_scanned", 0),
            "relevant_westkust_pages": wk_full.get("relevant_westkust_pages", 0),
            "counts": wk_full.get("counts", {}),
            "zone_folio_counts": wk_full.get("zone_folio_counts", {}),
            "triplets_by_category": wk_full.get("triplets_by_category", {}),
            "top10_dyads": (wk_full.get("top25_dyadic_signed_pairs") or [])[:10],
        },
        "cannot_link_disambiguations": curated["cannot_link_disambiguations"],
    }
    if final_review_gate is not None:
        payload["final_review_gate"] = final_review_gate

    out_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    m = BANNED_OVERCLAIM_RE.search(out_text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(out_text, encoding="utf-8")
    print(
        f"Stage 3 DH bridge written -> {OUT_JSON.relative_to(ROOT)} | "
        f"dyads={len(hawkes_dyads)} | entropy_bits={entropy_signals['trigger_shannon_entropy_bits']} | "
        f"commodities={len(commodities)}"
    )


if __name__ == "__main__":
    main()
