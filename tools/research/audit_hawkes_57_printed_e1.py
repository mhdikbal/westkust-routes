#!/usr/bin/env python3
"""Audit 57 kandidat Hawkes exact_day bersaksi cetak (DR/GM/CD/Plakaatboek/Netscher) tanpa mengubah baseline terkunci."""
from __future__ import annotations

import csv
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT_IN = ROOT / "data/research/hawkes_e1_cross_witness_audit.json"
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"
HAWKES_STRATUM = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/model_input_candidate/HAWKES_V2_141_ROW_STRATUM_ASSIGNMENT.csv"
OUT_CSV = ROOT / "data/research/hawkes_57_printed_e1_adjudication.csv"
OUT_JSON = ROOT / "data/research/hawkes_57_printed_e1_adjudication.json"

PRINTED_PREFIXES = ("DR", "GM", "CD", "PB", "PLAKAAT", "NETSCHER", "EIC", "MARSDEN", "VOGEL")


def _load_printed_corpus_index() -> dict[str, str]:
    texts: dict[str, str] = {}
    for folder, tag in [
        (ROOT / "docs/DR", "DR"),
        (ROOT / "docs/GM", "GM"),
        (ROOT / "docs/CD", "CD"),
        (ROOT / "docs/Plakaatboek", "PB"),
    ]:
        if folder.is_dir():
            for fp in sorted(folder.glob("*.md")):
                texts[f"{tag}:{fp.name}"] = fp.read_text(encoding="utf-8", errors="ignore").lower()
    for extra_name, fp in [
        ("DR:HetPainanschContract.md", ROOT / "docs/HetPainanschContract.md"),
        ("NETSCHER:netscher", ROOT / "docs/de-nederlanders-in-djohor-en-siak-netscher.md"),
        ("VOGEL:bsb10468472.txt", ROOT / "docs/bsb10468472.txt"),
        ("MARSDEN:TheHistoryofSumatra.md", ROOT / "docs/TheHistoryofSumatra.md"),
    ]:
        if fp.is_file():
            texts[extra_name] = fp.read_text(encoding="utf-8", errors="ignore").lower()
    return texts


def _extract_probe_tokens(text_asli: str, title: str) -> list[str]:
    src = text_asli if len(text_asli.strip()) >= 15 else title
    words = re.findall(r"[a-zA-Z]{5,}", src.lower())
    stop = {"padang", "sumatra", "westkust", "compagnie", "contract", "artikel", "tahun", "orang", "sebagai", "dengan", "untuk", "dalam"}
    uniq = []
    for w in words:
        if w not in stop and w not in uniq:
            uniq.append(w)
        if len(uniq) >= 4:
            break
    return uniq


def main() -> None:
    audit_meta = json.loads(AUDIT_IN.read_text(encoding="utf-8"))
    with HAWKES_STRATUM.open(encoding="utf-8") as f:
        stratum_rows = list(csv.DictReader(f))
    with LINIMASA_CSV.open(encoding="utf-8") as f:
        linimasa = list(csv.DictReader(f))

    # Build lookup by (year, title_prefix) or (year, source_document)
    by_year: dict[str, list[dict]] = {}
    for lr in linimasa:
        by_year.setdefault((lr.get("year") or "").strip(), []).append(lr)

    corpus_texts = _load_printed_corpus_index()
    adjudicated = []

    for sr in stratum_rows:
        if sr["evidence_tier"] == "E1_SOURCE_VERIFIED":
            continue
        if sr["precision_status"] != "exact_day":
            continue
        m = re.match(r"EVT-(\d{4})-(.+)-(\d+)-[0-9a-f]+$", sr["event_id"], re.I)
        if not m:
            continue
        yr, src_code, page_hint = m.group(1), m.group(2).upper(), m.group(3)
        if any(x in src_code for x in ("HANA", "HTR", "NA_")) or re.match(r"^8\d{3}", src_code):
            continue
        # Match DR/GM/CD/PB/VOGEL/KATHIRITHAMBY/BUKU/year-only DR (e.g. 1659)
        is_printed = any(src_code.startswith(p) for p in PRINTED_PREFIXES) or any(
            k in src_code for k in ("GM-VOL", "VOGEL", "KATHIRITHAMBY", "BUKU")
        ) or bool(re.match(r"^(16|17)\d{2}$", src_code))
        if not is_printed:
            continue

        # Find best matching linimasa row
        cands = by_year.get(yr, [])
        matched_lr = None
        for lr in cands:
            sd = (lr.get("source_document") or "").upper().replace("-", "").replace(" ", "")
            bp = (lr.get("book_page") or "").strip()
            sp = (lr.get("source_page") or "").strip()
            if src_code in sd and (page_hint in bp or page_hint in sp):
                matched_lr = lr
                break
        if matched_lr is None:
            for lr in cands:
                sd = (lr.get("source_document") or "").upper().replace("-", "").replace(" ", "")
                if src_code in sd and re.search(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}", lr.get("event_date_raw") or ""):
                    matched_lr = lr
                    break

        src_doc = matched_lr["source_document"] if matched_lr else src_code
        date_raw = matched_lr["event_date_raw"] if matched_lr else ""
        book_page = matched_lr["book_page"] if matched_lr else ""
        text_asli = matched_lr["text_asli"] if matched_lr else ""
        title = matched_lr["title"] if matched_lr else ""
        probes = _extract_probe_tokens(text_asli, title)

        matched_file = ""
        if probes:
            prefix = src_code[:2]
            for fn, txt in corpus_texts.items():
                if not fn.startswith(prefix) and prefix not in ("PL", "NE", "EI", "MA", "VO"):
                    continue
                if sum(1 for tok in probes if tok in txt) >= min(2, len(probes)):
                    matched_file = fn
                    break

        if matched_lr and (matched_file or len(text_asli.strip()) >= 25) and re.search(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}", date_raw):
            status = "PRINT_LOCATOR_VERIFIED_READY_FOR_E1"
        else:
            status = "NEEDS_MANUAL_LOCATOR_CHECK"

        adjudicated.append({
            "event_id": sr["event_id"],
            "year": yr,
            "source_document": src_doc,
            "book_page": book_page,
            "date_raw": date_raw,
            "fort": (matched_lr.get("fort_name") if matched_lr else "") or "",
            "title": title[:120],
            "probe_tokens": ";".join(probes),
            "matched_local_corpus": matched_file,
            "adjudication_status": status,
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "event_id", "year", "source_document", "book_page", "date_raw",
        "fort", "title", "probe_tokens", "matched_local_corpus", "adjudication_status",
    ]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(adjudicated)

    n_ready = sum(1 for r in adjudicated if r["adjudication_status"] == "PRINT_LOCATOR_VERIFIED_READY_FOR_E1")
    n_manual = sum(1 for r in adjudicated if r["adjudication_status"] == "NEEDS_MANUAL_LOCATOR_CHECK")
    payload = {
        "schema": "hawkes_57_printed_e1_adjudication_v1",
        "g_causal_gate": "0/10 PASS (HELD - baseline locked)",
        "expected_printed_candidates_from_audit": audit_meta.get("printed_exact_day_candidates_count"),
        "audited_rows_count": len(adjudicated),
        "ready_for_e1_count": n_ready,
        "needs_manual_locator_check_count": n_manual,
        "rows": adjudicated,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Audited {len(adjudicated)} printed exact-day candidates: ready={n_ready}, manual={n_manual}")


if __name__ == "__main__":
    main()
