#!/usr/bin/env python3
"""Promosikan status paket bukti HTR_UNCHECKED menjadi HTR_VERIFIED setelah pemeriksaan citra NA oleh peneliti.

Penggunaan:
  python3 tools/enclosure_salido/promote_htr_verified.py \\
    --packet HTR-P1-21 \\
    --note "Cek citra NA 8492_0274 oleh Ikbal: f 529.078:4:4 & f 138.310:5:- cocok" \\
    --date 2026-12-23 \\
    --dry-run

Idempoten & bebas dependensi eksternal:
- Memvalidasi keberadaan --packet dan menjaga pagar anti-overclaim pada --note.
- Memperbarui htr_salido_1670_1738_evidence_packets.csv, header berkas htr_extracts,
  serta baris yang merujuk extract_file sama pada salido_slave_circuits_corpus.csv dan
  salido_settlement_intermarriage_4layers.csv.
"""
import argparse
import csv
import datetime as dt
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PACKETS_CSV = ROOT / "data/research/enclosure_salido/htr_salido_1670_1738_evidence_packets.csv"
SLAVE_CSV = ROOT / "data/research/enclosure_salido/salido_slave_circuits_corpus.csv"
LAPIS4_CSV = ROOT / "data/research/enclosure_salido/salido_settlement_intermarriage_4layers.csv"

BANNED = [
    "terbukti", "dikonfirmasi", "terkonfirmasi", "mengonfirmasi",
    "membuktikan", "identik", "pasti", "mutlak", "tuntas",
    "confirmed", "dominan", "orang yang sama",
]


def _check_banned(text: str) -> None:
    low = text.lower()
    for term in BANNED:
        if term == "orang yang sama":
            if term in low:
                raise ValueError(f"Catatan peninjauan memuat istilah terlarang '{term}'")
        elif re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low):
            raise ValueError(f"Catatan peninjauan memuat istilah terlarang '{term}'")


def _read_csv(path: pathlib.Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def _write_csv(path: pathlib.Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Promosikan status HTR_UNCHECKED ke HTR_VERIFIED setelah cek citra NA.")
    ap.add_argument("--packet", action="append", required=True, help="ID paket di htr_salido_1670_1738_evidence_packets.csv (dapat diulang)")
    ap.add_argument("--note", required=True, help="Catatan ringkas hasil verifikasi citra NA")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="Tanggal verifikasi (YYYY-MM-DD)")
    ap.add_argument("--dry-run", action="store_true", help="Tampilkan perubahan tanpa menulis berkas")
    args = ap.parse_args(argv)

    _check_banned(args.note)
    targets = list(dict.fromkeys(p.strip() for p in args.packet if p.strip()))
    if not targets:
        raise ValueError("Minimal satu --packet diperlukan")

    pkt_fields, pkt_rows = _read_csv(PACKETS_CSV)
    by_id = {r["packet_id"]: r for r in pkt_rows}
    missing = [pid for pid in targets if pid not in by_id]
    if missing:
        raise ValueError(f"packet_id tidak ditemukan di {PACKETS_CSV.name}: {missing}")

    promoted_extracts: set[str] = set()
    pkt_changes: list[str] = []
    stamp = f"DIVERIFIKASI_CITRA_PENELITI ({args.date}): {args.note.strip()}"

    for pid in targets:
        r = by_id[pid]
        promoted_extracts.add(r["extract_file"])
        old_layer = r["source_layer"]
        old_status = r["reading_status"]
        if old_layer == "GT_PAGEXML_NA":
            raise ValueError(f"{pid} berstatus GT_PAGEXML_NA dan tidak perlu dipromosikan")
        r["source_layer"] = "HTR_VERIFIED"
        r["reading_status"] = "HTR_DIVERIFIKASI_PENELITI"
        flag = (r.get("numeric_or_reading_flag") or "").strip()
        flag_clean = re.sub(r"^HTR_UNCHECKED_BELUM_DIPERIKSA_PENELITI\s*:?\s*", "", flag)
        if stamp not in flag_clean:
            r["numeric_or_reading_flag"] = f"{stamp}; {flag_clean}".strip("; ") if flag_clean else stamp
        pkt_changes.append(f"{pid} ({r['extract_file']}): {old_layer}/{old_status} -> HTR_VERIFIED/HTR_DIVERIFIKASI_PENELITI")

    # Sync linked rows in slave_circuits & lapis4
    slv_fields, slv_rows = _read_csv(SLAVE_CSV)
    slv_changes: list[str] = []
    for r in slv_rows:
        if r["file_path"] in promoted_extracts and r["source_layer"] == "HTR_UNCHECKED":
            r["source_layer"] = "HTR_VERIFIED"
            r["verification_status"] = "DIVERIFIKASI_PENELITI"
            slv_changes.append(r["evidence_id"])

    l4_fields, l4_rows = _read_csv(LAPIS4_CSV)
    l4_changes: list[str] = []
    for r in l4_rows:
        if r["file_path"] in promoted_extracts and r["source_layer"] == "HTR_UNCHECKED":
            r["source_layer"] = "HTR_VERIFIED"
            r["verification_status"] = "DIVERIFIKASI_PENELITI"
            l4_changes.append(r["case_id"])

    # Sync extract header lines (# source_kind=... status=HTR_DIVERIFIKASI_PENELITI)
    ext_updates: list[str] = []
    ext_new_contents: dict[pathlib.Path, str] = {}
    for rel in sorted(promoted_extracts):
        p = ROOT / rel
        if not p.exists():
            raise FileNotFoundError(f"Berkas ekstrak tidak ditemukan: {rel}")
        lines = p.read_text(encoding="utf-8").splitlines()
        changed = False
        for i in range(min(3, len(lines))):
            if "status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)" in lines[i]:
                lines[i] = lines[i].replace(
                    "status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)",
                    f"status=HTR_DIVERIFIKASI_PENELITI ({args.date})",
                )
                changed = True
            elif "status=HTR_UNCHECKED" in lines[i]:
                lines[i] = lines[i].replace("status=HTR_UNCHECKED", f"status=HTR_DIVERIFIKASI_PENELITI ({args.date})")
                changed = True
        if changed:
            ext_updates.append(rel)
            ext_new_contents[p] = "\n".join(lines) + "\n"

    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    print(f"[{mode}] Packets ({len(pkt_changes)}):")
    for c in pkt_changes:
        print(" ", c)
    print(f"[{mode}] Synced slave_circuits ({len(slv_changes)}): {slv_changes}")
    print(f"[{mode}] Synced lapis4 ({len(l4_changes)}): {l4_changes}")
    print(f"[{mode}] Updated extract headers ({len(ext_updates)}): {ext_updates}")

    if not args.dry_run:
        _write_csv(PACKETS_CSV, pkt_fields, pkt_rows)
        if slv_changes:
            _write_csv(SLAVE_CSV, slv_fields, slv_rows)
        if l4_changes:
            _write_csv(LAPIS4_CSV, l4_fields, l4_rows)
        for p, txt in ext_new_contents.items():
            p.write_text(txt, encoding="utf-8")
        print("Berikutnya jalankan:\n  cargo run --manifest-path tools/enclosure_salido/Cargo.toml -- validate\n  cargo run --manifest-path tools/enclosure_salido/Cargo.toml -- export")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
