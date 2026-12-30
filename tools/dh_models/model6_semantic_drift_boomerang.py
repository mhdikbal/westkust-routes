#!/usr/bin/env python3
"""Model 6 DH: Pergeseran Semantik & Text Reuse (Legal Boomerang 1663-1713)."""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from common import (  # noqa: E402
    OUT_WEB_DIR,
    PALETTE,
    ROOT,
    configure_matplotlib,
    ensure_dirs,
    save_fig_both,
    write_plotly_web,
)

PHRASES = [
    ("Stadhouder / Wali", re.compile(r"\bstadhouder\b|\bstedehouder\b", re.I)),
    ("Keyser / Kaisar Minangkabau", re.compile(r"\bke[ijy]{1,2}ser\b|\bkaisar\b", re.I)),
    ("Pagaruyung / Pagger Oedjong", re.compile(r"\bpag[ae]r\s*o[eu]dj[aou]ng\w*|\bpagg?[ae]r\s*r?(?:oe[ijy]+|u[ijy]+|oy)[oau]ngh?\b|\bpagaruyung\w*", re.I)),
    ("Manicabo / Manicabers (Kategori Pedalaman)", re.compile(r"\bmanicab[eo]r?s?\b|\bminangkabau\w*", re.I)),
    ("Panglima Radja / Tsjaja Radja", re.compile(r"panglima\s*radja|ts?jaja\s*radja|panglijma", re.I)),
    ("Radja Parampoan", re.compile(r"radja\s*p[ae]rampo[ae]n|radia\s*parampoan", re.I)),
    ("Valsche Brieven / Surat Palsu", re.compile(r"valsche\s*(bevel)?brieven|surat\s*palsu|valsche\s*bedrijven", re.I)),
    ("Een Gelijck Gesag (Kesetaraan)", re.compile(r"een\s*gelijck\s*gesag|gelijk\s*gezag", re.I)),
    ("Baros – Silebar (Payung Tunggal)", re.compile(r"baros.*silebar|silebar.*baros|sablat\s*cathaen", re.I)),
    ("Morshandel / Particuliere Handel", re.compile(r"\bmorshandel\b|particuliere\s*handel|sluykhandel|sluikhandel", re.I)),
    ("Knoeierij / Bedrog / Smokkel", re.compile(r"\bknoe[ij]*erij\b|\bbedrog\b|\bsmokkel\w*", re.I)),
    ("Knevelarij / Extorsie / Afpersing", re.compile(r"\bknevelarij\w*|\bextorsi\w*|\bafpersing\w*", re.I)),
    ("Private Trade / Debt-Slavery / Fraud", re.compile(r"private\s*trade|debt-?slaver\w*|\bdefraud\w*|\bfraud\w*", re.I)),
]


def _dr_start_year(path: Path) -> int:
    if path.name == "DR166.md":
        return 1661
    m = re.search(r"(16\d{2})", path.name)
    return int(m.group(1)) if m else 9999


def _collect_corpora() -> list[tuple[str, list[Path]]]:
    dr_all = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/DR/*.md")) + glob.glob(str(ROOT / "docs/DR*.md")))
    dr_early = [p for p in dr_all if _dr_start_year(p) <= 1663]
    dr_mid = [p for p in dr_all if _dr_start_year(p) >= 1664]
    cd_all = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/CD/*.md")))
    gm_all = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/GM/*.md")))
    pb_all = sorted(Path(p) for p in glob.glob(str(ROOT / "docs/Plakaatboek/*.md")))
    return [
        ("1. DR Pra-Painan (1624–1663)", dr_early + [ROOT / "docs/HetPainanschContract.md"]),
        ("2. DR Konsolidasi (1664–1681)", dr_mid),
        ("3. Corpus Diplomaticum (CD I–VI)", cd_all),
        ("4. Generale Missiven (GM I–XIII)", gm_all),
        ("5. Plakaatboek (Hukum Kolonial)", pb_all),
        ("6. Korpus EIC (Bencoolen & BL IOR)", [ROOT / "docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md", ROOT / "docs/BL_IOR_G_35_198.txt"]),
    ]


def run() -> dict:
    ensure_dirs()
    configure_matplotlib()
    corpora = _collect_corpora()

    # Pra-baca teks & hitung token kata per blok korpus untuk normalisasi per 100.000 kata
    corp_texts: list[tuple[str, list[tuple[str, str]], int]] = []
    for c_lbl, paths in corpora:
        docs_list = []
        tot_words = 0
        for fp in paths:
            if not fp.is_file():
                continue
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            tot_words += len(txt.split())
            docs_list.append((fp.name, txt))
        corp_texts.append((c_lbl, docs_list, max(1, tot_words)))

    corp_names = [c[0] for c in corp_texts]
    phrase_names = [p[0] for p in PHRASES]
    z_mat = []
    text_mat = []
    hover_mat = []
    total_hits = 0

    for p_lbl, pat in PHRASES:
        z_row, t_row, h_row = [], [], []
        for c_lbl, docs_list, tot_words in corp_texts:
            cnt = 0
            sample_line = ""
            for fn, txt in docs_list:
                matches = list(pat.finditer(txt))
                cnt += len(matches)
                if matches and not sample_line:
                    m0 = matches[0]
                    s_idx = max(0, m0.start() - 35)
                    e_idx = min(len(txt), m0.end() + 55)
                    snippet = " ".join(txt[s_idx:e_idx].split())
                    sample_line = f"{fn}: \"...{snippet}...\""
            total_hits += cnt
            rate_100k = (cnt * 100000.0) / tot_words
            val = float(np.log1p(rate_100k))
            z_row.append(val)
            t_row.append(f"{rate_100k:.1f} ({cnt})" if cnt > 0 else "0")
            h_row.append(
                f"<b>{p_lbl}</b><br>Korpus: <b>{c_lbl}</b> ({tot_words:,} kata)<br>"
                f"Laju ternormalisasi: <b>{rate_100k:.2f} / 100rb kata</b> (hit mentah: <b>{cnt}</b>)<br>"
                f"<i>{sample_line or 'Tidak ditemukan pada korpus ini'}</i>"
            )
        z_mat.append(z_row)
        text_mat.append(t_row)
        hover_mat.append(h_row)

    # Plotly Interaktif Heatmap
    fig = go.Figure(data=go.Heatmap(
        z=z_mat,
        x=corp_names,
        y=phrase_names,
        text=text_mat,
        texttemplate="%{text}",
        textfont=dict(size=11.5),
        colorscale=[
            [0.0, "#f3ede0"],
            [0.25, "#e6c79c"],
            [0.55, "#c88a2e"],
            [0.8, "#9f5222"],
            [1.0, "#17232c"],
        ],
        showscale=False,
        xgap=4, ygap=4,
        customdata=hover_mat,
        hovertemplate="%{customdata}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(
            text="<b>Model 6 DH: Pelacak Pergeseran Semantik &amp; Leksikon Korupsi Kolonial (1653–1785)</b><br>"
                 "<span style='font-size:11.5px;color:#5a6670'>Sel = laju per 100.000 kata (hit mentah) guna mengoreksi bias tebal berkas · Arahkan kursor untuk cuplikan asli</span>",
            x=0.02, y=0.98, yanchor="top", font=dict(size=14, color=PALETTE["ink"], family="Georgia, serif"),
        ),
        paper_bgcolor=PALETTE["paper"],
        plot_bgcolor=PALETTE["paper"],
        xaxis=dict(side="top", tickangle=-16, tickfont=dict(size=10)),
        yaxis=dict(automargin=True, autorange="reversed", tickfont=dict(size=10.5)),
        margin=dict(l=20, r=20, t=160, b=40),
        height=610,
    )
    write_plotly_web(fig, "m6_semantic_drift_interactive.html")

    # Matplotlib cetak 300 DPI
    fig_m, ax = plt.subplots(figsize=(11.4, 6.2))
    arr = np.array(z_mat)
    im = ax.imshow(arr, cmap="YlOrBr", aspect="auto")
    ax.set_xticks(np.arange(len(corp_names)))
    ax.set_xticklabels([c.split(" ", 1)[1] for c in corp_names], rotation=18, ha="right", fontsize=8.3, fontweight="bold")
    ax.set_yticks(np.arange(len(phrase_names)))
    ax.set_yticklabels(phrase_names, fontsize=8.5, fontweight="bold")
    for i in range(len(phrase_names)):
        for j in range(len(corp_names)):
            c_txt = "#ffffff" if arr[i, j] > arr.max() * 0.55 else PALETTE["ink"]
            ax.text(j, i, text_mat[i][j], ha="center", va="center", color=c_txt, fontsize=7.6, fontweight="bold")
    ax.set_title("Model 6 DH: Migrasi Istilah Hukum & Leksikon Korupsi Kolonial (per 100rb Kata)", loc="left", fontweight="bold")
    fig_m.colorbar(im, ax=ax, fraction=0.025, pad=0.02, label="log(1 + laju per 100.000 kata)")
    fig_m.tight_layout()
    save_fig_both(fig_m, "m6_semantic_drift")

    summary = {
        "id": "m6",
        "title": "Model 6 · Pergeseran Semantik & Legal Boomerang",
        "interactive_html": "./assets/dh_models/m6_semantic_drift_interactive.html",
        "svg_path": "./assets/dh_models/m6_semantic_drift.svg",
        "kpis": [
            {"label": "Frasa Kunci Dilacak", "value": f"{len(PHRASES)} frasa"},
            {"label": "Korpus Diakronik", "value": f"{len(corpora)} blok era"},
            {"label": "Total Kemunculan Terdeteksi", "value": f"{total_hits} kali"},
            {"label": "Tahap Legal Boomerang", "value": "1663 → 1667 → 1687 → 1713"},
        ],
        "dyad_spotlight": {
            "title": "Kronologi 4 Tahap Legal Boomerang (1663 → 1667 → 1687 → 1713)",
            "points": [
                "1. Traktat Painan 1663 (CD II hlm. 251, L11785–11950): pada masa Jan van Groenewegen, gelar Stadhouder Baros–Silebar belum ada; perjanjian masih berupa koalisi pelabuhan-pelabuhan pesisir anti-Aceh.",
                "2. Perakitan 1667 & Proyeksi Retroaktif 1687 (GM III L34021–34022; CD II CCCXVI L16840–16913; CD III CDXCVII): payung hukum tunggal Stadhouder (Bintara radja / Panglima Tsjaja Radja atas nama Coning der Westerstranden) baru dirakit pada 1667 era Jacob Pits, lalu pada 1687 diproyeksikan mundur oleh VOC seolah-olah sudah ada sejak Groenewegen 1663.",
                "3. Pembajakan Balik Pasca-1674 (1680 & 1686): penghulu Padang mengaudit materai surat Suruaso dan menolak valsche bevelbrieven lewat Nader Verbond (1680, DR1680 L41434–41830), lalu kubu Batang Kapas–Limo Kaum memindahkan gelar Panglijma Tsjaia Radja Baros–Silebar ke pihak Inggris/EIC (1686, NA 8491_0323; BL IOR G/35/198).",
                "4. Pembajakan Balik Lanjutan (1702 & 1713): Tuan Kadi Padang Ganting membongkar surat palsu Pauh dan merumuskan kesetaraan kuasa darat–pesisir 'een gelijck gesag' (1702, NA 8368_0420–0450), sedangkan Batipuh dan Pagaruyung mengutip balik ingatan perjanjian Groenewegen untuk membatasi tindakan sepihak VOC (1713, NA 8504_0146, 0166–0167).",
                "5. Leksikon Korupsi Kolonial VOC × EIC (Normalisasi 100rb Kata): memetakan penyebaran istilah morshandel/particuliere handel/knoeierij/knevelarij di sisi VOC & Plakaatboek sejajar dengan private trade/debt-slavery/fraud di korpus EIC Fort Marlborough.",
            ],
        },
        "caution": "Catatan riset sekunder dikecualikan sehingga keenam kolom hanya mengukur korpus primer/dokumenter yang dinormalisasi per 100.000 token kata; setiap kecocokan frasa wajib dibaca konteks kalimatnya.",
    }
    (OUT_WEB_DIR / "m6_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
