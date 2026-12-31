#!/usr/bin/env python3
"""Full West Coast (Sumatra's Westkust) spaCy Mining Pipeline across all 149 VOC HTR ZIPs."""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import spacy
from rapidfuzz import fuzz
from spacy.matcher import Matcher

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spacy_voc_core import (
    DOMAIN_PATTERNS,
    EPISTEMIC_STATUS,
    HISTORICAL_DUTCH_STOPWORDS,
    HTR_EXT_DIR,
    ROOT,
    apply_cannot_link_guard,
    assert_no_overclaim,
    chunk_text,
    load_known_actors,
    load_place_registry,
)

REGEN_SWEEP_JSON = ROOT / "data/research/regen_swk/regen_htr_sweep.json"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"

OUT_TOPONYMS_CSV = ROOT / "data/research/spacy_westkust_full_toponyms.csv"
OUT_ACTORS_CSV = ROOT / "data/research/spacy_westkust_full_actors.csv"
OUT_TRIPLETS_CSV = ROOT / "data/research/spacy_westkust_full_triplets.csv"
OUT_COMMODITIES_CSV = ROOT / "data/research/spacy_westkust_full_commodities.csv"
OUT_JSON = ROOT / "data/research/spacy_westkust_full_summary.json"

WESTKUST_RELEVANCE_RE = re.compile(
    r"\b(westkust|westcust|padang\w*|sillida|salido|painan|pijnang|priaman|pariaman|"
    r"baros|barus|singkel|chinckel|ticou|tiko|passaman|pasaman|air\s*bangis|ayer\s*bangis|"
    r"natt[ae]r|natal|oulacc?an|ulakan|pauw|pauh|cottateng\w*|koto\s*tangah|taroesan|"
    r"troussang\w*|baijang\w*|bayang|batang\s*cap\w*|cambang\w*|kambang|lakit[ae]i?n|"
    r"s[ouie]+rant[ijy]+|pelang[ijy]+|adjer\s*hadj[ai]?|a[ijy]er\s*hadj\w*|sapoelo\w*|"
    r"indrap[ou]+ra|indop[ou]+r[ao]|manj?o?ut[ao]|majutt?a|pagg?er\w*jong\w*|sourou?ass[ao]|"
    r"song[iy]\s*pag\w*|panglima|regent\w*|ponglou\w*|penghulu|goud|peper|zout)\b",
    re.I,
)

PLACE_HEAD_NOUNS = {
    "negorij", "negorije", "negrij", "dorp", "plaatse", "rivier", "land",
    "rijk", "rijkje", "gebergte", "district", "landschap", "baai", "eiland", "comptoir",
}
PREPOSITION_TOKENS = {"tot", "uijt", "uyt", "na", "naar", "te", "van", "de", "het", "den", "en", "der"}
TITLE_PREFIXES = {
    "radja", "raja", "sultan", "soutan", "sutan", "panglima", "panghoulou",
    "pongloe", "penghulu", "regent", "hoofd", "hooft", "dato", "datuk",
    "depati", "koning", "keijser", "keyser", "baginda", "bagenda", "marah",
    "mara", "maharadja", "tuanku", "toeankoe", "temenggung", "tommagon",
    "bendahara", "bandara",
}
TRAILING_NOISE = {"van", "tot", "te", "de", "den", "het", "en", "der", "des", "die", "dat", "ende"}
EXTRA_STOPWORDS = HISTORICAL_DUTCH_STOPWORDS | {
    "nederlands", "oostindische", "indische", "europa", "hollands", "hollandse",
    "engelse", "franse", "portugese", "chineese", "chinees", "maleijtse", "maleytse",
    "inlants", "inlandse", "inlanders", "compagnies", "edelhede", "edelheden",
    "hoogedel", "hoogedele", "agtb", "agtbare", "voormelde", "gemelte", "voornoemde",
    "ondergeschreven", "present", "presentie", "dato", "jan", "febr", "maart", "apr",
    "junij", "julij", "aug", "octob", "novemb", "decemb", "xber", "9ber", "8ber", "7ber",
}

CONFLICT_STEM_RE = re.compile(
    r"^(bann?e\w*|gebann?\w*|verbann?\w*|afgeset\w*|afgezet\w*|afzett\w*|"
    r"arrestr\w*|g'?arrest\w*|oorlog\w*|rebell?\w*|opstand\w*|verja[ae]g\w*|"
    r"v[ijy]and\w*|overval\w*|vermoord\w*|doodgeslag\w*|plunder\w*|"
    r"sluikhandel|morshandel|beleger\w*|straff?\w*|gevangen|vlugt\w*|gevlugt|"
    r"verbrand\w*|verwoest\w*|verdistrueer\w*)$",
    re.I,
)
DIPLOMACY_STEM_RE = re.compile(
    r"^(contract\w*|verdrag\w*|vrede|vr[ijy]ndschap\w*|allianti\w*|verzegel\w*|"
    r"zegel\w*|segel\w*|be[eë]dig\w*|eed\w*|send\w*|gezond\w*|gesond\w*|"
    r"gezant\w*|gesant\w*|ambassadeur\w*|schr[ijy]v\w*|geschrev\w*|brie[fv]\w*|"
    r"missi[ev]+\w*|geschenk\w*|schenkag\w*|recogniti[eë]\w*|bevestig\w*|"
    r"aangestel\w*|aanstell\w*|bescherm\w*)$",
    re.I,
)

DUTCH_NUM_WORDS: set[str] = {
    "een", "twee", "drie", "vier", "vijf", "ses", "zes", "seven", "zeven",
    "agt", "acht", "negen", "tien", "twintig", "dertig", "veertig",
    "vijftig", "honderd", "hondert", "duijzend", "duizend",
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
YEAR_RE = re.compile(r"\b(1[6-7]\d{2})\b")
VOC_TERMS = {"compagnie", "comp", "batavia", "ed", "edele", "generale"}

WESTKUST_ZONE_MAP: dict[str, str] = {
    "Baros": "UTARA_SINGKIL_BAROS_NATAL",
    "Singkel": "UTARA_SINGKIL_BAROS_NATAL",
    "Sorkam": "UTARA_SINGKIL_BAROS_NATAL",
    "Natal": "UTARA_SINGKIL_BAROS_NATAL",
    "Air Bangis": "UTARA_SINGKIL_BAROS_NATAL",
    "Nias": "UTARA_SINGKIL_BAROS_NATAL",
    "Pasaman": "TENGAH_PASAMAN_PADANG",
    "Tiku": "TENGAH_PASAMAN_PADANG",
    "Pariaman": "TENGAH_PASAMAN_PADANG",
    "Ulakan": "TENGAH_PASAMAN_PADANG",
    "Koto Tangah": "TENGAH_PASAMAN_PADANG",
    "Pauh": "TENGAH_PASAMAN_PADANG",
    "Padang": "TENGAH_PASAMAN_PADANG",
    "Tarusan": "SELATAN_BANDA_SAPULUAH",
    "Bayang–Lumpo": "SELATAN_BANDA_SAPULUAH",
    "Salido (Koridor Muara–Cingkuk)": "SELATAN_BANDA_SAPULUAH",
    "Tambang Emas Salido (Boven/Beneden Pagger)": "SELATAN_BANDA_SAPULUAH",
    "Pulau Cingkuk": "SELATAN_BANDA_SAPULUAH",
    "Painan": "SELATAN_BANDA_SAPULUAH",
    "Batang Kapas": "SELATAN_BANDA_SAPULUAH",
    "Kambang": "SELATAN_BANDA_SAPULUAH",
    "Lakitan": "SELATAN_BANDA_SAPULUAH",
    "Surantiah": "SELATAN_BANDA_SAPULUAH",
    "Banda Sapuluah (Sepuluh Bandar)": "SELATAN_BANDA_SAPULUAH",
    "Air Haji": "SELATAN_BANDA_SAPULUAH",
    "Pelangai": "SELATAN_BANDA_SAPULUAH",
    "Indrapura": "INDRAPURA_ANAK_SUNGAI",
    "Manjuto": "INDRAPURA_ANAK_SUNGAI",
    "Anak Sungai": "INDRAPURA_ANAK_SUNGAI",
    "Pagaruyung": "PEDALAMAN_DAREK",
    "Saruaso": "PEDALAMAN_DAREK",
    "Sungai Tarab": "PEDALAMAN_DAREK",
    "Sungai Pagu": "PEDALAMAN_DAREK",
    "Agam": "PEDALAMAN_DAREK",
    "Koto Gadang": "PEDALAMAN_DAREK",
    "XIII Koto": "PEDALAMAN_DAREK",
    "Batipuah": "PEDALAMAN_DAREK",
    "Minangkabau": "PEDALAMAN_DAREK",
}


def build_fast_nlp(variant_to_place: dict[str, tuple[str, str]]) -> spacy.language.Language:
    nlp = spacy.load(
        "nl_core_news_lg",
        disable=["tok2vec", "morphologizer", "tagger", "parser", "attribute_ruler", "lemmatizer", "ner"],
    )
    nlp.add_pipe("sentencizer")
    ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True})
    patterns: list[dict[str, Any]] = list(DOMAIN_PATTERNS)
    seen: set[str] = set()
    for var in variant_to_place:
        if len(var) < 4 or var in EXTRA_STOPWORDS:
            continue
        toks = [t for t in var.split() if t]
        if not toks or len(toks) > 3 or any(t in EXTRA_STOPWORDS for t in toks):
            continue
        key = " ".join(toks)
        if key in seen:
            continue
        seen.add(key)
        patterns.append({"label": "POLITY_LOC", "pattern": [{"LOWER": t} for t in toks]})
    # Extra Southern & Northern Westkust patterns
    patterns.extend([
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^(adjer|a[ijy]er)$"}}, {"LOWER": {"REGEX": r"^hadd?j[ai]?$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^pelang[ijy]+$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^s[ouie]+rant[ijy]+a?h?$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^lakit[ae]i?n$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^cambangh?$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^batang$"}}, {"LOWER": {"REGEX": r"^cap[ae]s?$"}}]},
        {"label": "POLITY_LOC", "pattern": [{"LOWER": {"REGEX": r"^natt[ae]r$"}}]},
    ])
    ruler.add_patterns(patterns)
    return nlp


def build_matcher(nlp: spacy.language.Language) -> Matcher:
    matcher = Matcher(nlp.vocab)
    prep_pat = {"LOWER": {"IN": ["tot", "uijt", "uyt", "na", "naar", "te", "van"]}}
    art_pat = {"LOWER": {"IN": ["de", "het", "den"]}, "OP": "?"}
    head_pat = {"LOWER": {"IN": sorted(PLACE_HEAD_NOUNS)}}
    cap_tok = {"IS_ALPHA": True, "IS_TITLE": True, "LENGTH": {">=": 3}}

    matcher.add("TOPONYM_LOC_PHRASE_1", [[prep_pat, art_pat, head_pat, cap_tok]])
    matcher.add("TOPONYM_LOC_PHRASE_2", [[prep_pat, art_pat, head_pat, cap_tok, cap_tok]])

    title_pat = {"LOWER": {"IN": sorted(TITLE_PREFIXES)}}
    link_pat = {"LOWER": {"IN": ["van", "tot", "te"]}}
    matcher.add("TOPONYM_TITLE_LOC_1", [[title_pat, link_pat, cap_tok]])
    matcher.add("TOPONYM_TITLE_LOC_2", [[title_pat, link_pat, cap_tok, cap_tok]])

    elite_title_pat = {"LOWER": {"IN": sorted(TITLE_PREFIXES - {"hoofd", "hooft"})}}
    matcher.add("ELITE_ACTOR_1", [[elite_title_pat, cap_tok]])
    matcher.add("ELITE_ACTOR_2", [[elite_title_pat, cap_tok, cap_tok]])
    matcher.add("ELITE_ACTOR_3", [[elite_title_pat, cap_tok, cap_tok, cap_tok]])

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


def clean_toponym(tokens: list[str]) -> str:
    cut = 0
    for idx, tok in enumerate(tokens):
        low = tok.lower()
        if low in PLACE_HEAD_NOUNS or low in {"van", "tot", "te"}:
            cut = idx + 1
    tail = tokens[cut:] if cut < len(tokens) else tokens
    while tail and tail[-1].lower() in TRAILING_NOISE:
        tail.pop()
    while tail and tail[0].lower() in PREPOSITION_TOKENS:
        tail.pop(0)
    return " ".join(tail).strip()


def clean_actor(tokens: list[str]) -> str:
    toks = list(tokens)
    while toks and toks[-1].lower() in TRAILING_NOISE:
        toks.pop()
    return " ".join(toks).strip()


def is_valid_surface(text: str) -> bool:
    if len(text) < 4:
        return False
    toks = text.split()
    if not toks or all(t.isupper() for t in toks):
        return False
    if all(t.lower() in EXTRA_STOPWORDS for t in toks):
        return False
    if len(toks) == 1 and toks[0].lower() in EXTRA_STOPWORDS:
        return False
    return True


def is_num_token(tok_text: str) -> bool:
    low = tok_text.lower().strip(":.,-–—;")
    if not low:
        return False
    return bool(re.fullmatch(r"\d+(?:[.,:/]\d+)?[½¼¾]?|[½¼¾]", low)) or low in DUTCH_NUM_WORDS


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
        if "adjer" in low or ("hadj" in low and ("aier" in low or "ayer" in low or "ajer" in low)):
            return "Air Haji"
        if "pelang" in low:
            return "Pelangai"
        if "rant" in low:
            return "Surantiah"
        if "lakit" in low or "cakit" in low or "calit" in low:
            return "Lakitan"
        if "cambang" in low or "kambang" in low:
            return "Kambang"
        if "batang" in low and "cap" in low:
            return "Batang Kapas"
        if "natt" in low or "natal" in low:
            return "Natal"
        if "pagg" in low or "pagger" in low:
            return "Pagaruyung"
        if "sourou" in low or "soeroe" in low or "saruaso" in low:
            return "Saruaso"
        if "song" in low and "pag" in low:
            return "Sungai Pagu"
        if "sillid" in low or "sylid" in low or "salido" in low:
            return "Salido (Koridor Muara–Cingkuk)"
        if "padang" in low:
            return "Padang"
        if "indrap" in low or "jndrap" in low:
            return "Indrapura"
        if "jamb" in low and "soutan" not in low:
            return "Jambi"
        if "sigunt" in low:
            return "Siguntur"
        return ent_text.strip()
    return None


def main() -> None:
    t0 = time.time()
    known_place_variants, variant_to_place = load_place_registry()
    known_actors = load_known_actors()
    nlp = build_fast_nlp(variant_to_place)
    matcher = build_matcher(nlp)

    # Memoized fuzzy checks for high throughput
    place_cache: dict[str, bool] = {}
    actor_cache: dict[str, bool] = {}

    def check_known_place(cand: str) -> bool:
        low = cand.lower()
        res = place_cache.get(low)
        if res is not None:
            return res
        if low in known_place_variants:
            place_cache[low] = True
            return True
        for kv in known_place_variants:
            if abs(len(low) - len(kv)) <= 5 and fuzz.ratio(low, kv) >= 84:
                place_cache[low] = True
                return True
        place_cache[low] = False
        return False

    def check_known_actor(cand: str) -> bool:
        low = cand.lower()
        res = actor_cache.get(low)
        if res is not None:
            return res
        if low in known_actors:
            actor_cache[low] = True
            return True
        for ka in known_actors:
            if fuzz.token_set_ratio(low, ka) >= 84:
                actor_cache[low] = True
                return True
        actor_cache[low] = False
        return False

    regen_data = json.loads(REGEN_SWEEP_JSON.read_text(encoding="utf-8"))
    invs_regen = {str(it.get("inv", "")).strip() for it in regen_data.get("items", []) if it.get("inv")}
    invs_ext = {
        p.name.split("_")[-2]
        for p in HTR_EXT_DIR.glob("*.txt")
        if len(p.name.split("_")) >= 2 and p.name.split("_")[-2].isdigit()
    }
    avail_invs = sorted((invs_regen | invs_ext) & {p.stem for p in HTR_ZIP_DIR.glob("*.zip")})

    total_pages = 0
    relevant_pages = 0

    topo_agg: dict[str, dict[str, Any]] = {}
    actor_agg: dict[tuple[str, str], dict[str, Any]] = {}
    triplets: list[dict[str, Any]] = []
    commodities: list[dict[str, Any]] = []
    zone_folio_counts: Counter[str] = Counter()
    cannot_link_counts: Counter[str] = Counter()

    for inv in avail_invs:
        zpath = HTR_ZIP_DIR / f"{inv}.zip"
        with zipfile.ZipFile(zpath, "r") as zf:
            members = sorted(m for m in zf.namelist() if m.endswith(".txt"))
            for member in members:
                total_pages += 1
                raw = zf.read(member).decode("utf-8", errors="ignore")
                text = " ".join(raw.split())
                if len(text) < 80 or not WESTKUST_RELEVANCE_RE.search(text):
                    continue
                relevant_pages += 1
                base = member.replace("\\", "/").split("/")[-1]
                folio_id = base if base.startswith("NL-HaNA") else f"NL-HaNA_1.04.02_{inv}_{base}"
                ym_doc = YEAR_RE.search(text[:500])
                doc_year = ym_doc.group(1) if ym_doc else ""

                for chunk in chunk_text(text, max_chars=80000):
                    doc = nlp(chunk)
                    matches = matcher(doc)

                    # 1 & 2. Toponyms and Actors
                    per_cat: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
                    for mid, start, end in matches:
                        rname = nlp.vocab.strings[mid]
                        span = doc[start:end]
                        toks = [t.text for t in span]
                        if rname.startswith("TOPONYM_"):
                            cat = "WESTKUST_TOPONYM"
                            surf = clean_toponym(toks)
                            if not is_valid_surface(surf) or check_known_place(surf):
                                continue
                        elif rname.startswith("ELITE_ACTOR_"):
                            cat = "WESTKUST_ELITE_ACTOR"
                            surf = clean_actor(toks)
                            if not is_valid_surface(surf):
                                continue
                            if any(b in surf.lower() for b in ("comptoir", "negorij", "padang", "batavia", "compagnie")):
                                continue
                            if check_known_actor(surf):
                                continue
                        else:
                            cat = "WESTKUST_SUBALTERN_ACTOR"
                            surf = clean_actor(toks)
                            if not is_valid_surface(surf):
                                continue
                        per_cat[cat].append((span.start_char, span.end_char, surf))

                    for cat, spans in per_cat.items():
                        spans.sort(key=lambda x: (x[0], -(x[1] - x[0])))
                        last_end = -1
                        for sc, ec, surf in spans:
                            if sc < last_end:
                                continue
                            last_end = ec
                            nkey = re.sub(r"\s+", " ", surf.lower()).strip()
                            guard = apply_cannot_link_guard(surf, chunk)
                            if guard != "PASS":
                                cannot_link_counts[guard] += 1
                            if cat == "WESTKUST_TOPONYM":
                                ent = topo_agg.get(nkey)
                                if ent is None:
                                    topo_agg[nkey] = {
                                        "surface_counts": Counter(),
                                        "freq": 0,
                                        "folios": set(),
                                        "sample_folios": [],
                                        "guard": guard,
                                        "snippet": chunk[max(0, sc - 50) : min(len(chunk), ec + 90)],
                                    }
                                    ent = topo_agg[nkey]
                                ent["surface_counts"][surf] += 1
                                ent["freq"] += 1
                                ent["folios"].add(folio_id)
                                if folio_id not in ent["sample_folios"] and len(ent["sample_folios"]) < 5:
                                    ent["sample_folios"].append(folio_id)
                            else:
                                a_ent = actor_agg.get((cat, nkey))
                                if a_ent is None:
                                    actor_agg[(cat, nkey)] = {
                                        "category": cat,
                                        "surface_counts": Counter(),
                                        "freq": 0,
                                        "folios": set(),
                                        "sample_folios": [],
                                        "guard": guard,
                                        "snippet": chunk[max(0, sc - 50) : min(len(chunk), ec + 90)],
                                    }
                                    a_ent = actor_agg[(cat, nkey)]
                                a_ent["surface_counts"][surf] += 1
                                a_ent["freq"] += 1
                                a_ent["folios"].add(folio_id)
                                if folio_id not in a_ent["sample_folios"] and len(a_ent["sample_folios"]) < 5:
                                    a_ent["sample_folios"].append(folio_id)

                    # Zone presence for this folio
                    seen_zones_doc: set[str] = set()
                    for ent in doc.ents:
                        canon = resolve_entity_canonical(ent.text, ent.label_, variant_to_place)
                        if canon and canon in WESTKUST_ZONE_MAP:
                            seen_zones_doc.add(WESTKUST_ZONE_MAP[canon])
                    for z in seen_zones_doc:
                        zone_folio_counts[z] += 1

                    # 3 & 4. Sentence-level Triplets and Commodities
                    for sent in doc.sents:
                        stext = " ".join(sent.text.split())
                        if len(stext) < 18:
                            continue
                        ym = YEAR_RE.search(stext)
                        yhint = ym.group(1) if ym else doc_year

                        sent_trigs: list[tuple[str, str, int]] = []
                        for tok in sent:
                            low = tok.lower_
                            if CONFLICT_STEM_RE.match(low):
                                sent_trigs.append((low, "CONFLICT", -1))
                            elif DIPLOMACY_STEM_RE.match(low):
                                sent_trigs.append((low, "DIPLOMACY_ALLIANCE", 1))

                        ent_recs: list[dict[str, Any]] = []
                        seen_c: set[str] = set()
                        for ent in sent.ents:
                            canon = resolve_entity_canonical(ent.text, ent.label_, variant_to_place)
                            if not canon:
                                continue
                            guard = apply_cannot_link_guard(ent.text, stext)
                            if guard == "SIGUNTUR_PESISIR":
                                canon = "Siguntur (Pesisir)"
                            elif guard == "SIGUNTUR_DHARMASRAYA":
                                canon = "Siguntur (Dharmasraya)"
                            elif guard == "SOUTAN_DI_JAMBOE_BARUS_NON_JL":
                                canon = "Soutan di Jamboe (Barus)"
                            elif guard == "SLAVINNE_CAMBANG_BOEGIS_NON_KAMBANG_PESISIR":
                                continue
                            if guard != "PASS":
                                cannot_link_counts[guard] += 1
                            if canon in seen_c:
                                continue
                            seen_c.add(canon)
                            ent_recs.append({"canon": canon, "start": ent.start, "guard": guard})

                        if "VOC" not in seen_c:
                            for tok in sent:
                                if tok.lower_ in {"compagnie", "batavia"}:
                                    ent_recs.append({"canon": "VOC", "start": tok.i, "guard": "PASS"})
                                    seen_c.add("VOC")
                                    break

                        if sent_trigs and len(ent_recs) >= 2:
                            ent_recs.sort(key=lambda e: e["start"])
                            ea, eb = ent_recs[0], ent_recs[1]
                            if ea["canon"] != eb["canon"]:
                                trig, cat_t, sign = sent_trigs[0]
                                gcomb = "|".join(sorted(g for g in (ea["guard"], eb["guard"]) if g != "PASS")) or "PASS"
                                triplets.append({
                                    "folio": folio_id,
                                    "year_hint": yhint,
                                    "entity_a": ea["canon"],
                                    "action_trigger": trig,
                                    "action_category": cat_t,
                                    "sign": str(sign),
                                    "entity_b": eb["canon"],
                                    "cannot_link_guard": gcomb,
                                    "epistemic_status": EPISTEMIC_STATUS,
                                    "sentence_snippet": stext[:200],
                                })

                        # Commodities
                        stoks = list(sent)
                        comm_hits = [t for t in stoks if COMMODITY_RE.match(t.text)]
                        loc_canon = next((e["canon"] for e in ent_recs if e["canon"] != "VOC"), "UNSPECIFIED_IN_SENTENCE")
                        for idx, tok in enumerate(stoks):
                            is_w = bool(WEIGHT_MEASURE_UNIT_RE.match(tok.text))
                            is_f = bool(FISCAL_UNIT_RE.match(tok.text))
                            if not (is_w or is_f):
                                continue
                            if is_w and not comm_hits:
                                continue
                            num_tok = None
                            for off in (-1, -2, 1, 2):
                                j = idx + off
                                if 0 <= j < len(stoks) and is_num_token(stoks[j].text):
                                    num_tok = stoks[j].text.strip(":.,-–—;")
                                    break
                            if not num_tok:
                                continue
                            if comm_hits:
                                clabel = min(comm_hits, key=lambda c: abs(c.i - tok.i)).text.lower()
                            else:
                                clabel = "FISCAL_CURRENCY_UNSPECIFIED"
                            commodities.append({
                                "folio": folio_id,
                                "year_hint": yhint,
                                "polity_loc": loc_canon,
                                "quantity_raw": num_tok,
                                "unit": tok.text.lower(),
                                "commodity": clabel,
                                "epistemic_status": EPISTEMIC_STATUS,
                                "sentence_snippet": stext[:200],
                            })

    # Write Toponyms CSV
    topo_rows = []
    for _, ent in topo_agg.items():
        if ent["freq"] < 2:
            continue
        surf = ent["surface_counts"].most_common(1)[0][0]
        topo_rows.append({
            "surface_form": surf,
            "freq": ent["freq"],
            "folio_count": len(ent["folios"]),
            "cannot_link_guard": ent["guard"],
            "epistemic_status": EPISTEMIC_STATUS,
            "sample_folios": "|".join(ent["sample_folios"]),
            "sample_snippet": ent["snippet"][:180],
        })
    topo_rows.sort(key=lambda r: (-r["freq"], -r["folio_count"], r["surface_form"]))
    for i, r in enumerate(topo_rows, 1):
        r["toponym_id"] = f"WKT-{i:04d}"
    with OUT_TOPONYMS_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = ["toponym_id", "surface_form", "freq", "folio_count", "cannot_link_guard", "epistemic_status", "sample_folios", "sample_snippet"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(topo_rows)
    assert_no_overclaim(OUT_TOPONYMS_CSV.read_text(encoding="utf-8"))

    # Write Actors CSV
    actor_rows = []
    for _, ent in actor_agg.items():
        if ent["freq"] < 2:
            continue
        surf = ent["surface_counts"].most_common(1)[0][0]
        actor_rows.append({
            "category": ent["category"],
            "surface_form": surf,
            "freq": ent["freq"],
            "folio_count": len(ent["folios"]),
            "cannot_link_guard": ent["guard"],
            "epistemic_status": EPISTEMIC_STATUS,
            "sample_folios": "|".join(ent["sample_folios"]),
            "sample_snippet": ent["snippet"][:180],
        })
    actor_rows.sort(key=lambda r: (-r["freq"], -r["folio_count"], r["category"], r["surface_form"]))
    for i, r in enumerate(actor_rows, 1):
        r["actor_id"] = f"WKA-{i:04d}"
    with OUT_ACTORS_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = ["actor_id", "category", "surface_form", "freq", "folio_count", "cannot_link_guard", "epistemic_status", "sample_folios", "sample_snippet"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(actor_rows)
    assert_no_overclaim(OUT_ACTORS_CSV.read_text(encoding="utf-8"))

    # Write Triplets CSV
    for i, t in enumerate(triplets, 1):
        t["triplet_id"] = f"WKTR-{i:05d}"
    with OUT_TRIPLETS_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = ["triplet_id", "folio", "year_hint", "entity_a", "action_trigger", "action_category", "sign", "entity_b", "cannot_link_guard", "epistemic_status", "sentence_snippet"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(triplets)
    assert_no_overclaim(OUT_TRIPLETS_CSV.read_text(encoding="utf-8"))

    # Write Commodities CSV
    for i, c in enumerate(commodities, 1):
        c["qty_id"] = f"WKQ-{i:05d}"
    with OUT_COMMODITIES_CSV.open("w", encoding="utf-8", newline="") as f:
        fields = ["qty_id", "folio", "year_hint", "polity_loc", "quantity_raw", "unit", "commodity", "epistemic_status", "sentence_snippet"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(commodities)
    assert_no_overclaim(OUT_COMMODITIES_CSV.read_text(encoding="utf-8"))

    # Aggregate Dyads & Explicit Commodities
    dyad_stats: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"pos": 0, "neg": 0, "total": 0, "triggers": Counter()}
    )
    for t in triplets:
        a, b = sorted([t["entity_a"], t["entity_b"]])
        d = dyad_stats[(a, b)]
        d["total"] += 1
        if t["sign"] == "1":
            d["pos"] += 1
        else:
            d["neg"] += 1
        d["triggers"][t["action_trigger"]] += 1

    top25_dyads = [
        {
            "entity_pair": f"{a} <-> {b}",
            "total_mentions": st["total"],
            "diplomacy_pos": st["pos"],
            "conflict_neg": st["neg"],
            "top_triggers": [k for k, _ in st["triggers"].most_common(4)],
            "epistemic_status": EPISTEMIC_STATUS,
        }
        for (a, b), st in sorted(dyad_stats.items(), key=lambda x: -x[1]["total"])[:25]
    ]

    elite_rows = [r for r in actor_rows if r["category"] == "WESTKUST_ELITE_ACTOR"]
    sub_rows = [r for r in actor_rows if r["category"] == "WESTKUST_SUBALTERN_ACTOR"]
    explicit_comm = [c for c in commodities if c["commodity"] != "FISCAL_CURRENCY_UNSPECIFIED"]
    comm_by_type = Counter(c["commodity"] for c in commodities)
    comm_by_polity = Counter(c["polity_loc"] for c in explicit_comm if c["polity_loc"] != "UNSPECIFIED_IN_SENTENCE")
    sign_counts = Counter(t["action_category"] for t in triplets)

    elapsed = round(time.time() - t0, 2)
    summary = {
        "schema": "spacy_westkust_full_mining_v1",
        "epistemic_status": EPISTEMIC_STATUS,
        "source_tier": "HTR_UNCHECKED",
        "elapsed_seconds": elapsed,
        "zips_scanned": len(avail_invs),
        "pages_scanned": total_pages,
        "relevant_westkust_pages": relevant_pages,
        "zone_folio_counts": dict(zone_folio_counts),
        "counts": {
            "unique_toponyms_ge2": len(topo_rows),
            "unique_elite_actors_ge2": len(elite_rows),
            "unique_subaltern_actors_ge2": len(sub_rows),
            "triplets_total": len(triplets),
            "unique_signed_dyads": len(dyad_stats),
            "commodities_total": len(commodities),
            "explicit_non_unspecified_commodities": len(explicit_comm),
        },
        "triplets_by_category": dict(sign_counts),
        "commodities_by_type": dict(comm_by_type.most_common(20)),
        "explicit_commodities_top_polities": dict(comm_by_polity.most_common(20)),
        "cannot_link_disambiguations_triggered": dict(cannot_link_counts),
        "top25_toponyms": topo_rows[:25],
        "top25_elite_actors": elite_rows[:25],
        "top25_subaltern_actors": sub_rows[:25],
        "top25_dyadic_signed_pairs": top25_dyads,
        "top25_explicit_commodities": [c for c in explicit_comm if c["polity_loc"] != "UNSPECIFIED_IN_SENTENCE"][:25],
    }
    summary_text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    assert_no_overclaim(summary_text)
    OUT_JSON.write_text(summary_text, encoding="utf-8")

    print(
        f"Full Westkust spaCy mining done in {elapsed}s | zips={len(avail_invs)} | "
        f"pages={total_pages} (relevant={relevant_pages}) | "
        f"toponyms_ge2={len(topo_rows)} | elites_ge2={len(elite_rows)} | sub_ge2={len(sub_rows)} | "
        f"triplets={len(triplets)} ({len(dyad_stats)} dyads) | commodities={len(commodities)}"
    )


if __name__ == "__main__":
    main()
