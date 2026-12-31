#!/usr/bin/env python3
"""Targeted Dutch 17th-18th c. Archival & spaCy Miner for:
A. Non-slave-catching roles of Datuk / Penghulu / Panglima / Landraad at Salido & Cingkuk
B. Sexuality, concubinage (bijzit/slavin/vrije vrouw/onechte kinderen), moral crimes (vleeschelijke conversatie,
   ontucht, overspel, verkrachting, hoer), and same-sex cases (sodomie, stomme zonde) across Westkust OBP,
   Oost-Indische Testamenten, and Plakaatboek/DR/GM.
All HTR outputs strictly tagged HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW.
"""
from __future__ import annotations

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
TESTAMENTEN_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
OUT_JSON = ROOT / "data/research/salido_datuk_and_sexuality_corpus.json"

SALIDO_CHINCO_RE = re.compile(r"\b(sillida\w*|salido\w*|zilida\w*|chinco\w*|cingkuk|painan|pijnang)\b", re.I)
WESTKUST_RE = re.compile(r"\b(sillida\w*|salido\w*|zilida\w*|chinco\w*|padang\w*|westkust|westcust|priaman|baros|indrap[ou]+ra|adjerhadja)\b", re.I)
YEAR_RE = re.compile(r"\b(16[6789]\d|17[0-8]\d)\b")

# A. Local elite roles at Salido (excluding slave-catching opvangloon)
DATUK_SALIDO_RE = re.compile(
    r"\b(panglima\s+(?:van\s+|te\s+)?(?:sillida|zilida|salido)|(?:sillida|zilida)se\s+(?:panglima|pongh?\w*|landraad|regent\w*)|"
    r"sri\s*nar\w*|sirinar\w*|radja\s+pinto\s*langit|radja\s+hind\w*|dato\w*|datu\w*|pongh?o?ul\w*)\b",
    re.I,
)
DATUK_ROLE_CATS = {
    "PERADILAN_ADAT_LANDRAAD": re.compile(r"\b(landraad|geregt|regtszak\w*|eed\b|verklaar\w*|vonnis|getuijg\w*|arbitrag\w*|geschil\w*)\b", re.I),
    "KONTRAK_TANAH_TAMBANG": re.compile(r"\b(opdragt|contract\w*|verdrag|aandeel|mijn\w*|goudmijn|pagger|grond\w*|recognitie)\b", re.I),
    "LOGISTIK_JALAN_SURAT": re.compile(r"\b(weg\b|weegen|hout\w*|kalck|steen|pagger|expresse|brieff?|transport|prauw|koelie|huurling\w*)\b", re.I),
    "NIAGA_LADA_EMAS_HORMAT": re.compile(r"\b(peper\w*|goud|lijwaat|handel|schenkagie|hormat|present\w*|tol\b|pacht)\b", re.I),
    "KONFLIK_PERLAWANAN_BOIKOT": re.compile(r"\b(klagt\w*|misnoeg\w*|verbree?k\w*|geweld|schoot\w*|opstand|vijand|onlust\w*|dwinglandij)\b", re.I),
}

# B. 17th-18th c. Dutch archival sexuality, concubinage, manumission, and sodomy lexicon
SEX_CATS = {
    "1_BIJZIT_CONCUBINAAT_SLAVIN": re.compile(
        r"\b(bij[sz]it\w*|concubin\w*|huishoudster|slavinne?\w*|meijd\b|vrouwmensch\w*|vrije\s+vrouw\w*|"
        r"vrije\s+meid|vrye\s+vrouw|vrygegeeven|vrij\s+gegeeven|manumiss\w*|in\s+vrijheijd\s+stellen)\b",
        re.I,
    ),
    "2_ANAK_LUAR_NIKAH_DOOP": re.compile(
        r"\b(onecht\w*|natuurlijke\s+kinder\w*|bastaard\w*|zwanger\w*|swanger\w*|kraam\b|bevallen|"
        r"kinderen\s+(?:verwekt|geprocre)|verwekt\s+bij|geprocre[eë]erd)\b",
        re.I,
    ),
    "3_PELANGGARAN_MORAL_SEKS": re.compile(
        r"\b(vleeschelijk\w*|vleselijk\w*|vleesschelijk\w*|ontucht\w*|onkuis\w*|overspel\w*|hoer\w*|"
        r"bordeel\w*|verkragt\w*|verkracht\w*|schaak\w*|ontvoer\w*|bloedschande|bigamie)\b",
        re.I,
    ),
    "4_SODOMIE_STOMME_ZONDE": re.compile(
        r"\b(sodom\w*|stomme\s+zonde\w*|stomme\s+sonde\w*|tegennatuurlijk\w*|bugger\w*|ontucht\s+met\s+mans)\b",
        re.I,
    ),
}


def clean_snip(text: str, pos: int, radius: int = 270) -> str:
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

    datuk_counts = Counter()
    datuk_samples = defaultdict(list)
    sex_counts = Counter()
    sex_samples = defaultdict(list)

    zips = sorted(
        zp for zp in HTR_ZIP_DIR.glob("*.zip")
        if zp.stem.startswith("85") or zp.stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}
    )
    print(f"1. Scanning {len(zips)} Westkust OBP HTR ZIPs...")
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
                    folio = Path(n).stem
                    yr = infer_year(txt, inv_y)

                    # A. Datuk/Panglima roles at Salido/Chinco (excluding opvangloon-only)
                    if SALIDO_CHINCO_RE.search(txt) and DATUK_SALIDO_RE.search(txt):
                        dm = DATUK_SALIDO_RE.search(txt)
                        snip = clean_snip(txt, dm.start(), 260)
                        if not re.search(r"opvangloon|wegloper|opgedrost", snip, re.I):
                            for cat, cpat in DATUK_ROLE_CATS.items():
                                if cpat.search(snip):
                                    datuk_counts[cat] += 1
                                    if len(datuk_samples[cat]) < 20:
                                        datuk_samples[cat].append({
                                            "year": yr, "corpus": "VOC_OBP_HTR", "locator": folio,
                                            "excerpt": snip, "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                                        })

                    # B. Sexuality / Concubinage / Sodomy across Westkust
                    if WESTKUST_RE.search(txt):
                        for cat, spat in SEX_CATS.items():
                            m = spat.search(txt)
                            if not m:
                                continue
                            # Guard against false positive "hooren" (to hear) for "hoer"
                            if cat == "3_PELANGGARAN_MORAL_SEKS":
                                real_ms = [mm for mm in spat.finditer(txt) if not re.match(r"hoor", mm.group(0), re.I)]
                                if not real_ms:
                                    continue
                                m = real_ms[0]
                            snip = clean_snip(txt, m.start(), 270)
                            sex_counts[cat] += 1
                            if len(sex_samples[cat]) < 35:
                                doc = nlp(snip[:800])
                                persons = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")})[:6]
                                sex_samples[cat].append({
                                    "year": yr, "corpus": "VOC_OBP_HTR", "locator": folio,
                                    "term": m.group(0).lower(), "spacy_persons": persons,
                                    "excerpt": snip, "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                                })
        except zipfile.BadZipFile:
            continue

    # 2. Scan Oost-Indische Testamenten (51 ZIPs) for Westkust concubinage / manumission / natural children!
    if TESTAMENTEN_DIR.exists():
        print(f"2. Scanning 51 Oost-Indische Testamenten ZIPs for Westkust manumission, vrije vrouwen & natural children...")
        for zp in sorted(TESTAMENTEN_DIR.glob("*.zip")):
            try:
                with zipfile.ZipFile(zp) as zf:
                    for n in zf.namelist():
                        if not n.endswith(".txt"):
                            continue
                        txt = zf.read(n).decode("utf-8", errors="replace")
                        if not WESTKUST_RE.search(txt):
                            continue
                        yr = infer_year(txt)
                        folio = Path(n).stem
                        for cat, spat in SEX_CATS.items():
                            m = spat.search(txt)
                            if not m:
                                continue
                            snip = clean_snip(txt, m.start(), 270)
                            sex_counts[cat] += 1
                            if len(sex_samples[cat]) < 55:
                                doc = nlp(snip[:800])
                                persons = sorted({e.text.strip() for e in doc.ents if e.label_ in ("PERSON", "VOC_OFFICIAL")})[:6]
                                sex_samples[cat].append({
                                    "year": yr, "corpus": "VOC_TESTAMENTEN_HTR", "locator": folio,
                                    "term": m.group(0).lower(), "spacy_persons": persons,
                                    "excerpt": snip, "status": "HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW",
                                })
            except zipfile.BadZipFile:
                continue

    # 3. Scan Printed Plakaatboek / GM / DR for Westkust sexuality/concubinage/sodomy
    print("3. Scanning Printed Plakaatboek, GM, DR for Westkust sexuality & concubinage regulations...")
    for cname, cdir in [("PLAKAATBOEK", ROOT / "docs/Plakaatboek"), ("GM", ROOT / "docs/GM"), ("DR", ROOT / "docs/DR")]:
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
                if not WESTKUST_RE.search(p_clean):
                    continue
                for cat, spat in SEX_CATS.items():
                    m = spat.search(p_clean)
                    if not m:
                        continue
                    sex_counts[cat] += 1
                    if len(sex_samples[cat]) < 65:
                        sex_samples[cat].append({
                            "year": cur_yr, "corpus": cname, "locator": f"{fp.name}:L{lno}",
                            "term": m.group(0).lower(), "spacy_persons": [],
                            "excerpt": p_clean[:420], "status": "KORPUS_CETAK",
                        })

    out = {
        "datuk_salido_role_counts": dict(datuk_counts),
        "sexuality_westkust_counts": dict(sex_counts),
        "datuk_salido_samples": dict(datuk_samples),
        "sexuality_westkust_samples": dict(sex_samples),
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "datuk_salido_role_counts": out["datuk_salido_role_counts"],
        "sexuality_westkust_counts": out["sexuality_westkust_counts"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
