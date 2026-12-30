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

from common import SUMMARY_OUT_PATH, ensure_dirs  # noqa: E402
import model1_archival_silence as m1  # noqa: E402
import model2_multilayer_brokerage as m2  # noqa: E402
import model3_semimarkov_survival as m3  # noqa: E402
import model4_signed_hawkes_audit as m4  # noqa: E402
import model5_calculative_enclosure as m5  # noqa: E402
import model6_semantic_drift_boomerang as m6  # noqa: E402
import model8_dyadic_causality_pagaruyung as m8  # noqa: E402

WORKERS = {
    "m1": m1.run,
    "m2": m2.run,
    "m3": m3.run,
    "m4": m4.run,
    "m5": m5.run,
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

    with ProcessPoolExecutor(max_workers=7) as pool:
        futs = {pool.submit(_run_one, k): k for k in WORKERS}
        for fut in as_completed(futs):
            key, res, dt = fut.result()
            results[key] = res
            timings[key] = dt
            print(f"[OK] {key}: {res['title']} ({dt:.2f}s)")

    ordered = [results[k] for k in ("m1", "m2", "m3", "m4", "m5", "m6", "m8")]
    payload = {
        "schema_version": "dh_models_summary_v1",
        "total_duration_sec": round(time.perf_counter() - t_start, 2),
        "timings_sec": timings,
        "models": ordered,
    }
    SUMMARY_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {SUMMARY_OUT_PATH} in {payload['total_duration_sec']:.2f}s")


if __name__ == "__main__":
    main()
