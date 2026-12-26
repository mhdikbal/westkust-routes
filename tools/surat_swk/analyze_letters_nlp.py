#!/usr/bin/env python3
"""Mesin Analisis Dual-Track NLP untuk Korpus Surat Penguasa Lokal SWK (Darek × Rantau × Pasisia).

Jalur 1 (Transparan / Audit per Kata):
- Normalisator ortografi Belanda VOC abad XVII–XVIII + Snowball DutchStemmer
- Normalisator Melayu–Minangkabau + PySastrawi Stemmer
- Auto-Glossary Tagging memakai `epistolary_glossary_wnt.json` + RapidFuzz
- Profil Nada Epistoler 5 Dimensi dengan pemisahan formulaik sopan santun (`polite_protest_paradox`)

Jalur 2 (Semantik Historis di Laptop Apple M2 Pro):
- `emanjavacas/GysBERT-v2` (PyTorch MPS / CPU) -> mean-pooled contextual embeddings
- Uji silang kemiripan kosinus terhadap 5 prototipe wacana diplomatik VOC
- Proyeksi 2D PCA (`scikit-learn`), 3 surat terdekat (`nearest_neighbors`), TF-IDF per zona, & metrik jejaring (`networkx`)
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import networkx as nx
import numpy as np
import snowballstemmer
import torch
from rapidfuzz import fuzz
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parents[2]
CORPUS_CSV = ROOT / "data/research/surat_swk/swk_letters_corpus.csv"
GLOSSARY_JSON = ROOT / "data/research/surat_swk/epistolary_glossary_wnt.json"
PLACES_JSON = ROOT / "data/research/place_registry/westkust_places_v2.json"
OUT_JSON = ROOT / "tools/surat_swk/out/surat_data.json"
WEB_OUT_JSON = ROOT / "tools/graph_v2/web/data/surat_data.json"

GYSBERT_MODEL_ID = "emanjavacas/GysBERT-v2"

BANNED_RE = re.compile(
    r"\b(terbukti|dikonfirmasi|terkonfirmasi|mengonfirmasi|membuktikan|identik|pasti|mutlak|tuntas|confirmed|dominan|skor|peringkat)\b|orang yang sama",
    re.IGNORECASE,
)

DUTCH_STEMMER = snowballstemmer.stemmer("dutch")
ID_STEMMER = StemmerFactory().create_stemmer()

VOC_SPELLING_RULES = [
    (r"\bconinck\b", "koning"),
    (r"\bconing\b", "koning"),
    (r"\bvrund\b", "vriend"),
    (r"\bvrundschap\b", "vriendschap"),
    (r"\bvrindschap\b", "vriendschap"),
    (r"\bbrieff\b", "brief"),
    (r"\bbriev\b", "brief"),
    (r"\buijt\b", "uit"),
    (r"\bsijn\b", "zijn"),
    (r"\bsoo\b", "zo"),
    (r"\bvalsche\b", "valse"),
    (r"\bvalsch\b", "vals"),
    (r"\bonverdraeglijck\b", "onverdraaglijk"),
    (r"\bjock\b", "juk"),
    (r"\bgeregtigheijt\b", "gerechtigheid"),
    (r"\bgehoorsaemheijt\b", "gehoorzaamheid"),
    (r"\bonderdanigheijt\b", "onderdanigheid"),
    (r"\btranslaet\b", "translaat"),
    (r"\bgesant\b", "gezant"),
    (r"\bafgesant\b", "afgezant"),
    (r"\bclagen\b", "klagen"),
    (r"\bdreijgen\b", "dreigen"),
    (r"\bversoecken\b", "verzoeken"),
    (r"\bversoek\b", "verzoek"),
    (r"\badsistentie\b", "assistentie"),
    (r"\bvermaagtschapten\b", "maagschap"),
    (r"\bgesegelde\b", "zegel"),
    (r"\bsteenen\b", "steen"),
    (r"\bgrafsteenen\b", "grafsteen"),
    (r"ae", "aa"),
    (r"ck", "k"),
    (r"gh", "g"),
    (r"ij", "y"),
]

MALAY_SPELLING_MAP = {
    "soekoe": "suku",
    "souco": "suku",
    "soucco": "suku",
    "souccos": "suku",
    "pounglou": "penghulu",
    "pounglous": "penghulu",
    "ponglou": "penghulu",
    "ponglous": "penghulu",
    "panghulu": "penghulu",
    "negorij": "nagari",
    "negory": "nagari",
    "radja": "raja",
    "sulthan": "sultan",
    "soltan": "sultan",
    "sulten": "sultan",
    "bandhara": "bendahara",
    "bhandara": "bendahara",
    "datou": "datuk",
    "dato": "datuk",
    "datoe": "datuk",
    "baleij": "balai",
    "sombayen": "sembah",
    "somba": "sembah",
    "carbouw": "kerbau",
}

FORMULAIK_TERMS = {
    "vriendschap", "vrundschap", "vrindschap", "broederschap", "puji-pujian",
    "wasalamoe", "bilgair", "paducca", "siery", "siry", "hormat", "salam",
    "vriendelijke", "hoogachtbare", "vrunden", "groeten", "welwesen",
    "hoogedele", "edele", "eerbied", "onderdanige", "toegenegen",
    "sembah", "sombayen", "paduka", "seri", "sri", "tuan",
}

DISCOURSE_LEXICONS = {
    "KOOPERATIF_ALIANSI": {
        "terms": {
            "verbond", "accord", "accoord", "vrede", "verzoening", "vernieuwen", "renovatie",
            "persekutuan", "persaudaraan", "perdamaian", "damai", "bondgenootschap",
            "rekonsiliasi", "aliansi", "bersekutu", "gesamentlijke",
        },
        "weight": 1.0,
    },
    "PERMOHONAN_BANTUAN": {
        "terms": {
            "verzoeken", "versoecken", "versoek", "bijstand", "bystand", "adsistentie", "hulp",
            "protectie", "protegeeren", "bescherming", "bantuan", "perlindungan", "memohon",
            "mohon", "permohonan", "scheepsmacht", "armada", "toegestaan", "toestaan",
            "veilige", "vrijheden", "vrijgeleide", "gebeden", "bidden", "gunst", "bantu",
        },
        "weight": 0.4,
    },
    "NEGOSIASI_SYARAT": {
        "terms": {
            "gelijck", "gesag", "gerechtigheid", "geregtigheijt", "tol", "tollen",
            "waeggeld", "imposten", "peperprijs", "salimoet", "kesetaraan", "syarat",
            "cukai", "timbangan", "beea", "dagang", "handel", "negotie", "koopmanschap",
            "pajak", "upeti", "somba", "gemagtigden", "blanco", "monopoli", "monopolie",
            "konsesi", "goudmijnen", "leveren", "leverantie", "prijs", "belasting",
            "schuld", "betaling", "batas", "wilayah", "zeebrief", "izin", "niaga",
            "utusan", "gesant", "gezanten", "procuratie", "exclusiven", "voorwaarden",
            "peper", "goud", "kapur", "kemenyan", "timah",
        },
        "weight": 0.0,
    },
    "PROTES_KELUHAN_AUDIT": {
        "terms": {
            "valsch", "valsche", "vals", "onverdraaglijk", "onverdraeglijck", "juk",
            "jock", "klagen", "clagen", "clagten", "klachten", "beklagen", "protesteren",
            "verwerpen", "afgewezen", "ditolak", "membongkar", "palsu", "materai",
            "keluhan", "protes", "menolak", "bravado", "pretended", "exposing",
            "buitensporige", "eyscht", "grafsteenen", "audit", "examineeren",
            "lasten", "bezwaar", "ongelijk", "onrecht", "overlast", "bevreest",
            "geschonden", "moeilijkheden", "moeijelijkheden", "oneenigheden",
            "perselisihan", "tuntutan", "paksaan", "tekanan", "penindasan",
            "keberatan", "melanggar",
        },
        "weight": -0.8,
    },
    "KONFLIK_ANCAMAN_PERINGATAN": {
        "terms": {
            "oorlog", "oorloch", "oorlogen", "tegens", "dreigen", "dreigende",
            "vijand", "vijandig", "vijandige", "onlusten", "onrust", "onrustiger",
            "verstroyt", "ancaman", "perang", "konflik", "serangan", "pengusiran",
            "roervink", "stokebrand", "leger", "penolakan", "terugtrekken", "sengketa",
            "strijd", "verzet", "opstand", "verdreven", "verjaagd", "perseteruan",
            "perlawanan", "ketegangan", "insiden", "wapenen", "krijg", "geschil",
            "twist", "geweld", "membendung", "penetrasi",
        },
        "weight": -1.0,
    },
}

TOPIC_RULES = {
    "ALIANSI_KONTRAK": {"verbond", "contract", "accord", "vrede", "vernieuwen", "perjanjian", "kontrak", "damai"},
    "LEGITIMASI_SUKSESI": {"iskandar", "bondel bloemkens", "piagam", "goenong perappi", "gagar alam", "putri", "genealogie", "silsilah", "takhta", "dusun"},
    "AUDIT_MATERAI_PALSU": {"valsch", "valsche", "bevelbrief", "bevelbrieven", "zegel", "gesegelde", "materai", "palsu", "audit", "pretended"},
    "PERANG_KEAMANAN": {"oorlog", "oorloch", "dreigende", "vijand", "leger", "verstroyt", "perang", "ancaman", "keamanan", "scheepsmacht"},
    "NIAGA_MONOPOLI_CUKAI": {"handel", "negotie", "tol", "tollen", "waeggeld", "peperprijs", "salimoet", "dagang", "pasar", "peper", "goud", "emas", "lada", "tin"},
    "ADAT_SUMPAH_SUKU": {"souccos", "soucco", "suku", "penghulu", "pounglous", "regenten", "eed", "reuckwercken", "benzuin", "kemenyan", "sumpah"},
    "PERBUDAKAN_TENAGA_KERJA": {"slaaf", "slaven", "peperwerckers", "budak", "pekerja"},
}

COMMODITY_TERMS = {
    "emas": ["goud", "emas", "goud-", "gouden"],
    "lada": ["peper", "lada", "peperprijs", "peperwerckers"],
    "timah": ["tin", "timah", "tinhandel"],
    "beras": ["rijs", "beras"],
    "garam": ["zout", "garam"],
    "kain": ["kain", "blanco"],
    "kemenyan": ["reuckwercken", "benzuin", "kemenyan"],
}

GYSBERT_PROTOTYPES = {
    "KOOPERATIF_ALIANSI": "Wij schrijven dezen brief met vriendschap, broederschap en liefde om een vast verbond, contract en duurzame vrede te vernieuwen.",
    "PERMOHONAN_BANTUAN": "Wij verzoeken om bescherming, bijstand, assistentie, scheepsmacht en veilige handelsweg tussen het gebergte en het strand.",
    "NEGOSIASI_SYARAT": "De regenten en penghulu verklaren een gelijk gezag over handel, tollen, gerechtigheid, peperprijs en onderlinge voorwaarden.",
    "PROTES_KELUHAN_AUDIT": "Wij verwerpen alle valsche bevelbrieven en klagen over het onverdraaglijk juk, buitensporige eisen en ongeldige zegels.",
    "KONFLIK_ANCAMAN_PERINGATAN": "De vijanden trekken met een leger ten oorlog, verstoren de negorijen en dreigen het volk en den handel terug te trekken.",
}


def normalize_voc_dutch(text: str) -> str:
    low = text.lower()
    for pat, rep in VOC_SPELLING_RULES:
        low = re.sub(pat, rep, low)
    return low


def tokenize_and_stem(orig_text: str, summary_id: str) -> dict:
    # 1. Dutch VOC normalization + Snowball DutchStemmer
    nl_norm = normalize_voc_dutch(orig_text)
    nl_tokens = re.findall(r"[a-z]{3,}", nl_norm)
    nl_stems = DUTCH_STEMMER.stemWords(nl_tokens)

    # 2. Indonesian/Malay normalization + PySastrawi
    id_raw = f"{summary_id} {orig_text}".lower()
    for old, new in MALAY_SPELLING_MAP.items():
        id_raw = re.sub(rf"\b{re.escape(old)}\b", new, id_raw)
    id_clean = re.sub(r"[^a-z\s]", " ", id_raw)
    id_stemmed_str = ID_STEMMER.stem(id_clean)
    id_stems = [t for t in id_stemmed_str.split() if len(t) >= 3]

    return {
        "nl_tokens": nl_tokens,
        "nl_stems": nl_stems,
        "id_stems": id_stems,
    }


def match_glossary_entries(text_combined: str, entries: list[dict]) -> list[dict]:
    low = text_combined.lower()
    tokens = set(re.findall(r"[a-z\-]{3,}", low))
    matched = []
    for ent in entries:
        variants = ent.get("archival_variants", [])
        hit_form = None
        for v in variants:
            vl = v.lower()
            if " " in vl:
                if vl in low:
                    hit_form = v
                    break
            else:
                if re.search(rf"\b{re.escape(vl)}\b", low):
                    hit_form = v
                    break
        if not hit_form and ent["language"] == "DUTCH_VOC_WNT" and len(ent["lemma_modern"]) >= 6:
            # Fuzzy fallback for HTR spelling drift (>= 89 similarity)
            lem_low = ent["lemma_modern"].lower()
            for tok in tokens:
                if abs(len(tok) - len(lem_low)) <= 2 and fuzz.ratio(tok, lem_low) >= 89:
                    hit_form = tok
                    break
        if hit_form:
            matched.append({
                "lemma_id": ent["lemma_id"],
                "lemma_modern": ent["lemma_modern"],
                "language": ent["language"],
                "category": ent["category"],
                "matched_form": hit_form,
                "definition_id": ent["definition_id"],
            })
    return matched


def analyze_lexical_stance(orig_text: str, summary_id: str, stems_info: dict) -> dict:
    combined_low = f"{orig_text} {summary_id}".lower()
    norm_nl = normalize_voc_dutch(orig_text)
    all_words = set(re.findall(r"[a-z\-]{3,}", combined_low)) | set(re.findall(r"[a-z\-]{3,}", norm_nl))
    all_stems = set(stems_info["nl_stems"]) | set(stems_info["id_stems"])

    formulaik_hits = sorted(t for t in FORMULAIK_TERMS if t in all_words or t in combined_low)

    dim_weights: dict[str, int] = {}
    dim_triggers: dict[str, list[str]] = {}
    weighted_sum = 0.0
    total_hits = 0

    for dim, spec in DISCOURSE_LEXICONS.items():
        triggers = []
        for term in spec["terms"]:
            t_stem = DUTCH_STEMMER.stemWord(term)
            if term in all_words or (len(term) >= 5 and t_stem in all_stems):
                triggers.append(term)
        triggers = sorted(set(triggers))
        dim_weights[dim] = len(triggers)
        dim_triggers[dim] = triggers
        weighted_sum += len(triggers) * spec["weight"]
        total_hits += len(triggers)

    valence_index = round(weighted_sum / total_hits, 3) if total_hits > 0 else 0.0
    top_dim = max(dim_weights.items(), key=lambda kv: (kv[1], kv[0]))[0] if total_hits > 0 else "NETRAL_ADMINISTRATIF"

    has_protest_or_conflict = (dim_weights["PROTES_KELUHAN_AUDIT"] + dim_weights["KONFLIK_ANCAMAN_PERINGATAN"]) > 0
    polite_protest_paradox = bool(formulaik_hits) and has_protest_or_conflict

    topics = sorted(
        tp for tp, kws in TOPIC_RULES.items() if any(kw in combined_low or kw in norm_nl for kw in kws)
    )
    commodities = sorted(
        cm
        for cm, kws in COMMODITY_TERMS.items()
        if any(re.search(rf"\b{re.escape(kw)}\b", combined_low) or re.search(rf"\b{re.escape(kw)}\b", norm_nl) for kw in kws)
    )

    return {
        "formulaik_hits": formulaik_hits,
        "dimension_counts": dim_weights,
        "dimension_triggers": {k: v for k, v in dim_triggers.items() if v},
        "lexical_top_discourse": top_dim,
        "valence_index": valence_index,
        "polite_protest_paradox": polite_protest_paradox,
        "topics": topics or ["KOESPONDENSI_UMUM".replace("KOESPONDENSI", "KORESPONDENSI")],
        "commodities": commodities,
    }


def compute_gysbert_semantics(rows: list[dict]) -> tuple[dict, np.ndarray, dict[str, dict[str, float]]]:
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    try:
        tokenizer = AutoTokenizer.from_pretrained(GYSBERT_MODEL_ID, local_files_only=True)
        model = AutoModel.from_pretrained(GYSBERT_MODEL_ID, local_files_only=True).to(device).eval()
    except OSError:
        tokenizer = AutoTokenizer.from_pretrained(GYSBERT_MODEL_ID)
        model = AutoModel.from_pretrained(GYSBERT_MODEL_ID).to(device).eval()

    def encode_texts(texts: list[str]) -> np.ndarray:
        vecs = []
        with torch.no_grad():
            for i in range(0, len(texts), 16):
                batch = texts[i : i + 16]
                enc = tokenizer(batch, padding=True, truncation=True, max_length=192, return_tensors="pt").to(device)
                out = model(**enc).last_hidden_state
                mask = enc["attention_mask"].unsqueeze(-1).expand(out.size()).float()
                pooled = (out * mask).sum(dim=1) / torch.clamp(mask.sum(dim=1), min=1e-9)
                pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
                vecs.append(pooled.cpu().numpy())
        return np.vstack(vecs)

    letter_texts = [f"{r['sender_label']} | {r['verbatim_text_orig']} | {r['summary_id']}" for r in rows]
    letter_embs = encode_texts(letter_texts)

    proto_keys = list(GYSBERT_PROTOTYPES.keys())
    proto_embs = encode_texts([GYSBERT_PROTOTYPES[k] for k in proto_keys])
    sim_matrix = letter_embs @ proto_embs.T
    col_means = sim_matrix.mean(axis=0, keepdims=True)
    col_stds = np.where(sim_matrix.std(axis=0, keepdims=True) > 1e-6, sim_matrix.std(axis=0, keepdims=True), 1.0)
    z_matrix = (sim_matrix - col_means) / col_stds

    proto_sims: dict[str, dict[str, float]] = {}
    proto_rel: dict[str, dict[str, float]] = {}
    for idx, r in enumerate(rows):
        proto_sims[r["letter_id"]] = {
            proto_keys[j]: round(float(sim_matrix[idx, j]), 4) for j in range(len(proto_keys))
        }
        proto_rel[r["letter_id"]] = {
            proto_keys[j]: round(float(z_matrix[idx, j]), 4) for j in range(len(proto_keys))
        }

    meta = {
        "model": GYSBERT_MODEL_ID,
        "torch_version": torch.__version__,
        "device_used": device,
        "embedding_dim": int(letter_embs.shape[1]),
        "note": "Diproses secara lokal pada laptop M2 Pro; server hanya menyajikan JSON hasil statis.",
    }
    return meta, letter_embs, proto_sims, proto_rel


EXTRA_SURAT_PLACES = {
    "PL-PALEMBANG": {"place_id": "PL-PALEMBANG", "canonical_label": "Palembang", "zone": "RANTAU_TIMUR", "lat": -2.9909, "lon": 104.7566},
    "PL-JOHOR_RIAU": {"place_id": "PL-JOHOR_RIAU", "canonical_label": "Johor – Riau", "zone": "RANTAU_TIMUR", "lat": 1.4854, "lon": 103.7618},
    "PL-NANING_REMBAU": {"place_id": "PL-NANING_REMBAU", "canonical_label": "Naning – Rembau – Linggi", "zone": "RANTAU_TIMUR", "lat": 2.4580, "lon": 102.1850},
    "PL-BENGKALIS_KAMPAR": {"place_id": "PL-BENGKALIS_KAMPAR", "canonical_label": "Bengkalis – Kampar – Siak", "zone": "RANTAU_TIMUR", "lat": 1.4748, "lon": 102.1137},
}


def run_analysis() -> dict:
    with CORPUS_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    glossary = json.loads(GLOSSARY_JSON.read_text(encoding="utf-8"))
    glossary_entries = glossary["entries"]
    places_doc = json.loads(PLACES_JSON.read_text(encoding="utf-8"))
    places_by_id = {p["place_id"]: p for p in places_doc["places"]}
    places_by_id.update(EXTRA_SURAT_PLACES)

    # 1. GysBERT-v2 contextual embeddings + prototype similarity + centered relative affinity + PCA 2D
    gys_meta, letter_embs, proto_sims, proto_rel = compute_gysbert_semantics(rows)
    pca = PCA(n_components=2, random_state=42)
    coords_2d = pca.fit_transform(letter_embs)
    pairwise_sim = letter_embs @ letter_embs.T

    # 2. Zone-level TF-IDF distinctive terms (strip letter IDs & stopwords)
    tfidf_stops = [
        "van", "den", "der", "het", "een", "met", "voor", "tot", "uyt", "uit", "uijt",
        "ende", "naar", "en", "de", "aan", "is", "na", "op", "te", "in", "bij", "dat",
        "die", "als", "ook", "niet", "om", "door", "can", "sur", "ltr",
        "dr1661", "dr1662", "dr1663", "dr1664", "dr1665", "dr1666", "dr1667", "dr1668", "dr1669",
        "l01", "l02", "l03", "l04", "l05", "l06", "l07", "l08", "l09",
        "dan", "yang", "dari", "dengan", "untuk", "pada", "atau", "oleh",
        "compagnie", "contract", "articulen", "voorschreven", "desen", "dese", "haar", "haer",
        "zijn", "zyn", "oock", "waer", "maar", "maer", "aldaer", "hebben", "worden", "sullen",
        "zullen", "alle", "hun", "ons", "onse", "tegen", "onder", "over", "tusschen", "wegens",
        "gelyk", "gelyck", "aldus", "volgt", "blz", "bldz", "corpus", "noot", "inleiding",
        "hiervoor", "heer", "ed", "ede", "gouverneur", "generael", "generaal", "india",
        "raeden", "raden", "brieff", "missive", "translaet", "translaat", "comt", "komt",
    ]
    zone_docs = {}
    for z in ("DAREK", "RANTAU", "PASISIA"):
        sub = [r for r in rows if r["zone"] == z]
        cleaned_texts = [re.sub(r"\([A-Z0-9\-]+\)", " ", r["verbatim_text_orig"]) for r in sub]
        zone_docs[z] = " ".join(normalize_voc_dutch(t) for t in cleaned_texts)
    tfidf = TfidfVectorizer(max_features=200, min_df=1, stop_words=tfidf_stops)
    tf_mat = tfidf.fit_transform([zone_docs["DAREK"], zone_docs["RANTAU"], zone_docs["PASISIA"]]).toarray()
    feat_names = tfidf.get_feature_names_out()
    zone_distinctive_terms = {}
    for zi, z in enumerate(("DAREK", "RANTAU", "PASISIA")):
        top_idx = np.argsort(-tf_mat[zi])[:10]
        zone_distinctive_terms[z] = [
            {"term": str(feat_names[i]), "tfidf_weight": round(float(tf_mat[zi, i]), 3)}
            for i in top_idx if tf_mat[zi, i] > 0
        ]

    # 3. NetworkX letter flow graph & centrality
    G = nx.DiGraph()
    enriched_letters = []
    flows = []
    for idx, r in enumerate(rows):
        lid = r["letter_id"]
        stems = tokenize_and_stem(r["verbatim_text_orig"], r["summary_id"])
        stance = analyze_lexical_stance(r["verbatim_text_orig"], r["summary_id"], stems)
        g_matches = match_glossary_entries(f"{r['verbatim_text_orig']} {r['summary_id']}", glossary_entries)

        psim = proto_sims[lid]
        prel = proto_rel[lid]
        gys_top = max(prel.items(), key=lambda kv: kv[1])[0]

        # Top 3 nearest neighbors by GysBERT cosine similarity
        sims = pairwise_sim[idx]
        nn_idx = [j for j in np.argsort(-sims) if j != idx][:3]
        nearest = [
            {
                "letter_id": rows[j]["letter_id"],
                "zone": rows[j]["zone"],
                "year": int(rows[j]["year"]),
                "sender_label": rows[j]["sender_label"],
                "cosine_similarity": round(float(sims[j]), 4),
            }
            for j in nn_idx
        ]

        s_pid = r["sender_place_id"]
        r_pid = r["recipient_place_id"]
        s_pl = places_by_id.get(s_pid, {})
        r_pl = places_by_id.get(r_pid, {})
        G.add_node(s_pid, label=s_pl.get("canonical_label", s_pid))
        G.add_node(r_pid, label=r_pl.get("canonical_label", r_pid))
        G.add_edge(s_pid, r_pid, weight=G.get_edge_data(s_pid, r_pid, {}).get("weight", 0) + 1)

        if isinstance(s_pl.get("lat"), (int, float)) and isinstance(r_pl.get("lat"), (int, float)):
            flows.append({
                "letter_id": lid,
                "zone": r["zone"],
                "year": int(r["year"]),
                "from_id": s_pid,
                "from_label": s_pl.get("canonical_label", s_pid),
                "from_lat": s_pl["lat"],
                "from_lon": s_pl["lon"],
                "to_id": r_pid,
                "to_label": r_pl.get("canonical_label", r_pid),
                "to_lat": r_pl["lat"],
                "to_lon": r_pl["lon"],
                "lexical_top_discourse": stance["lexical_top_discourse"],
                "valence_index": stance["valence_index"],
            })

        rec_out = {
            **r,
            "year": int(r["year"]),
            "sender_place_label": s_pl.get("canonical_label", s_pid),
            "recipient_place_label": r_pl.get("canonical_label", r_pid),
            "epistolary_stance": stance,
            "gysbert_prototype_similarity": psim,
            "gysbert_relative_affinity": prel,
            "gysbert_top_discourse": gys_top,
            "sem_x": round(float(coords_2d[idx, 0]), 4),
            "sem_y": round(float(coords_2d[idx, 1]), 4),
            "nearest_neighbors": nearest,
            "matched_glossary_terms": g_matches,
            "nl_stem_sample": sorted(set(stems["nl_stems"]))[:12],
            "id_stem_sample": sorted(set(stems["id_stems"]))[:12],
        }
        assert not BANNED_RE.search(json.dumps(rec_out, ensure_ascii=False)), f"Overclaim detected in {lid}"
        enriched_letters.append(rec_out)

    bt = nx.betweenness_centrality(G)
    network_places = [
        {
            "place_id": pid,
            "label": places_by_id.get(pid, {}).get("canonical_label", pid),
            "zone": places_by_id.get(pid, {}).get("zone", ""),
            "lat": places_by_id.get(pid, {}).get("lat"),
            "lon": places_by_id.get(pid, {}).get("lon"),
            "in_degree": G.in_degree(pid),
            "out_degree": G.out_degree(pid),
            "betweenness": round(float(bt.get(pid, 0.0)), 4),
        }
        for pid in G.nodes()
    ]

    # Zone comparison summary for Darek / Rantau / Pasisia
    zone_summary = {}
    for z in ("DAREK", "RANTAU", "PASISIA"):
        sub = [l for l in enriched_letters if l["zone"] == z]
        dim_totals = Counter()
        for l in sub:
            for d, cnt in l["epistolary_stance"]["dimension_counts"].items():
                dim_totals[d] += cnt
        mean_val = round(sum(l["epistolary_stance"]["valence_index"] for l in sub) / max(1, len(sub)), 3)
        zone_summary[z] = {
            "count": len(sub),
            "mean_valence_index": mean_val,
            "paradox_count": sum(1 for l in sub if l["epistolary_stance"]["polite_protest_paradox"]),
            "dimension_totals": dict(dim_totals),
            "distinctive_terms": zone_distinctive_terms.get(z, []),
        }

    doc_type_summary = {}
    for dt in ("SURAT_MELAYU_TERJEMAHAN", "KONTRAK_DAGANG_CD"):
        sub = [l for l in enriched_letters if l.get("document_type") == dt]
        mean_val = round(sum(l["epistolary_stance"]["valence_index"] for l in sub) / max(1, len(sub)), 3)
        top_t = [k for k, _ in Counter(tp for l in sub for tp in l["epistolary_stance"]["topics"]).most_common(4)]
        top_c = [k for k, _ in Counter(cm for l in sub for cm in l["epistolary_stance"]["commodities"]).most_common(4)]
        doc_type_summary[dt] = {
            "count": len(sub),
            "mean_valence_index": mean_val,
            "top_topics": top_t,
            "top_commodities": top_c,
        }

    dim_keys = list(DISCOURSE_LEXICONS.keys())
    stance_cross_matrix = []
    for i in range(len(dim_keys)):
        for j in range(i + 1, len(dim_keys)):
            da, db = dim_keys[i], dim_keys[j]
            ids = [
                l["letter_id"]
                for l in enriched_letters
                if l["epistolary_stance"]["dimension_counts"].get(da, 0) > 0
                and l["epistolary_stance"]["dimension_counts"].get(db, 0) > 0
            ]
            stance_cross_matrix.append({
                "dim_a": da,
                "dim_b": db,
                "count": len(ids),
                "letter_ids": ids,
            })

    dimension_top_triggers = {}
    for d in dim_keys:
        tc = Counter()
        for l in enriched_letters:
            for w in l["epistolary_stance"].get("dimension_triggers", {}).get(d, []):
                tc[w] += 1
        dimension_top_triggers[d] = [{"term": k, "count": v} for k, v in tc.most_common(10)]

    payload = {
        "schema": "swk_letters_atlas/1",
        "metadata": {
            "module": "/atlas/riset/surat/",
            "epistemic_boundary": "Menggabungkan 13 surat kanonik Batch 6 (tanpa mengubah kontrak beku 13/230/340), 30 korespondensi Darek/Rantau/Pasisia, 21 terjemahan surat Melayu di Dagh-Register, serta 37 kontrak dagang di Corpus Diplomaticum II–VI; klasifikasi nada memisahkan salam pembuka dari isi keberatan atau perjanjian.",
            "nlp_pipeline": {
                "indonesian_malay_stemmer": "PySastrawi (1.2.1)",
                "dutch_voc_stemmer": "snowballstemmer Dutch + normalisator ortografi VOC XVII–XVIII",
                "fuzzy_matcher": "RapidFuzz",
                "gysbert_v2_meta": gys_meta,
            },
            "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        },
        "counts": {
            "total_letters": len(enriched_letters),
            "by_zone": dict(Counter(l["zone"] for l in enriched_letters)),
            "by_document_type": dict(Counter(l.get("document_type", "SURAT_MELAYU_TERJEMAHAN") for l in enriched_letters)),
            "by_source_layer": dict(Counter(l["source_layer"] for l in enriched_letters)),
            "polite_protest_paradox_count": sum(1 for l in enriched_letters if l["epistolary_stance"]["polite_protest_paradox"]),
            "audit_seal_or_forgery_count": sum(1 for l in enriched_letters if "AUDIT_MATERAI_PALSU" in l["epistolary_stance"]["topics"]),
            "glossary_entries": len(glossary_entries),
        },
        "zone_summary": zone_summary,
        "document_type_summary": doc_type_summary,
        "stance_cross_matrix": stance_cross_matrix,
        "dimension_top_triggers": dimension_top_triggers,
        "topic_counts": dict(Counter(tp for l in enriched_letters for tp in l["epistolary_stance"]["topics"])),
        "commodity_counts": dict(Counter(cm for l in enriched_letters for cm in l["epistolary_stance"]["commodities"])),
        "network_places": network_places,
        "flows": flows,
        "glossary": glossary_entries,
        "letters": enriched_letters,
    }
    assert not BANNED_RE.search(json.dumps(payload["metadata"], ensure_ascii=False))

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    WEB_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    WEB_OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_analysis()
    print(
        f"Analyzed {res['counts']['total_letters']} letters "
        f"(zones={res['counts']['by_zone']}, paradox={res['counts']['polite_protest_paradox_count']}, "
        f"device={res['metadata']['nlp_pipeline']['gysbert_v2_meta']['device_used']})"
    )
