#!/usr/bin/env python3
"""Uji kontrak pra-terbang untuk `data/research/linimasa_events.csv` (412 baris)
terhadap himpunan `ALLOWED_*` di `backend/seed_linimasa_events.py` tanpa bergantung pada Docker.
"""
import ast
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_PY = ROOT / "backend/seed_linimasa_events.py"
SEED_FORTS_PY = ROOT / "backend/seed_data.py"
ACEH_FORT_PY = ROOT / "backend/create_aceh_fort.py"
CSV_PATH = ROOT / "data/research/linimasa_events.csv"
BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)


def load_registered_fort_names() -> set[str]:
    forts: set[str] = set()
    for p in (SEED_FORTS_PY, ACEH_FORT_PY):
        txt = p.read_text(encoding="utf-8")
        forts.update(re.findall(r'"name"\s*:\s*"([^"]+)"', txt))
    return forts


def load_allowed_sets() -> dict[str, set]:
    tree = ast.parse(SEED_PY.read_text(encoding="utf-8"))
    allowed = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name.startswith("ALLOWED_"):
                allowed[name] = ast.literal_eval(node.value)
    return allowed


def validate_linimasa_csv() -> dict:
    allowed = load_allowed_sets()
    registered_forts = load_registered_fort_names()
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        hdr = next(reader)
        rows = list(reader)

    if len(hdr) != 14:
        raise AssertionError(f"Expected 14 header columns, got {len(hdr)}")

    for i, raw in enumerate(rows, start=2):
        if len(raw) != 14:
            raise AssertionError(f"Row {i} has {len(raw)} columns (expected 14)")
        row = dict(zip(hdr, raw))
        if row["source_document"] not in allowed["ALLOWED_SOURCE_DOCUMENTS"]:
            raise AssertionError(f"Row {i} invalid source_document={row['source_document']!r}")
        if row["event_type"] not in allowed["ALLOWED_EVENT_TYPES"]:
            raise AssertionError(f"Row {i} invalid event_type={row['event_type']!r}")
        if row["era_slug"] not in allowed["ALLOWED_ERAS"]:
            raise AssertionError(f"Row {i} invalid era_slug={row['era_slug']!r}")
        if row["dominion_status"] and row["dominion_status"] not in allowed["ALLOWED_DOMINION_STATUS"]:
            raise AssertionError(f"Row {i} invalid dominion_status={row['dominion_status']!r}")
        fort_name = row["fort_name"].strip()
        if fort_name and fort_name not in registered_forts:
            raise AssertionError(f"Row {i} fort_name={fort_name!r} not in registered backend forts ({len(registered_forts)})")
        if not row["title"].strip() or not row["text_asli"].strip():
            raise AssertionError(f"Row {i} missing title or text_asli")
        if row["year"].strip():
            int(row["year"].strip())

    # Audit overclaim khusus pada baris gelombang baru (>= baris 372)
    for i, raw in enumerate(rows[370:], start=372):
        row = dict(zip(hdr, raw))
        for fld in ("title", "notes"):
            m = BANNED_RE.search(row[fld])
            if m:
                raise AssertionError(f"Row {i} {fld} overclaim {m.group(0)!r}")

    return {"total_rows": len(rows), "columns": len(hdr)}


if __name__ == "__main__":
    res = validate_linimasa_csv()
    print(f"verify_linimasa_backend_contract OK: {res['total_rows']} rows x {res['columns']} cols")
