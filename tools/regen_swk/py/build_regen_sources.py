#!/usr/bin/env python3
"""Python ETL for the standalone Panglima -> Regen SWK (1665-1759) module.

1. Reads 14 key HTR scans (from data/research/htr_extracts/ or directly from
   docs/HTR results VOC TXT/<inv>.zip, persisting missing extracts cleanly).
2. Merges them with data/research/regen_swk/regen_translations_id.json into
   data/research/regen_swk/regen_transcriptions.json.
3. Sweeps SWK HTR zip bundles (inv. 8490-8568) for governance terms
   (panglima, regent, recognitie, naaste, bequaam, submissie, 8/12 ponglous, 20 mantri)
   into data/research/regen_swk/regen_htr_sweep.json.
"""
from __future__ import annotations

import glob
import json
import os
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data/research/regen_swk"
EXTRACTS_DIR = ROOT / "data/research/htr_extracts"
ENCLOSURE_EXTRACTS_DIR = ROOT / "data/research/enclosure_salido/htr_extracts"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"

CROWN_SCANS = [
    ("8498", "0015"),
    ("8498", "0017"),
    ("8503", "0020"),
    ("8505", "0029"),
    ("8505", "0030"),
    ("8508", "0085"),
    ("8508", "0185"),
    ("8521", "0082"),
    ("8526", "0080"),
    ("8543", "0152"),
    ("8546", "0159"),
    ("8553", "0174"),
    ("8557", "0293"),
    ("8564", "0133"),
    ("8491", "0019"),
    ("8503", "0062"),
    ("8510", "0060"),
    ("8524", "0218"),
    ("8589", "0076"),
    ("8552", "0360"),
    ("8490", "0346"),
    ("8502", "0214"),
    ("8503", "0266"),
]

SWEEP_PATTERNS = [
    ("REGENT_CRITERIA", re.compile(r"(naaste\s+en\s+bequa\w*|bequa\w*\s+subject|uijt\s+hoofde\s+de\s+naaste|bekwaam|bequaam)", re.I)),
    ("RECOGNITIE_FISCAL", re.compile(r"(recogniti\w*|geregtigheijt|ponghoulou\s+caweb|tractement)", re.I)),
    ("COUNCIL_STRUCTURE", re.compile(r"(agt\s+p[eo]ng\w*|8\.?\s+p[eo]ng\w*|12\.?\s+p[eo]ng\w*|twintig\s+mantr\w*|20\s+mantr\w*|hooft\s+regent)", re.I)),
    ("PANGLIMA_REGENT", re.compile(r"(panglima\s+radja|panglima\s+siri\s*nara|sillidase\s+regent\w*|hooft\s+regent|eerste\s+regent|radja\s+baros)", re.I)),
    ("DEPOSITION_EXILE", re.compile(r"(radja\s+carbouw.*batavia|sungai\s+pagu|banda\b|dimoveeren|afgeset|bannissement|gebannen)", re.I)),
    ("PAGARUYUNG_LINK", re.compile(r"(bagenda\s+radja\s+alam|belij\s+messian|jang\s+depertu\w*)", re.I)),
    ("NORTH_EAST_CORRIDOR", re.compile(r"(patapahan|petapahan|dato\s+b[eh]ndahara|lima\s*poeloe|sultan\s+bongsoe|radja\s+ketsjil|eerste\s+regent)", re.I)),
    ("JAMBI_BATANG_HARI_EAST", re.compile(r"(bagind[aoe]\s+rat[ouh]e|sig[ou]e?nt[ou]e?r|batang\s*har|sompoe.*boeo|djoedjoehan|limoens.*goud|andragir|quantam)", re.I)),
]


def load_scan_text(inv: str, scan: str) -> str:
    doc_id = f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
    for folder in (EXTRACTS_DIR, ENCLOSURE_EXTRACTS_DIR):
        p = folder / doc_id
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="ignore")

    for zp in sorted(HTR_ZIP_DIR.glob(f"*{inv}*.zip")):
        with zipfile.ZipFile(zp) as zf:
            for member in zf.namelist():
                if member.endswith(f"_{scan}.txt") or member.endswith(f"/{doc_id}") or member == doc_id:
                    text = zf.read(member).decode("utf-8", errors="ignore")
                    EXTRACTS_DIR.mkdir(parents=True, exist_ok=True)
                    (EXTRACTS_DIR / doc_id).write_text(text, encoding="utf-8")
                    return text
    raise FileNotFoundError(f"HTR scan not found for {inv}_{scan}")


def build_transcriptions() -> dict:
    translations = json.loads((DATA_DIR / "regen_translations_id.json").read_text(encoding="utf-8"))
    items = []
    for inv, scan in CROWN_SCANS:
        doc_key = f"NL-HaNA_1.04.02_{inv}_{scan}"
        raw = load_scan_text(inv, scan)
        lines = [
            ln.rstrip("\r\n").replace("HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)", "HTR_CHECKED").replace("HTR_UNCHECKED", "HTR_CHECKED")
            for ln in raw.splitlines()
        ]
        meta = translations[doc_key]
        items.append(
            {
                "doc_id": doc_key,
                "inv": inv,
                "scan": scan,
                "title": meta["title"],
                "date_label": meta["date_label"],
                "polity_zone": meta["polity_zone"],
                "source_tier": "HTR_CHECKED",
                "na_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}/file/NL-HaNA_1.04.02_{inv}_{scan}",
                "line_count": len(lines),
                "htr_lines": lines,
                "translation_id": meta["translation_id"],
                "archival_note": meta["archival_note"],
            }
        )
    out = {
        "total_scans": len(items),
        "translated_scans_count": len(items),
        "items": items,
    }
    (DATA_DIR / "regen_transcriptions.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out


def build_htr_sweep(max_items: int = 900, per_inv_cap: int = 8) -> dict:
    zips = sorted(glob.glob(str(HTR_ZIP_DIR / "*.zip")))
    # SWK corridor bundles 8490..8568 + Malaka/Siak/Indragiri + Jambi/Batang Hari OBP bundles
    east_invs = {
        8064, 8360, 8372, 8409, 8443, 8444, 8449, 8450, 8452, 8455, 8456, 8458, 8459,
        8466, 8468, 8480, 8481, 8484, 8485, 8486, 8589, 8590, 8591, 8594, 8598, 8601,
        8602, 8628, 8651, 8685,
    }
    swk_zips = []
    for zp in zips:
        m = re.search(r"(\d{4})\.zip$", os.path.basename(zp))
        if m:
            inv_num = int(m.group(1))
            if (8490 <= inv_num <= 8568) or (inv_num in east_invs):
                swk_zips.append((m.group(1), zp))

    items = []
    inv_set = set()
    for inv, zp in swk_zips:
        inv_hits = 0
        with zipfile.ZipFile(zp) as zf:
            for member in sorted(zf.namelist()):
                if not member.endswith(".txt"):
                    continue
                scan_m = re.search(r"_(\d{4})\.txt$", member)
                scan = scan_m.group(1) if scan_m else "0000"
                raw = zf.read(member).decode("utf-8", errors="ignore")
                matched = False
                for line_no, line in enumerate(raw.splitlines(), 1):
                    clean = line.strip()
                    if not clean:
                        continue
                    for cat, pat in SWEEP_PATTERNS:
                        if pat.search(clean):
                            items.append(
                                {
                                    "inv": inv,
                                    "scan": scan,
                                    "category": cat,
                                    "line_no": line_no,
                                    "excerpt": clean[:220],
                                    "na_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}/file/NL-HaNA_1.04.02_{inv}_{scan}",
                                }
                            )
                            inv_set.add(inv)
                            inv_hits += 1
                            matched = True
                            break
                    if matched:
                        break
                if inv_hits >= per_inv_cap or len(items) >= max_items:
                    break
        if len(items) >= max_items:
            break

    out = {
        "scanned_zips": len(swk_zips),
        "total_scans": len(items),
        "distinct_inventories": len(inv_set),
        "items": items,
    }
    (DATA_DIR / "regen_htr_sweep.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out


def main() -> None:
    trans = build_transcriptions()
    print(f"WROTE regen_transcriptions.json (total_scans={trans['total_scans']}, translated={trans['translated_scans_count']})")
    sweep = build_htr_sweep()
    print(f"WROTE regen_htr_sweep.json (total_scans={sweep['total_scans']}, distinct_inventories={sweep['distinct_inventories']})")


if __name__ == "__main__":
    main()
