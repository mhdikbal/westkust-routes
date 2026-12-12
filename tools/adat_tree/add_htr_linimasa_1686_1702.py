"""Tambahkan baris linimasa dari surat Melayu HTR (8366/1695, 8368/1702, 8491/1686, 8488/1682) ke linimasa_events.csv.

Sumber baris: data/research/linimasa_htr_batch_*.csv (teks mesin, HTR_UNCHECKED; locator =
data/research/htr_extracts). Idempoten: baris yang sudah ada (kunci source_document, source_page, year, title)
dilewati. Tidak menyentuh seed ranji.

python3 -B tools/adat_tree/add_htr_linimasa_1686_1702.py"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIN = ROOT / "data/research/linimasa_events.csv"
BATCHES = sorted((ROOT / "data/research").glob("linimasa_htr_batch_*.csv"))


def _key(r):
    return (r["source_document"], r["source_page"], r["year"], r["title"])


def main():
    with open(LIN, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        rows = list(rd)
    new = []
    for b in BATCHES:
        with open(b, encoding="utf-8", newline="") as f:
            new += list(csv.DictReader(f))
    have = {_key(r) for r in rows}
    added = 0
    for r in new:
        if _key(r) not in have:
            rows.append({c: r[c] for c in cols})
            added += 1
    with open(LIN, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    print(f"ditambah {added} baris; linimasa baris: {len(rows)}")


if __name__ == "__main__":
    main()
