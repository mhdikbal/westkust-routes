#!/usr/bin/env python3
"""Sisir ekstrak Beaulieu (1619-1622) dari John Harris Vol. 1 untuk Aceh, Pesisir Barat, Indrapura, & Jambi."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IN_TXT = ROOT / "docs/beaulieu_1619_1622_harris_extract.txt"
OUT_CSV = ROOT / "data/research/beaulieu_1621_sumatra_mentions.csv"

SUMATRA_PAT = re.compile(
    r"\b(achin|acheen|tecoo|ticou|tiku|priaman|pariaman|passaman|pasaman|baros|barus|barrous|"
    r"padang|padan|indrap\w*|andrip\w*|andrap\w*|salido|minang\w*|manic\w*|jambi|jambo|iamby|"
    r"palembang|palimban|bantam|sumatra)\b",
    re.I,
)
ENTITY_PAT = re.compile(
    r"\b(achin|acheen|tecoo|ticou|tiku|priaman|pariaman|passaman|pasaman|baros|barus|barrous|"
    r"padang|padan|indrap\w*|andrip\w*|andrap\w*|salido|minang\w*|manic\w*|jambi|jambo|iamby|"
    r"palembang|palimban|bantam|sumatra|panglima|sabandar|pepper|gold|vassal|tributary)\b",
    re.I,
)


def main() -> None:
    lines = IN_TXT.read_text(encoding="utf-8", errors="ignore").splitlines()
    rows = []
    for i, l in enumerate(lines, 1):
        if SUMATRA_PAT.search(l):
            ctx = " ".join(re.sub(r"\s+", " ", x.strip()) for x in lines[max(0, i - 2):min(len(lines), i + 2)] if x.strip())
            ents = sorted({m.group(1).lower() for m in ENTITY_PAT.finditer(ctx)})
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

    print(f"Swept {len(rows)} Sumatra/Aceh lines in {IN_TXT.name}")
    for kw_re, label in [
        (r"ticou|tecoo|tiku", "TIKU/TICOU"),
        (r"priaman|pariaman", "PRIAMAN"),
        (r"baros|barus|barrous", "BAROS"),
        (r"padang|padan\b", "PADANG/PADAN"),
        (r"andrip|indrap|andrap", "INDRAPURA"),
        (r"jambi|jambo|iamby", "JAMBI"),
        (r"minang|manic", "MINANGKABAU"),
    ]:
        pat = re.compile(kw_re, re.I)
        sub = [r for r in rows if pat.search(r["line_text"])]
        print(f"\n=== {label}: {len(sub)} hits ===")
        for r in sub[:10]:
            print(f"  L{r['line_no']}: {r['context_3lines'][:155]}")


if __name__ == "__main__":
    main()
