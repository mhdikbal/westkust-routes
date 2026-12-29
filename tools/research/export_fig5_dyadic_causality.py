#!/usr/bin/env python3
"""Export Publication Figure 5 (SVG + 300 DPI PNG) and 12-Folio NA IIIF Paleography Appendix."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cache")

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CAUSALITY_JSON = ROOT / "data/research/pagaruyung_causality_tests.json"
CHECKLIST_CSV = ROOT / "data/research/paleography_wave3_checklist.csv"
FIG_DIR = ROOT / "docs/journal_figures"
APPENDIX_MD = ROOT / "docs/appendix-paleography-12-na-iiif-folios.md"


def export_fig5() -> None:
    data = json.loads(CAUSALITY_JSON.read_text(encoding="utf-8"))
    kin = data["test4_kinship_horizontal_vs_vertical"]
    did = data["test2_spatial_did"]

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
    })
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.3), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel A: Horizontal Coastal/Foothill vs Vertical Pagaruyung Cross-Polity Kinship
    vals = kin["contingency_table_2x2"]["values"]  # [[vert_bio, vert_fic], [horiz_bio, horiz_fic]]
    v_bio, v_fic = vals[0]
    h_bio, h_fic = vals[1]
    v_tot = v_bio + v_fic
    h_tot = h_bio + h_fic

    cats = ["Horizontal\nCoastal & Foothill\n(n = 34 edges)", "Vertical\nPagaruyung <-> Outer\n(n = 8 edges)"]
    bio_pct = [100.0 * h_bio / h_tot, 100.0 * v_bio / v_tot]
    fic_pct = [100.0 * h_fic / h_tot, 100.0 * v_fic / v_tot]
    x = np.arange(len(cats))
    w = 0.52

    ax1.bar(x, bio_pct, width=w, color="#0f766e", label="Attested Biological / Marital Kinship")
    ax1.bar(x, fic_pct, width=w, bottom=bio_pct, color="#c2410c", label="Fictive / Adoptive / Political Patronage")
    ax1.set_ylim(0, 118)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9)
    ax1.set_ylabel("Share of Cross-Polity Kin Edges (%)", fontweight="bold")
    ax1.set_title("A. Horizontal Kinship vs. Vertical Highland Patronage", fontweight="bold", pad=10, loc="left")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    ax1.text(0, bio_pct[0] / 2, f"{bio_pct[0]:.1f}%\n({h_bio}/{h_tot})", ha="center", va="center", color="white", fontweight="bold")
    ax1.text(0, bio_pct[0] + fic_pct[0] / 2, f"{fic_pct[0]:.1f}% ({h_fic})", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax1.text(1, bio_pct[1] / 2, f"{bio_pct[1]:.1f}% ({v_bio})", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax1.text(1, bio_pct[1] + fic_pct[1] / 2, f"{fic_pct[1]:.1f}%\n({v_fic}/{v_tot})", ha="center", va="center", color="white", fontweight="bold")
    ax1.text(
        0.5, 108,
        f"Fisher's exact p = {kin['fisher_exact_p_value']:.6f}  |  OR = {kin['fisher_exact_odds_ratio']:.4f}",
        ha="center", va="center", fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8fafc", edgecolor="#94a3b8"),
    )
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=1, frameon=False, fontsize=8.5)

    # Panel B: Spatial Difference-in-Differences (West VOC Orbit vs East Autonomous Corridor)
    c = did["counts"]
    periods = ["Pre-Consolidation\n(1665-1704)", "Post-Consolidation\n(1705-1760)"]
    west_y = [100.0 * c["west_pre"]["share"], 100.0 * c["west_post"]["share"]]
    east_y = [100.0 * c["east_pre"]["share"], 100.0 * c["east_post"]["share"]]
    px = np.array([0, 1])

    ax2.plot(px, west_y, marker="o", linewidth=2.6, markersize=8, color="#b91c1c", label="West VOC Orbit (Padang-Salido-Painan-Pariaman)")
    ax2.plot(px, east_y, marker="s", linewidth=2.6, markersize=8, color="#1d4ed8", label="East Autonomous Corridor (Jambi-Siguntur-Siak-Kampar)")
    ax2.set_xlim(-0.28, 1.28)
    ax2.set_ylim(-8, 124)
    ax2.set_xticks(px)
    ax2.set_xticklabels(periods, fontsize=9)
    ax2.set_ylabel("VOC Institutional-Control Share (%)", fontweight="bold")
    ax2.set_title("B. Spatial DiD: Colonial Control vs. East Autonomy", fontweight="bold", pad=10, loc="left")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    ax2.annotate(f"{west_y[0]:.1f}% (n={c['west_pre']['n']})", (0, west_y[0]), xytext=(-18, 10), textcoords="offset points", fontsize=8.5, color="#b91c1c", fontweight="bold")
    ax2.annotate(f"{west_y[1]:.1f}% (n={c['west_post']['n']})", (1, west_y[1]), xytext=(-76, -16), textcoords="offset points", fontsize=8.5, color="#b91c1c", fontweight="bold")
    ax2.annotate(f"{east_y[0]:.1f}% (n={c['east_pre']['n']})", (0, east_y[0]), xytext=(10, 4), textcoords="offset points", fontsize=8.5, color="#1d4ed8", fontweight="bold")
    ax2.annotate(f"{east_y[1]:.1f}% (n={c['east_post']['n']})", (1, east_y[1]), xytext=(-42, 10), textcoords="offset points", fontsize=8.5, color="#1d4ed8", fontweight="bold")

    ci_lo, ci_hi = did["bootstrap_95_ci"]
    ax2.text(
        0.5, 112,
        f"DiD = +{100*did['did_estimate']:.1f} pp  (95% CI [{100*ci_lo:+.1f}, {100*ci_hi:+.1f}])\nPost Fisher p = {did['post_period_west_vs_east_fisher_p']:.1e}  |  Granger VOC->Pag: NULL (p=0.35)",
        ha="center", va="center", fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8fafc", edgecolor="#94a3b8"),
    )
    ax2.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=1, frameon=False, fontsize=8.5)

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.28, wspace=0.28)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        out = FIG_DIR / f"fig5_dyadic_kinship_and_causality.{ext}"
        fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Exported fig5_dyadic_kinship_and_causality.{svg,png}")


def export_paleography_appendix() -> None:
    with CHECKLIST_CSV.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    lines = [
        "# Appendix A: Paleographic Audit of Twelve Priority VOC Manuscript Folios (`NL-HaNA 1.04.02`)",
        "",
        "All twelve priority manuscript folios supporting the computational findings in the main article were visually inspected against official public Nationaal Archief IIIF high-resolution scans (`2200px`). Every folio is recorded under `SCAN_VERIFIED_PENDING_HUMAN_SIGNOFF` status awaiting final lead-historian sign-off before promotion to `HTR_DIVERIFIKASI_PENELITI`. Ten substantive paleographic corrections over raw HTR are documented below.",
        "",
        "| # | Priority | Inventory / Scan | Date | Residency | Raw HTR Key Phrase | IIIF Visual Reading & Paleographic Corrections | Status |",
        "| :-: | :-: | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for idx, r in enumerate(rows, 1):
        inv_scan = f"[`NA {r['inv']}_{r['scan']}`]({r['na_scan_url']})"
        htr = r["htr_key_phrase"].replace("|", "/")
        reading = r["researcher_reading"].replace("|", "/")
        lines.append(
            f"| {idx} | `{r['priority']}` | {inv_scan} | {r['date_label']} | `{r['residency_series']}` | `{htr}` | {reading} | `{r['status']}` |"
        )
    lines.extend([
        "",
        "## Summary of the 10 Substantive HTR Corrections",
        "1. **`NA 8555_0141` (Padang, fol. 127):** Corrected misread header `4: ar: 1732` back to **`10=en decemr 1752`** (preserving exact 12-year spacing after Jambi's 1740 witness).",
        "2. **`NA 8450_0087` (Jambi, fol. 75):** Fixed logical polarity inversion **`niet` → `met`** (*'een en tselve zegel is met dat van sijn hooght: bagindaratoe'*), plus `als` → `aen` and `maniem` → `unaniem`.",
        "3. **`NA 8485_0191` (Jambi, fol. 183):** Resolved raw HTR **`radja Stam` → `radja Itam`** via looped-capital ink comparison with *Intje* five lines above.",
        "4. **`NA 8480_0022` (Jambi, 8 Dec 1761):** Corrected `Bequnda`/`Na`/`waar` → **`Beginda`/`NB` (*Nota Bene*)/`maar`** in the ethnographic parenthetical explaining why all uplanders were lumped under *Manicabers*.",
        "5. **`NA 8466_0176` (Jambi, 21 Jan 1740):** Corrected `Bunnendese`/`beginde`/`huijlden` → **`binnen dese`/`begindo`/`ruijlden`** (bartering `31` *thail* of gold).",
        "6. **`NA 8466_0177` (Jambi, fol. 152, 2 Feb 1740):** Verified `paggerCoejong, sompoe, en boeo` and corrected `stonden` & `van hier veertig`.",
        "7. **`NA 8459_0179` (Jambi, fol. 165, 2 Mar 1733):** Corrected `Pourba nagara` & `natta mancoe nagara` alongside the 24-year Upper Batang Hari triad.",
        "8. **`NA 8505_0025` (Padang, fol. 17, Ult. Jan 1716):** Corrected `tzijmaga` → **`Stam tzjniago`** (*Bodi Caniago*), `songi krap` → **`Songi trap`**, and `Mabaroe` → **`Cottabaroe`**.",
        "9. **`NA 8444_0360` (Jambi, fol. 94):** Corrected date `10 Julij` → **`14: Julij Ao 1711`** and `Bidjoe` → **`hidjoe`** (*Radja dibalik goenong hidjoe*).",
        "10. **`NA 8064_0176` (Malaka, 25 Sep 1685):** Corrected year `185` → **`1685`**, officer `Capper Temwek` → **`Casper Temmek`**, and `ltmaal` → **`etmaal`**.",
        "",
    ])
    APPENDIX_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported {APPENDIX_MD} ({len(rows)} folios)")


if __name__ == "__main__":
    export_fig5()
    export_paleography_appendix()
