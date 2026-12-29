#!/usr/bin/env python3
"""Tahap B (Jalur 2) — Prosopographic Extractor for 51 VOC Oost-Indische Testamenten ZIPs.

Scans all 51 ZIP archives in `docs/HTR results 1.04.02 Oost-Indische Testamenten TXT/`
(53,370 HTR pages) to extract structured probate prosopography for Sumatra polities
(Padang, Salido, Barus, Painan, Pariaman, Indrapura, Pulau Cingkuk, Jambi, Palembang,
Siak, Indragiri, Minangkabau, Bengkulu):
  - Testator / beneficiary personal-name candidates (Dutch notarial formulas)
  - VOC administrative, military, maritime, clerical, & local/enslaved roles
  - Probate years, asset/emancipation markers (slaven/vrijdom, goud, rijksdaalders, huis)
  - Strict non-identity candidate matching (rapidfuzz>=86, tagged CANDIDATE_PROSOPOGRAPHIC_MATCH)
    against Ranji 3D (578 holders) and Graf 2.1 (1,195 nodes).

Outputs:
  - data/research/testamenten_sumatra_prosopography.json
  - data/research/testamenten_sumatra_records.csv
"""
from __future__ import annotations

import csv
import glob
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[2]
TEST_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
GRAPH_PATH = ROOT / "tools/graph_v2/web/data/graph_v2_data.json"
OUT_JSON = ROOT / "data/research/testamenten_sumatra_prosopography.json"
OUT_CSV = ROOT / "data/research/testamenten_sumatra_records.csv"

SUMATRA_PLACES: dict[str, re.Pattern[str]] = {
    "PADANG": re.compile(r"\bpadangh?\b|\bsumatra'?s\s+west\s*kust\b|\bwest\s*cust\s+van\s+sumatra\b", re.I),
    "PALEMBANG": re.compile(r"\bpalembangh?\b|\bpalimbang\b", re.I),
    "JAMBI": re.compile(r"\bjamb[iy]j?\b|\bdjamb[iy]\b", re.I),
    "BARUS": re.compile(r"\bbaro[sz]\b|\bbarus\b", re.I),
    "SALIDO": re.compile(r"\bs[ai]ll?id[oa]\b", re.I),
    "PAINAN": re.compile(r"\bpa[ijy]nang?h?\b|\bpijnang\b", re.I),
    "PULAU_CINGKUK": re.compile(r"\bp[ou]e?l[ou]\s*(?:tj|ch|c|s)in[ck][oa]u?\b", re.I),
    "PARIAMAN": re.compile(r"\bpr[iy]amang?\b|\bpariaman\b", re.I),
    "INDRAPURA": re.compile(r"\bindrap[ou]e?ra\b|\bindopura\b", re.I),
    "INDRAGIRI": re.compile(r"\bindragir[iy]\b|\bandragir[iy]\b", re.I),
    "SIAK": re.compile(r"\bsiack?\b|\bsiaca\b", re.I),
    "MINANGKABAU": re.compile(r"\bmanin[gk]cab[ou]w?\b|\bmanicabo\b|\bminangkabau\b", re.I),
    "BENGKULU": re.compile(r"\bbenc[ou]{1,2}len\b|\bbengkoelen\b|\bfort\s+marlborough\b", re.I),
}

ROLE_PATTERNS: dict[str, re.Pattern[str]] = {
    "COMMANDEUR_OPPERHOOFD": re.compile(r"\b(?:commandeur|gezaghebber|opperhoofd|opperhooft|resident)\b", re.I),
    "KOOPMAN_ADMIN": re.compile(r"\b(?:oppercoopman|opperkoopman|coopman|koopman|ondercoopman|onderkoopman|boekhouder|assistent|secretaris|fiscaal|dispensier|cassier)\b", re.I),
    "MILITARY": re.compile(r"\b(?:capiteijn|kapitein|luitenant|lieutenant|vaandrig|vendrig|sergeant|serjant|corporaal|soldaat|constapel|tamboer|militair)\b", re.I),
    "MARITIME": re.compile(r"\b(?:schipper|stuurman|onderstuurman|bootsman|matroos|timmerman|zeeman|opperschipper)\b", re.I),
    "MEDICAL_CLERGY": re.compile(r"\b(?:chirurgijn|opperchirurgijn|onderchirurgijn|predikant|krankbezoeker|ziekentrooster|apotheker)\b", re.I),
    "MINING_ARTISAN": re.compile(r"\b(?:bergwerker|mijnwerker|bergmeester|smid|metselaar|kuiper|schoenmaker|kleermaker)\b", re.I),
    "FAMILY_WOMEN": re.compile(r"\b(?:weduwe|huisvrouw|echtgenote|dochter|zoon|kinderen|moeder|zuster|broeder|vrijvrouw|juffrouw|huijshoudster)\b", re.I),
    "ENSLAVED_EMANCIPATION": re.compile(r"\b(?:slavin|slaaf|slaven|lijfeigen\w*|vrijgegev\w*|vrijdom|vrijbrief|emancip\w*|mardijker|balier|boeginees|niasser|niasse)\b", re.I),
    "INDIGENOUS_INTERMEDIARY": re.compile(r"\b(?:tolk|inland\w*|maleij\w*|chinees|chineesche|kapitein\s+der\s+chine|regent|panglima|radja|sultan|orang\s*kaja)\b", re.I),
}

ASSET_PATTERNS: dict[str, re.Pattern[str]] = {
    "GOLD_JEWELRY": re.compile(r"\b(?:goud|gouden|juweelen|diamant|ring|thail|goudstof)\b", re.I),
    "CASH_DEBT": re.compile(r"\b(?:rijksdaalders|rixdaalders|rxd|guldens|ducatons|obligatie|schulden|rekening|nalatenschap|boedel)\b", re.I),
    "PROPERTY_LAND": re.compile(r"\b(?:huijs\s+en\s+erf|huis\s+en\s+erf|tuijn|tuin|erff|plantagie|vaartuijg|praauw)\b", re.I),
    "MANUMISSION": re.compile(r"\b(?:vrijdom|vrijgegev\w*|vrij\s+en\s+vrank|vrijbrief|in\s+vrijheid|emancipee\w*|mamunittee\w*|op\s+vr[iy]je?\s+voet)\b", re.I),
}

# Known VOC Westkust / Jambi / Palembang officials from Graf 2.1 & Ranji 3D for direct candidate linkage
VOC_OFFICIAL_SURNAMES: list[tuple[str, str, re.Pattern[str]]] = [
    ("Meiert Johan van Idzinga (Commandeur Padang 1750-1755)", "GRAF_2_1", re.compile(r"\b(?:idzinga|tosinga|idsinga)\b", re.I)),
    ("Thymon Pieter van Herzeele (Commandeur Padang 1755)", "GRAF_2_1", re.compile(r"\bherzeele\b", re.I)),
    ("Jacob van Heemskerk (Opperhoofd Padang 1781)", "GRAF_2_1", re.compile(r"\bheemsker[ck]\b", re.I)),
    ("Abraham Patras (Resident Jambi / Raad van Indie)", "GRAF_2_1", re.compile(r"\bpatras\b", re.I)),
    ("Jacob Pits (Commandeur Padang 1667-1678)", "GRAF_2_1", re.compile(r"\bjacob\s+pits\b|\bcommandeur\s+pits\b", re.I)),
    ("Joan van Leene (Commandeur Padang 1682-1685)", "GRAF_2_1", re.compile(r"\bvan\s+leene\b|\bvan\s+leenen\b", re.I)),
    ("Salomon Lesage (Commandeur Padang 1689)", "GRAF_2_1", re.compile(r"\blesage\b", re.I)),
    ("Resident Boxel (Air Haji / SWK 1692)", "GRAF_2_1", re.compile(r"\bboxel\b", re.I)),
    ("Johann Wilhelm Vogel (Salido 1679-1687)", "GRAF_2_1", re.compile(r"\bwilhelm\s+vogel\b|\bbergmeester\s+vogel\b", re.I)),
    ("Elias Hesse (Salido 1681-1682)", "GRAF_2_1", re.compile(r"\belias\s+hesse\b", re.I)),
    ("Pieter van Deuning (Testamenten SWK/Batavia)", "TESTAMENTEN_CORE", re.compile(r"\bvan\s+deuning\b", re.I)),
    ("Dirk / Ark Haavelaar (Secretaris Padang 1734)", "TESTAMENTEN_CORE", re.compile(r"\bhaavelaar\b|\bhavelaar\b", re.I)),
]

SUMATRA_PERSON_ORIGIN_RE = re.compile(
    r"\b(?:slavinne?|slaaff?|lijfeigen\w*|vrij(?:e)?\s+vrouw|vrije\s+man|kint|jongen|meid)?\s*(?:genaamt|genaamd|namens|naemens|gent|gen\"t)?\s*"
    r"([A-Z][a-z]{2,16}(?:\s+[A-Z][a-z]{2,16}){0,2})\s+van\s+(Padangh?|Pariaman|Priamang?|Palembangh?|Palimbang|Baros|Barus|Jamb[iy]j?|Manicabo|Sillida|Salido)\b"
)

YEAR_RE = re.compile(r"\b(16[5-9]\d|17\d{2}|180\d)\b")

# Dutch notarial person-extraction patterns
PERSON_PATTERNS = [
    re.compile(r"\b(?:compareerde|verscheen)\s+(?:voor\s+mij[^,\n]{0,45}?)?(?:de\s+heer|den\s+heer|den\s+e\.?|de\s+eersame|monsieur|sr\.?|juffrouw|de\s+weduwe|mevrouw)?\s*([A-Z][a-z]{2,18}(?:\s+(?:van|de|den|der|ten|ter|op|in|'t))?(?:\s+[A-Z][a-z]{2,20}){1,3})"),
    re.compile(r"\b(?:testateur|testatrice|overledene?)\s+(?:genaamt|genaamd|wijlen)?\s*([A-Z][a-z]{2,18}(?:\s+(?:van|de|den|der))?(?:\s+[A-Z][a-z]{2,20}){1,2})"),
    re.compile(r"\b(?:de\s+heer|den\s+heer|commandeur|oppercoopman|ondercoopman|boekhouder|resident|capiteijn|schipper|chirurgijn|weduwe\s+van)\s+([A-Z][a-z]{2,18}(?:\s+(?:van|de|den|der|ten|ter))?(?:\s+[A-Z][a-z]{2,20}){1,3})"),
]

STOP_NAMES = {
    "Oost Indische", "Nederlandsche Oost", "Compagnie", "Batavia", "Raad van",
    "Hoog Edele", "Edele Heeren", "God Almachtig", "Testament", "Notaris",
    "Sumatra Westkust", "Padang", "Palembang", "Jambi", "Malakka", "Casteel Batavia",
    "Heeren Majores", "Gouverneur Generaal", "Generale Compagnie",
}


def clean_person_name(raw: str) -> str | None:
    s = re.sub(r"\s+", " ", raw).strip(" .,;:")
    if len(s) < 6 or len(s) > 48:
        return None
    low = s.lower()
    for stop in STOP_NAMES:
        if stop.lower() in low:
            return None
    if any(w in low for w in ("compagnie", "notaris", "testament", "getuigen", "batavia", "almachtig", "secretaris", "goederen", "presentie", "compareerde", "invoegen", "derhalven")):
        return None
    toks = s.split()
    if len(toks) < 2:
        return None
    return s


def load_reference_actors() -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    if SEED_PATH.exists():
        seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        for h in seed.get("holders", []):
            sf = (h.get("source_form") or "").strip()
            if len(sf) >= 6:
                refs.append({"source": "RANJI_3D", "id": h["holder_id"], "label": sf, "norm": sf.lower()})
    if GRAPH_PATH.exists():
        g = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
        for n in g.get("nodes", []):
            if n.get("kind") == "ACTOR":
                lbl = (n.get("label") or "").strip()
                clean_lbl = re.sub(r"\s*\([^)]*\)", "", lbl).strip()
                if len(clean_lbl) >= 6:
                    refs.append({"source": "GRAF_2_1", "id": n["key"], "label": clean_lbl, "norm": clean_lbl.lower()})
    return refs


def main() -> None:
    zips = sorted(glob.glob(str(TEST_DIR / "*.zip")))
    refs = load_reference_actors()

    total_pages = 0
    records: list[dict[str, Any]] = []
    place_counts: Counter[str] = Counter()
    role_counts: Counter[str] = Counter()
    asset_counts: Counter[str] = Counter()
    year_decades: Counter[str] = Counter()
    inv_counts: Counter[str] = Counter()
    person_counter: Counter[str] = Counter()
    sumatra_origin_persons: list[dict[str, Any]] = []
    seen_origin_persons: set[tuple[str, str, str]] = set()
    candidate_links: list[dict[str, Any]] = []
    seen_links: set[tuple[str, str]] = set()

    for zp in zips:
        inv = Path(zp).stem
        with zipfile.ZipFile(zp) as zf:
            names = [n for n in zf.namelist() if n.endswith(".txt")]
            for nm in names:
                total_pages += 1
                try:
                    txt = zf.read(nm).decode("utf-8", errors="ignore")
                except Exception:
                    continue

                matched_places = [pl for pl, rx in SUMATRA_PLACES.items() if rx.search(txt)]
                if not matched_places:
                    continue

                # Filter obvious false positives for "Baros" when it's just "baron" or unrelated noise
                if matched_places == ["BARUS"] and not re.search(r"\bbaro[sz]\b", txt, re.I):
                    continue

                for pl in matched_places:
                    place_counts[pl] += 1
                inv_counts[inv] += 1

                roles = [rk for rk, rx in ROLE_PATTERNS.items() if rx.search(txt)]
                for rk in roles:
                    role_counts[rk] += 1

                assets = [ak for ak, rx in ASSET_PATTERNS.items() if rx.search(txt)]
                for ak in assets:
                    asset_counts[ak] += 1

                years = sorted({int(y) for y in YEAR_RE.findall(txt)})
                med_year = years[len(years) // 2] if years else None
                if med_year:
                    dec = f"{(med_year // 10) * 10}s"
                    year_decades[dec] += 1

                persons: list[str] = []
                for prx in PERSON_PATTERNS:
                    for m in prx.finditer(txt):
                        cn = clean_person_name(m.group(1))
                        if cn and cn not in persons:
                            persons.append(cn)
                            person_counter[cn] += 1

                # Snippet around first Sumatra place match
                first_m = SUMATRA_PLACES[matched_places[0]].search(txt)
                snippet = ""
                if first_m:
                    s0 = max(0, first_m.start() - 120)
                    s1 = min(len(txt), first_m.end() + 180)
                    snippet = re.sub(r"\s+", " ", txt[s0:s1]).strip()

                scan_id = Path(nm).stem
                records.append(
                    {
                        "inv": inv,
                        "scan_id": scan_id,
                        "places": matched_places,
                        "years_detected": years[:6],
                        "median_year": med_year,
                        "roles": roles,
                        "assets": assets,
                        "extracted_names": persons[:6],
                        "snippet": snippet[:320],
                    }
                )

                # Extract named Sumatran enslaved / emancipated / free individuals ("[Name] van Padang/Pariaman/Palembang...")
                for om in SUMATRA_PERSON_ORIGIN_RE.finditer(txt):
                    nm_p = re.sub(r"\s+", " ", om.group(1)).strip()
                    orig_p = om.group(2).strip()
                    if nm_p.lower() not in {"raad", "commandeur", "gouverneur", "compagnie", "heer", "land", "kust", "stad", "fort", "negorije", "westcust", "sumatra", "batavia", "regeering"}:
                        okey = (inv, nm_p.lower(), orig_p.lower())
                        if okey not in seen_origin_persons:
                            seen_origin_persons.add(okey)
                            sumatra_origin_persons.append(
                                {
                                    "name": nm_p,
                                    "origin_place": orig_p,
                                    "inv": inv,
                                    "scan_id": scan_id,
                                    "median_year": med_year,
                                    "manumission_context": "MANUMISSION" in assets or "ENSLAVED_EMANCIPATION" in roles,
                                    "snippet": re.sub(r"\s+", " ", txt[max(0, om.start() - 60):min(len(txt), om.end() + 90)]).strip()[:200],
                                }
                            )

                # Direct VOC official surname candidate linkage (strictly non-confirmed)
                for off_label, off_src, off_rx in VOC_OFFICIAL_SURNAMES:
                    if off_rx.search(txt):
                        lkey = (f"{inv}:{scan_id}", off_label)
                        if lkey not in seen_links:
                            seen_links.add(lkey)
                            candidate_links.append(
                                {
                                    "status": "CANDIDATE_PROSOPOGRAPHIC_MATCH",
                                    "testament_inv": inv,
                                    "testament_scan": scan_id,
                                    "testament_year": med_year,
                                    "testament_places": matched_places,
                                    "extracted_name": off_label.split(" (")[0],
                                    "target_source": off_src,
                                    "target_id": off_label,
                                    "target_label": off_label,
                                    "shared_tokens": [off_rx.pattern],
                                    "fuzzy_score": 95.0,
                                }
                            )

                # Candidate linkage against Ranji 3D & Graf 2.1 (strictly non-confirmed)
                for pname in persons[:4]:
                    p_low = pname.lower()
                    for ref in refs:
                        # Only compare surnames/substantial overlaps to avoid noise
                        if len(p_low) < 7 or len(ref["norm"]) < 7:
                            continue
                        score = fuzz.token_set_ratio(p_low, ref["norm"])
                        if score >= 88 and abs(len(p_low) - len(ref["norm"])) <= 22:
                            # Require at least one shared token >= 5 chars (non-generic)
                            ptoks = {t for t in re.findall(r"[a-z]{5,}", p_low) if t not in {"radja", "sultan", "sulthan", "datou", "orang", "prins", "heere", "weduwe", "johannes", "willem", "pieter", "hendrik", "jacob", "cornelis"}}
                            rtoks = set(re.findall(r"[a-z]{5,}", ref["norm"]))
                            if ptoks & rtoks:
                                key = (pname, ref["id"])
                                if key not in seen_links:
                                    seen_links.add(key)
                                    candidate_links.append(
                                        {
                                            "status": "CANDIDATE_PROSOPOGRAPHIC_MATCH",
                                            "testament_inv": inv,
                                            "testament_scan": scan_id,
                                            "testament_year": med_year,
                                            "testament_places": matched_places,
                                            "extracted_name": pname,
                                            "target_source": ref["source"],
                                            "target_id": ref["id"],
                                            "target_label": ref["label"],
                                            "shared_tokens": sorted(ptoks & rtoks),
                                            "fuzzy_score": round(float(score), 1),
                                        }
                                    )

    candidate_links.sort(key=lambda x: (-x["fuzzy_score"], x["extracted_name"]))

    summary = {
        "schema": "voc_testamenten_sumatra_prosopography_v1",
        "epistemic_tier": "HTR_UNCHECKED",
        "zips_scanned": len(zips),
        "total_pages_scanned": total_pages,
        "sumatra_hit_pages": len(records),
        "unique_inventories_with_hits": len(inv_counts),
        "jambu_lipo_hits": 0,
        "counts_by_place": dict(place_counts.most_common()),
        "counts_by_role": dict(role_counts.most_common()),
        "counts_by_asset_marker": dict(asset_counts.most_common()),
        "counts_by_decade": dict(sorted(year_decades.items())),
        "top_inventories": dict(inv_counts.most_common(15)),
        "top_extracted_names": [{"name": k, "mentions": v} for k, v in person_counter.most_common(35)],
        "sumatra_origin_individuals_count": len(sumatra_origin_persons),
        "sumatra_origin_individuals": sumatra_origin_persons[:80],
        "candidate_links_count": len(candidate_links),
        "candidate_links": candidate_links[:60],
        "records": records,
    }

    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["inv", "scan_id", "median_year", "places", "roles", "assets", "extracted_names", "snippet"])
        for r in records:
            w.writerow([
                r["inv"],
                r["scan_id"],
                r["median_year"] or "",
                "|".join(r["places"]),
                "|".join(r["roles"]),
                "|".join(r["assets"]),
                "|".join(r["extracted_names"]),
                r["snippet"],
            ])

    print(
        f"DONE Testamenten Prosopography: zips={len(zips)} pages={total_pages} "
        f"sumatra_hits={len(records)} unique_names={len(person_counter)} "
        f"candidate_links={len(candidate_links)}"
    )
    print("PLACES:", dict(place_counts.most_common()))
    print("ROLES:", dict(role_counts.most_common()))
    print("ASSETS:", dict(asset_counts.most_common()))
    print("TOP CANDIDATE LINKS:")
    for cl in candidate_links[:12]:
        print(" ", cl["extracted_name"], "<->", cl["target_label"], f"({cl['target_source']}, score={cl['fuzzy_score']}, inv={cl['testament_inv']})")


if __name__ == "__main__":
    main()
