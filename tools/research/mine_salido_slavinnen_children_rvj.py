#!/usr/bin/env python3
"""Deep Investigation for Salido & Padang:
1. Role & labor allocation of enslaved women (slavinnen) & children (kinderen/jongens/meisjes) at the Salido gold mine
2. Full Christina van Bengala (1686) & Raad van Justitie / Fiscaal Padang cases involving women/sexuality/miners
3. Fate of illegitimate/mixed children (mestiezen, mixtiezen, onechte/natuurlijke kinderen, weeskamer, diaconie, inlandse christenen)
Strictly tagged HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW (or KORPUS_CETAK).
"""
from __future__ import annotations

import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OBP_DIR = ROOT / "docs/HTR results VOC TXT"
TEST_DIR = ROOT / "docs/HTR results 1.04.02 Oost-Indische Testamenten TXT"
OUT_JSON = ROOT / "data/research/salido_slavinnen_children_rvj_deep.json"

SALIDO_MINE_RE = re.compile(r"\b(sillida\w*|salido\w*|zilida\w*|mijn\w*|bergwer[ck]\w*|chinco\w*|tambang)\b", re.I)
WESTKUST_RE = re.compile(r"\b(padang\w*|sillida\w*|salido\w*|zilida\w*|chinco\w*|westkust|westcust|priaman|baros|indrap[ou]+ra|adjerhadja)\b", re.I)
YEAR_RE = re.compile(r"\b(16[6789]\d|17[0-9]\d)\b")

SLAVIN_LABOR_RE = re.compile(
    r"\b(slavinne?\w*|vrouws?personen|vrouwen\s+en\s+kinderen|wijven|meijden|meisjes|kinderen\s+der\s+slaven|"
    r"kinderen\s+van\s+de\s+slaven|huisslav\w*|keuken|kook\w*|erts\s+dragen|water\s+dragen|wassen|rijst\s+stamp\w*)\b",
    re.I,
)
MESTIES_CHILD_RE = re.compile(
    r"\b(mesti[ce]z?\w*|mixti[ce]z?\w*|casti[ce]z?\w*|inlandse?\s+christen\w*|mardijker\w*|"
    r"weeskamer|weesmeester\w*|diacon\w*|armenhuis|opvoed\w*|onecht\w*|natuurlijk\w*\s+kind\w*|"
    r"bastaard\w*|geprocre[eë]erd|verwekt\s+bij|doop\w*|gedoopt)\b",
    re.I,
)
RVJ_WOMEN_RE = re.compile(
    r"\b(raad\s+van\s+justitie|fiscaal|fiscael|crimineele\s+rol\w*|sententie|geexecuteer\w*)\b",
    re.I,
)
WOMEN_CRIME_RE = re.compile(
    r"\b(christina\s+van\s+bengala|slavinne?\w*|vrouw\w*|bij[sz]it|concubin\w*|overspel|ontucht|"
    r"kindermoord|verkragt|verkracht|vleeschelijk|schaak|meijd|zwanger|swanger)\b",
    re.I,
)


def snip(txt: str, pos: int, r: int = 300) -> str:
    return re.sub(r"\s+", " ", txt[max(0, pos - r) : min(len(txt), pos + r)]).strip()


def infer_year(txt: str, hint: int | None = None) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(txt)]
    return Counter(ys).most_common(1)[0][0] if ys else hint


def main() -> None:
    slavin_salido = []
    mesties_children = []
    rvj_women = []
    christina_folios = []

    zips = sorted(
        zp for zp in OBP_DIR.glob("*.zip")
        if zp.stem.startswith("85") or zp.stem in {"7619", "7663", "8303", "8491", "8496", "8498", "8499", "9514"}
    )
    print(f"1. Scanning {len(zips)} Westkust OBP ZIPs...")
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
                    stem = Path(n).stem
                    yr = infer_year(txt, inv_y)

                    if re.search(r"christina\s+van\s+bengala", txt, re.I):
                        christina_folios.append({"year": yr, "folio": stem, "text": txt[:2000]})

                    # A. Slavinnen / vrouwen / kinderen in Salido mine context
                    if SALIDO_MINE_RE.search(txt) and SLAVIN_LABOR_RE.search(txt):
                        m = SLAVIN_LABOR_RE.search(txt)
                        s = snip(txt, m.start(), 300)
                        if SALIDO_MINE_RE.search(s):
                            slavin_salido.append({
                                "year": yr, "inv": inv, "folio": stem,
                                "term": m.group(0).lower(), "excerpt": s,
                            })

                    # B. Mestiezen / onechte kinderen / weeskamer / diaconie / inlandse christenen / doop in Westkust
                    if WESTKUST_RE.search(txt) and MESTIES_CHILD_RE.search(txt):
                        m = MESTIES_CHILD_RE.search(txt)
                        s = snip(txt, m.start(), 300)
                        mesties_children.append({
                            "year": yr, "inv": inv, "folio": stem,
                            "term": m.group(0).lower(), "excerpt": s,
                        })

                    # C. Raad van Justitie / Fiscaal cases involving women / slavin / moral crimes
                    if WESTKUST_RE.search(txt) and RVJ_WOMEN_RE.search(txt) and WOMEN_CRIME_RE.search(txt):
                        m = WOMEN_CRIME_RE.search(txt)
                        s = snip(txt, m.start(), 320)
                        if RVJ_WOMEN_RE.search(s):
                            rvj_women.append({
                                "year": yr, "inv": inv, "folio": stem,
                                "term": m.group(0).lower(), "excerpt": s,
                            })
        except zipfile.BadZipFile:
            continue

    # 2. Scan Testamenten for Westkust mestiezen / onechte / natuurlijke kinderen / weeskamer / diaconie
    test_children = []
    if TEST_DIR.exists():
        print("2. Scanning 51 Testamenten ZIPs for Westkust mixed/natural children & weeskamer/diaconie...")
        for zp in sorted(TEST_DIR.glob("*.zip")):
            try:
                with zipfile.ZipFile(zp) as zf:
                    for n in sorted(zf.namelist()):
                        if not n.endswith(".txt"):
                            continue
                        txt = zf.read(n).decode("utf-8", errors="replace")
                        if WESTKUST_RE.search(txt) and re.search(
                            r"\b(onecht\w*|natuurlijk\w*\s+kind\w*|geprocre[eë]erd|verwekt\s+bij|mesti[ce]z?\w*|mixti[ce]z?\w*|diacon\w*|gedoopt)\b",
                            txt, re.I
                        ):
                            m = re.search(
                                r"\b(onecht\w*|natuurlijk\w*\s+kind\w*|geprocre[eë]erd|verwekt\s+bij|mesti[ce]z?\w*|mixti[ce]z?\w*|diacon\w*|gedoopt)\b",
                                txt, re.I
                            )
                            test_children.append({
                                "year": infer_year(txt),
                                "folio": Path(n).stem,
                                "term": m.group(0).lower(),
                                "excerpt": snip(txt, m.start(), 320),
                            })
            except zipfile.BadZipFile:
                continue

    out = {
        "christina_folios_count": len(christina_folios),
        "slavin_salido_count": len(slavin_salido),
        "slavin_salido_terms": Counter(x["term"] for x in slavin_salido).most_common(15),
        "mesties_children_obp_count": len(mesties_children),
        "mesties_children_terms": Counter(x["term"] for x in mesties_children).most_common(20),
        "testamenten_children_count": len(test_children),
        "rvj_women_count": len(rvj_women),
        "christina_folios": christina_folios,
        "slavin_salido_sample": slavin_salido[:35],
        "mesties_children_sample": mesties_children[:40],
        "testamenten_children_sample": test_children[:30],
        "rvj_women_sample": rvj_women[:30],
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        k: out[k] for k in (
            "christina_folios_count", "slavin_salido_count", "slavin_salido_terms",
            "mesties_children_obp_count", "mesties_children_terms",
            "testamenten_children_count", "rvj_women_count"
        )
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
