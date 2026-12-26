#!/usr/bin/env python3
"""CLI non-destruktif untuk mencatat hasil verifikasi citra paleografi NA ke
`data/research/paleography_verification_queue.csv`.

Contoh:
  python3 tools/graph_v2/record_paleography_check.py \
    --packet PALEO-001 --status VERIFIED_CORRECTED \
    --reading "Raja Adat" --by "Muhammad Ikbal" --rebuild
"""
import argparse
import csv
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUEUE = ROOT / "data/research/paleography_verification_queue.csv"
ALLOWED_STATUSES = ("PENDING_IMAGE_CHECK", "VERIFIED_MATCH", "VERIFIED_CORRECTED", "UNREADABLE")
BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)


def update_packet_status(
    queue_path: Path,
    packet_id: str,
    status: str,
    reading: str = "",
    verified_by: str = "",
    verified_date: str = "",
    note: str = "",
) -> dict:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Invalid status {status!r}; allowed={ALLOWED_STATUSES}")
    for text in (reading, verified_by, note):
        if text and BANNED_RE.search(text):
            raise ValueError(f"Overclaim term prohibited: {BANNED_RE.search(text).group(0)!r}")

    with queue_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    target = None
    for row in rows:
        if (row.get("packet_id") or "").strip() == packet_id.strip():
            row["verification_status"] = status
            if reading:
                row["verified_reading"] = reading
            if verified_by:
                row["verified_by"] = verified_by
            row["verified_date"] = verified_date or dt.date.today().isoformat()
            if note:
                row["epistemic_note"] = note
            target = dict(row)
            break

    if target is None:
        raise KeyError(f"Packet {packet_id!r} not found in {queue_path}")

    with queue_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Record paleography image check result into verification queue CSV.")
    parser.add_argument("--packet", required=True, help="Packet ID, e.g. PALEO-001")
    parser.add_argument("--status", required=True, choices=ALLOWED_STATUSES)
    parser.add_argument("--reading", default="", help="Verified reading from NA scan")
    parser.add_argument("--by", default="", help="Verifier name")
    parser.add_argument("--date", default="", help="ISO date YYYY-MM-DD (defaults to today)")
    parser.add_argument("--note", default="", help="Optional updated epistemic note")
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE), help="Path to paleography_verification_queue.csv")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild graph_v2_data.json and viz_data.json")
    args = parser.parse_args()

    updated = update_packet_status(
        queue_path=Path(args.queue),
        packet_id=args.packet,
        status=args.status,
        reading=args.reading,
        verified_by=args.by,
        verified_date=args.date,
        note=args.note,
    )
    print(f"Updated {updated['packet_id']} ({updated['inv_scan']}) -> {updated['verification_status']}")

    if args.rebuild:
        subprocess.run([sys.executable, str(ROOT / "tools/graph_v2/build_graph_v2.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "tools/adat_viz/export_viz.py")], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
