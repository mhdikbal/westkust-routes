"""Klasifikasi Geografis Bayesian & Gerbang Karantina Kategori (Non-Destruktif, Deterministik).

Membersihkan simpul-simpul yang sebelumnya jatuh ke ruang tangkap umum (`PLACE:UMUM` /
"Pesisir Umum") atau tercampur dengan entitas luar Sumatera Barat (`PLACE:LUAR` seperti
Aceh, Perak, Johor, Jambi, Palembang) menggunakan model matematis multi-sinyal:

Model 1 — Bayesian Multi-Signal Geographic Log-Odds + 2-Pass Harmonic Label Propagation:
    l_i(r) = w_canon * I[place_i in r]
           + w_hint  * Phi_gaz(hint_i; r)
           + w_text  * Phi_gaz(label_i, quote_i, note_i; r)
           + w_kin   * mean_{j in N_KIN(i)} I[r_j = r]
           + w_cand  * mean_{j in N_CAND(i)} I[r_j = r]
           + w_tl    * I[H_spatial(TL_i) <= 0.50] * P(r | TL_i)

    P(r | i) = exp(l_i(r)) / (exp(l_0) + sum_{r'} exp(l_i(r')))
    H(i)     = -sum_r P(r | i) * log2(P(r | i))

Gerbang Keanggotaan Kategori:
  1. ACTIVE_CANON / ACTIVE_RECOVERED: r* in 9 wilayah aktif Sumatera dengan P(r*|i) >= 0.85 dan H(i) <= 0.80 bit.
  2. QUARANTINE_EXTERNAL: P(EXTERNAL_POLITY|i) >= 0.78 (Aceh, Perak, Johor, Jambi, Palembang) ->
     dipisahkan dari peta aktif & jembatan kandidat lintas wilayah, tetap tersimpan di arsip audit.
  3. QUARANTINE_UNLOCALIZED: tidak ada wilayah aktif yang memenuhi ambang posterior/entropi ->
     dipisahkan dari peta aktif (menghapus pin samudera "Pesisir Umum" dan jembatan kandidat semunya).
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any

# 9 Wilayah Geografis Aktif pada Peta Sumatera 3D (tanpa catch-all PESISIR_UMUM; RANTAU_TIMUR murni Minangkabau Timur)
ACTIVE_REGION_DEFS: list[dict[str, Any]] = [
    {
        "id": "BARUS_UTARA",
        "label": "Barus · Singkil · Natal · Air Bangis",
        "short": "Barus–Utara",
        "zone": "PASISIA_UTARA",
        "color": "#0284c7",
        "lat": 1.65,
        "lon": 98.55,
        "places": ["PLACE:SINGKIL", "PLACE:BAROS", "PLACE:NATAL", "PLACE:AIR_BANGIS", "PLACE:PASAMAN", "PLACE:NIAS"],
    },
    {
        "id": "PARIAMAN_TIKU",
        "label": "Pariaman · Tiku · Ulakan · Toboh",
        "short": "Pariaman–Tiku",
        "zone": "PASISIA_UTARA",
        "color": "#0ea5e9",
        "lat": -0.52,
        "lon": 99.98,
        "places": ["PLACE:TIKU", "PLACE:ULAKAN", "PLACE:PRIAMAN", "PLACE:LUBUK_ALUNG"],
    },
    {
        "id": "PADANG_PAUH",
        "label": "Padang · Pauh · Koto Tangah",
        "short": "Padang–Pauh",
        "zone": "PASISIA_TENGAH",
        "color": "#d97706",
        "lat": -0.94,
        "lon": 100.35,
        "places": ["PLACE:COTTATENGA", "PLACE:PADANG", "PLACE:PAUH"],
    },
    {
        "id": "SALIDO_PAINAN",
        "label": "Salido · Painan · Banda X",
        "short": "Salido–Painan",
        "zone": "ENKLAVE_SELATAN",
        "color": "#15803d",
        "lat": -1.42,
        "lon": 100.62,
        "places": [
            "PLACE:TARUSAN", "PLACE:SIGUNTUR", "PLACE:BAYANG", "PLACE:SILLIDA",
            "PLACE:PAINAN", "PLACE:BONGA_PASSAN", "PLACE:BANDAR_X", "PLACE:BATANGCAPAS", "PLACE:AIR_HAJI",
        ],
    },
    {
        "id": "INDRAPURA_SELATAN",
        "label": "Indrapura · Anak Sungai · Manjuto · Silebar",
        "short": "Indrapura",
        "zone": "ENKLAVE_SELATAN",
        "color": "#db2777",
        "lat": -2.18,
        "lon": 100.98,
        "places": ["PLACE:INDRAPURA", "PLACE:MENJUTA", "PLACE:SILEBAR"],
    },
    {
        "id": "AGAM_BATIPUAH",
        "label": "Agam · Batipuah · V–XII Koto · Danau",
        "short": "Agam–Batipuah",
        "zone": "DAREK",
        "color": "#9333ea",
        "lat": -0.35,
        "lon": 100.42,
        "places": ["PLACE:AGAM", "PLACE:DANAU", "PLACE:V_KOTO", "PLACE:VII_KOTO", "PLACE:IX_KOTO", "PLACE:BATIPUAH"],
    },
    {
        "id": "DAREK_INTI",
        "label": "Pagaruyung · Suruaso · Limo Kaum · Kubuang XIII",
        "short": "Pagaruyung–Darek",
        "zone": "DAREK",
        "color": "#7c3aed",
        "lat": -0.52,
        "lon": 100.78,
        "places": [
            "PLACE:PAGARUYUNG", "PLACE:MINANGKABAU", "PLACE:SURUASO",
            "PLACE:LIMO_KAUM", "PLACE:SUNGAI_TARAP", "PLACE:KUBUANG_TIGO_BALEH",
        ],
    },
    {
        "id": "SUNGAI_PAGU_KERINCI",
        "label": "Sungai Pagu · Kerinci",
        "short": "Sungai Pagu",
        "zone": "DAREK",
        "color": "#6366f1",
        "lat": -1.78,
        "lon": 101.35,
        "places": ["PLACE:SUNGAI_PAGU", "PLACE:KERINCI"],
    },
    {
        "id": "DAREK_TIMUR_SIJUNJUNG",
        "label": "Sijunjung · Buo · Sumpur Kudus · Padang Sibusuk",
        "short": "Sijunjung–Buo",
        "zone": "DAREK",
        "color": "#8b5cf6",
        "lat": -0.68,
        "lon": 101.02,
        "places": ["PLACE:SIJUNJUNG", "PLACE:BUO", "PLACE:SUMPUR_KUDUS", "PLACE:PADANG_SIBUSUK"],
    },
    {
        "id": "JAMBI_BATANG_HARI",
        "label": "Jambi · Siguntur Dharmasraya · Sitiung · Limun",
        "short": "Jambi–Batang Hari",
        "zone": "RANTAU_LUAR",
        "color": "#059669",
        "lat": -1.45,
        "lon": 102.35,
        "places": ["PLACE:JAMBI", "PLACE:SIGUNTUR_DHARMASRAYA", "PLACE:SITIUNG", "PLACE:LIMUN"],
    },
    {
        "id": "RANTAU_TIMUR",
        "label": "Rantau Timur · Patapahan · Siak · Indragiri",
        "short": "Rantau Timur",
        "zone": "RANTAU_LUAR",
        "color": "#0d9488",
        "lat": 0.15,
        "lon": 101.85,
        "places": ["PLACE:SIAK_KUANTAN", "PLACE:INDERAGIRI"],
    },
]

ACTIVE_REGION_IDS: set[str] = {rd["id"] for rd in ACTIVE_REGION_DEFS}
ACTIVE_REGION_LATLON: dict[str, tuple[float, float]] = {rd["id"]: (rd["lat"], rd["lon"]) for rd in ACTIVE_REGION_DEFS}

CANON_PLACE_TO_REGION: dict[str, str] = {}
for _rd in ACTIVE_REGION_DEFS:
    for _pl in _rd["places"]:
        CANON_PLACE_TO_REGION[_pl] = _rd["id"]

# Bobot log-odds Bayesian Model 1
W_CANON = 6.0
W_HINT = 5.5
W_TEXT_PRIMARY = 4.2
W_TEXT_SECONDARY = 1.5  # bila place_hint eksplisit sudah cocok, sebutan sampingan di kutipan panjang diberi bobot rendah
W_KIN = 3.2
W_CAND = 2.0
W_TL_PRIOR = 2.2
L0_NULL = 1.0
MIN_POSTERIOR_ACTIVE = 0.85
MAX_ENTROPY_ACTIVE = 0.80
MIN_POSTERIOR_EXTERNAL = 0.78

# Pola gazetteer arsip terverifikasi dari catatan kaki GM, CD, DR, dan NA8488
ARCHIVAL_GAZETTEER_RULES: list[tuple[str, str]] = [
    (
        "BARUS_UTARA",
        r"\bbatahan\b|\bsikilang\b|\bsicarbou\b|a-?\s*yerbangi|siboulouang|groot-?passamang"
        r"|la-?\s*rago|\bnias\b|\bbaros\b|radja\s+di\s*hilir",
    ),
    ("PARIAMAN_TIKU", r"\btoboh\b|\bmangopo\b|ticou\s+en\s+mangopo"),
    ("AGAM_BATIPUAH", r"\bvii\s*kott?a|\bxii\s*kott?a|\bv\s*kott?a"),
    ("DAREK_INTI", r"\bgoegoe\b|radja\s+gagar\s+alam|ra\^?ja\s+surasoan|keyser\s+van\s+manincabo|padang\s*gant|songij?\s*tr?a[pb]|sungai\s*tara[pb]|pagg?er\s*r?o[ei]+j?o?ng|sourouas+a|siruras+a"),
    ("SALIDO_PAINAN", r"kambang_1682_borgtogt|gubernur\s+sillida|\bpaynan\b|thien\s+plaatsen"),
    (
        "INDRAPURA_SELATAN",
        r"anak\s+s(?:u|o)ng|\boury\b|\burai\b|gulema[it]|radja\s+achmatsjah|radja\s+ag-?\s*meicha",
    ),
    ("DAREK_TIMUR_SIJUNJUNG", r"\bsijunjung\b|\bsijoenj[ao]ng\b|padang\s*sibo?es+o?e|padang\s*sibusuk|\bboeo\b|\bbuo\b|\bsompoe\b(?!\s*malala)|sumpur\s*kudus|\bsoemanik\b|\bsumanik\b"),
    ("JAMBI_BATANG_HARI", r"\bjamb[iy]\b|\bdharmasraya\b|\bsitiung\b|\bsitij?ongh?\b|\bsation\b|\bbatoedjingi\b|\bbatudjingi\b|\blim[ou]e?n\b|\btambes+ie\b|\bdjoedjoehan\b|\bjujuhan\b|batang\s*hari|baginda\s*rat[oe]+|mangondjaja"),
    ("RANTAU_TIMUR", r"\bandragiry\b|\bindragiri\b|\bsiak\b|\bpatapahan\b|\bkampar\b|\bkuantan\b"),
    ("EXTERNAL_POLITY", r"\bjohor\b|\batjeh\b|\baceh\b|\batchin\b|\bperak\b|\bpalembang\b"),
]

_JAMBI_CORRIDOR_RE = re.compile(
    r"\bdharmasraya\b|batang\s*hari|\bsitiung\b|\bsitij?ongh?\b|\bsation\b|\bbatoedjingi\b|\bbatudjingi\b|\bmangondjaja\b|\bjamb[iy]\b|\blim[ou]e?n\b",
    re.I,
)
_SIJUNJUNG_BUO_RE = re.compile(
    r"\bsijunjung\b|\bsijoenj[ao]ng\b|padang\s*sibo?es+o?e|padang\s*sibusuk|\bboeo\b|\bsompoe\b(?!\s*malala)|sumpur\s*kudus",
    re.I,
)
_COASTAL_SIGUNTUR_RE = re.compile(r"boven\s+troussan|tarusan", re.I)

_ALL_MODEL_CATS = [rd["id"] for rd in ACTIVE_REGION_DEFS] + ["EXTERNAL_POLITY"]


def haversine_region_km(reg_a: str, reg_b: str) -> float:
    """Jarak geodesik Haversine (km) antara dua pusat wilayah aktif."""
    if reg_a == reg_b:
        return 0.0
    if reg_a not in ACTIVE_REGION_LATLON or reg_b not in ACTIVE_REGION_LATLON:
        return 9999.0
    lat1, lon1 = map(math.radians, ACTIVE_REGION_LATLON[reg_a])
    lat2, lon2 = map(math.radians, ACTIVE_REGION_LATLON[reg_b])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2.0) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2.0) ** 2
    return 6371.0 * 2.0 * math.asin(math.sqrt(min(1.0, a)))


def classify_holder_categories(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    seed: dict[str, Any],
) -> dict[str, Any]:
    """Jalankan Model 1 (Bayesian Multi-Signal + 2-Pass Harmonic Label Propagation) untuk semua pemegang."""
    seed_by_id = {h["holder_id"]: h for h in seed.get("holders", [])}

    # Adjacency KIN & CANDIDATE_SAME_HOLDER
    kin_adj: dict[str, list[str]] = defaultdict(list)
    cand_adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        u, v = e.get("from"), e.get("to")
        if not u or not v:
            continue
        if e.get("type") == "KIN":
            kin_adj[u].append(v)
            kin_adj[v].append(u)
        elif e.get("type") == "CANDIDATE_SAME_HOLDER":
            cand_adj[u].append(v)
            cand_adj[v].append(u)

    # Prior garis gelar berentropi rendah (H_spatial <= 0.50 bit, min 2 pemegang kanonik)
    tl_reg_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for h in holders:
        pid = h.get("place_id") or ""
        tl = h.get("title_line_id")
        if pid in CANON_PLACE_TO_REGION and tl:
            tl_reg_counts[tl][CANON_PLACE_TO_REGION[pid]] += 1

    tl_priors: dict[str, tuple[str, float, float]] = {}
    for tl, cnts in sorted(tl_reg_counts.items()):
        tot = sum(cnts.values())
        h_tl = -sum((c / tot) * math.log2(c / tot) for c in cnts.values() if c > 0)
        if tot >= 2 and h_tl <= 0.50:
            top_r, top_c = cnts.most_common(1)[0]
            tl_priors[tl] = (top_r, top_c / tot, round(h_tl, 3))

    # 2-pass klasifikasi & propagasi label harmonik
    known_reg: dict[str, str] = {
        h["id"]: CANON_PLACE_TO_REGION[h["place_id"]]
        for h in holders
        if (h.get("place_id") or "") in CANON_PLACE_TO_REGION
    }

    per_holder: dict[str, dict[str, Any]] = {}
    for _pass in range(2):
        per_holder = {}
        for h in sorted(holders, key=lambda x: x["id"]):
            hid = h["id"]
            s = seed_by_id.get(hid, {})
            pid = h.get("place_id") or "PLACE:UMUM"
            logits = {c: 0.0 for c in _ALL_MODEL_CATS}
            signals: list[str] = []

            hint = str(s.get("place_hint") or h.get("place_hint") or "").lower()
            note_lbl = f"{h.get('label') or ''} {s.get('note') or h.get('note') or ''}".lower()
            ev_quotes = " ".join((ev.get("quote") or "") for ev in (s.get("evidence") or []))
            text_blob = f"{note_lbl} {ev_quotes}".lower()

            jambi_sub = bool(_JAMBI_CORRIDOR_RE.search(hint)) and not _COASTAL_SIGUNTUR_RE.search(hint)
            sij_sub = bool(_SIJUNJUNG_BUO_RE.search(hint)) or bool(_SIJUNJUNG_BUO_RE.search(str(h.get("label") or "")))

            if jambi_sub and pid != "PLACE:PADANG":
                logits["JAMBI_BATANG_HARI"] += W_CANON + 1.0
                signals.append("corridor_split:JAMBI_BATANG_HARI")
            elif sij_sub and pid not in {"PLACE:AGAM", "PLACE:BATIPUAH"}:
                logits["DAREK_TIMUR_SIJUNJUNG"] += W_CANON + 1.0
                signals.append("corridor_split:DAREK_TIMUR_SIJUNJUNG")
            elif pid in CANON_PLACE_TO_REGION:
                r_canon = CANON_PLACE_TO_REGION[pid]
                logits[r_canon] += W_CANON
                signals.append(f"canon:{pid}")
            else:
                hint_matched: set[str] = set()
                for cat, pat in ARCHIVAL_GAZETTEER_RULES:
                    if hint and re.search(pat, hint):
                        logits[cat] += W_HINT
                        hint_matched.add(cat)
                        signals.append(f"hint:{cat}")

                for cat, pat in ARCHIVAL_GAZETTEER_RULES:
                    if cat not in hint_matched and re.search(pat, text_blob):
                        w_txt = W_TEXT_SECONDARY if hint_matched else W_TEXT_PRIMARY
                        logits[cat] += w_txt
                        signals.append(f"text:{cat}({w_txt:.1f})")

                k_nbrs = [known_reg[nb] for nb in kin_adj.get(hid, []) if nb in known_reg]
                if k_nbrs:
                    for cat, c in sorted(Counter(k_nbrs).items()):
                        logits[cat] += W_KIN * (c / len(k_nbrs))
                        signals.append(f"kin:{cat}({c}/{len(k_nbrs)})")

                c_nbrs = [known_reg[nb] for nb in cand_adj.get(hid, []) if nb in known_reg]
                if c_nbrs:
                    for cat, c in sorted(Counter(c_nbrs).items()):
                        logits[cat] += W_CAND * (c / len(c_nbrs))
                        signals.append(f"cand:{cat}({c}/{len(c_nbrs)})")

                tl = h.get("title_line_id")
                if tl in tl_priors:
                    tr, tp, _ = tl_priors[tl]
                    logits[tr] += W_TL_PRIOR * tp
                    signals.append(f"tl:{tr}({tp:.2f})")

            # Posterior Softmax terhadap baseline bukti nol (L0_NULL) + Entropi Shannon
            exps = {c: math.exp(v) for c, v in logits.items() if v > 0.0}
            z = math.exp(L0_NULL) + sum(exps.values())
            probs = {c: v / z for c, v in exps.items()}
            p_null = math.exp(L0_NULL) / z
            ent = -sum(p * math.log2(p) for p in list(probs.values()) + [p_null] if p > 1e-12)
            ent = max(0.0, ent)

            if probs:
                best_cat, best_p = max(probs.items(), key=lambda kv: (kv[1], kv[0]))
            else:
                best_cat, best_p = "UNLOCALIZED", 0.0

            if best_cat == "EXTERNAL_POLITY" and best_p >= MIN_POSTERIOR_EXTERNAL:
                status = "QUARANTINE_EXTERNAL"
                region_id = None
                reason = "Entitas luar koridor Sumatera Barat–Darek–Rantau Timur (Aceh/Perak/Johor/Palembang)"
            elif best_cat in ACTIVE_REGION_IDS and best_p >= MIN_POSTERIOR_ACTIVE and ent <= MAX_ENTROPY_ACTIVE:
                status = "ACTIVE_CANON" if pid in CANON_PLACE_TO_REGION else "ACTIVE_RECOVERED"
                region_id = best_cat
                reason = (
                    "Tempat kanonik terverifikasi"
                    if status == "ACTIVE_CANON"
                    else f"Dipulihkan oleh posterior Bayesian (P={best_p:.3f}, H={ent:.2f} bit)"
                )
            else:
                status = "QUARANTINE_UNLOCALIZED"
                region_id = None
                reason = f"Bukti geografis di bawah ambang (P={best_p:.3f} < {MIN_POSTERIOR_ACTIVE}, H={ent:.2f} bit)"

            per_holder[hid] = {
                "holder_id": hid,
                "label": h.get("label") or s.get("source_form") or hid,
                "period": h.get("period"),
                "orig_place_id": pid,
                "status": status,
                "region_id": region_id,
                "best_category": best_cat,
                "posterior": round(best_p, 4),
                "entropy_bits": round(ent, 3),
                "signals": signals,
                "reason": reason,
            }
            if region_id is not None:
                known_reg[hid] = region_id

    status_counts = Counter(v["status"] for v in per_holder.values())
    recovered_list = sorted(
        [v for v in per_holder.values() if v["status"] == "ACTIVE_RECOVERED"],
        key=lambda x: (x["region_id"] or "", x["holder_id"]),
    )
    quarantined_list = sorted(
        [v for v in per_holder.values() if v["region_id"] is None],
        key=lambda x: (x["status"], x["holder_id"]),
    )

    return {
        "model": {
            "name": "Bayesian Multi-Signal Geo-Posterior + 2-Pass Harmonic Label Propagation",
            "weights": {
                "w_canon": W_CANON,
                "w_hint": W_HINT,
                "w_text_primary": W_TEXT_PRIMARY,
                "w_text_secondary": W_TEXT_SECONDARY,
                "w_kin": W_KIN,
                "w_cand": W_CAND,
                "w_tl_prior": W_TL_PRIOR,
                "l0_null": L0_NULL,
            },
            "thresholds": {
                "min_posterior_active": MIN_POSTERIOR_ACTIVE,
                "max_entropy_active_bits": MAX_ENTROPY_ACTIVE,
                "min_posterior_external": MIN_POSTERIOR_EXTERNAL,
            },
            "low_entropy_title_priors": len(tl_priors),
        },
        "counts": {
            "total_holders": len(per_holder),
            "active_total": status_counts["ACTIVE_CANON"] + status_counts["ACTIVE_RECOVERED"],
            "active_canon": status_counts["ACTIVE_CANON"],
            "active_recovered": status_counts["ACTIVE_RECOVERED"],
            "quarantined_total": status_counts["QUARANTINE_EXTERNAL"] + status_counts["QUARANTINE_UNLOCALIZED"],
            "quarantine_external": status_counts["QUARANTINE_EXTERNAL"],
            "quarantine_unlocalized": status_counts["QUARANTINE_UNLOCALIZED"],
            "active_regions": len(ACTIVE_REGION_DEFS),
        },
        "region_by_holder": {hid: v["region_id"] for hid, v in per_holder.items() if v["region_id"] is not None},
        "recovered_holders": [
            {
                "holder_id": v["holder_id"],
                "label": v["label"],
                "period": v["period"],
                "orig_place_id": v["orig_place_id"],
                "region_id": v["region_id"],
                "posterior": v["posterior"],
                "entropy_bits": v["entropy_bits"],
                "signals": v["signals"],
            }
            for v in recovered_list
        ],
        "quarantined_holders": [
            {
                "holder_id": v["holder_id"],
                "label": v["label"],
                "period": v["period"],
                "orig_place_id": v["orig_place_id"],
                "status": v["status"],
                "best_category": v["best_category"],
                "posterior": v["posterior"],
                "entropy_bits": v["entropy_bits"],
                "signals": v["signals"],
                "reason": v["reason"],
            }
            for v in quarantined_list
        ],
    }
