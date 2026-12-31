#!/usr/bin/env python3
"""Stage 1 spaCy Discovery Sweep: unindexed toponyms/nagari, elite actors, and subaltern actors."""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz
from spacy.matcher import Matcher

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spacy_voc_core import (
    EPISTEMIC_STATUS,
    HISTORICAL_DUTCH_STOPWORDS,
    HTR_EXT_DIR,
    ROOT,
    TESTAMENTEN_CSV,
    TESTAMENTEN_ZIP_DIR,
    apply_cannot_link_guard,
    assert_no_overclaim,
    build_voc_nlp,
    chunk_text,
    load_known_actors,
    load_place_registry,
    strip_htr_extract_lines,
)

OUT_CSV = ROOT / "data/research/spacy_discovered_candidates.csv"
OUT_JSON = ROOT / "data/research/spacy_discovery_stage1_summary.json"

PREPOSITION_TOKENS = {"tot", "uijt", "uyt", "na", "naar", "te", "van", "de", "het", "den", "en", "der"}
PLACE_HEAD_NOUNS = {
    "negorij", "negorije", "negrij", "dorp", "plaatse", "rivier", "land",
    "rijk", "rijkje", "gebergte", "district", "landschap", "baai", "eiland", "comptoir",
}
TITLE_PREFIXES = {
    "radja", "raja", "sultan", "soutan", "sutan", "panglima", "panghoulou",
    "pongloe", "penghulu", "regent", "hoofd", "hooft", "dato", "datuk",
    "depati", "koning", "keijser", "keyser", "baginda", "bagenda", "marah",
    "mara", "maharadja", "tuanku", "toeankoe", "temenggung", "tommagon",
    "bendahara", "bandara",
}
TRAILING_NOISE = {"van", "tot", "te", "de", "den", "het", "en", "der", "des", "die", "dat", "ende"}


def build_stage1_matcher(nlp: Any) -> Matcher:
    matcher = Matcher(nlp.vocab)

    # 1A-1: [prep] + opt [art] + [place_head_noun] + 1-2 Title-case alpha tokens
    prep_pat = {"LOWER": {"IN": ["tot", "uijt", "uyt", "na", "naar", "te", "van"]}}
    art_pat = {"LOWER": {"IN": ["de", "het", "den"]}, "OP": "?"}
    head_pat = {"LOWER": {"IN": sorted(PLACE_HEAD_NOUNS)}}
    cap_tok = {"IS_ALPHA": True, "IS_TITLE": True, "LENGTH": {">=": 3}}

    matcher.add("TOPONYM_LOC_PHRASE_1", [[prep_pat, art_pat, head_pat, cap_tok]])
    matcher.add("TOPONYM_LOC_PHRASE_2", [[prep_pat, art_pat, head_pat, cap_tok, cap_tok]])

    # 1A-2: [title] + (van|tot|te) + 1-2 Title-case alpha tokens
    title_pat = {"LOWER": {"IN": sorted(TITLE_PREFIXES)}}
    link_pat = {"LOWER": {"IN": ["van", "tot", "te"]}}
    matcher.add("TOPONYM_TITLE_LOC_1", [[title_pat, link_pat, cap_tok]])
    matcher.add("TOPONYM_TITLE_LOC_2", [[title_pat, link_pat, cap_tok, cap_tok]])

    # 1B-1: Elite actor: [indigenous title] + 1-3 Title-case alpha tokens (exclude "hoofd"/"hooft")
    elite_title_pat = {"LOWER": {"IN": sorted(TITLE_PREFIXES - {"hoofd", "hooft"})}}
    matcher.add("ELITE_ACTOR_1", [[elite_title_pat, cap_tok]])
    matcher.add("ELITE_ACTOR_2", [[elite_title_pat, cap_tok, cap_tok]])
    matcher.add("ELITE_ACTOR_3", [[elite_title_pat, cap_tok, cap_tok, cap_tok]])

    # 1B-2: Subaltern actor
    sub_head = {
        "LOWER": {
            "IN": [
                "slaaf", "slaaff", "slavin", "slavinne", "slaven", "slavinnen",
                "lijfeigen", "lijfeigene", "lijfjongen", "mardijker", "mardyker", "gebanden",
            ]
        }
    }
    named_opt = {"LOWER": {"IN": ["genaamt", "genaamd", "genamt", "namens", "geheeten"]}, "OP": "?"}
    matcher.add("SUBALTERN_1", [[sub_head, named_opt, cap_tok]])
    matcher.add("SUBALTERN_2", [[sub_head, named_opt, cap_tok, cap_tok]])
    matcher.add("SUBALTERN_VAN", [[sub_head, named_opt, cap_tok, {"LOWER": "van"}, cap_tok]])
    matcher.add(
        "SUBALTERN_VRIJE",
        [[{"LOWER": "vrije"}, {"LOWER": {"IN": ["vrouw", "man", "meid", "jongen"]}}, named_opt, cap_tok]],
    )
    return matcher


def clean_toponym_span(span_tokens: list[str]) -> str:
    """Extract the toponym tail after head noun or preposition link."""
    # Find last occurrence of place_head_noun or (van|tot|te)
    cut = 0
    for idx, tok in enumerate(span_tokens):
        low = tok.lower()
        if low in PLACE_HEAD_NOUNS or low in {"van", "tot", "te"}:
            cut = idx + 1
    tail = span_tokens[cut:] if cut < len(span_tokens) else span_tokens
    while tail and tail[-1].lower() in TRAILING_NOISE:
        tail.pop()
    while tail and tail[0].lower() in PREPOSITION_TOKENS:
        tail.pop(0)
    return " ".join(tail).strip()


def clean_actor_span(span_tokens: list[str]) -> str:
    toks = list(span_tokens)
    while toks and toks[-1].lower() in TRAILING_NOISE:
        toks.pop()
    return " ".join(toks).strip()


def is_valid_candidate_text(text: str) -> bool:
    if len(text) < 4:
        return False
    toks = text.split()
    if not toks:
        return False
    if all(t.isupper() for t in toks):
        return False
    if all(t.lower() in HISTORICAL_DUTCH_STOPWORDS for t in toks):
        return False
    if toks[-1].lower() in HISTORICAL_DUTCH_STOPWORDS and len(toks) == 1:
        return False
    return True


def is_known_place(cand: str, known_place_variants: set[str]) -> bool:
    low = cand.lower()
    if low in known_place_variants:
        return True
    for kv in known_place_variants:
        if abs(len(low) - len(kv)) > 5:
            continue
        if fuzz.ratio(low, kv) >= 84:
            return True
    return False


def is_known_actor(cand: str, known_actors: list[str]) -> bool:
    low = cand.lower()
    if low in known_actors:
        return True
    for ka in known_actors:
        if fuzz.token_set_ratio(low, ka) >= 84:
            return True
    return False


def load_testamenten_texts() -> list[tuple[str, str, str]]:
    """Load Sumatra probate pages from Testamenten ZIPs listed in testamenten_sumatra_records.csv."""
    records: list[tuple[str, str, str]] = []
    if not TESTAMENTEN_CSV.is_file():
        return records

    zip_cache: dict[str, zipfile.ZipFile] = {}
    zip_members: dict[str, dict[str, str]] = {}
    try:
        with TESTAMENTEN_CSV.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                inv = (row.get("inv") or "").strip()
                scan_id = (row.get("scan_id") or "").strip()
                if not inv or not scan_id:
                    continue
                zpath = TESTAMENTEN_ZIP_DIR / f"{inv}.zip"
                if not zpath.is_file():
                    continue
                if inv not in zip_cache:
                    zf = zipfile.ZipFile(zpath, "r")
                    zip_cache[inv] = zf
                    zip_members[inv] = {
                        name.replace("\\", "/").split("/")[-1].lower(): name
                        for name in zf.namelist()
                    }
                base = scan_id.replace("\\", "/").split("/")[-1]
                target = f"{base}.txt".lower()
                member = zip_members[inv].get(target)
                if not member:
                    # Fallback endswith search
                    member = next(
                        (orig for low_name, orig in zip_members[inv].items() if low_name.endswith(target)),
                        None,
                    )
                if not member:
                    continue
                raw = zip_cache[inv].read(member).decode("utf-8", errors="ignore")
                text = " ".join(raw.split())
                if len(text) >= 40:
                    records.append((f"TESTAMENTEN_{inv}_{base}", "TESTAMENTEN_SUMATRA", text))
    finally:
        for zf in zip_cache.values():
            zf.close()
    return records


def make_snippet(text: str, start_char: int, end_char: int, window: int = 160) -> str:
    half = max(20, (window - (end_char - start_char)) // 2)
    s = max(0, start_char - half)
    e = min(len(text), end_char + half)
    snip = " ".join(text[s:e].split())
    return snip[:window]


def main() -> None:
    t0 = time.time()
    known_place_variants, variant_to_place = load_place_registry()
    known_actors = load_known_actors()
    nlp = build_voc_nlp(variant_to_place, enable_parser=False)
    matcher = build_stage1_matcher(nlp)

    corpus_docs: list[tuple[str, str, str]] = []
    htr_files = sorted(HTR_EXT_DIR.glob("*.txt"))
    for fp in htr_files:
        txt = strip_htr_extract_lines(fp.read_text(encoding="utf-8", errors="ignore"))
        if len(txt) >= 40:
            corpus_docs.append((fp.name, "HTR_EXTRACTS", txt))

    testamenten_docs = load_testamenten_texts()
    corpus_docs.extend(testamenten_docs)

    # Aggregate candidates: key = (category, norm_key)
    agg: dict[tuple[str, str], dict[str, Any]] = {}
    cannot_link_flags: list[dict[str, str]] = []

    for folio_id, corpus_src, full_text in corpus_docs:
        for chunk in chunk_text(full_text, max_chars=80000):
            doc = nlp(chunk)
            matches = matcher(doc)
            # Deduplicate overlapping spans per category in this chunk (keep longest)
            per_cat_spans: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
            for match_id, start, end in matches:
                rule_name = nlp.vocab.strings[match_id]
                span = doc[start:end]
                toks = [t.text for t in span]
                if rule_name.startswith("TOPONYM_"):
                    cat = "CANDIDATE_TOPONYM"
                    surface = clean_toponym_span(toks)
                elif rule_name.startswith("ELITE_ACTOR_"):
                    cat = "CANDIDATE_ELITE_ACTOR"
                    surface = clean_actor_span(toks)
                else:
                    cat = "CANDIDATE_SUBALTERN_ACTOR"
                    surface = clean_actor_span(toks)

                if not is_valid_candidate_text(surface):
                    continue
                if cat == "CANDIDATE_ELITE_ACTOR" and any(
                    bad in surface.lower()
                    for bad in ("comptoir", "negorij", "padang", "batavia", "compagnie")
                ):
                    continue
                if cat == "CANDIDATE_TOPONYM" and is_known_place(surface, known_place_variants):
                    continue
                if cat == "CANDIDATE_ELITE_ACTOR" and is_known_actor(surface, known_actors):
                    continue

                per_cat_spans[cat].append((span.start_char, span.end_char, surface))

            for cat, spans in per_cat_spans.items():
                # Keep longest non-overlapping span at each start position
                spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
                last_end = -1
                for sc, ec, surface in spans:
                    if sc < last_end:
                        continue
                    last_end = ec
                    norm_key = re.sub(r"\s+", " ", surface.lower()).strip()
                    guard = apply_cannot_link_guard(surface, chunk)
                    if guard != "PASS" and len(cannot_link_flags) < 50:
                        cannot_link_flags.append({
                            "folio": folio_id,
                            "category": cat,
                            "surface_form": surface,
                            "guard_verdict": guard,
                        })
                    entry = agg.get((cat, norm_key))
                    if entry is None:
                        agg[(cat, norm_key)] = {
                            "category": cat,
                            "surface_counts": defaultdict(int),
                            "freq": 0,
                            "folios": set(),
                            "corpus_sources": set(),
                            "guard_verdicts": set(),
                            "sample_folios": [],
                            "sample_snippet": make_snippet(chunk, sc, ec),
                        }
                        entry = agg[(cat, norm_key)]
                    entry["surface_counts"][surface] += 1
                    entry["freq"] += 1
                    entry["folios"].add(folio_id)
                    entry["corpus_sources"].add(corpus_src)
                    entry["guard_verdicts"].add(guard)
                    if folio_id not in entry["sample_folios"] and len(entry["sample_folios"]) < 5:
                        entry["sample_folios"].append(folio_id)

    rows: list[dict[str, Any]] = []
    for (cat, _), entry in agg.items():
        best_surface = max(entry["surface_counts"].items(), key=lambda x: x[1])[0]
        guards = sorted(g for g in entry["guard_verdicts"] if g != "PASS")
        guard_str = "|".join(guards) if guards else "PASS"
        rows.append({
            "category": cat,
            "surface_form": best_surface,
            "freq": entry["freq"],
            "folio_count": len(entry["folios"]),
            "corpus_sources": "|".join(sorted(entry["corpus_sources"])),
            "cannot_link_guard": guard_str,
            "epistemic_status": EPISTEMIC_STATUS,
            "sample_folios": "|".join(entry["sample_folios"]),
            "sample_snippet": entry["sample_snippet"],
        })

    rows.sort(key=lambda r: (-r["freq"], -r["folio_count"], r["category"], r["surface_form"]))
    for idx, r in enumerate(rows, start=1):
        r["candidate_id"] = f"SPC1-{idx:04d}"

    fieldnames = [
        "candidate_id", "category", "surface_form", "freq", "folio_count",
        "corpus_sources", "cannot_link_guard", "epistemic_status",
        "sample_folios", "sample_snippet",
    ]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    csv_text = OUT_CSV.read_text(encoding="utf-8")
    assert_no_overclaim(csv_text)

    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)

    elapsed = round(time.time() - t0, 2)
    summary = {
        "schema": "spacy_discovery_stage1_v1",
        "epistemic_status": EPISTEMIC_STATUS,
        "elapsed_seconds": elapsed,
        "corpora_scanned": {
            "htr_extracts_count": len(htr_files),
            "testamenten_sumatra_pages": len(testamenten_docs),
            "total_documents_processed": len(corpus_docs),
        },
        "counts_by_category": {
            cat: len(items) for cat, items in sorted(by_cat.items())
        },
        "total_unique_candidates": len(rows),
        "top20_toponyms": by_cat.get("CANDIDATE_TOPONYM", [])[:20],
        "top20_elite_actors": by_cat.get("CANDIDATE_ELITE_ACTOR", [])[:20],
        "top20_subaltern_actors": by_cat.get("CANDIDATE_SUBALTERN_ACTOR", [])[:20],
        "cannot_link_flags": cannot_link_flags[:30],
    }
    summary_text = json.dumps(summary, indent=2, ensure_ascii=False)
    assert_no_overclaim(summary_text)
    OUT_JSON.write_text(summary_text, encoding="utf-8")

    print(
        f"Stage 1 done in {elapsed}s | docs={len(corpus_docs)} "
        f"(htr={len(htr_files)}, test={len(testamenten_docs)}) | "
        f"counts={summary['counts_by_category']}"
    )


if __name__ == "__main__":
    main()
