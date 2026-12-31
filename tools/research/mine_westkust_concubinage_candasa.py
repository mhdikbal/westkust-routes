#!/usr/bin/env python3
"""Deep Subaltern & Concubinage Miner for Sumatra's Westkust (Salido, Cingkuk, Padang, Minangkabau):
Extracts full verbatim folios for:
  1. Candasa van Manicabo & named Sumatran/Westkust women in Oost-Indische Testamenten
  2. Christina van Bengala (1686 Westkust Fiscal case) & OBP concubinage/slavin cases
  3. All Westkust Testamenten manumission (vrijdom), bijzit/concubine, vrije vrouw, & natural-children wills
Strictly tagged HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/research"))
from spacy_voc_core import DOMAIN_PATTERNS

TEST_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
OBP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/westkust_concubinage_candasa_corpus.json"
OUT_TXT = ROOT / "data/research/htr_extracts/HTR_WESTKUST_CONCUBINAGE_MANUMISSION_CANDASA.txt"

WESTKUST_RE = re.compile(
    r"\b(padang\w*|sillida\w*|salido\w*|zilida\w*|chinco\w*|cingkuk|priaman|pariaman|"
    r"baros|barus|indrap[ou]+ra|westkust|westcust|manicab\w*|minangkab\w*|menangcab\w*|nias\b|niass\w*)\b",
    re.I,
)
NAMED_TARGETS_RE = re.compile(
    r"\b(candasa|canasa|anna\s+sophia\s+dints|christina\s+van\s+bengala|slavinne?\s+cambang)\b",
    re.I,
)
CONCUBINAGE_WILL_RE = re.compile(
    r"\b(bij[sz]it\w*|concubin\w*|huishoudster|vrije\s+vrouw\w*|vrye\s+vrouw\w*|vrije\s+meid|"
    r"onecht\w*|natuurlijke\s+kinder\w*|verwekt\s+bij|geprocre[eë]erd|"
    r"vrijdom|vrydom|emancipatie|manumiss\w*|in\s+vrijheijd|vrij\s+en\s+frank|"
    r"slavinne?\w*\s+gen(?:aamt|aamd|t|:)?|mijne?\s+slavinne?\w*)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(16[6789]\d|17[0-9]\d)\b")


def infer_year(text: str) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(text)]
    return Counter(ys).most_common(1)[0][0] if ys else None


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    named_cases = []
    will_cases = []
    obp_cases = []
    txt_blocks = [
        "=== EKSTRAK HTR VOC: PERGUNDIKAN (CONCUBINAAT), MANUMISI, & CANDASA VAN MANICABO (WESTKUST SUMATRA) ===",
        "Sumber: NL-HaNA 1.04.02 Oost-Indische Testamenten (51 ZIP) & Westkust OBP HTR",
        "Status Epistemik: HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
        "",
    ]

    # 1. Scan ALL 51 Testamenten ZIPs
    print("1. Scanning 51 Oost-Indische Testamenten ZIPs...")
    for zp in sorted(TEST_DIR.glob("*.zip")):
        inv = zp.stem
        try:
            with zipfile.ZipFile(zp) as zf:
                txts = sorted([n for n in zf.namelist() if n.endswith(".txt")])
                for idx, n in enumerate(txts):
                    txt = zf.read(n).decode("utf-8", errors="replace").strip()
                    stem = Path(n).stem
                    is_named = bool(NAMED_TARGETS_RE.search(txt))
                    is_wk_will = bool(WESTKUST_RE.search(txt) and CONCUBINAGE_WILL_RE.search(txt))
                    if not (is_named or is_wk_will):
                        continue
                    yr = infer_year(txt)
                    terms = sorted({m.group(0).lower() for m in CONCUBINAGE_WILL_RE.finditer(txt)})[:10]
                    places = sorted({m.group(0) for m in WESTKUST_RE.finditer(txt)})[:8]
                    doc = nlp(txt[:1500])
                    persons = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")})[:10]
                    # Also capture previous/next folio for named targets (like Candasa) so we get full will context!
                    prev_txt = zf.read(txts[idx - 1]).decode("utf-8", errors="replace").strip() if (is_named and idx > 0) else ""
                    next_txt = zf.read(txts[idx + 1]).decode("utf-8", errors="replace").strip() if (is_named and idx + 1 < len(txts)) else ""

                    rec = {
                        "year": yr,
                        "inv": inv,
                        "folio": stem,
                        "places": places,
                        "terms": terms,
                        "spacy_persons": persons,
                        "is_named_target": is_named,
                        "excerpt": re.sub(r"\s+", " ", txt[:700]).strip(),
                        "full_text": txt if is_named else txt[:1800],
                        "prev_folio_tail": prev_txt[-700:] if prev_txt else "",
                        "next_folio_head": next_txt[:700] if next_txt else "",
                        "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                    }
                    if is_named:
                        named_cases.append(rec)
                        txt_blocks.append(f"\n{'='*80}\nNAMED TARGET: {stem} (yr={yr})\n{'='*80}")
                        if prev_txt:
                            txt_blocks.append(f"--- [PREV FOLIO TAIL] ---\n{prev_txt[-700:]}")
                        txt_blocks.append(f"--- [MAIN FOLIO: {stem}] ---\n{txt}")
                        if next_txt:
                            txt_blocks.append(f"--- [NEXT FOLIO HEAD] ---\n{next_txt[:700]}")
                    else:
                        will_cases.append(rec)
        except zipfile.BadZipFile:
            continue

    # 2. Check specific OBP HTR cases (Christina van Bengala 8491_0147, plus bij[sz]it / concubin / onecht / slavinne in Westkust)
    print("2. Scanning Westkust OBP HTR for Christina van Bengala & concubinage/slavinne cases...")
    obp_pat = re.compile(r"\b(christina\s+van\s+bengala|bij[sz]it\w*|concubin\w*|onecht\w*|verwekt\s+bij|vrije\s+vrouw\w*|mijne?\s+slavinne?)\b", re.I)
    for zp in sorted(OBP_DIR.glob("*.zip")):
        inv = zp.stem
        if not (inv.startswith("85") or inv in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}):
            continue
        try:
            with zipfile.ZipFile(zp) as zf:
                for n in sorted(zf.namelist()):
                    if not n.endswith(".txt"):
                        continue
                    txt = zf.read(n).decode("utf-8", errors="replace").strip()
                    if obp_pat.search(txt) and WESTKUST_RE.search(txt):
                        stem = Path(n).stem
                        yr = infer_year(txt)
                        m = obp_pat.search(txt)
                        s = max(0, m.start() - 280)
                        e = min(len(txt), m.end() + 280)
                        obp_cases.append({
                            "year": yr,
                            "inv": inv,
                            "folio": stem,
                            "term": m.group(0).lower(),
                            "excerpt": re.sub(r"\s+", " ", txt[s:e]).strip(),
                            "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                        })
        except zipfile.BadZipFile:
            continue

    # Append top Westkust concubinage/manumission wills to dossier
    will_cases.sort(key=lambda x: (x["year"] or 9999, x["folio"]))
    txt_blocks.append(f"\n{'='*80}\nWESTKUST TESTAMENTEN: CONCUBINAAT, VRIJE VROUWEN, & MANUMISSIE ({len(will_cases)} folios)\n{'='*80}")
    for w in will_cases[:35]:
        txt_blocks.append(f"\n--- {w['folio']} (yr={w['year']}, terms={w['terms'][:4]}) ---")
        txt_blocks.append(w["full_text"])

    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text("\n".join(txt_blocks), encoding="utf-8")

    out = {
        "named_targets_found": len(named_cases),
        "westkust_concubinage_wills_found": len(will_cases),
        "westkust_obp_cases_found": len(obp_cases),
        "top_will_terms": Counter(t for w in will_cases for t in w["terms"]).most_common(15),
        "named_cases": named_cases,
        "will_cases_sample": will_cases[:40],
        "obp_cases": obp_cases[:30],
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "named_targets_found": out["named_targets_found"],
        "westkust_concubinage_wills_found": out["westkust_concubinage_wills_found"],
        "westkust_obp_cases_found": out["westkust_obp_cases_found"],
        "top_will_terms": out["top_will_terms"][:10],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
