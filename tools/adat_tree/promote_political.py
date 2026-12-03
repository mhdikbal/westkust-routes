"""Gabungkan klasifikasi relasi politik (keluaran tim di outputs/) menjadi data terlacak data/research/adat_tree/political_relations.csv.
Pemakaian: python3 -B tools/adat_tree/promote_political.py <relation_class_1.csv> [...]"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/research/adat_tree/political_relations.csv"
ROSTER = ROOT / "data/research/adat_tree/roster_attestations.csv"
COLS = ["roster_id", "relation_class", "political", "other_party_form", "other_party_polity", "valence", "common_enemy_signal",
        "voc_pragmatism_signal", "basis_phrase", "confidence", "rationale"]

if __name__ == "__main__":
    year = {r["roster_id"]: int(r["year"]) for r in csv.DictReader(open(ROSTER, newline="", encoding="utf-8"))}
    rows = []
    for p in sys.argv[1:]:
        with open(p, newline="", encoding="utf-8") as fh:
            rows += [{c: (x.get(c) or "").strip() for c in COLS} for x in csv.DictReader(fh)]
    rows.sort(key=lambda x: (year[x["roster_id"]], x["roster_id"]))
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print("ditulis", len(rows), "baris ke", OUT.relative_to(ROOT))
