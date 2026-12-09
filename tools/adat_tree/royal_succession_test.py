"""Hitung jalur peralihan raja pada sumber VOC (docs/metode-hipotesis-jabatan-negara.md Bagian 11; aturan terkunci sebelum penghitungan).
Pakai: python3 tools/adat_tree/royal_succession_test.py"""
import csv
import json
from pathlib import Path

from adat_tree.title_line_test import MIN_N, wilson

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "research" / "adat_tree"
YEAR_MIN, YEAR_MAX = 1650, 1700


def interpret(k, n):
    if n < MIN_N:
        return "sampel terlalu kecil untuk disimpulkan"
    lo, hi = wilson(k, n)
    if lo > 0.5:
        return "gejala peralihan lewat anak pada sumber VOC"
    if hi < 0.5:
        return "gejala peralihan tidak dominan lewat anak"
    return "tidak menentukan"


def tally(rows):
    anak = saudara = kem = disputed = oor = 0
    for r in rows:
        if r["claim_status"] == "KLAIM_DIBANTAH":
            disputed += 1
            continue
        if not YEAR_MIN <= int(r["year"]) <= YEAR_MAX:
            oor += 1
            continue
        c = r["route_class"]
        anak += c == "ANAK"
        saudara += c == "SAUDARA"
        kem += c == "KEMENAKAN"
    n = anak + saudara + kem
    lo, hi = wilson(anak, n)
    return {"n": n, "anak": anak, "saudara": saudara, "kemenakan": kem, "disputed": disputed, "out_of_range": oor,
            "share_anak": (anak / n) if n else None, "wilson95": [round(lo, 4), round(hi, 4)], "interpretation": interpret(anak, n)}


def load(name):
    p = D / name
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []


def run():
    dr, cd = load("royal_succession_statements_dr.csv"), load("royal_succession_statements_cd.csv")
    return {"dr": tally(dr), "cd": tally(cd), "gabungan": tally(dr + cd)}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=1))
