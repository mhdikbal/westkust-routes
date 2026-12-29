#!/usr/bin/env python3
"""Deep East-Coast & Batang Hari Trade-Diplomacy Prosopography Scanner.

Methodological premise:
- Tambo (e.g., Tambo Inderapura, Jambu Lipo / KSRRM) are treated as historical
  *symptoms* to be analyzed, NOT chronological sequences.
- Rather than searching only for late tambo toponyms, this scanner combs ALL
  East-Coast VOC OBP bundles (Jambi, Palembang, Malaka–Siak–Indragiri) to
  extract:
    1. Upstream Batang Hari, Indragiri/Kuantan, and Kampar–Siak polities &
       tributaries (Siguntur/Dharmasraya, Sitiung, Batoedjingi, Tambesi, Limun,
       Tabir, Tebo, Jujuhan, Salagoende, Tujuh/Sembilan Koto Hulu, Sompoe, Boeo).
    2. Named upstream Minangkabau / Batang Hari envoys, rulers, and titles
       (`Baginda/Bagindo`, `Jan Dipertuan`, `Datoh/Dato`, `Toean`, `Radja`,
       `Sulthan/Soutan`) appearing in gold, pepper, cloth, salt, dragon's blood,
       and royal-seal/letter contexts — where envoys of polities such as Jambu
       Lipo or Siguntur/Dharmasraya may appear under personal/dynastic titles.
- Every hit is strictly tagged `HTR_UNCHECKED`.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from tools.research.scan_htr_eastern_darek import (
    DEFAULT_ZIP_DIR,
    OTHER_VOC_RESIDENCY_RE,
    RESIDENCY_PATTERNS,
    YEAR_RE,
    classify_text_residency,
)

DEFAULT_OUT_JSON = Path("data/research/batang_hari_east_trade_scan.json")

EAST_RESIDENCIES = {"JAMBI", "PALEMBANG", "MALAKA_SIAK_INDRAGIRI"}

# Page-level gate: only deeply mine pages in East-Coast ZIPs that discuss
# Batang Hari / Minangkabau / Indragiri / Kuantan / upstream trade or envoys
BATANG_HARI_MINANG_GATE_RE = re.compile(
    r"\b(?:batang[\s\-]*har[iy]e?|tambess?[iy]|lim[ou]e?n|liemoen|"
    r"sigo?ent[ou]e?r|sigontor|batoedjing[iy]|salagoend[ea]|"
    r"man[aiou][ck]?ab|minangkab|menangkab|pagg?er[ou]e?[ijy]?[ck]?o?ejong|"
    r"soeng[iy][\s\-]*tab[iy]|tobi?er|d?joed?joehan|jujuhan|"
    r"sompoe|boeo|[qk]o?u?ant[ae][nm]|[ai]ndrag[iy]r[iy]|"
    r"jan[g]?\s*di\s*pert[ou]e?an|bagind[aoe]\s+rat[ou]e?|"
    r"bovenland(?:ers|en|se)?)\b",
    re.IGNORECASE,
)

TRADE_DIPLOMACY_RE = re.compile(
    r"\b(?:goud|gout|thail|peeper|peper|drakenbloed|kleeden|cleeden|"
    r"amphion|zout|sout|palisad|zegel|segel|briev|brief|gesant|afgesant|"
    r"gezant|handel|negotie|tollen|goudmijn)\b",
    re.IGNORECASE,
)

# 1. Upstream East-Coast & Batang Hari Toponym Patterns
UPSTREAM_POLITIES: dict[str, re.Pattern[str]] = {
    "SIGUNTUR_DHARMASRAYA": re.compile(r"\bsig[ou]e?nt[ou]e?r\b|\bsigontor\b", re.IGNORECASE),
    "SITIUNG_SATION": re.compile(r"\bsation\b|\bsiti[ou]e?ng\b", re.IGNORECASE),
    "BATOEDJINGI": re.compile(r"\bbatoedjing[iy]n?\b|\bbatoe\s*djing[iy]\b", re.IGNORECASE),
    "SALAGOENDE": re.compile(r"\bsalagoend[ea]\b|\bsalagond[ea]\b", re.IGNORECASE),
    "BATANG_HARI": re.compile(r"\bbatang[\s\-]*har[iy]e?\b", re.IGNORECASE),
    "TAMBESI": re.compile(r"\btambess?[iy]\b", re.IGNORECASE),
    "LIMUN": re.compile(r"\blim[ou]e?n(?:dse)?\b|\bliemoen\b", re.IGNORECASE),
    "TABIR_SOENGITABIA": re.compile(r"\bsoeng[iy][\s\-]*tab[iy][ae]r?\b|\bsoengi[\s\-]*tobi?er\b|\btabir\b", re.IGNORECASE),
    "TEBO_JUJUHAN_MERANGIN": re.compile(
        r"\bmoew?ara[\s\-]*tebo\b|\bt[ie]bo\b|\btiebo\b|\bd?joed?joehan\b|\bjujuhan\b|\bm[ae]rang[iy]n\b",
        re.IGNORECASE,
    ),
    "RANTAU_KAPPAS_SOEKOEPANDAH": re.compile(
        r"\brant[ao][ul][\s\-]*capp?as\b|\bsoekoepandah\b|\bsoucapinders\b|\bmoewara[\s\-]*som\b",
        re.IGNORECASE,
    ),
    "TOEDJOH_SAMBILANG_KOTTA_HULU": re.compile(
        r"\btoed?jo[ehk]\s+[cks][io]tt?a[sh]?\b|\bsambilang\s+[ck]ott?a[sh]?\b|\bsoujou\b",
        re.IGNORECASE,
    ),
    "PAGARUYUNG_SOMPOE_BOEO": re.compile(
        r"\bpagg?er[ou]e?[ijy]?[ck]?o?ejong\b|\bpagger\s*ro[iy]ang\b|\bsompoe\b|\bboeo\b",
        re.IGNORECASE,
    ),
    "KUANTAN_INDRAGIRI": re.compile(
        r"\b[qk]o?u?ant[ae][nm]\b|\b[ai]ndrag[iy]r[iy]e?\b",
        re.IGNORECASE,
    ),
    "KOTTA_BESAR_TAN_AMAS_JAMBU_LIPO": re.compile(
        r"\bkott?a\s+bess?ar\b|\btan\s+am[ae][sh]\b|\bbagind[aoe]\s+tan\b|"
        r"\b(?:dj|j)amb[ou]e?[\s\-]{0,2}l[ie]pp?[poa]\b|\bl[ou]e?b[ou]e?[ck]\s+tar[oa][ck]?\b",
        re.IGNORECASE,
    ),
}

# 2. Named Upstream Actor / Envoy Extractors (on gated pages)
ACTOR_PATTERNS: dict[str, re.Pattern[str]] = {
    "BAGINDA_BAGINDO": re.compile(
        r"\bbagind[aoe]\s+[A-Za-z]{3,16}(?:\s+[A-Za-z]{3,14})?\b",
        re.IGNORECASE,
    ),
    "JANG_DIPERTUAN": re.compile(
        r"\b(?:[ij]an[g]?|dullie\s+[a-z]*)\s*di\s*pert[ou]e?an\b(?:\s+[A-Za-z]{3,16}){0,2}",
        re.IGNORECASE,
    ),
    "DATO_DATOH": re.compile(
        r"\bdat[ou]e?[hk]?\s+[A-Za-z]{3,16}(?:\s+[A-Za-z]{3,14})?\b",
        re.IGNORECASE,
    ),
    "TOEAN_MINANG": re.compile(
        r"\bt[ou]e?an\s+(?:moeh[a-z]*|mah[a-z]*|[ck]ad[iy]|gadang|s[a-z]{3,14}|b[a-z]{3,14})\b(?:\s+[A-Za-z]{3,14})?",
        re.IGNORECASE,
    ),
    "RADJA_UPSTREAM": re.compile(
        r"\brad[ij]a\s+[A-Za-z]{3,16}(?:\s+[A-Za-z]{3,14})?\b",
        re.IGNORECASE,
    ),
    "SULTHAN_UPSTREAM": re.compile(
        r"\b(?:s[ou]e?lth?an|z[ou]e?lth?an|soetan|soutan)\s+[A-Za-z]{3,16}(?:\s+[A-Za-z]{3,14})?\b",
        re.IGNORECASE,
    ),
}

# Stopwords for noisy Dutch words following `dato` (e.g. "dato 26 october", "dato ultimo", "dato deser")
DATO_DUTCH_STOP_RE = re.compile(
    r"^dat[ou]e?[hk]?\s+(?:ultimo|ult|deser|deeser|den|d[eo]|jan|feb|maart|april|may|maij|jun|jul|aug|sep|oct|nov|dec|7ber|8ber|9ber|xber|passado|voorleden|hier|als|van|op|en|met|in|te|tot|aan|bij)\b",
    re.IGNORECASE,
)

# Stopwords for generic Dutch verbs/articles after `radja` / `sulthan`
GENERIC_FOLLOW_STOP = {
    "van", "en", "ende", "tot", "aan", "met", "voor", "door", "die", "dat",
    "den", "der", "des", "het", "zijn", "sijn", "zijne", "sijne", "heeft",
    "hadde", "was", "is", "om", "te", "in", "op", "uit", "uijt", "maar",
    "niet", "ook", "nog", "als", "welke", "dewelke", "geweest", "hebben",
}


def _clean_snippet(text: str, start: int, end: int, pad: int = 150) -> str:
    lo = max(0, start - pad)
    hi = min(len(text), end + pad)
    raw = text[lo:hi].replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", raw).strip()


def _norm_actor(raw: str) -> str:
    tokens = re.sub(r"[^a-zA-Z\s]", " ", raw).lower().split()
    while len(tokens) > 2 and tokens[-1] in GENERIC_FOLLOW_STOP:
        tokens.pop()
    return " ".join(tokens)


def scan_east_zip_worker(zip_path_str: str) -> dict[str, Any] | None:
    """Classify ZIP; if it belongs to East-Coast VOC residencies, deeply mine it."""
    zip_path = Path(zip_path_str)
    inv_no = zip_path.stem
    residency_counts: Counter[str] = Counter()
    other_voc_score = 0
    year_counts: Counter[str] = Counter()
    pages: list[tuple[str, str]] = []

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = [n for n in zf.namelist() if n.endswith(".txt")]
            for idx, name in enumerate(names):
                raw = zf.read(name).decode("utf-8", errors="ignore")
                pages.append((os.path.basename(name), raw))
                weight = 2 if idx < 12 else 1
                for res_name, res_re in RESIDENCY_PATTERNS.items():
                    c = len(res_re.findall(raw))
                    if c:
                        residency_counts[res_name] += c * weight
                oc = len(OTHER_VOC_RESIDENCY_RE.findall(raw))
                if oc:
                    other_voc_score += oc * weight
                if idx < 25:
                    for y in YEAR_RE.findall(raw[:1200]):
                        year_counts[y] += 1
    except Exception:
        return None

    zip_residency, is_sumatra = classify_text_residency(
        residency_counts, other_voc_score=other_voc_score, page_count=max(1, len(pages))
    )
    if not is_sumatra or zip_residency not in EAST_RESIDENCIES:
        return None

    year_hint = year_counts.most_common(1)[0][0] if year_counts else None

    polity_page_counts: Counter[str] = Counter()
    polity_samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    actor_counts: Counter[tuple[str, str]] = Counter()
    actor_examples: dict[tuple[str, str], dict[str, Any]] = {}
    trade_diplomacy_pages: list[dict[str, Any]] = []
    gated_pages = 0

    for page_name, raw in pages:
        if not BATANG_HARI_MINANG_GATE_RE.search(raw):
            continue
        gated_pages += 1

        # 1. Upstream polities on this page
        page_polities: list[str] = []
        for pol, pat in UPSTREAM_POLITIES.items():
            m = pat.search(raw)
            if not m:
                continue
            # Reject Chinese Sitiong
            if pol == "SITIUNG_SATION" and re.search(
                r"\b(?:chinees|pan\s*sitiong|batavia)\b",
                raw[max(0, m.start() - 120) : min(len(raw), m.end() + 120)],
                re.IGNORECASE,
            ):
                continue
            # Reject generic Dutch 'tebo' unless near Jambi/Batang Hari/Limun/Tambesi
            if pol == "TEBO_JUJUHAN_MERANGIN" and m.group(0).lower() in {"tebo", "tibo", "tiebo"}:
                if not re.search(
                    r"\b(?:batang|tambess|jamb|djamb|lim[ou]e?n|bovenland|rivier|man[aiou]cab)\b",
                    raw[max(0, m.start() - 180) : min(len(raw), m.end() + 180)],
                    re.IGNORECASE,
                ):
                    continue
            polity_page_counts[pol] += 1
            page_polities.append(pol)
            if len(polity_samples[pol]) < 10:
                polity_samples[pol].append(
                    {
                        "inv_no": inv_no,
                        "page_file": page_name,
                        "residency": zip_residency,
                        "year_hint": year_hint,
                        "matched": m.group(0),
                        "snippet": _clean_snippet(raw, m.start(), m.end()),
                        "epistemic_tier": "HTR_UNCHECKED",
                    }
                )

        # 2. Trade & Diplomacy co-occurrence (especially rich Batang Hari / Minangkabau pages)
        trade_hits = list({m.group(0).lower() for m in TRADE_DIPLOMACY_RE.finditer(raw)})
        # Only mine actors deeply on Jambi pages OR pages with explicit Batang Hari / Minangkabau / Kuantan / Indragiri polity hits
        mine_actors = (zip_residency == "JAMBI") or bool(
            set(page_polities)
            & {
                "SIGUNTUR_DHARMASRAYA",
                "SITIUNG_SATION",
                "BATOEDJINGI",
                "SALAGOENDE",
                "BATANG_HARI",
                "TAMBESI",
                "LIMUN",
                "TABIR_SOENGITABIA",
                "TEBO_JUJUHAN_MERANGIN",
                "PAGARUYUNG_SOMPOE_BOEO",
                "KUANTAN_INDRAGIRI",
                "KOTTA_BESAR_TAN_AMAS_JAMBU_LIPO",
            }
        )
        if not mine_actors:
            continue

        page_actors: list[str] = []
        for cat, pat in ACTOR_PATTERNS.items():
            for m in pat.finditer(raw):
                raw_m = m.group(0).strip()
                if cat == "DATO_DATOH" and DATO_DUTCH_STOP_RE.search(raw_m):
                    continue
                norm = _norm_actor(raw_m)
                parts = norm.split()
                if len(parts) < 2 or parts[1] in GENERIC_FOLLOW_STOP:
                    continue
                # Avoid Dutch "radja van ..." already handled
                key = (cat, norm)
                actor_counts[key] += 1
                page_actors.append(f"{cat}:{norm}")
                if key not in actor_examples:
                    actor_examples[key] = {
                        "category": cat,
                        "actor_norm": norm,
                        "matched": raw_m,
                        "inv_no": inv_no,
                        "page_file": page_name,
                        "residency": zip_residency,
                        "year_hint": year_hint,
                        "polities_on_page": page_polities,
                        "trade_terms": trade_hits[:8],
                        "snippet": _clean_snippet(raw, m.start(), m.end()),
                        "epistemic_tier": "HTR_UNCHECKED",
                    }

        # Flag high-signal Batang Hari / Upstream Minangkabau diplomatic-trade pages
        if len(page_polities) >= 2 and len(trade_hits) >= 2 and len(trade_diplomacy_pages) < 12:
            trade_diplomacy_pages.append(
                {
                    "inv_no": inv_no,
                    "page_file": page_name,
                    "residency": zip_residency,
                    "year_hint": year_hint,
                    "polities": page_polities,
                    "trade_terms": trade_hits[:10],
                    "actors_sample": sorted(set(page_actors))[:8],
                }
            )

    return {
        "inv_no": inv_no,
        "residency": zip_residency,
        "year_hint": year_hint,
        "page_count": len(pages),
        "gated_pages": gated_pages,
        "polity_page_counts": dict(polity_page_counts),
        "polity_samples": dict(polity_samples),
        "actor_counts": {f"{k[0]}|{k[1]}": v for k, v in actor_counts.items()},
        "actor_examples": {f"{k[0]}|{k[1]}": v for k, v in actor_examples.items()},
        "trade_diplomacy_pages": trade_diplomacy_pages,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip-dir", type=Path, default=DEFAULT_ZIP_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()

    t0 = time.perf_counter()
    zip_paths = sorted(glob.glob(str(args.zip_dir / "*.zip")))
    n_workers = args.workers or max(1, min(os.cpu_count() or 4, 10))

    east_zips: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        futs = [pool.submit(scan_east_zip_worker, zp) for zp in zip_paths]
        for fut in as_completed(futs):
            res = fut.result()
            if res is not None:
                east_zips.append(res)

    east_zips.sort(key=lambda x: (x["residency"], x["inv_no"]))
    elapsed = round(time.perf_counter() - t0, 2)

    # Aggregate polities by residency
    pol_totals: dict[str, Counter[str]] = defaultdict(Counter)
    pol_samples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    actor_totals: Counter[str] = Counter()
    actor_residencies: dict[str, Counter[str]] = defaultdict(Counter)
    actor_first_example: dict[str, dict[str, Any]] = {}
    high_signal_pages: list[dict[str, Any]] = []

    for ez in east_zips:
        r = ez["residency"]
        for pol, cnt in ez["polity_page_counts"].items():
            pol_totals[pol][r] += cnt
        for pol, samps in ez["polity_samples"].items():
            if len(pol_samples[pol]) < 40:
                pol_samples[pol].extend(samps[: max(0, 40 - len(pol_samples[pol]))])
        for akey, cnt in ez["actor_counts"].items():
            actor_totals[akey] += cnt
            actor_residencies[akey][r] += cnt
            if akey not in actor_first_example:
                actor_first_example[akey] = ez["actor_examples"][akey]
        high_signal_pages.extend(ez["trade_diplomacy_pages"])

    # Build top ranked actors per category (focus on Baginda/Bagindo, Jan Dipertuan, Dato, Toean, Radja, Sulthan)
    actors_by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for akey, tot in actor_totals.most_common():
        cat, norm = akey.split("|", 1)
        limit = 80 if cat in {"BAGINDA_BAGINDO", "JANG_DIPERTUAN", "DATO_DATOH", "TOEAN_MINANG"} else 60
        if len(actors_by_cat[cat]) < limit:
            ex = actor_first_example[akey]
            actors_by_cat[cat].append(
                {
                    "actor_norm": norm,
                    "total_mentions": tot,
                    "by_residency": dict(actor_residencies[akey]),
                    "first_seen": {
                        "inv_no": ex["inv_no"],
                        "page_file": ex["page_file"],
                        "residency": ex["residency"],
                        "year_hint": ex["year_hint"],
                        "polities_on_page": ex["polities_on_page"],
                        "trade_terms": ex["trade_terms"],
                        "snippet": ex["snippet"],
                    },
                }
            )

    report = {
        "meta": {
            "script": "tools/research/scan_batang_hari_east_trade.py",
            "total_zips_checked": len(zip_paths),
            "east_coast_zips_mined": len(east_zips),
            "east_coast_pages_total": sum(z["page_count"] for z in east_zips),
            "gated_upstream_pages": sum(z["gated_pages"] for z in east_zips),
            "elapsed_seconds": elapsed,
            "residency_breakdown": dict(Counter(z["residency"] for z in east_zips)),
            "epistemic_notice": "Seluruh hit berstatus HTR_UNCHECKED; tambo diperlakukan sebagai gejala, bukan kronologi.",
        },
        "upstream_polities": {
            pol: {
                "total_pages": sum(c.values()),
                "by_residency": dict(c),
                "samples": pol_samples[pol],
            }
            for pol, c in sorted(pol_totals.items(), key=lambda kv: -sum(kv[1].values()))
        },
        "actors_by_category": dict(actors_by_cat),
        "high_signal_trade_diplomacy_pages": high_signal_pages[:250],
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"DONE: mined {report['meta']['east_coast_zips_mined']} East-Coast ZIPs "
        f"({report['meta']['east_coast_pages_total']:,} pages; "
        f"{report['meta']['gated_upstream_pages']:,} upstream-gated pages) in {elapsed}s"
    )
    print("\nUpstream Polities (East-Coast OBP):")
    for pol, info in report["upstream_polities"].items():
        print(f"  {pol:34s}: {info['total_pages']:5d} pages | {info['by_residency']}")
    print("\nTop Actors per Category (count of distinct top entries):")
    for cat, items in actors_by_cat.items():
        print(f"  {cat:20s}: {len(items)} tracked | top5={[ (x['actor_norm'], x['total_mentions']) for x in items[:5] ]}")


if __name__ == "__main__":
    main()
