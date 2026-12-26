#!/usr/bin/env python3
"""Pemindai paralel korpus HTR VOC (2.012 zip), korpus cetak (GM/CD/DR), dan Dataverse
untuk etnografi sebaran suku Minangkabau & 8 simpul Darek/penyangga tipis.

Menghasilkan `data/research/etnografi_swk/soekoe_darek_htr_index.json`.
"""
import glob
import json
import multiprocessing
import os
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTR_ZIP_GLOB = str(ROOT / "docs/HTR results VOC TXT/*.zip")
OUT_JSON = ROOT / "data/research/etnografi_swk/soekoe_darek_htr_index.json"

SWK_RE = re.compile(
    r"padang|priaman|priamang|tikoe|ticou|agam|batipoe|pagger|menangkab|minangkab|"
    r"sillida|salido|indrapoer|painan|baros|westcust|westkust|soengai\s*pagoe|"
    r"lim[ao]\s*ca[ou]m|limokouwen|cottas|panghoel|datou",
    re.I,
)

CLAN_PATS = [
    ("soekoe_generic", r"\b(?:soec?koe|souc?co|soekoe|soeko|sonccos)s?\b"),
    ("sikumbang", r"\bsi[ck][ou]mbang\b"),
    ("tanjuang_suku", r"\b(?:soekoe|soucco|dato|datou|panghoeloe|panglou)\s+(?:di\s*)?(?:tanjo[eu]ng|tandjong)\b|\bditanjong\b"),
    ("jambak", r"\b(?:jambak|djambak|dijomba|diomba)\b"),
    ("panyalai", r"\b(?:pan[ij]al[ae]i|paniale|penjalai|panyalai|sanjule)\b"),
    ("magek", r"\b(?:maget|magek|maged)\b"),
    ("piliang", r"\b(?:piliang|pilijang|pelijang|peliang)\b"),
    ("caniago", r"\b(?:chaniago|caniago|tjaniago|tsjaniago|tjenago)\b"),
    ("bodi_suku", r"\b(?:soekoe|soucco|laras)\s+(?:van\s+)?(?:bodij|bodie|bodi)\b|\bbodij\s+chaniago\b"),
    ("guci", r"\b(?:goetji|goetsji|goetie|goutji|guci)\b"),
    ("kampai", r"\b(?:campaij|kampaij|kampai|campai|campey)\b"),
    ("panai", r"\b(?:soekoe|soucco|stam)\s+(?:van\s+)?(?:panaij|pannij|panny|panai)\b|\bpanny\b"),
    ("bendang", r"\b(?:soekoe|soucco|stam)\s+(?:van\s+)?(?:bendang|bandang)\b"),
    ("malayu_soekoe", r"\b(?:soec?koe|souc?co|stam)\s+(?:van\s+)?(?:malaij[oe]|maleyo)\b"),
    ("ampat_soekoe", r"\b(?:ampat|vier|4)\s*(?:soec?koe|souc?co|suku)s?\b|\b(?:soec?koe|souc?co)\s*(?:jang|yang)\s*ampat\b"),
    ("tiga_laras", r"\b(?:tiga|drie|3)\s*(?:laras|larras|lares)\b|\btigalares\b"),
]

DAREK_PATS = [
    ("danau_maninjau", r"\b(?:manindjou|maninjau|manindjau|dannou|danao|danouw)\b|\b(?:de|van|tot|tegen|uijt)\s+danau\b"),
    ("padang_ganting", r"\b(?:padang[\s-]*gant[ij]ng|padangganting)\b"),
    ("kerinci", r"\b(?:corintj[ij]|korintj[ij]|crintj[ij]|krintj[ij]|kerinci|corinch[ij])\b"),
    ("limo_kaum", r"\b(?:lim[ao]\s*ca[ou]m|limacoum|limakoum|limo\s*kaum|5\s*ca[ou]m|limo\s*kouwen|limokouwen|limacaon)\b"),
    ("v_koto", r"\b(?:vijf|5|v)\s*cott?as?\b|\blima\s*cott?a\b"),
    ("sungai_tarab", r"\b(?:soeng[aeij]+\s*tar[ao]b|soeng[aeij]+\s*tarap|sungai\s*tarab|song[aeij]+\s*tara[bp]|songj\s*trap)\b"),
    ("xiii_koto", r"\b(?:dertien|13|xiii)\s*cott?as?\b|\btigablas\s*cott?a\b"),
    ("saning_bakar", r"\b(?:san[ij]ng\s*bac?kar|sanieng\s*bac?kar|saningbakar)\b"),
    ("sulit_air", r"\b(?:soel[ij]t\s*a[ij]er|sulit\s*air|soelitaijer)\b"),
    ("suruaso", r"\b(?:soeroe?as[ao]|soroas[ao]|saruaso|suruaso|soeroasso|sourouassa)\b"),
    ("sumanik", r"\b(?:soeman[ij]c?k|soman[ij]c?k|sumanik|soemanij)\b"),
    ("machoedoem", r"\b(?:machoedoe?m|makoedoem|machdoem|macoed[oe]m)\b"),
    ("pariangan", r"\b(?:pariangan|priangan|priangang|parieangan)\b"),
]

ALL_PATS = CLAN_PATS + DAREK_PATS
MASTER_RE = re.compile("|".join(f"(?P<{k}>{p})" for k, p in ALL_PATS), re.I)

QUICK_SWK_BYTES = (
    b"padang", b"priam", b"tikoe", b"ticou", b"agam", b"batip",
    b"pagger", b"menangk", b"minangk", b"sillid", b"salido",
    b"indrap", b"painan", b"baros", b"westc", b"cott", b"limo",
    b"corint", b"soeroe", b"pangh", b"datou",
)
QUICK_TARGET_BYTES = (
    b"soek", b"souc", b"sonc", b"suku", b"sikumb", b"sicomb",
    b"tanj", b"jamb", b"diomb", b"panial", b"panjal", b"panyal",
    b"sanjul", b"maget", b"magek", b"piliang", b"pilijang",
    b"chaniag", b"caniag", b"tjaniag", b"tjenag", b"bodi",
    b"goetj", b"goutj", b"guci", b"campa", b"kampa", b"campey",
    b"pann", b"bendang", b"bandang", b"malai", b"maley",
    b"laras", b"larras", b"lares", b"manind", b"maninj",
    b"danau", b"dannou", b"danao", b"danouw", b"gant",
    b"corint", b"korint", b"crint", b"krint", b"kerinc",
    b"tarab", b"tarap", b"trap", b"saning", b"soelit", b"sulit",
    b"soeroe", b"soro", b"saruas", b"suruas", b"sourou",
    b"soeman", b"soman", b"suman", b"mach", b"maco", b"mako",
    b"pariang", b"priang",
)


def _extract_snippet(txt: str, start: int, end: int) -> str:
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
                        seen_cats[cat] = _extract_snippet(txt, m.start(), m.end())
                if seen_cats:
                    scan = os.path.splitext(os.path.basename(name))[0].split("_")[-1]
                    hits.append((inv, scan, name, seen_cats))
    except Exception:
        pass
    return hits


def _scan_printed_and_dataverse():
    import subprocess

    printed_files = sorted(
        glob.glob(str(ROOT / "docs/GM/GeneraleMissiven_*.md"))
        + glob.glob(str(ROOT / "docs/GM/GLOBALISE/GM_*.txt"))
        + glob.glob(str(ROOT / "docs/CD/*.md"))
        + glob.glob(str(ROOT / "docs/DR/*.md"))
        + glob.glob(str(ROOT / "outputs/painan-letter-pilot-v1/20261118T200034WIB/acquired_sources/dataversenl/transcriptions_selected/*.txt"))
    )
    results = defaultdict(list)
    if not printed_files:
        return results

    file_lines = {}
    for cat, pat in ALL_PATS:
        cmd = ["rg", "-n", "-i", "--with-filename", "--no-heading", pat] + printed_files
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        for out_line in proc.stdout.splitlines():
            parts = out_line.split(":", 2)
            if len(parts) < 3:
                continue
            fp, lno_str, ln_txt = parts
            if not lno_str.isdigit():
                continue
            idx = int(lno_str) - 1
            if fp not in file_lines:
                file_lines[fp] = Path(fp).read_text(encoding="utf-8", errors="ignore").splitlines()
            lines = file_lines[fp]
            win = "\n".join(lines[max(0, idx - 3) : min(len(lines), idx + 4)])
            if not SWK_RE.search(win):
                continue
            results[cat].append({
                "file": os.path.relpath(fp, ROOT),
                "line": idx + 1,
                "match": cat,
                "snippet": ln_txt.strip()[:280],
            })
            if len(results[cat]) >= 25:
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
            if done % 250 == 0 or done == len(zips):
                print(f"Progress: {done}/{len(zips)} zips", flush=True)
            for inv, scan, member, cats in file_hits:
                for cat, snip in cats.items():
                    cat_pages[cat] += 1
                    cat_invs[cat].add(inv)
                    if len(cat_samples[cat]) < 20:
                        cat_samples[cat].append({
                            "inv": inv,
                            "scan": scan,
                            "member": member,
                            "snippet": snip,
                        })

    for cat in cat_samples:
        cat_samples[cat].sort(key=lambda x: (x["inv"], x["scan"]))

    printed = _scan_printed_and_dataverse()

    out = {
        "total_htr_zips": len(zips),
        "clans": {
            k: {
                "htr_pages": cat_pages[k],
                "htr_inventories": sorted(cat_invs[k]),
                "htr_samples": cat_samples[k],
                "printed_samples": printed.get(k, []),
            }
            for k, _ in CLAN_PATS
        },
        "darek_and_buffer": {
            k: {
                "htr_pages": cat_pages[k],
                "htr_inventories": sorted(cat_invs[k]),
                "htr_samples": cat_samples[k],
                "printed_samples": printed.get(k, []),
            }
            for k, _ in DAREK_PATS
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Scanned {len(zips)} HTR zips -> {OUT_JSON.relative_to(ROOT)}")
    print("\n=== CLANS ===")
    for k, _ in CLAN_PATS:
        print(f"  {k:16s}: {cat_pages[k]:4d} HTR pages / {len(cat_invs[k]):3d} invs | printed={len(printed.get(k, []))}")
    print("\n=== DAREK & BUFFER ===")
    for k, _ in DAREK_PATS:
        print(f"  {k:16s}: {cat_pages[k]:4d} HTR pages / {len(cat_invs[k]):3d} invs | printed={len(printed.get(k, []))}")


if __name__ == "__main__":
    main()
