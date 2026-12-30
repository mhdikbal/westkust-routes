#!/usr/bin/env python3
"""Sisir seluruh docs/kisah_kapal_karam_sumatra.txt (Henrique Dias, Nau S. Paulo 1561) untuk tata kelola adat & geografi Sumatra."""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IN_TXT = ROOT / "docs/kisah_kapal_karam_sumatra.txt"
OUT_CSV = ROOT / "data/research/dias_1561_sumatra_mentions.csv"

MAIN_PAT = re.compile(
    r"\b(samatra|çamatra|achem|monancabo|menencabo|campar|mit[aá]o|sunda|malaca|lamp[oõ]es|"
    r"xabandar|xeque|bendara|baleus|bandel|principaes|ref[eé]ns|crisses|almadias|"
    r"ouro|pimenta|beijoim|confora|gengibre|calamba|156[01])\b",
    re.I,
)


def main() -> None:
    lines = IN_TXT.read_text(encoding="utf-8", errors="ignore").splitlines()
    rows = []
    counts = Counter()
    for i, l in enumerate(lines, 1):
        ms = MAIN_PAT.findall(l)
        if not ms:
            continue
        for m in ms:
            counts[m.lower()] += 1
        ctx = " ".join(re.sub(r"\s+", " ", x.strip()) for x in lines[max(0, i - 2):min(len(lines), i + 2)] if x.strip())
        ents = sorted({m.lower() for m in ms})
        rows.append({
            "line_no": i,
            "matched_entities": ";".join(ents),
            "line_text": re.sub(r"\s+", " ", l.strip()),
            "context_3lines": ctx[:450],
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["line_no", "matched_entities", "line_text", "context_3lines"])
        w.writeheader()
        w.writerows(rows)

    print(f"Swept {len(rows)} matching lines in {IN_TXT.name}")
    print("Top counts:", counts.most_common(25))
    after_2135 = [r for r in rows if r["line_no"] > 2135]
    print(f"Matches after L2135: {len(after_2135)}")
    for r in after_2135[:10]:
        print(f"  L{r['line_no']}: {r['line_text'][:120]}")


if __name__ == "__main__":
    main()
