#!/usr/bin/env python3
"""Generate publication-grade English High-Level Design (HLD) architecture diagram aligned with Historical Method."""
from __future__ import annotations

import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cache")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "docs/journal_figures"
SUB_FIG_DIR = ROOT / "docs/journal_submission/journal_figures"

MERMAID_SRC = """flowchart LR
  subgraph M1["Stage 1: Heuristics — Multi-Stream Historical Corpora (1515–1811)"]
    C1["VOC OBP HTR (NL-HaNA 1.04.02)\\n1,055,539 pages (2,012 ZIPs, 1681–1780)"]
    C2["Oost-Indische Testamenten\\n53,370 pages (51 ZIPs)"]
    C3["Printed VOC & GLOBALISE v2\\nDR · GM · CD · Plakaatboek · 1.03M lines"]
    C4["Pre-VOC Europe & Parallel Witnesses\\n1515–1621 · EIC · EAP/KITLV · Tambo"]
  end

  subgraph M2["Stage 2: Source Criticism & Modeling — Python + Rust Engine"]
    P1["Python ETL, NLP & Record Linkage\\nrapidfuzz (>=78) · PAGE-XML (74 p., 835 bigrams)\\nBayesian Spatial + Fellegi-Sunter (107 Cannot-Link)"]
    P2["7 Computational DH Models (m1–m6, m8)\\nA(e) · Capture-Recapture · P(0|k)\\nTripartite Network · Enclosure · Dyadic Causality"]
    R1["Rust Static Bundlers\\nregen_bundler · ranji_3d_compiler\\nDeterministic JSON / GeoJSON / Shards"]
  end

  subgraph M3["Stage 3: Epistemic Provenance & Quality Gates"]
    G1["4-Tier Provenance Contract\\nPrinted Primary (KORPUS_CETAK)\\nHTR / IIIF-Inspected · EIC Parallel\\nIndigenous Tradition (Tambo)"]
    G2["Automated & Human Verification Gates\\n88/88 Python+Rust Tests · 0 CONFIRMED Leaks\\n12 NA IIIF Folios · Crossref/OpenAlex DOI Audit"]
  end

  subgraph M4["Stage 4: Historiography — Production Atlas & Journal Outputs"]
    W1["Interactive Atlas (silida.org/atlas/riset/)\\nRanji 3D (MapLibre) · Graf v2.1.1\\nPanglima->Regen (/regen/) · Enclosure Salido"]
    J1["Journal Submission Package (v5 EN/ID)\\nDOCX · BibTeX · 7 Figures (300 DPI)\\nJSON/CSV Replication Pack"]
  end

  C1 --> P1
  C2 --> P1
  C3 --> P1
  C4 --> P1
  P1 --> P2
  P2 --> R1
  P2 --> G1
  R1 --> G2
  G1 --> G2
  G2 --> W1
  G2 --> J1
"""


def build_drawio_xml() -> str:
    mxfile = ET.Element("mxfile", host="app.diagrams.net", agent="WestkustRoutes-HLD-EN")
    diagram = ET.SubElement(mxfile, "diagram", id="hld-voc-swk-en", name="HLD Architecture (EN)")
    model = ET.SubElement(
        diagram,
        "mxGraphModel",
        dx="1600",
        dy="940",
        grid="1",
        gridSize="10",
        guides="1",
        tooltips="1",
        connect="1",
        arrows="1",
        fold="1",
        page="1",
        pageScale="1",
        pageWidth="1680",
        pageHeight="940",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    # Top Historical Method ribbon
    ribbon = [
        ("H1", "1. HEURISTICS\nMulti-Stream Source Discovery", 40, 20, 350, 56, "#f1f5f9", "#475569"),
        ("H2", "2. SOURCE CRITICISM\nExternal (IIIF/PAGE-XML) & Internal (Bias/Linkage)", 430, 20, 360, 56, "#dbeafe", "#1d4ed8"),
        ("H3", "3. INTERPRETATION\nEpistemic Stratification & Verification Gates", 830, 20, 350, 56, "#fef9c3", "#a16207"),
        ("H4", "4. HISTORIOGRAPHY\nReproducible Web Atlas & Journal Outputs", 1220, 20, 360, 56, "#dcfce7", "#15803d"),
    ]
    for hid, val, x, y, w, h, fill, stroke in ribbon:
        c = ET.SubElement(
            root,
            "mxCell",
            id=hid,
            value=val,
            style=f"rounded=1;whiteSpace=wrap;html=1;fontStyle=1;fontSize=11;fillColor={fill};strokeColor={stroke};strokeWidth=1.5;",
            vertex="1",
            parent="1",
        )
        ET.SubElement(c, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})

    layers = [
        ("L1", "1. Multi-Stream Historical Corpora (1515–1811)", 40, 100, 350, 780, "#f8fafc", "#64748b"),
        ("L2", "2. Deterministic Processing Engine (Python + Rust)", 430, 100, 360, 780, "#eff6ff", "#2563eb"),
        ("L3", "3. Epistemic Provenance & Quality Gates", 830, 100, 350, 780, "#fefce8", "#ca8a04"),
        ("L4", "4. Interactive Atlas & Journal Outputs", 1220, 100, 360, 780, "#f0fdf4", "#16a34a"),
    ]
    for lid, title, x, y, w, h, fill, stroke in layers:
        c = ET.SubElement(
            root,
            "mxCell",
            id=lid,
            value=title,
            style=f"rounded=1;whiteSpace=wrap;html=1;verticalAlign=top;fontStyle=1;fontSize=13;fillColor={fill};strokeColor={stroke};strokeWidth=2;spacingTop=8;",
            vertex="1",
            parent="1",
        )
        ET.SubElement(c, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})

    nodes = [
        ("C1", "VOC OBP HTR (NL-HaNA 1.04.02)\n1,055,539 pages (2,012 ZIPs, 1681–1780)", "L1", 20, 70, 310, 115, "#ffffff", "#475569"),
        ("C2", "Oost-Indische Testamenten\n53,370 pages (51 ZIPs, 576 Sumatra hits)", "L1", 20, 215, 310, 105, "#ffffff", "#475569"),
        ("C3", "Printed VOC & GLOBALISE v2\nDR · GM · CD · Plakaatboek · 1.03M lines", "L1", 20, 350, 310, 120, "#ffffff", "#475569"),
        ("C4", "Pre-VOC Europe & Parallel Witnesses\n1515–1621 (6 corpora) · EIC · EAP/KITLV · Tambo", "L1", 20, 500, 310, 120, "#ffffff", "#475569"),
        ("P1", "Python ETL, NLP & Record Linkage\nrapidfuzz (>=78) · PAGE-XML (74 p., 835 bigrams)\nBayesian Spatial + Fellegi-Sunter (107 Cannot-Link)", "L2", 20, 85, 320, 155, "#ffffff", "#1d4ed8"),
        ("P2", "7 Computational DH Models (m1–m6, m8)\nA(e) · Capture-Recapture · P(0|k)\nTripartite Network · Enclosure · Dyadic Causality", "L2", 20, 275, 320, 165, "#ffffff", "#1d4ed8"),
        ("R1", "Rust Static Bundlers\nregen_bundler · ranji_3d_compiler\nDeterministic JSON / GeoJSON / Shards", "L2", 20, 480, 320, 140, "#fff7ed", "#c2410c"),
        ("G1", "4-Tier Epistemic Provenance Contract\n• Printed Primary (KORPUS_CETAK)\n• HTR / IIIF-Inspected\n• EIC Parallel Witness\n• Indigenous Tradition (Tambo)", "L3", 20, 105, 310, 195, "#ffffff", "#a16207"),
        ("G2", "Automated & Human Verification Gates\n• 88/88 Python+Rust Tests · 0 CONFIRMED Leaks\n• 12 NA IIIF Folios (2200px, 10 ink fixes)\n• Crossref & OpenAlex DOI Retraction Audit", "L3", 20, 345, 310, 200, "#ffffff", "#a16207"),
        ("W1", "Production Atlas (silida.org/atlas/riset/)\nRanji 3D (MapLibre) · Graf v2.1.1\nPanglima -> Regen (/regen/) · Enclosure Salido", "L4", 20, 115, 320, 185, "#ffffff", "#15803d"),
        ("J1", "Journal Submission Package (v5 EN/ID)\nDOCX · BibTeX · 7 Figures (300 DPI)\nJSON/CSV Replication Pack", "L4", 20, 355, 320, 185, "#ffffff", "#15803d"),
    ]
    for nid, val, parent, x, y, w, h, fill, stroke in nodes:
        c = ET.SubElement(
            root,
            "mxCell",
            id=nid,
            value=val,
            style=f"rounded=1;whiteSpace=wrap;html=1;fontSize=11;fillColor={fill};strokeColor={stroke};strokeWidth=1.5;",
            vertex="1",
            parent=parent,
        )
        ET.SubElement(c, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})

    edges = [
        ("E1", "C1", "P1"), ("E2", "C2", "P1"), ("E3", "C3", "P1"), ("E4", "C4", "P1"),
        ("E5", "P1", "P2"), ("E6", "P2", "R1"), ("E7", "P2", "G1"), ("E8", "R1", "G2"),
        ("E9", "G1", "G2"), ("E10", "G2", "W1"), ("E11", "G2", "J1"),
    ]
    for eid, src, tgt in edges:
        c = ET.SubElement(
            root,
            "mxCell",
            id=eid,
            style="edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;strokeWidth=1.8;strokeColor=#334155;",
            edge="1",
            parent="1",
            source=src,
            target=tgt,
        )
        ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})

    ET.indent(mxfile, space="  ")
    return ET.tostring(mxfile, encoding="unicode")


def export_diagram_images() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(16.5, 8.8), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(50, 97.2, "High-Level System Architecture: Historical Method & Deterministic Provenance Pipeline", ha="center", va="center", fontsize=13, fontweight="bold", color="#0f172a")

    # Top Historical Method Ribbon
    ribbon = [
        (2.0, 22.5, "#f1f5f9", "#475569", "1. HEURISTICS\nMulti-Stream Source Discovery"),
        (27.0, 23.0, "#dbeafe", "#1d4ed8", "2. SOURCE CRITICISM\nExternal (IIIF/PAGE-XML) & Internal"),
        (52.5, 22.0, "#fef9c3", "#a16207", "3. INTERPRETATION\nProvenance Tiers & Verification Gates"),
        (77.0, 21.0, "#dcfce7", "#15803d", "4. HISTORIOGRAPHY\nWeb Atlas & Reproducible Outputs"),
    ]
    for x, w, fc, ec, lbl in ribbon:
        ax.add_patch(FancyBboxPatch((x, 86.2), w, 7.2, boxstyle="round,pad=0.35,rounding_size=1.2", fc=fc, ec=ec, lw=1.4))
        ax.text(x + w / 2, 89.8, lbl, ha="center", va="center", fontsize=8.4, fontweight="bold", color="#0f172a", linespacing=1.25)

    for rx in (24.8, 50.3, 74.8):
        ax.add_patch(FancyArrowPatch((rx, 89.8), (rx + 1.9, 89.8), arrowstyle="-|>,head_length=5,head_width=3", lw=1.5, color="#334155"))

    # 4 Main Architectural Columns
    cols = [
        (2.0, 22.5, "#f8fafc", "#64748b", "Multi-Stream Corpora\n(1515–1811)"),
        (27.0, 23.0, "#eff6ff", "#2563eb", "Processing Engine\n(Python + Rust)"),
        (52.5, 22.0, "#fefce8", "#ca8a04", "Provenance & Quality Gates\n(Epistemic + Automated)"),
        (77.0, 21.0, "#f0fdf4", "#16a34a", "Production Apps & Journal\n(silida.org + v5)"),
    ]
    for x, w, fc, ec, title in cols:
        ax.add_patch(FancyBboxPatch((x, 4), w, 79.5, boxstyle="round,pad=0.5,rounding_size=1.6", fc=fc, ec=ec, lw=1.8))
        ax.text(x + w / 2, 81.2, title, ha="center", va="top", fontsize=10.2, fontweight="bold", color="#0f172a", linespacing=1.25)

    boxes = {
        "C1": (3.4, 60.5, 19.7, 12.5, "#ffffff", "#475569", "VOC OBP HTR (1.04.02)\n1,055,539 pages\n(2,012 ZIPs, 1681–1780)"),
        "C2": (3.4, 44.5, 19.7, 11.5, "#ffffff", "#475569", "Oost-Indische Testamenten\n53,370 pages (51 ZIPs)"),
        "C3": (3.4, 26.5, 19.7, 13.5, "#ffffff", "#475569", "Printed & GLOBALISE v2\nDR · GM · CD · Plakaatboek\n+ 1.03M GLOBALISE lines"),
        "C4": (3.4, 7.5, 19.7, 14.5, "#ffffff", "#475569", "Pre-VOC & Parallel\n1515–1621 (6 corpora) · EIC\nEAP/KITLV · Tambo Tradition"),
        "P1": (28.5, 53.5, 20.0, 18.5, "#ffffff", "#1d4ed8", "Python ETL & Record Linkage\nrapidfuzz (>=78) · PAGE-XML\nBayesian Spatial Cleaning\nFellegi-Sunter (107 Cannot-Link)"),
        "P2": (28.5, 30.0, 20.0, 18.5, "#ffffff", "#1d4ed8", "7 Computational DH Models\nA(e) · Capture-Recapture\nP(0|k) · Tripartite Network\nEnclosure · Dyadic Causality"),
        "R1": (28.5, 7.5, 20.0, 17.0, "#fff7ed", "#c2410c", "Rust Static Bundlers\nregen_bundler · ranji_3d_compiler\nDeterministic JSON / GeoJSON"),
        "G1": (54.0, 44.5, 19.0, 26.0, "#ffffff", "#a16207", "4-Tier Provenance Contract\n• Printed Primary (KORPUS_CETAK)\n• HTR / IIIF-Inspected\n• EIC Parallel Witness\n• Indigenous Tradition (Tambo)"),
        "G2": (54.0, 11.5, 19.0, 27.0, "#ffffff", "#a16207", "Verification & Audit Gates\n• 88/88 Python+Rust Tests\n• 0 'CONFIRMED' Leaks\n• 12 NA IIIF Folios (10 fixes)\n• Crossref/OpenAlex DOI Audit"),
        "W1": (78.5, 44.5, 18.0, 26.0, "#ffffff", "#15803d", "silida.org/atlas/riset/\n• Ranji 3D (MapLibre)\n• Graf v2.1.1 & DH Lab\n• /regen/ (1631–1799)\n• Enclosure Salido"),
        "J1": (78.5, 11.5, 18.0, 26.0, "#ffffff", "#15803d", "Journal Package (v5)\n• EN & ID Manuscripts\n• DOCX + BibTeX\n• 7 Figures (300 DPI)\n• JSON/CSV Replication"),
    }
    for k, (x, y, w, h, fc, ec, lbl) in boxes.items():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.38,rounding_size=1.1", fc=fc, ec=ec, lw=1.35))
        ax.text(x + w / 2, y + h / 2, lbl, ha="center", va="center", fontsize=8.0, color="#0f172a", linespacing=1.32)

    def arrow(x1, y1, x2, y2, col="#475569"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_length=5,head_width=3", lw=1.35, color=col, mutation_scale=1.1))

    for cid in ("C1", "C2", "C3", "C4"):
        bx, by, bw, bh, *_ = boxes[cid]
        arrow(bx + bw, by + bh / 2, 28.5, 62.5)
    arrow(38.5, 53.5, 38.5, 48.5, "#1d4ed8")
    arrow(38.5, 30.0, 38.5, 24.5, "#c2410c")
    arrow(48.5, 39.2, 54.0, 57.5, "#1d4ed8")
    arrow(48.5, 16.0, 54.0, 25.0, "#c2410c")
    arrow(63.5, 44.5, 63.5, 38.5, "#a16207")
    arrow(73.0, 30.0, 78.5, 57.5, "#15803d")
    arrow(73.0, 22.0, 78.5, 24.5, "#15803d")

    plt.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    SUB_FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "fig_hld_architecture.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig_hld_architecture.svg", bbox_inches="tight")
    plt.close(fig)
    shutil.copy2(FIG_DIR / "fig_hld_architecture.png", SUB_FIG_DIR / "fig_hld_architecture.png")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    (FIG_DIR / "fig_hld_architecture.mmd").write_text(MERMAID_SRC, encoding="utf-8")
    drawio_xml = build_drawio_xml()
    ET.fromstring(drawio_xml)
    (FIG_DIR / "fig_hld_architecture.drawio").write_text(drawio_xml, encoding="utf-8")
    export_diagram_images()
    print("Regenerated English HLD architecture assets: .mmd, .drawio, .svg, .png")


if __name__ == "__main__":
    main()
