#!/usr/bin/env python3
"""Opsi B — Scanner for 21 Pre-1681 (1641-1680) & Post-1780 (1779-1792) VOC OBP Inventories
from GLOBALISE v2 (doi:10.34894/50ZYWS on DataverseNL).

Closes the Zenodo 1681-1780 window gap by scanning full GLOBALISE v2 HTR text for:
  - Early East-Coast & West-Coast Minangkabau/Pagaruyung/Indragiri/Jambi attestations (1641-1680)
  - Late-VOC & 1781-1792 British capture / Padang / Pulau Cingkuk / regenten records
  - Gallop (2015) / Drakard (1999) sigillographic markers (Abdul Jalil, cap/zegel, brandende bergen)
  - Bounded archival silence check on Jambu Lipo / Lubuk Tarok / Bagindo Tan Ameh / Pulau Punjung.

Outputs:
  - data/research/globalise_v2_out_of_window_scan.json
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
V2_DIR = Path("/Users/ladangid/.gemini/antigravity-cli/brain/d3096cff-33ac-48bc-a395-9da2f824b8a2/scratch/dataverse_globalise/v2_txt")
OUT_JSON = ROOT / "data/research/globalise_v2_out_of_window_scan.json"

INV_META: dict[str, tuple[str, str, str]] = {
    "1135": ("PRE_1681", "1641", "Jambi joncq & East Coast papers"),
    "1155": ("PRE_1681", "1645", "Jan Dircxz Puijt in Jambi"),
    "1217": ("PRE_1681", "1649", "Contract VOC & Acehnese settlements on Sumatra's Westkust"),
    "1237": ("PRE_1681", "1660-1661", "Extract Jambi Daghregister 1660-1661"),
    "1245": ("PRE_1681", "1664", "Translated letters of King & Rijksbestuurder of Indragiri"),
    "1251": ("PRE_1681", "1665", "Three translated letters of Westkust regents"),
    "1261": ("PRE_1681", "1667", "Pulau Cingkuk, Palembang, Jambi letters to Batavia"),
    "1269": ("PRE_1681", "1669", "Translated letters of Pangeran Adipati Anum of Jambi"),
    "1315": ("PRE_1681", "1676", "Westkust mineral/mining report by Johannes Hoffman (Salido)"),
    "1341": ("PRE_1681", "1679", "Provisional mining ordinance (Salido berghordre)"),
    "1352": ("PRE_1681", "1680-1681", "Commissaris Laurens Pit letters from Padang"),
    "8303": ("POST_1780", "1779-1781", "Sumatra's Westkust 1779 & Pulau Chinco 2 Jan - 14 Apr 1781"),
    "3583": ("POST_1780", "1781", "Resolutien van Sumatra's Westkust 6 Jan - 18 Aug 1781"),
    "3604": ("POST_1780", "1782", "Letter of Padang Capitain Chinees Lou Tjoanko"),
    "3629": ("POST_1780", "1783", "Advocaat-fiscaal Jacob de Meijer report on 1781 surrender of SWK"),
    "3712": ("POST_1780", "1786", "Opperhoofd Padang Von Erath to Batavia"),
    "3908": ("POST_1780", "1788-1789", "Outgoing letterbook Commandeur & Raad Padang"),
    "3822": ("POST_1780", "1789", "Opperhoofd & secunde Padang extract missive"),
    "3962": ("POST_1780", "1791", "Report of Opperhoofd Petrus Theodorus Chasse"),
    "3971": ("POST_1780", "1792", "Transfer memoir of outgoing Opperhoofd Von Erath"),
    "3985": ("POST_1780", "1792", "Missive of Opperhoofd Philippus Johannes van der Stengh"),
}

PATTERNS: dict[str, re.Pattern[str]] = {
    "PAGARUYUNG_MINANGKABAU": re.compile(r"\b(?:pag+er[oeiu]+j\w*|pagar[ou]y\w*|manin[gk]cab\w*|manicab\w*|minangkab\w*)\b", re.I),
    "INDRAGIRI_KUANTAN": re.compile(r"\b(?:indragir\w*|andragir\w*|quantan|kuantan)\b", re.I),
    "JAMBI_BATANG_HARI": re.compile(r"\b(?:jamb[iy]j?|djamb[iy]|batang\s*har[iy]|lim[ou]n|tambes\w*|tabir)\b", re.I),
    "SIAK_KAMPAR_PATAPAHAN": re.compile(r"\b(?:siack?|siaca|kampar|campar|patapahan|pattapahan|bencalis|bengkalis)\b", re.I),
    "SIGUNTUR_SITIUNG": re.compile(r"\b(?:sigoent\w*|sigunt\w*|sigont\w*|sation|sitiung)\b", re.I),
    "SUMPUR_BUO_SURUASO_TARAP": re.compile(r"\b(?:sompoe|sumpur|boeo|soeroeas\w*|sourouas\w*|suruas\w*|song[iy]\s*trap|sungai\s*tarap)\b", re.I),
    "PADANG_SALIDO_PAINAN": re.compile(r"\b(?:padangh?|salido|sillida|painan|pijnang|poeloe?\s*(?:tj|ch|c)in[ck]o|pulau\s*chinco)\b", re.I),
    "PARIAMAN_TIKU_BARUS_INDRAPURA": re.compile(r"\b(?:priaman|pariaman|ticou|tikoe|baros|barus|indrap[ou]e?ra|anak\s*s[ou]ng[ae]i)\b", re.I),
    "KERINCI_SUNGAI_PAGU": re.compile(r"\b(?:corint[sj]\w*|kerinc\w*|song[iy]\s*pagoe|sungai\s*pagu)\b", re.I),
    "ABDUL_JALIL_PUTRI_JAMILAN": re.compile(r"\b(?:abd[ou]l\s*d?jal[ie]l|p[ou]etr[iy]\s*(?:d?jamil|smel)\w*)\b", re.I),
    "CAP_ZEGEL_BEVELBRIEF": re.compile(r"\b(?:tjap|tsjap|zegel|segel|bevelbrief|rijx.?segel)\b", re.I),
    "REGENT_PANGLIMA_PENGHULU": re.compile(r"\b(?:hoofd\s*regent|regenten?|panglima|ponghoulou\w*|penghulu|mantri|recognitie|sluijkhandel|morshandel)\b", re.I),
    "CAPTURE_1781_EIC": re.compile(r"\b(?:botham|heemsker[ck]|van\s+kempen|fort\s+marlborough|engels\w*\s+overga|capitulat\w*|le\s*m[eê]me|chass[eé])\b", re.I),
    "JAMBU_LIPO_TARGET": re.compile(r"\b(?:jambu\s*lipo|djamboe\s*lipo|lubuk\s*tarok|bagindo\s*tan\s*ameh|kalambu\s*suto|pulau\s*punjung)\b", re.I),
}


def main() -> None:
    inv_summaries = []
    window_totals: dict[str, Counter[str]] = {"PRE_1681": Counter(), "POST_1780": Counter()}
    highlight_excerpts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total_lines = 0
    total_chars = 0

    for inv, (win, yr_lbl, title) in INV_META.items():
        fp = V2_DIR / f"{inv}.txt"
        if not fp.exists():
            continue
        raw = fp.read_text(encoding="utf-8", errors="ignore")
        lines = raw.splitlines()
        total_lines += len(lines)
        total_chars += len(raw)

        inv_counts: dict[str, int] = {}
        for pk, rx in PATTERNS.items():
            hits = 0
            for i, ln in enumerate(lines, 1):
                if rx.search(ln):
                    hits += 1
                    if pk in ("PAGARUYUNG_MINANGKABAU", "INDRAGIRI_KUANTAN", "SIGUNTUR_SITIUNG", "SUMPUR_BUO_SURUASO_TARAP", "ABDUL_JALIL_PUTRI_JAMILAN", "CAP_ZEGEL_BEVELBRIEF", "CAPTURE_1781_EIC", "JAMBU_LIPO_TARGET"):
                        if len(highlight_excerpts[f"{win}:{pk}"]) < 8:
                            ctx = " ".join(lines[max(0, i - 2):min(len(lines), i + 2)])
                            highlight_excerpts[f"{win}:{pk}"].append({
                                "inv": inv,
                                "year_label": yr_lbl,
                                "line": i,
                                "excerpt": re.sub(r"\s+", " ", ctx).strip()[:230],
                            })
            if hits:
                inv_counts[pk] = hits
                window_totals[win][pk] += hits

        inv_summaries.append({
            "inv": inv,
            "window": win,
            "year_label": yr_lbl,
            "title": title,
            "lines": len(lines),
            "size_kb": fp.stat().st_size // 1024,
            "pattern_line_hits": inv_counts,
        })

    out = {
        "schema": "globalise_v2_out_of_window_sumatra_scan_v1",
        "source_doi": "doi:10.34894/50ZYWS",
        "index_doi": "doi:10.34894/OP20NM",
        "inventories_scanned": len(inv_summaries),
        "total_lines_scanned": total_lines,
        "total_chars_scanned": total_chars,
        "jambu_lipo_hits_total": window_totals["PRE_1681"]["JAMBU_LIPO_TARGET"] + window_totals["POST_1780"]["JAMBU_LIPO_TARGET"],
        "window_totals": {k: dict(v.most_common()) for k, v in window_totals.items()},
        "highlight_excerpts": dict(highlight_excerpts),
        "inventories": inv_summaries,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"DONE GLOBALISE v2 Scan: invs={len(inv_summaries)} lines={total_lines:,} chars={total_chars:,} jambu_lipo={out['jambu_lipo_hits_total']}")
    print("PRE-1681 TOTALS:", dict(window_totals["PRE_1681"].most_common()))
    print("POST-1780 TOTALS:", dict(window_totals["POST_1780"].most_common()))
    for k in sorted(highlight_excerpts):
        print(f"\n=== {k} ({len(highlight_excerpts[k])} samples) ===")
        for ex in highlight_excerpts[k][:4]:
            print(f"  [inv {ex['inv']} ({ex['year_label']}) L{ex['line']}] {ex['excerpt'][:190]}")


if __name__ == "__main__":
    main()
