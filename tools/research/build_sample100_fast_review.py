#!/usr/bin/env python3
"""Computer-assisted pre-triage & full-context concordance builder for Precision@100 human review."""
from __future__ import annotations

import csv
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REVIEW_DIR = ROOT / "data/research/review"
SAMPLE_CSV = REVIEW_DIR / "adjudication_triplets_commodities_sample100.csv"
TRIPLETS_CSV = ROOT / "data/research/spacy_westkust_full_triplets.csv"
COMMODITIES_CSV = ROOT / "data/research/spacy_westkust_full_commodities.csv"
PLACES_JSON = ROOT / "data/research/place_registry/westkust_places_v2.json"
HTR_ZIP_DIR = ROOT / "docs/HTR results VOC TXT"
HTR_EXT_DIR = ROOT / "data/research/htr_extracts"

OUT_TXT = REVIEW_DIR / "sample100_fast_review.txt"
OUT_JSON = REVIEW_DIR / "sample100_pretriage_summary.json"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|pasti|proves|proved|definitively|conclusively)\b",
    re.I,
)

SHIP_RE = re.compile(
    r"\b(chialo[eu]p|schip|jacht|jaght|pant[sj]+all?angh?|vaartu[ijy]+g|galjoot|bark|fregat|sloep|boot|hoeker|brigantijn)\b",
    re.I,
)
SIG_BOILERPLATE_RE = re.compile(
    r"(was geteekent|in margine|onderstond|lagerstond|uw hoog edelens|accordeert|gesw:\s*clercq|zeer gehoor)",
    re.I,
)
NEG_PREVENT_RE = re.compile(
    r"\b(geen\w*\s+(?:oorlog|veranderingen|morshandel|troubles)|zonder\s+(?:oorlog|morshandel)|"
    r"tot\s+pre[„\s]*ventie\s+van|voor\s+altoos\s+en\s+eeuwig|niet\s+verwoest|buiten\s+oorlog)\b",
    re.I,
)
DATE_MARKER_RE = re.compile(
    r"\b(dato|den\s+\d|a[=:]?o\s+\d|januarij|februarij|maart|april|meij|maij|junij|julij|augustus|augustij|"
    r"september|7ber|october|8ber|november|9ber|december|xber|folio|articul|§)\b",
    re.I,
)
COMMODITY_WORDS_RE = re.compile(
    r"\b(peper|zwarte\s+peper|swarte\s+peper|witte\s+peper|goud|gout|zout|sout|wax|wasch|"
    r"ben[zs][ou]+[ij]?n|camphur|campher|rijs|rijst|kleden|kleeden|cleeden|lijwaden|"
    r"thin|tin|ijser|suijker|slaven|slavin|opium|ampioen|mineraal|erts|gommen)\b",
    re.I,
)


def assert_clean(text: str) -> None:
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")
    if re.search(r'"CONFIRMED"', text):
        raise ValueError('Forbidden status value "CONFIRMED" detected')


def build_entity_alias_map() -> dict[str, list[str]]:
    alias_map: dict[str, list[str]] = {
        "VOC": ["E. Comp", "EComp", "Comp:e", "Comp=", "Compagnie", "Comp:", "s'EComp", "'s Comp", "d'E: Comp", "onsen", "onse"],
        "Padang": ["Padang", "Padangh", "Padangse"],
        "Pagaruyung / Pedalaman Minangkabau": ["Pagaruyung", "Paggeroejong", "Manicabo", "Manicabers", "Manicabose", "Minangcabo", "Maningcabo", "Manigcabo"],
        "Banda Sapuluah (Sepuluh Bandar)": ["Sapoelo", "Sapoeloe", "Sapuluboa", "Bandhaars", "bandhaer"],
        "Pulau Cingkuk": ["Poulo Chinco", "Poelo Chinko", "Chinco", "Chinko", "Cingkuk"],
        "Batang Kapas": ["Batang Capas", "Batang Cappe", "Batang Kapas", "Battang Capas"],
        "Koto Tangah": ["Cotta Tangah", "Cottatenga", "Cotta Tinga", "Koto Tangah"],
        "Koto Gadang": ["Cotta Gadang", "Cota Gadang", "Cotta"],
        "Salido": ["Sillida", "Zilida", "Silida", "Salida", "Salido"],
        "Ulakan": ["Oulaccan", "Oulacan", "Oulacvan", "Oulaskang", "Ulakan"],
        "Pariaman": ["Priaman", "Poriaman", "Priamang", "Pariaman"],
        "Indrapura": ["Indrapoura", "Indrapoera", "Jndrapoura", "Jntrapoura", "Judrapoera", "Indopuro"],
        "Air Haji": ["Adjerhadja", "Adjarhadja", "Aijerhadje", "Ayer Hadje", "Air Haji"],
        "Tarusan": ["Troussang", "Troessang", "Troussing", "Trouffang", "Trousjang", "Tarusan"],
        "Surantiah": ["Siranti", "Sirantih", "Ziranti", "Pirantie", "Sorantij", "Surantiah"],
        "Sungai Pagu": ["Songy Pagou", "Songij Pago", "Soengi Pagoe", "Zongipago", "Sungai Pagu"],
        "Baros": ["Baros", "Barus", "Barosche"],
        "Natal": ["Nattar", "Natter", "Natal"],
        "Singkil": ["Chincol", "Singkel", "Sinkel", "Singkil"],
        "Malaka": ["Malacca", "Malakka", "Malaka"],
        "Engeland / EIC": ["Engelschen", "Engelsen", "Engelsche", "Engelse", "Engels", "Bencoolen", "Bencalis"],
    }
    if PLACES_JSON.is_file():
        reg = json.loads(PLACES_JSON.read_text(encoding="utf-8"))
        for p in reg.get("places", []):
            canon = str(p.get("canonical_label", "")).strip()
            if not canon:
                continue
            vars_list = [canon] + [str(v).strip(" ?") for v in p.get("source_variants", []) if str(v).strip(" ?")]
            existing = alias_map.setdefault(canon, [])
            low_set = {x.lower() for x in existing}
            for v in vars_list:
                if len(v) >= 4 and v.lower() not in low_set:
                    existing.append(v)
                    low_set.add(v.lower())
    return alias_map


class FolioLoader:
    def __init__(self) -> None:
        self._zips: dict[str, zipfile.ZipFile] = {}
        self._member_idx: dict[str, dict[str, str]] = {}

    def close(self) -> None:
        for zf in self._zips.values():
            zf.close()
        self._zips.clear()

    def get_text(self, folio_name: str) -> str:
        m = re.search(r"_(\d{4,5})_(\d{4})\.txt$", folio_name)
        if m:
            inv, scan = m.group(1), m.group(2)
            zp = HTR_ZIP_DIR / f"{inv}.zip"
            if zp.is_file():
                if inv not in self._zips:
                    zf = zipfile.ZipFile(zp, "r")
                    self._zips[inv] = zf
                    idx: dict[str, str] = {}
                    for mem in zf.namelist():
                        if mem.endswith(".txt"):
                            base = mem.replace("\\", "/").split("/")[-1]
                            idx[base] = mem
                    self._member_idx[inv] = idx
                mem = self._member_idx[inv].get(folio_name)
                if not mem:
                    suffix = f"_{inv}_{scan}.txt"
                    mem = next((v for k, v in self._member_idx[inv].items() if k.endswith(suffix)), None)
                if mem:
                    return self._zips[inv].read(mem).decode("utf-8", errors="ignore")
        ext = HTR_EXT_DIR / folio_name
        if ext.is_file():
            lines = [ln.split("\t", 1)[-1] for ln in ext.read_text(encoding="utf-8", errors="ignore").splitlines() if not ln.startswith("#")]
            return "\n".join(lines)
        return ""


def flatten_text(raw: str) -> str:
    # Join broken HTR line hyphens gently while preserving word spacing
    s = re.sub(r"[„=]\s*\n\s*[„=]?", "", raw)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def find_anchor_span(flat_text: str, snippet: str, fallback_terms: list[str]) -> tuple[int, int]:
    low = flat_text.lower()
    snip_clean = re.sub(r"\s+", " ", re.sub(r"[„\s]+", " ", snippet)).strip()
    for chunk_len in (40, 25, 16):
        probe = snip_clean[:chunk_len].strip().lower()
        if len(probe) >= 10:
            idx = low.find(probe)
            if idx != -1:
                return idx, min(len(flat_text), idx + max(len(snip_clean), 80))
    for term in fallback_terms:
        t = term.strip().lower()
        if not t:
            continue
        idx = low.find(t)
        if idx != -1:
            return idx, min(len(flat_text), idx + len(t))
    return 0, min(len(flat_text), 200)


def build_entity_regex(entity_label: str, alias_map: dict[str, list[str]]) -> re.Pattern[str] | None:
    terms: list[str] = []
    if entity_label in alias_map:
        terms.extend(alias_map[entity_label])
    else:
        for k, vals in alias_map.items():
            if k.lower() in entity_label.lower() or entity_label.lower() in k.lower():
                terms.extend(vals)
        base = re.sub(r"\s*\(.*?\)", "", entity_label).strip()
        if len(base) >= 3:
            terms.append(base)
    dedup = sorted({t for t in terms if len(t) >= 3}, key=len, reverse=True)
    if not dedup:
        return None
    escaped = "|".join(re.escape(t) for t in dedup)
    return re.compile(rf"(?<!\w)(?:{escaped})(?!\w)", re.I)


def highlight_window(win: str, ent_patterns: list[re.Pattern[str]], focus_terms: list[str]) -> str:
    marks: list[tuple[int, int, str]] = []
    for pat in ent_patterns:
        for m in pat.finditer(win):
            marks.append((m.start(), m.end(), "ENT"))
    for ft in focus_terms:
        t = ft.strip()
        if len(t) < 2:
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(t)}(?!\w)", win, re.I):
            marks.append((m.start(), m.end(), "FOC"))

    # Keep non-overlapping spans (prefer FOC over ENT cleanly)
    marks.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    chosen: list[tuple[int, int, str]] = []
    last_end = -1
    for st, en, kind in marks:
        if st < last_end:
            continue
        chosen.append((st, en, kind))
        last_end = en

    out: list[str] = []
    cur = 0
    for st, en, kind in chosen:
        out.append(win[cur:st])
        inner = win[st:en]
        out.append(f"[[{inner}]]" if kind == "FOC" else f"<<{inner}>>")
        cur = en
    out.append(win[cur:])
    return "".join(out)


def triage_triplet(
    row: dict[str, str],
    meta: dict[str, str],
    flat_text: str,
    alias_map: dict[str, list[str]],
) -> dict[str, Any]:
    ent_a = meta.get("entity_a", "")
    ent_b = meta.get("entity_b", "")
    trig = meta.get("action_trigger", "")
    pat_a = build_entity_regex(ent_a, alias_map)
    pat_b = build_entity_regex(ent_b, alias_map)

    a_start, a_end = find_anchor_span(flat_text, row["sentence_snippet"], [trig, ent_a, ent_b])
    trig_re = re.compile(rf"\b{re.escape(trig)}\b", re.I) if trig else None
    trig_m = trig_re.search(flat_text, max(0, a_start - 150), min(len(flat_text), a_end + 350)) if trig_re else None
    if trig_m is None and trig_re is not None:
        # Run-on HTR sentences: search further down the folio after the matched sentence start
        all_trigs = list(trig_re.finditer(flat_text, max(0, a_start - 80)))
        if not all_trigs:
            all_trigs = list(trig_re.finditer(flat_text))
        best_tm = all_trigs[0] if all_trigs else None
        best_score = -1
        for cand in all_trigs:
            sub = flat_text[max(0, cand.start() - 260):min(len(flat_text), cand.end() + 260)]
            sc = int(bool(pat_a and pat_a.search(sub))) + int(bool(pat_b and pat_b.search(sub)))
            if sc > best_score:
                best_score = sc
                best_tm = cand
                if sc == 2:
                    break
        trig_m = best_tm
    center = trig_m.start() if trig_m else (a_start + a_end) // 2

    w_start = max(0, center - 260)
    w_end = min(len(flat_text), center + 260)
    win = flat_text[w_start:w_end]

    matches_a = list(pat_a.finditer(win)) if pat_a else []
    matches_b = list(pat_b.finditer(win)) if pat_b else []

    anomalies: list[str] = []
    err_type = ""

    # 1. Ship-name false positive check (e.g. "Chialoup Padang")
    for m in matches_a + matches_b:
        pre = win[max(0, m.start() - 28):m.start()]
        if SHIP_RE.search(pre):
            anomalies.append("SHIP_NAME_ENTITY")
            err_type = "SHIP_NAME_FALSE_POSITIVE"
            break

    # 2. Boilerplate letter closing / administrative signature
    if SIG_BOILERPLATE_RE.search(win) and len(trig or "") > 0:
        trig_pos = win.lower().find(trig.lower())
        sig_m = SIG_BOILERPLATE_RE.search(win)
        if sig_m and (trig_pos == -1 or abs(trig_pos - sig_m.start()) < 140):
            anomalies.append("SIGNATURE_OR_BOILERPLATE")
            err_type = err_type or "BOILERPLATE_CONTEXT"

    # 3. Negated or treaty-prevention formula
    if trig_m:
        local_clause = win[max(0, win.lower().find(trig.lower()) - 45):min(len(win), win.lower().find(trig.lower()) + 65)]
        if NEG_PREVENT_RE.search(local_clause):
            anomalies.append("NEGATED_OR_PREVENTIVE_CLAUSE")
            err_type = err_type or "NEGATION_OR_PREVENTIVE_CLAUSE"

    # 4. Entity presence & distance around trigger
    min_span_dist = 999
    if matches_a and matches_b:
        for ma in matches_a:
            for mb in matches_b:
                d = abs(ma.start() - mb.start())
                if d < min_span_dist:
                    min_span_dist = d
    elif not matches_a or not matches_b:
        anomalies.append("ENTITY_ABSENT_FROM_WINDOW")
        err_type = err_type or "CROSS_SENTENCE_OR_MISSING_ENTITY"

    if anomalies:
        bucket = "KERANJANG_B_LIKELY_FP"
        saran = "FALSE_POSITIVE"
        reason = ", ".join(anomalies)
    elif min_span_dist <= 220 and trig_m is not None:
        bucket = "KERANJANG_A_LIKELY_TP"
        saran = "TRUE_POSITIVE"
        reason = f"Kedua entitas & pemicu '{trig}' berada dalam rentang {min_span_dist} kar. tanpa anomali kapal/negasi"
    else:
        bucket = "KERANJANG_C_NEEDS_REVIEW"
        saran = "NEEDS_HUMAN_CHECK"
        reason = f"Rentang entitas={min_span_dist} kar. atau perlu verifikasi arah/relasi '{trig}'"

    patterns = [p for p in (pat_a, pat_b) if p is not None]
    hl = highlight_window(win, patterns, [trig] if trig else [])
    prefix = "..." if w_start > 0 else ""
    suffix = "..." if w_end < len(flat_text) else ""
    return {
        "bucket": bucket,
        "saran": saran,
        "err_type": err_type,
        "reason": reason,
        "context": f"{prefix}{hl}{suffix}",
    }


def _qty_variants(qty: str) -> list[str]:
    v = [qty]
    frac_map = {"½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅓": " 1/3", "⅔": " 2/3", "⅕": " 1/5", "⅜": " 3/8"}
    alt = qty
    for uf, ascii_f in frac_map.items():
        alt = alt.replace(uf, ascii_f)
    if alt != qty:
        v.append(alt.strip())
    return sorted({x for x in v if x}, key=len, reverse=True)


def triage_commodity(
    row: dict[str, str],
    meta: dict[str, str],
    flat_text: str,
    alias_map: dict[str, list[str]],
) -> dict[str, Any]:
    qty = meta.get("quantity_raw", "").strip()
    unit = meta.get("unit", "").strip()
    comm = meta.get("commodity", "").strip()
    polity = meta.get("polity_loc", "").strip()

    pat_pol = build_entity_regex(polity, alias_map) if polity and polity != "UNSPECIFIED_IN_SENTENCE" else None
    a_start, a_end = find_anchor_span(flat_text, row["sentence_snippet"], [f"{qty} {unit}".strip(), unit, qty, comm])

    q_alts = _qty_variants(qty)
    q_regex = re.compile(rf"(?<!\d)(?:{'|'.join(re.escape(x) for x in q_alts)})(?!\d)", re.I) if q_alts else None
    u_base = re.sub(r"[=:\.,]+$", "", unit)
    q_pat = q_regex.search(flat_text, max(0, a_start - 80), min(len(flat_text), a_end + 260)) if q_regex else None
    if q_pat is None and q_regex is not None:
        all_qs = list(q_regex.finditer(flat_text, max(0, a_start - 80)))
        if not all_qs:
            all_qs = list(q_regex.finditer(flat_text))
        best_qm = all_qs[0] if all_qs else None
        best_sc = -1
        for cand in all_qs:
            sub = flat_text[max(0, cand.start() - 60):min(len(flat_text), cand.end() + 80)]
            sc = int(bool(u_base and re.search(re.escape(u_base), sub, re.I))) + int(bool(comm and re.search(re.escape(comm), sub, re.I)))
            if sc > best_sc:
                best_sc = sc
                best_qm = cand
                if sc == 2:
                    break
        q_pat = best_qm
    center = q_pat.start() if q_pat else (a_start + a_end) // 2

    w_start = max(0, center - 240)
    w_end = min(len(flat_text), center + 240)
    win = flat_text[w_start:w_end]

    q_in_win = q_regex.search(win) if q_regex else None
    anomalies: list[str] = []
    err_type = ""
    partial_hint = False
    gap_chars = 999

    if q_in_win:
        q_pos = q_in_win.start()
        q_end = q_in_win.end()
        around_q = win[max(0, q_pos - 28):min(len(win), q_end + 28)]
        # Date / section number masquerading as quantity
        if qty.isdigit() and 1600 <= int(qty) <= 1810 and DATE_MARKER_RE.search(around_q):
            anomalies.append("YEAR_OR_DATE_AS_QUANTITY")
            err_type = "DATE_OR_SECTION_NUMBER"
        elif DATE_MARKER_RE.search(win[max(0, q_pos - 18):q_pos]) and not re.search(re.escape(unit), win[q_end:min(len(win), q_end + 22)], re.I):
            anomalies.append("DATE_OR_PARAGRAPH_NUMBER")
            err_type = "DATE_OR_SECTION_NUMBER"

        # Check truncated leading integer before fraction (e.g. "6 1/5" extracted as "1/5")
        pre_char = win[max(0, q_pos - 6):q_pos]
        if "/" in qty and re.search(r"\d+\s+$", pre_char):
            partial_hint = True
            anomalies.append("FRACTION_PREFIX_TRUNCATED")
            err_type = err_type or "PARTIAL_NUMBER_TRUNCATION"

        # Check nearest commodity word vs extracted commodity
        after_q = win[q_pos:min(len(win), q_end + 110)]
        comm_matches = list(COMMODITY_WORDS_RE.finditer(win[max(0, q_pos - 70):min(len(win), q_end + 110)]))
        best_dist = 999
        best_word = ""
        ext_dist = 999
        base_pos = max(0, q_pos - 70)
        for cm in comm_matches:
            abs_c = base_pos + cm.start()
            # Prefer forward distance if right after qty+unit, otherwise abs
            d = (abs_c - q_end) if abs_c >= q_pos else (q_pos - abs_c + 25)
            w_txt = cm.group(0).lower()
            if comm and comm.lower() in w_txt:
                if abs(abs_c - q_pos) < ext_dist:
                    ext_dist = abs(abs_c - q_pos)
            if d < best_dist:
                best_dist = d
                best_word = w_txt
        gap_chars = ext_dist
        if best_word and comm and comm.lower() not in best_word and best_dist < ext_dist and best_dist <= 45:
            anomalies.append(f"CLOSER_COMMODITY_IS_'{best_word}'_NOT_'{comm}'")
            err_type = err_type or "CROSS_ITEM_BOUNDARY"
    else:
        anomalies.append("QTY_NOT_FOUND_IN_WINDOW")
        err_type = "MISSING_QUANTITY_IN_CONTEXT"

    has_unit = bool(unit and re.search(re.escape(unit.rstrip(".,:")), win, re.I))
    if not has_unit:
        anomalies.append("UNIT_NOT_FOUND_IN_WINDOW")
        err_type = err_type or "MISSING_UNIT_IN_CONTEXT"

    if any(x in err_type for x in ("DATE_OR_SECTION_NUMBER", "CROSS_ITEM_BOUNDARY", "MISSING_")):
        bucket = "KERANJANG_B_LIKELY_FP"
        saran = "FALSE_POSITIVE"
        reason = ", ".join(anomalies)
    elif partial_hint:
        bucket = "KERANJANG_C_NEEDS_REVIEW"
        saran = "PARTIAL_OCR_VALID"
        reason = ", ".join(anomalies) + " (cek apakah angka utuh terpotong sebagian)"
    elif gap_chars <= 50 and has_unit and q_in_win:
        bucket = "KERANJANG_A_LIKELY_TP"
        saran = "TRUE_POSITIVE"
        reason = f"Angka '{qty}', unit '{unit}', & komoditas '{comm}' berdekatan ({gap_chars} kar.) tanpa batas silang item lain"
    else:
        bucket = "KERANJANG_C_NEEDS_REVIEW"
        saran = "NEEDS_HUMAN_CHECK"
        reason = f"Jarak angka–komoditas '{comm}' = {gap_chars} kar. — perlu verifikasi ikatan klausa"

    patterns = [pat_pol] if pat_pol else []
    focus = [x for x in (qty, unit, comm) if x]
    hl = highlight_window(win, patterns, focus)
    prefix = "..." if w_start > 0 else ""
    suffix = "..." if w_end < len(flat_text) else ""
    return {
        "bucket": bucket,
        "saran": saran,
        "err_type": err_type,
        "reason": reason,
        "context": f"{prefix}{hl}{suffix}",
    }


def main() -> None:
    if not SAMPLE_CSV.is_file():
        raise FileNotFoundError(SAMPLE_CSV)

    with SAMPLE_CSV.open("r", encoding="utf-8", newline="") as f:
        sample_rows = list(csv.DictReader(f))
    with TRIPLETS_CSV.open("r", encoding="utf-8", newline="") as f:
        triplets_by_id = {r["triplet_id"]: r for r in csv.DictReader(f)}
    with COMMODITIES_CSV.open("r", encoding="utf-8", newline="") as f:
        comm_by_id = {r["qty_id"]: r for r in csv.DictReader(f)}

    alias_map = build_entity_alias_map()
    loader = FolioLoader()

    enriched: list[dict[str, Any]] = []
    bucket_counts: Counter[str] = Counter()
    err_counts: Counter[str] = Counter()
    try:
        for row in sample_rows:
            sid = row["source_id"].strip()
            raw_txt = loader.get_text(row["folio"].strip())
            flat = flatten_text(raw_txt) if raw_txt else row["sentence_snippet"]
            if row["sample_type"].startswith("TRIPLET_"):
                meta = triplets_by_id.get(sid, {})
                diag = triage_triplet(row, meta, flat, alias_map)
            else:
                meta = comm_by_id.get(sid, {})
                diag = triage_commodity(row, meta, flat, alias_map)

            bucket_counts[diag["bucket"]] += 1
            if diag["err_type"]:
                err_counts[diag["err_type"]] += 1
            enriched.append({**row, **diag})
    finally:
        loader.close()

    buckets_order = [
        (
            "KERANJANG_A_LIKELY_TP",
            "KERANJANG A — KANDIDAT KUAT TRUE POSITIVE (Scan cepat sorotan <<...>> / [[...]], ubah hanya jika salah)",
        ),
        (
            "KERANJANG_B_LIKELY_FP",
            "KERANJANG B — KANDIDAT KUAT FALSE POSITIVE / ANOMALI (Cek alasan anomali, ubah hanya jika ternyata valid)",
        ),
        (
            "KERANJANG_C_NEEDS_REVIEW",
            "KERANJANG C — ZONA ABU-ABU / WAJIB PUTUSKAN SATU PER SATU (Isi DECISION: TP | P | FP)",
        ),
    ]

    lines = [
        "========================================================================",
        "SPACY PRECISION@100 — LEMBAR ADJUDIKASI CEPAT BERBANTU KONTEKS PENUH",
        "Catatan metodologi: pengelompokan NLP di bawah HANYA saran/triage awal.",
        "Keputusan final Precision@100 tetap 100% otoritas peneliti.",
        "",
        "CARA CEPAT MENGISI:",
        "1) Baca KERANJANG A: kalau semua yang tidak Anda ubah valid -> ganti baris di bawah jadi YES:",
        "   BULK_A_ACCEPT_UNMODIFIED_AS_TP: PENDING",
        "2) Baca KERANJANG B: kalau semua yang tidak Anda ubah keliru -> ganti baris di bawah jadi YES:",
        "   BULK_B_ACCEPT_UNMODIFIED_AS_FP: PENDING",
        "   (Atau biarkan BULK = PENDING jika ingin isi satu per satu secara eksplisit.)",
        "3) Putuskan satu per satu semua item di KERANJANG C + pengecualian di A/B.",
        "   Nilai DECISION: TRUE_POSITIVE (TP) | PARTIAL_OCR_VALID (P) | FALSE_POSITIVE (FP)",
        "   Legenda sorotan: [[...]] = pemicu/angka/unit/komoditas | <<...>> = entitas/lokasi",
        "========================================================================",
        "",
    ]

    for b_key, b_title in buckets_order:
        items = [x for x in enriched if x["bucket"] == b_key]
        lines.append("========================================================================")
        lines.append(f"{b_title} ({len(items)} item)")
        lines.append("========================================================================")
        lines.append("")
        for it in items:
            lines.append(f"[{it['sample_id']}] [{it['sample_type']}] {it['summary_extraction']}")
            lines.append(f"     Folio     : {it['folio']} (thn: {it['year_hint'] or '-'}) | Guard: {it['cannot_link_guard']}")
            lines.append(f"     SARAN_NLP : {it['saran']} | Alasan: {it['reason']}")
            if it["err_type"]:
                lines.append(f"     ERR_HINT  : {it['err_type']}")
            lines.append(f"     Konteks   : {it['context']}")
            lines.append("     DECISION  : PENDING_REVIEW")
            lines.append("     NOTE      : ")
            lines.append("")

    out_txt_str = "\n".join(lines).rstrip() + "\n"
    assert_clean(out_txt_str)
    OUT_TXT.write_text(out_txt_str, encoding="utf-8")

    summary_payload = {
        "schema": "sample100_pretriage_summary_v1",
        "total_items": len(enriched),
        "buckets": dict(bucket_counts),
        "detected_anomaly_hints": dict(err_counts),
        "note": "Klasifikasi awal berbantu NLP bersifat indikatif; keputusan akhir tetap dilakukan peneliti pada adjudikasi manusia.",
    }
    out_json_str = json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n"
    assert_clean(out_json_str)
    OUT_JSON.write_text(out_json_str, encoding="utf-8")
    print(f"Generated {OUT_TXT.relative_to(ROOT)} | buckets={dict(bucket_counts)} | hints={dict(err_counts)}")


if __name__ == "__main__":
    main()
