#!/usr/bin/env python3
"""Read-only mutation audit for the Model 3 material provenance ledger.

The script compares a pre-update ledger or an upstream reference ledger with the
current expanded remediation ledger. It never writes to repository inputs. It
produces JSON, CSV, and Markdown audit outputs in a caller-supplied output dir.

Python: standard library only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

DEFAULT_CURRENT = (
    "docs/thesis/pilot_annotation/hawkes_baseline_v2/"
    "CODEX_MODEL3_MATERIAL_PROVENANCE_REMEDIATION.csv"
)
KEY_CANDIDATES = (
    "claim_id", "claim_identifier", "claim_key", "id", "record_id"
)
SAFE_MEMBERSHIP_PATTERNS = (
    r"(^|_)(universe|membership|scope)($|_)",
    r"^(is|in)_(material|complete|incomplete|conflict)",
    r"^(material|all_claim|remediation)_",
)
PROTECTED_PATTERNS = (
    r"(^|_)(claim_id|identifier|claim_key)($|_)",
    r"(^|_)(evidence|source|provenance|citation|locator|hash)($|_)",
    r"(^|_)(classification|category|status|conflict|value|numerator|denominator)($|_)",
)
NULL_TOKENS = {"", "na", "n/a", "null", "none", "not_established"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"Missing CSV header: {path}")
        fields = [x.strip() for x in reader.fieldnames]
        if len(fields) != len(set(fields)):
            raise ValueError(f"Duplicate header fields: {path}")
        rows = []
        for line_no, raw in enumerate(reader, start=2):
            if None in raw:
                raise ValueError(f"Malformed width at {path}:{line_no}")
            rows.append({k.strip(): (v or "").strip() for k, v in raw.items()})
    return fields, rows


def detect_key(fields: list[str], requested: str | None) -> str:
    if requested:
        if requested not in fields:
            raise ValueError(f"Requested key field not found: {requested}")
        return requested
    lower_map = {f.lower(): f for f in fields}
    for candidate in KEY_CANDIDATES:
        if candidate in lower_map:
            return lower_map[candidate]
    raise ValueError("Cannot detect claim key; pass --key-field explicitly")


def compile_patterns(items: Iterable[str]) -> list[re.Pattern[str]]:
    return [re.compile(x, flags=re.IGNORECASE) for x in items]


def matches(field: str, patterns: list[re.Pattern[str]]) -> bool:
    return any(p.search(field) for p in patterns)


def index_rows(rows: list[dict[str, str]], key: str, label: str) -> tuple[dict[str, dict[str, str]], list[str], list[int]]:
    idx: dict[str, dict[str, str]] = {}
    duplicates: list[str] = []
    empty_lines: list[int] = []
    for pos, row in enumerate(rows, start=2):
        claim_id = row.get(key, "").strip()
        if not claim_id:
            empty_lines.append(pos)
            continue
        if claim_id in idx:
            duplicates.append(claim_id)
        else:
            idx[claim_id] = row
    return idx, sorted(set(duplicates)), empty_lines


def normalized(value: str) -> str:
    return value.strip()


def classify_change(field: str, safe_patterns: list[re.Pattern[str]], protected_patterns: list[re.Pattern[str]]) -> str:
    if matches(field, protected_patterns):
        return "PROTECTED"
    if matches(field, safe_patterns):
        return "MEMBERSHIP"
    return "OTHER"


def round10(x: float) -> float:
    return float(f"{x:.10f}")


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Model 3 ledger mutations without changing repository inputs")
    parser.add_argument("--current", default=DEFAULT_CURRENT)
    parser.add_argument("--baseline", help="Pre-update 494-row ledger, preferred")
    parser.add_argument("--upstream", help="Upstream ledger used if no exact baseline exists")
    parser.add_argument("--key-field")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--expected-baseline-rows", type=int, default=494)
    parser.add_argument("--expected-current-rows", type=int, default=716)
    parser.add_argument("--expected-added", type=int, default=222)
    parser.add_argument("--allow-new-column", action="append", default=[])
    parser.add_argument("--safe-membership-regex", action="append", default=[])
    parser.add_argument("--protected-regex", action="append", default=[])
    parser.add_argument("--require-exact-baseline", action="store_true")
    args = parser.parse_args()

    current = Path(args.current).resolve()
    baseline = Path(args.baseline).resolve() if args.baseline else None
    upstream = Path(args.upstream).resolve() if args.upstream else None
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    if not current.is_file():
        print(f"AUDIT_BLOCKED_CURRENT_LEDGER_MISSING: {current}", file=sys.stderr)
        return 20
    reference = baseline if baseline and baseline.is_file() else upstream if upstream and upstream.is_file() else None
    reference_type = "EXACT_BASELINE" if reference == baseline else "UPSTREAM_REFERENCE" if reference == upstream else "NONE"
    if reference is None:
        print("AUDIT_BLOCKED_NO_BASELINE_OR_UPSTREAM_REFERENCE", file=sys.stderr)
        return 21
    if args.require_exact_baseline and reference_type != "EXACT_BASELINE":
        print("AUDIT_BLOCKED_EXACT_BASELINE_REQUIRED", file=sys.stderr)
        return 22

    current_fields, current_rows = read_csv(current)
    ref_fields, ref_rows = read_csv(reference)
    key = detect_key(list(dict.fromkeys(ref_fields + current_fields)), args.key_field)
    if key not in ref_fields or key not in current_fields:
        print(f"AUDIT_BLOCKED_KEY_NOT_SHARED: {key}", file=sys.stderr)
        return 23

    ref_idx, ref_dups, ref_empty = index_rows(ref_rows, key, "reference")
    cur_idx, cur_dups, cur_empty = index_rows(current_rows, key, "current")

    old_ids, new_ids = set(ref_idx), set(cur_idx)
    retained = sorted(old_ids & new_ids)
    added = sorted(new_ids - old_ids)
    removed = sorted(old_ids - new_ids)

    safe_patterns = compile_patterns(SAFE_MEMBERSHIP_PATTERNS + tuple(args.safe_membership_regex))
    protected_patterns = compile_patterns(PROTECTED_PATTERNS + tuple(args.protected_regex))
    allowed_new = set(args.allow_new_column)
    common_fields = [f for f in ref_fields if f in current_fields]
    new_columns = [f for f in current_fields if f not in ref_fields]
    removed_columns = [f for f in ref_fields if f not in current_fields]

    changes: list[dict[str, Any]] = []
    changed_ids: set[str] = set()
    class_counts = Counter()
    field_counts = Counter()
    for claim_id in retained:
        before, after = ref_idx[claim_id], cur_idx[claim_id]
        for field in common_fields:
            b, a = normalized(before.get(field, "")), normalized(after.get(field, ""))
            if b != a:
                category = classify_change(field, safe_patterns, protected_patterns)
                changes.append({
                    "claim_id": claim_id,
                    "field": field,
                    "change_class": category,
                    "before": b,
                    "after": a,
                })
                changed_ids.add(claim_id)
                class_counts[category] += 1
                field_counts[field] += 1

    protected_changes = [x for x in changes if x["change_class"] == "PROTECTED"]
    other_changes = [x for x in changes if x["change_class"] == "OTHER"]
    membership_changes = [x for x in changes if x["change_class"] == "MEMBERSHIP"]

    # New columns are safe only when explicitly allowed or membership-classified.
    unsafe_new_columns = [
        f for f in new_columns
        if f not in allowed_new and classify_change(f, safe_patterns, protected_patterns) != "MEMBERSHIP"
    ]

    gates = {
        "G_ID": int(not ref_dups and not cur_dups and not ref_empty and not cur_empty and not removed),
        "G_evidence": int(not protected_changes),
        "G_classification": int(not any(
            re.search(r"classification|category|status|conflict|value|numerator|denominator", x["field"], re.I)
            for x in changes
        )),
        "G_membership": int(not other_changes and not unsafe_new_columns and not removed_columns),
        "G_count": int(
            len(ref_rows) == args.expected_baseline_rows
            and len(current_rows) == args.expected_current_rows
            and len(added) == args.expected_added
            and not removed
            and len(cur_idx) == len(current_rows)
        ),
    }
    gates["G_mutation"] = math.prod(gates.values())

    status = (
        "MODEL3_FINAL_ARTIFACT_MUTATION_AUDIT_PASS"
        if gates["G_mutation"] == 1 and reference_type == "EXACT_BASELINE"
        else "MODEL3_FINAL_ARTIFACT_MUTATION_AUDIT_CONDITIONAL_PASS_UPSTREAM_REFERENCE"
        if gates["G_mutation"] == 1
        else "MODEL3_FINAL_ARTIFACT_MUTATION_AUDIT_FAIL"
    )
    implementation_readiness = (
        "SPECIFICATION_BASELINE_READY_FOR_SEPARATE_IMPLEMENTATION_AUTHORIZATION"
        if status == "MODEL3_FINAL_ARTIFACT_MUTATION_AUDIT_PASS"
        else "IMPLEMENTATION_NOT_AUTHORIZED"
    )

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "implementation_readiness": implementation_readiness,
        "reference_type": reference_type,
        "current": str(current),
        "reference": str(reference),
        "key_field": key,
        "hashes": {"current_sha256": sha256(current), "reference_sha256": sha256(reference)},
        "counts": {
            "reference_rows": len(ref_rows), "current_rows": len(current_rows),
            "reference_unique_ids": len(ref_idx), "current_unique_ids": len(cur_idx),
            "retained_ids": len(retained), "added_ids": len(added), "removed_ids": len(removed),
            "changed_retained_ids": len(changed_ids), "changed_cells": len(changes),
            "membership_changes": len(membership_changes), "protected_changes": len(protected_changes),
            "other_changes": len(other_changes),
        },
        "schema": {
            "new_columns": new_columns, "removed_columns": removed_columns,
            "unsafe_new_columns": unsafe_new_columns,
        },
        "integrity": {
            "reference_duplicate_ids": ref_dups, "current_duplicate_ids": cur_dups,
            "reference_empty_key_lines": ref_empty, "current_empty_key_lines": cur_empty,
        },
        "gates": gates,
        "top_changed_fields": field_counts.most_common(),
        "stop_conditions": {
            "exact_baseline_missing": reference_type != "EXACT_BASELINE",
            "removed_old_ids": bool(removed),
            "protected_field_changes": bool(protected_changes),
            "unclassified_changes": bool(other_changes),
            "unsafe_schema_changes": bool(unsafe_new_columns or removed_columns),
            "count_contract_failed": gates["G_count"] == 0,
        },
    }

    (out / "mutation_audit_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_csv(out / "mutation_audit_cell_changes.csv", ["claim_id", "field", "change_class", "before", "after"], changes)
    write_csv(out / "mutation_audit_added_ids.csv", ["claim_id"], [{"claim_id": x} for x in added])
    write_csv(out / "mutation_audit_removed_ids.csv", ["claim_id"], [{"claim_id": x} for x in removed])

    report = f"""# Model 3 Final Artifact Mutation Audit

**Status:** `{status}`  
**Reference type:** `{reference_type}`  
**Implementation readiness:** `{implementation_readiness}`  

## Inputs

- Current ledger: `{current}`
- Reference ledger: `{reference}`
- Key field: `{key}`
- Current SHA-256: `{summary['hashes']['current_sha256']}`
- Reference SHA-256: `{summary['hashes']['reference_sha256']}`

## Counts

- Reference rows / unique IDs: {len(ref_rows)} / {len(ref_idx)}
- Current rows / unique IDs: {len(current_rows)} / {len(cur_idx)}
- Retained IDs: {len(retained)}
- Added IDs: {len(added)}
- Removed IDs: {len(removed)}
- Changed retained IDs: {len(changed_ids)}
- Changed cells: {len(changes)}
- Membership-field changes: {len(membership_changes)}
- Protected-field changes: {len(protected_changes)}
- Other/unclassified changes: {len(other_changes)}

## Mutation gate

\[
G_{{\mathrm{{mutation}}}}
=
G_{{\mathrm{{ID}}}}
G_{{\mathrm{{evidence}}}}
G_{{\mathrm{{classification}}}}
G_{{\mathrm{{membership}}}}
G_{{\mathrm{{count}}}}.
\]

```text
G_ID={gates['G_ID']}
G_evidence={gates['G_evidence']}
G_classification={gates['G_classification']}
G_membership={gates['G_membership']}
G_count={gates['G_count']}
G_mutation={gates['G_mutation']}
```

## Schema

- New columns: `{new_columns}`
- Removed columns: `{removed_columns}`
- Unsafe new columns: `{unsafe_new_columns}`

## Decision

`{implementation_readiness}`

A pass establishes only that the specification artifact mutation is controlled. It does not authorize implementation, model fitting, simulation, bootstrap execution, historical fitting, commit, push, or deployment.
"""
    (out / "mutation_audit_report.md").write_text(report, encoding="utf-8")

    print(json.dumps({"status": status, "gates": gates, "output_dir": str(out)}, indent=2))
    return 0 if gates["G_mutation"] == 1 else 10


if __name__ == "__main__":
    raise SystemExit(main())
