#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT_DIR"

echo "[1/4] Running Stage 1 dyadic relationship & causality engine..."
.venv/bin/python tools/research/test_pagaruyung_dyadic_causality.py

echo "[2/4] Exporting publication figures & paleography appendix..."
.venv/bin/python tools/research/export_journal_figures.py
.venv/bin/python tools/research/export_fig5_dyadic_causality.py

echo "[3/4] Running Python verification & anti-overclaim guard suite..."
.venv/bin/python -m unittest tests/test_dyadic_causality_guard.py -v

echo "[4/4] Running Rust bundler contract tests..."
(cd tools/regen_swk/rs && cargo test)

echo "ALL REPLICATION CHECKS PASSED."
