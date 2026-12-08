#!/usr/bin/env python3
"""Model 3 six-field derivation reconstruction audit.

Read-only auditor. Expected values are derived only from authoritative source
fields and an explicit JSON rule contract. The six current target fields are
never used as derivation inputs.

Standard library only. Exit 0 = PASS, 10 = mismatch/blocker, 20+ = input error.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TARGET_FIELDS = (
    "classification",
    "material_claim",
    "priority",
    "materiality_basis",
    "provenance_gap",
    "next_remediation",
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        if not r.fieldnames:
            raise ValueError(f"Missing header: {path}")
        fields = list(r.fieldnames)
        if len(fields) != len(set(fields)):
            raise ValueError(f"Duplicate columns: {path}")
        rows = []
        for line_no, row in enumerate(r, 2):
            if None in row:
                raise ValueError(f"Malformed row width at {path}:{line_no}")
            rows.append({k: (v or "").strip() for k, v in row.items()})
    return fields, rows


def index(rows: list[dict[str, str]], key: str, label: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for line_no, row in enumerate(rows, 2):
        value = row.get(key, "").strip()
        if not value:
            raise ValueError(f"Empty {key} in {label}:{line_no}")
        if value in out:
            raise ValueError(f"Duplicate {key}={value} in {label}")
        out[value] = row
    return out


def normalize(value: str, mode: str) -> str:
    if mode == "exact":
        return value
    if mode == "strip":
        return value.strip()
    if mode == "upper":
        return value.strip().upper()
    if mode == "lower":
        return value.strip().lower()
    if mode == "boolean":
        v = value.strip().lower()
        if v in {"1", "true", "yes", "y"}: return "TRUE"
        if v in {"0", "false", "no", "n"}: return "FALSE"
        return value.strip()
    raise ValueError(f"Unsupported normalization: {mode}")


def condition_matches(cond: dict[str, Any], source: dict[str, str], claim_id: str) -> bool:
    field = cond.get("field")
    if field == "__claim_id__":
        raw = claim_id
    else:
        if field not in source:
            raise KeyError(f"SOURCE_FIELD_MISSING:{field}")
        raw = source[field]
    mode = cond.get("normalize", "strip")
    value = normalize(raw, mode)
    op = cond["op"]
    expected = cond.get("value")
    if op == "eq": return value == normalize(str(expected), mode)
    if op == "neq": return value != normalize(str(expected), mode)
    if op == "in": return value in {normalize(str(x), mode) for x in cond.get("values", [])}
    if op == "not_in": return value not in {normalize(str(x), mode) for x in cond.get("values", [])}
    if op == "empty": return value == ""
    if op == "nonempty": return value != ""
    if op == "regex": return re.fullmatch(str(expected), value) is not None
    if op == "prefix": return value.startswith(normalize(str(expected), mode))
    if op == "suffix": return value.endswith(normalize(str(expected), mode))
    raise ValueError(f"Unsupported operator: {op}")


def rule_matches(rule: dict[str, Any], source: dict[str, str], claim_id: str) -> bool:
    conditions = rule.get("when", [])
    if not conditions:
        return bool(rule.get("default", False))
    results = [condition_matches(c, source, claim_id) for c in conditions]
    logic = rule.get("logic", "all")
    return all(results) if logic == "all" else any(results) if logic == "any" else False


def derive_field(field: str, rules: list[dict[str, Any]], source: dict[str, str], claim_id: str) -> tuple[str | None, str, str]:
    ordered = sorted(rules, key=lambda r: int(r["precedence"]))
    hits = [r for r in ordered if rule_matches(r, source, claim_id)]
    if not hits:
        return None, "", "DERIVATION_RULE_NOT_FOUND"
    best = hits[0]
    same_precedence = [r for r in hits if int(r["precedence"]) == int(best["precedence"])]
    values = {str(r["set"]) for r in same_precedence}
    if len(values) > 1:
        return None, ";".join(str(r["rule_id"]) for r in same_precedence), "RULE_PRECEDENCE_AMBIGUOUS"
    return str(best["set"]), str(best["rule_id"]), "DERIVED"


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--current", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--rules", required=True)
    ap.add_argument("--key-field", required=True)
    ap.add_argument("--legacy-ids", required=True, help="CSV containing exactly the 494 legacy IDs")
    ap.add_argument("--output-dir", required=True)
    args = ap.parse_args()

    current, source, rules_path, legacy_path = map(lambda x: Path(x).resolve(), [args.current, args.source, args.rules, args.legacy_ids])
    out = Path(args.output_dir).resolve(); out.mkdir(parents=True, exist_ok=True)
    for p in (current, source, rules_path, legacy_path):
        if not p.is_file():
            print(f"INPUT_MISSING:{p}", file=sys.stderr); return 20

    current_fields, current_rows = read_csv(current)
    source_fields, source_rows = read_csv(source)
    legacy_fields, legacy_rows = read_csv(legacy_path)
    contract = json.loads(rules_path.read_text(encoding="utf-8"))
    key = args.key_field
    for required, fields, label in [(key,current_fields,"current"),(key,source_fields,"source"),(key,legacy_fields,"legacy")]:
        if required not in fields:
            print(f"KEY_MISSING:{required}:{label}", file=sys.stderr); return 21
    for f in TARGET_FIELDS:
        if f not in current_fields:
            print(f"TARGET_FIELD_MISSING:{f}", file=sys.stderr); return 22

    # Circularity prevention: target fields may not be referenced by any rule condition.
    referenced = {
        c.get("field") for spec in contract["fields"].values()
        for rule in spec["rules"] for c in rule.get("when", [])
    }
    forbidden = sorted(set(TARGET_FIELDS) & referenced)
    if forbidden:
        print("EXPECTED_VALUE_REQUIRES_CURRENT_FIELD:" + ",".join(forbidden), file=sys.stderr); return 23
    if set(contract["fields"]) != set(TARGET_FIELDS):
        print("RULE_CONTRACT_TARGET_SET_MISMATCH", file=sys.stderr); return 24

    cur = index(current_rows, key, "current")
    src = index(source_rows, key, "source")
    legacy = index(legacy_rows, key, "legacy")
    legacy_ids = sorted(legacy)
    if len(legacy_ids) != 494:
        print(f"LEGACY_ID_COUNT_FAILED:{len(legacy_ids)}", file=sys.stderr); return 25

    mismatches: list[dict[str, Any]] = []
    field_counts = Counter()
    blockers = Counter()
    evaluated = 0
    matched = 0

    for claim_id in legacy_ids:
        if claim_id not in cur or claim_id not in src:
            blockers["CLAIM_ID_UNMAPPED"] += 1
            mismatches.append({
                "claim_id": claim_id, "field": "__record__", "current_value": "",
                "expected_value": "", "source_fields": "", "derivation_rule": "",
                "rule_source": str(rules_path), "mismatch_status": "CLAIM_ID_UNMAPPED",
                "requires_researcher_decision": "TRUE", "researcher_decision": "",
                "decision_rationale": "", "adjudicated_value": "", "adjudicated_by": "",
                "adjudicated_date": ""
            })
            continue
        source_row = src[claim_id]
        current_row = cur[claim_id]
        for field in TARGET_FIELDS:
            evaluated += 1
            spec = contract["fields"][field]
            try:
                expected, rule_id, status = derive_field(field, spec["rules"], source_row, claim_id)
            except KeyError as e:
                expected, rule_id, status = None, "", str(e).strip("'")
            current_value = current_row[field]
            if status == "DERIVED" and normalize(current_value, spec.get("compare_normalization", "exact")) == normalize(expected or "", spec.get("compare_normalization", "exact")):
                matched += 1
                continue
            field_counts[field] += 1; blockers[status if status != "DERIVED" else "UNEXPLAINED_FIELD_MISMATCH"] += 1
            mismatches.append({
                "claim_id": claim_id,
                "field": field,
                "current_value": current_value,
                "expected_value": expected or "",
                "source_fields": ";".join(spec.get("source_fields", [])),
                "derivation_rule": rule_id,
                "rule_source": spec.get("rule_source", ""),
                "mismatch_status": status if status != "DERIVED" else "UNEXPLAINED_FIELD_MISMATCH",
                "requires_researcher_decision": "TRUE",
                "researcher_decision": "",
                "decision_rationale": "",
                "adjudicated_value": "",
                "adjudicated_by": "",
                "adjudicated_date": "",
            })

    gates = {f"G_{f}": int(field_counts[f] == 0) for f in TARGET_FIELDS}
    gates["G_all_494_evaluated"] = int(evaluated == 494 * 6)
    gates["G_derivation"] = math.prod(gates.values())
    status = "MODEL3_SIX_FIELD_DERIVATION_RECONSTRUCTION_AUDIT_PASS" if gates["G_derivation"] else "MODEL3_SIX_FIELD_DERIVATION_RECONSTRUCTION_AUDIT_BLOCKED"

    ledger_fields = ["claim_id","field","current_value","expected_value","source_fields","derivation_rule","rule_source","mismatch_status","requires_researcher_decision","researcher_decision","decision_rationale","adjudicated_value","adjudicated_by","adjudicated_date"]
    write_csv(out / "MODEL3_SIX_FIELD_MISMATCH_ADJUDICATION_LEDGER.csv", ledger_fields, mismatches)
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "inputs": {"current":str(current),"source":str(source),"rules":str(rules_path),"legacy_ids":str(legacy_path)},
        "hashes": {"current":sha256(current),"source":sha256(source),"rules":sha256(rules_path),"legacy_ids":sha256(legacy_path)},
        "counts": {"legacy_ids":len(legacy_ids),"evaluated_cells":evaluated,"matched_cells":matched,"mismatches":len(mismatches)},
        "mismatches_by_field": dict(field_counts),
        "blockers": dict(blockers),
        "gates": gates,
        "implementation_entry": "MODEL3_IMPLEMENTATION_ENTRY_REVIEW_READY" if gates["G_derivation"] else "IMPLEMENTATION_NOT_AUTHORIZED",
    }
    (out / "MODEL3_SIX_FIELD_DERIVATION_AUDIT_SUMMARY.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    report = "# Model 3 Six-Field Derivation Reconstruction Audit\n\n" + f"**Status:** `{status}`\n\n" + "## Gates\n\n```text\n" + "\n".join(f"{k}={v}" for k,v in gates.items()) + "\n```\n\n" + f"Evaluated: {evaluated}; matched: {matched}; mismatch/adjudication rows: {len(mismatches)}.\n\n" + f"**Implementation entry:** `{summary['implementation_entry']}`\n"
    (out / "MODEL3_SIX_FIELD_DERIVATION_AUDIT_REPORT.md").write_text(report, encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if gates["G_derivation"] else 10

if __name__ == "__main__":
    raise SystemExit(main())
