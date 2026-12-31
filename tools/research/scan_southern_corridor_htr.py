#!/usr/bin/env python3
"""Tahap 1: Deep HTR sweep of 12 Southern Corridor nodes with narrative vs. garrison classification."""
from __future__ import annotations

import json
import re
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/southern_corridor_htr_sweep.json"

PATTERNS: dict[str, re.Pattern[str]] = {
    "AIR_HAJI": re.compile(r"\b(adj[ae]r\s*:?\s*hadj[ai]?|a[ijy]er\s*hadj[ai]?|air\s*haji|adjer\s*hadd?j[ai]?)\b", re.I),
    "BANDA_SAPULUAH": re.compile(
        r"\b(sapoelo\w*\s+bo\w*\s*band\w*|sapuluboa\w*|thien\s+handel|banda\s+sapuluah|10\s+bandar|sepuluh\s+bandar)\b",
        re.I,
    ),
    "BATANG_KAPAS": re.compile(r"\b(batang\s*cap[ae]s?|batang\s*kapas|battang\s*cap\w*)\b", re.I),
    "KAMBANG": re.compile(r"\b(cambangh?|kambang)\b", re.I),
    "LAKITAN": re.compile(r"\b(lakit[ae]i?n|cakitan|calitan)\b", re.I),
    "SURANTIAH": re.compile(r"\b([pz]irant[ijy]+e?|s[ouie]+rant[ijy]+a?h?|ceurant[ijy]+|sarant[ijy]+)\b", re.I),
    "AMPING_PARAK": re.compile(r"\b(p[ir]+am[ae]n?\s*par[ae]c?k?a?|priampara|pramanparak|ampin[gh]?\s*par[ae]c?k?a?|ampang\s*parak|ampinpar\w*)\b", re.I),
    "PELANGAI": re.compile(r"\b(pelang[ijy]+t?|palang[ijy]+t?|plang[ijy]+)\b", re.I),
    "PUNGGASAN": re.compile(r"\b(pongas[ae]n|punggas[ae]n|poengas[ae]n)\b", re.I),
    "TAPAN_INDRAPURA": re.compile(
        r"\b(tapp?an|j?indrap[ou]+ra|indop[ou]+r[ao]|manj?o?ut[ao]|majutt?a|anak\s*s[ou]ng[ae][ijy])\b",
        re.I,
    ),
    "BAYANG_TARUSAN": re.compile(r"\b(ba[ijy]angh?|taroesan|trou[sf]{1,2}[aei]ng?h?|tarusan|lumpo|loembo)\b", re.I),
    "PAINAN": re.compile(r"\b(p[aeijy]+n[ae]n[gh]?|paijnang|pijnen)\b", re.I),
    "BANTAL_FRONTIER": re.compile(r"\b(bant[ae]ij?an|bantheim|bantal)\b", re.I),
}

POLITICAL_RE = re.compile(
    r"\b(radja|raja|sultan|soutan|regent|panglima|penghulu|ponglou|brief|missive|contract|"
    r"vrede|oorlog|vijand|vyand|gezant|gesant|verban|arrest|klagt|opstand|troubles|"
    r"peper|goud|gout|boete|erken|gesag|coning|koning)\b",
    re.I,
)
GARRISON_RE = re.compile(
    r"\b(monsterrol|monstervol|lasten|transport|soldaat|soldaten|sergeant|sergant|"
    r"coppen|gulden|boekjaar|costpenningen|maandgeld)\b",
    re.I,
)

PRIORITY_PLACES = [
    "AIR_HAJI",
    "BANDA_SAPULUAH",
    "AMPING_PARAK",
    "SURANTIAH",
    "PELANGAI",
    "PUNGGASAN",
    "LAKITAN",
    "BATANG_KAPAS",
    "KAMBANG",
    "BANTAL_FRONTIER",
]

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)


def classify_genre(text: str) -> str:
    pol_hits = len(POLITICAL_RE.findall(text))
    gar_hits = len(GARRISON_RE.findall(text))
    if pol_hits >= 2 or (pol_hits >= 1 and gar_hits == 0):
        return "POLITICAL_DIPLOMATIC_NARRATIVE"
    if gar_hits >= 1:
        return "GARRISON_ACCOUNTING_LEDGER"
    return "POLITICAL_DIPLOMATIC_NARRATIVE" if pol_hits >= 1 else "GARRISON_ACCOUNTING_LEDGER"


def main() -> None:
    t0 = time.time()
    existing_files = {p.name for p in HTR_EXT_DIR.glob("*.txt")}
    invs = sorted(
        {
            p.name.split("_")[-2]
            for p in HTR_EXT_DIR.glob("*.txt")
            if len(p.name.split("_")) >= 2 and p.name.split("_")[-2].isdigit()
        }
    )
    avail_zips = [HTR_ZIP_DIR / f"{inv}.zip" for inv in invs if (HTR_ZIP_DIR / f"{inv}.zip").is_file()]

    hits_by_place: Counter[str] = Counter()
    genre_counts_by_place: dict[str, dict[str, int]] = defaultdict(
        lambda: {"POLITICAL_DIPLOMATIC_NARRATIVE": 0, "GARRISON_ACCOUNTING_LEDGER": 0}
    )
    inv_counts_by_place: dict[str, Counter[str]] = defaultdict(Counter)
    folio_records: list[dict[str, Any]] = []
    cannot_link_excluded_kambang = 0

    for zp in avail_zips:
        inv = zp.stem
        with zipfile.ZipFile(zp, "r") as zf:
            for member in sorted(zf.namelist()):
                if not member.endswith(".txt"):
                    continue
                raw = zf.read(member).decode("utf-8", errors="ignore")
                low = raw.lower()
                matched_places: dict[str, int] = {}
                for place, pat in PATTERNS.items():
                    matches = pat.findall(raw)
                    if not matches:
                        continue
                    if place == "KAMBANG" and any(k in low for k in ("boegis", "slavin", "slavinne")):
                        cannot_link_excluded_kambang += 1
                        continue
                    matched_places[place] = len(matches)
                    hits_by_place[place] += len(matches)
                    inv_counts_by_place[place][inv] += len(matches)

                if matched_places:
                    genre = classify_genre(raw)
                    for place in matched_places:
                        genre_counts_by_place[place][genre] += 1

                    base = member.replace("\\", "/").split("/")[-1]
                    m_scan = re.search(r"_(\d{4})\.txt$", base)
                    scan = m_scan.group(1) if m_scan else base.replace(".txt", "")
                    out_name = f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
                    pol_bonus = 20 if genre == "POLITICAL_DIPLOMATIC_NARRATIVE" else 0
                    score = pol_bonus + sum(
                        matched_places.get(p, 0) * (10 if p in ("AIR_HAJI", "BANDA_SAPULUAH", "AMPING_PARAK", "SURANTIAH", "PUNGGASAN", "PELANGAI") else 4)
                        for p in PRIORITY_PLACES
                    ) + len(matched_places) * 3
                    flat = " ".join(raw.split())
                    folio_records.append({
                        "inv": inv,
                        "scan": scan,
                        "member": base,
                        "extract_filename": out_name,
                        "already_extracted": out_name in existing_files,
                        "genre": genre,
                        "matched_places": matched_places,
                        "priority_score": score,
                        "snippet": flat[:220],
                    })

    # Extract up to 25 highest-priority NEW POLITICAL_DIPLOMATIC_NARRATIVE folios
    pol_candidates = [
        r for r in folio_records
        if not r["already_extracted"]
        and r["genre"] == "POLITICAL_DIPLOMATIC_NARRATIVE"
        and any(p in r["matched_places"] for p in PRIORITY_PLACES)
    ]
    pol_candidates.sort(key=lambda r: (-r["priority_score"], r["inv"], r["scan"]))
    to_extract = pol_candidates[:25]

    extracted_names: list[str] = []
    zip_cache: dict[str, zipfile.ZipFile] = {}
    try:
        for rec in to_extract:
            inv = rec["inv"]
            if inv not in zip_cache:
                zip_cache[inv] = zipfile.ZipFile(HTR_ZIP_DIR / f"{inv}.zip", "r")
            zf = zip_cache[inv]
            member = next((n for n in zf.namelist() if n.endswith(rec["member"])), None)
            if not member:
                continue
            lines = zf.read(member).decode("utf-8", errors="ignore").splitlines()
            dest = HTR_EXT_DIR / rec["extract_filename"]
            header = [
                f"# NL-HaNA_1.04.02_{inv}_{rec['scan']}",
                "# source_kind=HTR_MESIN status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)",
                "# Teks mesin apa adanya; tidak dikoreksi kamus; locator = 'baris L<n>' pada berkas ini.",
            ]
            body = [f"L{i}\t{ln}" for i, ln in enumerate(lines, start=1)]
            dest.write_text("\n".join(header + body) + "\n", encoding="utf-8")
            extracted_names.append(rec["extract_filename"])
    finally:
        for zf in zip_cache.values():
            zf.close()

    elapsed = round(time.time() - t0, 2)
    top20_narrative = [r for r in sorted(folio_records, key=lambda x: (-x["priority_score"], x["inv"], x["scan"])) if r["genre"] == "POLITICAL_DIPLOMATIC_NARRATIVE"][:20]
    payload = {
        "schema": "southern_corridor_htr_sweep_v1",
        "source_tier": "HTR_UNCHECKED",
        "elapsed_seconds": elapsed,
        "inventories_scanned": len(avail_zips),
        "total_matched_folios": len(folio_records),
        "cannot_link_excluded_kambang_boegis": cannot_link_excluded_kambang,
        "hits_by_place": dict(hits_by_place),
        "genre_counts_by_place": dict(sorted(genre_counts_by_place.items())),
        "top_inventories_by_place": {
            p: dict(cnt.most_common(8)) for p, cnt in sorted(inv_counts_by_place.items())
        },
        "newly_extracted_count": len(extracted_names),
        "newly_extracted_folios": extracted_names,
        "top20_matched_folios": top20_narrative,
    }
    out_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    m = BANNED_OVERCLAIM_RE.search(out_text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")
    OUT_JSON.write_text(out_text, encoding="utf-8")

    print(
        f"Southern sweep done in {elapsed}s | zips={len(avail_zips)} | "
        f"matched_folios={len(folio_records)} | newly_extracted_political={len(extracted_names)} | "
        f"hits={dict(hits_by_place)}"
    )


if __name__ == "__main__":
    main()
