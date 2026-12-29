#!/usr/bin/env python3
"""Full-corpus phonetic + fuzzy HTR scanner for Eastern Darek, Jambu Lipo,
and Sumatra archival-optics asymmetry across all 2,012 Zenodo 11209325 VOC ZIPs.

Epistemic discipline:
- Every hit extracted by this script is tagged `HTR_UNCHECKED` until checked
  against the Nationaal Archief manuscript scan.
- Short or ambiguous tokens (Buo, Koto VII, Rao, Kampar, Indomo, Bandahara)
  are strictly gated by Sumatra-corridor residency and/or local context anchors
  plus explicit false-positive rejectors (Chinese Sitiong, Dutch boea/rauw, etc.).
- Multi-core execution via ProcessPoolExecutor keeps full 2,012-ZIP sweeps under ~60s.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz

DEFAULT_ZIP_DIR = Path("docs/HTR results VOC TXT")
DEFAULT_OUT_JSON = Path("data/research/eastern_darek_htr_2012_scan.json")

# ---------------------------------------------------------------------------
# 1. VOC Residency Classification Signatures (per ZIP)
# ---------------------------------------------------------------------------
RESIDENCY_PATTERNS: dict[str, re.Pattern[str]] = {
    "PADANG_WESTKUST": re.compile(
        r"\b(?:sumatra'?s\s+west[ck]ust|west[ck]ust\s+van\s+sumatra|"
        r"padangh?|priaman|baros|sillida|salido|painan|pijnang|"
        r"indrapoera|indrapura|ayer\s*bangis|ticou?|tiko|poelo\s*chinco|poeloe?\s*tjinko)\b",
        re.IGNORECASE,
    ),
    "JAMBI": re.compile(
        r"\b(?:jamb[iy]e?|djamb[iy]e?|batang\s*har[iy]e?|moeara\s*jamb[iy]|"
        r"pang[ie]ran\s+(?:ratou?|depatt?[iy])\b)",
        re.IGNORECASE,
    ),
    "PALEMBANG": re.compile(
        r"\b(?:palembangh?|pallembangh?|palimbangs?|bancka|banca\s+tin)\b",
        re.IGNORECASE,
    ),
    "MALAKA_SIAK_INDRAGIRI": re.compile(
        r"\b(?:malacc?a|malack?a|siack?|siak|andragir[iy]e?|indragir[iy]e?|"
        r"kampar|campar|patapahan|pattapahan|johore?|ling[iy]|rembau|nanning)\b",
        re.IGNORECASE,
    ),
}

OTHER_VOC_RESIDENCY_RE = re.compile(
    r"\b(?:ceijlon|ceylon|colombo|galle|jaffna|trincomal|coromandel|nagapatnam|"
    r"paliacatt?a|bengale|houglij|cassimbazar|suratt?e|persia|gamron|malabaar|"
    r"cochin|macassar|amboina|banda|ternate|desima|nagasaki|caab\s+de\s+goede|"
    r"bantam|cheribon|semarang|samarang|mataram|kartasoera|soerabaja|timor)\b",
    re.IGNORECASE,
)

SUMATRA_ANCHOR_RE = re.compile(
    r"\b(?:sumatra|west[ck]ust|padang|priaman|baros|sillida|salido|painan|pijnang|"
    r"indrapoera|indrapura|pag+er[ou]e?[ijy]+ong|pagar[ou]e?[ijy]+ong|"
    r"menangkab|minangkab|soeroeass?o|sourouass?a|song[iy]\s*tar+a[pb]|"
    r"jamb[iy]|djamb[iy]|palembang|andragir[iy]|indragir[iy]|siack?|kampar|campar|"
    r"batang\s*har[iy]|kuantan|quantan|malacc?a|rad[ij]a|sultan|zulthan|keij?ser)\b",
    re.IGNORECASE,
)

YEAR_RE = re.compile(r"\b(16[6-9]\d|17\d\d|18[0-1]\d)\b")

# False-positive rejectors (applied to the ±80 char window around a match)
FP_SITIONG_RE = re.compile(
    r"\b(?:pan\s*sitiong|chinees|chineesen|chin\.|boedelm|kapitein\s+der\s+chine|batavia)\b",
    re.IGNORECASE,
)
FP_BOEA_RE = re.compile(
    r"\b(?:sapoeloe\s*boea|trincomal|trinquenam|ceijlon|ceylon|malabaar|boea\s*pala|nooten)\b",
    re.IGNORECASE,
)
FP_RAUW_RE = re.compile(
    r"\b(?:rauwe?\s+zijde|zijde|sijde|catoen|cattoen|bengal|coromandel|suratt?e)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# 2. Target Entity Specifications (3 Analytical Groups)
# ---------------------------------------------------------------------------
# Each entry: (group, regex, needs_sumatra_zip, needs_local_anchor, fp_filter_name)
ENTITY_SPECS: dict[str, tuple[str, re.Pattern[str], bool, bool, str | None]] = {
    # --- GROUP A: Eastern Darek, Jambu Lipo & Batang Hari–Kuantan Targets ---
    "JAMBU_LIPO": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:(?:dj|j|d|i)amb[ou]{1,2}e?[\s\-]{0,2}l[ie]pp?[poa]{1,2}|"
            r"jan[\s\-]?b[ou]e?[\s\-]?l[ou]e?p[oa])\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "JAMBU_MINANG_CONTEXT": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:dj|j)amb(?:oe|ou|oo|u)\b",
            re.IGNORECASE,
        ),
        True,
        True,
        "JAMBU_FRUIT",
    ),
    "LUBUK_TAROK": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:lo?e?b[ou]{1,2}[ckg]?[\s\-]{1,2}tar[oa][ckh]?|"
            r"lubu[ck][\s\-]{1,2}tar[oa][ck]?)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "BAGINDO_TAN_AMEH_KALAMBU": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:bagind[ao]\s+tan\s+am[ae][sh]|"
            r"[ck]al[ao]mbo[e]?\s+s[ou]e?t[oa]|"
            r"ampang\s+lim[oa])\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "SIJUNJUNG": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:sid?j[ou]e?nd?j[ou]e?ng|sidjondjong|sidjoendjong|"
            r"padang\s+sib[ou]e?ss?[ou]e?|silokek)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "KOTO_VII": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:toed?joe[h]?\s+[ck]ott?a[sh]?|koto\s+vii|kotta\s+vii|"
            r"zeven\s+[ck]ott?a[sh]?|seven\s+[ck]ott?a[sh]?)\b",
            re.IGNORECASE,
        ),
        True,
        True,
        None,
    ),
    "SUMPUR_KUDUS": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:s[ou]e?mp[ou]e?r[\s\-]+[ck]o?e?d[ou]e?s|"
            r"sompoer[\s\-]+coedoes|sumpur[\s\-]+kudus)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "BUO_LINTAU": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:lintau|lintouw|koemanis|kumanis|boewa[h]?|boeo|buo)\b",
            re.IGNORECASE,
        ),
        True,
        True,
        "BOEA",
    ),
    "PULAU_PUNJUNG_DHARMASRAYA": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:p[ou]e?l[ao]u?[\s\-]+p[ou]nd?j[ou]ng|pulau[\s\-]+punjung|"
            r"siti[ou]e?ng|koto\s+besar|tio?emang|sungai\s+dareh)\b",
            re.IGNORECASE,
        ),
        True,
        True,
        "SITIONG",
    ),
    "SIGUNTUR": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:sig[ou]e?nt[ou]e?r|sigontor|sigontoer|sigoentoer)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        None,
    ),
    "MAKHUDUM_SUMANIK": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:mach[ae]?d[ou]e?m|magd[ou]e?m|makd[ou]e?m|"
            r"soemaniek|soemanik|sumanik)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        None,
    ),
    "BATANG_HARI": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:batang[\s\-]*har[iy]e?|tambess?[iy]|"
            r"moewara[\s\-]*som|muara[\s\-]*tebo)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "KUANTAN_INDRAGIRI": (
        "EASTERN_DAREK_TARGET",
        re.compile(
            r"\b(?:[qk]o?u?ant[ae][nm]|[ai]ndrag[iy]r[iy]e?)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        None,
    ),
    # --- GROUP B: Rantau Utara-Timur & Penyangga Darek ---
    "LIMA_PULUH_KOTA_PATAPAHAN": (
        "RANTAU_TIMUR_UTARA",
        re.compile(
            r"\b(?:lim[ao]\s+p[ou]e?l[ou]e?h?|vijftig\s+[ck]ott?a|"
            r"payak[ou]e?mb[ou]e?h?|patt?apahan)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        None,
    ),
    "KAMPAR_SIAK_ROKAN": (
        "RANTAU_TIMUR_UTARA",
        re.compile(
            r"\b(?:[ck]ampar|siack?|siak|k[ou]e?nt[ou]e?|tapp?o?eng|rocc?an|rokan)\b",
            re.IGNORECASE,
        ),
        True,
        True,
        None,
    ),
    "RAO_PASAMAN": (
        "RANTAU_TIMUR_UTARA",
        re.compile(
            r"\b(?:rhauwe|lo?e?b[ou]e?[ck]\s+sikaping|pass?aman|ayer\s+bangis|"
            r"(?:rad[ij]a|landt|negorij)\s+(?:van\s+)?ra[ow]a?)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        "RAUW",
    ),
    "SUNGAI_PAGU_KERINCI": (
        "RANTAU_TIMUR_UTARA",
        re.compile(
            r"\b(?:s[ou]ng[iy][\s\-]*pag[ou]|zongipago|"
            r"[ck]orinc[iy]e?n|krint[sj]i?|kerinc[iy]|korintj[iy])\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    # --- GROUP C: Control Polities (Core Darek / Pagaruyung) ---
    "PAGARUYUNG_MINANGKABAU": (
        "CONTROL_CORE_DAREK",
        re.compile(
            r"\b(?:pagg?er[ou]e?[ijy]+ong|pagar[ou]e?[ijy]+ong|pagarro[iy]ong|"
            r"menangkab[ao]u?w?|minangkab[ao]u?)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "SURUASO": (
        "CONTROL_CORE_DAREK",
        re.compile(
            r"\b(?:s[ou]e?r[ou]e?ass?[ao]|sourouass?a|soeroeasso|seroas[ao])\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "SUNGAI_TARAP": (
        "CONTROL_CORE_DAREK",
        re.compile(
            r"\b(?:s[ou]ng[iy][\s\-]*tarr?a[pb]|songitrap|songy\s+tarap)\b",
            re.IGNORECASE,
        ),
        False,
        False,
        None,
    ),
    "PADANG_GANTING_BATIPUAH": (
        "CONTROL_CORE_DAREK",
        re.compile(
            r"\b(?:padang\s+ganting|batip[ou]e?h?|battipo|lim[ao]\s+[ck]ao?um)\b",
            re.IGNORECASE,
        ),
        True,
        False,
        None,
    ),
    "RAJO_ADAT_IBADAT_BASA": (
        "CONTROL_CORE_DAREK",
        re.compile(
            r"\b(?:rad[ij]a\s+adat|rad[ij]a\s+[ie]badat|"
            r"toean\s+[ck]ad[iy]|indom[oa]|bandah?ar[ao])\b",
            re.IGNORECASE,
        ),
        True,
        True,
        None,
    ),
}

# ---------------------------------------------------------------------------
# 3. Fuzzy OCR Catch-Net for Rare Toponyms (runs only on Sumatra-corridor ZIPs)
# ---------------------------------------------------------------------------
# Fast pre-filter regexes pull candidate bigrams/tokens, then rapidfuzz scores them.
FUZZY_TARGETS: dict[str, tuple[re.Pattern[str], tuple[str, ...], float]] = {
    "JAMBU_LIPO": (
        re.compile(
            r"\b(?:dj|di|ti|[djit])[aeo][mn][bh][ouaei]{1,3}[\s\-]{0,2}[lti][ieou][pfb][poae]{1,2}\b",
            re.IGNORECASE,
        ),
        ("jambu lipo", "djamboe lipo", "jamboe lippo", "jamboe lipa"),
        78.0,
    ),
    "LUBUK_TAROK": (
        re.compile(
            r"\b[lt][ouae]{1,2}[bh][ouae]{1,2}[ckg]?[\s\-]+[t][aeo][rc][oa][ckh]?\b",
            re.IGNORECASE,
        ),
        ("lubuk tarok", "loebook tarok", "loebock tarok"),
        80.0,
    ),
    "SUMPUR_KUDUS": (
        re.compile(
            r"\bs[ouae]{1,2}mp[ouae]{1,2}[rc][\s\-]+[ck][ouae]{1,2}d[ouae]{1,2}s\b",
            re.IGNORECASE,
        ),
        ("sumpur kudus", "soempoer koedoes", "sompoer coedoes"),
        80.0,
    ),
    "SIJUNJUNG": (
        re.compile(r"\bs[iy]d?j[ouae]{1,2}nd?j[ouae]{1,2}ng\b", re.IGNORECASE),
        ("sijunjung", "sidjoendjoeng", "sidjondjong"),
        82.0,
    ),
    "PULAU_PUNJUNG_DHARMASRAYA": (
        re.compile(
            r"\bp[ouae]{1,2}l[aoe]{1,2}u?[\s\-]+p[ouae]{1,2}nd?j[ouae]{1,2}ng\b",
            re.IGNORECASE,
        ),
        ("pulau punjung", "poelau pondjong", "poelo pondjong"),
        80.0,
    ),
}

# Max verbatim examples kept per (entity, residency) to keep JSON compact & readable
MAX_SNIPPETS_PER_ENTITY = 60
TARGET_GROUPS_KEEP_ALL = {"EASTERN_DAREK_TARGET"}


def _clean_snippet(text: str, start: int, end: int, pad: int = 130) -> str:
    lo = max(0, start - pad)
    hi = min(len(text), end + pad)
    raw = text[lo:hi].replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", raw).strip()


def _is_false_positive(fp_filter: str | None, window: str, matched: str) -> bool:
    if not fp_filter:
        return False
    if fp_filter == "SITIONG":
        if "siti" in matched.lower() and FP_SITIONG_RE.search(window):
            return True
    elif fp_filter == "BOEA":
        if matched.lower() in {"buo", "boeo", "boewa", "boewah"}:
            if FP_BOEA_RE.search(window):
                return True
            # Require explicit Minangkabau/Sumatra political word nearby for short `buo`
            if not re.search(
                r"\b(?:pag+er|pagar|menangk|minangk|soeroeass?|tarap|rad[ij]a|sultan|keij?ser|sumatra|jamb[iy]|kuantan|andragir)\b",
                window,
                re.IGNORECASE,
            ):
                return True
    elif fp_filter == "RAUW":
        if FP_RAUW_RE.search(window):
            return True
    elif fp_filter == "JAMBU_FRUIT":
        # Exclude botanical fruit or distant Batavia/Java places unless Minangkabau polity anchor appears
        if re.search(r"\b(?:vrucht|boom|boomen|bladeren|tuijn|batavia|bantam)\b", window, re.IGNORECASE):
            return True
        if not re.search(
            r"\b(?:pag+er|pagar|menangk|minangk|soeroeass?|tarap|rad[ij]a|sultan|keij?ser|kuantan|andragir|batang\s*har|sijonj|sidjoend|tarok|lipo)\b",
            window,
            re.IGNORECASE,
        ):
            return True
    return False


def classify_text_residency(
    text_counts: Counter[str],
    other_voc_score: int = 0,
    page_count: int = 1,
) -> tuple[str, bool]:
    """Return (primary_residency, is_sumatra_corridor) from weighted signature counts."""
    total_sumatra = sum(text_counts.values())
    if total_sumatra < 10:
        return "OTHER_VOC", False
    top_res, top_cnt = text_counts.most_common(1)[0]
    density = top_cnt / max(1, page_count)
    # Must either outscore competing non-Sumatra VOC factories or show dense Sumatra mentions
    if other_voc_score > total_sumatra * 1.35 and density < 0.35:
        return "OTHER_VOC", False
    if top_cnt < 15 and density < 0.12:
        return "OTHER_VOC", False
    return top_res, True


def scan_single_page(
    text: str,
    inv_no: str,
    page_name: str,
    zip_residency: str,
    is_sumatra_zip: bool,
    year_hint: str | None,
) -> list[dict[str, Any]]:
    """Scan one HTR page text for regex and fuzzy hits with strict context gating."""
    hits: list[dict[str, Any]] = []
    seen_spans: set[tuple[str, int, int]] = set()
    has_page_anchor: bool | None = None

    for entity, (group, pattern, needs_sumatra, needs_anchor, fp_filter) in ENTITY_SPECS.items():
        if needs_sumatra and not is_sumatra_zip:
            continue
        for m in pattern.finditer(text):
            s, e = m.span()
            matched = m.group(0)
            win = text[max(0, s - 220) : min(len(text), e + 220)]
            if needs_anchor:
                if has_page_anchor is None:
                    has_page_anchor = bool(SUMATRA_ANCHOR_RE.search(text))
                if not SUMATRA_ANCHOR_RE.search(win):
                    continue
            if _is_false_positive(fp_filter, win, matched):
                continue
            key = (entity, s, e)
            seen_spans.add(key)
            hits.append(
                {
                    "inv_no": inv_no,
                    "page_file": page_name,
                    "zip_residency": zip_residency,
                    "year_hint": year_hint,
                    "group": group,
                    "entity": entity,
                    "match_type": "REGEX",
                    "matched_text": matched,
                    "fuzzy_score": 100.0,
                    "snippet": _clean_snippet(text, s, e),
                    "epistemic_tier": "HTR_UNCHECKED",
                }
            )

    # Fuzzy OCR catch-net on Sumatra-corridor ZIPs (plus any page with a Sumatra anchor)
    run_fuzzy = is_sumatra_zip
    if not run_fuzzy:
        if has_page_anchor is None:
            has_page_anchor = bool(SUMATRA_ANCHOR_RE.search(text))
        run_fuzzy = has_page_anchor

    if run_fuzzy:
        for entity, (cand_re, refs, min_score) in FUZZY_TARGETS.items():
            for m in cand_re.finditer(text):
                s, e = m.span()
                if (entity, s, e) in seen_spans:
                    continue
                cand_norm = re.sub(r"[\s\-]+", " ", m.group(0).lower()).strip()
                best = max(fuzz.ratio(cand_norm, ref) for ref in refs)
                if best >= min_score:
                    hits.append(
                        {
                            "inv_no": inv_no,
                            "page_file": page_name,
                            "zip_residency": zip_residency,
                            "year_hint": year_hint,
                            "group": ENTITY_SPECS[entity][0],
                            "entity": entity,
                            "match_type": "FUZZY_OCR",
                            "matched_text": m.group(0),
                            "fuzzy_score": round(float(best), 1),
                            "snippet": _clean_snippet(text, s, e),
                            "epistemic_tier": "HTR_UNCHECKED",
                        }
                    )

    return hits


def scan_zip_worker(zip_path_str: str) -> dict[str, Any]:
    """Process a single VOC HTR ZIP bundle in a worker process."""
    zip_path = Path(zip_path_str)
    inv_no = zip_path.stem
    residency_counts: Counter[str] = Counter()
    other_voc_score = 0
    year_counts: Counter[str] = Counter()
    pages: list[tuple[str, str]] = []
    error: str | None = None

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = [n for n in zf.namelist() if n.endswith(".txt")]
            for idx, name in enumerate(names):
                raw = zf.read(name).decode("utf-8", errors="ignore")
                pages.append((os.path.basename(name), raw))
                # Residency classification uses every page (weighted 2x for first 12 pages)
                weight = 2 if idx < 12 else 1
                for res_name, res_re in RESIDENCY_PATTERNS.items():
                    c = len(res_re.findall(raw))
                    if c:
                        residency_counts[res_name] += c * weight
                oc = len(OTHER_VOC_RESIDENCY_RE.findall(raw))
                if oc:
                    other_voc_score += oc * weight
                if idx < 25:
                    for y in YEAR_RE.findall(raw[:1200]):
                        year_counts[y] += 1
    except Exception as exc:  # pragma: no cover - defensive against corrupt ZIP
        error = str(exc)

    zip_residency, is_sumatra_zip = classify_text_residency(
        residency_counts, other_voc_score=other_voc_score, page_count=max(1, len(pages))
    )
    year_hint = year_counts.most_common(1)[0][0] if year_counts else None

    entity_hit_counts: Counter[str] = Counter()
    entity_page_counts: Counter[str] = Counter()
    collected_hits: list[dict[str, Any]] = []

    for page_name, raw in pages:
        page_hits = scan_single_page(
            raw, inv_no, page_name, zip_residency, is_sumatra_zip, year_hint
        )
        if not page_hits:
            continue
        seen_ent_on_page: set[str] = set()
        for h in page_hits:
            ent = h["entity"]
            entity_hit_counts[ent] += 1
            seen_ent_on_page.add(ent)
            # Keep every target hit; cap control/rantau samples per ZIP to save RAM
            if h["group"] in TARGET_GROUPS_KEEP_ALL or entity_hit_counts[ent] <= 5:
                collected_hits.append(h)
        for ent in seen_ent_on_page:
            entity_page_counts[ent] += 1

    return {
        "inv_no": inv_no,
        "page_count": len(pages),
        "zip_residency": zip_residency,
        "is_sumatra_zip": is_sumatra_zip,
        "residency_scores": dict(residency_counts),
        "year_hint": year_hint,
        "entity_hit_counts": dict(entity_hit_counts),
        "entity_page_counts": dict(entity_page_counts),
        "hits": collected_hits,
        "error": error,
    }


def compute_asymmetry_matrix(
    zip_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build the Polity x VOC Residency Series matrix + Coastal-Optics Asymmetry Index."""
    residencies = [
        "PADANG_WESTKUST",
        "JAMBI",
        "PALEMBANG",
        "MALAKA_SIAK_INDRAGIRI",
        "OTHER_VOC",
    ]
    residency_zip_counts: Counter[str] = Counter()
    residency_page_counts: Counter[str] = Counter()

    # entity -> residency -> {hits, pages, zips}
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    for ent in ENTITY_SPECS:
        matrix[ent] = {r: {"hits": 0, "pages": 0, "zips": 0} for r in residencies}

    for zr in zip_results:
        r = zr["zip_residency"]
        residency_zip_counts[r] += 1
        residency_page_counts[r] += zr["page_count"]
        for ent, hcnt in zr["entity_hit_counts"].items():
            matrix[ent][r]["hits"] += hcnt
            matrix[ent][r]["pages"] += zr["entity_page_counts"].get(ent, 0)
            matrix[ent][r]["zips"] += 1

    # Compute Coastal-Optics Asymmetry Index per entity:
    # A(e) = (East_rate - Padang_rate) / (East_rate + Padang_rate) in [-1, +1]
    # where -1 = visible ONLY in Padang Westkust, +1 = visible ONLY in East-Coast OBP
    # (Jambi + Palembang + Malaka/Siak/Indragiri), None = total archival silence (0 hits).
    padang_pages = max(1, residency_page_counts["PADANG_WESTKUST"])
    east_pages = max(
        1,
        residency_page_counts["JAMBI"]
        + residency_page_counts["PALEMBANG"]
        + residency_page_counts["MALAKA_SIAK_INDRAGIRI"],
    )

    summary_rows: list[dict[str, Any]] = []
    for ent, (group, *_rest) in ENTITY_SPECS.items():
        row = matrix[ent]
        p_pages = row["PADANG_WESTKUST"]["pages"]
        e_pages = (
            row["JAMBI"]["pages"]
            + row["PALEMBANG"]["pages"]
            + row["MALAKA_SIAK_INDRAGIRI"]["pages"]
        )
        o_pages = row["OTHER_VOC"]["pages"]
        tot_pages = p_pages + e_pages + o_pages
        tot_hits = sum(row[r]["hits"] for r in residencies)
        tot_zips = sum(row[r]["zips"] for r in residencies)

        p_rate = (p_pages / padang_pages) * 10000.0
        e_rate = (e_pages / east_pages) * 10000.0
        if p_rate + e_rate == 0.0:
            asym = None
        else:
            asym = round((e_rate - p_rate) / (e_rate + p_rate), 4)

        summary_rows.append(
            {
                "entity": ent,
                "group": group,
                "total_hits": tot_hits,
                "total_pages": tot_pages,
                "total_zips": tot_zips,
                "padang_pages": p_pages,
                "jambi_pages": row["JAMBI"]["pages"],
                "palembang_pages": row["PALEMBANG"]["pages"],
                "malaka_siak_pages": row["MALAKA_SIAK_INDRAGIRI"]["pages"],
                "other_voc_pages": o_pages,
                "padang_rate_per_10k_pages": round(p_rate, 3),
                "east_rate_per_10k_pages": round(e_rate, 3),
                "archival_optics_asymmetry_index": asym,
            }
        )

    return {
        "residency_corpus_profile": {
            r: {
                "zips": residency_zip_counts[r],
                "pages": residency_page_counts[r],
            }
            for r in residencies
        },
        "entity_matrix": matrix,
        "summary_rows": summary_rows,
    }


def run_full_scan(
    zip_dir: Path = DEFAULT_ZIP_DIR,
    out_json: Path = DEFAULT_OUT_JSON,
    workers: int | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    zip_paths = sorted(glob.glob(str(zip_dir / "*.zip")))
    if limit:
        zip_paths = zip_paths[:limit]

    n_workers = workers or max(1, min(os.cpu_count() or 4, 10))
    zip_results: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        futs = [pool.submit(scan_zip_worker, zp) for zp in zip_paths]
        for fut in as_completed(futs):
            zip_results.append(fut.result())

    zip_results.sort(key=lambda x: x["inv_no"])
    elapsed = round(time.perf_counter() - t0, 2)

    asymmetry = compute_asymmetry_matrix(zip_results)

    # Aggregate evidence samples per entity (keep ALL hits for rare Eastern Darek targets
    # up to 250 per entity, and capped samples for high-volume control polities).
    samples_by_entity: dict[str, list[dict[str, Any]]] = defaultdict(list)
    fuzzy_only_hits: list[dict[str, Any]] = []
    for zr in zip_results:
        for h in zr["hits"]:
            ent = h["entity"]
            cap = 250 if h["group"] == "EASTERN_DAREK_TARGET" else MAX_SNIPPETS_PER_ENTITY
            if len(samples_by_entity[ent]) < cap:
                samples_by_entity[ent].append(h)
            if h["match_type"] == "FUZZY_OCR" and len(fuzzy_only_hits) < 250:
                fuzzy_only_hits.append(h)

    errors = [
        {"inv_no": z["inv_no"], "error": z["error"]}
        for z in zip_results
        if z["error"]
    ]

    report: dict[str, Any] = {
        "meta": {
            "script": "tools/research/scan_htr_eastern_darek.py",
            "source_dir": str(zip_dir),
            "zips_scanned": len(zip_results),
            "total_pages_scanned": sum(z["page_count"] for z in zip_results),
            "workers": n_workers,
            "elapsed_seconds": elapsed,
            "errors_count": len(errors),
            "epistemic_notice": (
                "Semua hit HTR berstatus HTR_UNCHECKED (belum diverifikasi paleografi "
                "terhadap citra pindai Nationaal Archief)."
            ),
        },
        "asymmetry_analysis": asymmetry,
        "fuzzy_ocr_discoveries": fuzzy_only_hits,
        "evidence_samples": dict(samples_by_entity),
        "errors": errors,
    }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip-dir", type=Path, default=DEFAULT_ZIP_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    rep = run_full_scan(
        zip_dir=args.zip_dir,
        out_json=args.out,
        workers=args.workers,
        limit=args.limit,
    )
    m = rep["meta"]
    print(
        f"DONE: {m['zips_scanned']} ZIPs | {m['total_pages_scanned']:,} pages | "
        f"{m['elapsed_seconds']}s | errors={m['errors_count']}"
    )
    print("\nResidency Profile:")
    for r, info in rep["asymmetry_analysis"]["residency_corpus_profile"].items():
        print(f"  {r:24s}: {info['zips']:4d} ZIPs | {info['pages']:7,d} pages")
    print("\nEntity Summary (pages across residencies):")
    print(
        f"{'ENTITY':28s} {'GRP':7s} {'TOT':6s} {'PDG':5s} {'JMB':5s} {'PLB':5s} {'MLK':5s} {'OTH':5s} {'ASYM':7s}"
    )
    for row in rep["asymmetry_analysis"]["summary_rows"]:
        grp = row["group"][:7]
        asym = "SILENT" if row["archival_optics_asymmetry_index"] is None else f"{row['archival_optics_asymmetry_index']:+.3f}"
        print(
            f"{row['entity']:28s} {grp:7s} {row['total_pages']:6d} "
            f"{row['padang_pages']:5d} {row['jambi_pages']:5d} "
            f"{row['palembang_pages']:5d} {row['malaka_siak_pages']:5d} "
            f"{row['other_voc_pages']:5d} {asym:>7s}"
        )


if __name__ == "__main__":
    main()
