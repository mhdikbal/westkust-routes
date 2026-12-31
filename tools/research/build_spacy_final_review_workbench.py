#!/usr/bin/env python3
"""Build Wave 4 IIIF Paleography Checklist (16 folios) & spaCy Final Review Workbench (3 CSVs)."""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"
REVIEW_DIR = ROOT / "data/research/review"

WK_TOPO_CSV = ROOT / "data/research/spacy_westkust_full_toponyms.csv"
WK_ACTORS_CSV = ROOT / "data/research/spacy_westkust_full_actors.csv"
STAGE1_CAND_CSV = ROOT / "data/research/spacy_discovered_candidates.csv"
WK_TRIPLETS_CSV = ROOT / "data/research/spacy_westkust_full_triplets.csv"
WK_COMMODITIES_CSV = ROOT / "data/research/spacy_westkust_full_commodities.csv"

OUT_TOPO_REVIEW = REVIEW_DIR / "adjudication_toponyms_clean.csv"
OUT_ACTOR_REVIEW = REVIEW_DIR / "adjudication_actors_top80.csv"
OUT_SAMPLE_REVIEW = REVIEW_DIR / "adjudication_triplets_commodities_sample100.csv"
OUT_SUMMARY_JSON = REVIEW_DIR / "spacy_workbench_summary.json"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)

NON_SUMATRA_NOISE = {
    "axele", "taroena", "ternaten", "dompo", "amsterdam",
    "bantam", "sumatras west", "palemb", "palembang",
}

ACTOR_LEXICAL_NOISE = {
    "dato primo maij", "dato ult", "koning carel", "slaven quartier",
    "slaven ongelden", "dato voors", "dato voorsz", "dato deses eenig",
    "keijser rijk", "keijser transporteere",
}

ALIAS_SUGGESTIONS: dict[str, tuple[str, str]] = {
    "adjerhadja": ("MERGE_ALIAS", "PL-AIR_HAJI"),
    "adjarhadja": ("MERGE_ALIAS", "PL-AIR_HAJI"),
    "adjar": ("MERGE_ALIAS", "PL-AIR_HAJI"),
    "jndra": ("MERGE_ALIAS", "PL-INDRAPURA"),
    "indra": ("MERGE_ALIAS", "PL-INDRAPURA"),
    "jndrapoura radja": ("MERGE_ALIAS", "PL-INDRAPURA"),
    "poulo": ("MERGE_ALIAS", "PL-PULAU_CINGKUK"),
    "cotta": ("MERGE_ALIAS", "PL-KOTO_GADANG"),
    "lima": ("MERGE_ALIAS", "PL-LIMA_KOTO_OR_50KOTA_CHECK"),
    "iohor": ("KEEP_EXTERNAL_HUB", "EXTERNAL:JOHOR"),
    "johoor": ("KEEP_EXTERNAL_HUB", "EXTERNAL:JOHOR"),
    "johor": ("KEEP_EXTERNAL_HUB", "EXTERNAL:JOHOR"),
}

WAVE4_SPECS: list[tuple[str, str, str, str, str, str]] = [
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0202", "rebell sjakat|pakandangan|oulaccan", "Verifikasi nama 'Rebell Sjakat', koalisi VII/V/XII Koto (1 Jun 1751), dan keterangan tentang hoofdregent Ulakan."),
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0208", "palla gaddang|paggerroeijang|southan abdul jaliel", "Verifikasi misi Palla Gaddang + ~40 priesters ke Pagaruyung dan pelarian Southan Abdul Jaliel."),
    ("P1", "NATAL_MATRILINEAL_1751", "8553", "0445", "bagindo maharadja lello|geslagt", "Verifikasi klaim suksesi Bagindo Maharadja Lello atas hoofdregentschap Natal."),
    ("P1", "NATAL_MATRILINEAL_1751", "8553", "0446", "vrouwelijke linie|sapuluboa|nattar", "Verifikasi diagram silsilah dan frasa 'uyt hoofde van de vrouwelijke Linie' serta Sapuluboa bandhara."),
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0447", "oulaccan|paggeroeiong|26 9ber 1751", "Verifikasi tarikh 26 Nov 1751 & dakwaan keterlibatan Ulakan dengan Pagaruyung."),
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0451", "dato de paniale|dato dijomba|dato ditanjong|dato sicombang", "Verifikasi daftar 7 penghulu suku (Panyalai, Paducca Maget, Jambak, Tanjuang, Sikumbang, Raja di Hulu, Padriccassir Indau) & vonis bumi hangus."),
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0452", "bagindo malim|radja macoeto|pallawan bassaar|radja gering", "Verifikasi pengiriman tahanan ke Batavia dan pelantikan Radja Gering + penghulu baru Ulakan."),
    ("P1", "ULAKAN_1751_RESISTANCE", "8553", "0453", "jacob fredricor|24 europ|50 jnlanders|24 niassers", "Verifikasi kekuatan ekspedisi militer (24 Eropa, 50 Padang/Pauh/Koto Tangah, 24 Nias) ke Ulakan & Toboh."),
    ("P1", "ENCLAVE_SOUTHERN_1705", "8498", "0357", "panglima zilida|radja carbo|batang capas|sapoelo bowa bandar", "Verifikasi pemerasan Panglima Salido 1705 atas kerabat Radja Carbouw & Sapoelo bowa bandar serta serbuan Sungai Pagu + XIII Koto."),
    ("P2", "ENCLAVE_SOUTHERN_1705", "8498", "0393", "radzja cambang|lakitan|10=e april 1705", "Verifikasi misi pos-krisis Apr 1705 ke Radja Kambang & Lakitan."),
    ("P1", "ENCLAVE_AIR_HAJI_1721", "8510", "0171", "frontier post adjerhadja|18 jjan 1721", "Verifikasi sebutan eksplisit 'frontier Post Adjerhadja' pada surat 18 Jan 1721."),
    ("P2", "ENCLAVE_AIR_HAJI_1687", "8492", "0121", "radja van aier hadje|1=e maart", "Verifikasi audiensi langsung Radja van Aier Hadje di pos VOC."),
    ("P1", "RQ3_PAGARUYUNG_INDRAPURA", "7619", "0557", "mantrijs van indrapoura|bantam", "Verifikasi laporan 13 Agu 1687 tentang mantri Indrapura menuju Inggris/Banten."),
    ("P1", "RQ3_PAGARUYUNG_INDRAPURA", "8496", "0054", "sulthan mametchia|5 may 1692", "Verifikasi ejaan Sultan Muhammad Syah Indrapura & rencana pengiriman bantuan."),
    ("P2", "RQ3_PAGARUYUNG_INDRAPURA", "8491", "0266", "radja lakitan|nang sattij|sirij nara|pelangij", "Verifikasi surat Radja Lakitan & penyebutan Nang Sattij, Siri Nara, serta Pelangi (10 Okt 1686)."),
    ("P2", "ENCLAVE_SALIDO_1695", "8366", "0031", "radja indramaere|radja van lakitain|oudsten ponglou", "Verifikasi identitas Radja Indramaere (penghulu tertua Salido), Radja Lakitan, dan wafatnya Siri Narra tua (2 Mei 1695)."),
]


def assert_no_overclaim(text: str) -> None:
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")


def extract_key_phrase(extract_path: Path, keyword_re: str) -> str:
    text = " ".join(
        ln.split("\t", 1)[-1]
        for ln in extract_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        if not ln.startswith("#")
    )
    m = re.search(keyword_re, text, re.I)
    if not m:
        return " ".join(text.split())[:140]
    s = max(0, m.start() - 45)
    e = min(len(text), m.end() + 75)
    return " ".join(text[s:e].split())[:140]


def build_wave4_checklist() -> int:
    rows: list[dict[str, str]] = []
    for prio, grp, inv, scan, kw_re, question in WAVE4_SPECS:
        ext_rel = f"data/research/htr_extracts/NL-HaNA_1.04.02_{inv}_{scan}.txt"
        ext_path = ROOT / ext_rel
        if not ext_path.is_file():
            raise FileNotFoundError(f"Missing extract for Wave 4: {ext_path}")
        rows.append({
            "priority": prio,
            "group": grp,
            "inv": inv,
            "scan": scan,
            "extract_file": ext_rel,
            "na_scan_url": f"https://www.nationaalarchief.nl/onderzoeken/archief/1.04.02/invnr/{inv}/file/NL-HaNA_1.04.02_{inv}_{scan}",
            "htr_key_phrase": extract_key_phrase(ext_path, kw_re),
            "paleography_question": question,
            "status": "PENDING_IIIF_CHECK",
            "verifier_name": "",
            "researcher_reading": "",
            "verified_date": "",
        })
    fields = [
        "priority", "group", "inv", "scan", "extract_file", "na_scan_url",
        "htr_key_phrase", "paleography_question", "status",
        "verifier_name", "researcher_reading", "verified_date",
    ]
    with WAVE4_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    assert_no_overclaim(WAVE4_CSV.read_text(encoding="utf-8"))
    return len(rows)


def build_toponyms_workbench() -> tuple[int, int]:
    with WK_TOPO_CSV.open("r", encoding="utf-8", newline="") as f:
        raw_rows = list(csv.DictReader(f))

    filtered_noise = 0
    clean_rows: list[dict[str, Any]] = []
    for r in raw_rows:
        low = r["surface_form"].strip().lower()
        if low in NON_SUMATRA_NOISE:
            filtered_noise += 1
            continue
        rec, target = ALIAS_SUGGESTIONS.get(low, ("NEW_PLACE_OR_VARIANT_CHECK", ""))
        clean_rows.append({
            "toponym_id": r["toponym_id"],
            "surface_form": r["surface_form"],
            "freq": r["freq"],
            "folio_count": r["folio_count"],
            "auto_recommendation": rec,
            "suggested_target": target,
            "decision": "PENDING_REVIEW",
            "cannot_link_note": r.get("cannot_link_guard", "PASS"),
            "reviewer_note": "",
            "sample_folios": r["sample_folios"],
            "sample_snippet": r["sample_snippet"],
        })

    for i, r in enumerate(clean_rows, 1):
        r["review_id"] = f"RVT-{i:03d}"

    fields = [
        "review_id", "toponym_id", "surface_form", "freq", "folio_count",
        "auto_recommendation", "suggested_target", "decision",
        "cannot_link_note", "reviewer_note", "sample_folios", "sample_snippet",
    ]
    with OUT_TOPO_REVIEW.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(clean_rows)
    assert_no_overclaim(OUT_TOPO_REVIEW.read_text(encoding="utf-8"))
    return len(clean_rows), filtered_noise


def build_actors_workbench() -> tuple[int, int]:
    with WK_ACTORS_CSV.open("r", encoding="utf-8", newline="") as f:
        wk_rows = list(csv.DictReader(f))

    filtered_noise = 0
    elites: list[dict[str, Any]] = []
    subalterns: list[dict[str, Any]] = []
    seen_low: set[str] = set()

    for r in wk_rows:
        low = r["surface_form"].strip().lower()
        if low in ACTOR_LEXICAL_NOISE:
            filtered_noise += 1
            continue
        if r["category"] == "WESTKUST_ELITE_ACTOR" and len(elites) < 60:
            elites.append({
                "source_id": r["actor_id"],
                "category": "ELITE_ACTOR",
                "surface_form": r["surface_form"],
                "freq": r["freq"],
                "folio_count": r["folio_count"],
                "cannot_link_guard": r["cannot_link_guard"],
                "decision": "PENDING_REVIEW",
                "canonical_target": "",
                "reviewer_note": "",
                "sample_folios": r["sample_folios"],
                "sample_snippet": r["sample_snippet"],
            })
            seen_low.add(low)
        elif r["category"] == "WESTKUST_SUBALTERN_ACTOR" and len(subalterns) < 20:
            subalterns.append({
                "source_id": r["actor_id"],
                "category": "SUBALTERN_ACTOR",
                "surface_form": r["surface_form"],
                "freq": r["freq"],
                "folio_count": r["folio_count"],
                "cannot_link_guard": r["cannot_link_guard"],
                "decision": "PENDING_REVIEW",
                "canonical_target": "",
                "reviewer_note": "",
                "sample_folios": r["sample_folios"],
                "sample_snippet": r["sample_snippet"],
            })
            seen_low.add(low)

    # Top up subalterns to 20 from Stage 1 Testamenten + HTR candidates
    if len(subalterns) < 20 and STAGE1_CAND_CSV.is_file():
        with STAGE1_CAND_CSV.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if len(subalterns) >= 20:
                    break
                if r.get("category") != "CANDIDATE_SUBALTERN_ACTOR":
                    continue
                low = r["surface_form"].strip().lower()
                if low in seen_low or low in ACTOR_LEXICAL_NOISE:
                    continue
                # Skip un-named generic phrases like 'slavinne genaamd' without personal name
                toks = low.split()
                if toks[-1] in {"genaamd", "genaamt", "gen", "namens"}:
                    continue
                seen_low.add(low)
                subalterns.append({
                    "source_id": r["candidate_id"],
                    "category": "SUBALTERN_ACTOR",
                    "surface_form": r["surface_form"],
                    "freq": r["freq"],
                    "folio_count": r["folio_count"],
                    "cannot_link_guard": r["cannot_link_guard"],
                    "decision": "PENDING_REVIEW",
                    "canonical_target": "",
                    "reviewer_note": "",
                    "sample_folios": r["sample_folios"],
                    "sample_snippet": r["sample_snippet"],
                })

    combined = elites + subalterns
    for i, r in enumerate(combined, 1):
        r["review_id"] = f"RVA-{i:03d}"

    fields = [
        "review_id", "source_id", "category", "surface_form", "freq", "folio_count",
        "cannot_link_guard", "decision", "canonical_target", "reviewer_note",
        "sample_folios", "sample_snippet",
    ]
    with OUT_ACTOR_REVIEW.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(combined)
    assert_no_overclaim(OUT_ACTOR_REVIEW.read_text(encoding="utf-8"))
    return len(combined), filtered_noise


def build_sample100_workbench() -> int:
    rng = random.Random(20261231)
    with WK_TRIPLETS_CSV.open("r", encoding="utf-8", newline="") as f:
        all_triplets = list(csv.DictReader(f))
    with WK_COMMODITIES_CSV.open("r", encoding="utf-8", newline="") as f:
        all_comm = [
            r for r in csv.DictReader(f)
            if r.get("commodity") != "FISCAL_CURRENCY_UNSPECIFIED"
        ]

    conflicts = [r for r in all_triplets if r.get("action_category") == "CONFLICT"]
    diplos = [r for r in all_triplets if r.get("action_category") == "DIPLOMACY_ALLIANCE"]

    samp_conf = rng.sample(conflicts, min(25, len(conflicts)))
    samp_dipl = rng.sample(diplos, min(25, len(diplos)))
    samp_comm = rng.sample(all_comm, min(50, len(all_comm)))

    rows: list[dict[str, str]] = []
    for r in samp_conf + samp_dipl:
        rows.append({
            "sample_type": f"TRIPLET_{r['action_category']}",
            "source_id": r["triplet_id"],
            "folio": r["folio"],
            "year_hint": r["year_hint"],
            "summary_extraction": f"{r['entity_a']} --[{r['action_trigger']} ({r['sign']})]--> {r['entity_b']}",
            "cannot_link_guard": r["cannot_link_guard"],
            "decision": "PENDING_REVIEW",
            "error_type": "",
            "reviewer_note": "",
            "sentence_snippet": r["sentence_snippet"],
        })
    for r in samp_comm:
        rows.append({
            "sample_type": "COMMODITY_QUANTITY",
            "source_id": r["qty_id"],
            "folio": r["folio"],
            "year_hint": r["year_hint"],
            "summary_extraction": f"{r['polity_loc']} | {r['quantity_raw']} {r['unit']} {r['commodity']}",
            "cannot_link_guard": "PASS",
            "decision": "PENDING_REVIEW",
            "error_type": "",
            "reviewer_note": "",
            "sentence_snippet": r["sentence_snippet"],
        })

    for i, r in enumerate(rows, 1):
        r["sample_id"] = f"RVS-{i:03d}"

    fields = [
        "sample_id", "sample_type", "source_id", "folio", "year_hint",
        "summary_extraction", "cannot_link_guard", "decision",
        "error_type", "reviewer_note", "sentence_snippet",
    ]
    with OUT_SAMPLE_REVIEW.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    assert_no_overclaim(OUT_SAMPLE_REVIEW.read_text(encoding="utf-8"))
    return len(rows)


def main() -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    n_wave4 = build_wave4_checklist()
    n_topos, topo_noise = build_toponyms_workbench()
    n_actors, actor_noise = build_actors_workbench()
    n_samp = build_sample100_workbench()

    summary = {
        "schema": "spacy_final_review_workbench_v1",
        "epistemic_status": "SPACY_CANDIDATE_PENDING_REVIEW",
        "wave4_iiif_checklist_count": n_wave4,
        "workbench_queues": {
            "toponyms_clean_count": n_topos,
            "toponyms_noise_filtered": topo_noise,
            "actors_top80_count": n_actors,
            "actors_noise_filtered": actor_noise,
            "triplets_commodities_sample100_count": n_samp,
        },
        "files": {
            "wave4_checklist": str(WAVE4_CSV.relative_to(ROOT)),
            "adjudication_toponyms": str(OUT_TOPO_REVIEW.relative_to(ROOT)),
            "adjudication_actors": str(OUT_ACTOR_REVIEW.relative_to(ROOT)),
            "adjudication_sample100": str(OUT_SAMPLE_REVIEW.relative_to(ROOT)),
        },
    }
    s_text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    assert_no_overclaim(s_text)
    OUT_SUMMARY_JSON.write_text(s_text, encoding="utf-8")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from export_review_txt import export_all
    txt_paths = export_all()
    print(
        f"Workbench ready | wave4={n_wave4} | topos={n_topos} (filtered {topo_noise}) | "
        f"actors={n_actors} (filtered {actor_noise}) | sample100={n_samp} | txt_files={len(txt_paths)}"
    )


if __name__ == "__main__":
    main()
