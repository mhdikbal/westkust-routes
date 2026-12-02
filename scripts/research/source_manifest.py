#!/usr/bin/env python3
"""Verifikasi atau segarkan data/research/source_manifest.csv terhadap korpus lokal (di luar git).

Korpus sumber (docs/DR*, docs/Plakaatboek, dst.) sengaja TIDAK dilacak git; manifest ini melacak
identitas, hash, ukuran, cakupan, otoritas pemrosesan, dan status duplikat/saksi paralel.
Berkas yang tidak ada secara lokal dilaporkan LOCAL_SOURCE_REQUIRED (bukan galat).

  python scripts/research/source_manifest.py verify            # ukuran semua berkas; hash berkas <= --max-hash-mb
  python scripts/research/source_manifest.py verify --all-hashes
  python scripts/research/source_manifest.py refresh           # hitung ulang sha256/ukuran/baris; metadata kurasi dipertahankan
"""
import argparse, csv, hashlib, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "data" / "research" / "source_manifest.csv"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_lines(path: Path) -> int:
    n = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            n += chunk.count(b"\n")
    return n


def load():
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def verify(max_hash_mb: float, all_hashes: bool) -> int:
    problems, missing, checked = [], 0, 0
    for r in load():
        rel = r["local_relative_path"]
        if not rel:
            continue
        p = REPO / rel
        if not p.is_file():
            missing += 1
            continue
        checked += 1
        if str(p.stat().st_size) != r["size_bytes"]:
            problems.append(f"ukuran berbeda: {rel}")
            continue
        if all_hashes or p.stat().st_size <= max_hash_mb * 1_000_000:
            if sha256(p) != r["sha256"]:
                problems.append(f"sha256 berbeda: {rel}")
    print(f"diperiksa={checked} LOCAL_SOURCE_REQUIRED={missing} masalah={len(problems)}")
    for p in problems:
        print("  ", p)
    return 1 if problems else 0


def refresh() -> int:
    rows = load()
    cols = list(rows[0].keys())
    for r in rows:
        rel = r["local_relative_path"]
        p = REPO / rel if rel else None
        if p is not None and p.is_file():
            r["sha256"], r["size_bytes"] = sha256(p), str(p.stat().st_size)
            if r["file_type"] in ("md", "txt", "ocr_sidecar"):
                r["line_count"] = str(count_lines(p))
            r["availability_status"] = "LOCAL_PRESENT"
        elif rel:
            r["availability_status"] = "LOCAL_SOURCE_REQUIRED"
    with MANIFEST.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"disegarkan: {len(rows)} baris")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["verify", "refresh"])
    ap.add_argument("--max-hash-mb", type=float, default=5.0)
    ap.add_argument("--all-hashes", action="store_true")
    a = ap.parse_args(argv)
    return verify(a.max_hash_mb, a.all_hashes) if a.command == "verify" else refresh()


if __name__ == "__main__":
    sys.exit(main())
