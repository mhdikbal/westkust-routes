#!/usr/bin/env python3
"""Ajudikasi 36 kandidat prosopografi Oost-Indische Testamenten (Tahap B) dengan pagar anti-overclaim."""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[2]
TESTAMENTEN_JSON = ROOT / "data/research/testamenten_sumatra_prosopography.json"
VIZ_DATA_JSON = ROOT / "tools/adat_viz/data/viz_data.json"
ELITES_CSV = ROOT / "data/research/regen_swk/prosopography_elites.csv"
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"

OUT_CSV = ROOT / "data/research/testamenten_36_adjudication_dossier.csv"
OUT_MD = ROOT / "docs/audit-ajudikasi-36-kandidat-testamenten.md"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", (s or "").lower())).strip()


def _extract_year(text: str) -> int | None:
    m = re.search(r"\b(1[67]\d{2})\b", text or "")
    return int(m.group(1)) if m else None


def main() -> None:
    tdata = json.loads(TESTAMENTEN_JSON.read_text(encoding="utf-8"))
    cands = tdata.get("candidate_links") or []

    vz = json.loads(VIZ_DATA_JSON.read_text(encoding="utf-8"))
    holders = vz.get("holders") or []

    with ELITES_CSV.open(encoding="utf-8") as f:
        elites = list(csv.DictReader(f))
    with LINIMASA_CSV.open(encoding="utf-8") as f:
        linimasa = list(csv.DictReader(f))

    # Build searchable reference corpus
    ref_records: list[dict] = []
    for h in holders:
        ref_records.append({
            "src": "RANJI_3D_HOLDER",
            "name": h.get("name") or h.get("label") or "",
            "place": h.get("place") or h.get("region") or "",
            "year": _extract_year(str(h.get("year") or h.get("period") or "")),
            "role": h.get("office") or h.get("title") or "",
        })
    for e in elites:
        ref_records.append({
            "src": "REGEN_ELITE",
            "name": e.get("display_name") or "",
            "place": e.get("polity_zone") or "",
            "year": _extract_year(e.get("period_label") or ""),
            "role": e.get("title_or_role") or "",
        })
    for lr in linimasa:
        act = (lr.get("ruler_actor") or "").strip()
        if act:
            ref_records.append({
                "src": "LINIMASA",
                "name": act,
                "place": lr.get("fort_name") or "",
                "year": _extract_year(lr.get("year") or ""),
                "role": lr.get("event_type") or "",
            })

    adjudicated = []
    for idx, c in enumerate(cands, 1):
        ext_name = c.get("extracted_name") or ""
        t_label = c.get("target_label") or ""
        t_places = [p.upper() for p in (c.get("testament_places") or [])]
        t_year = c.get("testament_year") or _extract_year(t_label)
        base_fuzzy = float(c.get("fuzzy_score") or 0.0)

        ext_n = _norm(ext_name)
        tgt_n = _norm(re.sub(r"\([^)]*\)", "", t_label))

        best_ref = None
        best_score = -1.0
        place_overlap = False
        year_diff = None

        for rr in ref_records:
            rn = _norm(rr["name"])
            if not rn:
                continue
            sc = max(fuzz.token_set_ratio(ext_n, rn), fuzz.token_set_ratio(tgt_n, rn))
            rp_up = (rr["place"] or "").upper()
            p_hit = any(tp in rp_up or rp_up in tp for tp in t_places if tp and rp_up)
            yd = abs(t_year - rr["year"]) if (t_year and rr["year"]) else None
            # Prefer matches with place overlap or close year
            rank_sc = sc + (8.0 if p_hit else 0.0) + (5.0 if (yd is not None and yd <= 25) else 0.0)
            if rank_sc > best_score:
                best_score = rank_sc
                best_ref = rr
                place_overlap = p_hit
                year_diff = yd

        ref_sim = max(
            fuzz.token_set_ratio(ext_n, _norm(best_ref["name"])) if best_ref else 0.0,
            fuzz.token_set_ratio(tgt_n, _norm(best_ref["name"])) if best_ref else 0.0,
        )

        # Strict anti-overclaim classification
        if base_fuzzy >= 92.0 and (place_overlap or ref_sim >= 85.0) and (year_diff is None or year_diff <= 30):
            tier = "HIGH_CONFIDENCE_CANDIDATE"
        elif base_fuzzy >= 82.0 and (ref_sim >= 70.0 or place_overlap):
            tier = "PLAUSIBLE_TEMPORAL_MATCH"
        else:
            tier = "HOMONYM_OR_LOW_CONFIDENCE"

        adjudicated.append({
            "cand_id": f"TEST-CAND-{idx:02d}",
            "testament_inv": c.get("testament_inv") or "",
            "testament_scan": (c.get("testament_scan") or "").replace("\\", "/"),
            "extracted_name": ext_name,
            "testament_places": ";".join(t_places),
            "target_source": c.get("target_source") or "",
            "target_label": t_label,
            "base_fuzzy_score": f"{base_fuzzy:.1f}",
            "best_repo_ref": f"{best_ref['src']}:{best_ref['name']}" if best_ref else "",
            "repo_ref_place": best_ref["place"] if best_ref else "",
            "repo_ref_sim": f"{ref_sim:.1f}",
            "place_overlap": str(place_overlap),
            "year_diff": "" if year_diff is None else str(year_diff),
            "adjudication_tier": tier,
            "epistemic_tier": "HTR_UNCHECKED_PENDING_MANUAL_ADJUDICATION",
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(adjudicated[0].keys()) if adjudicated else []
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(adjudicated)

    counts = Counter(r["adjudication_tier"] for r in adjudicated)
    md_lines = [
        "# Audit Ajudikasi 36 Kandidat Prosopografi *Oost-Indische Testamenten* (Tahap B)",
        "",
        "> **Status Epistemik:** `HTR_UNCHECKED_PENDING_MANUAL_ADJUDICATION` — seluruh 36 entri tetap berstatus kandidat hingga citra pindaian wasiat `NL-HaNA 1.04.02` diperiksa secara visual oleh paleografer. Nol status `CONFIRMED`.",
        "",
        f"- **Total kandidat diaudit:** `{len(adjudicated)}`",
        f"- **`HIGH_CONFIDENCE_CANDIDATE`:** `{counts.get('HIGH_CONFIDENCE_CANDIDATE', 0)}`",
        f"- **`PLAUSIBLE_TEMPORAL_MATCH`:** `{counts.get('PLAUSIBLE_TEMPORAL_MATCH', 0)}`",
        f"- **`HOMONYM_OR_LOW_CONFIDENCE`:** `{counts.get('HOMONYM_OR_LOW_CONFIDENCE', 0)}`",
        "",
        "| ID | Inv | Nama Ekstraksi | Target Repositori | Tempat Wasiat | Skor Fuzzy | Kecocokan Silang (`Ranji`/`Regen`/`Linimasa`) | Klasifikasi |",
        "| :--- | :---: | :--- | :--- | :--- | :---: | :--- | :--- |",
    ]
    for r in adjudicated:
        md_lines.append(
            f"| `{r['cand_id']}` | `{r['testament_inv']}` | {r['extracted_name']} | {r['target_label']} | {r['testament_places']} | {r['base_fuzzy_score']} | {r['best_repo_ref']} (`sim={r['repo_ref_sim']}`) | `{r['adjudication_tier']}` |"
        )
    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Adjudicated {len(adjudicated)} candidates:", dict(counts))


if __name__ == "__main__":
    main()
