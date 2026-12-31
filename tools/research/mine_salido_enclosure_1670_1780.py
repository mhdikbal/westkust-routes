#!/usr/bin/env python3
"""Comprehensive Salido Gold Mine, Dagregisters & Enclosure Enclave Miner (1670–1780).
Combines:
  1. Paragraph-level Printed VOC corpora (DR 1670–1682 [35 paras], GM 3–7 [83 paras], CD) [KORPUS_CETAK]
  2. Full HTR Daily Mine Journals / Dagregisters across 20 Westkust inventories (1683–1738) [HTR_UNCHECKED]
  3. Bergraad & 1738 Liquidation Dossier (inv. 8536 & 8585, 70 folios) [HTR_UNCHECKED]
  4. Unified Workforce Census (1670–1738) & Chinco Opperhoofden Roster (1727–1781)
Uses isolated .venv-nlp spaCy (nl_core_news_lg + VOC EntityRuler).
"""
from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/research"))
from spacy_voc_core import DOMAIN_PATTERNS

DR_DIR = ROOT / "docs/DR"
GM_DIR = ROOT / "docs/GM"
CD_DIR = ROOT / "docs/CD"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
EXISTING_TIMELINE_JSON = ROOT / "data/research/spacy_chinco_salido_mine_timeline.json"

OUT_JSON = ROOT / "data/research/salido_enclosure_1670_1780_corpus.json"
OUT_DAGREG_JSON = ROOT / "data/research/salido_enclosure_1670_1780_dagregisters.json"
OUT_WORKFORCE_CSV = ROOT / "data/research/salido_enclosure_1670_1780_workforce.csv"
OUT_DAGREG_TXT = ROOT / "data/research/htr_extracts/HTR_SALIDO_MINE_DAGREGISTERS_1683_1738.txt"
OUT_BERGRAAD_TXT = ROOT / "data/research/htr_extracts/HTR_8536_8585_1736_1738_SALIDO_BERGRAAD_LIQUIDATION.txt"

SAL_PARA_RE = re.compile(
    r"\b(sillida\w*|salido\w*|zilida\w*|goudmijn\w*|mijnwer[ck]\w*|bergwer[ck]\w*|bergmeester\w*|"
    r"olitzsch|hesse|vogel|mettenius|bollman\w*|kieling|ziegenhirt)\b",
    re.I,
)
MINE_PARA_RE = re.compile(
    r"\b(mijn\w*|bergwer[ck]\w*|bergmeester\w*|berghopman|bergofficier\w*|bergraad|bergraed|"
    r"erts\w*|gouderts|zilvererts|smelt\w*|stampmolen|schacht|kuil|ader|slaven|slaaven|lijfeigen\w*|"
    r"assayeur|essaijeur|stijger\w*|opgedrost|afschrijv\w*|verlaat\w*)\b",
    re.I,
)
DAG_RE = re.compile(
    r"\b(dagh?register|dagelijkse?\s+aantekening|journa[ae]l|"
    r"maandag\s+den\s+\d|dingsdag\s+den\s+\d|woensdag\s+den\s+\d|"
    r"donderdag\s+den\s+\d|vrijdag\s+den\s+\d|saturdag\s+den\s+\d|zondag\s+den\s+\d)\b",
    re.I,
)
WORKFORCE_QTY_RE = re.compile(
    r"\b(\d{1,4})\s+(?:stux\s+|koppen\s+|man\s+|personen\s+)?"
    r"(slaven|slaaven|lijfeigen\w*|mijnwer[ck]\w*|bergwer[ck]\w*|bergofficier\w*|huurling\w*|koelies?|"
    r"europees\w*|soldaat\w*|soldaten|militairen|mandoors?|timmerlieden|smeden|smidts?|stijgers?)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(16[789]\d|17[0-8]\d)\b")
KNOWN_FIGURES_RE = re.compile(
    r"\b(olitzsch|olits|hesse|vogel|mettenius|bollman\w*|ziegenhirt|ligen\s*hirt|lindner|kieling|"
    r"gottfried\s*m[ei]jer|michael\s*koster|hartsinck|paviljoen|van\s+leene|booms|de\s+lima|"
    r"sri\s+narra|srinara|thomas\s+van\s+kempen|bruijnink|andrewes|axele|rheen|palm|lobs|muller|witmont|boudens)\b",
    re.I,
)


def mine_printed_paragraphs_1670_1756(nlp) -> list[dict]:
    records = []
    sources: list[tuple[str, Path]] = []
    if DR_DIR.exists():
        for fp in sorted(DR_DIR.glob("DR16[78]*.md")):
            sources.append(("DR", fp))
    if GM_DIR.exists():
        for fp in sorted(GM_DIR.glob("GeneraleMissiven_*.md")):
            m = re.search(r"(\d+)", fp.stem)
            if m and 3 <= int(m.group(1)) <= 12:
                sources.append(("GM", fp))
    if CD_DIR.exists():
        for fp in sorted(CD_DIR.glob("*.md")):
            sources.append(("CD", fp))

    for corpus, fp in sources:
        txt = fp.read_text(encoding="utf-8", errors="replace")
        fname_years = [int(y) for y in YEAR_RE.findall(fp.name)]
        cur_yr = fname_years[0] if fname_years else None
        offset = 0
        for para in re.split(r"\n\s*\n", txt):
            p_clean = re.sub(r"\s+", " ", para).strip()
            line_no = txt.count("\n", 0, offset) + 1
            offset += len(para) + 2
            ym = YEAR_RE.search(p_clean)
            if ym and 1670 <= int(ym.group(1)) <= 1760:
                cur_yr = int(ym.group(1))
            if not cur_yr or cur_yr < 1670:
                continue
            if SAL_PARA_RE.search(p_clean) and MINE_PARA_RE.search(p_clean):
                qtys = [
                    {"qty": int(qm.group(1)), "category": qm.group(2).lower()}
                    for qm in WORKFORCE_QTY_RE.finditer(p_clean)
                    if 1 <= int(qm.group(1)) <= 2000
                ]
                figs = sorted({fm.group(0) for fm in KNOWN_FIGURES_RE.finditer(p_clean)})
                topics = sorted({tm.group(0).lower() for tm in MINE_PARA_RE.finditer(p_clean)})
                doc = nlp(p_clean[:1200])
                ents = [
                    {"label": e.label_, "text": e.text.strip()}
                    for e in doc.ents
                    if e.label_ in ("PERSON", "VOC_OFFICIAL", "POLITY_LOC", "COMMODITY_FISCAL")
                ][:12]
                records.append({
                    "year": cur_yr,
                    "corpus": corpus,
                    "file": fp.name,
                    "line": line_no,
                    "figures": figs,
                    "workforce_qtys": qtys,
                    "topics": topics[:12],
                    "spacy_entities": ents,
                    "excerpt": p_clean[:650],
                    "epistemic_status": "KORPUS_CETAK",
                })
    return records


def mine_htr_daily_mine_journals(nlp) -> list[dict]:
    """Extract all HTR daily mine journals / Dagregisters across Westkust ZIPs (1683–1738)."""
    entries = []
    txt_blocks = [
        "=== EKSTRAK HTR VOC: DAGREGISTER & CATATAN HARIAN AKTIVITAS TAMBANG SALIDO (1683–1738) ===",
        "Sumber: NL-HaNA 1.04.02 (20 inventaris Westkust HTR)",
        "Status Epistemik: HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
        "",
    ]
    for zp in sorted(HTR_ZIP_DIR.glob("*.zip")):
        inv = zp.stem
        if not (inv.startswith("85") or inv in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}):
            continue
        try:
            with zipfile.ZipFile(zp) as zf:
                txts = sorted([n for n in zf.namelist() if n.endswith(".txt")])
                sample_ys = []
                for n in txts[:10]:
                    t0 = zf.read(n).decode("utf-8", errors="replace")
                    sample_ys.extend(int(y) for y in YEAR_RE.findall(t0[:600]))
                inv_yr = Counter(sample_ys).most_common(1)[0][0] if sample_ys else None

                for n in txts:
                    t = zf.read(n).decode("utf-8", errors="replace").strip()
                    if DAG_RE.search(t) and SAL_PARA_RE.search(t) and re.search(
                        r"m[ijy]+n\w*|bergwer|erts|bergraad|stijger|stampmolen|smelt|kieling|bollman|mettenius", t, re.I
                    ):
                        stem = Path(n).stem
                        ys = [int(y) for y in YEAR_RE.findall(t)]
                        yr = Counter(ys).most_common(1)[0][0] if ys else inv_yr
                        figs = sorted({fm.group(0) for fm in KNOWN_FIGURES_RE.finditer(t)})
                        topics = sorted({tm.group(0).lower() for tm in MINE_PARA_RE.finditer(t)})
                        qtys = [
                            {"qty": int(qm.group(1)), "category": qm.group(2).lower()}
                            for qm in WORKFORCE_QTY_RE.finditer(t)
                            if 1 <= int(qm.group(1)) <= 2000
                        ]
                        doc = nlp(t[:1200])
                        ents = [
                            {"label": e.label_, "text": e.text.strip()}
                            for e in doc.ents
                            if e.label_ in ("PERSON", "VOC_OFFICIAL", "POLITY_LOC", "COMMODITY_FISCAL")
                        ][:12]
                        entries.append({
                            "year": yr,
                            "inv": inv,
                            "folio": stem,
                            "figures": figs,
                            "workforce_qtys": qtys,
                            "topics": topics[:12],
                            "spacy_entities": ents,
                            "excerpt": re.sub(r"\s+", " ", t[:550]).strip(),
                            "epistemic_status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                        })
                        txt_blocks.append(f"\n--- {stem} (yr={yr}, inv={inv}) ---")
                        txt_blocks.append(t)
        except zipfile.BadZipFile:
            continue

    entries.sort(key=lambda x: (x["year"] or 9999, x["inv"], x["folio"]))
    OUT_DAGREG_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_DAGREG_TXT.write_text("\n".join(txt_blocks), encoding="utf-8")
    OUT_DAGREG_JSON.write_text(json.dumps({
        "total_daily_folios": len(entries),
        "by_inventory": Counter(e["inv"] for e in entries).most_common(30),
        "entries": entries,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    return entries


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    print("1. Mining Paragraph-Level Printed VOC Corpora (DR 1670–1682, GM 3–12, CD)...")
    printed = mine_printed_paragraphs_1670_1756(nlp)
    print(f"   Printed Salido mine paragraphs: {len(printed)}")

    print("2. Mining HTR Daily Mine Journals / Dagregisters (1683–1738)...")
    dagregs = mine_htr_daily_mine_journals(nlp)
    print(f"   HTR daily mine folios extracted: {len(dagregs)} -> {OUT_DAGREG_TXT.relative_to(ROOT)}")

    htr = json.loads(EXISTING_TIMELINE_JSON.read_text(encoding="utf-8")) if EXISTING_TIMELINE_JSON.exists() else {}

    # Rebuild unified workforce CSV (printed paragraphs + HTR dagregisters + HTR timeline)
    wf_rows = []
    seen = set()
    for rec in printed:
        for q in rec["workforce_qtys"]:
            key = (rec["year"], rec["corpus"], f"{rec['file']}:L{rec['line']}", q["qty"], q["category"])
            if key not in seen:
                seen.add(key)
                wf_rows.append([rec["year"], rec["corpus"], f"{rec['file']}:L{rec['line']}", q["qty"], q["category"], ", ".join(rec["figures"]), rec["excerpt"][:280], "KORPUS_CETAK"])
    for rec in dagregs:
        for q in rec["workforce_qtys"]:
            key = (rec["year"], "VOC_HTR_DAGREG", rec["folio"], q["qty"], q["category"])
            if key not in seen and rec["year"]:
                seen.add(key)
                wf_rows.append([rec["year"], "VOC_HTR_DAGREG", rec["folio"], q["qty"], q["category"], ", ".join(rec["figures"]), rec["excerpt"][:280], rec["epistemic_status"]])
    for rec in htr.get("workforce_records", []):
        if str(rec.get("qty", "")).isdigit():
            qty_int = int(rec["qty"])
            if 1 <= qty_int <= 1000 and rec.get("year") and 1670 <= rec["year"] <= 1780:
                key = (rec["year"], "VOC_HTR", rec["folio"], qty_int, rec["category"])
                if key not in seen:
                    seen.add(key)
                    wf_rows.append([rec["year"], "VOC_HTR", rec["folio"], qty_int, rec["category"], "", rec["snippet"][:280], "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW"])
    wf_rows.sort(key=lambda r: (r[0], r[1], r[2]))

    with OUT_WORKFORCE_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "corpus", "locator", "quantity", "category", "named_figures", "excerpt", "epistemic_status"])
        w.writerows(wf_rows)

    out = {
        "span": "1670–1780",
        "printed_paragraphs_total": len(printed),
        "printed_by_corpus": dict(Counter(r["corpus"] for r in printed)),
        "printed_by_decade": dict(sorted(Counter(f"{(r['year'] // 10) * 10}s" for r in printed).items())),
        "printed_figures_top": Counter(f.lower() for r in printed for f in r["figures"]).most_common(25),
        "printed_1670_1689_records": [r for r in printed if 1670 <= r["year"] <= 1689],
        "printed_1690_1756_records": [r for r in printed if r["year"] >= 1690],
        "htr_dagregisters_total": len(dagregs),
        "htr_dagregisters_by_inv": Counter(e["inv"] for e in dagregs).most_common(25),
        "workforce_csv_rows": len(wf_rows),
        "bergraad_dossier_file": str(OUT_BERGRAAD_TXT.relative_to(ROOT)),
        "dagregister_dossier_file": str(OUT_DAGREG_TXT.relative_to(ROOT)),
        "htr_summary": {
            k: htr.get(k)
            for k in ("zips_scanned", "chinco_head_hits", "mine_head_hits", "workforce_hits", "council_hits", "activity_by_decade")
        },
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "printed_paragraphs_total": out["printed_paragraphs_total"],
        "printed_by_corpus": out["printed_by_corpus"],
        "printed_by_decade": out["printed_by_decade"],
        "printed_figures_top": out["printed_figures_top"][:15],
        "htr_dagregisters_total": out["htr_dagregisters_total"],
        "workforce_csv_rows": out["workforce_csv_rows"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
