#!/usr/bin/env python3
"""Sisir menyeluruh docs/voyagesofsirjame00markrich.md (Lancaster 1601-1603) untuk Aceh, Tiku, Pariaman, Passaman."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IN_MD = ROOT / "docs/voyagesofsirjame00markrich.md"
OUT_CSV = ROOT / "data/research/lancaster_1602_sumatra_mentions.csv"

SUMATRA_PAT = re.compile(
    r"\b(achin|acheen|priaman|pariaman|tiku|tecoo|passaman|pasaman|indrap\w*|indop\w*|baros|barus|padang|salido|sumatra)\b",
    re.I,
)
ENTITY_PAT = re.compile(
    r"\b(achin|acheen|priaman|pariaman|tiku|tecoo|passaman|pasaman|indrap\w*|indop\w*|baros|barus|padang|salido|sumatra|"
    r"sabandar|shahbandar|panglima|governor|pepper|king of achin|king of acheen)\b",
    re.I,
)


def main() -> None:
    lines = IN_MD.read_text(encoding="utf-8", errors="ignore").splitlines()
    rows = []
    for i, l in enumerate(lines, 1):
        if SUMATRA_PAT.search(l):
            ctx = " ".join(x.strip() for x in lines[max(0, i - 2):min(len(lines), i + 2)] if x.strip())
            ents = sorted({m.group(1).lower() for m in ENTITY_PAT.finditer(ctx)})
            rows.append({
                "line_no": i,
                "matched_entities": ";".join(ents),
                "line_text": l.strip(),
                "context_3lines": ctx[:450],
            })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["line_no", "matched_entities", "line_text", "context_3lines"])
        w.writeheader()
        w.writerows(rows)

    print(f"Extracted {len(rows)} Sumatra/Aceh lines from {IN_MD.name}")
    for kw in ("priaman", "tiku", "tecoo", "passaman"):
        sub = [r for r in rows if kw in r["matched_entities"].split(";")]
        print(f"\n=== {kw.upper()} ({len(sub)} hits) ===")
        for r in sub:
            print(f"  L{r['line_no']}: {r['context_3lines'][:165]}")


if __name__ == "__main__":
    main()
