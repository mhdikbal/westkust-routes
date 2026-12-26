#!/usr/bin/env python3
"""Pemindai paralel korpus HTR VOC (2.012 zip) dan korpus cetak (GM/CD/DR)
untuk 8 simpul Pasisia & Rantau tertipis di Graf v2.

Menghasilkan `data/research/etnografi_swk/pasisia_rantau_htr_index.json`.
"""
import glob
import json
import multiprocessing
import os
import re
import subprocess
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTR_ZIP_GLOB = str(ROOT / "docs/HTR results VOC TXT/*.zip")
OUT_JSON = ROOT / "data/research/etnografi_swk/pasisia_rantau_htr_index.json"

SWK_RE = re.compile(
    r"padang|priaman|priamang|tikoe|ticou|agam|batipoe|pagger|menangkab|minangkab|"
    r"sillida|salido|indrapoer|painan|baros|westcust|westkust|panghoel|datou|radja",
    re.I,
)

TARGET_PATS = [
    ("kroonenburg", r"\b(?:kroonenb[eu]rg|cronenb[eu]rg|kroonenburgh|croonenb[eu]rg)\b"),
    ("bungo_pasang", r"\b(?:bonga\s*passan|boeng[ao]\s*passan|bungo\s*pasang|boenga\s*passan|bongo\s*pasang)\b"),
    ("kambang", r"\b(?:cambang|kambang|combang)\b"),
    ("lubuk_alung", r"\b(?:lo[eu]bo[eu]k?\s*al[oe]ng|lobo\s*along|louboualong|loeb[oe]k\s*aloeng)\b"),
    ("siak_kuantan", r"\b(?:s[ij]ac?k|siak)\b|\b(?:quantan|kuantan|cowantan)\b"),
    ("pasaman", r"\b(?:passaman|pasaman|kinal[ij]|kinali)\b"),
    ("singkil", r"\b(?:chincol|singkel|sinckel|sinkel|singkil|cinkel)\b"),
    ("air_bangis", r"\b(?:aijer\s*bang[ij]s|ayer\s*bangis|air\s*bangis|aijrbangis)\b"),
]

MASTER_RE = re.compile("|".join(f"(?P<{k}>{p})" for k, p in TARGET_PATS), re.I)

QUICK_SWK_BYTES = (
    b"padang", b"priam", b"tikoe", b"ticou", b"agam", b"batip",
    b"pagger", b"menangk", b"minangk", b"sillid", b"salido",
    b"indrap", b"painan", b"baros", b"westc", b"pangh", b"datou", b"radja",
)
QUICK_TARGET_BYTES = (
    b"kroonen", b"cronen", b"croonen", b"bonga", b"boeng", b"bungo",
    b"cambang", b"kambang", b"combang", b"along", b"alung",
    b"siak", b"siac", b"sjak", b"quantan", b"kuantan", b"cowantan",
    b"pasaman", b"passaman", b"kinal", b"chincol", b"singk", b"sinck", b"sink", b"cink",
    b"bangis",
)


def _extract_snippet(txt: str, start: int) -> str:
    lines = txt.splitlines()
    pos = 0
    hit_line = 0
    for idx, ln in enumerate(lines):
        if pos <= start < pos + len(ln) + 1:
            hit_line = idx
            break
        pos += len(ln) + 1
    lo = max(0, hit_line - 1)
    hi = min(len(lines), hit_line + 2)
    return " | ".join(l.strip() for l in lines[lo:hi] if l.strip())[:320]


def _scan_zip(zp: str):
    inv = os.path.basename(zp).split(".")[0]
    hits = []
    try:
        with zipfile.ZipFile(zp) as zf:
            for name in sorted(zf.namelist()):
                if not name.endswith(".txt"):
                    continue
                raw = zf.read(name)
                low = raw.lower()
                if not any(tok in low for tok in QUICK_SWK_BYTES):
                    continue
                if not any(tok in low for tok in QUICK_TARGET_BYTES):
                    continue
                txt = raw.decode("utf-8", "ignore")
                if not SWK_RE.search(txt):
                    continue
                seen_cats = {}
                for m in MASTER_RE.finditer(txt):
                    cat = m.lastgroup
                    if cat not in seen_cats:
                        seen_cats[cat] = _extract_snippet(txt, m.start())
                if seen_cats:
                    scan = os.path.splitext(os.path.basename(name))[0].split("_")[-1]
                    hits.append((inv, scan, name, seen_cats))
    except Exception:
        pass
    return hits


def _scan_printed():
    printed_files = sorted(
        glob.glob(str(ROOT / "docs/GM/GeneraleMissiven_*.md"))
        + glob.glob(str(ROOT / "docs/GM/GLOBALISE/GM_*.txt"))
        + glob.glob(str(ROOT / "docs/CD/*.md"))
        + glob.glob(str(ROOT / "docs/DR/*.md"))
    )
    results = defaultdict(list)
    if not printed_files:
        return results
    file_lines = {}
    for cat, pat in TARGET_PATS:
        cmd = ["rg", "-n", "-i", "--with-filename", "--no-heading", pat] + printed_files
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        for out_line in proc.stdout.splitlines():
            parts = out_line.split(":", 2)
            if len(parts) < 3 or not parts[1].isdigit():
                continue
            fp, idx, ln_txt = parts[0], int(parts[1]) - 1, parts[2]
            if fp not in file_lines:
                file_lines[fp] = Path(fp).read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = file_lines[fp]
            win = "\n".join(lines[max(0, idx - 3) : min(len(lines), idx + 4)])
            if not SWK_RE.search(win):
                continue
            results[cat].append({
                "file": os.path.relpath(fp, ROOT),
                "line": idx + 1,
                "snippet": ln_txt.strip()[:280],
            })
            if len(results[cat]) >= 20:
                break
    return results


def main():
    zips = sorted(glob.glob(HTR_ZIP_GLOB))
    ctx = multiprocessing.get_context("fork")
    cat_pages = Counter()
    cat_invs = defaultdict(set)
    cat_samples = defaultdict(list)

    with ctx.Pool(processes=min(8, os.cpu_count() or 4)) as pool:
        done = 0
        for file_hits in pool.imap_unordered(_scan_zip, zips, chunksize=24):
            done += 1
            if done % 500 == 0 or done == len(zips):
                print(f"Progress: {done}/{len(zips)} zips", flush=True)
            for inv, scan, member, cats in file_hits:
                for cat, snip in cats.items():
                    cat_pages[cat] += 1
                    cat_invs[cat].add(inv)
                    if len(cat_samples[cat]) < 20:
                        cat_samples[cat].append({"inv": inv, "scan": scan, "snippet": snip})

    for cat in cat_samples:
        cat_samples[cat].sort(key=lambda x: (x["inv"], x["scan"]))

    printed = _scan_printed()
    out = {
        "total_htr_zips": len(zips),
        "targets": {
            k: {
                "htr_pages": cat_pages[k],
                "htr_inventories": sorted(cat_invs[k]),
                "htr_samples": cat_samples[k],
                "printed_samples": printed.get(k, []),
            }
            for k, _ in TARGET_PATS
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, _ in TARGET_PATS:
        print(f"  {k:15s}: {cat_pages[k]:4d} HTR pages / {len(cat_invs[k]):3d} invs | printed={len(printed.get(k, []))}")


if __name__ == "__main__":
    main()
