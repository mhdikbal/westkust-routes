#!/usr/bin/env python3
"""Export Wave 4 & spaCy adjudication CSVs into fast, scannable plain-text (.txt) review sheets."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW_DIR = ROOT / "data/research/review"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)


def _check_clean(text: str, label: str) -> str:
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term in {label}: {m.group(0)!r}")
    if '"CONFIRMED"' in text:
        raise ValueError(f'Forbidden status "CONFIRMED" in {label}')
    return text


def export_wave4_txt() -> Path:
    out_path = REVIEW_DIR / "wave4_iiif_review.txt"
    with WAVE4_CSV.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "========================================================================",
        f"GELOMBANG 4 — DAFTAR CEK PALEOGRAFI IIIF ({len(rows)} FOLIO)",
        "Status valid untuk DECISION: PENDING_IIIF_CHECK | APPROVED_FOR_HTR_CHECKED | NEEDS_CORRECTION",
        "========================================================================",
        "",
    ]
    for idx, r in enumerate(rows, 1):
        lines.extend([
            f"[{idx:02d}] {r['priority']} | {r['group']} | inv. {r['inv']} scan {r['scan']}",
            f"     Ekstrak : {r['extract_file']}",
            f"     IIIF URL: {r['na_scan_url']}",
            f"     HTR     : {r['htr_key_phrase']}",
            f"     Cek     : {r['paleography_question']}",
            f"     DECISION: {r['status']}",
            f"     NOTE    : {r['researcher_reading']}",
            "",
        ])
    text = _check_clean("\n".join(lines), out_path.name)
    out_path.write_text(text, encoding="utf-8")
    return out_path


def export_toponyms_txt() -> Path:
    in_path = REVIEW_DIR / "adjudication_toponyms_clean.csv"
    out_path = REVIEW_DIR / "toponyms_review.txt"
    with in_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "========================================================================",
        f"SPACY FINAL REVIEW — TOPONIM PANTAI BARAT ({len(rows)} KANDIDAT)",
        "Pilihan DECISION: PENDING_REVIEW | APPROVE_PROMOTE | MERGE_ALIAS | KEEP_UNRESOLVED | REJECT_NOISE",
        "========================================================================",
        "",
    ]
    for r in rows:
        target = f" -> {r['suggested_target']}" if r["suggested_target"] else ""
        lines.extend([
            f"[{r['review_id']}] {r['surface_form']} (freq={r['freq']}, folios={r['folio_count']}) | Rek: {r['auto_recommendation']}{target}",
            f"     Guard   : {r['cannot_link_note']}",
            f"     Folios  : {r['sample_folios']}",
            f"     Cuplikan: {r['sample_snippet']}",
            f"     DECISION: {r['decision']}",
            f"     NOTE    : {r['reviewer_note']}",
            "",
        ])
    text = _check_clean("\n".join(lines), out_path.name)
    out_path.write_text(text, encoding="utf-8")
    return out_path


def export_actors_txt() -> Path:
    in_path = REVIEW_DIR / "adjudication_actors_top80.csv"
    out_path = REVIEW_DIR / "actors_top80_review.txt"
    with in_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "========================================================================",
        f"SPACY FINAL REVIEW — TOP-80 AKTOR ELITE & SUBALTERN ({len(rows)} BARIS)",
        "Pilihan DECISION: PENDING_REVIEW | APPROVE_PROMOTE | MERGE_ALIAS | KEEP_UNRESOLVED | REJECT_NOISE",
        "========================================================================",
        "",
    ]
    for r in rows:
        lines.extend([
            f"[{r['review_id']}] [{r['category']}] {r['surface_form']} (freq={r['freq']}, folios={r['folio_count']})",
            f"     Guard   : {r['cannot_link_guard']}",
            f"     Folios  : {r['sample_folios']}",
            f"     Cuplikan: {r['sample_snippet']}",
            f"     DECISION: {r['decision']}",
            f"     TARGET  : {r['canonical_target']}",
            f"     NOTE    : {r['reviewer_note']}",
            "",
        ])
    text = _check_clean("\n".join(lines), out_path.name)
    out_path.write_text(text, encoding="utf-8")
    return out_path


def export_sample100_txt() -> Path:
    in_path = REVIEW_DIR / "adjudication_triplets_commodities_sample100.csv"
    out_path = REVIEW_DIR / "sample100_review.txt"
    with in_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "========================================================================",
        f"SPACY FINAL REVIEW — SAMPEL PRECISION@100 ({len(rows)} ITEM: 50 TRIPLET + 50 KOMODITAS)",
        "Pilihan DECISION: PENDING_REVIEW | TRUE_POSITIVE | PARTIAL_OCR_VALID | FALSE_POSITIVE",
        "========================================================================",
        "",
    ]
    for r in rows:
        yr = r["year_hint"] or "-"
        lines.extend([
            f"[{r['sample_id']}] [{r['sample_type']}] {r['summary_extraction']}",
            f"     Folio   : {r['folio']} (thn: {yr}) | Guard: {r['cannot_link_guard']}",
            f"     Kalimat : {r['sentence_snippet']}",
            f"     DECISION: {r['decision']}",
            f"     NOTE    : {r['reviewer_note']}",
            "",
        ])
    text = _check_clean("\n".join(lines), out_path.name)
    out_path.write_text(text, encoding="utf-8")
    return out_path


def export_all() -> list[Path]:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    return [
        export_wave4_txt(),
        export_toponyms_txt(),
        export_actors_txt(),
        export_sample100_txt(),
    ]


if __name__ == "__main__":
    paths = export_all()
    for p in paths:
        print("Wrote", p.relative_to(ROOT))
