#!/usr/bin/env python3
"""Sisir seluruh Project Gutenberg #13055 (Robert Kerr Vol. 9) untuk entitas Sumatra & Aceh."""
from __future__ import annotations

import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML_IN = ROOT / "docs/gutenberg_13055_kerr_vol9.htm"
OUT_CSV = ROOT / "data/research/gutenberg_13055_sumatra_mentions.csv"
OUT_MD = ROOT / "docs/gutenberg_13055_full_sumatra_sweep.md"

ENTITY_PAT = re.compile(
    r"\b(sumatra|acheen|achin|atchin|tecoo|tecu|tiku|tico|priaman|pariaman|passaman|pasaman|"
    r"baros|baruse|barus|padang|indrap\w*|andrap\w*|salido|cottatinga|jambo|jambi|minang\w*|manic\w*|"
    r"bencool\w*|silebar|panglima|sabandar|chop|firmaund)\b",
    re.I,
)
SUMATRA_REQUIRED_PAT = re.compile(
    r"\b(sumatra|acheen|achin|atchin|tecoo|tecu|tiku|tico|priaman|pariaman|passaman|pasaman|"
    r"baros|baruse|barus|padang|indrap\w*|andrap\w*|salido|cottatinga|jambo|jambi|minang\w*|manic\w*|"
    r"bencool\w*|silebar)\b",
    re.I,
)
YEAR_PAT = re.compile(r"\b(1[56]\d{2})\b")
CHAP_PAT = re.compile(r"<[^>]+(?:id|name)=[\"']?(chapter[^\"'> ]+)[\"']?[^>]*>", re.I)


def _clean_html(fragment: str) -> str:
    txt = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return re.sub(r"\s+", " ", txt).strip()


def main() -> None:
    raw = HTML_IN.read_text(encoding="utf-8", errors="ignore")
    chap_matches = list(CHAP_PAT.finditer(raw))

    rows: list[dict] = []
    for idx, cm in enumerate(chap_matches):
        cid = cm.group(1)
        s = cm.start()
        e = chap_matches[idx + 1].start() if idx + 1 < len(chap_matches) else len(raw)
        chunk = raw[s:e]

        # Split by <p> or <h*> blocks
        blocks = re.split(r"(?=<(?:p|h[1-6])\b)", chunk, flags=re.I)
        cur_sec = cid
        for p_idx, blk in enumerate(blocks, 1):
            m_hdr = re.match(r"<h[1-6][^>]*>(.*?)</h[1-6]>", blk, flags=re.I | re.S)
            if m_hdr:
                hdr_txt = _clean_html(m_hdr.group(1))
                if hdr_txt:
                    cur_sec = hdr_txt[:120]
                continue
            txt = _clean_html(blk)
            if not txt or len(txt) < 15:
                continue
            if re.match(r"^(SECTION|S\.\d+\.|CHAPTER)\b", txt):
                cur_sec = txt[:120]
            if not SUMATRA_REQUIRED_PAT.search(txt):
                continue

            ents = sorted({m.group(1).lower() for m in ENTITY_PAT.finditer(txt)})
            yrs = sorted(set(YEAR_PAT.findall(txt)))
            rows.append({
                "chapter": cid,
                "section_title": cur_sec,
                "para_idx": p_idx,
                "matched_entities": ";".join(ents),
                "years_mentioned": ";".join(yrs),
                "excerpt": txt,
            })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["chapter", "section_title", "para_idx", "matched_entities", "years_mentioned", "excerpt"])
        w.writeheader()
        w.writerows(rows)

    md = [
        "# Penyisiran Lengkap Project Gutenberg #13055 (Robert Kerr, *General History and Collection of Voyages and Travels*, Vol. 9)",
        "",
        f"- **Total paragraf Sumatra/Aceh terekstrak:** `{len(rows)}` (`chapter3-10` & `chapter3-11`)",
        f"- **Dataset CSV:** `data/research/gutenberg_13055_sumatra_mentions.csv`",
        "",
    ]
    last_chap = None
    last_sec = None
    for r in rows:
        if r["chapter"] != last_chap:
            md.append(f"## `{r['chapter']}`")
            last_chap = r["chapter"]
            last_sec = None
        if r["section_title"] != last_sec:
            md.append(f"### {r['section_title']}")
            last_sec = r["section_title"]
        yr_tag = f" | Tahun: `{r['years_mentioned']}`" if r["years_mentioned"] else ""
        md.append(f"- **[¶{r['para_idx']}]** ({r['matched_entities']}{yr_tag}): {r['excerpt'][:500]}{'...' if len(r['excerpt']) > 500 else ''}")

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Swept {len(rows)} Sumatra/Aceh paragraphs across {len(chap_matches)} chapters.")
    for cid in sorted({r['chapter'] for r in rows}):
        sub = [r for r in rows if r['chapter'] == cid]
        print(f"  {cid}: {len(sub)} paragraphs")


if __name__ == "__main__":
    main()
