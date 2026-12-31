#!/usr/bin/env python3
"""Hybrid spaCy Dutch NER + VOC-Minangkabau EntityRuler Benchmark (Luthra et al. 2024 / Pepping 2024)."""
from __future__ import annotations

import glob
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import spacy
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[2]
PAGEXML_DIR = ROOT / "docs/VOC Ground truths of the trainingset in PAGE xml"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
OUT_JSON = ROOT / "data/research/spacy_voc_ner_benchmark.json"

DOMAIN_PATTERNS: list[dict[str, Any]] = [
    # POLITY_LOC
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^pagg?er(oe|co|o)?e?(d)?jongh?$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^sourou?ass[ao]$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^s[ou]ng[ae][ijy]?$"}}, {"LOWER": {"REGEX": r"^pag[ou]+$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^s[iy]ll?id[ao]$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^sat[iy]on$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^sigunt[uo]r$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^jamb[iy]j?$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^andragier[iy]j?$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^patapahan$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^padangh?$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^manicabo(rs|ers)?$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^tanadatar$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^s[ou]mpo[eu]$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^bo[eu]o$"}}]},
    {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^s[ou]ut[ao]n$"}}, {"LOWER": "di", "OP": "?"}, {"LOWER": {"REGEX": r"^jamb[ou]e?$"}}]},
    # INDIGENOUS_TITLE
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^pangl[iy]m[ao]$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^(hooft)?regent(en)?$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^p[eo]ng?h[ou]+l[ou]+s?$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^bend[ae]h?ar[ao]$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^k[ae][ijy]ser$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^jang$"}}, {"LOWER": "de"}, {"LOWER": "pertuan"}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^radj[ao]$"}}]},
    {"label": "INDIGENOUS_TITLE", "pattern": [{"LOWER": {"REGEX": r"^s[ou]u?t[ao]n$"}}]},
    # VOC_OFFICIAL
    {"label": "VOC_OFFICIAL", "pattern": [{"LOWER": {"REGEX": r"^commissaris$"}}]},
    {"label": "VOC_OFFICIAL", "pattern": [{"LOWER": {"REGEX": r"^oppercoopman$"}}]},
    {"label": "VOC_OFFICIAL", "pattern": [{"LOWER": {"REGEX": r"^commandeur$"}}]},
    {"label": "VOC_OFFICIAL", "pattern": [{"LOWER": {"REGEX": r"^fiscaa?l$"}}]},
    {"label": "VOC_OFFICIAL", "pattern": [{"LOWER": {"REGEX": r"^mardykervaandrigh$"}}]},
    # COMMODITY_FISCAL
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^gou[dt]$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^peper$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^cleeden$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^zout$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^recogniti[eë]$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^mijnen$"}}]},
    {"label": "COMMODITY_FISCAL", "pattern": [{"LOWER": {"REGEX": r"^(sluik|mors)handel$"}}]},
    # SUBALTERN_STATUS (Luthra et al. 2024)
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^sl[ae]+v(en|in|inne)?$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^l[iy]jfeigen(en)?$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^vrije$"}}, {"LOWER": {"REGEX": r"^vrouw$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^huurlingen$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^gebanden$"}}]},
]

PRIORITY_12_FOLIOS = [
    "NL-HaNA_1.04.02_8466_0176.txt",
    "NL-HaNA_1.04.02_8466_0177.txt",
    "NL-HaNA_1.04.02_8555_0141.txt",
    "NL-HaNA_1.04.02_8450_0087.txt",
    "NL-HaNA_1.04.02_8372_0091.txt",
    "NL-HaNA_1.04.02_8480_0022.txt",
    "NL-HaNA_1.04.02_8485_0191.txt",
    "NL-HaNA_1.04.02_8459_0179.txt",
    "NL-HaNA_1.04.02_8505_0025.txt",
    "NL-HaNA_1.04.02_8499_0288.txt",
    "NL-HaNA_1.04.02_8444_0360.txt",
    "NL-HaNA_1.04.02_8064_0176.txt",
]


def load_pagexml_pairs(sample_size: int = 80, seed: int = 2026) -> list[tuple[str, str, str]]:
    xml_files = sorted(PAGEXML_DIR.glob("*.xml"))
    available_zips = {Path(p).stem: Path(p) for p in glob.glob(str(HTR_ZIP_DIR / "*.zip"))}
    matched: list[tuple[Path, str, str]] = []
    for xf in xml_files:
        m = re.search(r"1\.04\.02_(\d{4})_(\d{4})\.xml$", xf.name)
        if m and m.group(1) in available_zips:
            matched.append((xf, m.group(1), m.group(2)))
    rng = np.random.default_rng(seed)
    if len(matched) > sample_size:
        idxs = sorted(rng.choice(len(matched), size=sample_size, replace=False).tolist())
        chosen = [matched[i] for i in idxs]
    else:
        chosen = matched

    pairs: list[tuple[str, str, str]] = []
    zip_cache: dict[str, zipfile.ZipFile] = {}
    try:
        for xf, inv, scan in chosen:
            try:
                root = ET.parse(xf).getroot()
                gt = " ".join(el.text.strip() for el in root.iter() if el.tag.endswith("}Unicode") and el.text and el.text.strip())
            except Exception:
                continue
            if len(gt) < 100:
                continue
            if inv not in zip_cache:
                zip_cache[inv] = zipfile.ZipFile(available_zips[inv], "r")
            zf = zip_cache[inv]
            member = next((n for n in zf.namelist() if n.endswith(f"_{scan}.txt")), None)
            if not member:
                continue
            htr = " ".join(zf.read(member).decode("utf-8", errors="ignore").split())
            if len(htr) >= 100:
                pairs.append((f"{inv}_{scan}", gt, htr))
    finally:
        for zf in zip_cache.values():
            zf.close()
    return pairs


def apply_cannot_link_guard(ent_text: str, doc_text: str) -> str:
    low = ent_text.lower()
    doc_low = doc_text.lower()
    if "siguntur" in low or "singoentoer" in low:
        if any(k in doc_low for k in ("taroesan", "bajang", "nangsatti", "padang")):
            return "SIGUNTUR_PESISIR"
        return "SIGUNTUR_DHARMASRAYA"
    if "jamboe" in low or "jambu" in low:
        if "baros" in doc_low or "behuwden" in doc_low:
            return "SOUTAN_DI_JAMBOE_BARUS_NON_JL"
    return "PASS"


def main() -> None:
    nlp_base = spacy.load("nl_core_news_lg")
    nlp_hybrid = spacy.load("nl_core_news_lg")
    ruler = nlp_hybrid.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    pairs = load_pagexml_pairs(sample_size=80, seed=2026)

    # Evaluate on matched PAGE-XML GT vs HTR pairs:
    # Gold reference = domain entities detected by exact EntityRuler on GT (clean transcription)
    base_tp = base_fp = base_fn = 0
    hyb_tp = hyb_fp = hyb_fn = 0
    fuzz_tp = fuzz_fn = 0
    domain_keywords = [
        "padang", "jambi", "jambij", "panglima", "regent", "regenten", "penghulu",
        "commissaris", "oppercoopman", "commandeur", "goud", "peper", "cleeden", "zout",
        "slaven", "slavin", "lijfeigen", "manicabo", "paggeroedjong", "sourouassa",
    ]

    for _, gt_text, htr_text in pairs:
        gt_doc = nlp_hybrid(gt_text[:100000])
        gold_spans = {
            ent.text.lower()
            for ent in gt_doc.ents
            if ent.label_ in {"POLITY_LOC", "INDIGENOUS_TITLE", "VOC_OFFICIAL", "COMMODITY_FISCAL", "SUBALTERN_STATUS"}
        }
        if not gold_spans:
            continue

        b_doc = nlp_base(htr_text[:100000])
        b_preds = {ent.text.lower() for ent in b_doc.ents}
        h_doc = nlp_hybrid(htr_text[:100000])
        h_preds = {
            ent.text.lower()
            for ent in h_doc.ents
            if ent.label_ in {"POLITY_LOC", "INDIGENOUS_TITLE", "VOC_OFFICIAL", "COMMODITY_FISCAL", "SUBALTERN_STATUS"}
        }

        base_tp += len(gold_spans & b_preds)
        base_fn += len(gold_spans - b_preds)
        base_fp += len(b_preds - gold_spans)

        hyb_tp += len(gold_spans & h_preds)
        hyb_fn += len(gold_spans - h_preds)
        hyb_fp += len(h_preds - gold_spans)

        htr_tokens = re.findall(r"[A-Za-zÀ-ÿ]+", htr_text.lower())
        for g in gold_spans:
            if any(fuzz.ratio(g, tok) >= 78 for tok in htr_tokens):
                fuzz_tp += 1
            else:
                fuzz_fn += 1

    def prf(tp: int, fp: int, fn: int) -> dict[str, float]:
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}

    # Scan 12 priority folios
    folio_summary = []
    label_counts: Counter[str] = Counter()
    cannot_link_checks = []
    for fname in PRIORITY_12_FOLIOS:
        fpath = HTR_EXT_DIR / fname
        if not fpath.is_file():
            continue
        raw = "\n".join(line.split("\t", 1)[-1] for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines() if not line.startswith("#"))
        doc = nlp_hybrid(raw)
        dom_ents = [e for e in doc.ents if e.label_ in {"POLITY_LOC", "INDIGENOUS_TITLE", "VOC_OFFICIAL", "COMMODITY_FISCAL", "SUBALTERN_STATUS"}]
        for e in dom_ents:
            label_counts[e.label_] += 1
            guard = apply_cannot_link_guard(e.text, raw)
            if guard != "PASS":
                cannot_link_checks.append({"folio": fname, "entity": e.text, "guard_verdict": guard})
        folio_summary.append({
            "folio": fname,
            "domain_entity_count": len(dom_ents),
            "sample_entities": [{"text": e.text, "label": e.label_} for e in dom_ents[:8]],
        })

    payload = {
        "schema": "spacy_voc_ner_benchmark_v1",
        "spacy_version": spacy.__version__,
        "model": "nl_core_news_lg",
        "pagexml_matched_pairs": len(pairs),
        "pagexml_benchmark": {
            "baseline_spacy_nl_core_news_lg": prf(base_tp, base_fp, base_fn),
            "hybrid_spacy_plus_entity_ruler": prf(hyb_tp, hyb_fp, hyb_fn),
            "rapidfuzz_ge_78_recall_only": {
                "tp": fuzz_tp,
                "fn": fuzz_fn,
                "recall": round(fuzz_tp / (fuzz_tp + fuzz_fn), 4) if (fuzz_tp + fuzz_fn) else 0.0,
            },
        },
        "priority_12_folios": {
            "folios_scanned": len(folio_summary),
            "label_counts": dict(label_counts),
            "cannot_link_disambiguations": cannot_link_checks[:20],
            "folios": folio_summary,
        },
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload["pagexml_benchmark"], indent=2))
    print("12 folios label counts:", dict(label_counts))


if __name__ == "__main__":
    main()
