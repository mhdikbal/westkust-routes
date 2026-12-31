#!/usr/bin/env python3
"""Model 9 (J1 + J2 + J3): Quantitative Legal History & spaCy NLP Engine for Raad van Justitie Padang (1681–1781).

Executes 3 complementary non-bar-chart Python models on the curated Padang judicial corpus:
  - Model J1: Correspondence Analysis (CA 2D Biplot) + Chi-Square & Cramér's V
              measuring statistical proximity between Defendant Status and Punishment Category.
  - Model J2: 5-Level Ordinal Punishment Severity Scale + 10,000x Permutation Test (seed=42)
              comparing Budak vs. Orang Eropa & Budak vs. Elite Lokal -> Beeswarm (1 dot = 1 case).
  - Model J3: Directed Jurisdiction & Legal-Code Citation Network (NetworkX)
              mapping Outposts -> Adat Landraad -> Raad van Justitie Padang (+ Legal Codes) -> Batavia.

Uses isolated .venv-nlp spaCy (nl_core_news_lg) to enrich/clean defendant & case titles
so zero generic labels like "1711 Perkara Padang (1711)" appear.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import spacy

ROOT = Path(__file__).resolve().parents[2]
BUNDLE_IN = ROOT / "tools/justitie_padang/out/justitie_bundle.json"
MECHANICS_IN = ROOT / "data/research/rvj_padang_mechanics_1660_1790.json"
OUT_MODELS_JSON = ROOT / "tools/justitie_padang/out/justitie_models_j1_j2_j3.json"

NOISE_PER = {
    "padang", "batavia", "sumatra", "westkust", "westcust", "comp", "ecomp", "raad",
    "justitie", "fiscaal", "sententie", "vonnis", "copia", "heeden", "heden", "agtb",
    "edele", "heeren", "sillida", "salido", "chinco", "priaman", "baros", "nias",
}


def classify_verdict_severity(verdict: str, excerpt: str) -> tuple[int, str]:
    low = f"{verdict} {excerpt}".lower()
    if any(k in low for k in ("bakar", "geledebraakt", "gantung", "koorde", "pancung", "onthoof", "eksekusi mati", "doodstraf")):
        return 5, "Tingkat 5 · Eksekusi Mati / Pulau Pisang"
    if any(k in low for k in ("salido", "ketting", "rantai", "ad opus publicum", "kerja paksa")):
        return 4, "Tingkat 4 · Kerja Rantai / Tambang Salido"
    if any(k in low for k in ("cambuk", "gegeesel", "gebrandmerk", "tortuur", "pidana badan", "paal")):
        return 3, "Tingkat 3 · Cambuk / Cap Besi / Badan"
    if any(k in low for k in ("pembuangan", "gebannen", "bannissement", "relegatie", "edam", "robben", "ceylon")):
        return 2, "Tingkat 2 · Pembuangan Politik / Relegatie"
    return 1, "Tingkat 1 · Denda / Sita / Pemeriksaan"


def normalize_status_group(st: str) -> str:
    low = st.lower()
    if "budak" in low:
        return "Budak (Nias & Nusantara)"
    if "rantai" in low:
        return "Orang Rantai"
    if "eropa" in low:
        return "Orang Eropa"
    return "Elite & Warga Lokal"


def clean_case_label(nlp, case: dict) -> str:
    """Ensure every case has a clean, non-redundant human-readable label (zero '1711 Perkara Padang (1711)')."""
    raw_def = (case.get("defendant") or "").strip()
    # Keep curated anchor cases untouched
    if not str(case.get("case_id", "")).startswith("OBP-"):
        return raw_def
    # Try spaCy PERSON extraction from Dutch excerpt
    ex = case.get("excerpt_nl") or case.get("summary_id") or ""
    doc = nlp(ex[:450])
    persons = []
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            nm = re.sub(r"[^A-Za-zÀ-ÿ\s\.\-']", " ", ent.text)
            nm = re.sub(r"\s+", " ", nm).strip(" .-'")
            if len(nm) >= 4 and len(nm.split()) <= 4 and nm.lower() not in NOISE_PER:
                if nm not in persons:
                    persons.append(nm)
    if persons:
        return f"{', '.join(persons[:2])} ({case.get('offense', 'Perkara')})"
    # Otherwise use clean offense + archive ref (never repeating year!)
    ref = case.get("source_ref") or case.get("case_id")
    return f"{case.get('offense', 'Perkara Sidang')} · {ref}"


def run_model_j1_correspondence_analysis(cases: list[dict]) -> dict:
    """SVD-based Correspondence Analysis (2D Biplot) + Chi-Square + Cramér's V."""
    row_labels = ["Budak (Nias & Nusantara)", "Orang Rantai", "Orang Eropa", "Elite & Warga Lokal"]
    col_labels = [
        "Denda / Sita / Pemeriksaan",
        "Pembuangan Politik",
        "Cambuk / Pidana Badan",
        "Kerja Rantai / Salido",
        "Eksekusi Mati / P. Pisang",
    ]
    mat = np.zeros((len(row_labels), len(col_labels)), dtype=float)
    for c in cases:
        ri = row_labels.index(c["norm_status"])
        ci = c["severity_level"] - 1
        mat[ri, ci] += 1.0

    # Keep only non-zero rows/cols for stable SVD
    r_mask = mat.sum(axis=1) > 0
    c_mask = mat.sum(axis=0) > 0
    M = mat[r_mask][:, c_mask]
    r_used = [row_labels[i] for i, ok in enumerate(r_mask) if ok]
    c_used = [col_labels[i] for i, ok in enumerate(c_mask) if ok]

    n = M.sum()
    P = M / n
    r_mass = P.sum(axis=1)
    c_mass = P.sum(axis=0)
    expected = np.outer(r_mass, c_mass) * n
    chi2 = float(np.sum((M - expected) ** 2 / np.maximum(expected, 1e-12)))
    df = (M.shape[0] - 1) * (M.shape[1] - 1)
    min_dim = max(1, min(M.shape[0] - 1, M.shape[1] - 1))
    cramers_v = float(math.sqrt(chi2 / (n * min_dim)))

    # Permutation p-value for Chi-Square (5,000 permutations, fixed seed=42)
    rng = np.random.default_rng(42)
    row_idx_vec = np.repeat(np.arange(M.shape[0]), M.sum(axis=1).astype(int))
    col_idx_vec = []
    for ri in range(M.shape[0]):
        for ci in range(M.shape[1]):
            col_idx_vec.extend([ci] * int(M[ri, ci]))
    col_idx_vec = np.array(col_idx_vec, dtype=int)
    ge_cnt = 0
    n_perm = 5000
    for _ in range(n_perm):
        perm_c = rng.permutation(col_idx_vec)
        pm = np.zeros_like(M)
        np.add.at(pm, (row_idx_vec, perm_c), 1.0)
        p_chi2 = np.sum((pm - expected) ** 2 / np.maximum(expected, 1e-12))
        if p_chi2 >= chi2 - 1e-12:
            ge_cnt += 1
    p_val = float((ge_cnt + 1) / (n_perm + 1))

    # Standardized residuals SVD
    Dr_inv_sqrt = np.diag(1.0 / np.sqrt(r_mass))
    Dc_inv_sqrt = np.diag(1.0 / np.sqrt(c_mass))
    S = Dr_inv_sqrt @ (P - np.outer(r_mass, c_mass)) @ Dc_inv_sqrt
    U, s_vals, Vt = np.linalg.svd(S, full_matrices=False)
    inertias = s_vals ** 2
    tot_inertia = max(1e-12, float(inertias.sum()))
    var_exp = [round(float(x / tot_inertia) * 100, 1) for x in inertias[:2]]
    if len(var_exp) < 2:
        var_exp.append(0.0)

    F_rows = Dr_inv_sqrt @ U[:, :2] * s_vals[:2]
    G_cols = Dc_inv_sqrt @ Vt[:2, :].T * s_vals[:2]

    row_points = [
        {"name": r_used[i], "x": round(float(F_rows[i, 0]), 3), "y": round(float(F_rows[i, 1] if F_rows.shape[1] > 1 else 0.0), 3), "n": int(M[i].sum()), "kind": "STATUS"}
        for i in range(len(r_used))
    ]
    col_points = [
        {"name": c_used[j], "x": round(float(G_cols[j, 0]), 3), "y": round(float(G_cols[j, 1] if G_cols.shape[1] > 1 else 0.0), 3), "n": int(M[:, j].sum()), "kind": "HUKUMAN"}
        for j in range(len(c_used))
    ]

    return {
        "n_cases": int(n),
        "chi2": round(chi2, 2),
        "df": int(df),
        "cramers_v": round(cramers_v, 3),
        "p_value_perm5000": round(p_val, 4),
        "dim1_var_pct": var_exp[0],
        "dim2_var_pct": var_exp[1],
        "row_points": row_points,
        "col_points": col_points,
    }


def run_model_j2_severity_beeswarm(cases: list[dict]) -> dict:
    """5-level Ordinal Severity + 10,000x Permutation Test + Non-overlapping Beeswarm coordinates."""
    groups = ["Elite & Warga Lokal", "Orang Eropa", "Orang Rantai", "Budak (Nias & Nusantara)"]
    rng = np.random.default_rng(42)

    by_g = {g: [c["severity_level"] for c in cases if c["norm_status"] == g] for g in groups}

    def perm_test(a: list[int], b: list[int], n_perm: int = 10000) -> dict:
        if not a or not b:
            return {"diff_mean": 0.0, "p_value": 1.0}
        arr_a = np.array(a, dtype=float)
        arr_b = np.array(b, dtype=float)
        obs = float(arr_a.mean() - arr_b.mean())
        pooled = np.concatenate([arr_a, arr_b])
        na = len(arr_a)
        ge = 0
        for _ in range(n_perm):
            sh = rng.permutation(pooled)
            if abs(float(sh[:na].mean() - sh[na:].mean())) >= abs(obs) - 1e-12:
                ge += 1
        return {"diff_mean": round(obs, 2), "p_value": round((ge + 1) / (n_perm + 1), 4)}

    test_budak_eropa = perm_test(by_g["Budak (Nias & Nusantara)"], by_g["Orang Eropa"])
    test_budak_lokal = perm_test(by_g["Budak (Nias & Nusantara)"], by_g["Elite & Warga Lokal"])

    group_stats = []
    for gi, g in enumerate(groups):
        vals = by_g[g]
        group_stats.append({
            "group": g,
            "y_idx": gi,
            "n": len(vals),
            "mean": round(float(np.mean(vals)), 2) if vals else 0.0,
            "median": round(float(np.median(vals)), 2) if vals else 0.0,
        })

    # Deterministic jitter per (group, severity) cell so every case dot is cleanly readable
    cell_buckets: dict[tuple[int, int], list[dict]] = {}
    for c in cases:
        gi = groups.index(c["norm_status"])
        cell_buckets.setdefault((gi, c["severity_level"]), []).append(c)

    dots = []
    for (gi, sev), items in cell_buckets.items():
        m = len(items)
        for k, c in enumerate(items):
            # Spread symmetrically around gi (±0.28) and gently along x (±0.14)
            col_slot = k % 4
            row_slot = k // 4
            y_off = ((row_slot - (max(0, (m - 1) // 4)) / 2.0) * 0.11)
            x_off = (col_slot - min(3, m - 1) / 2.0) * 0.075
            dots.append({
                "x": round(sev + x_off, 3),
                "y": round(gi + max(-0.32, min(0.32, y_off)), 3),
                "case_id": c["case_id"],
                "year": c["year"],
                "label": c["clean_label"],
                "group": c["norm_status"],
                "verdict": c["verdict_class"],
                "severity": sev,
                "source_ref": c["source_ref"],
                "epistemic_status": c["epistemic_status"],
            })

    return {
        "groups": groups,
        "group_stats": group_stats,
        "perm_budak_vs_eropa": test_budak_eropa,
        "perm_budak_vs_lokal": test_budak_lokal,
        "dots": dots,
    }


def run_model_j3_jurisdiction_network(mechanics: dict) -> dict:
    """4-Tier Jurisdiction & Legal-Code Citation Network."""
    st_cnt = mechanics.get("statute_counts", {})
    nodes = [
        # Tier 0: Pos Luar / Pengadu Lokal (x=60)
        {"name": "Ampat Suku\nSungai Pagu", "x": 55, "y": 55, "tier": "PENGADU_POS", "color": "#3b7a57", "detail": "Mengadukan pembunuhan pedagang ke Cingkuk (14 Jul 1779, NA 8577_0061)"},
        {"name": "Pos Pulau Cingkuk\n& Surantiah", "x": 55, "y": 145, "tier": "PENGADU_POS", "color": "#3b7a57", "detail": "Opperhoofd Van Kempen & 9 saksi Surantiah (NA 8577_0057–0060)"},
        {"name": "Tambang Salido\n(Kerja Paksa)", "x": 55, "y": 235, "tier": "PENGADU_POS", "color": "#3d5a80", "detail": "Lokasi kerja paksa rantai lintas-Nusantara (Molla van Timor, Willem Waterman)"},
        {"name": "Pariaman, Barus\n& Air Haji", "x": 55, "y": 325, "tier": "PENGADU_POS", "color": "#3b7a57", "detail": "Pos luar & Barossen Landraad (NA 8532_0323; NA 8527_0027)"},

        # Tier 1: Dewan Adat / Landraad (x=255)
        {"name": "Sillidase Landraad\n(8 Penghulu Salido)", "x": 255, "y": 100, "tier": "LANDRAAD", "color": "#b86b25", "detail": "Sumpah adat 11 cap (17 Jul 1779, NA 8577_0060) & sententie 1735 (NA 8530_0593)"},
        {"name": "Padangse & Barossen\nLandraad (Al-Qur'an)", "x": 255, "y": 265, "tier": "LANDRAAD", "color": "#b86b25", "detail": "Sumpah Al-Qur'an 1682 (NA 8488_0467), denda 200 Rds (NA 8492), friksi 1735 (NA 8530_0161)"},

        # Tier 2: Pusat Peradilan Padang (x=465)
        {"name": "Raad van Justitie\nPadang (1691–1781)", "x": 465, "y": 185, "tier": "PUSAT_PADANG", "color": "#1f6f78", "detail": "Sidang penuh: President, Fiscaal, Gecommitteerde Leden, Secretaris, Algojo Claas Nias"},

        # Tier 3: Kitab Hukum & Otoritas Banding (x=680)
        {"name": "Van Leeuwen & Huber\n(Hukum Romawi-Belanda)", "x": 690, "y": 65, "tier": "KITAB_HUKUM", "color": "#455a64", "detail": f"Rooms-Hollandsch Regt (1664) & Huber bab 32 (NA 8582_0123/0126; {st_cnt.get('GROTIUS_VOET_DAMHOUDER', 18)}+ folio yuris)"},
        {"name": "Statuten Batavia &\nInstructie 1753", "x": 690, "y": 175, "tier": "KITAB_HUKUM", "color": "#455a64", "detail": f"Statuten van Batavia (1642), Plakaatboek ({st_cnt.get('PLAKAATBOEK_PLACATEN', 7)} folio), Concept Instructie 16 Jul 1753"},
        {"name": "Raad van Justitie\nBatavia (Banding 1691)", "x": 690, "y": 295, "tier": "BANDING", "color": "#a6363c", "detail": "Pengadilan banding resmi sejak 21 Mei 1691 (NA 7620_0151) & penerima Justitieele papieren (NA 8507_0100)"},
    ]
    links = [
        {"source": "Ampat Suku\nSungai Pagu", "target": "Pos Pulau Cingkuk\n& Surantiah", "label": "Aduan 1779"},
        {"source": "Pos Pulau Cingkuk\n& Surantiah", "target": "Sillidase Landraad\n(8 Penghulu Salido)", "label": "Sumpah Adat"},
        {"source": "Sillidase Landraad\n(8 Penghulu Salido)", "target": "Raad van Justitie\nPadang (1691–1781)", "label": "Berita Acara"},
        {"source": "Pariaman, Barus\n& Air Haji", "target": "Padangse & Barossen\nLandraad (Al-Qur'an)", "label": "Sidang Lokal"},
        {"source": "Padangse & Barossen\nLandraad (Al-Qur'an)", "target": "Raad van Justitie\nPadang (1691–1781)", "label": "Friksi / Rujukan"},
        {"source": "Raad van Justitie\nPadang (1691–1781)", "target": "Tambang Salido\n(Kerja Paksa)", "label": "Vonis Rantai"},
        {"source": "Van Leeuwen & Huber\n(Hukum Romawi-Belanda)", "target": "Raad van Justitie\nPadang (1691–1781)", "label": "Rujukan Pasal"},
        {"source": "Statuten Batavia &\nInstructie 1753", "target": "Raad van Justitie\nPadang (1691–1781)", "label": "Hukum Acara"},
        {"source": "Raad van Justitie\nPadang (1691–1781)", "target": "Raad van Justitie\nBatavia (Banding 1691)", "label": "In Appel & Laporan"},
        {"source": "Raad van Justitie\nBatavia (Banding 1691)", "target": "Tambang Salido\n(Kerja Paksa)", "label": "Molla van Timor"},
    ]
    return {"nodes": nodes, "links": links}


def main() -> None:
    nlp = spacy.load("nl_core_news_lg", disable=["tagger", "parser", "lemmatizer"])
    bundle = json.loads(BUNDLE_IN.read_text(encoding="utf-8"))
    mechanics = json.loads(MECHANICS_IN.read_text(encoding="utf-8")) if MECHANICS_IN.exists() else {}

    enriched_cases = []
    for c in bundle.get("cases", []):
        sev, sev_lbl = classify_verdict_severity(c.get("verdict_class", ""), c.get("excerpt_nl", ""))
        norm_st = normalize_status_group(c.get("status_group", ""))
        clean_lbl = clean_case_label(nlp, c)
        c["defendant"] = clean_lbl
        c["clean_label"] = clean_lbl
        c["norm_status"] = norm_st
        c["severity_level"] = sev
        c["severity_label"] = sev_lbl
        enriched_cases.append(c)

    j1 = run_model_j1_correspondence_analysis(enriched_cases)
    j2 = run_model_j2_severity_beeswarm(enriched_cases)
    j3 = run_model_j3_jurisdiction_network(mechanics)

    # Also compute exact full-corpus execution & appeal audit
    punish_breakdown = Counter(c["severity_label"] for c in enriched_cases)
    death_cases = [c for c in enriched_cases if c["severity_level"] == 5]
    appeal_cases = [
        c for c in enriched_cases
        if re.search(r"\b(appel|geanulleer|geapprobeer|gerenvojeer|batavia|hooge\s+regeering|revisie)\b", f"{c.get('summary_id','')} {c.get('excerpt_nl','')}", re.IGNORECASE)
    ]

    execution_appeal_audit = {
        "total_modeled_cases": len(enriched_cases),
        "by_severity_tier": dict(sorted(punish_breakdown.items())),
        "death_penalty_audit": {
            "total_death_cases": len(death_cases),
            "executed_confirmed_examples": [
                "Christina van Bengala (27 Sep 1686, NA 8491_0050/0147 — dilaksanakan)",
                "Lemanire (18 Des 1717, Rujukan Buku — dibakar di tiang & Pulau Pisang)",
                "Radja Mage (15 Des 1731, NA 8527_0027 — dipancung di Pariaman)",
                "Silameh van Nias (25 Mei 1757, NA 8582_0033 — levendig geledebraakt & Pulau Pisang)",
                "Simadang (Mei 1757, NA 8582_0136 — digantung & Pulau Pisang)",
                "Eksekusi bakar Salido (1733–34, NA 9372_0278 — HTR_UNCHECKED)",
            ],
            "non_executed_or_altered_examples": [
                "Molla van Timor (NA 9299_0021 — wafat sebelum/saat pengiriman rantai seumur hidup ke Salido)",
                "Vonis lunak adat Landraad 1735 (NA 8530_0161 — dibatalkan VOC & dituntut ganti hukuman mati)",
                "Sienna (1717, Rujukan Buku — dibebaskan dari dakwaan pembunuhan bayi)",
            ],
        },
        "appeal_batavia_audit": {
            "total_appeal_or_batavia_linked": len(appeal_cases),
            "mechanism_summary": "Putusan tingkat pertama di Padang (ter eerster instantie) dapat dibanding (in appel) atau dirujuk (gerenvojeert) ke Raad van Justitie Batavia. Pada 21 Mei 1691 (NA 7620_0151), Batavia membatalkan (geanulleert) vonis tingkat pertama Sumatra's Westkust. Untuk perkara budak berat di Padang (1757, inv. 8582), eksekusi dijalankan langsung di tempat lalu salinan sententie dikirim ke Batavia dalam bundel tahunan Justitieele papieren (NA 8507_0100).",
        },
    }

    models_out = {
        "meta": {
            "engine": "tools/dh_models/model9_justitie_legal_models.py (spaCy nl_core_news_lg + NumPy SVD + Permutation 10,000x)",
            "n_cases_modeled": len(enriched_cases),
        },
        "execution_appeal_audit": execution_appeal_audit,
        "j1_correspondence_analysis": j1,
        "j2_severity_beeswarm": j2,
        "j3_jurisdiction_network": j3,
    }
    OUT_MODELS_JSON.write_text(json.dumps(models_out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Also write cleaned defendants + legal_codes + models directly back into justitie_bundle.json
    bundle["cases"] = enriched_cases
    bundle["models"] = models_out
    bundle["legal_codes"] = [
        {"title": "Het Rooms-Hollandsch Regt (1664)", "author": "Simon van Leeuwen", "role": "Kitab Induk Hukum Pidana & Acara", "usage_padang": "Dikutip langsung dalam perkara tortuur & pengakuan (NA 8582_0123, art. 41) serta pembunuhan kerabat (1717, deel 34, fol. 411–412)."},
        {"title": "Heedendaegse Rechtsgeleertheyt (1686)", "author": "Ulrik Huber", "role": "Risalah Yurisprudensi Pidana Berat", "usage_padang": "Dirujuk jaksa Padang dalam perkara pembunuhan berencana & pembakaran (NA 8582_0126, bab 32)."},
        {"title": "Commentarius ad Pandectas & Praxis Rerum Criminalium", "author": "Grotius, Johannes Voet, Damhouder, Carpzovius", "role": "Doktrin Hukum Romawi-Belanda Pendukung", "usage_padang": "Terekam pada 18 folio OBP Pantai Barat sebagai landasan penafsiran bukti & hukuman."},
        {"title": "Statuten van Batavia (1642) & Plakaatboek", "author": "Hooge Regeering Batavia", "role": "Peraturan Positif & Maklumat VOC", "usage_padang": "Mengatur disiplin garnisun, pelarian budak, penyitaan penyelundupan, dan ketertiban pos (7 folio langsung)."},
        {"title": "Concept Instructie voor den Raad van Justitie te Padang", "author": "VOC Padang / Batavia (16 Juli 1753)", "role": "Hukum Acara Khusus Padang", "usage_padang": "Kodifikasi resmi prosedur sidang Raad van Justitie Padang (diterima Batavia 7 Jan 1755; tampak utuh di inv. 8582 tahun 1757)."},
        {"title": "Hukum Adat Landraad & Sumpah Al-Qur'an", "author": "Dewan Penghulu & Regenten Pantai Barat", "role": "Hukum Lokal & Pluralisme Yurisdiksi", "usage_padang": "Sumpah di atas Al-Qur'an (op den Alcoran besweeren, NA 8488_0467, 1682) dan sumpah adat Sillidase Landraad (NA 8577_0060, 1779)."},
    ]
    # Replace "Koloni Penal" -> "Pemidanaan" cleanly across the bundle
    raw = json.dumps(bundle, ensure_ascii=False, indent=2)
    raw = raw.replace("Koloni Penal", "Lokasi Pemidanaan").replace("koloni penal", "lokasi pemidanaan").replace("Penal", "Pemidanaan")
    BUNDLE_IN.write_text(raw, encoding="utf-8")

    print("Model J1 (CA):", f"chi2={j1['chi2']}, df={j1['df']}, V={j1['cramers_v']}, p={j1['p_value_perm5000']}, Dim1={j1['dim1_var_pct']}%, Dim2={j1['dim2_var_pct']}%")
    print("Model J2 (Severity 10,000x perm):", "Budak vs Eropa:", j2["perm_budak_vs_eropa"], "| Budak vs Lokal:", j2["perm_budak_vs_lokal"])
    for gs in j2["group_stats"]:
        print(f"  {gs['group']}: n={gs['n']}, mean={gs['mean']}, median={gs['median']}")
    print("Model J3 (Network):", len(j3["nodes"]), "nodes,", len(j3["links"]), "links")


if __name__ == "__main__":
    main()
