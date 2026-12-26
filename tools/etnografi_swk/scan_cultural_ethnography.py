#!/usr/bin/env python3
"""Pemindai korpus HTR VOC (2.012 zip), korpus cetak VOC (GM/CD/DR), dan literatur lokal
untuk dimensi etnografi luas Sumatra's Westkust:
- RITUAL_MEMBANTAI_KERBAU
- MAKANAN_PANGAN_JAMUAN
- ADAT_SUMPAH_HUKUM
- BUDAYA_PERHELATAN_MATERIAL

Menghasilkan `data/research/etnografi_swk/cultural_ethnography_index.json`.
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
OUT_JSON = ROOT / "data/research/etnografi_swk/cultural_ethnography_index.json"

SWK_STRICT_RE = re.compile(
    r"padang|priaman|priamang|tikoe|ticou|agam|batipoe|pagger|menangkab|minangkab|"
    r"sillida|salido|indrapoer|painan|baros|sapoulo|sapoeloe|batang\s*capas|air\s*haji|aijer\s*hadj|"
    r"songi\s*pag|westcust|westkust|panglima",
    re.I,
)

THEME_PATS = [
    ("RITUAL_MEMBANTAI_KERBAU", r"\b(?:buffel|buffels|karbouw|carbau|kerbau|karbau)\b.{0,80}\b(?:slagten|slachten|geslagt|geslacht|dooden|feest|eeten|sumpah|bantai)\b|\b(?:slagten|slachten|geslagt|geslacht)\b.{0,50}\b(?:buffel|buffels|karbouw|kerbau)\b|\bbuffelsjagt\b"),
    ("MAKANAN_PANGAN_JAMUAN", r"\b(?:sirih|sirie|sirij|pinang|betel|maaltijd|gastmaal|spijs|spijzen|drooge\s*vis|visch|zout|sout|rijst|padij|padi|clappus|klapper|tuak|arak)\b"),
    ("ADAT_SUMPAH_HUKUM", r"\b(?:alcoran|koran|reuckwerck|benzuin|kemenyan|boete|denda|pusako|poesako|erffenis|adat|gewoonte)\b"),
    ("BUDAYA_PERHELATAN_MATERIAL", r"\b(?:bruiloft|bruyloft|feestdag|feesten|dansen|hanengevecht|kris|crissen|kleeding|kleedjes|baaijties|basta|moeris|salempoeris|bazaar|baleij|balai)\b"),
]

MASTER_RE = re.compile("|".join(f"(?P<{k}>{p})" for k, p in THEME_PATS), re.I)

QUICK_SWK_BYTES = (
    b"padang", b"priam", b"tikoe", b"ticou", b"agam", b"batip",
    b"pagger", b"menangk", b"minangk", b"sillid", b"salido",
    b"indrap", b"painan", b"baros", b"westc", b"sapoul", b"sapoel",
)
QUICK_THEME_BYTES = (
    b"buffel", b"karbouw", b"kerbau", b"slagt", b"slacht",
    b"sirih", b"sirie", b"sirij", b"pinang", b"betel", b"maaltijd", b"gastmaal",
    b"alcoran", b"reuckw", b"benzuin", b"bruiloft", b"bruyloft", b"feest",
    b"hanengev", b"bazaar", b"baleij", b"cleedj", b"kleedj",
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
                if not any(tok in low for tok in QUICK_THEME_BYTES):
                    continue
                txt = raw.decode("utf-8", "ignore")
                if not SWK_STRICT_RE.search(txt):
                    continue
                seen = {}
                for m in MASTER_RE.finditer(txt):
                    cat = m.lastgroup
                    if cat not in seen:
                        seen[cat] = _extract_snippet(txt, m.start())
                if seen:
                    scan = os.path.splitext(os.path.basename(name))[0].split("_")[-1]
                    hits.append((inv, scan, seen))
    except Exception:
        pass
    return hits


def _scan_lit_and_printed():
    lit_files = [
        str(ROOT / "docs/bsb10468472.txt"),
        str(ROOT / "docs/Padang in het laatst der XVIIIe.md"),
        str(ROOT / "docs/westenenk_nagari.md"),
        str(ROOT / "docs/travelsineastind00bick.md"),
        str(ROOT / "docs/darwis-thaib-seluk-beluk-adat-minangkabau-1965-h112-121.md"),
        str(ROOT / "docs/UndangAdatLembagaMinang.md"),
    ]
    voc_files = sorted(
        glob.glob(str(ROOT / "docs/GM/GeneraleMissiven_*.md"))
        + glob.glob(str(ROOT / "docs/CD/*.md"))
        + glob.glob(str(ROOT / "docs/DR/*.md"))
    )
    all_files = [f for f in lit_files + voc_files if Path(f).is_file()]
    results = defaultdict(list)
    file_lines = {}
    for cat, pat in THEME_PATS:
        cmd = ["rg", "-n", "-i", "--with-filename", "--no-heading", pat] + all_files
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        for out_line in proc.stdout.splitlines():
            parts = out_line.split(":", 2)
            if len(parts) < 3 or not parts[1].isdigit():
                continue
            fp, idx, ln_txt = parts[0], int(parts[1]) - 1, parts[2]
            if fp not in file_lines:
                file_lines[fp] = Path(fp).read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = file_lines[fp]
            is_local_lit = any(fp.endswith(x) for x in ("bsb10468472.txt", "XVIIIe.md", "westenenk_nagari.md", "bick.md", "121.md", "Minang.md"))
            if not is_local_lit:
                win = "\n".join(lines[max(0, idx - 5) : min(len(lines), idx + 6)])
                if not SWK_STRICT_RE.search(win):
                    continue
            results[cat].append({
                "file": os.path.relpath(fp, ROOT),
                "line": idx + 1,
                "snippet": ln_txt.strip()[:260],
            })
            if len(results[cat]) >= 30:
                break
    return results


def main():
    zips = sorted(glob.glob(HTR_ZIP_GLOB))
    ctx = multiprocessing.get_context("fork")
    cat_pages = Counter()
    cat_samples = defaultdict(list)
    with ctx.Pool(processes=min(8, os.cpu_count() or 4)) as pool:
        for file_hits in pool.imap_unordered(_scan_zip, zips, chunksize=24):
            for inv, scan, cats in file_hits:
                for cat, snip in cats.items():
                    cat_pages[cat] += 1
                    if len(cat_samples[cat]) < 20:
                        cat_samples[cat].append({"inv": inv, "scan": scan, "snippet": snip})
    for cat in cat_samples:
        cat_samples[cat].sort(key=lambda x: (x["inv"], x["scan"]))

    printed = _scan_lit_and_printed()
    out = {
        "total_htr_zips": len(zips),
        "themes": {
            k: {
                "htr_pages": cat_pages[k],
                "htr_samples": cat_samples[k],
                "printed_and_lit_samples": printed.get(k, []),
            }
            for k, _ in THEME_PATS
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, _ in THEME_PATS:
        print(f"  {k:28s}: {cat_pages[k]:4d} HTR pages | printed/lit={len(printed.get(k, []))}")


if __name__ == "__main__":
    main()
