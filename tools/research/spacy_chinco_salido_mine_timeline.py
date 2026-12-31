#!/usr/bin/env python3
"""spaCy + Pattern Miner: Year-by-Year Opperhoofden of Poulo Chinco (1681–1780)
and Salido Gold Mine Leadership, Workforce, Mining Council (Bergraad), and Operations.
Runs in isolated .venv-nlp (spacy 3.8.21 + nl_core_news_lg + VOC EntityRuler).
All outputs strictly tagged HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW.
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
REGEN_SWEEP_JSON = ROOT / "data/research/regen_swk/regen_htr_sweep.json"
OUT_JSON = ROOT / "data/research/spacy_chinco_salido_mine_timeline.json"
OUT_CSV = ROOT / "data/research/spacy_chinco_salido_mine_roster.csv"

YEAR_RE = re.compile(r"\b(16[789]\d|17[0-8]\d)\b")
CHINCO_RE = re.compile(r"\b(poulo\s*chinco|p[=.:, ]*lo\s*chinco|p[.:, ]*chinco|chincos?|cingkuk|soulo\s*ch?nico|toulo\s*chinco)\b", re.I)
SALIDO_MINE_RE = re.compile(
    r"\b(sillida\w*|salido\w*|zilida\w*|goud\s*mijn\w*|mijnen|bergwer[ck]\w*|bergmeester\w*|"
    r"bergofficier\w*|bergraad|bergraed|mijnwer[ck]\w*|bergslaa?v\w*|stampmolen|smelthu[ijy]s|"
    r"assayeur|essaijeur|steiger|erts|ertsen|goud\s*erts|zilver\s*erts|hoofd\s+deser\s+m[ijy]+n\w*|"
    r"hoofd\s+der\s+m[ijy]+n\w*|directeur\s+der\s+m[ijy]+n\w*)\b",
    re.I,
)

# Targeted extraction regexes
OPPERHOOFD_SIG_RE = re.compile(
    r"(?:was\s+gete(?:e)?ken[dt]|getekend|get=d)\s*[:/]*\s*([A-Z][A-Za-z.,:\s'=-]{3,65}?)\s*(?:/:|\(:|in\s+margine)",
    re.I,
)
OPPERHOOFD_ROLE_RE = re.compile(
    r"(?:opperhoof[dt]|resident|gezaghebber)\s+(?:van|op|ten\s+comptoir(?:e)?|aldaar|des\s+eijland\w*)\s*"
    r"(?:poulo\s*chinco|p[.: ]*chinco|chinco|chincos)?[, ]{0,6}([A-Z][a-zA-Z.\s'-]{3,45})",
    re.I,
)
MINE_HEAD_RE = re.compile(
    r"([A-Z][a-zA-Z.\s'-]{2,40}?)\s*(?:,?\s*(?:coopman|koopman|onderkoopman|ondercoopman|opperbergmeester|bergmeester|directeur|hoofd|hooft|tweede|opziender|oppermeester|steiger|assayeur|essaijeur)\s+"
    r"(?:en\s+)?(?:hoofd|hooft|directeur|tweede|meester|officier)?\s*(?:deser|der|van\s+de|in\s+de)?\s*(?:goud\s*)?m[ijy]+n\w*|"
    r"(?:opper)?bergmeester\b)",
    re.I,
)
WORKFORCE_RE = re.compile(
    r"\b(\d{1,4}|eenige|verscheijde|twee|drie|vier|vijf|ses|zes|seven|agt|tien|twintig|dertig|veertig|vijftig|honderd\w*)\s+"
    r"(?:stux\s+|koppen\s+|man\s+|personen\s+)?"
    r"(slaven|slaaven|lijfeigen\w*|mijnwer[ck]\w*|bergwer[ck]\w*|bergofficier\w*|huurling\w*|koelies?|europees\w*|soldaat\w*|soldaten|militairen|mandoors?|krijgers|werklieden|arbeiders|timmerlieden|smeden)\b",
    re.I,
)
COUNCIL_RE = re.compile(
    r"\b(bergraad|bergraed|mijnraad|landraad\s+van\s+(?:sillida|zilida|salido)|(?:sillida|zilida)se\s+landraad|"
    r"bergofficier\w*|berg\s+collegie|panglima\s+(?:en\s+landraad\s+)?(?:van|te)\s+(?:sillida|zilida|salido))\b",
    re.I,
)
ACTIVITY_RE = re.compile(
    r"\b(erts|gouderts|zilvererts|staven\s+goud|stofgoud|stampmolen|watermolen|smelthu[ijy]s|smelten|essaij|assay|"
    r"schacht|galerij|kuil|ader|gang|mijnwerk\w*|mijnen\s+verlaat\w*|liquideer\w*|afschrijv\w*|opgedrost|gevlugt|ziek\w*|overleeden)\b",
    re.I,
)


def get_target_zips() -> list[Path]:
    zips_set: set[str] = set()
    if REGEN_SWEEP_JSON.exists():
        data = json.loads(REGEN_SWEEP_JSON.read_text(encoding="utf-8"))
        for inv in data.get("inventories_scanned", []):
            zips_set.add(str(inv))
        for row in data.get("per_inventory", []):
            if row.get("inv"):
                zips_set.add(str(row["inv"]))
    for zp in HTR_ZIP_DIR.glob("*.zip"):
        stem = zp.stem
        if stem.startswith("85") or stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}:
            zips_set.add(stem)
    return [HTR_ZIP_DIR / f"{inv}.zip" for inv in sorted(zips_set) if (HTR_ZIP_DIR / f"{inv}.zip").exists()]


def clean_snip(text: str, pos: int, radius: int = 240) -> str:
    s = max(0, pos - radius)
    e = min(len(text), pos + radius)
    return re.sub(r"\s+", " ", text[s:e]).strip()


def infer_year(text: str, inv_year_hint: int | None = None) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(text)]
    if not ys:
        return inv_year_hint
    # Prefer most frequent year in folio (or median)
    return Counter(ys).most_common(1)[0][0]


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    target_zips = get_target_zips()
    print(f"Scanning {len(target_zips)} Westkust HTR ZIPs with spaCy nl_core_news_lg + EntityRuler...")

    chinco_heads = []
    mine_heads = []
    workforce_records = []
    council_records = []
    activity_by_decade = defaultdict(Counter)
    inv_years = {}

    for zp in target_zips:
        inv = zp.stem
        try:
            with zipfile.ZipFile(zp) as zf:
                txts = sorted([n for n in zf.namelist() if n.endswith(".txt")])
                # Quick inventory year hint from first 10 folios
                sample_years = []
                for n in txts[:10]:
                    t0 = zf.read(n).decode("utf-8", errors="replace")
                    sample_years.extend(int(y) for y in YEAR_RE.findall(t0[:600]))
                inv_y = Counter(sample_years).most_common(1)[0][0] if sample_years else None
                inv_years[inv] = inv_y

                for n in txts:
                    txt = zf.read(n).decode("utf-8", errors="replace")
                    has_chinco = bool(CHINCO_RE.search(txt))
                    has_mine = bool(SALIDO_MINE_RE.search(txt))
                    if not (has_chinco or has_mine):
                        continue

                    folio = Path(n).stem
                    yr = infer_year(txt, inv_y)

                    # 1. Opperhoofd Poulo Chinco signatures / mentions
                    if has_chinco:
                        for m in OPPERHOOFD_SIG_RE.finditer(txt):
                            snip = clean_snip(txt, m.start(), 220)
                            if CHINCO_RE.search(snip):
                                raw_name = re.sub(r"\s+", " ", m.group(1)).strip(" :;/.,-")
                                if 3 <= len(raw_name) <= 65:
                                    doc = nlp(snip[:800])
                                    persons = [e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")][:5]
                                    chinco_heads.append({
                                        "year": yr,
                                        "inv": inv,
                                        "folio": folio,
                                        "raw_signature": raw_name,
                                        "spacy_persons": persons,
                                        "snippet": snip,
                                        "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                                    })
                        # Also catch "Chincos opperhoofd <Name>"
                        for m in re.finditer(r"chincos?\s+opperhoof[dt]\s+([A-Z][a-zA-Z.\s'-]{3,40})", txt, re.I):
                            snip = clean_snip(txt, m.start(), 200)
                            chinco_heads.append({
                                "year": yr,
                                "inv": inv,
                                "folio": folio,
                                "raw_signature": m.group(1).strip(" ,.;:/"),
                                "spacy_persons": [m.group(1).strip(" ,.;:/")],
                                "snippet": snip,
                                "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                            })

                    # 2. Salido Mine Head / Bergmeester / Bergofficiers
                    if has_mine:
                        for m in MINE_HEAD_RE.finditer(txt):
                            snip = clean_snip(txt, m.start(), 240)
                            doc = nlp(snip[:800])
                            persons = [e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")][:5]
                            mine_heads.append({
                                "year": yr,
                                "inv": inv,
                                "folio": folio,
                                "match": re.sub(r"\s+", " ", m.group(0)).strip()[:90],
                                "spacy_persons": persons,
                                "snippet": snip,
                                "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                            })

                        # 3. Mine Workforce counts (must co-occur with mijn/berg/sillida/salido in local window)
                        for m in WORKFORCE_RE.finditer(txt):
                            snip = clean_snip(txt, m.start(), 220)
                            if re.search(r"m[ijy]+n\w*|bergwer[ck]\w*|bergofficier|sillida|salido|zilida", snip, re.I):
                                workforce_records.append({
                                    "year": yr,
                                    "inv": inv,
                                    "folio": folio,
                                    "qty": m.group(1),
                                    "category": m.group(2).lower(),
                                    "snippet": snip,
                                    "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                                })

                        # 4. Mining Council (Bergraad) & Salido Landraad
                        for m in COUNCIL_RE.finditer(txt):
                            snip = clean_snip(txt, m.start(), 240)
                            council_records.append({
                                "year": yr,
                                "inv": inv,
                                "folio": folio,
                                "council_term": m.group(1).lower(),
                                "snippet": snip,
                                "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                            })

                        # 5. Mine Activity decade profile
                        if yr and re.search(r"m[ijy]+n\w*|bergwer[ck]\w*|bergmeester|stampmolen|erts", txt, re.I):
                            dec = f"{(yr // 10) * 10}s"
                            for am in ACTIVITY_RE.finditer(txt):
                                activity_by_decade[dec][am.group(1).lower()] += 1
        except zipfile.BadZipFile:
            continue

    # Deduplicate & sort chronologically
    chinco_heads.sort(key=lambda x: (x["year"] or 9999, x["inv"], x["folio"]))
    mine_heads.sort(key=lambda x: (x["year"] or 9999, x["inv"], x["folio"]))
    workforce_records.sort(key=lambda x: (x["year"] or 9999, x["inv"], x["folio"]))
    council_records.sort(key=lambda x: (x["year"] or 9999, x["inv"], x["folio"]))

    # Write CSV roster (Chinco heads + Mine heads + Councils)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "year", "inv", "folio", "extracted_name_or_term", "spacy_persons", "snippet", "epistemic_status"])
        for r in chinco_heads:
            w.writerow(["CHINCO_OPPERHOOFD", r["year"], r["inv"], r["folio"], r["raw_signature"], "; ".join(r["spacy_persons"]), r["snippet"][:300], r["status"]])
        for r in mine_heads:
            w.writerow(["SALIDO_MINE_HEAD", r["year"], r["inv"], r["folio"], r["match"], "; ".join(r["spacy_persons"]), r["snippet"][:300], r["status"]])
        for r in council_records:
            w.writerow(["MINE_OR_SALIDO_COUNCIL", r["year"], r["inv"], r["folio"], r["council_term"], "", r["snippet"][:300], r["status"]])

    summary = {
        "zips_scanned": len(target_zips),
        "chinco_head_hits": len(chinco_heads),
        "mine_head_hits": len(mine_heads),
        "workforce_hits": len(workforce_records),
        "council_hits": len(council_records),
        "council_terms_top": Counter(r["council_term"] for r in council_records).most_common(15),
        "workforce_categories_top": Counter(r["category"] for r in workforce_records).most_common(15),
        "activity_by_decade": {k: dict(v.most_common(10)) for k, v in sorted(activity_by_decade.items())},
        "chinco_heads": chinco_heads,
        "mine_heads": mine_heads,
        "workforce_records": workforce_records[:250],
        "council_records": council_records[:200],
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        k: summary[k] for k in (
            "zips_scanned", "chinco_head_hits", "mine_head_hits",
            "workforce_hits", "council_hits", "council_terms_top",
            "workforce_categories_top", "activity_by_decade"
        )
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
