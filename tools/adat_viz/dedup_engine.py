"""Mesin Deduplikasi & Entity Resolution (Fellegi-Sunter + Cannot-Link) untuk Korpus Ranji.

Dirancang khusus untuk data prosopografi VOC-Melayu abad XVII-XVIII pada perangkat multi-core
(mis. Apple Silicon ARM64 NEON via `rapidfuzz.process.cdist(..., workers=-1)` + NumPy/SciPy):

1. Normalisasi fonetik VOC-Melayu (`oe/ou->u`, `dj->j`, `tj/tsj/ch->c`, `ij/ey/y->i`, `ck/q->k`, `z->s`)
   disertai ekstraksi `core_name` (token pembeda di luar gelar generik) dan `paren_tags`.
2. Gerbang epistemik `Cannot-Link` keras agar TIDAK pernah terjadi penggabungan buta:
   - Pasangan yang punya sisi `KIN` dilarang masuk satu klaster.
   - Penanda pembeda simultan (`_A_`/`_B_`, `ibu`/`adik ibu`, `oude`/`jonge`, `de twee`) dilarang digabung.
   - Gelar multi-pemegang tanpa nama pribadi pembeda (mis. `Radja Parampoan` lintas Indrapura/Padang/Pauh/Menjuta,
     atau `Panglima Radja` lintas dekade) dibatasi ketat agar tidak mencampur tokoh berlainan tempat/masa.
   - Node kolektif (`H:KOLEKTIF_*` / `COLLECTIVE_SPEAKER`) dipisah ke jalur seri kolektif per `(tempat, jabatan)`.
3. Model probabilistik Fellegi-Sunter 2-komponen (EM + regularisasi prior) menghasilkan probabilitas
   `P(match | gamma)` dan bobot log-odds `W_FS`, lalu dipartisi dengan *Cannot-Link-safe clustering*.
4. Sepenuhnya *non-destruktif*: tidak pernah mengubah `adat_tree_seed.json` maupun `viz_data.json`;
   menulis laporan audit JSON + antrean tinjauan manusia CSV.

Pemakaian:
    .venv/bin/python tools/adat_viz/dedup_engine.py
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
from rapidfuzz import fuzz, process

try:
    from . import category_cleaner as CC
except ImportError:
    import category_cleaner as CC

ROOT = Path(__file__).resolve().parents[2]
SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
REPORT_JSON = ROOT / "tools/adat_viz/data/dedup_audit_report.json"
REVIEW_CSV = ROOT / "tools/adat_viz/data/dedup_review_queue.csv"

# Token generik gelar/jabatan/tempat/kata hubung Belanda-Melayu yang bukan penanda individu unik.
GENERIC_TITLE_STOP = {
    "raja", "radja", "radia", "radga", "sultan", "sutan", "sultaan", "soutan", "soltan", "sulthan",
    "datu", "datuk", "dato", "datoe", "dathu", "datou", "panglima", "pangliema", "panghulu",
    "penghulu", "ponglou", "ponghulu", "pongulu", "ponglo", "pougl", "regent", "regenten",
    "hoofd", "hooft", "hoofdpongulu", "mantri", "mantrie", "orang", "kaya", "kaia", "kaja",
    "orangkaia", "orangkaja", "orangkaija", "marah", "maraja", "maharaja", "baginda", "bagindo",
    "tuanku", "toanko", "tuan", "toan", "konink", "koning", "konincq", "keiser", "keyser", "kaiser",
    "yang", "jang", "di", "pertuan", "depertuan", "bandahara", "bendahara", "bandaharo", "bandhara",
    "van", "de", "den", "der", "des", "en", "in", "op", "te", "tot", "het", "een", "die", "met",
    "uit", "uijt", "voor", "na", "over", "door", "aan", "syn", "sijn", "haar", "hare", "mijn",
    "oude", "ouden", "jonge", "jongen", "jange", "twee", "overleden", "gew", "gewesen", "vorige",
    "wed", "weduwe", "vrouw", "broeder", "suster", "zuster", "vader", "soon", "zoon", "dogter",
    "dochter", "kind", "neef", "oom", "vorst", "prins", "prince", "hooghijt",
    "padang", "salido", "silida", "sillida", "painan", "indrapura", "indrapoera", "priaman",
    "pariaman", "tiku", "ticou", "baros", "barus", "agam", "minangkabau", "maningkabo",
    "minangkabo", "minangcabou", "pauh", "pauw", "menjuta", "majuta", "sungai", "pagu",
    "pagou", "tarusan", "bayang", "natal", "singkil", "sinckel", "banda", "bonga", "passan",
    "kolektif", "collectief", "kotta", "kota", "koto", "negorij", "negorije", "negeri",
    # Bentuk hasil normalisasi fonetik (v->w, z->s, double-vowel) & partikel gelar/arah generik
    "wan", "of", "twe", "onder", "hoft", "hofd", "ponglu", "ponglus", "koningen", "rajas",
    "genamt", "kiser", "ra", "ja", "siri", "sire", "nang", "sati", "muda", "puti",
    "bandara", "paduka", "nara", "besar", "barat", "timur",
}

# Gelar yang secara historis bersifat kolektif/multi-pemegang serentak (tidak boleh auto-merge lintas tempat/tahun jauh).
MULTI_HOLDER_TITLES = {
    "TITLE:RADJA_PARAMPOWAN",
    "TITLE:PENGHULU_PONGLOU",
    "TITLE:MANTRI",
    "TITLE:REGENT",
    "TITLE:BENDAHARA",
    "TITLE:JANG_DE_PERTUAN",
    "TITLE:KEYSER_MINANCABO",
    "TITLE:CONINCK_MINANCABO",
    "TITLE:KONINCQ_VAN_INDRAPOERA",
    "TITLE:KEYSER_INDRAPOERA",
    "TITLE:PANGLIMA_RADJA_PADANG",
    "TITLE:PANGLIMA_ACEH_PESISIR",
    "TITLE:SIRY_NARA",
    "TITLE:SIRI_NARA_PESISIR_UTARA",
    "TITLE:TOMMONGON_PESISIR_UTARA",
    "TITLE:RADJA_NANGSATTI",
}

VOC_SUBS = [
    (re.compile(r"oe|ou"), "u"),
    (re.compile(r"dzj|dj"), "j"),
    (re.compile(r"tsch|tsj|tj|ch"), "c"),
    (re.compile(r"ij|ey|ei|y"), "i"),
    (re.compile(r"ae|aa"), "a"),
    (re.compile(r"ee"), "e"),
    (re.compile(r"oo"), "o"),
    (re.compile(r"ph"), "f"),
    (re.compile(r"ck|q|c"), "k"),
    (re.compile(r"z"), "s"),
    (re.compile(r"v|w"), "w"),
    (re.compile(r"([a-z])\1+"), r"\1"),
]

DISTINCT_PAREN_OPPOSITES = [
    ({"ibu"}, {"adik ibu", "adik"}),
    ({"oude", "ouden", "tua"}, {"jonge", "jongen", "jange", "muda"}),
    ({"vader", "ayah"}, {"soon", "zoon", "anak", "dogter", "dochter"}),
    ({"suami", "man"}, {"vrouw", "istri", "wed", "weduwe"}),
    ({"broeder", "saudara"}, {"zuster", "suster", "saudari"}),
]

# Koridor geografis untuk sinyal spasial bertingkat
PLACE_CORRIDOR = {
    "PLACE:SINGKIL": "UTARA", "PLACE:BAROS": "UTARA", "PLACE:NATAL": "UTARA",
    "PLACE:AIR_BANGIS": "UTARA", "PLACE:PASAMAN": "UTARA", "PLACE:TIKU": "UTARA",
    "PLACE:ULAKAN": "UTARA", "PLACE:PRIAMAN": "UTARA", "PLACE:LUBUK_ALUNG": "UTARA",
    "PLACE:COTTATENGA": "TENGAH", "PLACE:PADANG": "TENGAH", "PLACE:PAUH": "TENGAH",
    "PLACE:TARUSAN": "SELATAN", "PLACE:SIGUNTUR": "SELATAN", "PLACE:BAYANG": "SELATAN",
    "PLACE:SILLIDA": "SELATAN", "PLACE:PAINAN": "SELATAN", "PLACE:BONGA_PASSAN": "SELATAN",
    "PLACE:BANDAR_X": "SELATAN", "PLACE:BATANGCAPAS": "SELATAN", "PLACE:AIR_HAJI": "SELATAN",
    "PLACE:INDRAPURA": "SELATAN", "PLACE:MENJUTA": "SELATAN", "PLACE:SILEBAR": "SELATAN",
    "PLACE:PAGARUYUNG": "DAREK", "PLACE:MINANGKABAU": "DAREK", "PLACE:SURUASO": "DAREK",
    "PLACE:AGAM": "DAREK", "PLACE:DANAU": "DAREK", "PLACE:V_KOTO": "DAREK",
    "PLACE:VII_KOTO": "DAREK", "PLACE:IX_KOTO": "DAREK", "PLACE:SUNGAI_TARAP": "DAREK",
    "PLACE:LIMO_KAUM": "DAREK", "PLACE:BATIPUAH": "DAREK", "PLACE:KUBUANG_TIGO_BALEH": "DAREK",
    "PLACE:SUNGAI_PAGU": "DAREK", "PLACE:KERINCI": "DAREK",
    "PLACE:SIAK_KUANTAN": "RANTAU", "PLACE:LUAR": "RANTAU", "PLACE:UMUM": "UMUM",
}


def parse_period(p: str | None) -> tuple[int, int]:
    m = re.match(r"^(\d{4})(?:-(\d{4}))?$", str(p or "").strip())
    if not m:
        return (0, 0)
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return (a, b)


def year_gap(s1: tuple[int, int], s2: tuple[int, int]) -> int:
    if s1[0] == 0 or s2[0] == 0:
        return 999
    return max(0, max(s1[0], s2[0]) - min(s1[1], s2[1]))


def extract_paren_tags(raw: str) -> list[str]:
    return [m.strip().lower() for m in re.findall(r"\(([^)]+)\)", raw or "") if m.strip()]


def norm_voc_malay(text: str | None) -> str:
    """Normalisasi fonetik Melayu-Belanda abad XVII-XVIII."""
    s = re.sub(r"\([^)]*\)", " ", (text or "").lower())
    s = re.sub(r"[^a-z\s]", " ", s)
    for pat, rep in VOC_SUBS:
        s = pat.sub(rep, s)
    # Penyatuan varian ejaan gelar Raja Perempuan & Suruaso pada aksara VOC abad XVII-XVIII
    s = re.sub(r"\b(?:par|per|sar)amp(?:u|o|a|e|i|w|t){1,4}n[gk]?\b", "parampuan", s)
    s = re.sub(r"\bparamp[a-z]{1,6}\b", "parampuan", s)
    s = re.sub(r"\bsuruas[ao]\b|\bsauruasa\b|\bsuruasa\b", "suruaso", s)
    return " ".join(s.split())


def extract_core_name(text: str | None) -> str:
    """Ekstrak token pembeda di luar gelar/jabatan/tempat generik."""
    norm = norm_voc_malay(text)
    toks = [t for t in norm.split() if t not in GENERIC_TITLE_STOP and len(t) >= 2]
    # Buang token parampuan dari core agar gelar Raja Perempuan dikenali sebagai gelar multi-pemegang
    toks = [t for t in toks if t != "parampuan"]
    return " ".join(sorted(set(toks)))


def is_collective_holder(h: dict[str, Any]) -> bool:
    hid = h.get("holder_id") or ""
    sf = (h.get("source_form") or "").lower()
    return (
        hid.startswith("H:KOLEKTIF_")
        or h.get("holder_kind") == "COLLECTIVE_SPEAKER"
        or "(kolektif)" in sf
    )


def infer_effective_place(h: dict[str, Any], viz_by_id: dict[str, dict[str, Any]]) -> str:
    """Tentukan tempat efektif pemegang, menghormati penyebutan spesifik seperti Pauh atau Toboh."""
    hint = (h.get("place_hint") or "").strip().lower()
    if re.match(r"^\s*p[aeo]?u+w|^\s*pauh\b", hint):
        return "PLACE:PAUH"
    vh = viz_by_id.get(h["holder_id"])
    pl = (vh.get("place_id") if vh else None) or (f"PLACE:{h['polity']}" if h.get("polity") else "PLACE:UMUM")
    # Jika terpetakan ke PLACE:UMUM tetapi place_hint menyebut nagari spesifik (mis. "Toboh"),
    # jaga agar tidak dianggap wildcard UMUM saat deduplikasi.
    if pl == "PLACE:UMUM" and hint and not re.search(r"umum|tidak|tak tentu|pesisir barat|westkust", hint):
        slug = re.sub(r"[^a-z0-9]+", "_", hint).strip("_").upper()[:24]
        if slug:
            return f"PLACE_HINT:{slug}"
    return pl


def has_distinct_qualifier_conflict(ha: dict[str, Any], hb: dict[str, Any]) -> str | None:
    """Deteksi konflik penanda pembeda eksplisit (mis. ibu vs adik ibu, oude vs jonge, _A_ vs _B_)."""
    ida, idb = ha["holder_id"], hb["holder_id"]
    # Pola eksplisit _A_ vs _B_ pada basis ID identik (mis. RADJA_PARAMPOAN_A vs _B)
    ma = re.sub(r"_[AB]_", "_X_", ida)
    mb = re.sub(r"_[AB]_", "_X_", idb)
    if ma == mb and ida != idb:
        return "CL_EXPLICIT_AB_SPLIT"

    sa = (ha.get("source_form") or "").lower()
    sb = (hb.get("source_form") or "").lower()
    pa = set(extract_paren_tags(sa)) | set(re.findall(r"[a-z]+", sa))
    pb = set(extract_paren_tags(sb)) | set(re.findall(r"[a-z]+", sb))
    # Cek frasa penuh dalam tanda kurung (mis. "ibu" vs "adik ibu")
    pfa = set(extract_paren_tags(sa))
    pfb = set(extract_paren_tags(sb))
    if ("ibu" in pfa and "adik ibu" in pfb) or ("adik ibu" in pfa and "ibu" in pfb):
        return "CL_DISTINCT_ROLE_QUALIFIER"

    for left_set, right_set in DISTINCT_PAREN_OPPOSITES:
        # Hindari false trigger pada "ibu" jika "adik ibu"
        if left_set == {"ibu"}:
            continue
        if (pa & left_set and pb & right_set and not (pb & left_set)) or (
            pb & left_set and pa & right_set and not (pa & left_set)
        ):
            return "CL_OPPOSITE_QUALIFIER"
    return None


def fit_fellegi_sunter_em(
    gamma_codes: np.ndarray,
    n_levels: list[int],
    seed_match_mask: np.ndarray,
    max_iter: int = 30,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Latih model Fellegi-Sunter 2-komponen via EM dengan regularisasi Dirichlet.

    Parameters
    ----------
    gamma_codes : (M, F) int array
        Kode level diskrit untuk M pasangan kandidat pada F fitur.
    n_levels : list[int]
        Jumlah level per fitur (0 = paling cocok, tertinggi = paling tidak cocok).
    seed_match_mask : (M,) bool array
        Masker pasangan jangkar (existing holder_links + exact-locator high-sim) untuk inisialisasi stabil.
    """
    m_pairs, n_feat = gamma_codes.shape
    if m_pairs == 0:
        return np.zeros(0), np.zeros(0), {"pi_match": 0.0, "m_probs": [], "u_probs": []}

    # Inisialisasi posterior dari skor heuristik awal + pasangan jangkar
    init_score = np.zeros(m_pairs, dtype=np.float64)
    for f, lv in enumerate(n_levels):
        init_score += (lv - 1 - gamma_codes[:, f]) / max(1, lv - 1)
    init_score /= n_feat
    post = np.clip(0.05 + 0.85 * (init_score ** 2), 0.02, 0.95)
    post = np.where(seed_match_mask, 0.96, post)

    # Prior Dirichlet ringan untuk menghindari probabilitas 0/1 ekstrem
    alpha_m = 1.5
    alpha_u = 1.5
    pi = float(np.clip(post.mean(), 0.02, 0.50))
    m_probs: list[np.ndarray] = []
    u_probs: list[np.ndarray] = []

    for _ in range(max_iter):
        # M-step
        w_m = post.sum()
        w_u = (1.0 - post).sum()
        pi = float(np.clip((w_m + 1.0) / (m_pairs + 2.0), 0.01, 0.65))
        m_probs = []
        u_probs = []
        for f, lv in enumerate(n_levels):
            mp = np.zeros(lv, dtype=np.float64)
            up = np.zeros(lv, dtype=np.float64)
            for k in range(lv):
                mask_k = gamma_codes[:, f] == k
                mp[k] = (post[mask_k].sum() + alpha_m) / (w_m + alpha_m * lv)
                up[k] = ((1.0 - post[mask_k]).sum() + alpha_u) / (w_u + alpha_u * lv)
            m_probs.append(mp)
            u_probs.append(up)

        # E-step
        log_lr = np.zeros(m_pairs, dtype=np.float64)
        for f in range(n_feat):
            idx = gamma_codes[:, f]
            log_lr += np.log(m_probs[f][idx] / u_probs[f][idx])
        log_prior = math.log(pi / (1.0 - pi))
        logits = np.clip(log_prior + log_lr, -30.0, 30.0)
        new_post = 1.0 / (1.0 + np.exp(-logits))
        if np.max(np.abs(new_post - post)) < 1e-5:
            post = new_post
            break
        post = new_post

    # Final log-likelihood ratio (base-2 bit weight klasik Fellegi-Sunter)
    log2_lr = np.zeros(m_pairs, dtype=np.float64)
    for f in range(n_feat):
        idx = gamma_codes[:, f]
        log2_lr += np.log2(m_probs[f][idx] / u_probs[f][idx])

    meta = {
        "pi_match": round(pi, 4),
        "m_probs": [[round(float(x), 4) for x in arr] for arr in m_probs],
        "u_probs": [[round(float(x), 4) for x in arr] for arr in u_probs],
    }
    return post, log2_lr, meta


def cluster_with_cannot_link(
    node_ids: list[str],
    spans_by_id: dict[str, tuple[int, int]],
    candidate_edges: list[tuple[str, str, float]],
    cannot_link: set[tuple[str, str]],
    max_cluster_span: int = 25,
) -> list[list[str]]:
    """Agglomerative complete-check clustering yang menjamin 0 pelanggaran Cannot-Link & batas rentang tahun."""
    comp_of: dict[str, int] = {nid: idx for idx, nid in enumerate(node_ids)}
    members: dict[int, set[str]] = {idx: {nid} for idx, nid in enumerate(node_ids)}

    # Urutkan pasangan dari skor probabilitas tertinggi ke terendah
    for a, b, _prob in sorted(candidate_edges, key=lambda x: -x[2]):
        ca, cb = comp_of[a], comp_of[b]
        if ca == cb:
            continue
        ma, mb = members[ca], members[cb]
        # Cek semua pasangan silang terhadap Cannot-Link
        blocked = False
        for u in ma:
            for v in mb:
                pair = (u, v) if u < v else (v, u)
                if pair in cannot_link:
                    blocked = True
                    break
            if blocked:
                break
        if blocked:
            continue
        # Cek rentang tahun gabungan tidak melampaui batas realistis
        all_years = [y for u in (ma | mb) for y in spans_by_id[u] if y > 0]
        if all_years and (max(all_years) - min(all_years)) > max_cluster_span:
            continue
        # Gabung cb ke ca
        for v in mb:
            comp_of[v] = ca
        members[ca] = ma | mb
        del members[cb]

    return [sorted(m) for m in members.values() if len(m) > 1]


def build_collective_series(
    collective_holders: list[dict[str, Any]],
    viz_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Kelompokkan 75 node kolektif tahunan menjadi jalur seri `(tempat, jabatan)` non-destruktif."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for h in collective_holders:
        pl = infer_effective_place(h, viz_by_id)
        tl = h.get("title_line_id") or "COLLECTIVE_UNBOUND"
        groups[(pl, tl)].append(h)

    series = []
    for (pl, tl), hs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        hs_sorted = sorted(hs, key=lambda x: (parse_period(x.get("period"))[0], x["holder_id"]))
        yrs = [parse_period(x.get("period"))[0] for x in hs_sorted if parse_period(x.get("period"))[0] > 0]
        series.append({
            "series_id": f"SER:{pl.replace('PLACE:', '')}__{tl.replace('TITLE:', '')}",
            "place_id": pl,
            "title_line_id": tl,
            "n_attestations": len(hs_sorted),
            "year_min": min(yrs) if yrs else None,
            "year_max": max(yrs) if yrs else None,
            "holder_ids": [x["holder_id"] for x in hs_sorted],
            "sample_labels": [x.get("source_form") for x in hs_sorted[:3]],
        })
    return series


def run_dedup_audit(
    seed_path: Path = SEED_PATH,
    viz_path: Path = VIZ_PATH,
    workers: int = -1,
    region_by_holder: dict[str, str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    t0 = time.perf_counter()
    seed = json.loads(seed_path.read_text(encoding="utf-8"))
    viz = json.loads(viz_path.read_text(encoding="utf-8"))
    viz_by_id = {h["id"]: h for h in viz["holders"]}
    if region_by_holder is None:
        cat_audit = CC.classify_holder_categories(viz["holders"], viz.get("edges", []), seed)
        region_by_holder = cat_audit["region_by_holder"]

    all_holders = seed["holders"]
    collective_holders = [h for h in all_holders if is_collective_holder(h)]
    excluded_holders = [
        h for h in all_holders
        if h not in collective_holders
        and h.get("holder_kind") not in ("TITLED_AT_TIME", "NAMED_UNBOUND")
    ]
    named_holders = [
        h for h in all_holders
        if h not in collective_holders
        and h.get("holder_kind") in ("TITLED_AT_TIME", "NAMED_UNBOUND")
    ]

    n = len(named_holders)
    ids = [h["holder_id"] for h in named_holders]
    id_to_idx = {hid: i for i, hid in enumerate(ids)}
    phons = [norm_voc_malay(h.get("source_form")) for h in named_holders]
    cores = [extract_core_name(h.get("source_form")) for h in named_holders]
    spans = [parse_period(h.get("period")) for h in named_holders]
    spans_by_id = {ids[i]: spans[i] for i in range(n)}
    places = [infer_effective_place(h, viz_by_id) for h in named_holders]
    regions = [region_by_holder.get(hid) for hid in ids]
    corridors = [PLACE_CORRIDOR.get(p, "UMUM") for p in places]
    tls = [h.get("title_line_id") or "" for h in named_holders]

    # Model 2: Entropi spasial token & IDF pada pemegang aktif (untuk menyaring homonim gelar generik)
    tok_reg_counts: dict[str, Counter[str]] = defaultdict(Counter)
    tok_df: Counter[str] = Counter()
    n_active_named = 0
    for idx_h, hid in enumerate(ids):
        reg = regions[idx_h]
        if not reg:
            continue
        n_active_named += 1
        for tok in set(cores[idx_h].split()):
            tok_reg_counts[tok][reg] += 1
            tok_df[tok] += 1

    def _token_idf(tok: str) -> float:
        return math.log2((n_active_named + 1.0) / (tok_df.get(tok, 0) + 1.0))

    def _token_h_adj(tok: str) -> float:
        cnts = tok_reg_counts.get(tok)
        if not cnts:
            return 0.0
        tot = sum(cnts.values())
        if tot <= 1:
            return 0.0
        h_raw = -sum((c / tot) * math.log2(c / tot) for c in cnts.values() if c > 0)
        return h_raw * (1.0 - 1.0 / tot)
    locs = [
        {
            (ev["locator"]["volume"], ev["locator"]["file"], ev["locator"]["line_start"])
            for ev in (h.get("evidence") or [])
            if ev.get("locator")
        }
        for h in named_holders
    ]
    vols = [{ev["locator"]["volume"] for ev in (h.get("evidence") or []) if ev.get("locator")} for h in named_holders]

    existing_links = {
        tuple(sorted([l["a"], l["b"]]))
        for l in seed.get("holder_links", [])
        if l.get("a") and l.get("b")
    }
    kin_pairs = {
        tuple(sorted([k["from_id"], k["to_id"]]))
        for k in seed.get("kin_edges", [])
        if k.get("from_id") in id_to_idx and k.get("to_id") in id_to_idx
    }

    # --- 1. Matriks kemiripan multi-core ARM64 NEON via RapidFuzz ---
    t_sim0 = time.perf_counter()
    mat_full = process.cdist(phons, phons, scorer=fuzz.token_sort_ratio, workers=workers, dtype=np.float32)
    mat_jw = process.cdist(phons, phons, scorer=fuzz.WRatio, workers=workers, dtype=np.float32)
    # Untuk core_name, skor hanya sah bila kedua string tidak kosong
    mat_core = process.cdist(cores, cores, scorer=fuzz.token_sort_ratio, workers=workers, dtype=np.float32)
    sim_ms = (time.perf_counter() - t_sim0) * 1000.0

    # --- 2. Blocking kandidat + Gerbang Cannot-Link ---
    cannot_link: set[tuple[str, str]] = set(kin_pairs)
    veto_counts: Counter[str] = Counter()
    veto_examples: dict[str, list[dict[str, Any]]] = defaultdict(list)

    cand_pairs: list[tuple[int, int]] = []
    gamma_rows: list[list[int]] = []
    seed_mask_rows: list[bool] = []
    pair_meta: list[dict[str, Any]] = []

    for i in range(n):
        if not phons[i]:
            continue
        for j in range(i + 1, n):
            if not phons[j]:
                continue
            dt = year_gap(spans[i], spans[j])
            s_full = float(mat_full[i, j])
            s_wr = float(mat_jw[i, j])
            both_core = bool(cores[i] and cores[j])
            s_core = float(mat_core[i, j]) if both_core else 0.0

            # Fast pre-filter blocking
            if dt > 30:
                continue
            if s_full < 78.0 and not (both_core and s_core >= 88.0 and len(cores[i]) >= 4 and len(cores[j]) >= 4):
                continue

            pair_key = (ids[i], ids[j]) if ids[i] < ids[j] else (ids[j], ids[i])

            # Gerbang Cannot-Link 1: Sudah punya relasi KIN
            if pair_key in kin_pairs:
                veto_counts["CL_KIN_EDGE"] += 1
                if len(veto_examples["CL_KIN_EDGE"]) < 5:
                    veto_examples["CL_KIN_EDGE"].append({"a": ids[i], "b": ids[j], "sim": round(s_full, 1)})
                continue

            # Gerbang Cannot-Link 2: Penanda pembeda eksplisit (ibu vs adik ibu, oude vs jonge, _A_ vs _B_)
            conflict = has_distinct_qualifier_conflict(named_holders[i], named_holders[j])
            if conflict:
                cannot_link.add(pair_key)
                veto_counts[conflict] += 1
                if len(veto_examples[conflict]) < 5:
                    veto_examples[conflict].append({
                        "a": ids[i], "label_a": named_holders[i].get("source_form"),
                        "b": ids[j], "label_b": named_holders[j].get("source_form"),
                        "sim": round(s_full, 1),
                    })
                continue

            # Gerbang Cannot-Link 3: Gelar multi-pemegang tanpa nama pribadi pembeda (mis. Radja Parampoan Pauh vs Indrapura)
            is_multi_tl = (tls[i] in MULTI_HOLDER_TITLES) or (tls[j] in MULTI_HOLDER_TITLES)
            bare_generic = (not cores[i]) or (not cores[j])
            same_place = (places[i] == places[j])
            same_region = (regions[i] is not None and regions[i] == regions[j])
            if (is_multi_tl or "parampuan" in phons[i]) and bare_generic:
                if (not same_place) or dt > 3:
                    cannot_link.add(pair_key)
                    veto_counts["CL_MULTI_HOLDER_TITLE_GUARD"] += 1
                    if len(veto_examples["CL_MULTI_HOLDER_TITLE_GUARD"]) < 6:
                        veto_examples["CL_MULTI_HOLDER_TITLE_GUARD"].append({
                            "a": ids[i], "place_a": places[i], "period_a": named_holders[i].get("period"),
                            "b": ids[j], "place_b": places[j], "period_b": named_holders[j].get("period"),
                        })
                    continue

            # Encode fitur diskrit Fellegi-Sunter (0 = bukti paling kuat)
            # f0: phon_sim (4 level)
            f0 = 0 if s_full >= 96 else (1 if s_full >= 90 else (2 if s_full >= 84 else 3))
            # f1: core_sim (4 level)
            if both_core and s_core >= 94 and min(len(cores[i]), len(cores[j])) >= 4:
                f1 = 0
            elif both_core and s_core >= 84:
                f1 = 1
            elif not both_core:
                f1 = 2
            else:
                f1 = 3
            # f2: temporal_gap (4 level)
            f2 = 0 if dt == 0 else (1 if dt <= 3 else (2 if dt <= 12 else 3))
            # f3: spatial_match (3 level, tanpa wildcard PLACE:UMUM)
            if same_place and places[i] != "PLACE:UMUM":
                f3 = 0
            elif same_region or (regions[i] and regions[j] and corridors[i] == corridors[j]):
                f3 = 1
            else:
                f3 = 2
            # f4: title_line_match (3 level)
            if tls[i] and tls[i] == tls[j]:
                f4 = 0
            elif not tls[i] or not tls[j]:
                f4 = 1
            else:
                f4 = 2
            # f5: provenance_overlap (3 level)
            same_loc = bool(locs[i] & locs[j])
            same_vol = bool(vols[i] & vols[j])
            f5 = 0 if same_loc else (1 if same_vol else 2)

            cand_pairs.append((i, j))
            gamma_rows.append([f0, f1, f2, f3, f4, f5])
            seed_mask_rows.append(
                (pair_key in existing_links)
                or (same_loc and s_full >= 92)
                or (dt == 0 and same_place and s_full >= 96 and f1 == 0)
            )
            pair_meta.append({
                "i": i, "j": j, "pair_key": pair_key,
                "sim_full": round(s_full, 1), "sim_wratio": round(s_wr, 1), "sim_core": round(s_core, 1),
                "dt": dt, "same_place": same_place, "same_region": same_region,
                "same_loc": same_loc, "same_vol": same_vol,
                "already_linked": pair_key in existing_links,
                "bare_generic": bare_generic,
            })

    gamma_arr = np.array(gamma_rows, dtype=np.int32) if gamma_rows else np.zeros((0, 6), dtype=np.int32)
    seed_mask = np.array(seed_mask_rows, dtype=bool)
    n_levels = [4, 4, 4, 3, 3, 3]
    fs_probs, fs_weights, em_meta = fit_fellegi_sunter_em(gamma_arr, n_levels, seed_mask)

    # --- 3. Klasifikasi 3 Tier Pasangan + Saringan Kategori & Entropi Spasial (Model 2) ---
    tier1_hard: list[dict[str, Any]] = []
    tier2_track_edges: list[tuple[str, str, float]] = []
    tier2_pairs: list[dict[str, Any]] = []
    tier3_cross: list[dict[str, Any]] = []
    pruned_candidates: list[dict[str, Any]] = []
    pruned_counts: Counter[str] = Counter()

    for idx, meta in enumerate(pair_meta):
        prob = float(fs_probs[idx])
        wt = float(fs_weights[idx])
        i, j = meta["i"], meta["j"]
        ha, hb = named_holders[i], named_holders[j]
        reg_a, reg_b = regions[i], regions[j]
        row = {
            "fs_prob": round(prob, 4),
            "fs_weight_bits": round(wt, 2),
            "sim_full": meta["sim_full"],
            "sim_core": meta["sim_core"],
            "dt": meta["dt"],
            "same_place": meta["same_place"],
            "same_region": meta["same_region"],
            "same_locator": meta["same_loc"],
            "already_linked": meta["already_linked"],
            "holder_a": ids[i],
            "label_a": ha.get("source_form"),
            "period_a": ha.get("period"),
            "place_a": places[i],
            "region_a": reg_a,
            "holder_b": ids[j],
            "label_b": hb.get("source_form"),
            "period_b": hb.get("period"),
            "place_b": places[j],
            "region_b": reg_b,
        }

        # Gerbang Kategori Keras: entri karantina (luar wilayah / tak tentu) dilarang masuk jalur kandidat peta
        if reg_a is None or reg_b is None:
            if prob >= 0.72 and meta["sim_full"] >= 86:
                veto_counts["CL_OUT_OF_CATEGORY"] += 1
                pruned_counts["OUT_OF_CATEGORY"] += 1
                row["prune_reason"] = "OUT_OF_CATEGORY"
                row["reason"] = "Salah satu entri berada di luar 9 kategori wilayah aktif (karantina luar/tak tentu)"
                pruned_candidates.append(row)
            continue

        # Tier 1: Duplikat Teknis (dt == 0, wilayah aktif sama, sim kuat, probabilitas tinggi)
        if meta["dt"] == 0 and (meta["same_place"] or meta["same_region"]) and meta["sim_full"] >= 90 and prob >= 0.85:
            row["tier"] = "TIER1_HARD_DUPLICATE_REVIEW"
            row["reason"] = "Lokator arsip identik" if meta["same_loc"] else "Tahun sama, wilayah cocok, fonetik VOC-Melayu >=90"
            row["suggested_action"] = "AUDIT_MERGE_OR_DISAMBIGUATE"
            tier1_hard.append(row)
            tier2_track_edges.append((ids[i], ids[j], prob))
        # Tier 2: Jalur Tokoh Kandidat Multi-Tahun (wilayah aktif sama, termasuk Minangkabau<->Suruaso di DAREK_INTI)
        elif (
            1 <= meta["dt"] <= 20
            and (meta["same_place"] or meta["same_region"])
            and not meta["bare_generic"]
            and meta["sim_full"] >= 86
            and meta["sim_core"] >= 85
            and prob >= 0.80
        ):
            row["tier"] = "TIER2_CANDIDATE_TRACK"
            row["reason"] = f"Wilayah {reg_a} selaras, selisih {meta['dt']} thn, inti nama={meta['sim_core']}"
            row["suggested_action"] = "LINK_POSSIBLE_SAME_HOLDER_AND_GROUP_TRACK"
            tier2_pairs.append(row)
            tier2_track_edges.append((ids[i], ids[j], prob))
        # Tier 3: Kandidat Mobilitas Lintas Wilayah Aktif (disaring Entropi Spasial H_adj, I_eff, dan Kernel Spasio-Temporal K)
        elif (
            not meta["same_region"]
            and meta["dt"] <= 12
            and not meta["bare_generic"]
            and meta["sim_full"] >= 90
            and meta["sim_core"] >= 92
            and prob >= 0.72
        ):
            ta = cores[i].split()
            tb = cores[j].split()
            matched: list[tuple[str, str]] = []
            for x in ta:
                best_y = max(tb, key=lambda y: fuzz.ratio(x, y), default=None)
                if best_y and fuzz.ratio(x, best_y) >= 84.0:
                    matched.append((x, best_y))

            dkm = CC.haversine_region_km(reg_a, reg_b)
            k_st = math.exp(-meta["dt"] / 10.0) * math.exp(-dkm / 260.0)

            if not matched:
                pruned_counts["NO_DISTINCT_CORE"] += 1
                row["prune_reason"] = "NO_DISTINCT_CORE"
                row["reason"] = "Tidak ada token nama pribadi pembeda di luar gelar generik"
                pruned_candidates.append(row)
                continue

            i_eff = sum(
                min(_token_idf(x), _token_idf(y)) * math.exp(-max(_token_h_adj(x), _token_h_adj(y)))
                for x, y in matched
            )
            max_h_adj = max(max(_token_h_adj(x), _token_h_adj(y)) for x, y in matched)
            row["i_eff_bits"] = round(i_eff, 2)
            row["max_h_adj_bits"] = round(max_h_adj, 3)
            row["distance_km"] = round(dkm, 1)
            row["k_spatiotemporal"] = round(k_st, 3)
            row["matched_tokens"] = sorted({x for x, _ in matched})

            if max_h_adj >= 1.05 or i_eff < 2.40:
                pruned_counts["HIGH_ENTROPY_TITLE_HOMONYM"] += 1
                row["prune_reason"] = "HIGH_ENTROPY_TITLE_HOMONYM"
                row["reason"] = (
                    f"Homonim gelar lintas wilayah (H_adj={max_h_adj:.2f} bit, I_eff={i_eff:.2f} bit, "
                    f"token={row['matched_tokens']})"
                )
                pruned_candidates.append(row)
            elif k_st < 0.18:
                pruned_counts["LOW_SPATIOTEMPORAL_PLAUSIBILITY"] += 1
                row["prune_reason"] = "LOW_SPATIOTEMPORAL_PLAUSIBILITY"
                row["reason"] = f"Plausibilitas spasio-temporal rendah (dt={meta['dt']} thn, d={dkm:.0f} km, K={k_st:.2f})"
                pruned_candidates.append(row)
            else:
                row["tier"] = "TIER3_CROSS_PLACE_MOBILITY"
                row["reason"] = (
                    f"Lintas wilayah ({reg_a} <-> {reg_b}), selisih {meta['dt']} thn, "
                    f"I_eff={i_eff:.2f}b, K={k_st:.2f}"
                )
                row["suggested_action"] = "KEEP_SEPARATE_ADD_MOBILITY_CANDIDATE"
                tier3_cross.append(row)

    # Clustering aman Cannot-Link untuk Candidate Entity Tracks
    track_clusters = cluster_with_cannot_link(
        node_ids=ids,
        spans_by_id=spans_by_id,
        candidate_edges=tier2_track_edges,
        cannot_link=cannot_link,
        max_cluster_span=25,
    )

    # Verifikasi keras: 0 pelanggaran Cannot-Link di dalam seluruh klaster
    cl_violations = 0
    for comp in track_clusters:
        for a_idx in range(len(comp)):
            for b_idx in range(a_idx + 1, len(comp)):
                pk = (comp[a_idx], comp[b_idx]) if comp[a_idx] < comp[b_idx] else (comp[b_idx], comp[a_idx])
                if pk in cannot_link:
                    cl_violations += 1

    # Rangkum klaster jalur tokoh
    by_id = {h["holder_id"]: h for h in named_holders}
    track_summaries = []
    for k_idx, comp in enumerate(sorted(track_clusters, key=lambda c: (-len(c), c[0])), 1):
        comp_sorted = sorted(comp, key=lambda cid: (spans_by_id[cid][0], cid))
        yrs = [y for cid in comp_sorted for y in spans_by_id[cid] if y > 0]
        pls = sorted({places[id_to_idx[cid]] for cid in comp_sorted})
        track_summaries.append({
            "track_id": f"TRK:{k_idx:03d}",
            "n_attestations": len(comp_sorted),
            "year_min": min(yrs) if yrs else None,
            "year_max": max(yrs) if yrs else None,
            "places": pls,
            "representative_label": by_id[comp_sorted[0]].get("source_form"),
            "holder_ids": comp_sorted,
            "labels": [f"{by_id[cid].get('source_form')} ({by_id[cid].get('period')})" for cid in comp_sorted],
        })

    # --- 4. Seri Kolektif ---
    collective_series = build_collective_series(collective_holders, viz_by_id)

    # --- 5. Ringkasan audit Raja Parampuan (verifikasi lintas tempat termasuk Pauh) ---
    parampoan_audit = []
    for h in all_holders:
        sf = (h.get("source_form") or "").lower()
        tl = h.get("title_line_id") or ""
        if tl == "TITLE:RADJA_PARAMPOWAN" or "paramp" in sf or "peremp" in sf:
            parampoan_audit.append({
                "holder_id": h["holder_id"],
                "label": h.get("source_form"),
                "period": h.get("period"),
                "place_hint": h.get("place_hint"),
                "effective_place": infer_effective_place(h, viz_by_id),
                "viz_current_place": (viz_by_id.get(h["holder_id"]) or {}).get("place_id"),
            })

    total_ms = (time.perf_counter() - t0) * 1000.0
    n_att_in_tracks = sum(t["n_attestations"] for t in track_summaries)
    reduced_by_tracks = n_att_in_tracks - len(track_summaries)
    reduced_by_collective = len(collective_holders) - len(collective_series)

    report = {
        "meta": {
            "seed_holders": len(all_holders),
            "viz_holders": len(viz["holders"]),
            "named_titled_holders": len(named_holders),
            "collective_holders": len(collective_holders),
            "other_excluded_holders": len(excluded_holders),
            "cpu_count": os.cpu_count(),
            "rapidfuzz_cdist_ms": round(sim_ms, 2),
            "total_runtime_ms": round(total_ms, 2),
            "cannot_link_pairs": len(cannot_link),
            "cannot_link_violations": cl_violations,
        },
        "fellegi_sunter_em": {
            "candidate_pairs_scored": len(cand_pairs),
            **em_meta,
        },
        "cannot_link_vetoes": {
            "counts": dict(veto_counts),
            "examples": dict(veto_examples),
        },
        "tiers_summary": {
            "tier1_hard_duplicate_pairs": len(tier1_hard),
            "tier2_candidate_track_pairs": len(tier2_pairs),
            "tier2_candidate_tracks": len(track_summaries),
            "tier2_attestations_grouped": n_att_in_tracks,
            "tier3_cross_place_mobility_pairs": len(tier3_cross),
            "tier3_pruned_candidates": len(pruned_candidates),
            "tier4_collective_series": len(collective_series),
        },
        "candidate_cleaning": {
            "model": "Sample-Adjusted Spatial Entropy H_adj(t) + Effective Core Info I_eff + Spatio-Temporal Kernel K(dt, d_km)",
            "thresholds": {"max_h_adj_bits": 1.05, "min_i_eff_bits": 2.40, "min_k_spatiotemporal": 0.18},
            "pruned_counts": dict(sorted(pruned_counts.items())),
            "pruned_total": len(pruned_candidates),
            "pruned_candidates": sorted(
                pruned_candidates,
                key=lambda r: (r.get("prune_reason") or "", -r["fs_prob"], r["holder_a"], r["holder_b"]),
            ),
        },
        "visual_load_projection": {
            "raw_viz_nodes": len(viz["holders"]),
            "after_collective_collapse": len(viz["holders"]) - reduced_by_collective,
            "after_collective_and_tracks": len(viz["holders"]) - reduced_by_collective - reduced_by_tracks,
            "saved_by_collective": reduced_by_collective,
            "saved_by_candidate_tracks": reduced_by_tracks,
        },
        "parampoan_place_audit": parampoan_audit,
        "tier1_hard_duplicates": sorted(tier1_hard, key=lambda r: (-r["fs_prob"], -r["sim_full"])),
        "tier2_candidate_tracks": track_summaries,
        "tier3_cross_place_mobility": sorted(tier3_cross, key=lambda r: (-r["fs_prob"], r["dt"])),
        "tier4_collective_series": collective_series,
    }

    review_rows = (
        sorted(tier1_hard, key=lambda r: (-r["fs_prob"], -r["sim_full"]))
        + sorted(tier2_pairs, key=lambda r: (-r["fs_prob"], r["dt"]))
        + sorted(tier3_cross, key=lambda r: (-r["fs_prob"], r["dt"]))
    )
    return report, review_rows


def write_outputs(report: dict[str, Any], review_rows: list[dict[str, Any]]) -> None:
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    cols = [
        "tier", "fs_prob", "fs_weight_bits", "sim_full", "sim_core", "dt",
        "same_place", "same_locator", "already_linked",
        "holder_a", "label_a", "period_a", "place_a",
        "holder_b", "label_b", "period_b", "place_b",
        "reason", "suggested_action",
    ]
    with REVIEW_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in review_rows:
            w.writerow({c: r.get(c) for c in cols})


def main() -> None:
    report, review_rows = run_dedup_audit()
    write_outputs(report, review_rows)
    m = report["meta"]
    ts = report["tiers_summary"]
    vp = report["visual_load_projection"]
    print(f"=== Fellegi-Sunter + Cannot-Link Audit ({m['cpu_count']} cores, {m['total_runtime_ms']} ms; cdist={m['rapidfuzz_cdist_ms']} ms) ===")
    print(f"Holders: {m['seed_holders']} seed / {m['viz_holders']} viz | named={m['named_titled_holders']}, collective={m['collective_holders']}, other={m['other_excluded_holders']}")
    print(f"Fellegi-Sunter EM: scored={report['fellegi_sunter_em']['candidate_pairs_scored']} pairs, pi_match={report['fellegi_sunter_em']['pi_match']}")
    print(f"Cannot-Link: {m['cannot_link_pairs']} pairs, violations={m['cannot_link_violations']}, vetoes={report['cannot_link_vetoes']['counts']}")
    print(f"Tier 1 (Hard duplicate review, dt=0): {ts['tier1_hard_duplicate_pairs']} pairs")
    for r in report["tier1_hard_duplicates"]:
        print(f"  [T1 P={r['fs_prob']:.3f} W={r['fs_weight_bits']:+.1f}b loc={r['same_locator']}] {r['holder_a']} ({r['label_a']}, {r['period_a']}, {r['place_a']}) <-> {r['holder_b']} ({r['label_b']}, {r['period_b']}, {r['place_b']})")
    print(f"Tier 2 (Candidate tracks, dt 1..20): {ts['tier2_candidate_tracks']} tracks covering {ts['tier2_attestations_grouped']} attestations ({ts['tier2_candidate_track_pairs']} pairs)")
    for t in report["tier2_candidate_tracks"][:10]:
        print(f"  [{t['track_id']} n={t['n_attestations']} {t['year_min']}-{t['year_max']} {','.join(t['places'])}] {', '.join(t['labels'][:4])}")
    print(f"Tier 3 (Cross-place mobility links, keep separate): {ts['tier3_cross_place_mobility_pairs']} pairs")
    for r in report["tier3_cross_place_mobility"][:8]:
        print(f"  [T3 P={r['fs_prob']:.3f} dt={r['dt']}] {r['holder_a']} ({r['place_a']} {r['period_a']}) <-> {r['holder_b']} ({r['place_b']} {r['period_b']})")
    print(f"Tier 4 (Collective series): {ts['tier4_collective_series']} tracks from {m['collective_holders']} collective nodes (-{vp['saved_by_collective']} nodes)")
    print(f"Visual projection: {vp['raw_viz_nodes']} -> {vp['after_collective_collapse']} (kolektif) -> {vp['after_collective_and_tracks']} (kolektif + candidate tracks)")
    print("\n=== Audit Tempat Raja Parampuan (termasuk Pauh) ===")
    for p in report["parampoan_place_audit"]:
        flag = "  <-- SALAH MAPPING ke PADANG di viz lama!" if p["effective_place"] != p["viz_current_place"] else ""
        print(f"  {p['holder_id']} | {p['period']} | hint={p['place_hint']} | viz={p['viz_current_place']} -> eff={p['effective_place']}{flag}")
    print(f"\nWritten: {REPORT_JSON}")
    print(f"Written: {REVIEW_CSV} ({len(review_rows)} rows)")


if __name__ == "__main__":
    main()
