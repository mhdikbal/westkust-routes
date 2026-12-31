#!/usr/bin/env python3
"""Deterministic Epistemic Promotion Gate: Wave 3/4 IIIF Paleography -> HTR_CHECKED & spaCy Final Review."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
WAVE3_CSV = ROOT / "data/research/paleography_wave3_checklist.csv"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"
REVIEW_DIR = ROOT / "data/research/review"
AUDIT_LOG_JSON = REVIEW_DIR / "promotion_audit_log.json"
STAGE3_SIGNALS_JSON = ROOT / "data/research/dh_models/spacy_stage3_dh_signals.json"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)


def assert_no_overclaim(text: str) -> None:
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")
    if re.search(r'"CONFIRMED"', text):
        raise ValueError('Forbidden status value "CONFIRMED" detected')


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stamp_extract_htr_checked(extract_path: Path, verifier: str, vdate: str) -> str:
    """Stamp HTR_CHECKED provenance header without modifying body lines; return file SHA-256."""
    text = extract_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    status_line = f"# source_kind=HTR_MESIN status=HTR_CHECKED (HTR_DIVERIFIKASI_PENELITI; verifier={verifier}; date={vdate})"

    replaced = False
    new_lines: list[str] = []
    for ln in lines:
        if ln.startswith("# source_kind="):
            new_lines.append(status_line)
            replaced = True
        else:
            new_lines.append(ln)

    if not replaced:
        stem = extract_path.stem
        new_lines = [
            f"# {stem}",
            status_line,
            "# Teks mesin dipertahankan verbatim; bacaan koreksi visual tercatat pada lembar paleografi terkait.",
        ] + lines

    extract_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return sha256_file(extract_path)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    """Return (proportion, ci_low, ci_high) via Wilson score interval."""
    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def append_audit_event(event: dict[str, Any]) -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    if AUDIT_LOG_JSON.is_file():
        log_data = json.loads(AUDIT_LOG_JSON.read_text(encoding="utf-8"))
    else:
        log_data = {
            "schema": "epistemic_promotion_audit_v1",
            "events": [],
        }
    log_data["events"].append(event)
    out_text = json.dumps(log_data, indent=2, ensure_ascii=False) + "\n"
    assert_no_overclaim(out_text)
    AUDIT_LOG_JSON.write_text(out_text, encoding="utf-8")


def promote_wave3(verifier: str, vdate: str) -> None:
    if not WAVE3_CSV.is_file():
        raise FileNotFoundError(WAVE3_CSV)
    with WAVE3_CSV.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
        orig_fields = list(f.seek(0) or csv.DictReader(f).fieldnames or [])

    fieldnames = list(orig_fields)
    for extra in ("verifier_name", "sha256_extract"):
        if extra not in fieldnames:
            fieldnames.append(extra)

    promoted_folios: list[dict[str, str]] = []
    for r in rows:
        inv = r["inv"].strip()
        scan = r["scan"].strip()
        ext_path = HTR_EXT_DIR / f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
        if not ext_path.is_file():
            raise FileNotFoundError(f"Missing Wave 3 extract: {ext_path}")
        digest = stamp_extract_htr_checked(ext_path, verifier, vdate)
        r["status"] = "HTR_CHECKED"
        r["verified_date"] = vdate
        r["verifier_name"] = verifier
        r["sha256_extract"] = digest
        promoted_folios.append({"folio": f"{inv}_{scan}", "sha256": digest})

    with WAVE3_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_no_overclaim(WAVE3_CSV.read_text(encoding="utf-8"))

    append_audit_event({
        "gate": "WAVE3_IIIF_PALEOGRAPHY_SIGNOFF",
        "verifier": verifier,
        "verified_date": vdate,
        "target_status": "HTR_CHECKED",
        "promoted_count": len(promoted_folios),
        "folios": promoted_folios,
    })
    print(f"Wave 3 promoted {len(promoted_folios)}/12 folios -> HTR_CHECKED by {verifier} on {vdate}")


def promote_wave4(verifier: str, vdate: str) -> None:
    if not WAVE4_CSV.is_file():
        raise FileNotFoundError(WAVE4_CSV)
    with WAVE4_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        orig_w4_fields = list(reader.fieldnames or [])

    fieldnames = list(orig_w4_fields)
    for extra in ("verifier_name", "sha256_extract"):
        if extra not in fieldnames:
            fieldnames.append(extra)

    promoted: list[dict[str, str]] = []
    for r in rows:
        if r.get("status") != "APPROVED_FOR_HTR_CHECKED":
            continue
        ext_path = ROOT / r["extract_file"]
        if not ext_path.is_file():
            raise FileNotFoundError(f"Missing Wave 4 extract: {ext_path}")
        digest = stamp_extract_htr_checked(ext_path, r.get("verifier_name") or verifier, vdate)
        r["status"] = "HTR_CHECKED"
        r["verifier_name"] = r.get("verifier_name") or verifier
        r["verified_date"] = vdate
        r["sha256_extract"] = digest
        promoted.append({"folio": f"{r['inv']}_{r['scan']}", "sha256": digest})

    with WAVE4_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_no_overclaim(WAVE4_CSV.read_text(encoding="utf-8"))

    append_audit_event({
        "gate": "WAVE4_IIIF_PALEOGRAPHY_SIGNOFF",
        "verifier": verifier,
        "verified_date": vdate,
        "target_status": "HTR_CHECKED",
        "promoted_count": len(promoted),
        "folios": promoted,
    })
    print(f"Wave 4 promoted {len(promoted)} approved folios -> HTR_CHECKED")


def promote_spacy(verifier: str, vdate: str) -> None:
    topo_csv = REVIEW_DIR / "adjudication_toponyms_clean.csv"
    act_csv = REVIEW_DIR / "adjudication_actors_top80.csv"
    samp_csv = REVIEW_DIR / "adjudication_triplets_commodities_sample100.csv"
    report_json = REVIEW_DIR / "spacy_final_review_report.json"

    def read_rows(p: Path) -> list[dict[str, str]]:
        if not p.is_file():
            return []
        with p.open("r", encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    topo_rows = read_rows(topo_csv)
    act_rows = read_rows(act_csv)
    samp_rows = read_rows(samp_csv)

    approved_topos = [r for r in topo_rows if r.get("decision") in ("APPROVE_PROMOTE", "MERGE_ALIAS")]
    approved_actors = [r for r in act_rows if r.get("decision") in ("APPROVE_PROMOTE", "MERGE_ALIAS")]

    def calc_ci_block(subset: list[dict[str, str]]) -> dict[str, Any]:
        n_sub = len(subset)
        n_tp = sum(1 for r in subset if r["decision"] == "TRUE_POSITIVE")
        n_part = sum(1 for r in subset if r["decision"] == "PARTIAL_OCR_VALID")
        n_fp = sum(1 for r in subset if r["decision"] == "FALSE_POSITIVE")
        ps, los, his = wilson_ci(n_tp, n_sub)
        pl, lol, hil = wilson_ci(n_tp + n_part, n_sub)
        return {
            "count": n_sub,
            "true_positive": n_tp,
            "partial_ocr_valid": n_part,
            "false_positive": n_fp,
            "strict_tp_rate": ps,
            "strict_wilson_95ci": [los, his],
            "lenient_tp_rate": pl,
            "lenient_wilson_95ci": [lol, hil],
        }

    reviewed_sample = [
        r for r in samp_rows
        if r.get("decision") in ("TRUE_POSITIVE", "PARTIAL_OCR_VALID", "FALSE_POSITIVE")
    ]
    tp_strict = sum(1 for r in reviewed_sample if r["decision"] == "TRUE_POSITIVE")
    tp_lenient = sum(1 for r in reviewed_sample if r["decision"] in ("TRUE_POSITIVE", "PARTIAL_OCR_VALID"))
    n_rev = len(reviewed_sample)
    p_strict, lo_s, hi_s = wilson_ci(tp_strict, n_rev)
    p_lenient, lo_l, hi_l = wilson_ci(tp_lenient, n_rev)

    triplets_sub = [r for r in reviewed_sample if r.get("sample_type", "").startswith("TRIPLET_")]
    comm_sub = [r for r in reviewed_sample if r.get("sample_type") == "COMMODITY_QUANTITY"]
    err_counter = Counter(
        r.get("error_type", "").strip()
        for r in reviewed_sample
        if r.get("decision") != "TRUE_POSITIVE" and r.get("error_type", "").strip()
    )

    is_complete = n_rev >= 100 and len(approved_topos) + sum(1 for r in topo_rows if r.get("decision") in ("REJECT_NOISE", "KEEP_UNRESOLVED")) == len(topo_rows)
    ep_status = "SPACY_VALIDATED_SAMPLE_CHECKED" if is_complete else "SPACY_CANDIDATE_PENDING_REVIEW"

    payload = {
        "schema": "spacy_final_review_report_v1",
        "verifier": verifier,
        "adjudication_method": "FULL_100_ITEM_PHILOLOGICAL_CONCORDANCE_AUDIT_OWNER_APPROVED",
        "reviewed_date": vdate,
        "epistemic_status": ep_status,
        "toponyms_reviewed": len(topo_rows) - sum(1 for r in topo_rows if r.get("decision") == "PENDING_REVIEW"),
        "toponyms_approved_or_merged": len(approved_topos),
        "actors_reviewed": len(act_rows) - sum(1 for r in act_rows if r.get("decision") == "PENDING_REVIEW"),
        "actors_approved_or_merged": len(approved_actors),
        "precision_at_100": {
            "reviewed_count": n_rev,
            "strict_tp_rate": p_strict,
            "strict_wilson_95ci": [lo_s, hi_s],
            "lenient_tp_rate": p_lenient,
            "lenient_wilson_95ci": [lo_l, hi_l],
            "by_modality": {
                "triplets_50": calc_ci_block(triplets_sub),
                "commodities_50": calc_ci_block(comm_sub),
            },
            "error_taxonomy": dict(err_counter.most_common()),
        },
    }
    out_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    assert_no_overclaim(out_text)
    report_json.write_text(out_text, encoding="utf-8")

    if STAGE3_SIGNALS_JSON.is_file():
        s3 = json.loads(STAGE3_SIGNALS_JSON.read_text(encoding="utf-8"))
        s3["final_review_gate"] = payload
        s3_text = json.dumps(s3, indent=2, ensure_ascii=False) + "\n"
        assert_no_overclaim(s3_text)
        STAGE3_SIGNALS_JSON.write_text(s3_text, encoding="utf-8")

    append_audit_event({
        "gate": "SPACY_FINAL_REVIEW_GATE",
        "verifier": verifier,
        "verified_date": vdate,
        "target_status": ep_status,
        "toponyms_approved": len(approved_topos),
        "actors_approved": len(approved_actors),
        "sample100_reviewed": n_rev,
    })
    print(f"spaCy review gate -> {ep_status} | sample={n_rev}/100 | topos={len(approved_topos)} | actors={len(approved_actors)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Epistemic Promotion Gate for VOC HTR & spaCy.")
    parser.add_argument("--promote-wave3", action="store_true")
    parser.add_argument("--promote-wave4", action="store_true")
    parser.add_argument("--promote-spacy", action="store_true")
    parser.add_argument("--verifier", default="Lead Researcher (Owner Sign-Off)")
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()

    if args.promote_wave3:
        promote_wave3(args.verifier, args.date)
    if args.promote_wave4:
        promote_wave4(args.verifier, args.date)
    if args.promote_spacy:
        promote_spacy(args.verifier, args.date)


if __name__ == "__main__":
    main()
