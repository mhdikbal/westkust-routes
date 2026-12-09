"""Uji garis ayah/ibu pada pernyataan kekerabatan naskah lokal.
Aturan dikunci sebelum penghitungan di docs/metode-hipotesis-jabatan-negara.md Bagian 9; jangan ubah penanda, istilah, atau ambang tanpa label pasca-hoc.
Pakai: python3 tools/adat_tree/title_line_test.py uu|tambo"""
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "research" / "adat_tree"
TITLE_RX = re.compile(r"bergelar|tuanku|datuk|datuak|bandaharo|panglimo|raja|maharaja|imam|pendito|bagindo", re.I)
AYAH = {"ayah", "bapak"}
IBU = {"mande", "mandenyo", "mandenya", "anduang", "kemenakan", "niniak", "ninik"}
MIN_N = 10
SOURCES = {
    "uu": ("uu_padang_kinship_statements.csv", "uu_padang_kinship_audit.csv", "uu_padang_kinship_direction.csv"),
    "tambo": ("tambo_inderapura_kinship_statements.csv", None, None),
}


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def interpret(k, n):
    if n < MIN_N:
        return "sampel terlalu kecil untuk disimpulkan"
    lo, hi = wilson(k, n)
    if lo > 0.5:
        return "gejala garis ayah pada sumber ini; perlu uji pada sumber lain"
    if hi < 0.5:
        return "gejala garis ibu pada sumber ini; perlu uji pada sumber lain"
    return "tidak menentukan"


def classify(r, audit_bad, direction):
    if r["id"] in audit_bad or direction.get(r["id"]) == "TIDAK_JELAS":
        return ("TIDAK_LAYAK", "ditandai audit atau arah tidak jelas")
    if not TITLE_RX.search(r["person_a"]):
        return ("TIDAK_LAYAK", "person_a tanpa penanda gelar")
    if not TITLE_RX.search(r["person_b"]):
        return ("TIDAK_LAYAK", "person_b tanpa penanda gelar")
    if ";" in r["person_b"]:
        return ("TIDAK_LAYAK", "person_b lebih dari satu nama")
    term = r["term_as_written"].strip().lower().split()[0] if r["term_as_written"].strip() else ""
    if term in AYAH:
        return ("AYAH", "")
    if term in IBU:
        return ("IBU", "")
    return ("TIDAK_LAYAK", "istilah tidak menentukan garis")


def run(source):
    stm, aud, dire = SOURCES[source]
    rows = list(csv.DictReader(open(D / stm, encoding="utf-8")))
    bad = set()
    if aud:
        bad = {r["statement_id"] for r in csv.DictReader(open(D / aud, encoding="utf-8")) if r["issue"] in ("PARSE_INFERRED", "ARAH_PEMBACAAN_LEMAH")}
    direction = {}
    if dire:
        direction = {r["statement_id"]: r["direction"] for r in csv.DictReader(open(D / dire, encoding="utf-8"))}
    elif source == "tambo":
        direction = {r["id"]: r.get("direction", "") for r in rows}
    out = [(r["id"],) + classify(r, bad, direction) for r in rows]
    k = sum(1 for o in out if o[1] == "AYAH")
    m = sum(1 for o in out if o[1] == "IBU")
    lo, hi = wilson(k, k + m)
    return {"source": source, "n": k + m, "k": k, "m": m, "share_ayah": (k / (k + m)) if k + m else None, "wilson95": [round(lo, 4), round(hi, 4)],
            "interpretation": interpret(k, k + m), "eligible": [o[0] for o in out if o[1] in ("AYAH", "IBU")],
            "excluded": {o[0]: o[2] for o in out if o[1] == "TIDAK_LAYAK"}}


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else "uu"), ensure_ascii=False, indent=1))
