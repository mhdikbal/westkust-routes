#!/usr/bin/env python3
"""Comprehensive Social, Demographic, Religious, Moral-Discipline, and Land-Cession Miner
for Salido & Pulau Cingkuk (1663–1781) across:
  1. 108 Westkust VOC OBP HTR ZIPs (HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW)
  2. 51 Oost-Indische Testamenten HTR ZIPs (HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW)
  3. Printed VOC Corpora: DR, GM, CD, Plakaatboek (KORPUS_CETAK)
Uses isolated .venv-nlp spaCy (nl_core_news_lg + VOC EntityRuler).
"""
from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/research"))
from spacy_voc_core import DOMAIN_PATTERNS

HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
TESTAMENTEN_DIR = ROOT / "docs/HTR_Testamenten_TXT"
OUT_JSON = ROOT / "data/research/salido_cingkuk_social_enclosure_corpus.json"
OUT_CSV = ROOT / "data/research/salido_cingkuk_social_enclosure_records.csv"

SALIDO_CHINCO_RE = re.compile(
    r"\b(sillida\w*|salido\w*|zilida\w*|poulo\s*chinco|p[=.:, ]*lo\s*chinco|p[.:, ]*chinco|"
    r"chincos?|cingkuk|soulo\s*ch?nico|toulo\s*chinco)\b",
    re.I,
)
WESTKUST_BROAD_RE = re.compile(r"\b(sillida\w*|salido\w*|zilida\w*|chinco\w*|padang\w*|westkust|westcust|painan|pijnang)\b", re.I)
YEAR_RE = re.compile(r"\b(16[6789]\d|17[0-8]\d)\b")

DOMAINS: dict[str, re.Pattern[str]] = {
    "1_PEGAWAI_MONSTERROL": re.compile(
        r"\b(monster\s*rol\w*|naam\s*rol\w*|korte\s+sterkte|guarnisoen|bezetting|gagie|soldij|"
        r"boekhouder|onderkoopman|chirurgijn|oppermeester|sergeant|zergeant|corporaal|tamboer|"
        r"vaandrager|stijger|bergwerker\w*|mijnwerker\w*|mardijker\w*)\b",
        re.I,
    ),
    "2_PERNIKAHAN_RUMAHTANGGA": re.compile(
        r"\b(huwelijk\w*|trouwen|getrouwd|licentie\s+tot\s+het\s+aangaan|huisvrouw|huysvrouw|"
        r"weduwe|bijzit|concubin\w*|echtgenoot|bruiloft|verloofd)\b",
        re.I,
    ),
    "3_KEBAKTIAN_AGAMA": re.compile(
        r"\b(godsdienst|publijke\s+gods|kerk\b|kerkenraad|predikant|krankbezoeker|ziekentrooster|"
        r"avondmaal|predikatie|gebed\b|alkoran|koran|moskee|christen\w*|mahometaan\w*|vasten)\b",
        re.I,
    ),
    "4_DAUR_HIDUP_MORTALITAS": re.compile(
        r"\b(geboren|gedoopt|doop\b|kinder\w*|hospitaal|ziekte|zieken|overleeden|overleden|"
        r"gestorven|begraffenis|begraaven|begraven|testament\w*|nalatenschap|boedel|weeskamer|"
        r"dood\s+geschooten|verdronken)\b",
        re.I,
    ),
    "5_LOKALISASI_MORAL_ARAK": re.compile(
        r"\b(hoererij|hoeren|bordeel\w*|ontucht|overspel|concubinaat|dronkenschap|dronkaard\w*|"
        r"dronken|arak\b|kroeg\w*|tapperij|herberg\w*|brandewijn|opium|amfioen|madat)\b",
        re.I,
    ),
    "6_SABUNG_AYAM_JUDI": re.compile(
        r"\b(hanen\s*gevecht\w*|hanen\s*vecht\w*|haanen\s*vecht\w*|vecht\s*haan\w*|sabong|saboeng|"
        r"dobbel\w*|speelhu[ijy]s|topbaan|kaartspel|tuijschen|hanen\s*pacht|dobbel\s*pacht|"
        r"haan\b|haanen\b|speelen\s+met\s+haanen)\b",
        re.I,
    ),
    "7_PENYERAHAN_TANAH_KONTRAK": re.compile(
        r"\b(acte\s+van\s+opdragt|acte\s+van\s+opdracht|opdragt\s+van\s+de\s+negor|cessie|"
        r"afstand\s+van|overdragt|eigendom\s+van|gronden|erf\b|pagger\w*|mijnaandeel|aandeel\w*|"
        r"120\s+mijnen|verdrag|contract\w*|recognitie|landraad\s+van\s+(?:sillida|zilida))\b",
        re.I,
    ),
}


def find_testamenten_dir() -> Path | None:
    for cand in (
        ROOT / "docs/HTR_Testamenten_TXT",
        ROOT / "docs/HTR results Testamenten TXT",
        ROOT / "docs/Testamenten",
    ):
        if cand.exists():
            return cand
    for p in (ROOT / "docs").glob("*estament*"):
        if p.is_dir():
            return p
    return None


def clean_snip(text: str, pos: int, radius: int = 260) -> str:
    s = max(0, pos - radius)
    e = min(len(text), pos + radius)
    return re.sub(r"\s+", " ", text[s:e]).strip()


def infer_year(text: str, hint: int | None = None) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(text)]
    return Counter(ys).most_common(1)[0][0] if ys else hint


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    records: list[dict] = []
    domain_counts = Counter()
    domain_samples: dict[str, list[dict]] = defaultdict(list)

    # 1. Scan 108 Westkust OBP HTR ZIPs (Salido & Poulo Chinco focused)
    zips = sorted(
        zp for zp in HTR_ZIP_DIR.glob("*.zip")
        if zp.stem.startswith("85") or zp.stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}
    )
    print(f"1. Scanning {len(zips)} Westkust HTR ZIPs for 7 social/land domains (Salido & Cingkuk)...")
    for zp in zips:
        inv = zp.stem
        try:
            with zipfile.ZipFile(zp) as zf:
                txts = sorted([n for n in zf.namelist() if n.endswith(".txt")])
                sample_ys = []
                for n in txts[:8]:
                    sample_ys.extend(int(y) for y in YEAR_RE.findall(zf.read(n).decode("utf-8", errors="replace")[:500]))
                inv_y = Counter(sample_ys).most_common(1)[0][0] if sample_ys else None

                for n in txts:
                    txt = zf.read(n).decode("utf-8", errors="replace")
                    if not SALIDO_CHINCO_RE.search(txt):
                        continue
                    folio = Path(n).stem
                    yr = infer_year(txt, inv_y)
                    for dom, pat in DOMAINS.items():
                        m = pat.search(txt)
                        if not m:
                            continue
                        # Extra precision: for 6_SABUNG_AYAM_JUDI, verify not surname "de Haan"
                        if dom == "6_SABUNG_AYAM_JUDI" and re.search(r"\bde\s+haan\b", clean_snip(txt, m.start(), 60), re.I):
                            # Check if there is any non-"de haan" match
                            other = [mm for mm in pat.finditer(txt) if not re.search(r"\bde\s+haan\b", clean_snip(txt, mm.start(), 40), re.I)]
                            if not other:
                                continue
                            m = other[0]
                        snip = clean_snip(txt, m.start(), 260)
                        if not SALIDO_CHINCO_RE.search(snip) and dom in ("1_PEGAWAI_MONSTERROL", "4_DAUR_HIDUP_MORTALITAS"):
                            # Keep tight locality for high-volume domains
                            continue
                        matched_terms = sorted({mm.group(0).lower() for mm in pat.finditer(snip)})[:8]
                        domain_counts[dom] += 1
                        rec = {
                            "domain": dom,
                            "year": yr,
                            "corpus": "VOC_OBP_HTR",
                            "locator": folio,
                            "matched_terms": matched_terms,
                            "excerpt": snip,
                            "epistemic_status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                        }
                        if len(domain_samples[dom]) < 45:
                            doc = nlp(snip[:900])
                            rec["spacy_persons"] = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL", "INDIGENOUS_TITLE")})[:8]
                            domain_samples[dom].append(rec)
                        records.append(rec)
        except zipfile.BadZipFile:
            continue

    # 2. Scan Printed Corpora (DR, GM, CD, Plakaatboek)
    printed_dirs = [
        ("DR", ROOT / "docs/DR"),
        ("GM", ROOT / "docs/GM"),
        ("CD", ROOT / "docs/CD"),
        ("PLAKAATBOEK", ROOT / "docs/Plakaatboek"),
    ]
    print("2. Scanning Printed VOC Corpora (DR, GM, CD, Plakaatboek)...")
    for cname, cdir in printed_dirs:
        if not cdir.exists():
            continue
        for fp in sorted(cdir.glob("*.md")):
            txt = fp.read_text(encoding="utf-8", errors="replace")
            f_ys = [int(y) for y in YEAR_RE.findall(fp.name)]
            cur_yr = f_ys[0] if f_ys else None
            offset = 0
            for para in re.split(r"\n\s*\n", txt):
                p_clean = re.sub(r"\s+", " ", para).strip()
                lno = txt.count("\n", 0, offset) + 1
                offset += len(para) + 2
                ym = YEAR_RE.search(p_clean)
                if ym:
                    cur_yr = int(ym.group(1))
                # Use Salido/Chinco for most domains, allow Westkust broad for Sabung Ayam / Lokalisasi / Plakaatboek
                loc_ok = bool(SALIDO_CHINCO_RE.search(p_clean)) or (cname == "PLAKAATBOEK" and bool(WESTKUST_BROAD_RE.search(p_clean)))
                if not loc_ok:
                    continue
                for dom, pat in DOMAINS.items():
                    m = pat.search(p_clean)
                    if not m:
                        continue
                    if dom == "6_SABUNG_AYAM_JUDI" and re.search(r"\bde\s+haan\b", clean_snip(p_clean, m.start(), 60), re.I):
                        other = [mm for mm in pat.finditer(p_clean) if not re.search(r"\bde\s+haan\b", clean_snip(p_clean, mm.start(), 40), re.I)]
                        if not other:
                            continue
                        m = other[0]
                    matched_terms = sorted({mm.group(0).lower() for mm in pat.finditer(p_clean)})[:8]
                    domain_counts[dom] += 1
                    rec = {
                        "domain": dom,
                        "year": cur_yr,
                        "corpus": cname,
                        "locator": f"{fp.name}:L{lno}",
                        "matched_terms": matched_terms,
                        "excerpt": p_clean[:520],
                        "epistemic_status": "KORPUS_CETAK",
                    }
                    if len(domain_samples[dom]) < 70:
                        doc = nlp(p_clean[:900])
                        rec["spacy_persons"] = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL", "INDIGENOUS_TITLE")})[:8]
                        domain_samples[dom].append(rec)
                    records.append(rec)

    # 3. Scan Testamenten ZIPs if present
    tdir = find_testamenten_dir()
    test_hits = 0
    if tdir:
        print(f"3. Scanning Testamenten HTR in {tdir.name}...")
        for zp in sorted(tdir.glob("*.zip")):
            try:
                with zipfile.ZipFile(zp) as zf:
                    for n in zf.namelist():
                        if not n.endswith(".txt"):
                            continue
                        txt = zf.read(n).decode("utf-8", errors="replace")
                        if SALIDO_CHINCO_RE.search(txt):
                            test_hits += 1
                            yr = infer_year(txt)
                            snip = clean_snip(txt, SALIDO_CHINCO_RE.search(txt).start(), 260)
                            doc = nlp(snip[:900])
                            rec = {
                                "domain": "4_DAUR_HIDUP_MORTALITAS",
                                "year": yr,
                                "corpus": "VOC_TESTAMENTEN_HTR",
                                "locator": Path(n).stem,
                                "matched_terms": ["testament", "salido/chinco"],
                                "spacy_persons": sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")})[:8],
                                "excerpt": snip,
                                "epistemic_status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                            }
                            domain_counts["4_DAUR_HIDUP_MORTALITAS"] += 1
                            domain_samples["4_DAUR_HIDUP_MORTALITAS"].append(rec)
                            records.append(rec)
            except zipfile.BadZipFile:
                continue

    # Write flat CSV (curated samples + all printed + top HTR per domain, sorted)
    records.sort(key=lambda r: (r["domain"], r["year"] or 9999, r["corpus"], r["locator"]))
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["domain", "year", "corpus", "locator", "matched_terms", "spacy_persons", "excerpt", "epistemic_status"])
        for dom in sorted(DOMAINS):
            for r in domain_samples[dom]:
                w.writerow([
                    r["domain"], r["year"], r["corpus"], r["locator"],
                    "; ".join(r["matched_terms"]), "; ".join(r.get("spacy_persons", [])),
                    r["excerpt"][:350], r["epistemic_status"],
                ])

    summary = {
        "total_records_matched": len(records),
        "testamenten_salido_chinco_hits": test_hits,
        "counts_by_domain": dict(sorted(domain_counts.items())),
        "counts_by_corpus": dict(Counter(r["corpus"] for r in records)),
        "samples_by_domain": {k: v for k, v in sorted(domain_samples.items())},
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "total_records_matched": summary["total_records_matched"],
        "testamenten_salido_chinco_hits": test_hits,
        "counts_by_domain": summary["counts_by_domain"],
        "counts_by_corpus": summary["counts_by_corpus"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
