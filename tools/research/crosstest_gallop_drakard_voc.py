#!/usr/bin/env python3
"""Empirical Cross-Test of Annabel Teh Gallop (2015) & Jane Drakard (1999, A Kingdom of Words)
against VOC Printed Corpora (DR, GM, CD), 198 Curated Malay/VOC Letters (surat_data.json),
and Full Sumatra VOC HTR Inventories (Padang, Jambi, Palembang, Malaka-Siak-Indragiri).

Tests:
  1. Decadal emergence curve of Pagaruyung & Minangkabau diplomacy (1620s-1790s):
     - 1630s-1640s East-Coast claims (Jambi, Indragiri) vs West Coast
     - 1660s-1680s crisis & intrigue (1674 succession split, 1680 Jujuhan, 1684 Dias, 1685-88 EIC/VOC)
     - 1700s-1760s diplomatic explosion (letters, bevelbrieven, cap/zegel)
  2. Direct Gallop (2015) & Drakard (1999) sigillographic/textual signature hunt across
     all Sumatra VOC HTR ZIPs (Padang + Jambi + Palembang + Malaka/Siak = 383 ZIPs, 157,149 pages!)
     + DR + GM + CD:
       - Sultan Abdul Jalil (checking pre/post 1694 Jambi/Siak/Pagaruyung!)
       - Brandende bergen / kaki Gunung Berapi (Gallop Fig. 4-5 boundary formula)
       - Cap / Tjap / Zegel / Bevelbrief in Minangkabau context
       - Maharaja Diraja / Iskandar Zulkarnain / Khalifat Allah
       - Putri Jamilan / Poetri Smelan
       - Anak Sungai (Raja Makota / Sultan Gulemat), Batu Bahara, Kerinci, Rembau, Naning
"""
from __future__ import annotations

import glob
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SURAT_PATH = ROOT / "tools/surat_swk/out/surat_data.json"
SCAN_2012_PATH = ROOT / "data/research/scan_htr_eastern_darek_2012zips.json"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/crosstest_gallop_drakard_voc.json"

MINANG_CTX = re.compile(r"manin[gk]cab|manicab|minangkab|pag+er[oeiu]+j|pagaruy|soeroe?as|suruas|sigoent|sigunt|sumpur|sompoe|boeo|patapahan|indragir|andragir", re.I)

GALLOP_PATTERNS: dict[str, re.Pattern[str]] = {
    "ABDUL_JALIL": re.compile(r"\babd[ou]l\s*d?jal[ie]l\b|\babd[ou]el\s*d?jal[ie]l\b", re.I),
    "BRANDENDE_BERGEN": re.compile(r"\bbrandende\s+berg(?:en)?\b|\bgoenong\s+b[ea]rapi\b|\bgunung\s+berapi\b", re.I),
    "CAP_ZEGEL_BEVELBRIEF": re.compile(r"\b(?:tjap|tsjap|t?cap|zegel|segel|bevelbrief|geloofsbrief|volmagt)\b", re.I),
    "MAHARAJA_DIRAJA": re.compile(r"\bmaharadja\s*di\s*radja\b|\bs[ei]ri\s+maharadja\b", re.I),
    "ISKANDAR_ZULKARNAIN": re.compile(r"\b[ij]?skand[ae]r\s+z?o?u?l[ck]arn\w*\b|\balexander\s+de\s+groote\b", re.I),
    "KHALIFAT_ALLAH": re.compile(r"\b[ck]hal[iy]f+at\w*\b|\bcaliphat\w*\b|\bzill\s*allah\b|\bschaduw\s+gods\b", re.I),
    "PUTRI_JAMILAN": re.compile(r"\bp[ou]etr[iy]\s*(?:d?jamil|smel|s?jamil)\w*\b", re.I),
    "ANAK_SUNGAI_GULEMAT_MAKOTA": re.compile(r"\banak\s*s[ou]ng[ae]i\b|\bg[ou]lemat\b|\bguill?iamot\b|\bradja\s*mako?ta\b", re.I),
    "BATU_BAHARA": re.compile(r"\bbat[ou]e?\s*baha?ra\b", re.I),
    "MANGUNJAYA_PRINGGABAYA": re.compile(r"\bmang[ou]n\s*d?jaja\b|\bpringa?\s*ba[ijy]a\b", re.I),
    "RAJA_KECIL": re.compile(r"\bradja\s*k[ei]t[sj]i?el\b|\bradja\s*kecil\b", re.I),
    "REMBAU_NANING": re.compile(r"\br[eo]mb[ou]w\b|\brembau\b|\bnaning\b|\bser[iy]\s*menant\w*\b", re.I),
    "KERINCI_CORINTJE": re.compile(r"\b[ck]orint[sj]?\w*\b|\bkerint?j?i\b", re.I),
}

YEAR_RE = re.compile(r"\b(16[2-9]\d|17\d{2})\b")


GM_VOL_YEARS = {
    "GM_1.txt": 1625, "GM_2.txt": 1647, "GM_3.txt": 1665, "GM_4.txt": 1680,
    "GM_5.txt": 1692, "GM_6.txt": 1705, "GM_7.txt": 1719, "GM_8.txt": 1727,
    "GM_9.txt": 1734, "GM_10.txt": 1740, "GM_11.txt": 1746, "GM_12.txt": 1753,
    "GM_13.txt": 1758, "GM_14.txt": 1764,
}


def scan_printed_decades() -> dict[str, Any]:
    """Compute decadal trajectory of Pagaruyung/Minangkabau mentions in DR, GM, CD + East vs West context."""
    corpora = [
        ("DR", sorted(glob.glob(str(ROOT / "docs/DR/*.md")))),
        ("GM", sorted(glob.glob(str(ROOT / "docs/GM/GLOBALISE/GM_*.txt")))),
        ("CD", sorted(glob.glob(str(ROOT / "docs/CD*.md")))),
    ]
    pag_re = re.compile(r"\bpag+er[oeiu]+j\w*|\bpagar[ou]y\w*|\bmanin[gk]cab\w*|\bmanicab\w*|\bminangkab\w*", re.I)
    west_re = re.compile(r"\bpadang|priaman|pariaman|salido|sillida|painan|pijnang|indrapoera|indrapura|baros|tikoe|tiku|batang\s*kapas|bencoolen", re.I)
    east_re = re.compile(r"\bjamb[iy]|palembang|indragir|andragir|siak|siaca|patapahan|kampar|malak+a|malacc|johor|bengkalis|remb[ou]w|naning|batang\s*hari|lim[ou]n", re.I)

    by_decade: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "east_ctx": 0, "west_ctx": 0, "both_ctx": 0, "cap_zegel": 0})
    gallop_printed: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for cname, files in corpora:
        for fp in files:
            fname = Path(fp).name
            fn_years = [int(y) for y in YEAR_RE.findall(fname)]
            cur_year = fn_years[0] if fn_years else GM_VOL_YEARS.get(fname)
            lines = Path(fp).read_text(encoding="utf-8", errors="ignore").splitlines()
            for idx, ln in enumerate(lines, 1):
                ym = YEAR_RE.findall(ln)
                if ym:
                    cand = int(ym[0])
                    if 1615 <= cand <= 1799:
                        cur_year = cand
                if pag_re.search(ln):
                    dec = f"{(cur_year // 10) * 10}s" if cur_year else "UNDATED"
                    by_decade[dec]["total"] += 1
                    ctx_win = " ".join(lines[max(0, idx - 3):min(len(lines), idx + 2)])
                    w_m = bool(west_re.search(ctx_win))
                    e_m = bool(east_re.search(ctx_win))
                    if e_m and w_m:
                        by_decade[dec]["both_ctx"] += 1
                    elif e_m:
                        by_decade[dec]["east_ctx"] += 1
                    elif w_m:
                        by_decade[dec]["west_ctx"] += 1
                    if GALLOP_PATTERNS["CAP_ZEGEL_BEVELBRIEF"].search(ctx_win):
                        by_decade[dec]["cap_zegel"] += 1

                for gk, grx in GALLOP_PATTERNS.items():
                    if gk == "CAP_ZEGEL_BEVELBRIEF":
                        continue
                    if grx.search(ln):
                        ctx_win = " ".join(lines[max(0, idx - 3):min(len(lines), idx + 2)])
                        if MINANG_CTX.search(ctx_win) or east_re.search(ctx_win) or west_re.search(ctx_win):
                            if len(gallop_printed[gk]) < 15:
                                gallop_printed[gk].append({
                                    "corpus": cname,
                                    "file": fname,
                                    "line": idx,
                                    "year_est": cur_year,
                                    "excerpt": re.sub(r"\s+", " ", ln).strip()[:200],
                                })

    return {
        "decades": dict(sorted(by_decade.items())),
        "gallop_printed_hits": {k: {"count_capped15": len(v), "samples": v[:6]} for k, v in gallop_printed.items()},
    }


def scan_surat_corpus() -> dict[str, Any]:
    d = json.loads(SURAT_PATH.read_text(encoding="utf-8"))
    by_dec = defaultdict(lambda: {"total": 0, "PASISIA": 0, "DAREK": 0, "RANTAU": 0, "pagaruyung_sender": 0})
    for l in d.get("letters", []):
        yr = l.get("year")
        dec = f"{(int(yr) // 10) * 10}s" if yr else "UNDATED"
        z = l.get("zone") or "OTHER"
        by_dec[dec]["total"] += 1
        if z in ("PASISIA", "DAREK", "RANTAU"):
            by_dec[dec][z] += 1
        if l.get("sender_place_id") == "PL-PAGARUYUNG" or "pagaruy" in (l.get("sender_label") or "").lower() or "pagger" in (l.get("sender_label") or "").lower():
            by_dec[dec]["pagaruyung_sender"] += 1
    return {
        "total_letters": len(d.get("letters", [])),
        "by_decade": dict(sorted(by_dec.items())),
    }


def _scan_one_zip(zp_str: str) -> dict[str, Any] | None:
    import sys
    if str(ROOT / "tools/research") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools/research"))
    import scan_htr_eastern_darek as sc

    zp = Path(zp_str)
    inv = zp.stem
    with zipfile.ZipFile(zp) as zf:
        txts = [n for n in zf.namelist() if n.endswith(".txt")]
        if not txts:
            return None
        # Sample up to 16 spread pages to classify residency reliably
        step = max(1, len(txts) // 16)
        sample_blob = "\n".join(
            zf.read(txts[i]).decode("utf-8", errors="ignore")[:1800]
            for i in range(0, len(txts), step)[:16]
        )
        text_counts = Counter({k: len(rx.findall(sample_blob)) for k, rx in sc.RESIDENCY_PATTERNS.items()})
        other_cnt = len(sc.OTHER_VOC_RESIDENCY_RE.findall(sample_blob))
        tot_sum = sum(text_counts.values())
        if tot_sum < 4 or other_cnt > tot_sum * 2:
            return None
        res = text_counts.most_common(1)[0][0]

        counts: dict[str, int] = defaultdict(int)
        samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for nm in txts:
            txt = zf.read(nm).decode("utf-8", errors="ignore")
            if not MINANG_CTX.search(txt):
                continue
            for gk, grx in GALLOP_PATTERNS.items():
                m = grx.search(txt)
                if m:
                    counts[gk] += 1
                    if len(samples[gk]) < 2:
                        s0 = max(0, m.start() - 100)
                        s1 = min(len(txt), m.end() + 140)
                        yrs = YEAR_RE.findall(txt[:400])
                        samples[gk].append({
                            "residency": res,
                            "inv": inv,
                            "scan": Path(nm).stem,
                            "year_hint": yrs[0] if yrs else None,
                            "excerpt": re.sub(r"\s+", " ", txt[s0:s1]).strip()[:220],
                        })
        return {"res": res, "pages": len(txts), "counts": dict(counts), "samples": dict(samples)}


def scan_sumatra_htr_zips() -> dict[str, Any]:
    """Scan all Sumatra-orbit VOC HTR ZIPs (Padang, Jambi, Palembang, Malaka/Siak)
    in parallel for Gallop (2015) & Drakard (1999) sigillographic signatures."""
    from concurrent.futures import ProcessPoolExecutor

    all_zips = sorted(glob.glob(str(HTR_ZIP_DIR / "*.zip")))
    counts_by_res: dict[str, Counter[str]] = defaultdict(Counter)
    samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    zips_matched = 0
    pages_scanned = 0

    with ProcessPoolExecutor(max_workers=8) as ex:
        for res_obj in ex.map(_scan_one_zip, all_zips):
            if not res_obj:
                continue
            zips_matched += 1
            pages_scanned += res_obj["pages"]
            res = res_obj["res"]
            for gk, cnt in res_obj["counts"].items():
                counts_by_res[gk][res] += cnt
            for gk, slist in res_obj["samples"].items():
                for s in slist:
                    if len(samples[gk]) < 12:
                        samples[gk].append(s)

    return {
        "sumatra_zips_scanned": zips_matched,
        "sumatra_pages_scanned": pages_scanned,
        "counts_by_signature_and_residency": {k: dict(v) for k, v in counts_by_res.items()},
        "samples": dict(samples),
    }


def main() -> None:
    printed = scan_printed_decades()
    surat = scan_surat_corpus()
    htr = scan_sumatra_htr_zips()

    out = {
        "schema": "crosstest_gallop2015_drakard1999_voc_v1",
        "printed_decades_and_signatures": printed,
        "surat_corpus_decades": surat,
        "sumatra_htr_gallop_signatures": htr,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== PRINTED (DR+GM+CD) DECADAL CURVE (Minangkabau/Pagaruyung) ===")
    for dec, row in printed["decades"].items():
        if dec != "UNDATED":
            print(f"  {dec}: total={row['total']:4d} | west={row['west_ctx']:3d} | east={row['east_ctx']:3d} | both={row['both_ctx']:3d} | cap/zegel={row['cap_zegel']:3d}")

    print("\n=== SURAT CORPUS (198 letters) BY DECADE ===")
    for dec, row in surat["by_decade"].items():
        print(f"  {dec}: total={row['total']:3d} | PASISIA={row['PASISIA']:2d} | DAREK={row['DAREK']:2d} | RANTAU={row['RANTAU']:2d} | Pagaruyung={row['pagaruyung_sender']:2d}")

    print(f"\n=== SUMATRA HTR ({htr['sumatra_zips_scanned']} ZIPs, {htr['sumatra_pages_scanned']} pages) GALLOP/DRAKARD SIGNATURES ===")
    for sig, res_map in sorted(htr["counts_by_signature_and_residency"].items(), key=lambda x: -sum(x[1].values())):
        tot = sum(res_map.values())
        print(f"  {sig:28s}: total={tot:4d} | {res_map}")


if __name__ == "__main__":
    main()
