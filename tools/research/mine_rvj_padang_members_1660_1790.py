#!/usr/bin/env python3
"""Mine complete prosopography of Raad van Justitie Padang officials (1660s–1790s).

Extracts named officials across 7 judicial roles:
  1. PRESIDENT (Commandeur / Gezaghebber / President van den Raad van Justitie)
  2. FISCAAL (Fiscaal / Advocaat-Fiscaal / Pro Fisco)
  3. GECOMMITTEERDE_LEDEN (Gecommitteerde Leden / Leden van den Raad van Justitie)
  4. SECRETARIS (Secretaris van Justitie / Gezworen Klerk / Scriba)
  5. GEWELDIGER_PROVOOST (Geweldiger / Provoost)
  6. SCHERPREGTER (Scherpregter / Beul)
  7. CHIRURGIJN_VISUM (Opperchirurgijn / Chirurgijn in judicial visum)

Sources:
  - Printed VOC corpora (DR, GM, CD, PB) -> KORPUS_CETAK
  - Local HTR Westkust OBP ZIPs (7619-7620, 8488-8589) & Padang-linked 9xxx -> HTR_UNCHECKED
    (inv. 8582 verified 1757 folios tagged HTR_DIVERIFIKASI_PENELITI_8582)
Uses isolated .venv-nlp spaCy (nl_core_news_lg).
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
DR_DIR = ROOT / "docs/DR"
GM_DIR = ROOT / "docs/GM"
CD_DIR = ROOT / "docs/CD"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"

OUT_JSON = ROOT / "data/research/rvj_padang_members_1660_1790.json"
OUT_CSV = ROOT / "data/research/rvj_padang_members_1660_1790.csv"
OUT_TXT = ROOT / "data/research/htr_extracts/HTR_RVJ_PADANG_MEMBERS_1660_1790.txt"

YEAR_RE = re.compile(r"\b(16[6-9]\d|17[0-9]\d)\b")
WESTKUST_RE = re.compile(r"\b(padang\w*|sumatra'?s?\s+west\s*c?kust|west\s*cust|sillida|salido|chinco|priaman|baros|indrapoura)\b", re.IGNORECASE)
RVJ_CTX_RE = re.compile(
    r"\b(raad\s+van\s+justiti\w*|raed\s+van\s+justiti\w*|rade\s+van\s+justiti\w*|"
    r"fiscaa?l\w*|geweldiger\w*|provoost\w*|scherpregter\w*|scherprechter\w*|"
    r"gecommitteerde\s+leden|secretaris\s+van\s+(?:de\s+)?justiti\w*|exhibit\w*\s+in\s+judic\w*)\b",
    re.IGNORECASE,
)

ROLE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("PRESIDENT", re.compile(
        r"\b(?:president|gezaghebber|gesaghebber|commandeur)\s+(?:van\s+(?:den\s+)?(?:raad|raed)\s+van\s+justiti\w*\s+)?"
        r"(?:den\s+E\.?\s+heer\s+|d['’]?\s*E\.?\s+heer\s+|de\s+heer\s+|den\s+heer\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der|ter|te)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})",
    )),
    ("FISCAAL", re.compile(
        r"\b(?:advocaat[\s\-]?)?fiscaa?l\w*(?:\s+deser\s+custe|\s+van\s+de\s+westcust|\s+tot\s+padang)?[\s,:]+(?:den\s+(?:onder)?koopman\s+|d['’]?\s*E\.?\s+|mr\.?\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der|ten)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})|"
        r"([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?[A-Z][a-zA-Z\.\-']+)\s*,?\s*(?:onderkoopman\s+en\s+|koopman\s+en\s+)?fiscaa?l\b",
    )),
    ("GECOMMITTEERDE_LEDEN", re.compile(
        r"\bgecommitteerde(?:n)?\s+(?:leden\s+)?u[ijy]+t\s+den\s+(?:agtb\w*\.?\s+)?(?:raad|raed)\s+van\s+justiti\w*[^\.]{0,220}",
        re.IGNORECASE,
    )),
    ("SECRETARIS", re.compile(
        r"\b(?:secretaris|secrets?\.?|gezworen\s+klerk|gesworen\s+clerq|adjunct[\s\-]?klerk|scriba)\s+(?:van\s+(?:de\s+)?justiti\w*\s+|van\s+politie\s+)?(?:den\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})|"
        r"([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,2})\s*,?\s*(?:secretaris|secrets?\.?|adjunct[\s\-]?klerk|gezworen\s+klerk)\s*(?:van\s+(?:de\s+)?justiti\w*)?",
    )),
    ("GEWELDIGER_PROVOOST", re.compile(
        r"\b(?:geweldiger|provoost)\s+(?:genaamt\s+|gen\.?t\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})",
    )),
    ("SCHERPREGTER", re.compile(
        r"\b(?:scherpregter|scherprechter|beul)\s+(?:genaamt\s+|gen\.?t\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})",
    )),
    ("CHIRURGIJN_VISUM", re.compile(
        r"\b(?:opper)?chirurgijn\s+(?:in\s+dienst\s+der\s+E\.?\s*Comp\.?\s+)?([A-Z][a-zA-Z\.\-']+(?:\s+(?:van|de|den|der)\s+)?(?:[A-Z][a-zA-Z\.\-']+\s*){0,3})",
    )),
]

NOISE_TOKENS = {
    "padang", "batavia", "sumatra", "westkust", "westcust", "comp", "ecomp", "compagnie",
    "raad", "raed", "justitie", "politie", "agtb", "agtbaere", "edele", "hoog", "heeren",
    "heer", "den", "van", "der", "des", "het", "een", "ende", "voor", "door", "tot", "bij",
    "met", "naar", "alhier", "aldaar", "deser", "custe", "onderstond", "accordeert", "copia",
    "pro", "fisco", "compareerde", "heeden", "heden", "november", "december", "januarij",
    "februarij", "maart", "april", "meij", "junij", "julij", "augustus", "september", "october",
    "indien", "alsoo", "dewelke", "welke", "mitsgaders", "benevens", "voorts", "wijders",
    "gouvernement", "commandement", "casteel", "fort", "schip", "jagt", "chinco", "salido", "sillida",
}


def clean_name(raw: str) -> str:
    s = re.sub(r"[\n\r\t]+", " ", raw)
    s = re.sub(r"[^A-Za-zÀ-ÿ\s\.\-']", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" .-'")
    words = s.split()
    if not words or len(s) < 4 or len(words) > 5:
        return ""
    if words[0].lower() in NOISE_TOKENS and len(words) == 1:
        return ""
    # Trim trailing stop words
    while words and words[-1].lower() in NOISE_TOKENS:
        words.pop()
    while words and words[0].lower() in {"den", "de", "het", "een", "en", "in", "op", "te", "tot", "aan", "van"}:
        words.pop(0)
    out = " ".join(words).strip(" .-'")
    if len(out) < 4:
        return ""
    low_words = {w.lower().strip(".") for w in out.split()}
    if low_words.issubset(NOISE_TOKENS):
        return ""
    return out


def extract_spacy_persons(nlp, snippet: str) -> list[str]:
    doc = nlp(snippet[:900])
    out = []
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            nm = clean_name(ent.text)
            if nm and nm not in out:
                out.append(nm)
    return out


def scan_text_block(
    nlp,
    text: str,
    year: int,
    source_corpus: str,
    locator: str,
    epistemic_status: str,
    out_records: list[dict],
) -> None:
    if not RVJ_CTX_RE.search(text):
        return
    seen_local: set[tuple[str, str]] = set()
    for role, pat in ROLE_PATTERNS:
        for m in pat.finditer(text):
            start = max(0, m.start() - 120)
            end = min(len(text), m.end() + 220)
            snip = re.sub(r"\s+", " ", text[start:end]).strip()
            names: list[str] = []
            if role == "GECOMMITTEERDE_LEDEN":
                names = extract_spacy_persons(nlp, m.group(0) + " " + text[m.end() : m.end() + 180])
            else:
                for grp in m.groups():
                    if grp:
                        nm = clean_name(grp)
                        if nm:
                            names.append(nm)
                if not names:
                    names = extract_spacy_persons(nlp, snip)[:2]
            for nm in names[:4]:
                key = (role, nm.lower())
                if key in seen_local:
                    continue
                seen_local.add(key)
                out_records.append({
                    "year": year,
                    "role": role,
                    "name": nm,
                    "source_corpus": source_corpus,
                    "locator": locator,
                    "epistemic_status": epistemic_status,
                    "excerpt": snip[:420],
                })


def main() -> None:
    nlp = spacy.load("nl_core_news_lg", disable=["tagger", "parser", "lemmatizer"])
    records: list[dict] = []

    # 1. Printed VOC corpora (DR, GM, CD)
    printed_sources: list[tuple[str, Path]] = []
    if DR_DIR.exists():
        for fp in sorted(DR_DIR.glob("DR16*.md")):
            printed_sources.append(("DR", fp))
    if GM_DIR.exists():
        for fp in sorted(GM_DIR.glob("GeneraleMissiven_*.md")):
            printed_sources.append(("GM", fp))
    if CD_DIR.exists():
        for fp in sorted(CD_DIR.glob("*.md")):
            printed_sources.append(("CD", fp))

    for corpus, fp in printed_sources:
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
            if cur_yr < 1660:
                continue
            if WESTKUST_RE.search(p_clean) and RVJ_CTX_RE.search(p_clean):
                scan_text_block(nlp, p_clean, cur_yr, corpus, f"{fp.name}:L{line_no}", "KORPUS_CETAK", records)

    # 2. Local HTR Westkust OBP ZIPs (7619-7620, 8488-8589) + Padang-linked 9xxx
    if HTR_ZIP_DIR.exists():
        target_zips = []
        for zp in sorted(HTR_ZIP_DIR.glob("*.zip")):
            m = re.search(r"(\d{4})", zp.name)
            if not m:
                continue
            inv = int(m.group(1))
            if inv in (7619, 7620) or (8488 <= inv <= 8589) or (9100 <= inv <= 9540):
                target_zips.append((inv, zp))

        for inv, zp in target_zips:
            is_9xxx = inv >= 9100
            with zipfile.ZipFile(zp, "r") as zf:
                names = sorted(n for n in zf.namelist() if n.endswith(".txt"))
                inv_years = Counter()
                for n in names[:18]:
                    raw = zf.read(n).decode("utf-8", errors="replace")
                    for y in YEAR_RE.findall(raw[:1000]):
                        yi = int(y)
                        if 1660 <= yi <= 1795:
                            inv_years[yi] += 1
                fallback_yr = inv_years.most_common(1)[0][0] if inv_years else 0

                for n in names:
                    raw = zf.read(n).decode("utf-8", errors="replace")
                    if not RVJ_CTX_RE.search(raw):
                        continue
                    # For 9xxx criminal volumes, strictly require explicit Padang / Westkust mention
                    if is_9xxx and not WESTKUST_RE.search(raw):
                        continue
                    ym = YEAR_RE.search(raw[:1500])
                    yr = int(ym.group(1)) if ym and 1660 <= int(ym.group(1)) <= 1795 else fallback_yr
                    if yr < 1660:
                        continue
                    scan_m = re.search(r"(\d{4})\.txt$", n)
                    scan = scan_m.group(1) if scan_m else Path(n).stem
                    ep = "HTR_DIVERIFIKASI_PENELITI_8582" if inv == 8582 else "HTR_UNCHECKED"
                    scan_text_block(nlp, raw, yr, "HTR_9XXX" if is_9xxx else "HTR_OBP", f"NA {inv}_{scan}", ep, records)

    # Deduplicate & aggregate by normalized person + role
    records.sort(key=lambda r: (r["year"], r["role"], r["name"]))
    by_role = Counter(r["role"] for r in records)
    by_decade = Counter(f"{(r['year']//10)*10}s" for r in records)
    by_status = Counter(r["epistemic_status"] for r in records)

    # Build consolidated prosopography index (person -> roles, years, locators)
    person_map: dict[tuple[str, str], dict] = {}
    for r in records:
        key = (r["role"], r["name"].lower())
        if key not in person_map:
            person_map[key] = {
                "name": r["name"],
                "role": r["role"],
                "years": sorted({r["year"]}),
                "first_year": r["year"],
                "last_year": r["year"],
                "mentions": 1,
                "epistemic_statuses": sorted({r["epistemic_status"]}),
                "sample_locators": [r["locator"]],
                "sample_excerpt": r["excerpt"],
            }
        else:
            p = person_map[key]
            p["mentions"] += 1
            if r["year"] not in p["years"]:
                p["years"].append(r["year"])
                p["years"].sort()
            p["first_year"] = p["years"][0]
            p["last_year"] = p["years"][-1]
            if r["epistemic_status"] not in p["epistemic_statuses"]:
                p["epistemic_statuses"].append(r["epistemic_status"])
            if r["locator"] not in p["sample_locators"] and len(p["sample_locators"]) < 6:
                p["sample_locators"].append(r["locator"])

    consolidated = sorted(person_map.values(), key=lambda p: (p["first_year"], p["role"], -p["mentions"], p["name"]))

    payload = {
        "meta": {
            "title": "Prosopografi Anggota & Pejabat Raad van Justitie Padang (1660s–1790s)",
            "total_mentions": len(records),
            "unique_person_role_pairs": len(consolidated),
            "by_role": dict(by_role),
            "by_decade": dict(sorted(by_decade.items())),
            "by_epistemic_status": dict(by_status),
        },
        "consolidated_roster": consolidated,
        "raw_mentions": records[:1200],
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["first_year", "last_year", "role", "name", "mentions", "epistemic_statuses", "sample_locators", "sample_excerpt"])
        for p in consolidated:
            w.writerow([
                p["first_year"], p["last_year"], p["role"], p["name"], p["mentions"],
                "|".join(p["epistemic_statuses"]), " ; ".join(p["sample_locators"]), p["sample_excerpt"],
            ])

    lines = [
        "PROSOPOGRAFI PEJABAT & ANGGOTA RAAD VAN JUSTITIE PADANG (1660s–1790s)",
        f"Total mentions: {len(records)} | Unique person-role pairs: {len(consolidated)}",
        f"By role: {dict(by_role)}",
        f"By decade: {dict(sorted(by_decade.items()))}",
        "=" * 90,
    ]
    for role in ("PRESIDENT", "FISCAAL", "GECOMMITTEERDE_LEDEN", "SECRETARIS", "GEWELDIGER_PROVOOST", "SCHERPREGTER", "CHIRURGIJN_VISUM"):
        role_rows = [p for p in consolidated if p["role"] == role]
        role_rows.sort(key=lambda x: (-x["mentions"], x["first_year"]))
        lines.append(f"\n### {role} (top 30 of {len(role_rows)})")
        for p in role_rows[:30]:
            yr_rng = f"{p['first_year']}" if p["first_year"] == p["last_year"] else f"{p['first_year']}-{p['last_year']}"
            lines.append(f"  [{yr_rng}] {p['name']} ({p['mentions']}x) | {', '.join(p['sample_locators'][:3])} | {', '.join(p['epistemic_statuses'])}")
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8")

    print(f"Total mentions: {len(records)} | Unique person-role pairs: {len(consolidated)}")
    print("By role:", dict(by_role))
    print("By decade:", dict(sorted(by_decade.items())))
    print("By epistemic:", dict(by_status))


if __name__ == "__main__":
    main()
