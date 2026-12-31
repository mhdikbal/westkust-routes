#!/usr/bin/env python3
"""Mine Commodity Inflows (Aanvoer) & Outflows (Afvoer) for Cingkuk (Chinco) & Salido (Sillida), 1670–1781.
Sources:
  1. Printed VOC corpora (DR 1670-1682, GM 3-12, CD) -> KORPUS_CETAK
  2. Existing verified salido_dr_ship_cargoes.csv -> KORPUS_CETAK
  3. Westkust HTR OBP ZIPs (inv. 7619-7620, 8489-8585) -> HTR_UNCHECKED / SPACY_CANDIDATE_PENDING_REVIEW
Uses isolated .venv-nlp spaCy (nl_core_news_lg).
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DR_DIR = ROOT / "docs/DR"
GM_DIR = ROOT / "docs/GM"
CD_DIR = ROOT / "docs/CD"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
DR_CARGO_CSV = ROOT / "data/research/enclosure_salido/salido_dr_ship_cargoes.csv"

OUT_JSON = ROOT / "data/research/salido_cingkuk_commodity_flows_1670_1781.json"
OUT_CSV = ROOT / "data/research/salido_cingkuk_commodity_flows_1670_1781.csv"

YEAR_RE = re.compile(r"\b(16[789]\d|17[0-8]\d)\b")
CINGKUK_RE = re.compile(r"\b(poeloe?\s+chinco|p\.?lo\s+chinco|chinco\w*|chingco\w*|cingkuk|tjingko\w*|sinco)\b", re.I)
SALIDO_RE = re.compile(r"\b(sillida\w*|salido\w*|zilida\w*|goudmijn\w*|sillidase)\b", re.I)

INFLOW_RE = re.compile(
    r"\b(aanvoer\w*|aangebragt|aangebrach\w*|overgebragt|toegezonden|toegesonden|verzonden\s+naar|"
    r"gesonden\s+na\w*|naar\s+(?:sillida|salido|chinco|poeloe?\s+chinco)|"
    r"na\s+(?:sillida|salido|chinco|p\.?lo\s+chinco)|"
    r"geëischt|geeijst|eis\s+van|provisie\w*|rantsoen\w*|randsoen\w*|voorraad|behoeften|"
    r"ontvangen\s+(?:van\s+batavia|van\s+padang)|gelost|uitgeladen|aangekomen\s+(?:van|tot)\s+(?:chinco|sillida))\b",
    re.I,
)
OUTFLOW_RE = re.compile(
    r"\b(afvoer\w*|afgescheept|afgesonden|afgezonden|retour\w*|uitvoer\w*|"
    r"van\s+(?:sillida|salido|chinco|poeloe?\s+chinco|p\.?lo\s+chinco)\s+(?:naar|na|aangebragt|gezonden|gesonden|ontvangen|gekomen)|"
    r"opgezonden|opgesonden|ingescheept|ingeladen|geladen\s+met|"
    r"geproduceer\w*|gewonnen|uit\s+de\s+mijn|mijner\w*\s+erts|leverantie|gelevert|"
    r"vervoerd\s+naar|geëvacueerd|overgevoerd)\b",
    re.I,
)

COMMODITY_PATTERNS: dict[str, re.Pattern[str]] = {
    "BIJIH_EMAS_PERAK": re.compile(
        r"\b(gouderts\w*|zilvererts\w*|silvererts\w*|bergstof\w*|stofgoud|goudt?|goud\b|zilver|silver|erts\w*|mineraal\w*|amalgam\w*)\b",
        re.I,
    ),
    "LADA_HASIL_HUTAN": re.compile(
        r"\b(peper\w*|zwarte\s+peper|witte\s+peper|benzo[eë]\w*|benjuin\w*|kamfer|campher|camphor|"
        r"kapas|cattoen|katoen|wasch|bijenwas|rotan|rottings|harst|damar)\b",
        re.I,
    ),
    "GARAM_KAIN": re.compile(
        r"\b(zout\b|sout\b|zoutpakhuis|kleeden|cleeden|lijnwaden|lywaaten|guinees\w*|salempouris|"
        r"baftas?|chitsen|sitsen|mouris|parcallen|betilles|zijde|doeken|sarassen|kambaijen)\b",
        re.I,
    ),
    "PANGAN_RANSUM": re.compile(
        r"\b(rijst|rijs\b|padi[ej]?|arak|arrak|spek|speck|vleesch|vlees|zoutvleesch|boter|"
        r"olie|olij|suiker|suijker|wijn|bier|azijn|provisie\w*|vivres|rantsoen\w*|randsoen\w*)\b",
        re.I,
    ),
    "LOGISTIK_TAMBANG_SENJATA": re.compile(
        r"\b(ijzer|yser|staal|stael|buskruid|buskruit|kruijt|kwikzilver|quiksilver|lood|loot|"
        r"steenkolen|kolen|houtskool|timmerhout|planken|gereedschap\w*|spijkers|spykers|"
        r"touwwerk|teer|pek|zeildoek|snaphanen|musquetten|kogels|koper|tin\b|zwavel)\b",
        re.I,
    ),
    "UANG_CONTANTEN": re.compile(
        r"\b(contanten|contant\s+geld|spaanse?\s+realen|realen\s+van\s+agten|dukaat\w*|ducat\w*|"
        r"rijksdaalders?|rds\.?|paijement|kopergeld|goude?\s+ropijen|ropijen|gulden\w*)\b",
        re.I,
    ),
    "BUDAK_TENAGA_KERJA": re.compile(
        r"\b(slaven|slaaven|slavinnen|lijfeigen\w*|lyfeigen\w*|mijnwer[ck]\w*|bergwer[ck]\w*)\b",
        re.I,
    ),
}

QTY_RE = re.compile(
    r"(?:ƒ|f\.?|fl\.?)\s*\d[\d\.,]{1,12}|"
    r"\b\d[\d\.,]{0,8}\s*(?:last(?:en)?|pik[ou]l(?:s|en)?|picol(?:s|en)?|pond(?:en)?|℔|lb\.?|"
    r"pak(?:ken)?|kas(?:sen|ten)?|kist(?:en)?|baal|balen|vat(?:en)?|legger(?:s)?|kan(?:nen)?|"
    r"thail(?:s|en)?|tael(?:s|en)?|maas|mark(?:en)?|rds\.?|rijksdaalder(?:s)?|real(?:en)?|"
    r"ropij(?:en)?|stux|stukken|koppen|slaven|slaaven|lijfeigen\w*|bhaer|bahar(?:en)?|coyangs?)\b",
    re.I,
)

SHIP_RE = re.compile(
    r"\b(?:schip|jagt|jacht|fluijt|fluit|chaloup|sloep|bark|pantjalang|brigantijn|hoeker|galjoot|vaartuig)\s+"
    r"(?:de\s+|het\s+|den\s+)?([A-Z][a-zA-Z\-'’]+(?:\s+[A-Z][a-zA-Z\-'’]+)?)",
)


def classify_post(text: str) -> str | None:
    has_c = bool(CINGKUK_RE.search(text))
    has_s = bool(SALIDO_RE.search(text))
    if has_c and has_s:
        return "CINGKUK_SALIDO"
    if has_c:
        return "CINGKUK"
    if has_s:
        return "SALIDO"
    return None


def classify_direction(text: str, categories: list[str]) -> str | None:
    in_hits = len(INFLOW_RE.findall(text))
    out_hits = len(OUTFLOW_RE.findall(text))
    if in_hits > 0 and out_hits > 0:
        return "DUA_ARAH"
    if in_hits > 0:
        return "MASUK"
    if out_hits > 0:
        return "KELUAR"
    # Fallback heuristic ONLY if explicit cargo quantities exist with clear structural commodity
    if QTY_RE.search(text):
        has_extract = any(c in ("BIJIH_EMAS_PERAK", "LADA_HASIL_HUTAN") for c in categories)
        has_supply = any(
            c in ("GARAM_KAIN", "PANGAN_RANSUM", "LOGISTIK_TAMBANG_SENJATA", "UANG_CONTANTEN")
            for c in categories
        )
        if has_extract and has_supply:
            return "DUA_ARAH"
        if has_extract:
            return "KELUAR"
        if has_supply:
            return "MASUK"
    return None


def extract_categories(text: str) -> list[str]:
    cats = []
    for cat, pat in COMMODITY_PATTERNS.items():
        if pat.search(text):
            cats.append(cat)
    return cats


def extract_quantities(text: str) -> list[str]:
    seen = []
    for m in QTY_RE.finditer(text):
        q = re.sub(r"\s+", " ", m.group(0)).strip()
        if q not in seen:
            seen.append(q)
        if len(seen) >= 8:
            break
    return seen


def extract_ships(text: str) -> list[str]:
    ships = []
    for m in SHIP_RE.finditer(text):
        s = m.group(1).strip()
        if len(s) >= 3 and s not in ships:
            ships.append(s)
        if len(ships) >= 4:
            break
    return ships


def load_existing_dr_cargoes() -> list[dict]:
    records = []
    if not DR_CARGO_CSV.exists():
        return records
    with DR_CARGO_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row.get("year") or 0)
            blob = " ".join([
                row.get("origin", ""),
                row.get("destination", ""),
                row.get("cargo_items_summary", ""),
                row.get("verbatim_quote", ""),
            ])
            post = classify_post(blob) or "SALIDO"
            cat_raw = row.get("manifest_category", "")
            if cat_raw == "WESTKUST_EXTRACTION_CARGO":
                direction = "KELUAR"
            elif cat_raw in ("SLAVE_IN_CARGO", "SLAVE_PROCUREMENT_CARGO"):
                direction = "MASUK"
            else:
                direction = classify_direction(blob, extract_categories(blob)) or "MASUK"
            cats = extract_categories(blob)
            if not cats:
                cats = ["BUDAK_TENAGA_KERJA"] if "SLAVE" in cat_raw else ["BIJIH_EMAS_PERAK"]
            qtys = extract_quantities(blob)
            if row.get("cargo_value_raw"):
                qtys = [row["cargo_value_raw"]] + [q for q in qtys if q != row["cargo_value_raw"]]
            records.append({
                "flow_id": f"DR-CARGO-{row.get('manifest_id', len(records)+1)}",
                "year": yr,
                "post": post,
                "direction": direction,
                "categories": cats,
                "primary_category": cats[0],
                "quantities": qtys[:6],
                "ships": [row.get("ship_name", "")] if row.get("ship_name") else [],
                "source_corpus": "DR_SHIP_MANIFEST",
                "source_ref": f"{row.get('source_file', '')} L{row.get('line_start', '')}-{row.get('line_end', '')}",
                "epistemic_status": "KORPUS_CETAK",
                "summary": f"{row.get('ship_name', 'Kapal')} ({row.get('origin', '')} → {row.get('destination', '')}): {row.get('cargo_items_summary', '')[:220]}",
                "snippet": (row.get("verbatim_quote") or row.get("cargo_items_summary") or "")[:500],
            })
    return records


def mine_printed_corpora() -> list[dict]:
    records = []
    sources: list[tuple[str, Path]] = []
    if DR_DIR.exists():
        for fp in sorted(DR_DIR.glob("DR16[78]*.md")):
            sources.append(("DR", fp))
    if GM_DIR.exists():
        for fp in sorted(GM_DIR.glob("GeneraleMissiven_*.md")):
            m = re.search(r"(\d+)", fp.stem)
            if m and 3 <= int(m.group(1)) <= 13:
                sources.append(("GM", fp))
    if CD_DIR.exists():
        for fp in sorted(CD_DIR.glob("*.md")):
            sources.append(("CD", fp))

    idx = 0
    for corpus, fp in sources:
        txt = fp.read_text(encoding="utf-8", errors="replace")
        fname_years = [int(y) for y in YEAR_RE.findall(fp.name)]
        cur_yr = fname_years[0] if fname_years else 0
        offset = 0
        for para in re.split(r"\n\s*\n", txt):
            p_clean = re.sub(r"\s+", " ", para).strip()
            line_no = txt.count("\n", 0, offset) + 1
            offset += len(para) + 2
            ym = YEAR_RE.search(p_clean)
            if ym and 1670 <= int(ym.group(1)) <= 1785:
                cur_yr = int(ym.group(1))
            if cur_yr < 1670 or len(p_clean) < 60:
                continue
            post = classify_post(p_clean)
            if not post:
                continue
            cats = extract_categories(p_clean)
            if not cats:
                continue
            qtys = extract_quantities(p_clean)
            # Require either explicit flow verb or explicit quantitative cargo
            if not (INFLOW_RE.search(p_clean) or OUTFLOW_RE.search(p_clean) or qtys):
                continue
            direction = classify_direction(p_clean, cats)
            if not direction:
                continue
            idx += 1
            records.append({
                "flow_id": f"{corpus}-FLOW-{idx:04d}",
                "year": cur_yr,
                "post": post,
                "direction": direction,
                "categories": cats,
                "primary_category": cats[0],
                "quantities": qtys,
                "ships": extract_ships(p_clean),
                "source_corpus": corpus,
                "source_ref": f"{fp.name}:L{line_no}",
                "epistemic_status": "KORPUS_CETAK",
                "summary": p_clean[:240] + ("…" if len(p_clean) > 240 else ""),
                "snippet": p_clean[:550],
            })
    return records


def mine_htr_zips() -> list[dict]:
    records = []
    if not HTR_ZIP_DIR.exists():
        return records
    target_zips = []
    for zp in sorted(HTR_ZIP_DIR.glob("*.zip")):
        m = re.search(r"(\d{4})", zp.name)
        if not m:
            continue
        inv = int(m.group(1))
        if inv in (7619, 7620) or (8489 <= inv <= 8585):
            target_zips.append((inv, zp))

    idx = 0
    for inv, zp in target_zips:
        with zipfile.ZipFile(zp, "r") as zf:
            names = sorted(n for n in zf.namelist() if n.endswith(".txt"))
            # Infer inventory year from first few folios
            inv_years = Counter()
            for n in names[:20]:
                raw = zf.read(n).decode("utf-8", errors="replace")
                for y in YEAR_RE.findall(raw[:1200]):
                    yi = int(y)
                    if 1670 <= yi <= 1785:
                        inv_years[yi] += 1
            fallback_yr = inv_years.most_common(1)[0][0] if inv_years else 0

            for n in names:
                raw = zf.read(n).decode("utf-8", errors="replace")
                post = classify_post(raw)
                if not post:
                    continue
                cats = extract_categories(raw)
                if not cats:
                    continue
                qtys = extract_quantities(raw)
                has_verb = bool(INFLOW_RE.search(raw) or OUTFLOW_RE.search(raw))
                # High-signal threshold for HTR: must have explicit quantity AND flow verb (or >=2 quantities)
                if not ((has_verb and len(qtys) >= 1) or len(qtys) >= 2):
                    continue
                direction = classify_direction(raw, cats)
                if not direction:
                    continue
                ym = YEAR_RE.search(raw[:1500])
                yr = int(ym.group(1)) if ym and 1670 <= int(ym.group(1)) <= 1785 else fallback_yr
                if yr < 1670:
                    continue
                scan_m = re.search(r"(\d{4})\.txt$", n)
                scan = scan_m.group(1) if scan_m else Path(n).stem
                # Extract tightest context window around first place match
                pm = CINGKUK_RE.search(raw) or SALIDO_RE.search(raw)
                start = max(0, (pm.start() if pm else 0) - 180)
                snippet = re.sub(r"\s+", " ", raw[start : start + 560]).strip()
                idx += 1
                records.append({
                    "flow_id": f"HTR-FLOW-{idx:04d}",
                    "year": yr,
                    "post": post,
                    "direction": direction,
                    "categories": cats,
                    "primary_category": cats[0],
                    "quantities": qtys[:6],
                    "ships": extract_ships(raw),
                    "source_corpus": "HTR_OBP",
                    "source_ref": f"NA {inv}_{scan}",
                    "epistemic_status": "HTR_UNCHECKED",
                    "summary": snippet[:240] + ("…" if len(snippet) > 240 else ""),
                    "snippet": snippet,
                })
    return records


def main() -> None:
    dr_cargoes = load_existing_dr_cargoes()
    printed = mine_printed_corpora()
    htr = mine_htr_zips()

    all_records = dr_cargoes + printed + htr
    all_records.sort(key=lambda r: (r["year"], r["source_corpus"], r["flow_id"]))

    by_post = Counter(r["post"] for r in all_records)
    by_dir = Counter(r["direction"] for r in all_records)
    by_status = Counter(r["epistemic_status"] for r in all_records)
    by_cat_dir: dict[str, Counter[str]] = defaultdict(Counter)
    by_post_dir: dict[str, Counter[str]] = defaultdict(Counter)
    by_decade_dir: dict[str, Counter[str]] = defaultdict(Counter)

    for r in all_records:
        dec = f"{(r['year'] // 10) * 10}s" if r["year"] else "unknown"
        by_post_dir[r["post"]][r["direction"]] += 1
        by_decade_dir[dec][r["direction"]] += 1
        for c in r["categories"]:
            by_cat_dir[c][r["direction"]] += 1

    payload = {
        "meta": {
            "title": "Arus Barang Masuk & Keluar Cingkuk–Salido (1670–1781)",
            "total_records": len(all_records),
            "by_post": dict(by_post),
            "by_direction": dict(by_dir),
            "by_epistemic_status": dict(by_status),
            "by_post_direction": {k: dict(v) for k, v in by_post_dir.items()},
            "by_category_direction": {k: dict(v) for k, v in by_cat_dir.items()},
            "by_decade_direction": {k: dict(v) for k, v in sorted(by_decade_dir.items())},
            "epistemic_note": "Korpus Cetak (DR/GM/CD) dan HTR_UNCHECKED dipisahkan secara ketat; satuan dan nilai asli dipertahankan tanpa konversi sepihak.",
        },
        "records": all_records,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "flow_id", "year", "post", "direction", "primary_category", "categories",
            "quantities", "ships", "source_corpus", "source_ref", "epistemic_status", "summary",
        ])
        for r in all_records:
            w.writerow([
                r["flow_id"], r["year"], r["post"], r["direction"], r["primary_category"],
                "|".join(r["categories"]), " ; ".join(r["quantities"]), " ; ".join(r["ships"]),
                r["source_corpus"], r["source_ref"], r["epistemic_status"], r["summary"],
            ])

    print(f"Total commodity flow records: {len(all_records)}")
    print("By post:", dict(by_post))
    print("By direction:", dict(by_dir))
    print("By epistemic:", dict(by_status))
    print("By category x direction:")
    for k, v in sorted(by_cat_dir.items()):
        print(f"  {k}: {dict(v)}")


if __name__ == "__main__":
    main()
