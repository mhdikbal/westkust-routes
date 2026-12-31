#!/usr/bin/env python3
"""Critical Accounting Payroll & Wage Ledger Miner for Salido & Pulau Cingkuk (1670–1781).
Extracts:
  1. Explicit wage rates (gagie / soldij / tractement / kostgeld / rustgagie in ƒ, Rds, Ropijen)
  2. Quitantie Rolle, Soldijboek, Verstrekking op winnende maandgelden, Monsterrol
  3. Racialized payroll hierarchy (European officials/miners vs indigenous/Bugis troops vs enslaved zero-wage Effecten)
Uses isolated .venv-nlp spaCy (nl_core_news_lg + VOC EntityRuler).
"""
from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/research"))
from spacy_voc_core import DOMAIN_PATTERNS

HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
OUT_JSON = ROOT / "data/research/salido_payroll_accounting_1670_1781.json"
OUT_CSV = ROOT / "data/research/salido_payroll_wage_rates.csv"

SALIDO_CHINCO_RE = re.compile(
    r"\b(sillida\w*|salido\w*|zilida\w*|poulo\s*chinco|p[=.:, ]*lo\s*chinco|p[.:, ]*chinco|"
    r"chincos?|cingkuk|mijnwer[ck]\w*|bergwer[ck]\w*|bergmeester\w*|bergraad|stijger\w*)\b",
    re.I,
)
PAYROLL_RE = re.compile(
    r"\b(soldij\w*|soldy\w*|gagie\w*|maandgeld\w*|kostgeld\w*|tractement\w*|rustgagie|"
    r"quitantie\s*rol\w*|betaal\s*rol\w*|monster\s*rol\w*|verstrekking\s+op\s+winnende|"
    r"winnende\s+maand|verhooging\s+(?:van\s+|zijner\s+)?(?:gagie|soldij)|"
    r"rantsoen\w*|recognitie\s*geld|ligt\s*-?\s*off\s+in\s+swaer\s+gelt|zwaar\s+geld)\b",
    re.I,
)
WAGE_RATE_RE = re.compile(
    r"(?:(?:gagie|soldij\w*|tractement\w*|kostgeld\w*|verhoog\w*|maandelijx|p[=.: ]*r\s*m(?:aand|nd|t)?)\s*"
    r"(?:van|tot|op|à|a|voor)?\s*(?:ƒ|f\.?|fl\.?|rd[=.: ]*s|rijxds?|ropijen)\s*[\d.,:/¼½¾-]+)|"
    r"(?:(?:ƒ|f\.?|fl\.?|rd[=.: ]*s|rijxds?|ropijen)\s*[\d.,:/¼½¾-]+\s*"
    r"(?:p[=.: ]*r\s*m(?:aand|nd|t|s)?|per\s+maand|maandelijx|’s\s*maands|gagie|soldij|kostgeld|tractement))",
    re.I,
)
ROLE_RE = re.compile(
    r"\b(opperkoopman|oppercoopman|onderkoopman|ondercoopman|koopman|coopman|boekhouder|adsistent|assistent|"
    r"clercq|klerk|schriba|bergmeester|opperbergmeester|bergofficier|opperstijger|stijger|assayeur|essaijeur|"
    r"bergwerker|mijnwerker|bergsmit|smid|timmerman|opperchirurgijn|chirurgijn|ondermeester|"
    r"vaandrager|vaandrig|sergeant|zergeant|corporaal|tamboer|soldaat|matroos|quartiermeester|"
    r"krankbezoeker|tolk|mandoor|mardijker|boeginees|inlands\w*\s+krijger|slaaf|slaven|lijfeigen\w*)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(16[789]\d|17[0-8]\d)\b")


def clean_snip(text: str, pos: int, radius: int = 250) -> str:
    s = max(0, pos - radius)
    e = min(len(text), pos + radius)
    return re.sub(r"\s+", " ", text[s:e]).strip()


def infer_year(text: str, hint: int | None = None) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(text)]
    return Counter(ys).most_common(1)[0][0] if ys else hint


def main() -> None:
    nlp = spacy.load("nl_core_news_lg")
    ruler = nlp.add_pipe("entity_ruler", before="ner")
    ruler.add_patterns(DOMAIN_PATTERNS)

    zips = sorted(
        zp for zp in HTR_ZIP_DIR.glob("*.zip")
        if zp.stem.startswith("85") or zp.stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}
    )
    print(f"1. Scanning {len(zips)} Westkust HTR ZIPs for Salido/Chinco payroll & wage ledgers...")

    wage_records: list[dict] = []
    ledger_records: list[dict] = []
    term_counts = Counter()
    role_counts = Counter()

    for zp in zips:
        inv = zp.stem
        try:
            with zipfile.ZipFile(zp) as zf:
                txts = sorted([n for n in zf.namelist() if n.endswith(".txt")])
                sample_ys = []
                for n in txts[:8]:
                    sample_ys.extend(int(y) for y in YEAR_RE.findall(zf.read(n).decode("utf-8", errors="replace")[:500]))
                inv_y = Counter(sample_ys).most_common(1)[0][0] if sample_ys else None

                for n in txts:
                    txt = zf.read(n).decode("utf-8", errors="replace")
                    if not (SALIDO_CHINCO_RE.search(txt) and PAYROLL_RE.search(txt)):
                        continue
                    folio = Path(n).stem
                    yr = infer_year(txt, inv_y)

                    for pm in PAYROLL_RE.finditer(txt):
                        term_counts[pm.group(0).lower().strip()] += 1

                    # A. Explicit wage rate matches
                    for wm in WAGE_RATE_RE.finditer(txt):
                        snip = clean_snip(txt, wm.start(), 230)
                        roles = sorted({rm.group(0).lower() for rm in ROLE_RE.finditer(snip)})
                        for rl in roles:
                            role_counts[rl] += 1
                        doc = nlp(snip[:800])
                        persons = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")})[:5]
                        wage_records.append({
                            "year": yr,
                            "corpus": "VOC_OBP_HTR",
                            "locator": folio,
                            "rate_expression": re.sub(r"\s+", " ", wm.group(0)).strip(),
                            "roles": roles[:6],
                            "spacy_persons": persons,
                            "excerpt": snip,
                            "epistemic_status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                        })

                    # B. Key payroll ledger documents (Quitantie Rolle, Soldijboek, Verstrekking, Monsterrol)
                    lm = re.search(r"quitantie\s*rol\w*|soldij\s*boek\w*|verstrekking\s+op\s+winnende|monster\s*rol\w*|korte\s+sterkte|rantsoen\w*", txt, re.I)
                    if lm:
                        snip = clean_snip(txt, lm.start(), 240)
                        if SALIDO_CHINCO_RE.search(snip):
                            ledger_records.append({
                                "year": yr,
                                "corpus": "VOC_OBP_HTR",
                                "locator": folio,
                                "doc_type": lm.group(0).lower(),
                                "excerpt": snip,
                                "epistemic_status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                            })
        except zipfile.BadZipFile:
            continue

    # 2. Scan Printed Plakaatboek, DR, GM for Salido/Westkust wage regulations & slave rations
    print("2. Scanning Printed VOC Corpora (Plakaatboek, DR, GM) for payroll regulations...")
    for cname, cdir in [("PLAKAATBOEK", ROOT / "docs/Plakaatboek"), ("DR", ROOT / "docs/DR"), ("GM", ROOT / "docs/GM")]:
        if not cdir.exists():
            continue
        for fp in sorted(cdir.glob("*.md")):
            txt = fp.read_text(encoding="utf-8", errors="replace")
            f_ys = [int(y) for y in YEAR_RE.findall(fp.name)]
            cur_yr = f_ys[0] if f_ys else None
            offset = 0
            for para in re.split(r"\n\s*\n", txt):
                p_clean = re.sub(r"\s+", " ", para).strip()
                lno = txt.count("\n", 0, offset) + 1
                offset += len(para) + 2
                ym = YEAR_RE.search(p_clean)
                if ym:
                    cur_yr = int(ym.group(1))
                if not (SALIDO_CHINCO_RE.search(p_clean) and PAYROLL_RE.search(p_clean)):
                    continue
                for wm in WAGE_RATE_RE.finditer(p_clean):
                    roles = sorted({rm.group(0).lower() for rm in ROLE_RE.finditer(p_clean)})
                    wage_records.append({
                        "year": cur_yr,
                        "corpus": cname,
                        "locator": f"{fp.name}:L{lno}",
                        "rate_expression": re.sub(r"\s+", " ", wm.group(0)).strip(),
                        "roles": roles[:6],
                        "spacy_persons": [],
                        "excerpt": p_clean[:420],
                        "epistemic_status": "KORPUS_CETAK",
                    })

    wage_records.sort(key=lambda x: (x["year"] or 9999, x["corpus"], x["locator"]))
    ledger_records.sort(key=lambda x: (x["year"] or 9999, x["locator"]))

    with OUT_CSV.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "corpus", "locator", "rate_expression", "roles", "spacy_persons", "excerpt", "epistemic_status"])
        for r in wage_records:
            w.writerow([
                r["year"], r["corpus"], r["locator"], r["rate_expression"],
                "; ".join(r["roles"]), "; ".join(r["spacy_persons"]),
                r["excerpt"][:300], r["epistemic_status"],
            ])

    summary = {
        "wage_rate_hits": len(wage_records),
        "payroll_ledger_hits": len(ledger_records),
        "top_payroll_terms": term_counts.most_common(20),
        "top_roles_with_wages": role_counts.most_common(20),
        "wage_records": wage_records[:250],
        "ledger_records": ledger_records[:150],
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "wage_rate_hits": summary["wage_rate_hits"],
        "payroll_ledger_hits": summary["payroll_ledger_hits"],
        "top_payroll_terms": summary["top_payroll_terms"][:12],
        "top_roles_with_wages": summary["top_roles_with_wages"][:15],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
