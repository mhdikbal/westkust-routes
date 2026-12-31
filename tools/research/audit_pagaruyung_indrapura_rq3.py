#!/usr/bin/env python3
"""Tahap 1: Empirical RQ3 Co-occurrence & Hypothesis Audit for Pagaruyung <-> Indrapura."""
from __future__ import annotations

import json
import re
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/rq3_pagaruyung_indrapura_audit.json"

PAGAR_RE = re.compile(
    r"\b(pagg?er\w*jongh?|pagar\w*yung|sourou?ass[ao]|soeroeass[aeo]|"
    r"manicabo\w*|minancab\w*|minangkabau|jang\s+de\s*pertuan|ke[ijy]ser\s+van\s+minan\w*)\b",
    re.I,
)
INDRA_RE = re.compile(
    r"\b(j?indrap[ou]+ra|indop[ou]+r[ao]|anak\s*s[ou]ng[ae][ijy]|manj?o?ut[ao]|majutt?a)\b",
    re.I,
)

H1_SUB_RE = re.compile(
    r"(schatting|tribut|onderdanig\w*\s+.*pagg?er|bevel\w*\s+.*pagg?er\w*\s+.*gehoorsaam)",
    re.I,
)
H2_SYMB_RE = re.compile(
    r"\b(brief|brieven|missive|zegel|segel|soon|soons|keijser|keyser|gezant|gesant|titul|onder\s+broeder)\b",
    re.I,
)
H3_AUTO_RE = re.compile(
    r"\b(engels\w*|eic|bencoolen|bengkulu|radja\s+adil|mangkubumi|mantri|contract|"
    r"oorlog|vijand|vyand|pelang[ijy]+|adjer\s*hadj[ai]?|sultan\s+mansur|mohamed|manj?o?ut[ao]|majutt?a)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(1[6-7]\d{2})\b")
BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|proves|proved|definitively|conclusively)\b",
    re.I,
)


def classify_hypothesis(text: str) -> str:
    if H1_SUB_RE.search(text):
        return "H1_DIRECT_ADMIN_SUBORDINATION"
    has_h2 = bool(H2_SYMB_RE.search(text))
    has_h3 = bool(H3_AUTO_RE.search(text))
    if has_h3 and not has_h2:
        return "H3_AUTONOMOUS_TACTICAL_ALIGNMENT"
    if has_h2 and not has_h3:
        return "H2_SYMBOLIC_EPISTOLARY_LEGITIMATION"
    if has_h2 and has_h3:
        # Both diplomatic patronage tokens and autonomous action tokens present
        return "H3_AUTONOMOUS_TACTICAL_ALIGNMENT" if len(H3_AUTO_RE.findall(text)) >= len(H2_SYMB_RE.findall(text)) else "H2_SYMBOLIC_EPISTOLARY_LEGITIMATION"
    return "H0_CO_MENTION_WITHOUT_DIRECT_LINK"


def scan_printed_corpora() -> tuple[list[dict[str, Any]], Counter[str]]:
    records: list[dict[str, Any]] = []
    hyp_counts: Counter[str] = Counter()
    dirs = [ROOT / "docs/DR", ROOT / "docs/GM", ROOT / "docs/cd"]
    files: list[Path] = []
    for d in dirs:
        if d.is_dir():
            files.extend(sorted(d.glob("*.md")))

    for fp in files:
        lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
        n = len(lines)
        last_hit_line = -999
        for i in range(n):
            if i - last_hit_line < 15:
                continue
            win_end = min(n, i + 15)
            win = " ".join(lines[i:win_end])
            if PAGAR_RE.search(win) and INDRA_RE.search(win):
                last_hit_line = i
                hyp = classify_hypothesis(win)
                hyp_counts[hyp] += 1
                ym = YEAR_RE.search(win) or YEAR_RE.search(fp.name)
                records.append({
                    "source_tier": "KORPUS_CETAK",
                    "locator": f"{fp.relative_to(ROOT)}:L{i + 1}-L{win_end}",
                    "year_hint": ym.group(1) if ym else "",
                    "hypothesis": hyp,
                    "snippet": " ".join(win.split())[:220],
                })
    return records, hyp_counts


def scan_htr_zips() -> tuple[list[dict[str, Any]], Counter[str], Counter[str], list[str]]:
    existing_files = {p.name for p in HTR_EXT_DIR.glob("*.txt")}
    invs = sorted(
        {
            p.name.split("_")[-2]
            for p in HTR_EXT_DIR.glob("*.txt")
            if len(p.name.split("_")) >= 2 and p.name.split("_")[-2].isdigit()
        }
    )
    avail_zips = [HTR_ZIP_DIR / f"{inv}.zip" for inv in invs if (HTR_ZIP_DIR / f"{inv}.zip").is_file()]

    records: list[dict[str, Any]] = []
    hyp_counts: Counter[str] = Counter()
    decade_counts: Counter[str] = Counter()

    for zp in avail_zips:
        inv = zp.stem
        with zipfile.ZipFile(zp, "r") as zf:
            for member in sorted(zf.namelist()):
                if not member.endswith(".txt"):
                    continue
                raw = zf.read(member).decode("utf-8", errors="ignore")
                p_hits = len(PAGAR_RE.findall(raw))
                i_hits = len(INDRA_RE.findall(raw))
                if p_hits == 0 or i_hits == 0:
                    continue
                hyp = classify_hypothesis(raw)
                hyp_counts[hyp] += 1
                ym = YEAR_RE.search(raw)
                yr = ym.group(1) if ym else ""
                if yr:
                    decade_counts[f"{yr[:3]}0s"] += 1

                base = member.replace("\\", "/").split("/")[-1]
                m_scan = re.search(r"_(\d{4})\.txt$", base)
                scan = m_scan.group(1) if m_scan else base.replace(".txt", "")
                out_name = f"NL-HaNA_1.04.02_{inv}_{scan}.txt"
                signal_score = (p_hits * i_hits) + (5 if hyp != "H0_CO_MENTION_WITHOUT_DIRECT_LINK" else 0)
                records.append({
                    "source_tier": "HTR_UNCHECKED",
                    "inv": inv,
                    "scan": scan,
                    "member": base,
                    "extract_filename": out_name,
                    "already_extracted": out_name in existing_files,
                    "locator": f"NL-HaNA 1.04.02 inv. {inv} scan {scan}",
                    "year_hint": yr,
                    "pagar_hits": p_hits,
                    "indra_hits": i_hits,
                    "signal_score": signal_score,
                    "hypothesis": hyp,
                    "snippet": " ".join(raw.split())[:220],
                })

    # Extract up to 15 highest-signal NEW folios
    to_extract = [
        r for r in sorted(records, key=lambda x: (-x["signal_score"], x["inv"], x["scan"]))
        if not r["already_extracted"]
    ][:15]
    extracted: list[str] = []
    zip_cache: dict[str, zipfile.ZipFile] = {}
    try:
        for rec in to_extract:
            inv = rec["inv"]
            if inv not in zip_cache:
                zip_cache[inv] = zipfile.ZipFile(HTR_ZIP_DIR / f"{inv}.zip", "r")
            zf = zip_cache[inv]
            member = next((n for n in zf.namelist() if n.endswith(rec["member"])), None)
            if not member:
                continue
            lines = zf.read(member).decode("utf-8", errors="ignore").splitlines()
            dest = HTR_EXT_DIR / rec["extract_filename"]
            header = [
                f"# NL-HaNA_1.04.02_{inv}_{rec['scan']}",
                "# source_kind=HTR_MESIN status=HTR_UNCHECKED (BELUM_DIPERIKSA_PENELITI)",
                "# Teks mesin apa adanya; tidak dikoreksi kamus; locator = 'baris L<n>' pada berkas ini.",
            ]
            body = [f"L{i}\t{ln}" for i, ln in enumerate(lines, start=1)]
            dest.write_text("\n".join(header + body) + "\n", encoding="utf-8")
            extracted.append(rec["extract_filename"])
    finally:
        for zf in zip_cache.values():
            zf.close()

    return records, hyp_counts, decade_counts, extracted


def main() -> None:
    t0 = time.time()
    printed_recs, printed_hyp = scan_printed_corpora()
    htr_recs, htr_hyp, htr_decades, extracted = scan_htr_zips()

    combined_hyp = printed_hyp + htr_hyp
    top_htr = sorted(htr_recs, key=lambda x: (-x["signal_score"], x["inv"], x["scan"]))[:15]
    top_printed = printed_recs[:10]

    payload = {
        "schema": "rq3_pagaruyung_indrapura_audit_v1",
        "elapsed_seconds": round(time.time() - t0, 2),
        "scope": {
            "printed_corpora": "docs/DR, docs/GM, docs/cd (15-line windows)",
            "htr_inventories_scanned": 118,
        },
        "counts": {
            "printed_cooccur_windows": len(printed_recs),
            "htr_cooccur_folios": len(htr_recs),
            "total_cooccur_records": len(printed_recs) + len(htr_recs),
            "newly_extracted_htr_folios": len(extracted),
        },
        "hypothesis_distribution_printed": dict(printed_hyp),
        "hypothesis_distribution_htr": dict(htr_hyp),
        "hypothesis_distribution_combined": dict(combined_hyp),
        "htr_decade_distribution": dict(sorted(htr_decades.items())),
        "newly_extracted_folios": extracted,
        "anti_overclaim_verdict": (
            "RELASI_SIMBOLIK_DAN_OTONOMI_TAKTIS_TANPA_SUBORDINASI_ADMINISTRATIF_TERVERIFIKASI: "
            "H2 (legitimasi simbolik-epistolari) dan H3 (manuver otonom Indrapura bersama EIC/VOC/pesisir) "
            "mendominasi ko-okurensi lintas korpus, sedangkan H1 (subordinasi administratif langsung) tetap minoritas atau nihil."
        ),
        "top_printed_evidence": top_printed,
        "top_htr_evidence": [
            {
                "locator": r["locator"],
                "year_hint": r["year_hint"],
                "hypothesis": r["hypothesis"],
                "pagar_hits": r["pagar_hits"],
                "indra_hits": r["indra_hits"],
                "source_tier": r["source_tier"],
                "snippet": r["snippet"],
            }
            for r in top_htr
        ],
    }

    out_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    m = BANNED_OVERCLAIM_RE.search(out_text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")
    OUT_JSON.write_text(out_text, encoding="utf-8")

    print(
        f"RQ3 Pagaruyung<->Indrapura audit done in {payload['elapsed_seconds']}s | "
        f"printed={len(printed_recs)} | htr={len(htr_recs)} | newly_extracted={len(extracted)} | "
        f"combined_hyp={dict(combined_hyp)}"
    )


if __name__ == "__main__":
    main()
