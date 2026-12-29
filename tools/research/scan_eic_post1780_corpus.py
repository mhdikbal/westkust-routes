#!/usr/bin/env python3
"""Tahap B (Jalur 2) — Post-1780 EIC Fort Marlborough & Netscher (1781-1799) Corpus Scanner.

Closes Limitation #2 (post-Zenodo 1681-1780 gap) by indexing local post-1780 British EIC
and late-VOC primary/secondary accounts:
  - Fort Marlborough Letters (14 Apr 1781 - 8 Sep 1798): docs/30.txt, docs/36.txt,
    keterangan, keterangan2, Translasi-Terjemahan-Surat.docx
  - Henry Botham correspondence (1781): docs/translasi-dan-surat-henry-botham.docx
  - Van Kempen Pulau Cingkuk capture dossier: docs/Surat-Berita-Penangkapan-Kempen.rtf
  - British West Sumatra Presidency Period: docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md
  - E. Netscher, Padang in het laatst der XVIIIe eeuw: docs/Padang in het laatst der XVIIIe.md
  - Fort Marlborough Archival Catalog Audit: docs/Kode arsip Fort Marlborough 1781 - Kode arsip.csv

Outputs:
  - data/research/eic_post1780_index.json
"""
from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "data/research/eic_post1780_index.json"

SOURCES = [
    ("FM_1781_NO30", "EIC_PARALLEL_WITNESS", ROOT / "docs/30.txt"),
    ("FM_1781_NO36", "EIC_PARALLEL_WITNESS", ROOT / "docs/36.txt"),
    ("FM_1781_KETERANGAN", "EIC_PARALLEL_WITNESS", ROOT / "docs/Sumatra Letters, & c., from Fort Marlborough, 14 ..., 14 Apr 1781 - 8 Sep 1798/keterangan"),
    ("FM_1781_KETERANGAN2", "EIC_PARALLEL_WITNESS", ROOT / "docs/Sumatra Letters, & c., from Fort Marlborough, 14 ..., 14 Apr 1781 - 8 Sep 1798/keterangan2"),
    ("FM_1781_DOCX", "EIC_PARALLEL_WITNESS", ROOT / "docs/Sumatra Letters, & c., from Fort Marlborough, 14 ..., 14 Apr 1781 - 8 Sep 1798/30/Translasi-Terjemahan-Surat.docx"),
    ("BOTHAM_1781_DOCX", "EIC_PARALLEL_WITNESS", ROOT / "docs/translasi-dan-surat-henry-botham.docx"),
    ("KEMPEN_1781_RTF", "EIC_PARALLEL_WITNESS", ROOT / "docs/Surat-Berita-Penangkapan-Kempen.rtf"),
    ("NETSCHER_PADANG_18C", "KORPUS_CETAK", ROOT / "docs/Padang in het laatst der XVIIIe.md"),
    ("BRITISH_WEST_SUMATRA", "EIC_PARALLEL_WITNESS", ROOT / "docs/BRITISHWESTSUMATRADURINGTHEPRESIDENCYPERIOD.md"),
]

ENTITIES: dict[str, re.Pattern[str]] = {
    "PADANG": re.compile(r"\bpadang\b", re.I),
    "PULAU_CINGKUK": re.compile(r"\bp(?:oo|u|oe)l[ou]e?\s*(?:c|tj|ch)in[ckq][ou]o?\b", re.I),
    "PAINAN_SALIDO": re.compile(r"\b(?:painan|pijnang|salido|sillida|salida)\b", re.I),
    "PARIAMAN_TIKU_BARUS": re.compile(r"\b(?:priaman|pariaman|tiku|tikoe|baros|barus|natal|tapanooly|tapanuli)\b", re.I),
    "INDRAPURA_AIR_HAJI": re.compile(r"\b(?:indrap[ou]e?ra|ayer\s*adjee|air\s*haji|moco\s*moco|mukomuko)\b", re.I),
    "PAGARUYUNG_MINANGKABAU": re.compile(r"\b(?:pagaruyung|pagger\w*|menangkab\w*|minangkab\w*|manicab\w*)\b", re.I),
    "EAST_COAST_SIAK_JAMBI_PALEMBANG": re.compile(r"\b(?:siak|siaca|patapahan|kampar|indragiri|kuantan|jambi|jamby|palembang|limun|batang\s*hari)\b", re.I),
    "PAUH_KOTO_TANGAH": re.compile(r"\b(?:pauh|pauw|koto\s*tangah|cotta\s*tenga)\b", re.I),
    "REGENT_PENGHULU_ELITES": re.compile(r"\b(?:regent|panglima|penghulu|ponghoulou|raddeen\s*tamonggong|tengku\s*bendahara|radja\s*djalil|radja\s*jelel|tuanku|datuk)\b", re.I),
    "SMUGGLING_TRADE_DIVERSION": re.compile(r"\b(?:smuggl\w*|sluik\w*|clandest\w*|contraband|monopol\w*|gold|goud|pepper|peper)\b", re.I),
    "JAMBU_LIPO_TARGET": re.compile(r"\bjambu\s*lipo\b|\bdjamboe\s*lipo\b|\blubuk\s*tarok\b|\bbagindo\s*tan\s*ameh\b", re.I),
}

KEY_POST1780_ACTORS: dict[str, re.Pattern[str]] = {
    "Henry Botham (EIC Expedition 1781)": re.compile(r"\bbotham\b", re.I),
    "Jacob van Heemskerk (VOC Padang 1781)": re.compile(r"\bheemsker[ck]\b", re.I),
    "Van Kempen (VOC Pulau Cingkuk 1781)": re.compile(r"\bkempen\b", re.I),
    "L. Harries (EIC Poolo Cinquo 1781)": re.compile(r"\bharries\b|\bbarries\b", re.I),
    "Raddeen Tamonggong & 2 Sons (Pulau Cingkuk 1781)": re.compile(r"\braddeen\s+tamong?gon\w*\b", re.I),
    "Capt. John Clements (Ship Glatton 1781)": re.compile(r"\bclements\b|\bglatton\b", re.I),
    "Hew Stewart / Fort Marlborough Council (1781)": re.compile(r"\bhew\s+stewart\b", re.I),
    "Francois Le Meme (French Corsair 1793)": re.compile(r"\ble\s*m[eê]me\b", re.I),
    "Chasse (VOC Padang 1795-1799)": re.compile(r"\bchass[eé]\b", re.I),
    "Panglima Radja Djalil / Jelel (Padang 1782)": re.compile(r"\bdjalil\b|\bjelel\b", re.I),
    "Tengku / Dato Bendahara (1781)": re.compile(r"\bbendahara\b|\bbandhara\b", re.I),
}

YEAR_1780_1799_RE = re.compile(r"\b(178\d|179\d)\b")


def read_doc_text(path: Path) -> str:
    if not path.exists():
        return ""
    suf = path.suffix.lower()
    if suf == ".docx":
        try:
            with zipfile.ZipFile(path) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            paras = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    t = "".join(el.text for el in p.iter() if el.tag.endswith("}t") and el.text)
                    if t.strip():
                        paras.append(t.strip())
            return "\n".join(paras)
        except Exception:
            return ""
    raw = path.read_text(encoding="utf-8", errors="ignore")
    if suf == ".rtf":
        raw = re.sub(r"\\[a-z]+\d* ?", " ", raw)
        raw = re.sub(r"[{}]", " ", raw)
    return raw


def main() -> None:
    per_source = []
    entity_totals: Counter[str] = Counter()
    actor_totals: Counter[str] = Counter()
    year_totals: Counter[str] = Counter()
    total_lines = 0
    key_snippets: list[dict[str, Any]] = []

    for sid, tier, path in SOURCES:
        txt = read_doc_text(path)
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        total_lines += len(lines)

        src_ent: dict[str, int] = {}
        for ek, rx in ENTITIES.items():
            cnt = sum(1 for ln in lines if rx.search(ln))
            if cnt:
                src_ent[ek] = cnt
                entity_totals[ek] += cnt

        src_act: dict[str, int] = {}
        for ak, rx in KEY_POST1780_ACTORS.items():
            cnt = sum(1 for ln in lines if rx.search(ln))
            if cnt:
                src_act[ak] = cnt
                actor_totals[ak] += cnt

        yrs = Counter(YEAR_1780_1799_RE.findall(txt))
        for y, c in yrs.items():
            year_totals[y] += c

        # Capture high-value lines (post-1780 + actor/regent/surrender)
        captured = 0
        for i, ln in enumerate(lines, 1):
            if captured >= 4:
                break
            if YEAR_1780_1799_RE.search(ln) and (
                ENTITIES["REGENT_PENGHULU_ELITES"].search(ln)
                or ENTITIES["PULAU_CINGKUK"].search(ln)
                or ENTITIES["EAST_COAST_SIAK_JAMBI_PALEMBANG"].search(ln)
                or re.search(r"surrender|overga|padang|botham|tamonggong|djalil|jelel|le\s*m[eê]me", ln, re.I)
            ):
                key_snippets.append({"source_id": sid, "line": i, "excerpt": ln[:260]})
                captured += 1

        per_source.append(
            {
                "source_id": sid,
                "epistemic_tier": tier,
                "file": str(path.relative_to(ROOT)),
                "exists": path.exists(),
                "lines": len(lines),
                "years_1780_1799": dict(sorted(yrs.items())),
                "entity_line_hits": src_ent,
                "actor_line_hits": src_act,
            }
        )

    # Read verified catalog CSV
    csv_path = ROOT / "docs/Kode arsip Fort Marlborough 1781 - Kode arsip.csv"
    catalog_rows = list(csv.DictReader(csv_path.open(encoding="utf-8"))) if csv_path.exists() else []

    out = {
        "schema": "eic_post1780_west_sumatra_index_v1",
        "sources_scanned": len(per_source),
        "total_lines_scanned": total_lines,
        "jambu_lipo_hits": entity_totals.get("JAMBU_LIPO_TARGET", 0),
        "entity_line_totals": dict(entity_totals.most_common()),
        "key_post1780_actors": dict(actor_totals.most_common()),
        "year_mentions_1780_1799": dict(sorted(year_totals.items())),
        "catalog_audit_rows": len(catalog_rows),
        "key_excerpts": key_snippets[:30],
        "per_source": per_source,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"DONE Post-1780 EIC/Netscher Scan: sources={len(per_source)} lines={total_lines} "
        f"jambu_lipo={out['jambu_lipo_hits']} catalog_rows={len(catalog_rows)}"
    )
    print("ENTITIES:", dict(entity_totals.most_common()))
    print("ACTORS:", dict(actor_totals.most_common()))
    print("YEARS 1780-1799:", dict(sorted(year_totals.items())))


if __name__ == "__main__":
    main()
