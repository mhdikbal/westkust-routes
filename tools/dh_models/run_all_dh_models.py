#!/usr/bin/env python3
"""Orchestrator paralel untuk menjalankan Model 1 s.d. Model 8 Digital Humanities."""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import ROOT, SUMMARY_OUT_PATH, ensure_dirs  # noqa: E402
import model1_archival_silence as m1  # noqa: E402
import model2_multilayer_brokerage as m2  # noqa: E402
import model3_semimarkov_survival as m3  # noqa: E402
import model4_signed_hawkes_audit as m4  # noqa: E402
import model5_calculative_enclosure as m5  # noqa: E402
import model5b_counter_accounting as m5b  # noqa: E402
import model6_semantic_drift_boomerang as m6  # noqa: E402
import model8_dyadic_causality_pagaruyung as m8  # noqa: E402

WORKERS = {
    "m1": m1.run,
    "m2": m2.run,
    "m3": m3.run,
    "m4": m4.run,
    "m5": m5.run,
    "m5b": m5b.run,
    "m6": m6.run,
    "m8": m8.run,
}


def _run_one(key: str) -> tuple[str, dict, float]:
    t0 = time.perf_counter()
    res = WORKERS[key]()
    return key, res, round(time.perf_counter() - t0, 2)


def main() -> None:
    ensure_dirs()
    t_start = time.perf_counter()
    results: dict[str, dict] = {}
    timings: dict[str, float] = {}

    with ProcessPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(_run_one, k): k for k in WORKERS}
        for fut in as_completed(futs):
            key, res, dt = fut.result()
            results[key] = res
            timings[key] = dt
            print(f"[OK] {key}: {res['title']} ({dt:.2f}s)")

    ordered = [results[k] for k in ("m1", "m2", "m3", "m4", "m5", "m5b", "m6", "m8")]
    spacy_rep_p = ROOT / "data/research/review/spacy_final_review_report.json"
    south_p = ROOT / "data/research/southern_corridor_htr_sweep.json"
    reg_p = ROOT / "data/research/place_registry/westkust_places_v2.json"
    w4_p = ROOT / "data/research/paleography_wave4_checklist.csv"

    spacy_rep = json.loads(spacy_rep_p.read_text(encoding="utf-8")) if spacy_rep_p.is_file() else {}
    south = json.loads(south_p.read_text(encoding="utf-8")) if south_p.is_file() else {}
    reg = json.loads(reg_p.read_text(encoding="utf-8")) if reg_p.is_file() else {}
    w4_checked = 0
    if w4_p.is_file():
        import csv
        with w4_p.open("r", encoding="utf-8", newline="") as f:
            w4_checked = sum(1 for r in csv.DictReader(f) if r.get("status") == "HTR_CHECKED")

    spacy_audit = {
        "epistemic_status": spacy_rep.get("epistemic_status", "SPACY_CANDIDATE_PENDING_REVIEW"),
        "adjudication_method": spacy_rep.get("adjudication_method", ""),
        "reviewed_date": spacy_rep.get("reviewed_date", ""),
        "toponyms_reviewed": spacy_rep.get("toponyms_reviewed", 0),
        "toponyms_approved_or_merged": spacy_rep.get("toponyms_approved_or_merged", 0),
        "actors_reviewed": spacy_rep.get("actors_reviewed", 0),
        "actors_approved_or_merged": spacy_rep.get("actors_approved_or_merged", 0),
        "precision_at_100": spacy_rep.get("precision_at_100", {}),
        "registry_places_count": len(reg.get("places", [])),
        "wave4_htr_checked": w4_checked,
        "southern_corridor_matched_folios": south.get("total_matched_folios", 0),
        "southern_corridor_hits_by_place": south.get("hits_by_place", {}),
    }

    payload = {
        "schema_version": "dh_models_summary_v1",
        "total_duration_sec": round(time.perf_counter() - t_start, 2),
        "timings_sec": timings,
        "models": ordered,
        "spacy_validation_audit": spacy_audit,
    }
    SUMMARY_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {SUMMARY_OUT_PATH} in {payload['total_duration_sec']:.2f}s")


if __name__ == "__main__":
    main()
