# Zenodo Replication Package: Computational Evidence in VOC Records of West Sumatra

This replication package accompanies the manuscript:
> **From Colonial Recordkeeping to Computational Evidence: Provenance, Parallel Witnesses, and Archival Silences in the VOC Records of West Sumatra**

## Contents
- `../manuscript_computational_evidence_voc_swk.docx` — Submission-ready Word manuscript (with embedded 300-DPI Figures 1–5 and Appendix A: 12-Folio NA IIIF Paleography Audit).
- `../manuscript_computational_evidence_voc_swk.tex` — Standalone LaTeX manuscript ready for Overleaf / journal typesetting.
- `../references.bib` — Complete BibTeX bibliography.
- `../journal_figures/fig1–fig5.{svg,png}` — Publication-grade vector (SVG) and 300-DPI raster (PNG) figures.
- `reproduce_all.sh` — Deterministic script re-running core computational models, dyadic causality tests, figure generation, and the 94-test automated verification suite.
- `CITATION.cff` — Standard Zenodo/GitHub citation metadata.
- `SHA256SUMS.txt` — Cryptographic integrity manifest covering all packaged outputs, core datasets, and scripts.

## Requirements
- Python `3.11+` with `numpy`, `scipy`, `networkx`, `matplotlib`, `rapidfuzz` (`.venv` in repository root).
- Rust toolchain (`cargo test`) for `/regen/` static bundler verification.
- `pandoc` (`3.x`) to rebuild `.docx` and `.tex` outputs from Markdown sources.

## Quick Reproduction
From the repository root:
```bash
bash docs/journal_submission/zenodo_replication_pack/reproduce_all.sh
```
All `90` Python tests (including `test_dyadic_causality_guard.py`, `test_adat_tree_contract.py`, and `Model 5 Crosswalk`) and `4` Rust tests (`94/94` total) should pass with `0` `"CONFIRMED"` identity leaks and `18/18` verbatim dyadic anchors verified.
