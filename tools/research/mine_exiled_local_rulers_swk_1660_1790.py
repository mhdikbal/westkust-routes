#!/usr/bin/env python3
"""Sweep ALL local VOC corpora (DR, GM, CD, Westkust OBP 7619-7620 & 8488-8589, 9xxx)
for Local Rulers / Elites (Radja, Sultan, Panglima, Datuk, Penghulu, Regenten, Orangkaya)
exiled, banished, deported, or deported to Batavia/Edam/Ceylon/Robben/Cape (1660–1790).

Outputs:
  - data/research/local_rulers_exiled_swk_1660_1790.json
  - data/research/local_rulers_exiled_swk_1660_1790.csv
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/local_rulers_exiled_swk_1660_1790.json"
OUT_CSV = ROOT / "data/research/local_rulers_exiled_swk_1660_1790.csv"

YEAR_RE = re.compile(r"\b(16[6-9]\d|17[0-9]\d)\b")
WESTKUST_RE = re.compile(
    r"\b(padang|westkust|westcust|priaman|pariaman|oelacan|oulaccan|ulakan|pauh|pauw|"
    r"koto\s*tengah|cottatenga|sillida|salido|chinco|cingkuk|painan|bayang|baijang|troussan|"
    r"tarusan|indrapoura|indrapura|air\s*haji|aijer\s*hadj\w*|baros|barus|natal|nattal|tiku|tico|pasaman|manicabo|minangkabau)\b",
    re.IGNORECASE,
)
RULER_RE = re.compile(
    r"\b(radja\s+[A-Za-z\-]+|raja\s+[A-Za-z\-]+|sultan\s+[A-Za-z\-]+|sutan\s+[A-Za-z\-]+|"
    r"panglima\s+[A-Za-z\-]+|datou?\s+[A-Za-z\-]+|datuk\s+[A-Za-z\-]+|orangkaij\w*\s+[A-Za-z\-]+|"
    r"maharadja\s+[A-Za-z\-]+|padoeka\s+[A-Za-z\-]+|pongoelou\w*|penghulu\w*|regent\w*|hoofdregent\w*|"
    r"radja|panglima|datou?k?|sultan)\b",
    re.IGNORECASE,
)
EXILE_RE = re.compile(
    r"\b(gebannen|verbannen|verbanning|bannissement|gerelegeer\w*|relegatie|banneling\w*|"
    r"gedeporteer\w*|na\w*\s+batavia\s+(?:opgesonden|overgevoert|versonden|gesonden|gevankelijk)|"
    r"gevangen\s+genomen\s+en(?:de)?\s+na\w*\s+batavia|op\s+(?:het\s+eiland\s+)?(?:edam|onrust|robben|ceijlon|ceylon|kaap|caap)|"
    r"uijt\s+(?:de\s+)?(?:jurisdictie|landen|cust|kust)\s+(?:gezet|gebannen|verbannen|verjaagd)|"
    r"voor\s+eeuwig\s+(?:uijt|gebannen|verbannen)|in\s+ballingschap)\b",
    re.IGNORECASE,
)
DEST_RE = {
    "BATAVIA": re.compile(r"\bbatavia\b", re.IGNORECASE),
    "EDAM_ONRUST": re.compile(r"\b(edam|onrust)\b", re.IGNORECASE),
    "CEYLON": re.compile(r"\b(ceijlon|ceylon|colombo)\b", re.IGNORECASE),
    "KAAP_ROBBEN": re.compile(r"\b(robben|caap|kaap\s+de\s+goede\s+hoop)\b", re.IGNORECASE),
    "LUAR_YURISDIKSI_SWK": re.compile(r"\b(uijt\s+de\s+jurisdictie|uijt\s+het\s+land|uijt\s+de\s+cust|voor\s+eeuwig)\b", re.IGNORECASE),
}
PLACE_RE = {
    "Padang": re.compile(r"\bpadang\b", re.IGNORECASE),
    "Pariaman": re.compile(r"\b(priaman|pariaman)\b", re.IGNORECASE),
    "Ulakan": re.compile(r"\b(oulaccan|oelacan|ulakan|oelakan)\b", re.IGNORECASE),
    "Pauh": re.compile(r"\b(pauw|pauh)\b", re.IGNORECASE),
    "Koto Tangah": re.compile(r"\b(cottatenga|koto\s*tengah|kottatenga)\b", re.IGNORECASE),
    "Salido / Cingkuk": re.compile(r"\b(sillida|salido|chinco|cingkuk)\b", re.IGNORECASE),
    "Painan / Bayang / Tarusan": re.compile(r"\b(painan|bayang|baijang|troussan|tarusan)\b", re.IGNORECASE),
    "Indrapura / Air Haji": re.compile(r"\b(indrapoura|indrapura|aijer\s*hadj\w*|air\s*haji)\b", re.IGNORECASE),
    "Barus / Natal": re.compile(r"\b(baros|barus|natal|nattal)\b", re.IGNORECASE),
    "Tiku / Pasaman": re.compile(r"\b(tico|tiku|pasaman)\b", re.IGNORECASE),
}


def detect_dest(text: str) -> str:
    for k, pat in DEST_RE.items():
        if pat.search(text):
            return k
    return "BATAVIA_ATAU_LAINNYA"


def detect_places(text: str) -> list[str]:
    return [k for k, pat in PLACE_RE.items() if pat.search(text)] or ["Sumatra's Westkust"]


def main() -> None:
    records: list[dict] = []

    # 0. Anchor verified / curated cases (incl. Ulakan 1751 Diaspora NA 8553_0445-0453)
    records.append({
        "exile_id": "EX-1751-ULAKAN-8553",
        "year": 1751,
        "origin_places": ["Ulakan", "Pariaman"],
        "rulers_mentioned": "Datuk Djambak, Datuak Panyalai, Paduko Magek, Datuak Tanjuang, Datuak Sikumbang, Radja Douleu",
        "destination": "BATAVIA",
        "source_corpus": "HTR_OBP",
        "locator": "NA 8553_0445–0453",
        "epistemic_status": "HTR_DIVERIFIKASI_PENELITI",
        "cause_summary": "Perlawanan lokal / Perang Garam & pelanggaran monopoli garam VOC; elite suku-suku Ulakan dicap pengkhianat oleh VOC dan dibuang.",
        "excerpt": "Berkas inv. 8553 scans 0445–0453: pembuangan elite Ulakan (Datuk Djambak, Datuak Panyalai, Paduko Magek, Datuak Tanjuang, Datuak Sikumbang, Radja Douleu) pada 1751.",
    })

    # 1. Printed VOC corpora (DR, GM, CD)
    idx = 0
    for corpus, folder in [("DR", "docs/DR"), ("GM", "docs/GM"), ("CD", "docs/CD")]:
        p = ROOT / folder
        if not p.exists():
            continue
        for fp in sorted(p.glob("*.md")):
            txt = fp.read_text(encoding="utf-8", errors="replace")
            fname_yrs = [int(y) for y in YEAR_RE.findall(fp.name)]
            cur_yr = fname_yrs[0] if fname_yrs else 0
            offset = 0
            for para in re.split(r"\n\s*\n", txt):
                p_clean = re.sub(r"\s+", " ", para).strip()
                line_no = txt.count("\n", 0, offset) + 1
                offset += len(para) + 2
                ym = YEAR_RE.search(p_clean)
                if ym and 1660 <= int(ym.group(1)) <= 1795:
                    cur_yr = int(ym.group(1))
                if cur_yr < 1660 or len(p_clean) < 50:
                    continue
                if WESTKUST_RE.search(p_clean) and RULER_RE.search(p_clean) and EXILE_RE.search(p_clean):
                    rulers = sorted({m.group(0).strip() for m in RULER_RE.finditer(p_clean)})[:5]
                    idx += 1
                    records.append({
                        "exile_id": f"EX-{corpus}-{idx:03d}",
                        "year": cur_yr,
                        "origin_places": detect_places(p_clean),
                        "rulers_mentioned": ", ".join(rulers),
                        "destination": detect_dest(p_clean),
                        "source_corpus": corpus,
                        "locator": f"{fp.name}:L{line_no}",
                        "epistemic_status": "KORPUS_CETAK",
                        "cause_summary": p_clean[:220] + ("…" if len(p_clean) > 220 else ""),
                        "excerpt": p_clean[:480],
                    })

    # 2. Local HTR Westkust OBP (7619-7620, 8488-8589) + Padang-linked 9xxx
    h_idx = 0
    for zp in sorted(HTR_ZIP_DIR.glob("*.zip")):
        m = re.search(r"(\d{4})", zp.name)
        if not m:
            continue
        inv = int(m.group(1))
        is_9xxx = 9100 <= inv <= 9540
        if not (inv in (7619, 7620) or (8488 <= inv <= 8589) or is_9xxx):
            continue
        with zipfile.ZipFile(zp) as zf:
            names = sorted(n for n in zf.namelist() if n.endswith(".txt"))
            inv_yrs = Counter()
            for n in names[:15]:
                for y in YEAR_RE.findall(zf.read(n).decode("utf-8", errors="replace")[:900]):
                    yi = int(y)
                    if 1660 <= yi <= 1795:
                        inv_yrs[yi] += 1
            fb_yr = inv_yrs.most_common(1)[0][0] if inv_yrs else 0

            for n in names:
                t = zf.read(n).decode("utf-8", errors="replace")
                em = EXILE_RE.search(t)
                if not em:
                    continue
                if is_9xxx and not WESTKUST_RE.search(t):
                    continue
                # Check ruler mention near the exile phrase (±350 chars) for high precision
                win_start = max(0, em.start() - 320)
                win_end = min(len(t), em.end() + 320)
                window = t[win_start:win_end]
                if not RULER_RE.search(window):
                    continue
                ym = YEAR_RE.search(t[:1200])
                yr = int(ym.group(1)) if ym and 1660 <= int(ym.group(1)) <= 1795 else fb_yr
                if yr < 1660:
                    continue
                rulers = sorted({rm.group(0).strip() for rm in RULER_RE.finditer(window)})[:5]
                snip = re.sub(r"\s+", " ", window).strip()
                h_idx += 1
                records.append({
                    "exile_id": f"EX-HTR-{h_idx:03d}",
                    "year": yr,
                    "origin_places": detect_places(window),
                    "rulers_mentioned": ", ".join(rulers),
                    "destination": detect_dest(window),
                    "source_corpus": "HTR_9XXX" if is_9xxx else "HTR_OBP",
                    "locator": f"NA {inv}_{n[-8:-4]}",
                    "epistemic_status": "HTR_UNCHECKED",
                    "cause_summary": snip[:220] + ("…" if len(snip) > 220 else ""),
                    "excerpt": snip[:480],
                })

    records.sort(key=lambda r: (r["year"], r["source_corpus"], r["locator"]))
    by_dest = Counter(r["destination"] for r in records)
    by_ep = Counter(r["epistemic_status"] for r in records)
    by_dec = Counter(f"{(r['year']//10)*10}s" for r in records)
    by_place = Counter(p for r in records for p in r["origin_places"])

    payload = {
        "meta": {
            "title": "Penguasa & Elite Lokal Pantai Barat Sumatra yang Dihukum Buang oleh VOC (1660–1790)",
            "total_records": len(records),
            "by_destination": dict(by_dest),
            "by_epistemic_status": dict(by_ep),
            "by_decade": dict(sorted(by_dec.items())),
            "by_origin_place": dict(by_place.most_common(12)),
        },
        "records": records,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["exile_id", "year", "origin_places", "rulers_mentioned", "destination", "source_corpus", "locator", "epistemic_status", "cause_summary"])
        for r in records:
            w.writerow([
                r["exile_id"], r["year"], "|".join(r["origin_places"]), r["rulers_mentioned"],
                r["destination"], r["source_corpus"], r["locator"], r["epistemic_status"], r["cause_summary"],
            ])

    print(f"Total exiled local ruler records: {len(records)}")
    print("By epistemic:", dict(by_ep))
    print("By destination:", dict(by_dest))
    print("By decade:", dict(sorted(by_dec.items())))
    print("Top origin places:", by_place.most_common(10))


if __name__ == "__main__":
    main()
