#!/usr/bin/env python3
"""Systematic Miner for Raad van Justitie Padang (1681–1781) across 108 Westkust VOC OBP HTR ZIPs.
Extracts:
  - Crimineele & Civiele Rollen, Sententien, Tortuur, Fiscaal requisitions
  - Crime categories (murder, slavery/runaway, VOC corruption/smuggling, military/desertion, moral/sexuality, political resistance)
  - Punishments (execution/strop/galg, tortuur, spitsgaarden, geesselen, kettinggang, banishment, suspension/fines)
  - spaCy-extracted defendants, victims, and ethnic/status markers
Strictly tagged HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW.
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

OBP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/raad_van_justitie_padang_1681_1781.json"
OUT_CSV = ROOT / "data/research/raad_van_justitie_padang_cases.csv"
OUT_TXT = ROOT / "data/research/htr_extracts/HTR_RAAD_VAN_JUSTITIE_PADANG_HIGHLIGHTS.txt"

RVJ_RE = re.compile(
    r"\b(raad\s+van\s+justitie|raade\s+van\s+justitie|raed\s+van\s+justitie|"
    r"crimineele\s+rol\w*|criminele\s+rol\w*|crimineel\w*\s+proces\w*|"
    r"sententie\w*|in\s+judicio|pijnbank|tortuur|ter\s+executie\s+gesteld|"
    r"spitsgaard\w*|spitsgarde|gecondemneer\w*|in\s+de\s+ketting|fiscaal|fiscael)\b",
    re.I,
)
WESTKUST_RE = re.compile(
    r"\b(padang\w*|sillida\w*|salido\w*|zilida\w*|chinco\w*|cingkuk|priaman|baros|indrap[ou]+ra|adjerhadja|westkust|westcust)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(16[789]\d|17[0-8]\d)\b")

CRIME_CATS = {
    "PEMBUNUHAN_KEKERASAN": re.compile(r"\b(moord\w*|doodslag|ombreng\w*|dood\s+geschoot\w*|ter\s+dood|verwond\w*|geslagen|geweld\w*|vergiftig\w*)\b", re.I),
    "PERBUDAKAN_PELARIAN": re.compile(r"\b(slaaf|slaven|slavinne?\w*|lijfeigen\w*|menschenroof|steelen\s+van\s+slaven|wegloopen|opgedrost)\b", re.I),
    "KORUPSI_PENYELUNDUPAN_PENCURIAN": re.compile(r"\b(diefstal|gestoolen|inbraak|smokkel\w*|sluijk\w*|fraude|malversat\w*|tekort|verduister\w*)\b", re.I),
    "DISIPLIN_MILITER_DESERSI": re.compile(r"\b(desert\w*|opposeer\w*|wangedrag|dronken\w*|dobbel\w*|insubordinat\w*|soldaat|sergeant|matroos)\b", re.I),
    "MORAL_SEKS_RUMAHTANGGA": re.compile(r"\b(overspel|ontucht|bij[sz]it|concubin\w*|verkracht\w*|schaak\w*|eerloo[sz]\w*\s+conduit\w*|sodom\w*|ondertrouw)\b", re.I),
    "POLITIK_RESISTENSI_LOKAL": re.compile(r"\b(rebell\w*|verraad\w*|verrader\w*|schelm\w*|opstand|aanslag|vijand\w*)\b", re.I),
}

PUNISH_CATS = {
    "HUKUMAN_MATI": re.compile(r"\b(ter\s+dood|strop|galg|paal|geexecuteer\w*|onthoofd\w*|radbrak\w*|geworgd)\b", re.I),
    "TORTUUR_PIJNBANK": re.compile(r"\b(tortuur|pijnbank|scherper\s+examen)\b", re.I),
    "SPITSGAARDEN_CAMBUK": re.compile(r"\b(spitsgaard\w*|spitsgarde|geess?el\w*|brandmerk\w*|kaak)\b", re.I),
    "RANTAI_KETTINGGANG": re.compile(r"\b(in\s+de\s+ketting|kettinggang|ketting\s+geklonken|arbeid\s+aan\s+de\s+gemeene\s+werken)\b", re.I),
    "PEMBUANGAN_EXILE": re.compile(r"\b(verbann\w*|bannissement|verzend\w*\s+na(?:er)?\s+batavia|banda|ceylon|caap|edam|robbeneiland)\b", re.I),
    "SKORS_DENDA_POTONG_GAJI": re.compile(r"\b(gesuspendeer\w*|verbeurte\s+van\s+.*maandgeld|boete|deporteer\w*|gedeporteerd|ontslagen)\b", re.I),
}

ETHNIC_RE = re.compile(
    r"\b(europee\w*|nederlander|duijtser|soldaat|bergwerker|mardijker\w*|maleijd\w*|manicab\w*|"
    r"boeginee\w*|macassaar\w*|balij\w*|bengaal\w*|bengala|nias\w*|chinee\w*|batonees|javaan\w*|madagascar\w*)\b",
    re.I,
)


def snip(txt: str, pos: int, r: int = 300) -> str:
    return re.sub(r"\s+", " ", txt[max(0, pos - r) : min(len(txt), pos + r)]).strip()


def infer_year(txt: str, hint: int | None = None) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(txt)]
    return Counter(ys).most_common(1)[0][0] if ys else hint


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    zips = sorted(
        zp for zp in OBP_DIR.glob("*.zip")
        if zp.stem.startswith("85") or zp.stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}
    )
    print(f"Scanning {len(zips)} Westkust OBP HTR ZIPs for Raad van Justitie Padang...")

    cases = []
    crime_counts = Counter()
    punish_counts = Counter()
    ethnic_counts = Counter()
    by_decade = Counter()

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
                    txt = zf.read(n).decode("utf-8", errors="replace").strip()
                    m = RVJ_RE.search(txt)
                    if not (m and WESTKUST_RE.search(txt)):
                        continue
                    folio = Path(n).stem
                    yr = infer_year(txt, inv_y)
                    s = snip(txt, m.start(), 320)

                    crimes = [k for k, p in CRIME_CATS.items() if p.search(s)]
                    punishes = [k for k, p in PUNISH_CATS.items() if p.search(s)]
                    ethnics = sorted({em.group(0).lower() for em in ETHNIC_RE.finditer(s)})[:6]

                    # Score richness: prefer actual sentences/cases over bare cover-sheet mentions
                    richness = len(crimes) * 2 + len(punishes) * 3 + (1 if ethnics else 0)
                    for c in crimes:
                        crime_counts[c] += 1
                    for p in punishes:
                        punish_counts[p] += 1
                    for e in ethnics:
                        ethnic_counts[e] += 1
                    if yr and 1680 <= yr <= 1785:
                        by_decade[f"{(yr // 10) * 10}s"] += 1

                    persons = []
                    if richness >= 4:
                        doc = nlp(s[:900])
                        persons = sorted({ent.text.strip() for ent in doc.ents if ent.label_ in ("PERSON", "VOC_OFFICIAL", "INDIGENOUS_TITLE")})[:6]

                    cases.append({
                        "year": yr,
                        "inv": inv,
                        "folio": folio,
                        "trigger": m.group(0).lower(),
                        "richness": richness,
                        "crimes": crimes,
                        "punishments": punishes,
                        "ethnic_status": ethnics,
                        "spacy_persons": persons,
                        "excerpt": s,
                        "full_text": txt if richness >= 6 else "",
                        "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                    })
        except zipfile.BadZipFile:
            continue

    cases.sort(key=lambda x: (-x["richness"], x["year"] or 9999, x["folio"]))

    # Write flat CSV (all cases with richness >= 2)
    filtered = [c for c in cases if c["richness"] >= 2]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "inv", "folio", "richness", "crimes", "punishments", "ethnic_status", "spacy_persons", "excerpt", "epistemic_status"])
        for c in sorted(filtered, key=lambda x: (x["year"] or 9999, x["folio"])):
            w.writerow([
                c["year"], c["inv"], c["folio"], c["richness"],
                "; ".join(c["crimes"]), "; ".join(c["punishments"]),
                "; ".join(c["ethnic_status"]), "; ".join(c["spacy_persons"]),
                c["excerpt"][:350], c["status"],
            ])

    # Write top 40 verbatim high-richness folios to dossier TXT
    txt_lines = [
        "=== EKSTRAK HTR VOC: BERKAS PERKARA & VONIS RAAD VAN JUSTITIE PADANG (1681–1781) ===",
        "Sumber: NL-HaNA 1.04.02 (108 inventaris Westkust OBP HTR)",
        "Status Epistemik: HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
        "",
    ]
    for c in [x for x in cases if x["full_text"]][:40]:
        txt_lines.append(f"\n{'='*84}\n[{c['year']}] {c['folio']} | crimes={c['crimes']} | punish={c['punishments']}\n{'='*84}")
        txt_lines.append(c["full_text"])
    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text("\n".join(txt_lines), encoding="utf-8")

    summary = {
        "total_rvj_folios": len(cases),
        "substantive_cases_richness_ge2": len(filtered),
        "by_decade": dict(sorted(by_decade.items())),
        "crime_counts": dict(crime_counts.most_common()),
        "punishment_counts": dict(punish_counts.most_common()),
        "ethnic_status_top": ethnic_counts.most_common(15),
        "top_cases": [{k: v for k, v in c.items() if k != "full_text"} for c in cases[:60]],
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        k: summary[k] for k in (
            "total_rvj_folios", "substantive_cases_richness_ge2", "by_decade",
            "crime_counts", "punishment_counts", "ethnic_status_top"
        )
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
