"""Promosikan roster tahunan (keluaran tim di outputs/) menjadi data terlacak data/research/adat_tree/roster_attestations.csv.
Hanya baris yang kutipannya terbukti ada di baris sumber yang dipromosikan; region dinormalkan; urut tahun lalu id.
Pemakaian: python3 -B tools/adat_tree/promote_roster.py <roster_1.csv> [<roster_2.csv> ...]"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/research/adat_tree/roster_attestations.csv"
COLS = ["roster_id", "year", "volume", "line_start", "line_end", "polity_or_place", "region", "actor_form_source", "title_form_source",
        "layer", "role", "voice", "relation_phrase", "keyser_or_pertuan_in_passage", "quote", "notes"]
LAYERS = {"L1_VOC_TERM", "LOCAL_FORMULA", "UNCLEAR"}


def region_of(v):
    s = (v or "").lower()
    if s in ("westcoast", "inland", "other"):
        return s.upper()
    if "pedalaman" in s or "inland" in s:
        return "INLAND"
    if "pantai barat" in s or "pesisir" in s:
        return "WESTCOAST"
    return "OTHER"


def layer_of(v):
    parts = [p.strip() for p in (v or "").split(";")]
    return parts[0] if parts and parts[0] in LAYERS else "UNCLEAR"


def source_lines(volume, cache):
    for p in (ROOT / "docs/DR" / f"{volume}.md", ROOT / "docs" / f"{volume}.md"):
        if p.exists():
            if p not in cache:
                cache[p] = p.read_text(encoding="utf-8", errors="replace").split("\n")
            return cache[p]
    return None


def promote(paths):
    norm = lambda s: re.sub(r"[\s|]+", "", s).lower()
    rows, dropped, cache = [], [], {}
    for path in paths:
        with open(path, newline="", encoding="utf-8") as fh:
            for x in csv.DictReader(fh):
                x = {c: (x.get(c) or "").strip() for c in COLS}
                try:
                    year = int(re.search(r"\d{4}", x["year"]).group(0)); a = int(x["line_start"]); b = int(x["line_end"])
                except (AttributeError, ValueError):
                    dropped.append((x["roster_id"], "tahun/baris tidak valid")); continue
                lines = source_lines(x["volume"], cache)
                if lines is None or norm(x["quote"]) not in norm("".join(lines[a - 1:b])):
                    dropped.append((x["roster_id"], "kutipan tidak ditemukan")); continue
                x.update(year=str(year), region=region_of(x["region"]), layer=layer_of(x["layer"]), quote=x["quote"][:300])
                rows.append(x)
    rows.sort(key=lambda x: (int(x["year"]), x["roster_id"]))
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    return rows, dropped


if __name__ == "__main__":
    rows, dropped = promote(sys.argv[1:])
    print(f"dipromosikan {len(rows)}; dibuang {len(dropped)}: {dropped[:10]}")
