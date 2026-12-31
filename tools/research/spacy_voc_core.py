#!/usr/bin/env python3
"""Shared spaCy core utilities, Cannot-Link guards, and registry loaders for VOC-Sumatra NLP."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

import spacy

ROOT = Path(__file__).resolve().parents[2]
PLACE_REGISTRY_PATH = ROOT / "data/research/place_registry/westkust_places_v2.json"
ADAT_TREE_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
PROSOPOGRAPHY_PATH = ROOT / "data/research/regen_swk/prosopography_elites.csv"
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
TESTAMENTEN_CSV = ROOT / "data/research/testamenten_sumatra_records.csv"
TESTAMENTEN_ZIP_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"

EPISTEMIC_STATUS = "SPACY_CANDIDATE_PENDING_REVIEW"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)

HISTORICAL_DUTCH_STOPWORDS: set[str] = {
    "compagnie", "comp", "batavia", "nederland", "indie", "indien",
    "januarij", "februarij", "maart", "april", "meij", "junij", "julij",
    "augustus", "september", "october", "november", "december",
    "dese", "voorsz", "voorschreve", "gemelde", "selve", "zelve",
    "heeren", "bewinthebberen", "edel", "edele", "hoog", "groot", "kleijn",
    "land", "stad", "plaats", "tijd", "jaar", "maand", "dag",
    "brief", "missieve", "resolutie", "rapport", "extract", "copia", "folio",
    "anno", "raad", "raden", "gouverneur", "generaal", "directeur",
    "commandeur", "oppercoopman", "commissaris", "fiscaal",
    "negorij", "negorije", "rivier", "kust", "eiland", "comptoir",
    "regeering", "regering", "contract", "articul", "articulen",
    "menschen", "volk", "volkeren", "vrouw", "vrouwen", "kinderen",
    "soon", "zoon", "dogter", "broeder", "moeder", "vader",
    "heere", "heer", "god", "gode", "christi", "amen",
    "item", "dito", "ditto", "alsmede", "mitsgaders", "benevens",
    "wegens", "tegens", "omtrent", "binnen", "buiten", "onder", "boven",
    "tusschen", "zonder", "aldaar", "alhier", "daar", "waar",
    "den", "der", "des", "het", "een", "eene", "eenen", "van", "tot", "uit",
    "uijt", "uyt", "voor", "door", "met", "naar", "over", "tegen", "maar",
    "ende", "als", "ook", "oock", "sijn", "zijn", "zynde", "zijnde",
    "hebben", "heeft", "hadde", "soude", "zoude", "moeten", "mogen",
    "konnen", "kunnen", "worden", "werden", "geweest", "gedaan", "gemaakt",
    "westkust", "sumatra", "oost", "west", "noord", "zuid",
    "engeland", "eugland", "holland", "europa",
    "ballen", "ppia", "wettig", "deses", "eenig", "transporteere", "rijk",
    "kilang", "lammigh", "lammigheijd", "pattij", "joana", "tidor", "waijer", "sumat westcust",
    "onder dato", "dato van sumatras",
}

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
    # SUBALTERN_STATUS
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^sl[ae]+v(en|in|inne)?$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^l[iy]jfeigen(en)?$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^vrije$"}}, {"LOWER": {"REGEX": r"^vrouw$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^huurlingen$"}}]},
    {"label": "SUBALTERN_STATUS", "pattern": [{"LOWER": {"REGEX": r"^gebanden$"}}]},
]


def assert_no_overclaim(text: str) -> None:
    """Raise ValueError if text contains any banned overclaim term."""
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")


def apply_cannot_link_guard(ent_text: str, doc_text: str) -> str:
    """Apply hard Cannot-Link disambiguation for homonymous Sumatra entities."""
    low = ent_text.lower()
    doc_low = doc_text.lower()
    if "siguntur" in low or "singoentoer" in low:
        if any(k in doc_low for k in ("taroesan", "bajang", "nangsatti", "padang", "sillida", "salido", "painan")):
            return "SIGUNTUR_PESISIR"
        return "SIGUNTUR_DHARMASRAYA"
    if "jamboe" in low or "jambu" in low:
        if any(k in doc_low for k in ("baros", "barus", "behuwden", "sinkel", "singkil")):
            return "SOUTAN_DI_JAMBOE_BARUS_NON_JL"
        return "JAMBU_LIPO_OR_UNRESOLVED_CHECK"
    if "abdul jal" in low or "abdoel jal" in low:
        if any(k in doc_low for k in ("oulaccan", "oulacan", "oulauan", "ulakan", "radja gering", "baginda malim")):
            return "SOUTHAN_ABDUL_JALIEL_ULAKAN_NON_GALLOP_PAGARUYUNG"
        return "ABDUL_JALIL_CHECK_PAGARUYUNG_VS_SIAK"
    if "cambang" in low or "kambang" in low:
        if any(k in doc_low for k in ("boegis", "slavin", "slavinne", "testateur", "emancipeer")):
            return "SLAVINNE_CAMBANG_BOEGIS_NON_KAMBANG_PESISIR"
    if "bantam" in low or "bantheim" in low or "bantajan" in low:
        if any(k in doc_low for k in ("indrapoura", "aijerhadje", "de lima", "maijutter", "cambang", "bantheim", "bantajan")):
            return "BANTAL_SUMATRA_NON_BANTEN_JAVA"
    if "songij limoen" in low or "tannamera" in low:
        if any(k in doc_low for k in ("gassang", "ticou", "manghoussij")):
            return "SUNGAI_LIMAU_PARIAMAN_NON_LIMUN_JAMBI"
    if "dato van sumatras" in low or "onder dato" in doc_low and "sumatras west" in low:
        return "DUTCH_DATE_PHRASE_NON_DATUK"
    if "teco" in low or "teko" in low:
        if any(k in doc_low for k in ("bencalis", "siac", "siaco", "malacca")):
            return "PANGLIMA_TEKO_BENGKALIS_SIAK_NON_TIKU"
    if "jallier" in low or "iallier" in low or "pallier" in low:
        if any(k in doc_low for k in ("1771", "samarang", "oud panglima", "palm")):
            return "RADJA_JALLIER_PADANG_1770S_NON_GASAN_1760"
    return "PASS"


def load_place_registry(
    path: Path = PLACE_REGISTRY_PATH,
) -> tuple[set[str], dict[str, tuple[str, str]]]:
    """Load westkust_places_v2.json into lowercased variant set and canonical lookup map."""
    data = json.loads(path.read_text(encoding="utf-8"))
    known_variants: set[str] = set()
    variant_to_place: dict[str, tuple[str, str]] = {}
    for pl in data.get("places", []):
        pid = pl.get("place_id", "")
        canon = pl.get("canonical_label", "")
        if not pid or not canon:
            continue
        candidates = [canon] + list(pl.get("source_variants", []))
        for raw_v in candidates:
            v = raw_v.strip().lower()
            if not v:
                continue
            known_variants.add(v)
            variant_to_place.setdefault(v, (pid, canon))
    return known_variants, variant_to_place


def load_known_actors(
    adat_path: Path = ADAT_TREE_PATH,
    proso_path: Path = PROSOPOGRAPHY_PATH,
) -> list[str]:
    """Load normalized lowercased actor names from adat_tree_seed.json and prosopography_elites.csv."""
    actors: set[str] = set()
    if adat_path.is_file():
        adat = json.loads(adat_path.read_text(encoding="utf-8"))
        for h in adat.get("holders", []):
            sf = (h.get("source_form") or "").strip().lower()
            if sf:
                actors.add(sf)
        for al in adat.get("alias_statements", []):
            for af in al.get("alias_forms", []):
                afs = str(af).strip().lower()
                if afs:
                    actors.add(afs)
    if proso_path.is_file():
        with proso_path.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                dn = (row.get("display_name") or "").strip().lower()
                if dn:
                    actors.add(dn)
    return sorted(actors)


def build_voc_nlp(
    place_variants_map: dict[str, tuple[str, str]] | None = None,
    enable_parser: bool = False,
) -> spacy.language.Language:
    """Build nl_core_news_lg pipeline with VOC-Sumatra EntityRuler."""
    disable = [] if enable_parser else ["parser"]
    nlp = spacy.load("nl_core_news_lg", disable=disable)
    if not enable_parser and "sentencizer" not in nlp.pipe_names:
        nlp.add_pipe("sentencizer")

    ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})
    patterns: list[dict[str, Any]] = list(DOMAIN_PATTERNS)

    if place_variants_map:
        seen_pat: set[str] = set()
        for var in place_variants_map:
            if len(var) < 4 or var in HISTORICAL_DUTCH_STOPWORDS:
                continue
            toks = [t for t in var.split() if t]
            if not toks or any(t in HISTORICAL_DUTCH_STOPWORDS for t in toks):
                continue
            if len(toks) > 3:
                continue
            key = " ".join(toks)
            if key in seen_pat:
                continue
            seen_pat.add(key)
            patterns.append({
                "label": "POLITY_LOC",
                "pattern": [{"LOWER": t} for t in toks],
            })

    ruler.add_patterns(patterns)
    return nlp


def strip_htr_extract_lines(raw_text: str) -> str:
    """Strip leading # metadata lines and optional line_id\\t prefix from htr_extracts."""
    lines: list[str] = []
    for line in raw_text.splitlines():
        if line.startswith("#"):
            continue
        if "\t" in line:
            line = line.split("\t", 1)[1]
        line = line.strip()
        if line:
            lines.append(line)
    return " ".join(lines)


def chunk_text(text: str, max_chars: int = 80000) -> list[str]:
    """Split large text into chunks <= max_chars on whitespace boundaries."""
    if len(text) <= max_chars:
        return [text] if text else []
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            ws = text.rfind(" ", start, end)
            if ws > start + max_chars // 2:
                end = ws
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks
