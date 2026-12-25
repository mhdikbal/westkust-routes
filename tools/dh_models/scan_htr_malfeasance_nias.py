#!/usr/bin/env python3
"""Pindaian terarah arsip HTR lokal (OBP VOC & Oost-Indische Testamenten) untuk korupsi/manipulasi kolonial & skema budak Nias.
Seluruh temuan baru dari berkas ZIP HTR diberi label ketat epistemic_tier = HTR_UNCHECKED.
"""
from __future__ import annotations

import json
import re
import time
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOC_HTR_DIR = ROOT / "docs/HTR results VOC TXT"
TEST_HTR_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
OUT_PATH = ROOT / "data/research/htr_malfeasance_nias_scan.json"

WESTKUST_ANCHOR = re.compile(
    r"\b(padang|sillida|zilida|salida|priaman|baros|barus|indrapoera|indrapoura|ayerhadja|ayer\s*hadji|poulou\s*chinco|cingku|nias|niassers)\b",
    re.I,
)

PATTERNS = {
    "morshandel_private_trade": re.compile(
        r"\b(morshandel|particuliere\s*handel|sluykhandel|sluikhandel|smokkel)\b", re.I
    ),
    "extortion_embezzlement": re.compile(
        r"\b(knevelarij|knevelaryen|concussie|extorsi[eë]n|knoeijerij|knoeierij|afpersing|malversatie|bedrog)\b", re.I
    ),
    "fiscaal_audit_officials": re.compile(
        r"\b(independent\s*fiscaal|witmont|peperman|hofman|boudens|beernink|ducam|boxel|coenraets|mettenius)\b", re.I
    ),
    "nias_slave_scheme": re.compile(
        r"\b(nias|niassers|joannes\s*sas)\b.{0,90}\b(slaaf|slaven|slavin|slavenhandel|contract|rijksdaalders|rsd)\b"
        r"|\b(slaaf|slaven|slavin|slavenhandel)\b.{0,90}\b(nias|niassers)\b",
        re.I | re.S,
    ),
}


def _scan_zip_dir(base_dir: Path, label: str, max_hits_per_cat: int = 25) -> dict:
    hits: dict[str, list[dict]] = {k: [] for k in PATTERNS}
    counts: Counter = Counter()
    zips = sorted(base_dir.glob("*.zip")) if base_dir.is_dir() else []
    scanned_files = 0
    westkust_files = 0

    for zp in zips:
        try:
            with zipfile.ZipFile(zp) as zf:
                for info in zf.infolist():
                    if info.is_dir() or not info.filename.lower().endswith(".txt"):
                        continue
                    scanned_files += 1
                    raw = zf.read(info.filename)
                    txt = raw.decode("utf-8", errors="ignore")
                    if not WESTKUST_ANCHOR.search(txt):
                        continue
                    westkust_files += 1
                    for cat, pat in PATTERNS.items():
                        m = pat.search(txt)
                        if m:
                            counts[cat] += 1
                            if len(hits[cat]) < max_hits_per_cat:
                                s = max(0, m.start() - 60)
                                e = min(len(txt), m.end() + 90)
                                snippet = " ".join(txt[s:e].split())
                                hits[cat].append({
                                    "zip_archive": zp.name,
                                    "member": info.filename,
                                    "epistemic_tier": "HTR_UNCHECKED",
                                    "snippet": snippet,
                                })
        except zipfile.BadZipFile:
            continue

    return {
        "corpus": label,
        "zip_count": len(zips),
        "scanned_txt_files": scanned_files,
        "westkust_matched_files": westkust_files,
        "category_hit_counts": dict(counts),
        "sample_hits": hits,
    }


def main() -> None:
    t0 = time.time()
    voc_res = _scan_zip_dir(VOC_HTR_DIR, "OBP_VOC_HTR")
    test_res = _scan_zip_dir(TEST_HTR_DIR, "OOST_INDISCHE_TESTAMENTEN_HTR")
    payload = {
        "schema_version": "htr_malfeasance_nias_scan_v1",
        "epistemic_warning": "Seluruh temuan dari bundel ZIP HTR berstatus HTR_UNCHECKED dan wajib diverifikasi terhadap citra pindaian asli sebelum menjadi klaim kausal.",
        "duration_sec": round(time.time() - t0, 2),
        "corpora": [voc_res, test_res],
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH} in {payload['duration_sec']}s")
    for c in payload["corpora"]:
        print(f"  {c['corpus']}: {c['zip_count']} zips, {c['scanned_txt_files']} txt, {c['westkust_matched_files']} Westkust hits, counts={c['category_hit_counts']}")


if __name__ == "__main__":
    main()
