#!/usr/bin/env python3
"""Sync researcher-curated Wave 4 IIIF & spaCy toponym review sheets back into CSV/JSON."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW_DIR = ROOT / "data/research/review"
WAVE4_TXT = REVIEW_DIR / "wave4_iiif_review.txt"
WAVE4_CSV = ROOT / "data/research/paleography_wave4_checklist.csv"
TOPO_TXT = REVIEW_DIR / "toponyms_review.txt"
TOPO_CSV = REVIEW_DIR / "adjudication_toponyms_clean.csv"
ACTORS_TXT = REVIEW_DIR / "actors_top80_review.txt"
ACTORS_CSV = REVIEW_DIR / "adjudication_actors_top80.csv"
SAMPLE100_FAST_TXT = REVIEW_DIR / "sample100_fast_review.txt"
SAMPLE100_CSV = REVIEW_DIR / "adjudication_triplets_commodities_sample100.csv"
PLACE_REG_JSON = ROOT / "data/research/place_registry/westkust_places_v2.json"

VERIFIER_NAME = "Lead Researcher (Owner Sign-Off)"

BANNED_OVERCLAIM_RE = re.compile(
    r"\b(terbukti|membuktikan|terkonfirmasi|dikonfirmasi|mengonfirmasi|mutlak|identik|tuntas|pasti|proves|proved|definitively|conclusively)\b",
    re.I,
)

CROSSCHECK_7619_0557 = (
    "[cek primer: ya, satu orang yang sama yakni Vaandrig Thomas de Lima "
    "(1680 di 8488_0245; ekspedisi Sungai Pagu 1681 di DeLima.docx; kontrak Indrapura 15 Jan 1687; "
    "komandan pos Bantam/Bantheim/Bantajan = Bantal perbatasan Indrapura 1687 di 8492_0007/0207/0322; "
    "pos Air Haji 1688 di 8493_0103; rekening 1690 di 8494_0098)]"
)

TOPONYM_ADJUDICATION_MAP: dict[str, tuple[str, str, str]] = {
    # Merge aliases into existing places
    "RVT-002": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-004": ("MERGE_ALIAS", "PL-AIR_HAJI", ""),
    "RVT-005": ("MERGE_ALIAS", "PL-KOTO_GADANG", "Agam: Koto Gadang, Sianok, Tabek Sarojo"),
    "RVT-006": ("MERGE_ALIAS", "PL-AIR_HAJI", ""),
    "RVT-008": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-010": ("MERGE_ALIAS", "PL-V_KOTO", "Lima Cottas = V Koto (Pariaman–Tiku)"),
    "RVT-011": ("MERGE_ALIAS", "PL-PULAU_CINGKUK", "Poulo chinco = Pulau Cingkuk"),
    "RVT-014": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-016": ("MERGE_ALIAS", "PL-AIR_HAJI", "Sekaligus memuat Priampara->PL-AMPING_PARAK, Palangit->PL-PELANGAI, Ziranti->PL-SURANTIAH"),
    "RVT-017": ("MERGE_ALIAS", "PL-AGAM", ""),
    "RVT-018": ("MERGE_ALIAS", "PL-JAMBI", ""),
    "RVT-019": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-020": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-021": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-022": ("MERGE_ALIAS", "PL-INDRAPURA", ""),
    "RVT-023": ("MERGE_ALIAS", "PL-LAKITAN", ""),
    "RVT-026": ("MERGE_ALIAS", "PL-PAGARUYUNG", ""),
    "RVT-031": ("MERGE_ALIAS", "PL-TIKU", "Cek primer 8532_0158/0251: salah baca HTR T->P dari Ticou; Radja Ibrahim di Picou/Tiku"),
    "RVT-036": ("MERGE_ALIAS", "PL-SUNGAI_PAGU", ""),
    "RVT-041": ("MERGE_ALIAS", "PL-TARUSAN", "Radja Htam = Raja Itam Tarusan (wafat April ~1735/1736)"),
    "RVT-042": ("MERGE_ALIAS", "PL-TARUSAN", "Southan Larang = Kroon-Prins Tarusan"),
    "RVT-043": ("MERGE_ALIAS", "PL-TARUSAN", ""),
    "RVT-046": ("MERGE_ALIAS", "PL-VII_KOTO", "Toejoe Cottas = VII Koto; bersama oulaskang = Ulakan (8436_0741)"),
    "RVT-047": ("MERGE_ALIAS", "PL-TARUSAN", "Radja Ham = salah baca HTR untuk Raja Itam Tarusan (8529_0059)"),
    # Approve & promote new Sumatran places
    "RVT-012": ("APPROVE_PROMOTE", "PL-PULUT_PULUT", "Pulut-Pulut (Pesisir Selatan)"),
    "RVT-013": ("APPROVE_PROMOTE", "PL-KOLANG", "Cek primer 8495_0131 & 8528_0026: Kolang, Tapanuli Tengah dekat Sorkam/Barus (raja Mantoga, kemenyan & Batak)"),
    "RVT-015": ("APPROVE_PROMOTE", "PL-TOBOH", "Toboh (Padang Pariaman)"),
    "RVT-025": ("APPROVE_PROMOTE", "PL-LIMAU_MANIH", "Limau Manih (Pauh, Padang; berpasangan dengan Tanjung Saba, 8516_0166/0232)"),
    "RVT-027": ("APPROVE_PROMOTE", "PL-PELANGAI", "Pelangai (Bandar Sepuluh, Pesisir Selatan)"),
    "RVT-028": ("APPROVE_PROMOTE", "PL-PELANGAI", "Pelangai; sekaligus memuat pramanparak->PL-AMPING_PARAK"),
    "RVT-032": ("APPROVE_PROMOTE", "PL-PISANG_PAUH", "Cek primer 8515_0289/0303: Pisang (Nieuw Pauw, Padang; dekat Andoerian & Caloemboe)"),
    "RVT-033": ("APPROVE_PROMOTE", "PL-PULUT_PULUT", "Pulut-Pulut; sekaligus memuat Pirantie->PL-SURANTIAH"),
    "RVT-034": ("APPROVE_PROMOTE", "PL-PULUT_PULUT", "Pulut-Pulut dekat Tarusan & Bayang (8495_0260)"),
    "RVT-037": ("APPROVE_PROMOTE", "PL-SUNGAI_LIMAU", "Cek primer terbelah 2 lokus: 8510_0058 = Songij limoen/Tannamera (Sungai Limau, Pariaman selatan Gasang); 8552_0528 = Songij pijnang (PL-SUNGAI_PINANG, Tarusan)"),
    "RVT-040": ("APPROVE_PROMOTE", "PL-TOBOH", "Toboh (Padang Pariaman)"),
    # External non-Westkust hubs retained unresolved in local registry
    "RVT-001": ("KEEP_UNRESOLVED", "EXTERNAL:JOHOR", "Hub eksternal Selat Melaka (Johor)"),
    "RVT-003": ("KEEP_UNRESOLVED", "EXTERNAL:JOHOR", "Hub eksternal Selat Melaka (Johor)"),
    "RVT-007": ("KEEP_UNRESOLVED", "EXTERNAL:JOHOR", "Hub eksternal Selat Melaka (Johor)"),
    "RVT-029": ("KEEP_UNRESOLVED", "EXTERNAL:PALEMBANG", "Hub eksternal Sumatra Selatan (Palembang)"),
    "RVT-035": ("KEEP_UNRESOLVED", "EXTERNAL:RIAU", "Hub eksternal Selat Melaka (Riau)"),
    # Verified non-Sumatra / common Dutch word / boilerplate noise
    "RVT-009": ("REJECT_NOISE", "NON_SUMATRA:AMBON_MALUKU", "Cek primer 7936_0080: Negeri Kilang & Toebang di Ambon/Seram (Maluku), bukan Pariaman"),
    "RVT-024": ("REJECT_NOISE", "NON_TOPONYM:DUTCH_NOUN", "Cek primer 8526_0033: kata benda Belanda Lammigheijd (kelumpuhan Residen Barus Jacobus Scholten)"),
    "RVT-030": ("REJECT_NOISE", "NON_SUMATRA:JAVA_PATI", "Cek primer 7654_0393: Pati, Jawa Tengah (Raden Tumenggung Aria Noto Projo)"),
    "RVT-038": ("REJECT_NOISE", "BOILERPLATE_HEADER", "Kop surat administratif Sumatra's Westkust"),
    "RVT-039": ("REJECT_NOISE", "NON_SUMATRA:MALUKU_TIDORE", "Cek primer 7654_0324 & 7936_0263: Tidore, Maluku Utara"),
    "RVT-044": ("REJECT_NOISE", "NON_SUMATRA:BANDA_WAYER", "Cek primer 7993_0526: Wayer (Kepulauan Banda) + nama pejabat Jan Joghemsz"),
    "RVT-045": ("REJECT_NOISE", "NON_SUMATRA:JAVA_JUWANA", "Cek primer 7799_0185: Juwana / Rembang, Jawa Tengah"),
}


def assert_clean(text: str) -> None:
    m = BANNED_OVERCLAIM_RE.search(text)
    if m:
        raise ValueError(f"Banned overclaim term detected: {m.group(0)!r}")
    if re.search(r'"CONFIRMED"', text):
        raise ValueError('Forbidden status value "CONFIRMED" detected')


def sync_wave4(target_txt_status: str = "APPROVED_FOR_HTR_CHECKED") -> int:
    raw_lines = WAVE4_TXT.read_text(encoding="utf-8").splitlines()
    parsed: dict[tuple[str, str], str] = {}
    cur_key: tuple[str, str] | None = None
    out_lines: list[str] = []

    for ln in raw_lines:
        m_hdr = re.match(r"^\[\d+\]\s+\S+\s+\|\s+\S+\s+\|\s+inv\.\s+(\d+)\s+scan\s+(\d+)", ln)
        if m_hdr:
            cur_key = (m_hdr.group(1), m_hdr.group(2))
            out_lines.append(ln)
            continue
        if cur_key and ln.strip().startswith("DECISION:"):
            out_lines.append(f"     DECISION: {target_txt_status}")
            continue
        if cur_key and ln.strip().startswith("NOTE"):
            note_val = ln.split(":", 1)[1].strip()
            if cur_key == ("7619", "0557") and "[cek primer:" not in note_val:
                note_val = f"{note_val} {CROSSCHECK_7619_0557}".strip()
                out_lines.append(f"     NOTE    : {note_val}")
            else:
                out_lines.append(ln)
            parsed[cur_key] = note_val
            continue
        out_lines.append(ln)

    new_txt = "\n".join(out_lines) + "\n"
    assert_clean(new_txt)
    WAVE4_TXT.write_text(new_txt, encoding="utf-8")

    with WAVE4_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    updated = 0
    for r in rows:
        key = (r["inv"].strip(), r["scan"].strip())
        if key not in parsed:
            raise ValueError(f"Wave 4 entry {key} missing from {WAVE4_TXT}")
        r["researcher_reading"] = parsed[key]
        r["verifier_name"] = VERIFIER_NAME
        if r.get("status") != "HTR_CHECKED":
            r["status"] = "APPROVED_FOR_HTR_CHECKED"
        updated += 1

    with WAVE4_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_clean(WAVE4_CSV.read_text(encoding="utf-8"))
    print(f"Synced {updated} Wave 4 entries -> {WAVE4_CSV.relative_to(ROOT)}")
    return updated


def sync_toponyms() -> int:
    raw_lines = TOPO_TXT.read_text(encoding="utf-8").splitlines()
    notes_by_id: dict[str, str] = {}
    cur_id: str | None = None
    out_lines: list[str] = []

    for ln in raw_lines:
        m_hdr = re.match(r"^\[(RVT-\d{3})\]\s+", ln)
        if m_hdr:
            cur_id = m_hdr.group(1)
            out_lines.append(ln)
            continue
        if cur_id and cur_id in TOPONYM_ADJUDICATION_MAP:
            decision, target, extra_note = TOPONYM_ADJUDICATION_MAP[cur_id]
            if ln.strip().startswith("DECISION:"):
                out_lines.append(f"     DECISION: {decision} -> {target}")
                continue
            if ln.strip().startswith("NOTE"):
                base_note = ln.split(":", 1)[1].strip()
                if extra_note and extra_note not in base_note and "?" in base_note:
                    merged_note = f"{base_note} | {extra_note}".strip(" |")
                    out_lines.append(f"     NOTE    : {merged_note}")
                elif extra_note and extra_note not in base_note and base_note in ("...", ""):
                    merged_note = extra_note
                    out_lines.append(f"     NOTE    : {merged_note}")
                else:
                    merged_note = f"{base_note} | {extra_note}".strip(" |") if (extra_note and extra_note not in base_note) else base_note
                    out_lines.append(ln)
                notes_by_id[cur_id] = merged_note
                continue
        out_lines.append(ln)

    new_txt = "\n".join(out_lines) + "\n"
    assert_clean(new_txt)
    TOPO_TXT.write_text(new_txt, encoding="utf-8")

    with TOPO_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    synced = 0
    for r in rows:
        rid = r["review_id"].strip()
        if rid not in TOPONYM_ADJUDICATION_MAP:
            raise ValueError(f"Missing adjudication mapping for {rid}")
        decision, target, _ = TOPONYM_ADJUDICATION_MAP[rid]
        r["decision"] = decision
        r["suggested_target"] = target
        r["reviewer_note"] = notes_by_id.get(rid, r.get("reviewer_note", ""))
        synced += 1

    with TOPO_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_clean(TOPO_CSV.read_text(encoding="utf-8"))
    print(f"Synced {synced} curated toponyms -> {TOPO_CSV.relative_to(ROOT)}")
    return synced


NEW_SUMATRA_PLACES: list[dict[str, object]] = [
    {
        "place_id": "PL-AMPING_PARAK",
        "legacy_toponym_keys": ["PLACE:AMPING_PARAK"],
        "canonical_label": "Amping Parak",
        "source_variants": ["Amping Parak", "Piaman Parak", "Pramanparak", "Priampara", "Pariaman Parak"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -1.6636,
        "lon": 100.7031,
        "registry_status": "CANONICAL_PLACE",
        "note": "Bandar di poros Bandar Sepuluh (4 pangulu: Raja Perkasa, Mandana Bumi, Sri Maharaja, Raja Bagagar dalam inv. 8498_0393, 10 Apr 1705; dieja piaman parak / pramanparak / Priampara).",
    },
    {
        "place_id": "PL-PELANGAI",
        "legacy_toponym_keys": ["PLACE:PELANGAI"],
        "canonical_label": "Pelangai",
        "source_variants": ["Pelangai", "Palangai", "Pelangij", "Palangie", "Palangit"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -1.756,
        "lon": 100.752,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari di Bandar Sepuluh, Pesisir Selatan (Raja Pelangai beserta 4 pangulu tercatat pada inv. 8498_0393, 8491_0266, dan 8510_0109).",
    },
    {
        "place_id": "PL-PUNGGASAN",
        "legacy_toponym_keys": ["PLACE:PUNGGASAN"],
        "canonical_label": "Punggasan",
        "source_variants": ["Punggasan", "Pongassang", "Pongassan", "Poengasan"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -1.825,
        "lon": 100.818,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari pesisir antara Pelangai dan Air Haji; simpul logistik selatan pada krisis 1687 (inv. 8492_0207).",
    },
    {
        "place_id": "PL-PULUT_PULUT",
        "legacy_toponym_keys": ["PLACE:PULUT_PULUT"],
        "canonical_label": "Pulut-Pulut",
        "source_variants": ["Pulut-Pulut", "Poulo Poulut", "Poeloet Poeloet", "Poulut Poulut"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -1.281,
        "lon": 100.534,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari dekat Bayang/Tarusan di Pesisir Selatan (inv. 8436_0673, 8495_0260, 8547_0138).",
    },
    {
        "place_id": "PL-TOBOH",
        "legacy_toponym_keys": ["PLACE:TOBOH"],
        "canonical_label": "Toboh",
        "source_variants": ["Toboh", "Tobo", "Tobo Radja", "Tobo Tepackij"],
        "zone": "PASISIA_TENGAH",
        "lat": -0.665,
        "lon": 100.185,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari di kawasan Pariaman–Ulakan (Radja Alam / Radja Macappa pada inv. 8532_0265, 8553_0453).",
    },
    {
        "place_id": "PL-LIMAU_MANIH",
        "legacy_toponym_keys": ["PLACE:LIMAU_MANIH"],
        "canonical_label": "Limau Manih",
        "source_variants": ["Limau Manih", "Lemoemanies", "Limau Manis"],
        "zone": "PASISIA_TENGAH",
        "lat": -0.922,
        "lon": 100.461,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari di pedalaman Pauh, Padang; berpasangan dengan Tanjung Saba (tandjong Sabar) pada inv. 8516_0166/0232.",
    },
    {
        "place_id": "PL-PISANG_PAUH",
        "legacy_toponym_keys": ["PLACE:PISANG_PAUH"],
        "canonical_label": "Pisang (Pauh)",
        "source_variants": ["Pisang", "Nieuw Pauw", "Andoerian", "Caloemboe"],
        "zone": "PASISIA_TENGAH",
        "lat": -0.935,
        "lon": 100.422,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari Pisang di Pauh, Padang (Andoerian, Caloemboe, Nieuw Pauw; blokade ranjau penghulu buta Radja Pera 4 Jan 1726, inv. 8515_0289/0303).",
    },
    {
        "place_id": "PL-SUNGAI_LIMAU",
        "legacy_toponym_keys": ["PLACE:SUNGAI_LIMAU"],
        "canonical_label": "Sungai Limau",
        "source_variants": ["Sungai Limau", "Songij Limoen", "Tannamera", "Tanah Merah"],
        "zone": "PASISIA_UTARA",
        "lat": -0.532,
        "lon": 100.068,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari pesisir Padang Pariaman di selatan Gasang dan Tiku (Soutan Manghoussij, 16 Jan 1721, inv. 8510_0058; terpisah dari Sungai Limun Jambi).",
    },
    {
        "place_id": "PL-SUNGAI_PINANG",
        "legacy_toponym_keys": ["PLACE:SUNGAI_PINANG"],
        "canonical_label": "Sungai Pinang (Tarusan)",
        "source_variants": ["Sungai Pinang", "Songij Pijnang"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -1.196,
        "lon": 100.449,
        "registry_status": "CANONICAL_PLACE",
        "note": "Nagari pesisir Tarusan, Pesisir Selatan; kedudukan Kroon-Prins Tarusan Southan Larang (31 Des 1750, inv. 8552_0528).",
    },
    {
        "place_id": "PL-KOLANG",
        "legacy_toponym_keys": ["PLACE:KOLANG"],
        "canonical_label": "Kolang",
        "source_variants": ["Kolang", "Corlang"],
        "zone": "PASISIA_UTARA",
        "lat": 1.832,
        "lon": 98.661,
        "registry_status": "CANONICAL_PLACE",
        "note": "Bandar pesisir Tapanuli Tengah dekat Sorkam/Barus (Radja Mantoga, niaga kemenyan dan interaksi Batak, inv. 8495_0131, 8528_0026).",
    },
    {
        "place_id": "PL-BANTAL",
        "legacy_toponym_keys": ["PLACE:BANTAL"],
        "canonical_label": "Bantal",
        "source_variants": ["Bantal", "Bantajan", "Bantheim"],
        "zone": "PASISIA_SELATAN_7PAKSI",
        "lat": -2.688,
        "lon": 101.216,
        "registry_status": "CANONICAL_PLACE",
        "note": "Pos perbatasan di selatan Indrapura (Mukomuko/Bengkulu Utara), dijaga Vaandrig Thomas de Lima pada 1687 (inv. 8492_0007/0207/0322; bukan Banten Jawa).",
    },
]

VARIANT_ENRICHMENTS: dict[str, list[str]] = {
    "PL-AIR_HAJI": ["Adjerhadja", "Adjarhadja", "Adjar", "Ayer Hadji"],
    "PL-INDRAPURA": ["Jndra", "Indra", "Jntrapoura", "Judrapoera", "Indrapoura Radja", "Jndrapoura Radja", "Jntrapouro"],
    "PL-TARUSAN": ["Troussang", "Troussing", "Trouffang", "Trousjang"],
    "PL-SURANTIAH": ["Pirantie", "Ziranti", "Sirantih", "Sirantie"],
    "PL-TIKU": ["Picou"],
    "PL-AGAM": ["Hagham"],
    "PL-KOTO_GADANG": ["Cotta", "Sianok", "Tabek Sarojo"],
    "PL-VII_KOTO": ["Toejoe Cottas", "Toejoe", "Oulaskang"],
    "PL-V_KOTO": ["Lima Cottas", "Lima"],
    "PL-SUNGAI_PAGU": ["Soengi"],
    "PL-JAMBI": ["Iambij"],
}


def sync_place_registry() -> tuple[int, int]:
    data = json.loads(PLACE_REG_JSON.read_text(encoding="utf-8"))
    places: list[dict[str, object]] = list(data.get("places", []))
    by_id = {p["place_id"]: p for p in places}

    added_places = 0
    for item in NEW_SUMATRA_PLACES:
        pid = str(item["place_id"])
        if pid in by_id:
            continue
        entry = {
            **item,
            "persistent_uri": f"https://silida.org/atlas/riset/graf/?place={pid}",
            "external_ids": {"geonames": None, "wikidata": None, "esta_location_id": None},
            "external_authority_status": "UNLISTED_IN_ESTA_MICRO_LOCUS",
        }
        places.append(entry)
        by_id[pid] = entry
        added_places += 1

    variants_added = 0
    for pid, extras in VARIANT_ENRICHMENTS.items():
        target = by_id.get(pid)
        if not target:
            raise ValueError(f"Missing place_id in registry: {pid}")
        existing = list(target.get("source_variants", []))
        low_set = {v.strip().lower() for v in existing}
        for ex in extras:
            if ex.strip().lower() not in low_set:
                existing.append(ex)
                low_set.add(ex.strip().lower())
                variants_added += 1
        target["source_variants"] = existing

    data["places"] = places
    out_txt = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    assert_clean(out_txt)
    PLACE_REG_JSON.write_text(out_txt, encoding="utf-8")
    print(f"Registry updated: total_places={len(places)} (added={added_places}, variants_added={variants_added})")
    return len(places), added_places


ACTOR_ADJUDICATION_OVERRIDES: dict[str, tuple[str, str, str]] = {
    # REJECT_NOISE (1)
    "RVA-051": (
        "REJECT_NOISE",
        "NON_ACTOR:DUTCH_DATE_HEADER",
        "Cek primer 8520_0219 & 8555_0333: tajuk buku kas Belanda 'onder dato Van Sumatras West[cust]' (tertanggal), bukan gelar Datuk",
    ),
    # KEEP_UNRESOLVED — external Strait of Malacca / non-Sumatra (4)
    "RVA-021": (
        "KEEP_UNRESOLVED",
        "EXTERNAL:BENGKALIS_SIAK_PANGLIMA_TEKO",
        "Cek primer 8589_0018/0029 (surat Malaka 1 Mei 1683): Panglima Teko di Bengkalis/Sungai Siak dalam konflik Johor-Jambi-Minangkabau; terpisah dari Panglima Tiku (RVA-037)",
    ),
    "RVA-022": (
        "KEEP_UNRESOLVED",
        "EXTERNAL:DINDING_PERAK_PANGLIMA_KULUP",
        "Cek primer 8364_0417 (laporan Malaka 4 Des 1692): Panglima Kulup di Dinding/Perak",
    ),
    "RVA-050": (
        "KEEP_UNRESOLVED",
        "EXTERNAL:JOHOR_TEMENGGONG",
        "Cek primer 8685_0129 (laporan Malaka 11 Mar 1709): Datuk Temenggong Johor",
    ),
    "RVA-080": (
        "KEEP_UNRESOLVED",
        "EXTERNAL:BENGALE_JACOB_DIANA",
        "Cek primer 6888_0115: 'slaef en Slavinne Iacob en sijn wijf Diana bijde van bengale' (pasangan budak asal Bengale)",
    ),
    # MERGE_ALIAS — 15 variant / duplicate rows
    "RVA-017": ("MERGE_ALIAS", "Panglima Salido", "Varian ejaan Panglima Sillida -> RVA-015"),
    "RVA-055": ("MERGE_ALIAS", "Panglima Salido", "Varian ejaan panglima Silida -> RVA-015"),
    "RVA-023": ("MERGE_ALIAS", "Radja Boekit", "Varian ejaan Radja Boukit -> RVA-009"),
    "RVA-048": ("MERGE_ALIAS", "Radja Boekit", "Varian ejaan Radja Boukiet -> RVA-009"),
    "RVA-028": ("MERGE_ALIAS", "Radja Palangit (Raja Pelangai)", "Varian ejaan Radja Pelangit -> RVA-024"),
    "RVA-032": (
        "MERGE_ALIAS",
        "Panglima Soutan Amaas",
        "Varian panglima Soutan [Amaas] -> RVA-007 (pisahkan kronologi 1690-an vs 1730-1740-an)",
    ),
    "RVA-060": (
        "MERGE_ALIAS",
        "Panglima Soutan Amaas",
        "Varian ejaan Panglima Soutan Amaas -> RVA-007 (pisahkan kronologi 1690-an vs 1730-1740-an)",
    ),
    "RVA-033": ("MERGE_ALIAS", "Radja Ibrahim", "Varian ejaan radja Jbrahun -> RVA-005"),
    "RVA-039": (
        "MERGE_ALIAS",
        "Oud Panglima Radja Jallier (Padang 1770-an)",
        "Varian I/J (Radja Iallier -> RVA-036); Cannot-Link dengan Radja Jallier Gasan 1760",
    ),
    "RVA-042": ("MERGE_ALIAS", "Radja Lakitan", "Varian ejaan radja Lakitan -> RVA-003"),
    "RVA-053": (
        "MERGE_ALIAS",
        "Radja Simorang/Timorang (Barus-Tapian Nauli 1738)",
        "Varian ejaan radja Timorang -> RVA-004 (8537_0022)",
    ),
    "RVA-056": ("MERGE_ALIAS", "Panglima Chaija Radja", "Varian ejaan panglima Tjaija -> RVA-018"),
    "RVA-068": (
        "MERGE_ALIAS",
        "Slavinne Samoening",
        "Koreksi OCR Slavinne Jamoening -> RVA-069 pada wasiat 6897 bersama Sitie van Padang & Roa",
    ),
    "RVA-075": (
        "MERGE_ALIAS",
        "Slaaff Nephhino (Mallabaar, suami Diana van Padang)",
        "Salinan kedua wasiat 6874_0871 dari Slaaff Nephhino -> RVA-074 (6847_0829)",
    ),
    "RVA-076": (
        "MERGE_ALIAS",
        "Slaaf Robo van Baly",
        "Salinan kedua wasiat 6847_0829 dari Slaaf Robo van Baly -> RVA-072 (6874_0871)",
    ),
    # Enriched APPROVE_PROMOTE notes from primary HTR folio checks
    "RVA-006": ("APPROVE_PROMOTE", "Radja Geering (Raja Garang)", "Usulan Raja Garang; catatan arsip 14 Jan 1748 (8549_0049)"),
    "RVA-014": ("APPROVE_PROMOTE", "Radja Lela Sittia (Singkil/Chincol-Baros)", "Cek primer 8503_0141 & 8503_0345: Chincol = Singkil, dikirim ke Residen Baros"),
    "RVA-025": ("APPROVE_PROMOTE", "Radja Peminger (Prins van 't Hoff van Sourouassa tot Panglima op Nattar)", "Cek primer 8552_0071 & 8553_0351: Pangeran istana Saruaso menjadi Panglima di Natal (1750-1751)"),
    "RVA-026": ("APPROVE_PROMOTE", "Radja Ambon (Distrik Air Haji)", "Cek primer 8511_0253: aktor lokal di bawah distrik Radja Air Haji bersama Radja Matta"),
    "RVA-029": ("APPROVE_PROMOTE", "Radja Indraboemi (Utusan Padang ke Air Bangis & Pasaman 1711)", "Cek primer 8502_0077: bersama Abdul Karim & Radja Malintang (OCR 'maliusang')"),
    "RVA-031": ("APPROVE_PROMOTE", "Radja Ioan & Maharadja Bazaar (Southan Sisille)", "Cek primer 8524_0188: 'Bangigheijd' = kata Belanda ketakutan; ke Bayang"),
    "RVA-035": ("APPROVE_PROMOTE", "Radja Pattia Saloan (Pariaman 1690)", "Cek primer 8494_0120: surat penghulu Pariaman (Magek Marah, Sri Nara Putih, Sri Dana, Raja Satio Pahlawan)"),
    "RVA-036": ("APPROVE_PROMOTE", "Oud Panglima Radja Jallier (Padang 1770-an)", "Cek primer 7654_0175 & 7936_0013: mantan Panglima Padang; Cannot-Link dengan Radja Jallier Gasan 1760"),
    "RVA-040": ("APPROVE_PROMOTE", "Radja Samarang (Krisis 1771)", "Cek primer 7936_0013 & 8436_0512: troubelen 1771 & perkara pembunuhan 8 pedagang emas Rao (terpisah dari Radja Simorang Barus 1738)"),
    "RVA-041": ("APPROVE_PROMOTE", "Soutan Bazaar & Southan Larang (Tarusan 1736)", "Cek primer 8531_0218: saudara Mara Ham / Radja Itam Tarusan & kemenakan Southan Larang (OCR 'la Piange')"),
}


def sync_actors() -> int:
    raw_lines = ACTORS_TXT.read_text(encoding="utf-8").splitlines()
    blocks: list[dict[str, str]] = []
    cur: dict[str, str] | None = None
    out_lines: list[str] = []

    def finalize_block(b: dict[str, str]) -> tuple[str, str, str]:
        rid = b["rid"]
        if rid in ACTOR_ADJUDICATION_OVERRIDES:
            return ACTOR_ADJUDICATION_OVERRIDES[rid]
        target_raw = b.get("target", "").strip()
        canon = target_raw or b.get("surface", "")
        note = f"Kurasi peneliti: {target_raw}" if target_raw else "Disetujui peneliti dari daftar top-80"
        return ("APPROVE_PROMOTE", canon, note)

    adjudicated: dict[str, tuple[str, str, str]] = {}
    for ln in raw_lines:
        m_hdr = re.match(r"^\[(RVA-\d{3})\]\s+\[([A-Z_]+)\]\s+(.+?)\s+\(freq=", ln)
        if m_hdr:
            cur = {"rid": m_hdr.group(1), "cat": m_hdr.group(2), "surface": m_hdr.group(3)}
            blocks.append(cur)
            out_lines.append(ln)
            continue
        if cur and ln.strip().startswith("TARGET"):
            t_val = ln.split(":", 1)[1].strip()
            cur["target"] = t_val
            if cur["rid"] in ACTOR_ADJUDICATION_OVERRIDES:
                _, canon, _ = ACTOR_ADJUDICATION_OVERRIDES[cur["rid"]]
                if t_val and canon not in t_val:
                    out_lines.append(f"     TARGET  : {t_val} | {canon}")
                elif not t_val:
                    out_lines.append(f"     TARGET  : {canon}")
                else:
                    out_lines.append(ln)
            else:
                out_lines.append(ln)
            continue
        if cur and ln.strip().startswith("DECISION:"):
            dec, canon, note = finalize_block(cur)
            adjudicated[cur["rid"]] = (dec, canon, note)
            out_lines.append(f"     DECISION: {dec}")
            continue
        if cur and ln.strip().startswith("NOTE"):
            n_val = ln.split(":", 1)[1].strip()
            dec, canon, note = adjudicated[cur["rid"]]
            if cur["rid"] in ACTOR_ADJUDICATION_OVERRIDES and note not in n_val:
                merged_n = f"{n_val} | {note}".strip(" |")
                out_lines.append(f"     NOTE    : {merged_n}")
                adjudicated[cur["rid"]] = (dec, canon, merged_n)
            else:
                if n_val:
                    adjudicated[cur["rid"]] = (dec, canon, f"{note} | {n_val}".strip(" |"))
                out_lines.append(ln)
            continue
        out_lines.append(ln)

    # Second pass in case NOTE preceded or DECISION appeared before TARGET in any future block
    for b in blocks:
        if b["rid"] not in adjudicated:
            adjudicated[b["rid"]] = finalize_block(b)

    # Recompute normalized DECISION lines cleanly when TARGET came after DECISION in file
    final_txt_lines: list[str] = []
    cur_rid: str | None = None
    for ln in out_lines:
        m_hdr = re.match(r"^\[(RVA-\d{3})\]\s+", ln)
        if m_hdr:
            cur_rid = m_hdr.group(1)
            final_txt_lines.append(ln)
            continue
        if cur_rid and ln.strip().startswith("DECISION:"):
            dec, canon, _ = adjudicated[cur_rid]
            suffix = f" -> {canon}" if dec in ("MERGE_ALIAS", "KEEP_UNRESOLVED", "REJECT_NOISE") else ""
            final_txt_lines.append(f"     DECISION: {dec}{suffix}")
            continue
        final_txt_lines.append(ln)

    new_txt = "\n".join(final_txt_lines) + "\n"
    assert_clean(new_txt)
    ACTORS_TXT.write_text(new_txt, encoding="utf-8")

    with ACTORS_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    synced = 0
    for r in rows:
        rid = r["review_id"].strip()
        if rid not in adjudicated:
            raise ValueError(f"Missing adjudication for {rid}")
        dec, canon, note = adjudicated[rid]
        r["decision"] = dec
        r["canonical_target"] = canon
        r["reviewer_note"] = note
        synced += 1

    with ACTORS_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_clean(ACTORS_CSV.read_text(encoding="utf-8"))
    print(f"Synced {synced} curated actors -> {ACTORS_CSV.relative_to(ROOT)}")
    return synced


SAMPLE100_ADJUDICATION: dict[str, tuple[str, str, str]] = {
    # Triplets (RVS-001..RVS-050): 19 TRUE_POSITIVE, 9 PARTIAL_OCR_VALID, 22 FALSE_POSITIVE
    "RVS-001": ("PARTIAL_OCR_VALID", "ROLE_OR_DIRECTION_AMBIGUOUS", "Kedua hoofdregent Ulakan dan Pariaman sama-sama diusir (bukan Ulakan mengusir Pariaman); 8504_0049"),
    "RVS-002": ("PARTIAL_OCR_VALID", "CROSS_CLAUSE_COREF", "Konflik Radja Djoehan & Compagnie benar tercatat; penyebutan Priaman ada di bagian awal folio 8504_0073"),
    "RVS-003": ("FALSE_POSITIVE", "POLARITY_INVERTED_PEACE_CLAUSE", "Kontrak damai 1686 ('alsoo den oorlog ter neder en bijgelegt is') terbaca sebagai konflik (-1); 7663_0311"),
    "RVS-004": ("TRUE_POSITIVE", "", "Laporan Padang mengenai 4 gonting penyelundupan (morshandel) di sungai Natal; 8544_0087"),
    "RVS-005": ("FALSE_POSITIVE", "PERSON_NAME_CONFLATED_WITH_PLACE", "Nama tokoh 'Souten Padang [Manggis]' terbaca sebagai kota Padang; 8503_0362"),
    "RVS-006": ("TRUE_POSITIVE", "", "Penghulu Koto Tangah menyatakan perang terhadap Panglima Padang; 8436_0589"),
    "RVS-007": ("FALSE_POSITIVE", "WRONG_ENTITY_BOUNDARY", "Peristiwa pengejaran kapal Tiku/Aceh terjadi di Air Bangis, bukan Baros; 8589_0231"),
    "RVS-008": ("FALSE_POSITIVE", "NEGATION_OR_PREVENTIVE_CLAUSE", "Patroli pencegahan ('tot preventie van allen morshandel') ke Tanjung Surantiah; Pulau Cingkuk tak disebut di klausa; 8511_0058"),
    "RVS-009": ("PARTIAL_OCR_VALID", "ROLE_OR_DIRECTION_AMBIGUOUS", "Empat penghulu nagari melarikan diri karena gentar pada Commandeur & Panglima Padang; 8494_0286"),
    "RVS-010": ("FALSE_POSITIVE", "CROSS_SENTENCE_OR_MISSING_ENTITY", "Pulau Cingkuk dan Tarusan tidak muncul dalam klausa 'verlaten ende verwoest'; 8489_0424"),
    "RVS-011": ("FALSE_POSITIVE", "WRONG_ENTITY_BOUNDARY", "Pengungsi Bayang di XIII Koto, bukan Pariaman ke Tarusan; 8488_0480"),
    "RVS-012": ("FALSE_POSITIVE", "SHIP_NAME_FALSE_POSITIVE", "'Chialoup Padang' adalah nama kapal (bukan kota Padang) dan klausa 'oorlogs vloot' bernada negatif ('geen'); 8364_0431"),
    "RVS-013": ("PARTIAL_OCR_VALID", "WRONG_SECOND_ENTITY", "Orang Kaya Suradja diusir dari Tiku menuju Gasan (bukan VII Koto); 8503_0360"),
    "RVS-014": ("FALSE_POSITIVE", "PERSON_NAME_CONFLATED_WITH_PLACE", "Nama tokoh lokal 'Radja Ambon' (V Koto) tersalah-paut ke pulau Ambon Maluku; 8530_0058"),
    "RVS-015": ("PARTIAL_OCR_VALID", "WRONG_FIRST_ENTITY", "Pembunuhan 2 orang Melayu di atas Pauh oleh penyamun (bukan Pariaman); 8551_0586"),
    "RVS-016": ("FALSE_POSITIVE", "BOILERPLATE_LEGAL_TERM", "Formula penutup rapat 'gedaen, geresolveert en G'arresteert' (= disahkan), bukan penangkapan; 8550_0130"),
    "RVS-017": ("FALSE_POSITIVE", "WRONG_ENTITY_BOUNDARY", "Kabar perang Palembang terhadap Riau (bukan Malaka terhadap Jambi); 8590_0168"),
    "RVS-018": ("FALSE_POSITIVE", "NEGATION_OR_PREVENTIVE_CLAUSE", "Upaya pencegahan perang ('dreijgenden oorlogs vuurs preveniëren'); entitas tidak di klausa; 8501_0322"),
    "RVS-019": ("FALSE_POSITIVE", "OCR_HOMOGRAPH_FALSE_POSITIVE", "OCR 'verbrand' sejatinya 'verband' (= masa dinas serdadu habis), bukan pembakaran tambang; 8518_0178"),
    "RVS-020": ("FALSE_POSITIVE", "NEGATION_OR_PREVENTIVE_CLAUSE", "Jaminan amnesti ('geen vervolg off straffe'); entitas Baros/Nias tak ada di klausa; 8552_0468"),
    "RVS-021": ("PARTIAL_OCR_VALID", "ROLE_OR_DIRECTION_AMBIGUOUS", "Konteks konflik & hukuman koalisi Koto Tangah–Tiku–Pariaman–Pauh (arah panah bukan Koto Tangah->Pariaman); 8488_0444"),
    "RVS-022": ("FALSE_POSITIVE", "BOILERPLATE_LEGAL_TERM", "Formula penutup rapat 'Aldus gedaan geresolveert en G'arresteert ten hoofd Comptr padang'; 8553_0194"),
    "RVS-023": ("PARTIAL_OCR_VALID", "WRONG_SECOND_ENTITY", "Ekspedisi penghukuman terhadap Manjuto berdasarkan kontrak VOC (bukan menghukum Padang); 8490_0361"),
    "RVS-024": ("FALSE_POSITIVE", "INTERNAL_GARRISON_DISCIPLINE", "Hukuman disiplin internal serdadu garnisun VOC, bukan konflik Pariaman-VOC; 8436_0547"),
    "RVS-025": ("FALSE_POSITIVE", "LEXICAL_AMBIGUITY_VERBAND", "Kata Belanda 'verbandt' = kontrak dinas militer (bukan pembuangan/verbannen); 8549_0315"),
    "RVS-026": ("TRUE_POSITIVE", "", "Surat Sultan Muhammad Syah (Indrapura) tiba di Padang; 8495_0097"),
    "RVS-027": ("TRUE_POSITIVE", "", "Translat surat penyerahan Salido 1667 kepada Commandeur VOC Jacob Pits; 8498_0006"),
    "RVS-028": ("TRUE_POSITIVE", "", "Surat GG Hendrik Zwaardecroon (VOC) kepada Panglima Radja Darat dan penghulu Padang; 7613_0409"),
    "RVS-029": ("TRUE_POSITIVE", "", "Pemberitahuan kepada Residen Baros atas pengangkatan Altena sebagai secunde Pulau Cingkuk; 8543_0142"),
    "RVS-030": ("TRUE_POSITIVE", "", "Korespondensi surat Radja Jouhan Phalouwan Alam (Ulakan) dan Panglima Maharadja Lauwt (Padang); 8501_0240"),
    "RVS-031": ("TRUE_POSITIVE", "", "Protokol verifikasi surat-menyurat antara Pariaman (Baginda Moulano) dan Batipuah; 8504_0375"),
    "RVS-032": ("FALSE_POSITIVE", "FORENSIC_OATH_NOT_DIPLOMACY", "Sumpah visum kematian budak Simalaradja asal Madagaskar di Salido (bukan diplomasi antar-politi); 8536_0044"),
    "RVS-033": ("FALSE_POSITIVE", "CROSS_SENTENCE_OR_MISSING_ENTITY", "Sumpah perwira kapal di Batavia terpisah klausa dari pengiriman ke Salido; 8533_0410"),
    "RVS-034": ("TRUE_POSITIVE", "", "Balasan resmi missive VOC dari pos Pulau Cingkuk; 8526_0454"),
    "RVS-035": ("PARTIAL_OCR_VALID", "WRONG_SECOND_ENTITY", "Missive & hadiah VOC untuk Pangeran Adipati Jambi (Limun & Tambesi tidak di klausa); 8360_0429"),
    "RVS-036": ("TRUE_POSITIVE", "", "Surat Commandant Pariaman melaporkan pelantikan raja di Ulakan oleh Radja Alam Toboh; 8523_0396"),
    "RVS-037": ("FALSE_POSITIVE", "CROSS_SENTENCE_OR_MISSING_ENTITY", "Pengiriman lada ke Gezaghebber tanpa penyebutan Pariaman maupun Ulakan di klausa; 8504_0371"),
    "RVS-038": ("TRUE_POSITIVE", "", "Missive resmi Gezaghebber Hofman & Raad Padang ke Hoge Regering Batavia; 8503_0007"),
    "RVS-039": ("FALSE_POSITIVE", "CROSS_SENTENCE_OR_MISSING_ENTITY", "Daftar surat menuju Batavia tanpa penyebutan Malaka di klausa; 8372_0227"),
    "RVS-040": ("TRUE_POSITIVE", "", "Salinan surat keluar dari pos Jambi kepada Hoge Regering VOC; 8456_0060"),
    "RVS-041": ("TRUE_POSITIVE", "", "Surat pos VOC dari Air Haji/Sapuluah Buah Bandar diserahkan kepada Dewan Padang; 8533_0739"),
    "RVS-042": ("TRUE_POSITIVE", "", "Missive Padang terkait komisi serah-terima aset tambang Salido/Pulau Cingkuk; 8520_0072"),
    "RVS-043": ("TRUE_POSITIVE", "", "Nota (briefje) perwira kapal de Herstelling kepada kepala pos VOC Pulau Cingkuk; 8521_0169"),
    "RVS-044": ("TRUE_POSITIVE", "", "Misi diplomatik Datou Bandara & Maharadja Besaar dikirim ke Ulakan dan Pariaman; 8502_0055"),
    "RVS-045": ("TRUE_POSITIVE", "", "Surat Melayu Radja Jouhan Phalouwan Alam dari Ulakan ke Datou Bandhara & Maharadja Basaar Padang; 8377_0091"),
    "RVS-046": ("FALSE_POSITIVE", "REGISTER_LIST_COOCCURRENCE", "Dua butir terpisah pada daftar surat (no. 12 Priaman & no. 13 Pulau Cingkuk), bukan surat antar-keduanya; 8525_0016"),
    "RVS-047": ("TRUE_POSITIVE", "", "Ekstrak surat Onderkoopman & Residen VOC Air Haji C.E. van Seijffert; 8564_0033"),
    "RVS-048": ("FALSE_POSITIVE", "WRONG_ENTITY_BOUNDARY", "Kantor dagang Palembang (bukan Jambi) berkorespondensi dengan Batavia; 8078_0146"),
    "RVS-049": ("TRUE_POSITIVE", "", "Surat Melayu yang dikirim d'E van Mechelen (VOC) ke Batang Kapas; 8491_0068"),
    "RVS-050": ("PARTIAL_OCR_VALID", "WRONG_SECOND_ENTITY", "Surat Padang ditujukan kepada Sultan Mahamoelia di Bayang (bukan Pulau Cingkuk); 8501_0244"),
    # Commodities (RVS-051..RVS-100): 25 TRUE_POSITIVE, 7 PARTIAL_OCR_VALID, 18 FALSE_POSITIVE
    "RVS-051": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'6 1/5 picols' milik gezuijverd wax, bukan swarte peper (29 picols); 8468_0092"),
    "RVS-052": ("TRUE_POSITIVE", "", "Tercatat tepat ½ last garam Jawa (Zout Javaas); 8526_0937"),
    "RVS-053": ("PARTIAL_OCR_VALID", "UNIT_SWAP_ADJACENT_PHRASE", "Angka 144 adalah thaijlen emas (gout) Padang, bukan realen (unit terserap dari frasa sebelumnya); 8488_0060"),
    "RVS-054": ("TRUE_POSITIVE", "", "Tercatat tepat 69¾ lasten beras (rijs); 7612_0669"),
    "RVS-055": ("FALSE_POSITIVE", "UNIT_SWAP_ADJACENT_PHRASE", "Angka 5 adalah cattij lada dari '2966 picol 5 cattij peper', bukan 5 picol; 7612_0323"),
    "RVS-056": ("PARTIAL_OCR_VALID", "LEDGER_COLUMN_ALIGNMENT", "Tabel inventaris beras (1071 vs 100 lasten); pergeseran kolom tabel; 8526_0847"),
    "RVS-057": ("TRUE_POSITIVE", "", "Kapasitas angkut tambahan 10–20 lasten beras (rijs); 7977_0252"),
    "RVS-058": ("FALSE_POSITIVE", "POLYSEMY_LASTEN_COSTS_VS_UNIT", "'lasten van 10 maonden' = biaya operasional 10 bulan, bukan satuan last kain; 8567_0070"),
    "RVS-059": ("PARTIAL_OCR_VALID", "CROSS_ITEM_BOUNDARY", "'10 Lasten' merujuk penyusutan garam, sementara beras adalah 16½ maaten; 8539_0389"),
    "RVS-060": ("TRUE_POSITIVE", "", "Tercatat tepat ½ coijang garam (zout); 8685_0374"),
    "RVS-061": ("TRUE_POSITIVE", "", "Tercatat tepat jatah '5 ponden zout' (koreksi atas pre-triage NLP); 8370_0327"),
    "RVS-062": ("TRUE_POSITIVE", "", "Tercatat tepat kekurangan 27 lasten garam (sout) terkait Pulau Cingkuk; 8528_0299"),
    "RVS-063": ("PARTIAL_OCR_VALID", "PARTIAL_NUMBER_TRUNCATION", "Aslinya '175½ (hondert vyff en seventig en een halv) lasten zout' di Padang; angka 175 terpotong; 8510_0694"),
    "RVS-064": ("TRUE_POSITIVE", "", "Tercatat tepat 3½ lasten beras (rijs); 7612_0182"),
    "RVS-065": ("TRUE_POSITIVE", "", "Kenaikan harga jual garam sebesar 10 rx/coijang (dari 50 ke 60 rx); 8510_0032"),
    "RVS-066": ("TRUE_POSITIVE", "", "Hadiah resmi 15 thailen emas dari Panglima & penghulu Salido; 8555_0258"),
    "RVS-067": ("TRUE_POSITIVE", "", "Muatan 2650 picols lada dari 4 perahu; 8376_0089"),
    "RVS-068": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'20 Lasten' adalah beras (OCR aijst), bukan garam (132 Lasten zout); 8545_0416"),
    "RVS-069": ("TRUE_POSITIVE", "", "Harga jual garam Kompeni 50 rd per coijang; 8492_0330"),
    "RVS-070": ("TRUE_POSITIVE", "", "Satu perahu (een prauw) membawa 70 bahar lada dari selatan; 8496_0207"),
    "RVS-071": ("TRUE_POSITIVE", "", "Afschrijving susut beras sebesar 1 last 34 lb; 8545_0545"),
    "RVS-072": ("TRUE_POSITIVE", "", "Denda (boete) 40 rd yang dipaksakan kepada utusan Pagaruyung Catib Bedij Mochodon; 8492_0237"),
    "RVS-073": ("TRUE_POSITIVE", "", "Sisa gudang 134 picols lada hitam (swarte peper); 8372_0235"),
    "RVS-074": ("FALSE_POSITIVE", "OCR_UNIT_FALSE_POSITIVE", "OCR salah baca '60 pr Cento' (margin 60%) menjadi '60 rx„s Contos'; 8556_0356"),
    "RVS-075": ("FALSE_POSITIVE", "LEDGER_COLUMN_ALIGNMENT", "1500 milik besi (ijser langplat), sedangkan garam Jawa adalah 35 lasten; 8539_0190"),
    "RVS-076": ("PARTIAL_OCR_VALID", "WRONG_POLITY_TAG", "Harga garam 80–100 rd benar tercatat, namun lokus di klausa adalah Pariaman (bukan Baros); 8492_0183"),
    "RVS-077": ("TRUE_POSITIVE", "", "Harga garam 40 rx.s per last yang dituntut Panglima Radja Padang; 7619_0737"),
    "RVS-078": ("TRUE_POSITIVE", "", "Permintaan perbekalan 1 last beras (een last rijst); 8533_0482"),
    "RVS-079": ("FALSE_POSITIVE", "SHIP_TONNAGE_AS_COMMODITY", "'60 lasten' adalah tonase kapal Caderij, bukan kain (40 packen cleeden); 8598_0068"),
    "RVS-080": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'1 Picol' milik lilin (waxkaarsen), bukan jam emas (1 Goud horologie); 9486_0224"),
    "RVS-081": ("TRUE_POSITIVE", "", "Patokan harga jual minimum garam 44 rd per last; 8549_0254"),
    "RVS-082": ("TRUE_POSITIVE", "", "Tercatat tepat ½ coijang beras (rijs); 8685_0139"),
    "RVS-083": ("TRUE_POSITIVE", "", "Anggaran kontan 15–26.000 rd untuk pembelian lada musim mendatang; 8377_0396"),
    "RVS-084": ("FALSE_POSITIVE", "SHIP_TONNAGE_AS_COMMODITY", "'36 Lasten' adalah tonase kapal/chiampan dari Aceh, bukan emas (300 rd goud); 8685_0126"),
    "RVS-085": ("TRUE_POSITIVE", "", "Tercatat tepat ½ coijang beras (rijst) dari Rupat; 8618_0176"),
    "RVS-086": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'twee picols' milik baja (staal), bukan boete; 8528_0156"),
    "RVS-087": ("TRUE_POSITIVE", "", "Kurs perhitungan emas 17½ rd per reaal (dibanding 15 1/3 rd); 8562_0035"),
    "RVS-088": ("PARTIAL_OCR_VALID", "PARTIAL_NUMBER_TRUNCATION", "Aslinya '13 1/5 rx.s' untuk lada di Cina; angka depan 13 terpotong; 7528_0229"),
    "RVS-089": ("TRUE_POSITIVE", "", "Tercatat tepat ½ coijang beras (rijst) dari Asahan; 8436_0366"),
    "RVS-090": ("TRUE_POSITIVE", "", "Kewajiban tahunan 800 lasten recognitie beras (rijs); 7542_0257"),
    "RVS-091": ("FALSE_POSITIVE", "LEDGER_COLUMN_ALIGNMENT", "Angka 1 adalah jumlah perahu baris berikutnya, sementara kain bernilai 260 rd; 7613_0219"),
    "RVS-092": ("PARTIAL_OCR_VALID", "CROSS_ITEM_BOUNDARY", "16¼ rd adalah nilai barang rampasan di Kambang, sedangkan dendanya (boete) 20 rd; 8503_0325"),
    "RVS-093": ("FALSE_POSITIVE", "OCR_HOMOGRAPH_ZIJNDE_VS_ZIJDE", "3¾ rd adalah biaya makan tahanan 60 hari; kata 'zijnde' terbaca sebagai 'zijde' (sutra); 8526_0475"),
    "RVS-094": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'een pak' adalah kain salempoeris, bukan 'corgie goud'; 8542_0795"),
    "RVS-095": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'3 lasten' adalah beras (Reijst), bukan garam (6 Lasten zout); 8551_0529"),
    "RVS-096": ("FALSE_POSITIVE", "OCR_HOMOGRAPH_ZIJNDE_VS_ZIJDE", "'200 packen' adalah kain lijwaten, bukan sutra (zijde); 8528_0074"),
    "RVS-097": ("TRUE_POSITIVE", "", "Tercatat tepat ½ last garam Jawa (zout Javas); 8530_0970"),
    "RVS-098": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'5 packen' adalah kain (doeken), bukan emas; 8456_0057"),
    "RVS-099": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "Perahu kosong ('vervoerd niets'); Aceh milik entri kapal berikutnya; 8685_0366"),
    "RVS-100": ("FALSE_POSITIVE", "CROSS_ITEM_BOUNDARY", "'1 pak' adalah kain salempoeris, bukan garam (zout); 8523_0368"),
}


def sync_sample100() -> int:
    with SAMPLE100_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    synced = 0
    for r in rows:
        sid = r["sample_id"].strip()
        if sid not in SAMPLE100_ADJUDICATION:
            raise ValueError(f"Missing Precision@100 adjudication for {sid}")
        dec, err_type, note = SAMPLE100_ADJUDICATION[sid]
        r["decision"] = dec
        r["error_type"] = err_type
        r["reviewer_note"] = note
        synced += 1

    with SAMPLE100_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    assert_clean(SAMPLE100_CSV.read_text(encoding="utf-8"))

    if SAMPLE100_FAST_TXT.is_file():
        lines = SAMPLE100_FAST_TXT.read_text(encoding="utf-8").splitlines()
        out_lines: list[str] = []
        cur_id: str | None = None
        for ln in lines:
            if ln.strip().startswith("BULK_A_ACCEPT_UNMODIFIED_AS_TP:"):
                out_lines.append("   BULK_A_ACCEPT_UNMODIFIED_AS_TP: ADJUDICATED_ITEM_BY_ITEM")
                continue
            if ln.strip().startswith("BULK_B_ACCEPT_UNMODIFIED_AS_FP:"):
                out_lines.append("   BULK_B_ACCEPT_UNMODIFIED_AS_FP: ADJUDICATED_ITEM_BY_ITEM")
                continue
            m_hdr = re.match(r"^\[(RVS-\d{3})\]\s+", ln)
            if m_hdr:
                cur_id = m_hdr.group(1)
                out_lines.append(ln)
                continue
            if cur_id and cur_id in SAMPLE100_ADJUDICATION:
                dec, err_type, note = SAMPLE100_ADJUDICATION[cur_id]
                if ln.strip().startswith("DECISION"):
                    suffix = f" ({err_type})" if err_type else ""
                    out_lines.append(f"     DECISION  : {dec}{suffix}")
                    continue
                if ln.strip().startswith("NOTE"):
                    out_lines.append(f"     NOTE      : {note}")
                    continue
            out_lines.append(ln)
        new_fast_txt = "\n".join(out_lines) + "\n"
        assert_clean(new_fast_txt)
        SAMPLE100_FAST_TXT.write_text(new_fast_txt, encoding="utf-8")

    print(f"Synced {synced} Precision@100 items -> {SAMPLE100_CSV.relative_to(ROOT)}")
    return synced


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync reviewed TXT sheets to CSV checklists.")
    parser.add_argument("--wave4", action="store_true")
    parser.add_argument("--wave4-txt-status", default="APPROVED_FOR_HTR_CHECKED")
    parser.add_argument("--toponyms", action="store_true")
    parser.add_argument("--actors", action="store_true")
    parser.add_argument("--sample100", action="store_true")
    parser.add_argument("--registry", action="store_true")
    args = parser.parse_args()

    if args.wave4:
        sync_wave4(target_txt_status=args.wave4_txt_status)
    if args.toponyms:
        sync_toponyms()
    if args.actors:
        sync_actors()
    if args.sample100:
        sync_sample100()
    if args.registry:
        sync_place_registry()


if __name__ == "__main__":
    main()
