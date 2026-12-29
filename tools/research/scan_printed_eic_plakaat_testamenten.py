#!/usr/bin/env python3
"""Paket 2 — Systematic Multi-Corpus Scanner across Untouched Local Archives:
1. VOC Printed Corpora (`KORPUS_CETAK`): Dagh-Register (`docs/DR/*.md`),
   Generale Missiven (`docs/GM/*.md` + `GLOBALISE/*.txt`), Corpus Diplomaticum (`docs/cd/*.md`).
2. VOC Statutory Decrees (`PLAKAATBOEK`): `docs/Plakaatboek/*.md`.
3. EIC Parallel Witnesses (`EIC_PARALLEL_WITNESS`): Marsden (`TheHistoryofSumatra.md`),
   British West Sumatra (`BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md`),
   Fort Marlborough Letters 1781-1798 (`.docx`), BL IOR G/35/198.
4. VOC Oost-Indische Testamenten (`HTR_TESTAMENTEN_UNCHECKED`): 51 ZIPs in
   `docs/HTR results 1.04.02 Oost-Indische Testamenten TXT/*.zip`.

Output: `data/research/paket2_printed_eic_plakaat_testamenten.json`.
"""
from __future__ import annotations

import glob
import json
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "data/research/paket2_printed_eic_plakaat_testamenten.json"

# Target patterns across East Coast, Jambi, Batang Hari, Indragiri, Kuantan, Eastern Darek
PATTERNS: dict[str, tuple[re.Pattern[str], bool]] = {
    # (regex, needs_sumatra_anchor_on_window)
    "JAMBU_LIPO": (
        re.compile(r"\b(?:dj|j)amb[ou]{1,2}e?[\s\-]{0,2}l[ie]pp?[poa]{1,2}\b|\bl[ou]e?b[ou]e?[ck]\s+tar[oa][ck]?\b|\bkal[ao]mbo\s+s[ou]e?t[oa]\b|\bbagind[ao]\s+tan\s+am[ae][sh]\b", re.I),
        False,
    ),
    "SIJUNJUNG_PADANG_SIBUSUK": (
        re.compile(r"\bsid?j[ou]e?nd?j[ou]e?ng\b|\bsidjondjong\b|\bpadang\s+sib[ou]e?ss?[ou]e?\b|\bsilokek\b", re.I),
        False,
    ),
    "SUMPUR_KUDUS_BUO": (
        re.compile(r"\bs[ou]e?mp[ou]e?r[\s\-]+[ck]o?e?d[ou]e?s\b|\bsompoe\b(?!\s*malala)|\bboeo\b|\bbuo\b", re.I),
        True,
    ),
    "SIGUNTUR_DHARMASRAYA_SITIUNG": (
        re.compile(r"\b(?:bagind[aoe]\s+rat[ouh]e|sig[ou]e?nt[ou]e?r|sigontor|batoedjing[iy]|sation|siti[ou]e?ng|pulau\s+punjung|poelau\s+pondjong)\b", re.I),
        True,
    ),
    "BATANG_HARI_TAMBESI_LIMUN": (
        re.compile(r"\bbatang[\s\-]*har[iy]e?\b|\bbattingh?\s*k?arry\b|\btambess?[iy]\b|\blim[ou]e?n\b|\bliemoen\b|\bd?joed?joehan\b|\bjujuhan\b|\bsoeng[iy][\s\-]*tab[iy]\b|\bm[ae]rang[iy]n\b", re.I),
        True,
    ),
    "JAMBI_MINANGKABAU_LINK": (
        re.compile(r"(?:jamb[iy]|djamb[iy]).{0,140}(?:man[aiou][ck]?ab|minangkab|menangkab|pagg?er|jang\s*dipertuan)|(?:man[aiou][ck]?ab|minangkab|menangkab|pagg?er).{0,140}(?:jamb[iy]|djamb[iy])", re.I),
        False,
    ),
    "KUANTAN_INDRAGIRI": (
        re.compile(r"\b[qk]o?u?ant[ae][nm]\b|\b[ai]ndrag[iy]r[iy]e?\b|\binderagir[iy]\b", re.I),
        True,
    ),
    "KAMPAR_PATAPAHAN_SIAK": (
        re.compile(r"\bpatt?apahan\b|\b[ck]ampar\b|\bsiack?\b|\bsiak\b|\blim[ao]\s+p[ou]e?l[ou]e?h?\b", re.I),
        True,
    ),
    "RAJO_TIGO_SELO_TRIPARTITE": (
        re.compile(r"\braj[ao]\s+tigo\s+selo\b|\braja\s+adat\b|\braja\s+ibadat\b|\bdrie\s+(?:vorstendommen|rijken|coningen|koningen|manong|bovenlandse\s+regenten)\b|\bthree\s+(?:kingdoms|sovereigns|princes|branches)\b|\bsuruaso.{0,80}sungai\s*tar", re.I),
        True,
    ),
    "SMUGGLING_EXILE_SUMATRA_LAW": (
        re.compile(r"(?:sumatra|west[ck]ust|padang|jamb[iy]|palembang|andragir|salido|baros).{0,140}(?:sluijk\w*|sluyk\w*|morshandel|bannissement|gebannen|verboden\s+handel|recogniti\w*)|(?:sluijk\w*|sluyk\w*|bannissement|recogniti\w*).{0,140}(?:sumatra|west[ck]ust|padang|jamb[iy]|palembang|andragir|salido|baros)", re.I),
        False,
    ),
    "SUMATRA_TESTAMENT_HIT": (
        re.compile(r"\b(?:padangh?|sillida|salido|pijnang|painan|baros|priaman|indrapoera|jamb[iy]|palembang|andragir[iy]|sumatra'?s\s+west[ck]ust|minangkab|manicabo)\b", re.I),
        False,
    ),
}

SUMATRA_ANCHOR = re.compile(
    r"\b(?:sumatra|west[ck]ust|padang|jamb[iy]|djamb[iy]|palembang|malacc?a|andragir|indragir|siack?|kampar|minangk|menangk|manicabo|pag+er|soeroeass?|suruaso|sungai|batang|tambess|lim[ou]e?n|bencoolen|marlborough|radja|sultan|pangeran|yang\s*dipertuan|jang\s*dipertuan)\b",
    re.I,
)
FP_REJECT = re.compile(r"\b(?:pan\s*sitiong|chinees|ceijlon|ceylon|trincomal|boea\s*pala|sapoeloe\s*boea)\b", re.I)


def _read_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    parts: list[str] = []
    for p in root.iter():
        if p.tag.endswith("}p"):
            txt = "".join(t.text for t in p.iter() if t.tag.endswith("}t") and t.text)
            if txt.strip():
                parts.append(txt.strip())
    return "\n".join(parts)


def _scan_lines(
    lines: list[str],
    corpus: str,
    tier: str,
    rel_file: str,
    active_entities: list[str],
    counts: dict[str, Counter[str]],
    samples: dict[str, dict[str, list[dict[str, Any]]]],
    max_samples_per_cell: int = 12,
) -> int:
    matched_lines = 0
    for idx, line in enumerate(lines, 1):
        if len(line) < 4:
            continue
        line_matched = False
        for ent in active_entities:
            pat, needs_anchor = PATTERNS[ent]
            m = pat.search(line)
            if not m:
                continue
            win = " ".join(lines[max(0, idx - 2) : min(len(lines), idx + 2)])
            if needs_anchor and not SUMATRA_ANCHOR.search(win):
                continue
            if ent in {"SUMPUR_KUDUS_BUO", "SIGUNTUR_DHARMASRAYA_SITIUNG"} and FP_REJECT.search(win):
                continue
            # Filter noisy generic `buo` in non-Sumatra/botanical contexts
            if ent == "SUMPUR_KUDUS_BUO" and m.group(0).lower() in {"buo", "boeo"}:
                if not re.search(r"\b(?:pag+er|minangk|menangk|manicabo|soeroeass?|suruaso|raja|radja|sultan|sompoe|sumpur|jamb[iy])\b", win, re.I):
                    continue
            counts[corpus][ent] += 1
            line_matched = True
            bucket = samples[corpus][ent]
            if len(bucket) < max_samples_per_cell:
                snip = re.sub(r"\s+", " ", win).strip()[:280]
                bucket.append(
                    {
                        "file": rel_file,
                        "line": idx,
                        "matched": m.group(0),
                        "snippet": snip,
                        "epistemic_tier": tier,
                    }
                )
        if line_matched:
            matched_lines += 1
    return matched_lines


def main() -> None:
    t0 = time.perf_counter()
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    samples: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    corpus_stats: dict[str, dict[str, int]] = {}

    core_ents = [
        "JAMBU_LIPO",
        "SIJUNJUNG_PADANG_SIBUSUK",
        "SUMPUR_KUDUS_BUO",
        "SIGUNTUR_DHARMASRAYA_SITIUNG",
        "BATANG_HARI_TAMBESI_LIMUN",
        "JAMBI_MINANGKABAU_LINK",
        "KUANTAN_INDRAGIRI",
        "KAMPAR_PATAPAHAN_SIAK",
        "RAJO_TIGO_SELO_TRIPARTITE",
        "SMUGGLING_EXILE_SUMATRA_LAW",
    ]

    # 1. DR (Dagh-Register markdowns)
    dr_files = sorted(
        [Path(p) for p in glob.glob(str(ROOT / "docs/DR/*.md"))]
        + [ROOT / "docs/DR1653.md", ROOT / "docs/DR1659.md"]
    )
    dr_files = [p for p in dr_files if p.is_file()]
    dr_lines = 0
    for fp in dr_files:
        lns = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        dr_lines += len(lns)
        _scan_lines(lns, "VOC_DR", "KORPUS_CETAK", str(fp.relative_to(ROOT)), core_ents, counts, samples)
    corpus_stats["VOC_DR"] = {"files": len(dr_files), "lines": dr_lines}

    # 2. GM (Generale Missiven markdowns + GLOBALISE txt)
    gm_files = sorted(
        [Path(p) for p in glob.glob(str(ROOT / "docs/GM/*.md"))]
        + [Path(p) for p in glob.glob(str(ROOT / "docs/GM/GLOBALISE/*.txt"))]
    )
    gm_lines = 0
    for fp in gm_files:
        lns = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        gm_lines += len(lns)
        _scan_lines(lns, "VOC_GM", "KORPUS_CETAK", str(fp.relative_to(ROOT)), core_ents, counts, samples)
    corpus_stats["VOC_GM"] = {"files": len(gm_files), "lines": gm_lines}

    # 3. CD (Corpus Diplomaticum markdowns)
    cd_files = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/cd/*.md")))
    cd_lines = 0
    for fp in cd_files:
        lns = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        cd_lines += len(lns)
        _scan_lines(lns, "VOC_CD", "KORPUS_CETAK", str(fp.relative_to(ROOT)), core_ents, counts, samples)
    corpus_stats["VOC_CD"] = {"files": len(cd_files), "lines": cd_lines}

    # 4. Plakaatboek markdowns
    pl_files = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/Plakaatboek/*.md")))
    pl_lines = 0
    for fp in pl_files:
        lns = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        pl_lines += len(lns)
        _scan_lines(lns, "VOC_PLAKAATBOEK", "KORPUS_CETAK", str(fp.relative_to(ROOT)), core_ents, counts, samples)
    corpus_stats["VOC_PLAKAATBOEK"] = {"files": len(pl_files), "lines": pl_lines}

    # 5. EIC Parallel Witnesses (Marsden, British West Sumatra, BL IOR, Fort Marlborough 1781-1798)
    eic_paths = [
        ROOT / "docs/TheHistoryofSumatra.md",
        ROOT / "docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md",
        ROOT / "docs/BL_IOR_G_35_198.txt",
        ROOT / "docs/Sumber Arsip BL_IOR_G_35_198 nomor arsip 87-90.txt",
    ]
    fm_dir = ROOT / "docs/Sumatra Letters, & c., from Fort Marlborough, 14 ..., 14 Apr 1781 - 8 Sep 1798"
    if fm_dir.is_dir():
        eic_paths.extend(sorted(fm_dir.glob("*.docx")))
    eic_files_read = 0
    eic_lines = 0
    for fp in eic_paths:
        if not fp.is_file():
            continue
        eic_files_read += 1
        text = _read_docx_text(fp) if fp.suffix.lower() == ".docx" else fp.read_text(encoding="utf-8", errors="ignore")
        lns = text.splitlines()
        eic_lines += len(lns)
        _scan_lines(lns, "EIC_PARALLEL", "EIC_PARALLEL_WITNESS", str(fp.relative_to(ROOT)), core_ents, counts, samples, max_samples_per_cell=16)
    corpus_stats["EIC_PARALLEL"] = {"files": eic_files_read, "lines": eic_lines}

    # 6. VOC Oost-Indische Testamenten (51 ZIPs)
    test_zips = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT/*.zip")))
    test_pages = 0
    test_hits_by_place: Counter[str] = Counter()
    test_samples: list[dict[str, Any]] = []
    for zp in test_zips:
        with zipfile.ZipFile(zp) as zf:
            for member in zf.namelist():
                if not member.endswith(".txt"):
                    continue
                test_pages += 1
                raw = zf.read(member).decode("utf-8", errors="ignore")
                m = PATTERNS["SUMATRA_TESTAMENT_HIT"][0].search(raw)
                if m:
                    tok = m.group(0).lower()
                    test_hits_by_place[tok] += 1
                    counts["VOC_TESTAMENTEN"]["SUMATRA_TESTAMENT_HIT"] += 1
                    if len(test_samples) < 40:
                        s, e = m.span()
                        snip = re.sub(r"\s+", " ", raw[max(0, s - 140) : min(len(raw), e + 160)]).strip()
                        test_samples.append(
                            {
                                "zip": zp.name,
                                "page": Path(member).name,
                                "matched": m.group(0),
                                "snippet": snip,
                                "epistemic_tier": "HTR_TESTAMENTEN_UNCHECKED",
                            }
                        )
    corpus_stats["VOC_TESTAMENTEN"] = {"zips": len(test_zips), "pages": test_pages}

    elapsed = round(time.perf_counter() - t0, 2)
    report = {
        "meta": {
            "script": "tools/research/scan_printed_eic_plakaat_testamenten.py",
            "elapsed_seconds": elapsed,
            "corpus_stats": corpus_stats,
        },
        "counts_by_corpus": {c: dict(cnt) for c, cnt in counts.items()},
        "samples_by_corpus": {c: dict(ent_map) for c, ent_map in samples.items()},
        "testamenten_place_breakdown": dict(test_hits_by_place.most_common(25)),
        "testamenten_samples": test_samples,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"DONE Paket 2 multi-corpus sweep in {elapsed}s")
    for c, st in corpus_stats.items():
        print(f"  {c:18s}: {st} | hits={dict(counts[c])}")


if __name__ == "__main__":
    main()
