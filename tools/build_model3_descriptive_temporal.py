#!/usr/bin/env python3
"""Membangun artefak jalur penerus resmi Model 3: MODEL3_DESCRIPTIVE_TRANSITION.

Prinsip metodologis:
- Stdlib-only, deterministik, membaca data/research/linimasa_events.csv secara read-only.
- TIDAK menerapkan jitter buatan sub-tahun.
- Mengklasifikasikan presisi tanggal tiap peristiwa (EXACT_DAY, MONTH_ONLY,
  INTERVAL_OR_APPROX, YEAR_ONLY).
- Memisahkan lapisan terverifikasi/cetak dari baris berpenanda HTR_UNCHECKED sebagai
  lapisan sensitivitas terpisah.
- Menghitung proksi bias kepadatan arsip (korelasi jumlah peristiwa vs jumlah sumber
  unik per dekade) dan Fano factor deskriptif tanpa klaim sebab-akibat/pemicuan.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
LINIMASA_CSV = ROOT / "data/research/linimasa_events.csv"
OUT_EXPORT = ROOT / "data/export/model3_descriptive_temporal.json"
OUT_STATIC = ROOT / "frontend/map_app/static/map_app/data/model3_descriptive_temporal_v1.json"

PRECISIONS = ("EXACT_DAY", "MONTH_ONLY", "INTERVAL_OR_APPROX", "YEAR_ONLY")
EVENT_TYPES = ("administratif", "konflik", "diplomasi", "perjanjian", "suksesi")

_MONTH_PAT = r"(?:jan(?:uari)?|feb(?:ruari)?|mar(?:et)?|mrt|apr(?:il)?|mei|may|jun(?:i)?|jul(?:i)?|agu(?:stus)?|agt|aug(?:ust)?|sep(?:tember)?|okt(?:ober)?|oct(?:ober)?|nov(?:ember)?|des(?:ember)?|dec(?:ember)?)"
_EXACT_DAY_RE = re.compile(rf"^\d{{1,2}}\s+{_MONTH_PAT}\.?\s+\d{{4}}$", re.IGNORECASE)
_ISO_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH_ONLY_RE = re.compile(rf"^{_MONTH_PAT}\.?\s+\d{{4}}$", re.IGNORECASE)
_YEAR_ONLY_RE = re.compile(r"^(?:(?:anno|register\s+papieren)\s+)?\d{4}$", re.IGNORECASE)
_APPROX_TOK_RE = re.compile(
    r"(~|\bca\.?\b|\bcirca\b|\bpertengahan\b|\bawal\b|\bakhir\b|\bsebelum\b|\bpasca\b|\bpra\b|\btak presisi\b|\brumor\b|[–\-/]|;|&|,)",
    re.IGNORECASE,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_htr_unchecked(row: dict[str, str]) -> bool:
    hay = " ".join([
        row.get("source_document", ""),
        row.get("notes", ""),
        row.get("tags", ""),
    ])
    return "HTR_UNCHECKED" in hay


def classify_date_precision(event_date_raw: str) -> str:
    raw = (event_date_raw or "").strip()
    if not raw:
        return "YEAR_ONLY"
    head = re.sub(r"\s*\([^)]*\)", "", raw).strip()
    if _ISO_DAY_RE.match(head) or _EXACT_DAY_RE.match(head):
        return "EXACT_DAY"
    if _MONTH_ONLY_RE.match(head):
        return "MONTH_ONLY"
    if _YEAR_ONLY_RE.match(head):
        return "YEAR_ONLY"
    if _APPROX_TOK_RE.search(head) or _APPROX_TOK_RE.search(raw):
        return "INTERVAL_OR_APPROX"
    return "YEAR_ONLY"


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return round(num / (dx * dy), 4)


def _ranks(vals: list[float]) -> list[float]:
    indexed = sorted(enumerate(vals), key=lambda kv: kv[1])
    out = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[indexed[k][0]] = avg_rank
        i = j + 1
    return out


def _spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    return _pearson(_ranks(xs), _ranks(ys))


def _fano_factor(years: list[int], start: int, end: int, step: int) -> dict[str, Any]:
    bins = list(range(start, end, step))
    counts = [0] * len(bins)
    for y in years:
        if start <= y < end:
            counts[(y - start) // step] += 1
    k = len(counts)
    mean = sum(counts) / k if k else 0.0
    var = sum((c - mean) ** 2 for c in counts) / k if k else 0.0
    fano = (var / mean) if mean > 0 else 0.0
    return {
        "bin_width_years": step,
        "n_bins": k,
        "n_events_in_window": sum(counts),
        "mean_per_bin": round(mean, 4),
        "variance": round(var, 4),
        "fano_factor": round(fano, 4),
    }


def summarize_layer(rows: list[dict[str, str]], layer_id: str) -> dict[str, Any]:
    precision_counts = {p: 0 for p in PRECISIONS}
    type_counts = {t: 0 for t in EVENT_TYPES}
    dec_map: dict[int, dict[str, Any]] = {}
    years: list[int] = []

    for r in rows:
        y = int(r["year"])
        years.append(y)
        prec = classify_date_precision(r.get("event_date_raw", ""))
        precision_counts[prec] += 1
        et = (r.get("event_type") or "").strip().lower()
        type_counts[et] = type_counts.get(et, 0) + 1

        d0 = (y // 10) * 10
        bucket = dec_map.setdefault(d0, {
            "decade": f"{d0}-an",
            "start_year": d0,
            "total": 0,
            "precision": {p: 0 for p in PRECISIONS},
            "event_types": {t: 0 for t in EVENT_TYPES},
            "sources": set(),
            "forts": set(),
        })
        bucket["total"] += 1
        bucket["precision"][prec] += 1
        bucket["event_types"][et] = bucket["event_types"].get(et, 0) + 1
        src = (r.get("source_document") or "").strip()
        if src:
            bucket["sources"].add(src)
        fort = (r.get("fort_name") or "").strip()
        if fort:
            bucket["forts"].add(fort)

    by_decade = []
    for d0 in sorted(dec_map):
        b = dec_map[d0]
        by_decade.append({
            "decade": b["decade"],
            "start_year": b["start_year"],
            "total": b["total"],
            "precision": b["precision"],
            "event_types": b["event_types"],
            "unique_source_documents": len(b["sources"]),
            "unique_forts": len(b["forts"]),
            "top_sources": sorted(b["sources"])[:4],
        })

    totals_active = [float(b["total"]) for b in by_decade]
    sources_active = [float(b["unique_source_documents"]) for b in by_decade]

    return {
        "layer_id": layer_id,
        "total_events": len(rows),
        "year_min": min(years) if years else None,
        "year_max": max(years) if years else None,
        "precision_counts": precision_counts,
        "event_type_counts": type_counts,
        "unique_source_documents": len({(r.get("source_document") or "").strip() for r in rows if (r.get("source_document") or "").strip()}),
        "by_decade": by_decade,
        "dispersion_and_archival_density": {
            "fano_5y_1600_1784": _fano_factor(years, 1600, 1785, 5),
            "fano_10y_1600_1789": _fano_factor(years, 1600, 1790, 10),
            "archival_density_proxy_active_decades": {
                "n_active_decades": len(by_decade),
                "pearson_r_events_vs_unique_sources": _pearson(totals_active, sources_active),
                "spearman_rho_events_vs_unique_sources": _spearman(totals_active, sources_active),
            },
        },
    }


def build_payload() -> dict[str, Any]:
    with LINIMASA_CSV.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    verified_rows = [r for r in rows if not is_htr_unchecked(r)]
    htr_rows = [r for r in rows if is_htr_unchecked(r)]

    return {
        "schema_version": "model3_descriptive_temporal_v1",
        "source_file": "data/research/linimasa_events.csv",
        "input_sha256": sha256_file(LINIMASA_CSV),
        "governance": {
            "model_id": "MODEL3_DESCRIPTIVE_TRANSITION",
            "status": "ACTIVE_RECOMMENDED_PATH",
            "hawkes_legacy_status": "ARCHIVED_EXPLORATORY_DEPRECATED",
            "hawkes_authorized_rows": 0,
            "source_grounded_causal_edges": 0,
            "jitter_applied": False,
        },
        "counts_overview": {
            "total_rows": len(rows),
            "verified_or_printed_rows": len(verified_rows),
            "htr_unchecked_rows": len(htr_rows),
        },
        "layers": {
            "verified_only": summarize_layer(verified_rows, "verified_only"),
            "all_including_htr_unchecked": summarize_layer(rows, "all_including_htr_unchecked"),
        },
        "caution": (
            "Visualisasi deskriptif ini mempertahankan presisi tanggal arsip tanpa jitter sub-tahun dan "
            "memisahkan baris HTR_UNCHECKED ke lapisan sensitivitas tersendiri. Fano factor dan korelasi "
            "kepadatan sumber bersifat deskriptif serta tidak menyiratkan pemicuan atau hubungan sebab-akibat."
        ),
    }


def main() -> int:
    payload = build_payload()
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    for out_path in (OUT_EXPORT, OUT_STATIC):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(encoded, encoding="utf-8")
        print(f"wrote {out_path.relative_to(ROOT)} ({payload['counts_overview']['total_rows']} events)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
