#!/usr/bin/env python3
"""Pemodelan Data, Uji Statistik, & Figur Publikasi 5 Sumber Awal Eropa (1515-1621) di Pesisir Barat Sumatra."""
from __future__ import annotations

import csv
import itertools
import json
import os
import re
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cache")

import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
PIRES_TXT = ROOT / "docs/tome_pires_1515_sumatra_extract.txt"
PARM_MD = ROOT / "docs/lediscoursdelana00parm.md"
DIAS_TXT = ROOT / "docs/kisah_kapal_karam_sumatra.txt"
LANC_MD = ROOT / "docs/voyagesofsirjame00markrich.md"
KERR11_MD = ROOT / "docs/gutenberg_13055_chapter3_11_extract.md"
KERR_CSV = ROOT / "data/research/gutenberg_13055_sumatra_mentions.csv"
BEAU_TXT = ROOT / "docs/beaulieu_1619_1622_harris_extract.txt"
ENTRY_CSV = ROOT / "data/research/aceh_westkust_entry_1529_1663.csv"
TRANSITIONS_CSV = ROOT / "data/research/regen_swk/office_transitions.csv"

OUT_PANEL_CSV = ROOT / "data/research/early_westkust_3sources_panel_1529_1621.csv"
OUT_MODEL_JSON = ROOT / "data/research/early_westkust_3sources_model.json"
FIG_DIR = ROOT / "docs/journal_figures"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas)\b",
    re.I,
)

ERAS = [
    ("1515_Pires", "1515\nPires"),
    ("1529_Parmentier", "1529\nParmentier"),
    ("1602_Lancaster", "1602\nLancaster"),
    ("1612_1613_Middleton_Best", "1612–13\nMid./Best"),
    ("1615_Surat_Emas_Claim", "1615\nSurat Emas"),
    ("1616_Peyton", "1616\nPeyton"),
    ("1621_Beaulieu", "1621\nBeaulieu"),
]

# Panel matriks epistemik deterministik (5 sumber awal Eropa 1515-1621 + klaim Surat Emas 1615)
PANEL_SPECS = [
    {
        "polity": "Barus",
        "place_id": "PL-BAROS",
        "1515_Pires": "AUTONOMOUS_LOCAL",
        "1529_Parmentier": "NON_ATTESTED",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "NON_ATTESTED",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "ACEH_OPERATIONAL_DOMINION",
        "1621_Beaulieu": "ACEH_OPERATIONAL_DOMINION",
        "concordance_1615_vs_1616": "CORROBORATED_OPERATIONAL",
        "concordance_1615_vs_1621": "CORROBORATED_OPERATIONAL",
        "locator": "docs/tome_pires_1515_sumatra_extract.txt L1549; docs/gutenberg_13055_chapter3_11_extract.md L5763; docs/beaulieu_1619_1622_harris_extract.txt L4220",
    },
    {
        "polity": "Pasaman",
        "place_id": "PL-PASAMAN",
        "1515_Pires": "NON_ATTESTED",
        "1529_Parmentier": "NON_ATTESTED",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "ACEH_OPERATIONAL_DOMINION",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "ACEH_OPERATIONAL_DOMINION",
        "1621_Beaulieu": "ACEH_OPERATIONAL_DOMINION",
        "concordance_1615_vs_1616": "CORROBORATED_OPERATIONAL",
        "concordance_1615_vs_1621": "CORROBORATED_OPERATIONAL",
        "locator": "docs/voyagesofsirjame00markrich.md L8829; docs/gutenberg_13055_chapter3_11_extract.md L5765; docs/beaulieu_1619_1622_harris_extract.txt L4220",
    },
    {
        "polity": "Tiku (Ticou/Tecoo)",
        "place_id": "PL-TIKU",
        "1515_Pires": "AUTONOMOUS_LOCAL",
        "1529_Parmentier": "AUTONOMOUS_LOCAL",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "ACEH_OPERATIONAL_DOMINION",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "ACEH_OPERATIONAL_DOMINION",
        "1621_Beaulieu": "ACEH_OPERATIONAL_DOMINION",
        "concordance_1615_vs_1616": "CORROBORATED_OPERATIONAL",
        "concordance_1615_vs_1621": "CORROBORATED_OPERATIONAL",
        "locator": "docs/tome_pires_1515_sumatra_extract.txt L1503; docs/lediscoursdelana00parm.md L3200; docs/voyagesofsirjame00markrich.md L8821; docs/beaulieu_1619_1622_harris_extract.txt L4220",
    },
    {
        "polity": "Pariaman (Priaman)",
        "place_id": "PL-PARIAMAN",
        "1515_Pires": "AUTONOMOUS_LOCAL",
        "1529_Parmentier": "AUTONOMOUS_LOCAL",
        "1602_Lancaster": "ACEH_COMMERCIAL_LINK",
        "1612_1613_Middleton_Best": "ACEH_OPERATIONAL_DOMINION",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "ACEH_OPERATIONAL_DOMINION",
        "1621_Beaulieu": "ACEH_OPERATIONAL_DOMINION",
        "concordance_1615_vs_1616": "CORROBORATED_OPERATIONAL",
        "concordance_1615_vs_1621": "CORROBORATED_OPERATIONAL",
        "locator": "docs/tome_pires_1515_sumatra_extract.txt L1487; docs/lediscoursdelana00parm.md L3799; docs/voyagesofsirjame00markrich.md L4092 & L10792; docs/beaulieu_1619_1622_harris_extract.txt L4221",
    },
    {
        "polity": "Padang / Cottatinga",
        "place_id": "PL-PADANG",
        "1515_Pires": "NON_ATTESTED",
        "1529_Parmentier": "NON_ATTESTED",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "NON_ATTESTED",
        "1615_Surat_Emas_Claim": "NON_ATTESTED",
        "1616_Peyton": "ACEH_OPERATIONAL_DOMINION",
        "1621_Beaulieu": "ACEH_OPERATIONAL_DOMINION",
        "concordance_1615_vs_1616": "NOT_CLAIMED_1615_BUT_ATTESTED_1616",
        "concordance_1615_vs_1621": "NOT_CLAIMED_1615_BUT_ATTESTED_1616_1621",
        "locator": "docs/gutenberg_13055_chapter3_11_extract.md L5765 (Cottatinga); docs/beaulieu_1619_1622_harris_extract.txt L4221 & L4381",
    },
    {
        "polity": "Salido (Salida)",
        "place_id": "PL-SALIDO",
        "1515_Pires": "NON_ATTESTED",
        "1529_Parmentier": "NON_ATTESTED",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "NON_ATTESTED",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "NON_ATTESTED",
        "1621_Beaulieu": "NON_ATTESTED",
        "concordance_1615_vs_1616": "UNATTESTED_OPERATIONAL_BY_1616",
        "concordance_1615_vs_1621": "UNATTESTED_OPERATIONAL_BY_1621",
        "locator": "docs/biostor-176520.md L1220 (Salida); 0 hits in Pires/Parmentier/Lancaster/Kerr/Beaulieu",
    },
    {
        "polity": "Indrapura (Andripour)",
        "place_id": "PL-INDRAPURA",
        "1515_Pires": "NON_ATTESTED",
        "1529_Parmentier": "AUTONOMOUS_LOCAL",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "NON_ATTESTED",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "NON_ATTESTED",
        "1621_Beaulieu": "EXPLICITLY_NON_ACEH",
        "concordance_1615_vs_1616": "UNATTESTED_OPERATIONAL_BY_1616",
        "concordance_1615_vs_1621": "DIRECTLY_FALSIFIED_BY_EYEWITNESS",
        "locator": "docs/lediscoursdelana00parm.md L3745-L3856; docs/beaulieu_1619_1622_harris_extract.txt L4228 & L4316 (autonomous 1621)",
    },
    {
        "polity": "Jambi (Jambo)",
        "place_id": "PL-JAMBI",
        "1515_Pires": "EXPLICITLY_NON_ACEH",
        "1529_Parmentier": "NON_ATTESTED",
        "1602_Lancaster": "NON_ATTESTED",
        "1612_1613_Middleton_Best": "NON_ATTESTED",
        "1615_Surat_Emas_Claim": "DIPLOMATIC_CLAIM_ONLY",
        "1616_Peyton": "EXPLICITLY_NON_ACEH",
        "1621_Beaulieu": "EXPLICITLY_NON_ACEH",
        "concordance_1615_vs_1616": "DIRECTLY_FALSIFIED_BY_EYEWITNESS",
        "concordance_1615_vs_1621": "DIRECTLY_FALSIFIED_BY_EYEWITNESS",
        "locator": "docs/tome_pires_1515_sumatra_extract.txt L1114 (Demak); docs/gutenberg_13055_chapter3_11_extract.md L5759; docs/beaulieu_1619_1622_harris_extract.txt L4226",
    },
]


def _exact_spearman_perm_p(x: list[float], y: list[float]) -> tuple[float, float]:
    obs_rho, _ = stats.spearmanr(x, y)
    ge_count = 0
    total = 0
    for perm in itertools.permutations(y):
        total += 1
        r_perm, _ = stats.spearmanr(x, perm)
        if r_perm >= obs_rho - 1e-12:
            ge_count += 1
    return float(obs_rho), float(ge_count / total)


def build_payload() -> dict:
    pires_txt = PIRES_TXT.read_text(encoding="utf-8", errors="ignore")
    pires_counts = {
        "menangkabau": len(re.findall(r"\bmenang\w*|\bmenanc\w*", pires_txt, re.I)),
        "baros_panchur": len(re.findall(r"\b(baros|barus|panchur|pansur)\b", pires_txt, re.I)),
        "priaman": len(re.findall(r"\bpriaman\b", pires_txt, re.I)),
        "tico": len(re.findall(r"\btico\b|\btiquo\b", pires_txt, re.I)),
        "jambi": len(re.findall(r"\bjambi\b", pires_txt, re.I)),
        "achin": len(re.findall(r"\bachin\b", pires_txt, re.I)),
    }

    parm_lines = PARM_MD.read_text(encoding="utf-8", errors="ignore").splitlines()
    parm_primary_slice = "\n".join(parm_lines[3129:3965])
    parm_aceh_primary_hits = len(re.findall(r"\b(achem|achin|atchin|aceh)\b", parm_primary_slice, re.I))
    parm_ticou_hits = len(re.findall(r"\bticou\b", parm_primary_slice, re.I))
    parm_indapour_hits = len(re.findall(r"\b(andripour|indapour|indrapour)\b", parm_primary_slice, re.I))

    lanc_text = LANC_MD.read_text(encoding="utf-8", errors="ignore")
    lanc_counts = {
        "achin": len(re.findall(r"\bachin\b", lanc_text, re.I)),
        "priaman": len(re.findall(r"\bpriaman\b", lanc_text, re.I)),
        "tiku_tecoo": len(re.findall(r"\b(tiku|tecoo|tecoa|tecoe)\b", lanc_text, re.I)),
        "passaman": len(re.findall(r"\bpassaman\b", lanc_text, re.I)),
        "indrapura_zero": len(re.findall(r"\b(indrap\w*|andrap\w*|indop\w*)\b", lanc_text, re.I)),
        "padang_zero": len(re.findall(r"\bpadang\b", lanc_text, re.I)),
        "salido_zero": len(re.findall(r"\bsalido\b", lanc_text, re.I)),
        "barus_zero": len(re.findall(r"\b(baros|barus|baruse)\b", lanc_text, re.I)),
    }

    beau_txt = BEAU_TXT.read_text(encoding="utf-8", errors="ignore")
    dias_txt = DIAS_TXT.read_text(encoding="utf-8", errors="ignore")
    dias_counts = {
        "samatra": len(re.findall(r"\bsamatra\b|\bçamatra\b", dias_txt, re.I)),
        "menencabo_monancabo": len(re.findall(r"\b(menencabo|monancabo)\b", dias_txt, re.I)),
        "campar": len(re.findall(r"\bcampar\b", dias_txt, re.I)),
        "xabandar_bendara_baleus": len(re.findall(r"\b(xabandar|bendara|baleus)\b", dias_txt, re.I)),
        "achem": len(re.findall(r"\bachem\b", dias_txt, re.I)),
    }
    beau_counts = {
        "achen": len(re.findall(r"\bachen\b", beau_txt, re.I)),
        "priaman": len(re.findall(r"\bpriam\w*\b", beau_txt, re.I)),
        "padang": len(re.findall(r"\bpadang\b", beau_txt, re.I)),
        "andripoura": len(re.findall(r"\bandri\w*pour\w*\b", beau_txt, re.I)),
        "manimcabo": len(re.findall(r"\bmanimcabo\b", beau_txt, re.I)),
        "jambi": len(re.findall(r"\bjamb[iy]\b", beau_txt, re.I)),
    }

    with KERR_CSV.open(encoding="utf-8") as f:
        kerr_rows = list(csv.DictReader(f))
    with ENTRY_CSV.open(encoding="utf-8") as f:
        entry_rows = list(csv.DictReader(f))
    with TRANSITIONS_CSV.open(encoding="utf-8") as f:
        transitions = list(csv.DictReader(f))
    panglima_count = sum(1 for t in transitions if "panglima" in (t.get("title", "") + " " + t.get("summary", "")).lower())

    dists = [float(r["dist_from_banda_aceh_km"]) for r in entry_rows]
    yr_oper = [float(r["year_aceh_panglima_operational"]) for r in entry_rows]
    rho_oper, p_oper_perm = _exact_spearman_perm_p(dists, yr_oper)

    claimed_1615 = [p for p in PANEL_SPECS if p["1615_Surat_Emas_Claim"] == "DIPLOMATIC_CLAIM_ONLY"]
    corroborated_1616 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1616"] == "CORROBORATED_OPERATIONAL"]
    unattested_1616 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1616"] == "UNATTESTED_OPERATIONAL_BY_1616"]
    falsified_1616 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1616"] == "DIRECTLY_FALSIFIED_BY_EYEWITNESS"]

    corroborated_1621 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1621"] == "CORROBORATED_OPERATIONAL"]
    unattested_1621 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1621"] == "UNATTESTED_OPERATIONAL_BY_1621"]
    falsified_1621 = [p["polity"] for p in claimed_1615 if p["concordance_1615_vs_1621"] == "DIRECTLY_FALSIFIED_BY_EYEWITNESS"]

    observed_pre_aceh = [
        p for p in PANEL_SPECS
        if p["1515_Pires"] == "AUTONOMOUS_LOCAL" or p["1529_Parmentier"] == "AUTONOMOUS_LOCAL"
    ]
    transitioned_1621 = [p["polity"] for p in observed_pre_aceh if p["1621_Beaulieu"] == "ACEH_OPERATIONAL_DOMINION"]
    outside_1621 = [p["polity"] for p in observed_pre_aceh if p["1621_Beaulieu"] != "ACEH_OPERATIONAL_DOMINION"]

    binom_res = stats.binomtest(len(corroborated_1621), len(claimed_1615), p=0.5, alternative="greater")

    return {
        "schema": "early_westkust_5sources_model_v2",
        "sources_verified": {
            "tome_pires_1515": {
                "file": "docs/tome_pires_1515_sumatra_extract.txt",
                "counts": pires_counts,
                "three_kings_menangkabau": True,
                "jambi_under_demak": True,
            },
            "parmentier_1529": {
                "file": "docs/lediscoursdelana00parm.md",
                "primary_lines": "3130-3965",
                "aceh_mentions_in_primary_1529": parm_aceh_primary_hits,
                "ticou_mentions": parm_ticou_hits,
                "indapour_mentions": parm_indapour_hits,
            },
            "henrique_dias_1561": {
                "file": "docs/kisah_kapal_karam_sumatra.txt",
                "counts": dias_counts,
                "xabandar_bendara_baleus_attested": True,
                "overland_10days_to_malacca": True,
                "gold_to_malacca_quintais_per_year": "12-15",
                "banda_de_fora_unnavigated_blindspot": True,
                "aceh_reputational_terror_bluff": True,
                "menencabo_campar_river_war_almadias": 80,
                "coastal_days_to_sunda_banten": 10,
                "locators": {
                    "blind_spot_banda_de_fora": "L1081-L1099",
                    "gold_12_15_quintais": "L1149-L1154",
                    "aceh_reputation_bluff": "L1736-L1740",
                    "menencabo_campar_court_80_almadias": "L1990-L2080",
                    "sunda_10_days_route": "L2108-L2153",
                },
            },
            "lancaster_middleton_best_1602_1613": {
                "file": "docs/voyagesofsirjame00markrich.md",
                "counts": lanc_counts,
            },
            "kerr_vol9_1613_1619": {
                "file": "docs/gutenberg_13055_chapter3_11_extract.md",
                "swept_paragraphs_count": len(kerr_rows),
            },
            "beaulieu_1621": {
                "file": "docs/beaulieu_1619_1622_harris_extract.txt",
                "counts": beau_counts,
                "padang_southernmost_conquest": True,
                "indrapura_jambi_manimcabo_autonomous": True,
                "iskandar_muda_1621_letter_3ports": ["Priaman", "Ticow", "Passaman"],
            },
        },
        "claim_vs_eyewitness_concordance_1615_1616": {
            "surat_emas_1615_claimed_count": len(claimed_1615),
            "corroborated_operational_by_1616": corroborated_1616,
            "unattested_operational_by_1616": unattested_1616,
            "directly_falsified_by_1616_eyewitness": falsified_1616,
            "corroboration_rate": round(len(corroborated_1616) / len(claimed_1615), 4),
            "binomial_p_gt_half": round(float(binom_res.pvalue), 4),
        },
        "claim_vs_eyewitness_concordance_1615_1621": {
            "surat_emas_1615_claimed_count": len(claimed_1615),
            "corroborated_operational_by_1621": corroborated_1621,
            "unattested_operational_by_1621": unattested_1621,
            "directly_falsified_by_1616_1621_eyewitness": falsified_1621,
            "corroboration_rate": round(len(corroborated_1621) / len(claimed_1615), 4),
            "falsification_rate": round(len(falsified_1621) / len(claimed_1615), 4),
        },
        "paired_1515_1529_to_1621_transition": {
            "ports_observed_autonomous_pre_aceh": [p["polity"] for p in observed_pre_aceh],
            "transitioned_to_aceh_operational_by_1621": transitioned_1621,
            "remained_outside_aceh_by_1621": outside_1621,
        },
        "north_south_operational_diffusion": {
            "n_ports": len(entry_rows),
            "spearman_rho": round(rho_oper, 4),
            "exact_perm_p_onesided": round(p_oper_perm, 4),
            "total_permutations": 720,
            "verdict": "POSITIVE_DIRECTION_UNDERPOWERED_SMALL_N",
        },
        "institutional_layering": {
            "stratum_0_1515": "Three Kings of Menangkabau & Baros-Tico-Priaman autonomous kingdoms (Tomé Pires 1515)",
            "stratum_1_1529": "Chabandaire de Ticou & Seigneurie lokal (Parmentier 1529)",
            "stratum_1b_1561": "Xabandar/Xeque + Bendara + Baleus/Principaes + 80 war almadias + 12-15 quintais/yr Monancabo gold to Malacca + 10-day overland corridor + Aceh reputational bluff vs. local autonomy (Henrique Dias 1561)",
            "stratum_2_1612_1621": "Governor + Council of 16 Chiefs + Aceh Chop/Barter & Padang conquest limit (Middleton 1612, Best 1613, Peyton 1616, Beaulieu 1621)",
            "stratum_3_1663_1667": f"Pengusiran Panglima Aceh & konversi ke Regent VOC ({panglima_count} transisi terkait Panglima di /regen/)",
        },
        "panel_rows": PANEL_SPECS,
    }


def export_figure(payload: dict, entry_rows: list[dict]) -> None:
    state_map = {
        "NON_ATTESTED": (0, "#e2e8f0", "0"),
        "AUTONOMOUS_LOCAL": (1, "#0f766e", "Autonomous"),
        "ACEH_COMMERCIAL_LINK": (2, "#0284c7", "Aceh Trade"),
        "ACEH_OPERATIONAL_DOMINION": (3, "#b45309", "Operational"),
        "DIPLOMATIC_CLAIM_ONLY": (4, "#7c3aed", "1615 Claim"),
        "EXPLICITLY_NON_ACEH": (5, "#dc2626", "Non-Aceh"),
    }

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.6})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.8), dpi=300, gridspec_kw={"width_ratios": [1.55, 1.0]})
    fig.patch.set_facecolor("white")

    polities = [r["polity"] for r in PANEL_SPECS]
    era_keys = [e[0] for e in ERAS]
    era_lbls = [e[1] for e in ERAS]
    mat = np.zeros((len(polities), len(era_keys)), dtype=int)
    for i, r in enumerate(PANEL_SPECS):
        for j, ek in enumerate(era_keys):
            mat[i, j] = state_map[r[ek]][0]

    from matplotlib.colors import ListedColormap
    cmap = ListedColormap([state_map[k][1] for k in (
        "NON_ATTESTED", "AUTONOMOUS_LOCAL", "ACEH_COMMERCIAL_LINK",
        "ACEH_OPERATIONAL_DOMINION", "DIPLOMATIC_CLAIM_ONLY", "EXPLICITLY_NON_ACEH"
    )])
    ax1.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=5)
    ax1.set_xticks(np.arange(len(era_lbls)))
    ax1.set_xticklabels(era_lbls, fontsize=8.0, fontweight="bold")
    ax1.set_yticks(np.arange(len(polities)))
    ax1.set_yticklabels(polities, fontsize=8.3, fontweight="bold")
    for i, r in enumerate(PANEL_SPECS):
        for j, ek in enumerate(era_keys):
            code, _, short_lbl = state_map[r[ek]]
            txt_col = "#1e293b" if code == 0 else "white"
            ax1.text(j, i, short_lbl, ha="center", va="center", color=txt_col, fontsize=7.2, fontweight="bold")
    ax1.set_title("A. Epistemic Matrix: Early European Sources (1515–1621) vs. 1615 Claim", loc="left", fontweight="bold", pad=10)

    dists = [float(r["dist_from_banda_aceh_km"]) for r in entry_rows]
    yrs = [int(r["year_aceh_panglima_operational"]) for r in entry_rows]
    lbls = [r["port_label"] for r in entry_rows]
    ax2.scatter(dists, yrs, s=75, color="#b45309", edgecolor="#1e293b", zorder=3)
    for d, y, lb in zip(dists, yrs, lbls):
        dy = -10 if lb in ("Barus", "Tiku") else 6
        ax2.annotate(f"{lb} ({y})", (d, y), xytext=(4, dy), textcoords="offset points", fontsize=8.0, fontweight="bold", color="#1e293b")
    ns = payload["north_south_operational_diffusion"]
    ax2.axhline(1615, color="#7c3aed", linestyle="--", lw=1.2, label="Surat Emas (1615)")
    ax2.set_xlabel("Distance from Banda Aceh (km)", fontweight="bold")
    ax2.set_ylabel("Year of Operational Aceh Attestation", fontweight="bold")
    ax2.set_ylim(1595, 1672)
    ax2.set_xlim(440, 1130)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_title(
        f"B. North→South Diffusion (Spearman ρ={ns['spearman_rho']:+.3f}, p={ns['exact_perm_p_onesided']:.4f})",
        loc="left", fontweight="bold", pad=10,
    )
    ax2.legend(loc="lower right", fontsize=8.2, frameon=True)

    plt.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(FIG_DIR / f"fig_aceh_westkust_1529_1616.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    payload = build_payload()

    serialized = json.dumps(payload, ensure_ascii=False)
    assert not BANNED_OVERCLAIM_RE.search(serialized), f"Banned word found in payload: {BANNED_OVERCLAIM_RE.findall(serialized)}"

    OUT_PANEL_CSV.parent.mkdir(parents=True, exist_ok=True)
    cols = [
        "polity", "place_id", "1515_Pires", "1529_Parmentier", "1602_Lancaster",
        "1612_1613_Middleton_Best", "1615_Surat_Emas_Claim", "1616_Peyton", "1621_Beaulieu",
        "concordance_1615_vs_1616", "concordance_1615_vs_1621", "locator",
    ]
    with OUT_PANEL_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(payload["panel_rows"])

    OUT_MODEL_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with ENTRY_CSV.open(encoding="utf-8") as f:
        entry_rows = list(csv.DictReader(f))
    export_figure(payload, entry_rows)
    print(f"Built 5-sources model JSON, CSV ({len(PANEL_SPECS)} rows x 7 eras), and SVG/PNG figure.")


if __name__ == "__main__":
    main()
