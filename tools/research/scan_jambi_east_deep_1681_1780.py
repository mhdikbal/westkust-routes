#!/usr/bin/env python3
"""Deep 100-year (1681-1780) chronological sweep of ALL Jambi, Indragiri/Kuantan,
and Palembang-Minangkabau East-Coast VOC OBP bundles to close pre-1708 and post-1742 gaps.

Outputs structured timeline dossier at `data/research/jambi_east_deep_1681_1780.json`.
All extracted passages remain strictly `HTR_UNCHECKED`.
"""
from __future__ import annotations

import glob
import json
import os
import re
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from tools.research.scan_htr_eastern_darek import (
    DEFAULT_ZIP_DIR,
    OTHER_VOC_RESIDENCY_RE,
    RESIDENCY_PATTERNS,
    YEAR_RE,
    classify_text_residency,
)

OUT_JSON = Path("data/research/jambi_east_deep_1681_1780.json")

DEEP_SIGNALS: dict[str, re.Pattern[str]] = {
    "MINANG_IN_JAMBI_PALEMBANG": re.compile(
        r"\b(?:man[aiou][ck]?ab\w*|minangkab\w*|menangkab\w*|pagg?er[ou]e?[ijy]?[ck]?o?ejong|pagger\s*ro[iy]ang)\b",
        re.IGNORECASE,
    ),
    "TRIAD_SIGUNTUR_SITIUNG": re.compile(
        r"\b(?:bagind[aoe]\s+rat[ouh]e?l?|sig[ou]e?nt[ou]e?r|sigontor|batoedjing[iy]|sation|drie\s+(?:manong|bovenland))\b",
        re.IGNORECASE,
    ),
    "JDP_SOMPOE_BOEO": re.compile(
        r"\b(?:[ij]an[g]?\s*di\s*pert[ou]e?an|sompoe|boeo|begind[aoe]\s+dul|poetri\s+renno|keijser\s+van\s+man)\b",
        re.IGNORECASE,
    ),
    "UPSTREAM_GOLD_PEPPER_SMUGGLING": re.compile(
        r"\b(?:goud\s*mijn|staf.*goud|thail.*goud|sluijk\w*|sluyk\w*|verboden\s+handel|bovenlandse\s+cooplieden|drakenbloed)\b",
        re.IGNORECASE,
    ),
    "INDRAGIRI_KUANTAN_ROYAL": re.compile(
        r"\b(?:(?:coning|koning|sulthan|zulthan|rad[ij]a|pangeran|jang\s*dipertuan)\s+(?:van\s+)?(?:andragir[iy]|indragir[iy]|[qk]o?u?ant[ae][nm]))\b",
        re.IGNORECASE,
    ),
    "PENGHULU_MANTRI_EAST": re.compile(
        r"\b(?:pongh?o?u?l[ou]u?s?|pangoeloe|mantr[iy]s?|rijx\s*bestierder|bovenlandse\s+regenten|rivier\s*regenten|depatt?[iy])\b",
        re.IGNORECASE,
    ),
    "JAMBI_EXILE_OR_WAR": re.compile(
        r"\b(?:pangeran\s+pringa|astra\s+ingalaga|kiaij?\s+gedee?|zulthan\s+anum|radja\s+ketjil|radja\s+ketsjil|radja\s+alam)\b",
        re.IGNORECASE,
    ),
}


def _snip(text: str, s: int, e: int, pad: int = 165) -> str:
    raw = text[max(0, s - pad) : min(len(text), e + pad)].replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", raw).strip()


def worker(zip_path_str: str) -> dict[str, Any] | None:
    zp = Path(zip_path_str)
    inv = zp.stem
    res_counts: Counter[str] = Counter()
    other_score = 0
    years: Counter[str] = Counter()
    pages: list[tuple[str, str]] = []
    try:
        with zipfile.ZipFile(zp, "r") as zf:
            names = [n for n in zf.namelist() if n.endswith(".txt")]
            for idx, name in enumerate(names):
                raw = zf.read(name).decode("utf-8", errors="ignore")
                pages.append((os.path.basename(name), raw))
                w = 2 if idx < 12 else 1
                for rname, rre in RESIDENCY_PATTERNS.items():
                    c = len(rre.findall(raw))
                    if c:
                        res_counts[rname] += c * w
                oc = len(OTHER_VOC_RESIDENCY_RE.findall(raw))
                if oc:
                    other_score += oc * w
                if idx < 30:
                    for y in YEAR_RE.findall(raw[:1200]):
                        years[y] += 1
    except Exception:
        return None

    residency, is_sumatra = classify_text_residency(
        res_counts, other_voc_score=other_score, page_count=max(1, len(pages))
    )
    if not is_sumatra or residency not in {"JAMBI", "PALEMBANG", "MALAKA_SIAK_INDRAGIRI"}:
        return None

    top_years = [int(y) for y, _ in years.most_common(4)]
    year_est = top_years[0] if top_years else None

    sig_counts: Counter[str] = Counter()
    highlights: list[dict[str, Any]] = []

    for pname, raw in pages:
        matched_sigs = {}
        for sname, pat in DEEP_SIGNALS.items():
            m = pat.search(raw)
            if m:
                sig_counts[sname] += 1
                matched_sigs[sname] = m
        # Keep rich multi-signal pages (especially Minangkabau + trade/royal/penghulu in Jambi/Indragiri/Palembang)
        if not matched_sigs:
            continue
        is_rich = (
            ("MINANG_IN_JAMBI_PALEMBANG" in matched_sigs and len(matched_sigs) >= 2)
            or ("TRIAD_SIGUNTUR_SITIUNG" in matched_sigs)
            or ("JDP_SOMPOE_BOEO" in matched_sigs)
            or ("INDRAGIRI_KUANTAN_ROYAL" in matched_sigs)
            or (residency == "JAMBI" and "UPSTREAM_GOLD_PEPPER_SMUGGLING" in matched_sigs)
        )
        if is_rich and len(highlights) < 8:
            # Prefer specific anchor for snippet
            for pref in ("TRIAD_SIGUNTUR_SITIUNG", "JDP_SOMPOE_BOEO", "INDRAGIRI_KUANTAN_ROYAL", "MINANG_IN_JAMBI_PALEMBANG", "UPSTREAM_GOLD_PEPPER_SMUGGLING"):
                if pref in matched_sigs:
                    m = matched_sigs[pref]
                    highlights.append(
                        {
                            "inv_no": inv,
                            "page_file": pname,
                            "residency": residency,
                            "year_est": year_est,
                            "primary_signal": pref,
                            "all_signals": sorted(matched_sigs.keys()),
                            "matched": m.group(0),
                            "snippet": _snip(raw, m.start(), m.end()),
                            "epistemic_tier": "HTR_UNCHECKED",
                        }
                    )
                    break

    return {
        "inv_no": inv,
        "residency": residency,
        "year_est": year_est,
        "page_count": len(pages),
        "signal_page_counts": dict(sig_counts),
        "highlights": highlights,
    }


def main() -> None:
    t0 = time.perf_counter()
    zips = sorted(glob.glob(str(DEFAULT_ZIP_DIR / "*.zip")))
    n_workers = max(1, min(os.cpu_count() or 4, 10))
    results: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        futs = [pool.submit(worker, zp) for zp in zips]
        for f in as_completed(futs):
            r = f.result()
            if r is not None:
                results.append(r)

    results.sort(key=lambda x: (x["residency"], x["year_est"] or 9999, x["inv_no"]))
    elapsed = round(time.perf_counter() - t0, 2)

    by_decade: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in results:
        dec = f"{(r['year_est'] // 10) * 10}s" if r["year_est"] else "UNKNOWN"
        by_decade[dec][r["residency"]] += 1
        by_decade[dec]["MINANG_PAGES"] += r["signal_page_counts"].get("MINANG_IN_JAMBI_PALEMBANG", 0)
        by_decade[dec]["INDRAGIRI_ROYAL_PAGES"] += r["signal_page_counts"].get("INDRAGIRI_KUANTAN_ROYAL", 0)
        by_decade[dec]["JDP_PAGES"] += r["signal_page_counts"].get("JDP_SOMPOE_BOEO", 0)
        by_decade[dec]["SMUGGLING_GOLD_PAGES"] += r["signal_page_counts"].get("UPSTREAM_GOLD_PEPPER_SMUGGLING", 0)

    out = {
        "meta": {
            "east_zips": len(results),
            "elapsed_seconds": elapsed,
            "by_decade": {k: dict(v) for k, v in sorted(by_decade.items())},
        },
        "jambi_chronology": [r for r in results if r["residency"] == "JAMBI"],
        "indragiri_kuantan_highlights": [
            h
            for r in results
            for h in r["highlights"]
            if h["primary_signal"] == "INDRAGIRI_KUANTAN_ROYAL"
        ],
        "pre_1708_and_post_1742_highlights": [
            h
            for r in results
            for h in r["highlights"]
            if r["year_est"] and (r["year_est"] < 1708 or r["year_est"] > 1742)
        ],
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE: {len(results)} East-Coast ZIPs in {elapsed}s")
    print("\nDecade Matrix (East-Coast OBP):")
    for dec, info in sorted(by_decade.items()):
        print(f"  {dec:8s}: {dict(info)}")
    print(f"\nJambi ZIPs ({len(out['jambi_chronology'])}):")
    for r in out["jambi_chronology"]:
        if r["signal_page_counts"]:
            print(f"  inv {r['inv_no']} ({r['year_est']}) [{r['page_count']:3d}p]: {r['signal_page_counts']}")
    print(f"\nIndragiri/Kuantan Royal highlights: {len(out['indragiri_kuantan_highlights'])}")
    print(f"Pre-1708 & Post-1742 highlights: {len(out['pre_1708_and_post_1742_highlights'])}")


if __name__ == "__main__":
    main()
