#!/usr/bin/env python3
"""Audit denominator, Wilson 95% CI, dan Transition Gate untuk Model 2 Rantai Markov.

Prinsip metodologis:
- Stdlib-only, deterministik, TIDAK menimpa markov_transition_matrix.csv lama.
- Membandingkan 3 lapisan:
  1) legacy_baseline_101: data/export/dominion_sequence.csv (101 baris, 19 fort)
  2) corpus_345_verified_only: linimasa_events.csv ber-fort_name & ber-dominion_status (non-HTR_UNCHECKED)
  3) corpus_345_all_including_htr_unchecked: semua baris ber-fort_name & ber-dominion_status
- Melaporkan transition gate audit per pasangan berurutan (same-year ties, self-reaffirmation,
  dan perubahan status pada tahun menaik ketat) agar terhubung langsung dengan temuan
  Eligible transitions = 0 pada overlay enam lokus.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
LEGACY_SEQ_CSV = ROOT / "data/export/dominion_sequence.csv"
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"
OUT_EXPORT = ROOT / "data/export/model2_markov_audit.json"
OUT_STATIC = ROOT / "frontend/map_app/static/map_app/data/model2_markov_audit_v1.json"

STATES = (
    "aceh_dominion",
    "voc_alliance",
    "independence",
    "relapse_aceh",
    "foreign_orbit",
    "voc_withdrawal",
    "internal_conflict",
)
WILSON_Z = 1.959963984540054


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_htr_unchecked(row: dict[str, str]) -> bool:
    hay = " ".join([
        row.get("source_document", ""),
        row.get("notes", ""),
        row.get("tags", ""),
    ])
    return "HTR_UNCHECKED" in hay


def wilson_ci(p: float, n: int, z: float = WILSON_Z) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = (z * math.sqrt(max(0.0, p * (1.0 - p) / n + z2 / (4.0 * n * n)))) / denom
    return (round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4))


def analyze_sequences(rows: list[dict[str, Any]], dataset_id: str) -> dict[str, Any]:
    counts: dict[str, dict[str, int]] = {s: {t: 0 for t in STATES} for s in STATES}
    state_row_counts: dict[str, int] = {s: 0 for s in STATES}
    by_fort: dict[str, list[dict[str, Any]]] = {}

    for idx, r in enumerate(rows):
        fort = r["fort_name"]
        st = r["dominion_status"]
        state_row_counts[st] += 1
        by_fort.setdefault(fort, []).append({**r, "_orig_idx": idx})

    total_pairs = 0
    strictly_ordered_pairs = 0
    same_year_tie_pairs = 0
    self_reaffirmation_pairs = 0
    state_change_pairs = 0
    strict_verified_state_change_pairs = 0

    for fort in sorted(by_fort):
        seq = sorted(by_fort[fort], key=lambda item: (item["year"], item["_orig_idx"]))
        for a, b in zip(seq, seq[1:]):
            sa, sb = a["dominion_status"], b["dominion_status"]
            counts[sa][sb] += 1
            total_pairs += 1
            strict_order = b["year"] > a["year"]
            if strict_order:
                strictly_ordered_pairs += 1
            else:
                same_year_tie_pairs += 1
            if sa == sb:
                self_reaffirmation_pairs += 1
            else:
                state_change_pairs += 1
                if strict_order and (not a["is_htr_unchecked"]) and (not b["is_htr_unchecked"]):
                    strict_verified_state_change_pairs += 1

    probs: dict[str, dict[str, float | None]] = {}
    state_stats: list[dict[str, Any]] = []
    for s in STATES:
        n_out = sum(counts[s].values())
        if n_out == 0:
            probs[s] = {t: None for t in STATES}
            state_stats.append({
                "state": s,
                "n_rows": state_row_counts[s],
                "n_outgoing": 0,
                "p_self": None,
                "ci95_lo": None,
                "ci95_hi": None,
                "e_dwell": None,
                "note": "n=0 observasi transisi keluar",
            })
            continue
        probs[s] = {t: round(counts[s][t] / n_out, 4) for t in STATES}
        p_self = counts[s][s] / n_out
        lo, hi = wilson_ci(p_self, n_out)
        e_dwell = round(1.0 / (1.0 - p_self), 3) if p_self < 1.0 else None
        note = "absorbing di sampel ini (data tipis)" if p_self >= 1.0 else ("sampel kecil (n<10)" if n_out < 10 else "ok")
        state_stats.append({
            "state": s,
            "n_rows": state_row_counts[s],
            "n_outgoing": n_out,
            "p_self": round(p_self, 4),
            "ci95_lo": lo,
            "ci95_hi": hi,
            "e_dwell": e_dwell,
            "note": note,
        })

    return {
        "dataset_id": dataset_id,
        "transition_gate_audit": {
            "total_status_rows": len(rows),
            "n_forts": len(by_fort),
            "total_pairs": total_pairs,
            "strictly_ordered_pairs": strictly_ordered_pairs,
            "same_year_tie_pairs": same_year_tie_pairs,
            "self_reaffirmation_pairs": self_reaffirmation_pairs,
            "state_change_pairs": state_change_pairs,
            "strict_verified_state_change_pairs": strict_verified_state_change_pairs,
        },
        "state_stats": state_stats,
        "counts": counts,
        "probs": probs,
    }


def load_legacy_rows() -> list[dict[str, Any]]:
    out = []
    with LEGACY_SEQ_CSV.open("r", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            fort = (r.get("fort_name") or "").strip()
            st = (r.get("dominion_status") or "").strip()
            yr = (r.get("year") or "").strip()
            if fort and yr and st in STATES:
                out.append({
                    "fort_name": fort,
                    "dominion_status": st,
                    "year": int(yr),
                    "is_htr_unchecked": False,
                })
    return out


def load_linimasa_rows() -> list[dict[str, Any]]:
    out = []
    with LINIMASA_CSV.open("r", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            fort = (r.get("fort_name") or "").strip()
            st = (r.get("dominion_status") or "").strip()
            yr = (r.get("year") or "").strip()
            if fort and yr and st in STATES:
                out.append({
                    "fort_name": fort,
                    "dominion_status": st,
                    "year": int(yr),
                    "is_htr_unchecked": is_htr_unchecked(r),
                })
    return out


def build_payload() -> dict[str, Any]:
    legacy_rows = load_legacy_rows()
    lin_all = load_linimasa_rows()
    lin_verified = [r for r in lin_all if not r["is_htr_unchecked"]]

    return {
        "schema_version": "model2_markov_audit_v1",
        "sources": {
            "legacy_baseline_csv": {
                "path": "data/export/dominion_sequence.csv",
                "sha256": sha256_file(LEGACY_SEQ_CSV),
            },
            "linimasa_csv": {
                "path": "data/research/linimasa_events.csv",
                "sha256": sha256_file(LINIMASA_CSV),
            },
        },
        "states": list(STATES),
        "governance": {
            "model_id": "MODEL2_MARKOV",
            "status": "MARKOV_STATUS_AUDIT_PACK_GENERATED",
            "legacy_ui_status": "MARKOV_STATUS_UNVERIFIED",
            "six_locus_eligible_transitions": 0,
            "causal_claim_authorized": False,
        },
        "datasets": {
            "legacy_baseline_101": analyze_sequences(legacy_rows, "legacy_baseline_101"),
            "corpus_345_verified_only": analyze_sequences(lin_verified, "corpus_345_verified_only"),
            "corpus_345_all_including_htr_unchecked": analyze_sequences(lin_all, "corpus_345_all_including_htr_unchecked"),
        },
        "caution": (
            "Matriks transisi pooled mengasumsikan sifat memoryless dan bergantung pada kategori dominion_status yang "
            "tercatat di korpus VOC. Status n kecil (terutama relapse_aceh=0, independence, voc_withdrawal) tidak "
            "layak diinterpretasikan sebagai hukum perilaku umum atau hubungan sebab-akibat historis."
        ),
    }


def main() -> int:
    payload = build_payload()
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    for out_path in (OUT_EXPORT, OUT_STATIC):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(encoded, encoding="utf-8")
        g_leg = payload["datasets"]["legacy_baseline_101"]["transition_gate_audit"]["total_status_rows"]
        g_ver = payload["datasets"]["corpus_345_verified_only"]["transition_gate_audit"]["total_status_rows"]
        g_all = payload["datasets"]["corpus_345_all_including_htr_unchecked"]["transition_gate_audit"]["total_status_rows"]
        print(f"wrote {out_path.relative_to(ROOT)} (legacy={g_leg}, verified={g_ver}, all={g_all})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
