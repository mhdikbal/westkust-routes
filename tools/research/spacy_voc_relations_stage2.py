#!/usr/bin/env python3
"""Stage 2 spaCy Relations & Commodities: signed action triplets and quantitative commodity mentions."""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spacy_voc_core import (
    EPISTEMIC_STATUS,
    HTR_EXT_DIR,
    ROOT,
    apply_cannot_link_guard,
    assert_no_overclaim,
    build_voc_nlp,
    chunk_text,
    load_place_registry,
    strip_htr_extract_lines,
)

OUT_TRIPLETS_CSV = ROOT / "data/research/spacy_signed_action_triplets.csv"
OUT_COMMODITIES_CSV = ROOT / "data/research/spacy_commodity_quantities.csv"
OUT_JSON = ROOT / "data/research/spacy_relations_stage2_summary.json"

CONFLICT_TRIGGERS: set[str] = {
    "bannen", "verbannen", "gebanden", "afzetten", "afgezet", "afgeset",
    "arresteren", "gearresteerd", "oorlog", "oorlogen", "rebelleeren", "rebellie",
    "opstand", "verjagen", "verjaagt", "vijand", "vyand", "overvallen",
    "vermoorden", "doodgeslagen", "plunderen", "sluikhandel", "morshandel",
    "belegeren", "straffen", "gevangen", "vluchten", "gevlugt",
    "verbranden", "verwoesten",
}

DIPLOMACY_TRIGGERS: set[str] = {
    "contract", "contracteren", "verdrag", "vrede", "vriendschap", "alliantie",
    "verzegelen", "verzegeld", "zegel", "beedigen", "beëdigen", "eed",
    "zenden", "gezonden", "gesonden", "afgezant", "gezant", "gesant",
    "ambassadeur", "schrijven", "geschreven", "brief", "missieve",
    "geschenk", "schenkagie", "recognitie", "bevestigen", "aangesteld",
    "aanstellen", "beschermen",
}

DUTCH_NUM_WORDS: set[str] = {
    "een", "twee", "drie", "vier", "vijf", "ses", "zes", "seven", "zeven",
    "agt", "acht", "negen", "tien", "twintig", "dertig", "veertig",
    "vijftig", "honderd", "duijzend", "duizend",
}

WEIGHT_MEASURE_UNIT_RE = re.compile(
    r"^(thail(en)?|tai?j?l(en)?|tael(en)?|tijl(en)?|teijl(en)?|picols?|pikols?|piculs?|"
    r"bahaa?r(en)?|pond(en)?|last(en)?|pack(en)?|pak(en)?|corge|corgie|stuk(ken)?|"
    r"prauw(en)?|prouw(en)?|vaartuig(en)?|mijnen|goudmijn(en)?|groeven|coijang|koyang|gantang)$",
    re.I,
)

FISCAL_UNIT_RE = re.compile(
    r"^(real(en)?|rejal(en)?|rijksdaalder(s)?|ryxdaalder(s)?|rixd|"
    r"rd[=„:.]?s?|rx[=„:.]?s?|gulden(s)?|stuiver(s)?|duij?t(en)?)$",
    re.I,
)

COMMODITY_RE = re.compile(
    r"^(gouds?|gouts?|goutstof|stofgoud|pepers?|zout|sout|cleeden|kleeden|"
    r"lijwaat|campher|kamfer|benjuin|benzo[ïi]n|tin|zijde|rijst|rijs|"
    r"slaven|slavinnen|lijfeigen(en)?|erts|mineraal|recogniti[eë]|boete|"
    r"schuld|tribut|tol|penningen|contante)$",
    re.I,
)

YEAR_RE = re.compile(r"\b(1[5-8]\d{2})\b")
VOC_TERMS = {"compagnie", "comp", "batavia", "ed", "edele", "generale"}


def resolve_entity_canonical(
    ent_text: str,
    ent_label: str,
    variant_to_place: dict[str, tuple[str, str]],
) -> str | None:
    low = ent_text.lower().strip()
    if ent_label == "VOC_OFFICIAL" or any(v in low for v in VOC_TERMS):
        return "VOC"
    if ent_label == "POLITY_LOC":
        if low in variant_to_place:
            return variant_to_place[low][1]
        # Fallback normalized lookup
        if "pagg" in low or "pagger" in low:
            return "Pagaruyung"
        if "sourou" in low or "soeroe" in low or "saruaso" in low:
            return "Saruaso"
        if "song" in low and "pag" in low:
            return "Sungai Pagu"
        if "sillid" in low or "sylid" in low or "salido" in low:
            return "Salido"
        if "padang" in low:
            return "Padang"
        if "jamb" in low and "soutan" not in low:
            return "Jambi"
        if "andrag" in low or "indrag" in low:
            return "Indragiri"
        if "sigunt" in low:
            return "Siguntur"
        if "manicabo" in low:
            return "Minangkabau"
        if "sation" in low:
            return "Sitiung"
        if "patapahan" in low:
            return "Patapahan"
        if "tanadatar" in low:
            return "Tanah Datar"
        if "somp" in low or "sump" in low:
            return "Sumpur Kudus"
        if "boeo" in low or "bouo" in low or "buo" in low:
            return "Buo"
        return ent_text.strip()
    return None


def extract_year_hint(folio_name: str, sent_text: str) -> str:
    m_sent = YEAR_RE.search(sent_text)
    if m_sent:
        return m_sent.group(1)
    m_file = YEAR_RE.search(folio_name)
    if m_file:
        return m_file.group(1)
    return ""


def is_num_token(tok_text: str) -> bool:
    low = tok_text.lower().strip(":.,-–—;")
    if not low:
        return False
    return bool(re.fullmatch(r"\d+(?:[.,:/]\d+)?[½¼¾]?|[½¼¾]", low)) or low in DUTCH_NUM_WORDS


def main() -> None:
    t0 = time.time()
    _, variant_to_place = load_place_registry()
    nlp = build_voc_nlp(variant_to_place, enable_parser=True)

    htr_files = sorted(HTR_EXT_DIR.glob("*.txt"))
    triplets: list[dict[str, Any]] = []
    commodities: list[dict[str, Any]] = []
    cannot_link_flags: list[dict[str, str]] = []

    for fp in htr_files:
        raw = strip_htr_extract_lines(fp.read_text(encoding="utf-8", errors="ignore"))
        if len(raw) < 40:
            continue

        for chunk in chunk_text(raw, max_chars=80000):
            doc = nlp(chunk)
            for sent in doc.sents:
                sent_text = " ".join(sent.text.split())
                if len(sent_text) < 15:
                    continue
                year_hint = extract_year_hint(fp.name, sent_text)

                # --- Stage 2A: Signed Action Triplets ---
                sent_triggers: list[tuple[str, str, int]] = []
                for tok in sent:
                    low = tok.lower_
                    lem = tok.lemma_.lower()
                    if low in CONFLICT_TRIGGERS or lem in CONFLICT_TRIGGERS:
                        sent_triggers.append((tok.text, "CONFLICT", -1))
                    elif low in DIPLOMACY_TRIGGERS or lem in DIPLOMACY_TRIGGERS:
                        sent_triggers.append((tok.text, "DIPLOMACY_ALLIANCE", 1))

                # Collect canonical entities in sentence
                ent_records: list[dict[str, Any]] = []
                seen_canon: set[str] = set()
                for ent in sent.ents:
                    canon = resolve_entity_canonical(ent.text, ent.label_, variant_to_place)
                    if not canon:
                        continue
                    guard = apply_cannot_link_guard(ent.text, sent_text)
                    if guard == "SIGUNTUR_PESISIR":
                        canon = "Siguntur (Pesisir)"
                    elif guard == "SIGUNTUR_DHARMASRAYA":
                        canon = "Siguntur (Dharmasraya)"
                    elif guard == "SOUTAN_DI_JAMBOE_BARUS_NON_JL":
                        canon = "Soutan di Jamboe (Barus)"
                    if guard != "PASS" and len(cannot_link_flags) < 50:
                        cannot_link_flags.append({
                            "folio": fp.name,
                            "entity": ent.text,
                            "canonical": canon,
                            "guard_verdict": guard,
                        })
                    if canon in seen_canon:
                        continue
                    seen_canon.add(canon)
                    dep_role = ent.root.dep_
                    ent_records.append({
                        "canon": canon,
                        "raw": ent.text,
                        "start": ent.start,
                        "dep": dep_role,
                        "guard": guard,
                    })

                # Also detect VOC via un-annotated "compagnie" / "batavia"
                if "VOC" not in seen_canon:
                    for tok in sent:
                        if tok.lower_ in {"compagnie", "batavia"}:
                            ent_records.append({
                                "canon": "VOC",
                                "raw": tok.text,
                                "start": tok.i,
                                "dep": tok.dep_,
                                "guard": "PASS",
                            })
                            seen_canon.add("VOC")
                            break

                if sent_triggers and len(ent_records) >= 2:
                    # Pick primary trigger
                    trig_word, trig_cat, sign = sent_triggers[0]
                    # Order by dependency (nsubj first, obj/obl second) if available
                    subj_ents = [e for e in ent_records if "subj" in e["dep"]]
                    obj_ents = [e for e in ent_records if e not in subj_ents]
                    if subj_ents and obj_ents:
                        ent_a = subj_ents[0]
                        ent_b = obj_ents[0]
                        dir_method = "DEP_SUBJ_OBJ"
                    else:
                        ent_records.sort(key=lambda e: e["start"])
                        ent_a = ent_records[0]
                        ent_b = ent_records[1]
                        dir_method = "SENTENCE_ORDER_FALLBACK"

                    if ent_a["canon"] != ent_b["canon"]:
                        guard_combined = "|".join(
                            sorted(g for g in (ent_a["guard"], ent_b["guard"]) if g != "PASS")
                        ) or "PASS"
                        triplets.append({
                            "folio": fp.name,
                            "year_hint": year_hint,
                            "entity_a": ent_a["canon"],
                            "action_trigger": trig_word.lower(),
                            "action_category": trig_cat,
                            "sign": str(sign),
                            "entity_b": ent_b["canon"],
                            "direction_method": dir_method,
                            "cannot_link_guard": guard_combined,
                            "epistemic_status": EPISTEMIC_STATUS,
                            "sentence_snippet": sent_text[:220],
                        })

                # --- Stage 2B: Quantitative Commodity & Mining Extractions ---
                sent_toks = list(sent)
                comm_hits = [t for t in sent_toks if COMMODITY_RE.match(t.text)]
                loc_canon = next(
                    (e["canon"] for e in ent_records if e["canon"] != "VOC"),
                    "UNSPECIFIED_IN_SENTENCE",
                )
                for idx, tok in enumerate(sent_toks):
                    is_weight = bool(WEIGHT_MEASURE_UNIT_RE.match(tok.text))
                    is_fiscal = bool(FISCAL_UNIT_RE.match(tok.text))
                    if not (is_weight or is_fiscal):
                        continue
                    if is_weight and not comm_hits:
                        continue
                    # Look 1-2 tokens before AND 1-2 tokens after for numeric expression
                    num_tok = None
                    for offset in (-1, -2, 1, 2):
                        j = idx + offset
                        if 0 <= j < len(sent_toks) and is_num_token(sent_toks[j].text):
                            num_tok = sent_toks[j].text.strip(":.,-–—;")
                            break
                    if not num_tok:
                        continue
                    if comm_hits:
                        nearest_comm = min(comm_hits, key=lambda c: abs(c.i - tok.i))
                        comm_label = nearest_comm.text.lower()
                    else:
                        comm_label = "FISCAL_CURRENCY_UNSPECIFIED"
                    commodities.append({
                        "folio": fp.name,
                        "year_hint": year_hint,
                        "polity_loc": loc_canon,
                        "quantity_raw": num_tok,
                        "unit": tok.text.lower(),
                        "commodity": comm_label,
                        "epistemic_status": EPISTEMIC_STATUS,
                        "sentence_snippet": sent_text[:220],
                    })

    # Write Triplets CSV
    for idx, t in enumerate(triplets, start=1):
        t["triplet_id"] = f"SPT2-{idx:04d}"
    triplet_fields = [
        "triplet_id", "folio", "year_hint", "entity_a", "action_trigger",
        "action_category", "sign", "entity_b", "direction_method",
        "cannot_link_guard", "epistemic_status", "sentence_snippet",
    ]
    OUT_TRIPLETS_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_TRIPLETS_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=triplet_fields)
        w.writeheader()
        w.writerows(triplets)
    assert_no_overclaim(OUT_TRIPLETS_CSV.read_text(encoding="utf-8"))

    # Write Commodities CSV
    for idx, c in enumerate(commodities, start=1):
        c["qty_id"] = f"SPQ2-{idx:04d}"
    comm_fields = [
        "qty_id", "folio", "year_hint", "polity_loc", "quantity_raw",
        "unit", "commodity", "epistemic_status", "sentence_snippet",
    ]
    with OUT_COMMODITIES_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=comm_fields)
        w.writeheader()
        w.writerows(commodities)
    assert_no_overclaim(OUT_COMMODITIES_CSV.read_text(encoding="utf-8"))

    # Aggregate Top-20 dyadic signed pairs
    dyad_stats: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"pos": 0, "neg": 0, "total": 0, "sample_triggers": Counter()}
    )
    for t in triplets:
        a, b = sorted([t["entity_a"], t["entity_b"]])
        st = dyad_stats[(a, b)]
        st["total"] += 1
        if t["sign"] == "1":
            st["pos"] += 1
        else:
            st["neg"] += 1
        st["sample_triggers"][t["action_trigger"]] += 1

    top20_dyads = [
        {
            "entity_pair": f"{a} <-> {b}",
            "total_mentions": st["total"],
            "diplomacy_pos": st["pos"],
            "conflict_neg": st["neg"],
            "top_triggers": [k for k, _ in st["sample_triggers"].most_common(4)],
            "epistemic_status": EPISTEMIC_STATUS,
        }
        for (a, b), st in sorted(dyad_stats.items(), key=lambda x: -x[1]["total"])[:20]
    ]

    sign_counts = Counter(t["action_category"] for t in triplets)
    comm_counts = Counter(c["commodity"] for c in commodities)
    elapsed = round(time.time() - t0, 2)

    summary = {
        "schema": "spacy_relations_stage2_v1",
        "epistemic_status": EPISTEMIC_STATUS,
        "elapsed_seconds": elapsed,
        "htr_files_scanned": len(htr_files),
        "triplets_total": len(triplets),
        "triplets_by_category": dict(sign_counts),
        "commodities_total": len(commodities),
        "commodities_by_type": dict(comm_counts.most_common(15)),
        "top20_dyadic_signed_pairs": top20_dyads,
        "top20_sample_triplets": triplets[:20],
        "top20_commodity_quantities": commodities[:20],
        "cannot_link_flags": cannot_link_flags[:30],
    }
    summary_text = json.dumps(summary, indent=2, ensure_ascii=False)
    assert_no_overclaim(summary_text)
    OUT_JSON.write_text(summary_text, encoding="utf-8")

    print(
        f"Stage 2 done in {elapsed}s | files={len(htr_files)} | "
        f"triplets={len(triplets)} {dict(sign_counts)} | commodities={len(commodities)}"
    )


if __name__ == "__main__":
    main()
