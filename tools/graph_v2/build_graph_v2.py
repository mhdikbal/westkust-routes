#!/usr/bin/env python3
"""Pembangun deterministik Graf Wilayah–Aktor–Bukti v2 (`graph_v2_data.json`).

Menyatukan tanpa melebur identitas lintas korpus:
1. G6 Adjudicated (`build_graph_view.build_view(decisions_csv=RESEARCHER_DECISIONS_G6.csv, apply_relations=True)`)
2. Place Registry v2 (`westkust_places_v2.json`, termasuk `PL-UMUM`) + `title_lines_v2.json` + `researcher_glosses_v2.json`
3. Ranji 3D (`viz_data.json`: `holders` multi-tempat, `edges`, `alliance_edges` 12 relasi, `ranji_graph_candidates.csv`, `title_form_candidates.csv`)
4. Enklave Tambang Salido (`enclosure_data.json`: `20/20` Tier 1 NA + `17` GT_PAGEXML_NA + `23` VOC-MC + `25` Raad van Justitie + `18` ship_manifests + `8` CARE + transkripsi 1682-1738 + Pos Kroonenburg)
5. Politik Pasisia, Krisis EIC 1686-1687, Dewan Padang 1698 (anti-konflasi), Jalur Pagaruyung (1641-1713), & `TAMBO_ADAT_SEBAGAI_GEJALA`

Kontrak keras:
- Tidak mengubah G6 baseline `person_place_graph_source.json` maupun prototipe 8089.
- `identity_status` dan `relation_status` selalu dipisah.
- Nol kata overclaim di prose hasil generator (`terbukti`, `identik`, `mutlak`, `confirmed`).
"""
import csv
import hashlib
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from graph_adjudication import build_graph_view as BGV  # noqa: E402

PLACES_V2_PATH = ROOT / "data/research/place_registry/westkust_places_v2.json"
TITLE_LINES_V2_PATH = ROOT / "data/research/graph/adjudication/title_lines_v2.json"
GLOSSES_V2_PATH = ROOT / "data/research/graph/adjudication/researcher_glosses_v2.json"
DECISIONS_G6_PATH = ROOT / "data/research/graph/adjudication/RESEARCHER_DECISIONS_G6.csv"
VIZ_DATA_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
RANJI_CAND_PATH = ROOT / "data/research/adat_tree/ranji_graph_candidates.csv"
TITLE_CAND_PATH = ROOT / "data/research/adat_tree/title_form_candidates.csv"
ENCLOSURE_DATA_PATH = ROOT / "tools/enclosure_salido/web/data/enclosure_data.json"
ENCLOSURE_WEB_DATA_DIR = ROOT / "tools/enclosure_salido/web/data"
ENCLOSURE_GEOJSON_FILES = ("paksi_pesisir_selatan_v1.geojson", "banda_sapuluah_v1.geojson")
MODEL2_MARKOV_AUDIT_PATH = ROOT / "data/export/model2_markov_audit.json"
LINIMASA_EVENTS_PATH = ROOT / "data/research/linimasa_events.csv"
HAWKES_ONTO_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/HAWKES_BASELINE_V2_ACTOR_ACTION_OUTCOME_ONTOLOGY.csv"
HAWKES_STRATUM_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/model_input_candidate/HAWKES_V2_141_ROW_STRATUM_ASSIGNMENT.csv"
PALEOGRAPHY_QUEUE_PATH = ROOT / "data/research/paleography_verification_queue.csv"
ETNOGRAFI_DATA_SRC = ROOT / "tools/etnografi_swk/out/etnografi_data.json"
SURAT_DATA_SRC = ROOT / "tools/surat_swk/out/surat_data.json"
NAGARI_CROSSWALK_PATH = ROOT / "data/research/etnografi_swk/swk_nagari_soekoe_crosswalk.csv"
DEFAULT_OUT = ROOT / "tools/graph_v2/web/data/graph_v2_data.json"

TIER1_PACKETS_20 = {
    "HTR-P1-21": "8492_0274",
    "HTR-P2-08": "8366_0014",
    "HTR-P2-14": "8526_0638",
    "HTR-P2-09": "8510_0030",
    "HTR-P2-02": "8495_0037",
    "HTR-P2-03": "8495_0039",
    "HTR-P2-17": "9372_0023",
    "HTR-SLV-01": "8491_0098",
    "HTR-SLV-02": "8496_0114",
    "HTR-SLV-03": "6891_0683",
    "HTR-SLV-04": "6891_0685",
    "HTR-SLV-05": "6855_0612",
    "HTR-SLV-06": "6855_0613",
    "HTR-SLV-07": "6854_0765",
    "HTR-P1-01": "7964_0055",
    "HTR-P1-07": "7964_0039",
    "HTR-P1-08": "7964_0056",
    "HTR-P1-09": "7964_0041",
    "HTR-P1-05": "8488_0403",
    "HTR-P1-16C": "8490_0270",
}

YEAR_RE = re.compile(r"\b(1[567]\d{2})\b")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _load_verified_paleography_scans(queue_path: Path = PALEOGRAPHY_QUEUE_PATH) -> set[str]:
    if not queue_path.exists():
        return set()
    scans: set[str] = set()
    with queue_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            status = (row.get("verification_status") or "").strip().upper()
            inv_scan = (row.get("inv_scan") or "").strip()
            if status in ("VERIFIED_MATCH", "VERIFIED_CORRECTED") and inv_scan:
                scans.add(inv_scan)
    return scans


def _promote_verified_htr_tier(tier: str, text: str, verified_pool: set[str]) -> str:
    if tier != "HTR_UNCHECKED" or not text:
        return tier
    for scan in verified_pool:
        if scan in text:
            return "HTR_DIVERIFIKASI_PENELITI"
    return tier


def _infer_ranji_tier(loc: dict | None, note: str = "", verified_scans: set[str] | None = None) -> str:
    loc = loc or {}
    combined = f"{loc.get('file', '')} {loc.get('volume', '')} {note}"
    verified_pool = set(TIER1_PACKETS_20.values()) | (verified_scans if verified_scans is not None else _load_verified_paleography_scans())
    for scan in verified_pool:
        if scan in combined:
            return "HTR_DIVERIFIKASI_PENELITI"
    if "htr_extracts" in combined or "HTR_UNCHECKED" in combined or "BELUM_DIPERIKSA" in combined:
        return "HTR_UNCHECKED"
    vol = str(loc.get("volume", "")).strip().upper()
    if re.match(r"^NA\d+", vol):
        return "HTR_UNCHECKED"
    return "KORPUS_CETAK"


_COLLECTIVE_ACTOR_RE = re.compile(
    r"\b(?:kapal|schip|jagt|raad van justitie|komisi|aparat|utusan|penghulu|panghulu|pouglous|poenglous|ponglou|"
    r"regenten|hoofden|suku|soekoe|stammen|onderdanen|tambo|kompeni|perekrut|terhukum|huurlingen|"
    r"92 budak|17 orang budak|28 budak|budak berpasangan|dewan)\b",
    re.I,
)
_MALE_HEAD_PHRASE_RE = re.compile(
    r"\b(?:vader van|broeder van|gewesen broeder|zoon|soon|susterszone|broeders kind|mijn oom|syn vrouw|suami|man van|neef|anak angkat|radja jonhan)\b",
    re.I,
)
_WOMAN_ACTOR_RE = re.compile(
    r"\b(?:radja\s+paramp\w*|radia\s+paramp\w*|jangeradja\s+paramp\w*|radja\s+peremp\w*|radja\s+parampoetan|radja\s+dewi|dewi\s*\(grootmoeder|"
    r"een\s+dochter|broeders\s+dogter|dochter\s+van|dogter\s+van|moeder|weduwe|dina\s+van\s+padang|diana\s+van\s+padang|"
    r"ratu|koningin|coningin\w*|vorstin|princesse|sultanah|safiatuddin|putri\s+djamilan|patrie\s+jamielan|poetrij?\s+(?:d?jam[ie]l\w*|smelan)|portrie\s+djamilang|pontri\s+djamelangh|putri|puteri|slavin|nyai|vrouw)\b|wed:",
    re.I,
)
_FEMALE_SOVEREIGN_RE = re.compile(
    r"\b(?:radja\s+paramp\w*|radia\s+paramp\w*|jangeradja\s+paramp\w*|radja\s+peremp\w*|radja\s+parampoetan|radja\s+dewi|ratu|koningin|coningin\w*|vorstin|princesse|sultanah|safiatuddin|putri\s+djamilan|patrie\s+jamielan|poetrij?\s+(?:d?jam[ie]l\w*|smelan)|portrie\s+djamilang|pontri\s+djamelangh)\b|dewi\s*\(grootmoeder",
    re.I,
)
_MAN_ACTOR_RE = re.compile(
    r"\b(?:commandeur|opperhooft|gezaghebber|assaijeur|bergmeester|chirurgijn|vaandrig|kapitein|sergeant|gouverneur|"
    r"raad extraordinaris|resident|coopman|priester|boekhouder|schipper|sulthan|sultan|panglima|keyser|keijser|"
    r"koning|coning|coninck|prince|prins|touan\s+kali|tuanku|abdul\s+jalil|jacob|abraham|nicolaas|thomas|"
    r"samuel|benjamin|joan|melchior|coenraad|johann|henrik|willem|agmetchia|califatoela|indermasyah|mangsorsa)\b",
    re.I,
)
_COLONIAL_TERM_RE = re.compile(
    r"\b(?:keyser|keijser|koning|coning|coninck|coninginne|stadhouder|vryheer|regent|regenten|commandeur|gouverneur|"
    r"gezaghebber|opperhooft|resident|raad|bergmeester|assaijeur|chirurgijn|vaandrig|kapitein|maleyers|niassers|"
    r"onderdanen|hooft|hoofden|borge|slaven|slaaf|comp:)\b|wed:",
    re.I,
)
_LOCAL_TERM_RE = re.compile(
    r"\b(?:radja|raja|radia|paramp\w*|peremp\w*|panglima|penghulu|panghulu|ponglou|poenglous|pouglous|dato|datou|"
    r"bandhara|bandara|suku|soekoe|soekoh\w*|ampat\s+soek\w*|stammen|jang\s+di\s*pertuan|jang\s+dipertuan|sultan|sulthan|sultanah|orang\s*kaya|orangcaya|hulubalang|"
    r"maharadja|tuanku|touan|sri\s+nara|siry\s+nara|tiga\s+lurah|tiga\s+ibu|paksi|nagari|tambo|khalifatullah|califatoela|putri|patrie)\b",
    re.I,
)


def _classify_node_dh_attributes(node: dict) -> tuple[str | None, str, str]:
    kind = node.get("kind", "")
    lbl = str(node.get("label", ""))
    key = str(node.get("key", ""))
    low = lbl.lower()

    if kind == "PLACE":
        return None, "PLACE", "TOPONYM"

    has_col = bool(_COLONIAL_TERM_RE.search(lbl))
    has_loc = bool(_LOCAL_TERM_RE.search(lbl))
    if has_col and has_loc:
        term_origin = "MIXED"
    elif has_col:
        term_origin = "VOC_COLONIAL_TERM"
    elif has_loc:
        term_origin = "ADAT_LOCAL_TITLE"
    else:
        term_origin = "UNCLASSIFIED"

    if kind == "EVENT_EVIDENCE":
        return "UNSPECIFIED", "ARCHIVAL_EVENT_OR_TEXT", term_origin
    if kind == "COUNCIL_OFFICE":
        return "COLLECTIVE", "ADAT_COUNCIL_OR_SUKU", "MIXED" if has_col else "ADAT_LOCAL_TITLE"

    # ACTOR gender (strict priority: collective -> male head phrase -> woman -> man -> unspecified)
    if key.startswith(("ENC:SHIP:", "ENC:RVJ:", "ENC:MC:")) and _COLLECTIVE_ACTOR_RE.search(lbl):
        gender = "COLLECTIVE"
    elif _FEMALE_SOVEREIGN_RE.search(lbl) and not _MALE_HEAD_PHRASE_RE.search(lbl):
        gender = "WOMAN"
    elif _COLLECTIVE_ACTOR_RE.search(lbl):
        gender = "COLLECTIVE"
    elif _MALE_HEAD_PHRASE_RE.search(lbl):
        gender = "MAN"
    elif _WOMAN_ACTOR_RE.search(lbl):
        gender = "WOMAN"
    elif _MAN_ACTOR_RE.search(lbl):
        gender = "MAN"
    else:
        gender = "UNSPECIFIED"

    # ACTOR role_category
    if gender == "WOMAN" and _FEMALE_SOVEREIGN_RE.search(lbl):
        role = "FEMALE_ADAT_SOVEREIGN_OR_REGENT"
    elif key.startswith(("ENC:CARE:", "ENC:RVJ:")) or any(w in low for w in ("budak", "slaaf", "slavin", "dina van padang", "diana van padang", "huurlingen", "terhukum")):
        role = "ENSLAVED_OR_SUBALTERN_ACTOR"
    elif key.startswith("ENC:SHIP:") or "kapal " in low or "jagt " in low:
        role = "SHIP_OR_LOGISTICS"
    elif key.startswith("ENC:MC:") or any(w in low for w in ("commandeur", "gezaghebber", "opperhooft", "bergmeester", "assaijeur", "chirurgijn", "resident", "raad van justitie", "vogel", "hoffman", "bollmann", "stigehuijs", "hurdt", "van leene", "boxel", "schepmoes", "patras")):
        role = "VOC_OFFICIAL_OR_STAFF"
    elif key.startswith("EIC:") or any(w in low for w in ("potts", "bloome", "thomas dias")):
        role = "EIC_OR_FOREIGN_AGENT"
    elif any(w in low for w in ("penghulu", "panghulu", "pouglous", "poenglous", "soekoe", "suku", "stammen", "regenten", "hoofden", "tiga ibu")):
        role = "ADAT_COUNCIL_OR_SUKU"
    elif any(w in low for w in ("radja", "raja", "radia", "sultan", "sulthan", "panglima", "jang di pertuan", "jang dipertuan", "dato", "datou", "bandhara", "bandara", "orangkaya", "orangcaya", "maharadja", "keyser", "keijser", "coning", "koning", "siri nara", "siry nara", "sri nara", "tuanku", "touan")):
        role = "ADAT_RULER_OR_TITLEHOLDER"
    else:
        role = "UNSPECIFIED"

    return gender, role, term_origin


_DIRECTED_EDGE_BASES = {
    "TITLE_CHAIN": "temporal_title_sequence",
    "KIN": "kinship_anchor_to_relative",
    "ALLIANCE_OVERLORDSHIP": "overlordship_claim_direction",
    "ALLIANCE_DESCENT_CLAIM": "descent_claim_direction",
    "ALLIANCE_FOLLOWER": "subordination_direction",
    "ALLIANCE_REFUGE": "refuge_movement_direction",
    "SLAVE_VOYAGE_OR_CARGO": "maritime_cargo_to_locus",
    "RAAD_VAN_JUSTITIE_VERDICT": "colonial_record_to_locus",
    "VOC_MISCONDUCT_CASE": "colonial_record_to_locus",
    "ATTESTED_AT_PLACE": "actor_or_evidence_to_locus",
    "POLITY_OR_COUNCIL_ATTESTATION": "actor_or_evidence_to_locus",
    "ENCLAVE_ACTOR_AT_PLACE": "actor_or_evidence_to_locus",
    "CARE_NAMED_PERSON": "actor_or_evidence_to_locus",
    "TIER1_VERIFIED_ARCHIVE": "actor_or_evidence_to_locus",
    "GT_PAGEXML_ATTESTATION": "actor_or_evidence_to_locus",
    "EVIDENCE_PLACE_LINK": "actor_or_evidence_to_locus",
    "ENCLAVE_EVIDENCE_LINK": "actor_or_evidence_to_locus",
    "AFSCHRIJVING_PROTOCOL": "visum_to_liquidation_sequence",
    "PASISIA_RESISTANCE_CORRIDOR": "temporal_continuity_sequence",
    "ACEH_SUCCESSION_CASCADE": "temporal_political_cascade",
    "RANTAU_TIMUR_CHAIN": "temporal_political_cascade",
    "MICRO_TRIGGER_ACTION": "micro_action_to_target",
    "EXILE_TRANSFER": "exile_transfer_direction",
}

_UNDIRECTED_EDGE_BASES = {
    "CO_MENTIONED_PLACE": "co_occurrence_undirected",
    "PLACE_CONTEXT_ATTESTATION": "co_occurrence_undirected",
    "PLACE_LINK": "co_occurrence_undirected",
    "SAME_PASSAGE": "co_occurrence_undirected",
    "PERSON_PERSON_CO_MENTION": "co_occurrence_undirected",
    "PERSON_PLACE_CANDIDATE": "candidate_hypothesis_undirected",
    "PERSON_PERSON_CANDIDATE": "candidate_hypothesis_undirected",
    "CANDIDATE_SAME_HOLDER": "candidate_hypothesis_undirected",
    "CROSS_CORPUS_CANDIDATE": "candidate_hypothesis_undirected",
    "CROSS_CORPUS_TITLE_FORM": "candidate_hypothesis_undirected",
    "SYNCHRONIC_SEPARATION": "structural_separation_undirected",
    "GEOGRAPHIC_SEPARATION": "structural_separation_undirected",
    "SPLIT_LINEAGE": "structural_separation_undirected",
    "ALLIANCE_ALLIANCE": "symmetric_coalition_or_conflict",
    "ALLIANCE_HOSTILE": "symmetric_coalition_or_conflict",
    "ALLIANCE_PLAN": "symmetric_coalition_or_conflict",
    "BOTTOM_UP_COALITION": "symmetric_coalition_or_conflict",
    "DUAL_ASSAYER_CONTROL": "symmetric_coalition_or_conflict",
    "PASISIA_UTARA_CORRIDOR": "geographic_corridor_undirected",
    "RANTAU_NORTH_COAST_LINK": "geographic_corridor_undirected",
    "TAMBO_DISCOURSE_LINK": "discourse_reference_undirected",
}


def _classify_edge_direction(edge: dict) -> tuple[bool, str]:
    ek = str(edge.get("edge_kind", ""))
    if ek in _DIRECTED_EDGE_BASES:
        return True, _DIRECTED_EDGE_BASES[ek]
    if ek in _UNDIRECTED_EDGE_BASES:
        return False, _UNDIRECTED_EDGE_BASES[ek]
    if edge.get("co_occurrence_only"):
        return False, "co_occurrence_undirected"
    return False, "unclassified_undirected"


def _compute_absence_risk_by_place(places: list[dict], nodes_list: list[dict], edges_list: list[dict]) -> dict:
    by_place = []
    for p in places:
        pid = p["place_id"]
        rel_nodes = [n for n in nodes_list if n.get("kind") != "PLACE" and pid in (n.get("place_ids") or [])]
        rel_edges = [e for e in edges_list if pid in (e.get("place_ids") or []) or e.get("source") == pid or e.get("target") == pid]
        actor_count = sum(1 for n in rel_nodes if n.get("kind") == "ACTOR")
        female_actor_count = sum(1 for n in rel_nodes if n.get("gender") == "WOMAN")
        edge_count = len(rel_edges)
        unique_locators = len({(e.get("source_locator") or "").strip() for e in rel_edges if (e.get("source_locator") or "").strip()})
        htr_unchecked_edges = sum(1 for e in rel_edges if e.get("epistemic_tier") == "HTR_UNCHECKED")
        htr_unchecked_ratio = round((htr_unchecked_edges / edge_count), 3) if edge_count else 1.0
        verified_or_print = sum(
            1 for e in rel_edges
            if e.get("epistemic_tier") in ("KORPUS_CETAK", "REVIEWED_G6", "HTR_DIVERIFIKASI_PENELITI", "GT_PAGEXML_NA", "TRANSKRIPSI_PENELITI_DOCX")
        )
        verified_or_print_ratio = round((verified_or_print / edge_count), 3) if edge_count else 0.0
        score = round(
            0.35 * max(0.0, 1.0 - min(actor_count, 10) / 10.0)
            + 0.35 * htr_unchecked_ratio
            + 0.30 * max(0.0, 1.0 - min(unique_locators, 8) / 8.0),
            3,
        )
        band = "HIGH" if score >= 0.60 else ("MODERATE" if score >= 0.35 else "LOW")
        by_place.append({
            "place_id": pid,
            "canonical_label": p["canonical_label"],
            "zone": p.get("zone", ""),
            "actor_count": actor_count,
            "female_actor_count": female_actor_count,
            "edge_count": edge_count,
            "unique_locators": unique_locators,
            "htr_unchecked_edges": htr_unchecked_edges,
            "htr_unchecked_ratio": htr_unchecked_ratio,
            "verified_or_print_ratio": verified_or_print_ratio,
            "absence_risk_score": score,
            "risk_band": band,
        })
    by_place.sort(key=lambda r: (-r["absence_risk_score"], r["actor_count"], r["place_id"]))
    return {
        "places": by_place,
        "summary": {
            "total_places": len(by_place),
            "high_risk_places": sum(1 for r in by_place if r["risk_band"] == "HIGH"),
            "moderate_risk_places": sum(1 for r in by_place if r["risk_band"] == "MODERATE"),
            "low_risk_places": sum(1 for r in by_place if r["risk_band"] == "LOW"),
            "formula": "0.35*(1 - min(actor_count,10)/10) + 0.35*htr_unchecked_ratio + 0.30*(1 - min(unique_locators,8)/8)",
            "caution": "Skor tinggi menandakan silensi arsip VOC atau ketergantungan pada HTR_UNCHECKED, bukan ketiadaan kehidupan politik lokal.",
        },
    }


def _extract_years(text_or_val, fallback=(1624, 1681)):
    if isinstance(text_or_val, (list, tuple)) and len(text_or_val) >= 2:
        y1 = text_or_val[0] or fallback[0]
        y2 = text_or_val[1] or y1
        return int(y1), int(y2)
    if isinstance(text_or_val, int):
        return text_or_val, text_or_val
    ys = [int(y) for y in YEAR_RE.findall(str(text_or_val or ""))]
    if ys:
        return min(ys), max(ys)
    return fallback


def _map_enclosure_tier(verification_status: str, source_layer: str = "", reading_status: str = "") -> str:
    combined = f"{verification_status} {source_layer} {reading_status}".upper()
    if "GT_PAGEXML" in combined:
        return "GT_PAGEXML_NA"
    if "HTR_DIVERIFIKASI" in combined or "HTR_VERIFIED" in combined or "DIVERIFIKASI_PENELITI" in combined:
        return "HTR_DIVERIFIKASI_PENELITI"
    if "DOCX" in combined or "MANUAL_PENELITI" in combined:
        return "TRANSKRIPSI_PENELITI_DOCX"
    if "UNCHECKED" in combined or "BELUM_DIPERIKSA" in combined:
        return "HTR_UNCHECKED"
    return "KORPUS_CETAK"


def _match_place_ids(text: str, legacy_map: dict, places: list) -> list:
    low = (text or "").lower()
    found = []
    if text in legacy_map:
        found.append(legacy_map[text])
    for k, pid in legacy_map.items():
        if k.startswith("PLACE:") and k in (text or ""):
            found.append(pid)
    rules = [
        ("PL-TIKU", ("tiku", "tico", "ticou", "tykou", "tickos", "bander chalifah", "bandar chalifah", "bandaer calipha", "bhandar califa", "bandhaer galiffa", "galiffa")),
        ("PL-ACEH", ("aceh", "atjeh", "atjehs", "atchin", "atchijn", "achin", "aetchin", "atjih", "darusalam", "darussalam", "banda aceh")),
        ("PL-PARIAMAN", ("pariaman", "priaman", "priamang")),
        ("PL-PAINAN", ("painan", "pynen", "peinen", "peynang", "paijnang", "pijnang", "peinang", "carbao", "carbau", "carbou")),
        ("PL-SALIDO", ("salido", "sillida", "salida", "silledo", "selida", "zillida", "cillida", "chillida")),
        ("PL-PULAU_CINGKUK", ("cingkuk", "chinco", "chingko", "cincko", "chineo")),
        ("PL-TAMBANG_SALIDO", ("tambang", "pagger", "goudmijn", "princestolle", "zuijder", "mijnwerken")),
        ("PL-KROONENBURG", ("kroonenburg", "croonenburg", "cronenburg")),
        ("PL-INDRAPURA", ("indrapura", "indrapoura", "indrapoera", "indopuro")),
        ("PL-MANJUTO", ("manjuto", "majutta", "majuta", "menjuta", "majutte")),
        ("PL-PADANG", ("padang", "padangh")),
        ("PL-BAROS", ("baros", "barus", "baroos")),
        ("PL-SINGKIL", ("singkil", "sinckel", "sinkil")),
        ("PL-KOTO_TANGAH", ("koto tangah", "cottatenga", "cotatenga", "cotta tenga", "colatenga")),
        ("PL-TARUSAN", ("tarusan", "troessang", "troussan", "trousan")),
        ("PL-BAYANG", ("bayang", "bajangh", "lumpo", "lompo")),
        ("PL-BUNGO_PASANG", ("bungo pasang", "bonge passang", "bonga passan", "boenga pasang")),
        ("PL-BANDA_SAPULUAH", ("banda sapuluah", "sapoelaboad", "sapoelo", "10 bandar", "thien handel", "bandar x")),
        ("PL-BATANG_KAPAS", ("batang kapas", "batancapas", "batangcapas", "bantam capas", "batang capeh")),
        ("PL-KAMBANG", ("kambang", "kambangh", "cambang", "cambangh")),
        ("PL-AIR_HAJI", ("air haji", "airhadji", "ayer hadje", "ayer hadja", "ayer hadji", "ayerhadjy", "aijer hadji", "aijer hadje", "aijerhadja", "aijeradja", "aier hadje", "ajer hadji", "ajerhadje", "aer hadjie", "adjerady", "ajeradja", "ayer radje")),
        ("PL-TIGA_LURAH_TAPAN", ("tiga lurah", "tiga loeras", "tapan", "tappang", "tapan bazaer", "tapan kitsjil", "lunang", "silaut", "silauwt")),
        ("PL-PAUH", ("pauh", "pauw")),
        ("PL-PASAMAN", ("pasaman", "passaman", "passamang", "kinali")),
        ("PL-AIR_BANGIS", ("air bangis", "ayer bangies", "ajer bangis", "ayer bangis")),
        ("PL-NATAL", ("natal", "nattal", "natall")),
        ("PL-ULAKAN", ("ulakan", "olakan", "oulacan")),
        ("PL-LUBUK_ALUNG", ("lubuk alung", "loubou-alang")),
        ("PL-SIGUNTUR", ("siguntur", "segoentor", "singeton")),
        ("PL-SUNGAI_PAGU", ("sungai pagu", "songy pagou", "zongipago", "pangouwers", "pagouers", "sire nare", "siry narra", "siri nara")),
        ("PL-XIII_KOTO", ("xiii koto", "xiii kota", "tigablas cotas", "kubuang")),
        ("PL-SURUASO", ("suruaso", "serrowassa", "sourouassa", "suroassa", "saruaso")),
        ("PL-SUNGAI_TARAB", ("sungai tarab", "sungai tarap", "songy tarap", "bunga setangkai")),
        ("PL-LIMO_KAUM", ("limo kaum", "limo kouwen", "limacaon")),
        ("PL-PAGARUYUNG", ("pagaruyung", "pagaroyongh", "pagger oedjong", "pagarroeijong", "pagger roedjong", "manicabo", "minangkabau")),
        ("PL-LIMA_PULUH_KOTA", ("lima puluh kota", "limapuluh kota", "lima poeloe", "vijftig cotta", "taram", "payakumbuh", "suliki")),
        ("PL-PADANG_GANTING", ("padang ganting", "padang gantingh")),
        ("PL-BATIPUAH", ("batipuah", "batinpoe", "batipoe", "betipo", "batipo", "batipoh", "sompoe malala", "saboe andalas", "bongitanjon", "boenga tanjong")),
        ("PL-V_KOTO", ("lima cotta", "lima cottas", "lima cattas", "v koto")),
        ("PL-VII_KOTO", ("toedjoe cotta", "toedjoe kotta", "toesjoe cotta", "toedjou cotta", "tousjou cotta", "toije kotta", "vii koto", "pakandangan", "pankandang")),
        ("PL-IX_KOTO", ("sambilang cotta", "sambilang cota", "sambielang cotta", "sambelang cotta", "salappan cotta", "dallapan en sambilang", "ix koto", "viii koto")),
        ("PL-DANAU", ("dannauw", "dannauwers", "danau maninjau")),
        ("PL-AGAM", ("agammers", "agamse", "agamsche", "loeboe agamme", "loeboeagam", "loubou agam", "saloeboe agam", "selveboe agam", "van agam", "van aggam", "uijt agam", "tot agam", "met agam", "regenten van agam", "nagari agam", "pounglous van agam", "boven ticou")),
        ("PL-KERINCI", ("kerinci", "corincien", "corintise")),
        ("PL-INDERAGIRI", ("inderagiri", "andragir", "indragiri")),
        ("PL-JAMBI", ("jambi", "jamby", "batang hari", "battingh karry")),
        ("PL-SIAK_KUANTAN", ("siak", "siac", "patapahan", "pattapahan", "kuantan", "quantam", "bengkalis", "bencalis", "mapoura", "bouquit batoe")),
        ("PL-MALAKA", ("malaka", "malacca", "mallacca", "rembau", "rombou", "rombouw", "naning", "nanning", "sirimenanting", "sri menanti")),
        ("PL-SILEBAR", ("silebar", "sillebaar", "sillebaer", "bengkulu", "bencoolen", "bancaholon", "york fort", "sungai lemau", "sungai itam")),
        ("PL-NIAS", ("nias", "niasse", "niassers")),
        ("PL-MADAGASKAR", ("madagaskar", "madagascar", "magelage")),
        ("PL-AMBON", ("ambon", "amboina", "nieuw victoria")),
        ("PL-BATAVIA", ("batavia", "battavia", "gouverneur generael", "raad van indi", "raden van india", "maetsuy")),
    ]
    for pid, kws in rules:
        if any(kw in low for kw in kws):
            found.append(pid)
    seen = set()
    return [p for p in found if not (p in seen or seen.add(p))]


def _domain_for_places(place_ids: list, label: str = "") -> str:
    low = (label or "").lower()
    if any(w in low for w in ("pagaruyung", "pagger oedjong", "limo kaum", "califatoela", "indermasyah", "padang ganting", "thomas dias", "kuantan", "tiga lurah", "batipuah", "agammers", "agamse", "loeboe agamme")):
        return "PAGARUYUNG_RANTAU"
    if any(p in place_ids for p in ("PL-PAGARUYUNG", "PL-LIMO_KAUM", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG_GANTING", "PL-BATIPUAH", "PL-AGAM", "PL-INDERAGIRI", "PL-JAMBI", "PL-SIAK_KUANTAN")):
        return "PAGARUYUNG_RANTAU"
    if any(p in place_ids for p in ("PL-TAMBANG_SALIDO", "PL-KROONENBURG", "PL-PULAU_CINGKUK")):
        return "ENCLOSURE_SALIDO"
    return "PAINAN_PASISIA"


def _domains_list(primary: str, place_ids: list, include_g6: bool = False) -> list:
    ds = [primary]
    if primary == "PANGLIMA_REGEN" and "PAINAN_PASISIA" not in ds:
        ds.append("PAINAN_PASISIA")
    if include_g6 and "PAINAN_PASISIA" not in ds:
        ds.append("PAINAN_PASISIA")
    if any(p in place_ids for p in ("PL-TAMBANG_SALIDO", "PL-KROONENBURG", "PL-PULAU_CINGKUK", "PL-SALIDO")) and "ENCLOSURE_SALIDO" not in ds:
        ds.append("ENCLOSURE_SALIDO")
    if any(p in place_ids for p in ("PL-PAGARUYUNG", "PL-LIMO_KAUM", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG_GANTING", "PL-BATIPUAH", "PL-AGAM", "PL-INDERAGIRI", "PL-JAMBI", "PL-SIAK_KUANTAN")) and "PAGARUYUNG_RANTAU" not in ds:
        ds.append("PAGARUYUNG_RANTAU")
    return ds


def _pearson_corr(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0.0 or dy == 0.0:
        return None
    return round(num / (dx * dy), 4)


def _avg_ranks(vals: list[float]) -> list[float]:
    indexed = sorted(enumerate(vals), key=lambda kv: kv[1])
    out = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            out[indexed[k][0]] = avg_rank
        i = j + 1
    return out


def _spearman_corr(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    return _pearson_corr(_avg_ranks(xs), _avg_ranks(ys))


def _jsd_bits(c1: Counter, c2: Counter) -> float | None:
    t1 = sum(c1.values())
    t2 = sum(c2.values())
    if t1 == 0 or t2 == 0:
        return None
    keys = set(c1) | set(c2)
    div = 0.0
    for k in keys:
        p = c1.get(k, 0) / t1
        q = c2.get(k, 0) / t2
        m = 0.5 * (p + q)
        if p > 0:
            div += 0.5 * p * math.log2(p / m)
        if q > 0:
            div += 0.5 * q * math.log2(q / m)
    return round(min(1.0, max(0.0, div)), 3)


def _compute_graph_v2_temporal(edges: list[dict], nodes: dict[str, dict], places: list[dict]) -> dict:
    """Hitung ringkasan temporal deskriptif bebas-jitter dan antarkawasan (tanpa Hawkes)."""
    by_dec_places: dict[int, Counter] = defaultdict(Counter)
    by_dec_domains: dict[int, Counter] = defaultdict(Counter)
    by_dec_tiers: dict[int, Counter] = defaultdict(Counter)
    by_dec_locs: dict[int, set[str]] = defaultdict(set)
    by_dec_edges: Counter = Counter()
    years: list[int] = []

    for e in edges:
        y = e.get("year_start")
        if not isinstance(y, int) or not (1600 <= y <= 1789):
            continue
        years.append(y)
        dec = (y // 10) * 10
        by_dec_edges[dec] += 1
        by_dec_domains[dec][e.get("domain") or "LAINNYA"] += 1
        by_dec_tiers[dec][e.get("epistemic_tier") or "LAINNYA"] += 1
        loc = (e.get("source_locator") or "").strip()
        if loc:
            by_dec_locs[dec].add(loc)
        pids = list(e.get("place_ids") or [])
        if not pids:
            for ep in (e.get("source"), e.get("target")):
                if ep in nodes and nodes[ep]["kind"] == "PLACE":
                    pids.append(ep)
        for pid in pids:
            by_dec_places[dec][pid] += 1

    by_decade = []
    prev_counts: Counter | None = None
    for dec in sorted(by_dec_edges):
        pc = by_dec_places[dec]
        vals = [v for v in pc.values() if v > 0]
        tot = sum(vals)
        k = len(vals)
        h_raw = -sum((v / tot) * math.log2(v / tot) for v in vals) if tot > 0 else 0.0
        if abs(h_raw) < 1e-12:
            h_raw = 0.0
        h_bits = round(h_raw, 3)
        n1 = round(2.0 ** h_raw, 2) if tot > 0 else 0.0
        j_even = round(h_raw / math.log2(k), 3) if k > 1 else 0.0
        jsd = _jsd_bits(prev_counts, pc) if prev_counts is not None else None
        by_decade.append({
            "decade": f"{dec}-an",
            "start_year": dec,
            "n_edges": by_dec_edges[dec],
            "active_places": k,
            "unique_locators": len(by_dec_locs[dec]),
            "shannon_entropy_bits": h_bits,
            "effective_places_n1": n1,
            "evenness_j": j_even,
            "jsd_from_prev_bits": jsd,
            "by_domain": dict(sorted(by_dec_domains[dec].items())),
            "by_tier": dict(sorted(by_dec_tiers[dec].items())),
        })
        if tot > 0:
            prev_counts = pc

    bins = [0] * ((1790 - 1600) // 5)
    for y in years:
        if 1600 <= y < 1790:
            bins[(y - 1600) // 5] += 1
    k_bins = len(bins)
    mean_bin = (sum(bins) / k_bins) if k_bins else 0.0
    var_bin = (sum((b - mean_bin) ** 2 for b in bins) / k_bins) if k_bins else 0.0
    fano = round((var_bin / mean_bin), 4) if mean_bin > 0 else 0.0

    xs = [float(d["n_edges"]) for d in by_decade]
    ys = [float(d["unique_locators"]) for d in by_decade]

    zone_of = {p["place_id"]: p.get("zone", "LAINNYA") for p in places}
    actor_places: dict[str, set[str]] = defaultdict(set)
    pairs: set[tuple[str, str]] = set()
    for e in edges:
        pids = [p for p in (e.get("place_ids") or []) if p in zone_of]
        for i in range(len(pids)):
            for j in range(i + 1, len(pids)):
                a, b = (pids[i], pids[j]) if pids[i] < pids[j] else (pids[j], pids[i])
                if a != b:
                    pairs.add((a, b))
        sn = nodes.get(e["source"])
        tn = nodes.get(e["target"])
        if sn and tn:
            if sn["kind"] != "PLACE" and tn["kind"] == "PLACE":
                actor_places[sn["key"]].add(tn["key"])
            elif tn["kind"] != "PLACE" and sn["kind"] == "PLACE":
                actor_places[tn["key"]].add(sn["key"])
    for pset in actor_places.values():
        plist = sorted(pset)
        for i in range(len(plist)):
            for j in range(i + 1, len(plist)):
                pairs.add((plist[i], plist[j]))

    ext_ties = sum(1 for a, b in pairs if zone_of.get(a) != zone_of.get(b))
    int_ties = sum(1 for a, b in pairs if zone_of.get(a) == zone_of.get(b))
    tot_ties = ext_ties + int_ties
    ei_zone = round((ext_ties - int_ties) / tot_ties, 3) if tot_ties else 0.0

    peak = max(by_decade, key=lambda d: (d["shannon_entropy_bits"], d["n_edges"])) if by_decade else None

    return {
        "by_decade": by_decade,
        "fano_5y": {
            "bin_width_years": 5,
            "n_bins": k_bins,
            "n_events_in_window": sum(bins),
            "mean_per_bin": round(mean_bin, 4),
            "variance": round(var_bin, 4),
            "fano_factor": fano,
        },
        "archival_density_proxy": {
            "n_active_decades": len(by_decade),
            "pearson_r_edges_vs_unique_locators": _pearson_corr(xs, ys),
            "spearman_rho_edges_vs_unique_locators": _spearman_corr(xs, ys),
        },
        "ei_by_zone": {
            "external_ties": ext_ties,
            "internal_ties": int_ties,
            "total_ties": tot_ties,
            "ei_index": ei_zone,
        },
        "peak_entropy_decade": {
            "decade": peak["decade"],
            "shannon_entropy_bits": peak["shannon_entropy_bits"],
            "effective_places_n1": peak["effective_places_n1"],
            "active_places": peak["active_places"],
            "n_edges": peak["n_edges"],
        } if peak else None,
        "formulas": {
            "hill_n1": "N1(t) = 2^H(t) menyatakan jumlah wilayah efektif setara pada dekade t.",
            "shannon_h": "H(t) = -sum(p_i * log2(p_i)) bit; kemerataan Pielou J(t) = H(t) / log2(K) dalam [0, 1].",
            "jsd": "JSD(P_{t-1} || P_t) dalam [0, 1] bit mengukur pergeseran sebaran wilayah antar-dekade berurutan.",
            "fano": "Fano = varians / rata-rata jumlah sisi per bin 5 tahun; F > 1 menandai pengelompokan temporal deskriptif.",
        },
        "caution": "Seluruh metrik temporal bersifat deskriptif-eksploratif atas sisi bertahun yang terinventarisasi, dipengaruhi kepadatan bundel arsip VOC, tanpa jitter buatan dan tanpa pemodelan proses titik maupun klaim kausalitas.",
    }


def _build_model_bridge_audit(places: list[dict], edges: list[dict], nodes: dict[str, dict], legacy_map: dict) -> dict:
    """Bangun audit data nyata Model 2 Markov, Model 3 Hawkes (141 baris), dan Graf v2 per wilayah."""
    explicit_loc = {
        "fort york": "PL-SILEBAR",
        "fort marlborough": "PL-SILEBAR",
        "sorkam": "PL-BAROS",
        "inderapura": "PL-INDRAPURA",
        "pulau cingkuak": "PL-PULAU_CINGKUK",
    }

    def _resolve_pids(loc_text: str) -> list[str]:
        raw = (loc_text or "").strip()
        if not raw or raw.upper() == "UNRESOLVED":
            return []
        low = raw.lower()
        out_pids = []
        if low in explicit_loc:
            out_pids.append(explicit_loc[low])
        for pid in _match_place_ids(raw, legacy_map, places):
            if pid not in out_pids:
                out_pids.append(pid)
        return out_pids

    # 1. Global Model 2 Markov from model2_markov_audit.json
    global_markov = {"available": False}
    if MODEL2_MARKOV_AUDIT_PATH.is_file():
        m2 = json.loads(MODEL2_MARKOV_AUDIT_PATH.read_text(encoding="utf-8"))
        ds_all = (m2.get("datasets") or {}).get("corpus_345_all_including_htr_unchecked", {})
        ds_ver = (m2.get("datasets") or {}).get("corpus_345_verified_only", {})

        def _top_transitions(counts_dict: dict) -> list[dict]:
            pairs = []
            for src_st, row in (counts_dict or {}).items():
                for dst_st, cnt in (row or {}).items():
                    if cnt:
                        pairs.append({"from": src_st, "to": dst_st, "count": int(cnt)})
            pairs.sort(key=lambda x: (-x["count"], x["from"], x["to"]))
            return pairs

        all_pairs = _top_transitions(ds_all.get("counts") or {})
        ver_pairs = _top_transitions(ds_ver.get("counts") or {})
        global_markov = {
            "available": True,
            "caution": m2.get("caution", ""),
            "all_345_total_transitions": sum(p["count"] for p in all_pairs),
            "all_345_top_transitions": all_pairs[:10],
            "verified_only_total_transitions": sum(p["count"] for p in ver_pairs),
            "verified_only_top_transitions": ver_pairs[:8],
            "relapse_aceh_count": sum(p["count"] for p in all_pairs if p["from"] == "relapse_aceh" or p["to"] == "relapse_aceh"),
        }

    # 2. Per-place Model 2 Markov sequences from linimasa_events.csv
    import hashlib
    linimasa_by_hash: dict[str, dict] = {}
    markov_all_rows_by_place: dict[str, int] = Counter()
    markov_coded_by_place: dict[str, list[tuple[int, int, str, str, str]]] = defaultdict(list)
    if LINIMASA_EVENTS_PATH.is_file():
        with LINIMASA_EVENTS_PATH.open(encoding="utf-8") as f:
            for idx, row in enumerate(csv.DictReader(f)):
                hkey = "|".join([
                    row.get("source_document", ""),
                    row.get("source_page", ""),
                    row.get("book_page", ""),
                    row.get("event_date_raw", ""),
                    row.get("title", ""),
                ])
                linimasa_by_hash[hashlib.sha1(hkey.encode("utf-8")).hexdigest()[:4]] = row
                fort = (row.get("fort_name") or "").strip()
                pids = _resolve_pids(fort)
                if not pids:
                    continue
                dom_st = (row.get("dominion_status") or "").strip()
                yr_raw = (row.get("year") or "").strip()
                yr = int(yr_raw) if yr_raw.isdigit() else 9999
                src_doc = (row.get("source_document") or "").strip()
                title = (row.get("title") or "").strip()
                for pid in pids:
                    markov_all_rows_by_place[pid] += 1
                    if dom_st:
                        markov_coded_by_place[pid].append((yr, idx, dom_st, src_doc, title))

    # 3. Global & Per-place Model 3 Hawkes 141-row pilot
    global_hawkes = {"available": False, "total_rows": 0}
    hawkes_rows_by_place: dict[str, list[dict]] = defaultdict(list)
    if HAWKES_ONTO_PATH.is_file() and HAWKES_STRATUM_PATH.is_file():
        with HAWKES_ONTO_PATH.open(encoding="utf-8") as f:
            onto_map = {r["event_id"]: r for r in csv.DictReader(f)}
        with HAWKES_STRATUM_PATH.open(encoding="utf-8") as f:
            strat_rows = list(csv.DictReader(f))
        g_tiers = Counter()
        g_prec = Counter()
        g_prov = Counter()
        for sr in strat_rows:
            eid = sr["event_id"]
            orow = onto_map.get(eid, {})
            lm = linimasa_by_hash.get(eid.split("-")[-1], {})
            raw_loc = (lm.get("fort_name") or "").strip() or (orow.get("location") or "").strip()
            loc = "Lintas Pelabuhan / Regional" if (not raw_loc or raw_loc == "UNRESOLVED") else raw_loc
            ev_tier = (sr.get("evidence_tier") or "").strip()
            prec = (sr.get("precision_status") or "").strip()
            prov = (sr.get("provenance_status") or "").strip()
            g_tiers[ev_tier] += 1
            g_prec[prec] += 1
            g_prov[prov] += 1
            title = (lm.get("title") or "").strip() or (orow.get("action_project_analytic_category") or "Peristiwa arsip").strip()
            rec = {
                "event_id": eid,
                "location": loc,
                "event_date_raw": (lm.get("event_date_raw") or "").strip(),
                "title": title[:90],
                "action_source_term": title[:64],
                "event_type": (lm.get("event_type") or orow.get("action_project_analytic_category") or "").strip(),
                "source_document": (lm.get("source_document") or "").strip(),
                "evidence_tier": ev_tier,
                "precision_status": prec,
                "provenance_status": prov,
            }
            for pid in _resolve_pids(raw_loc):
                hawkes_rows_by_place[pid].append(rec)
        global_hawkes = {
            "available": True,
            "total_rows": len(strat_rows),
            "gate_status": "0/10 PASS · G_ontology = 0 · G_causal = 0",
            "by_evidence_tier": dict(g_tiers),
            "by_precision": dict(g_prec),
            "by_provenance": dict(g_prov),
        }

    # 4. Assemble per-place audit dictionary
    by_place: dict[str, dict] = {}
    for p in places:
        pid = p["place_id"]

        # Markov per place
        coded = sorted(markov_coded_by_place.get(pid, []), key=lambda x: (x[0], x[1]))
        st_counts = Counter(x[2] for x in coded)
        trans_counts = Counter()
        for i in range(len(coded) - 1):
            trans_counts[(coded[i][2], coded[i + 1][2])] += 1
        trans_list = [
            {"from": a, "to": b, "count": c}
            for (a, b), c in sorted(trans_counts.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))
        ]
        sample_seq = [
            {"year": x[0] if x[0] < 9999 else None, "status": x[2], "source": x[3], "title": x[4][:90]}
            for x in coded[:8]
        ]

        # Hawkes per place
        h_list = hawkes_rows_by_place.get(pid, [])
        h_tiers = Counter(x["evidence_tier"] for x in h_list)
        h_prec = Counter(x["precision_status"] for x in h_list)
        h_prov = Counter(x["provenance_status"] for x in h_list)

        # Graph v2 local temporal profile
        p_edges = [
            e for e in edges
            if pid in (e.get("place_ids") or []) or e["source"] == pid or e["target"] == pid
        ]
        p_years = [e.get("year_start") for e in p_edges if isinstance(e.get("year_start"), int) and 1600 <= e.get("year_start") <= 1789]
        p_locs = {e.get("source_locator", "").strip() for e in p_edges if (e.get("source_locator") or "").strip()}
        p_tiers = Counter(e.get("epistemic_tier") or "LAINNYA" for e in p_edges)
        p_bins = [0] * ((1790 - 1600) // 5)
        for y in p_years:
            p_bins[(y - 1600) // 5] += 1
        p_mean = sum(p_bins) / len(p_bins) if p_bins else 0.0
        p_var = sum((b - p_mean) ** 2 for b in p_bins) / len(p_bins) if p_bins else 0.0
        p_fano = round(p_var / p_mean, 2) if p_mean > 0 else 0.0

        by_place[pid] = {
            "markov": {
                "n_events_total": markov_all_rows_by_place.get(pid, 0),
                "n_coded_status": len(coded),
                "status_counts": dict(st_counts),
                "n_transitions": sum(trans_counts.values()),
                "transitions": trans_list[:10],
                "sample_sequence": sample_seq,
            },
            "hawkes": {
                "n_rows": len(h_list),
                "by_evidence_tier": dict(h_tiers),
                "by_precision": dict(h_prec),
                "by_provenance": dict(h_prov),
                "sample_events": h_list[:5],
            },
            "graph_temporal": {
                "n_dated_edges": len(p_years),
                "year_span": [min(p_years), max(p_years)] if p_years else None,
                "unique_locators": len(p_locs),
                "fano_5y": p_fano,
                "by_tier": dict(p_tiers),
            },
        }

    return {
        "global": {
            "markov": global_markov,
            "hawkes": global_hawkes,
        },
        "by_place": by_place,
    }


def _attach_gloss(label: str, kind: str, glosses: list):
    for g in glosses:
        if kind == g.get("applies_to_kind", "ACTOR") and g["applies_to_label_contains"] in label:
            prefixes = g.get("applies_to_label_prefixes")
            if not prefixes or label.startswith(tuple(prefixes)):
                return g
    return None


def build_graph_v2(output_path: Path | None = DEFAULT_OUT) -> dict:
    places_doc = json.loads(PLACES_V2_PATH.read_text(encoding="utf-8"))
    title_lines_v2 = json.loads(TITLE_LINES_V2_PATH.read_text(encoding="utf-8"))
    glosses_v2 = json.loads(GLOSSES_V2_PATH.read_text(encoding="utf-8"))["glosses"]
    viz = json.loads(VIZ_DATA_PATH.read_text(encoding="utf-8"))
    enc = json.loads(ENCLOSURE_DATA_PATH.read_text(encoding="utf-8"))

    places = places_doc["places"]
    place_by_id = {p["place_id"]: p for p in places}
    legacy_key_to_place_id = {
        "SUNGAI_PAGU": "PL-SUNGAI_PAGU",
        "BANDA_X": "PL-BANDA_SAPULUAH",
        "INDRAPURA": "PL-INDRAPURA",
        "BAYANG_LOCAL": "PL-BAYANG",
        "PADANG_LOCAL": "PL-PADANG",
        "KUBUANG_TIGO_BALEH": "PL-XIII_KOTO",
        "ACEH": "PL-ACEH",
        "VOC": "PL-BATAVIA",
        "SALIDO": "PL-SALIDO",
        "PAINAN": "PL-PAINAN",
        "PADANG": "PL-PADANG",
        "TIKU": "PL-TIKU",
    }
    for p in places:
        legacy_key_to_place_id[p["place_id"]] = p["place_id"]
        legacy_key_to_place_id[p["place_id"].replace("PL-", "")] = p["place_id"]
        for lk in p.get("legacy_toponym_keys", []):
            legacy_key_to_place_id[lk] = p["place_id"]
            if lk.startswith("TOPONYM:"):
                legacy_key_to_place_id[lk.replace("TOPONYM:", "", 1)] = p["place_id"]

    verified_pool = set(TIER1_PACKETS_20.values()) | _load_verified_paleography_scans()
    nodes = {}
    edges = []
    seen_edge_ids = set()

    def add_node(node_dict: dict):
        k = node_dict["key"]
        if k not in nodes:
            if node_dict.get("epistemic_tier") == "HTR_UNCHECKED":
                probe_text = f"{node_dict.get('source_locator', '')} {node_dict.get('quote', '')} {node_dict.get('anti_conflation_note', '')}"
                node_dict["epistemic_tier"] = _promote_verified_htr_tier(node_dict.get("epistemic_tier", ""), probe_text, verified_pool)
            if "domains" not in node_dict:
                node_dict["domains"] = _domains_list(node_dict["domain"], node_dict.get("place_ids") or [], include_g6=(node_dict["domain"] == "G6_BASELINE"))
            node_dict.setdefault("is_evidence_node", node_dict.get("kind") == "EVENT_EVIDENCE")
            if "display_label" not in node_dict:
                raw_lbl = str(node_dict.get("label", ""))
                if node_dict.get("kind") == "ACTOR" and " [" in raw_lbl:
                    raw_lbl = raw_lbl.split(" [", 1)[0].strip()
                node_dict["display_label"] = re.sub(
                    r"^\[(?:CARE|RVJ|VOC-MC|SM|HTR|GT)[^\]]*\]\s*", "", raw_lbl
                ).strip() or str(node_dict.get("label", ""))
            nodes[k] = node_dict

    def add_edge(edge_dict: dict):
        eid = edge_dict["edge_id"]
        if eid not in seen_edge_ids:
            seen_edge_ids.add(eid)
            if edge_dict.get("epistemic_tier") == "HTR_UNCHECKED":
                probe_text = f"{edge_dict.get('source_locator', '')} {edge_dict.get('quote', '')} {edge_dict.get('anti_conflation_note', '')}"
                edge_dict["epistemic_tier"] = _promote_verified_htr_tier(edge_dict.get("epistemic_tier", ""), probe_text, verified_pool)
            if "domains" not in edge_dict:
                edge_dict["domains"] = _domains_list(edge_dict["domain"], edge_dict.get("place_ids") or [], include_g6=(edge_dict["domain"] == "G6_BASELINE"))
            edges.append(edge_dict)

    # 0. Seed PLACE nodes from westkust_places_v2.json
    for p in places:
        pid = p["place_id"]
        dom = "ENCLOSURE_SALIDO" if pid in ("PL-TAMBANG_SALIDO", "PL-KROONENBURG", "PL-PULAU_CINGKUK") else ("PAGARUYUNG_RANTAU" if p["zone"] in ("DAREK", "RANTAU_TIMUR") else "PAINAN_PASISIA")
        add_node({
            "key": pid,
            "kind": "PLACE",
            "label": p["canonical_label"],
            "domain": dom,
            "domains": _domains_list(dom, [pid], include_g6=(dom == "PAINAN_PASISIA")),
            "epistemic_tier": "KORPUS_CETAK",
            "identity_status": "UNREGISTERED_PLACE" if p["registry_status"] != "CANONICAL_PLACE" else "CANONICAL_PLACE",
            "registry_status": p["registry_status"],
            "zone": p["zone"],
            "lat": p["lat"],
            "lon": p["lon"],
            "place_id": pid,
            "place_ids": [pid],
            "persistent_uri": p.get("persistent_uri", f"https://silida.org/atlas/riset/graf/?place={pid}"),
            "external_ids": p.get("external_ids", {"geonames": None, "wikidata": None, "esta_location_id": None}),
            "external_authority_status": p.get("external_authority_status", "STAGED_PENDING_VERIFIED_AUTHORITY_CROSSWALK"),
            "legacy_toponym_keys": p.get("legacy_toponym_keys", []),
            "source_variants": p.get("source_variants", []),
            "year_start": 1600,
            "year_end": 1784,
            "source_corpus": "PLACE_REGISTRY_V2",
            "source_locator": "data/research/place_registry/westkust_places_v2.json",
            "anti_conflation_note": p.get("note", ""),
            "researcher_gloss": _attach_gloss(p["canonical_label"], "PLACE", glosses_v2) or _attach_gloss(" ".join(p.get("source_variants", [])), "PLACE", glosses_v2),
        })

    # 1. Source 1: G6 Adjudicated (PASS 1: build complete g6_place_map first so NO actor is orphaned!)
    g6 = BGV.build_view(decisions_csv=DECISIONS_G6_PATH, apply_relations=True)
    g6_place_map = {}
    for n in g6["layer_b_nodes"]:
        if n["kind"] == "PLACE":
            mapped_pid = legacy_key_to_place_id.get(n["key"])
            if not mapped_pid and n["key"].startswith("PLACE:PL-"):
                mapped_pid = "PL-PAINAN"
            if mapped_pid:
                g6_place_map[n["key"]] = mapped_pid
                if n.get("researcher_gloss") and not nodes[mapped_pid].get("researcher_gloss"):
                    nodes[mapped_pid]["researcher_gloss"] = n["researcher_gloss"]

    # Map active G6 edges & precompute all place connections per G6 actor (PASS 2)
    g6_actor_places = {}
    for e in list(g6["layer_b_edges"]) + list(g6["audit_edges"]):
        s_map = g6_place_map.get(e["source"]) or legacy_key_to_place_id.get(e["source"])
        t_map = g6_place_map.get(e["target"]) or legacy_key_to_place_id.get(e["target"])
        if s_map and not t_map:
            g6_actor_places.setdefault(e["target"], []).append(s_map)
        elif t_map and not s_map:
            g6_actor_places.setdefault(e["source"], []).append(t_map)

    for n in g6["layer_b_nodes"]:
        if n["kind"] == "PLACE":
            continue
        inferred_places = list(g6_actor_places.get(n["key"], [])) + _match_place_ids(n["label"], legacy_key_to_place_id, places)
        seen_p = set()
        inferred_places = [x for x in inferred_places if x in place_by_id and not (x in seen_p or seen_p.add(x))]
        if not inferred_places:
            inferred_places = ["PL-UMUM"]
        gloss = _attach_gloss(n["label"], "ACTOR", glosses_v2) or n.get("researcher_gloss")
        add_node({
            "key": n["key"],
            "kind": "ACTOR",
            "label": n["label"],
            "domain": "G6_BASELINE",
            "domains": _domains_list("G6_BASELINE", inferred_places, include_g6=True),
            "epistemic_tier": "REVIEWED_G6" if n.get("reviewed_by") else "KANDIDAT_G6",
            "identity_status": n.get("identity_status", "DEFERRED_UNRESOLVED"),
            "evidence_status": n.get("evidence_status"),
            "blocking_reason": n.get("blocking_reason"),
            "next_evidence_action": n.get("next_evidence_action"),
            "place_id": inferred_places[0],
            "place_ids": inferred_places,
            "year_start": 1624,
            "year_end": 1681,
            "source_corpus": "G6",
            "source_locator": "data/research/graph/person_place_graph_source.json",
            "anti_conflation_note": (gloss["gloss"] if gloss else "Kandidat G6 terpisah; status identitas berdiri sendiri dari status relasi."),
            "researcher_gloss": gloss,
            "title_line_summary": n.get("title_line_summary"),
            "researcher_decision": n.get("researcher_decision"),
            "same_person_candidate_of": n.get("same_person_candidate_of"),
            "split_decision": n.get("split_decision"),
            "reviewed_by": n.get("reviewed_by"),
            "reviewed_at": n.get("reviewed_at"),
        })

    for e in g6["layer_b_edges"]:
        src = g6_place_map.get(e["source"]) or legacy_key_to_place_id.get(e["source"]) or e["source"]
        tgt = g6_place_map.get(e["target"]) or legacy_key_to_place_id.get(e["target"]) or e["target"]
        y1, y2 = _extract_years(e.get("date_or_interval"), (1624, 1681))
        pids = [x for x in (src, tgt) if x in place_by_id]
        if not pids:
            pids = list(dict.fromkeys((nodes.get(src, {}).get("place_ids") or []) + (nodes.get(tgt, {}).get("place_ids") or [])))
        rel_st = e.get("relation_status", "RELATION_NOT_REVIEWED")
        tier = "REVIEWED_G6" if rel_st in ("RELATION_SUPPORTED", "RELATION_PARTIALLY_SUPPORTED", "RELATION_NOT_TESTABLE") else "KANDIDAT_G6"
        add_edge({
            "edge_id": e["edge_id"],
            "source": src,
            "target": tgt,
            "edge_kind": e.get("edge_kind", "PERSON_PLACE_CANDIDATE"),
            "label": e.get("edge_kind", "PERSON_PLACE_CANDIDATE"),
            "domain": "G6_BASELINE",
            "domains": _domains_list("G6_BASELINE", pids, include_g6=True),
            "epistemic_tier": tier,
            "relation_status": rel_st,
            "model_proposed_relation_status": e.get("model_proposed_relation_status"),
            "co_occurrence_only": bool(e.get("co_occurrence_only")),
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "G6",
            "source_locator": e.get("corrected_locator") or f"{(e.get('locator') or {}).get('volume', '')}:{(e.get('locator') or {}).get('fragment', '')}",
            "corrected_locator": e.get("corrected_locator"),
            "locator_correction_id": e.get("locator_correction_id"),
            "quote": e.get("source_spelling") or e.get("relation_basis") or "",
            "anti_conflation_note": e.get("display_reason") or "",
            "is_identity_merge": False,
            "reviewed_by": e.get("reviewed_by"),
            "reviewed_at": e.get("reviewed_at"),
            "researcher_relation_decision_id": e.get("researcher_relation_decision_id"),
            "layer_ids": e.get("layer_ids", []),
        })

    # Rejected audit edges resolved via g6_place_map + legacy_key_to_place_id (0 dangling endpoints!)
    g6_audit_edges = []
    for e in g6["audit_edges"]:
        src = g6_place_map.get(e["source"]) or legacy_key_to_place_id.get(e["source"]) or e["source"]
        tgt = g6_place_map.get(e["target"]) or legacy_key_to_place_id.get(e["target"]) or e["target"]
        y1, y2 = _extract_years(e.get("date_or_interval"), (1624, 1681))
        pids = [x for x in (src, tgt) if x in place_by_id]
        if not pids:
            pids = list(dict.fromkeys((nodes.get(src, {}).get("place_ids") or []) + (nodes.get(tgt, {}).get("place_ids") or [])))
        g6_audit_edges.append({
            "edge_id": e["edge_id"],
            "source": src,
            "target": tgt,
            "edge_kind": e.get("edge_kind"),
            "domain": "G6_BASELINE",
            "domains": _domains_list("G6_BASELINE", pids, include_g6=True),
            "epistemic_tier": "AUDIT_DITOLAK",
            "relation_status": e.get("relation_status", "RELATION_UNSUPPORTED"),
            "edge_status": e.get("edge_status", "REJECTED_UNSUPPORTED"),
            "rejection_reason": e.get("rejection_reason", ""),
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "reviewed_by": e.get("reviewed_by"),
            "reviewed_at": e.get("reviewed_at"),
            "edge_active": False,
        })

    # 2. Source 2: Ranji 3D (viz_data.json multi-place + edges + 12 alliance_edges + candidate crosswalks)
    ranji_aceh_1640_ids = {
        "H:BENDHARA_SEGOL_KSELAM_PANGLIMA_PADANG_1641",
        "H:INDRA_WANGHSA_PANGLIMA_INDRAPURA_1641",
        "H:PADUCCA_SIRY_PANGLIMA_TIKU_1641",
        "H:SIRIBIDJ_PANGLIMA_PRIAMAN_1641",
        "H:MARADJA_DEESSA_PANGLIMA_PRIAMAN_1648",
        "H:SIRIJ_PADUCCA_MARADJA_PANGLIMA_TIKU_1648",
    }
    ranji_holder_to_node = {}
    for h in viz["holders"]:
        hid = h["id"]
        nkey = f"RANJI:{hid}"
        ranji_holder_to_node[hid] = nkey
        primary_pid = legacy_key_to_place_id.get(h.get("place_id"))
        hint_pids = _match_place_ids(f"{h.get('place_id','')} {h.get('place_hint','')} {h.get('label','')} {h.get('polity','')}", legacy_key_to_place_id, places)
        if hid in ranji_aceh_1640_ids and "PL-ACEH" not in hint_pids:
            hint_pids.append("PL-ACEH")
        all_pids = []
        for x in ([primary_pid] if primary_pid else []) + hint_pids:
            if x and x in place_by_id and x not in all_pids:
                all_pids.append(x)
        if not all_pids:
            all_pids = ["PL-UMUM"]
        y1, y2 = _extract_years(h.get("period"), (1660, 1767))
        ev0 = (h.get("evidence") or [{}])[0]
        loc0 = ev0.get("locator") or {}
        loc_str = f"{loc0.get('volume','')}:{loc0.get('line_start','')}-{loc0.get('line_end','')}" if loc0 else "viz_data.json"
        id_st = h.get("identity_status") or "HISTORICAL_HOLDER_ATTESTATION"
        gloss = _attach_gloss(h.get("label", ""), "ACTOR", glosses_v2)
        dom = _domain_for_places(all_pids, f"{h.get('polity','')} {h.get('label','')}")
        ranji_tier = _infer_ranji_tier(loc0, str(h.get("note", "")))
        add_node({
            "key": nkey,
            "kind": "ACTOR",
            "label": f"{h['label']} ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")",
            "domain": dom,
            "epistemic_tier": ranji_tier,
            "identity_status": id_st,
            "place_id": all_pids[0],
            "place_ids": all_pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "RANJI_3D",
            "source_locator": loc_str,
            "quote": (ev0.get("quote") or "")[:240],
            "anti_conflation_note": h.get("note") or "Atestasi pemegang gelar Ranji 3D; tidak digabung otomatis lintas dekade.",
            "researcher_gloss": gloss,
            "title_line_id": h.get("title_line_id"),
            "ranji_holder_id": hid,
        })
        for idx_p, pid in enumerate(all_pids):
            add_edge({
                "edge_id": f"RJ-PL-{hid}-{pid}",
                "source": nkey,
                "target": pid,
                "edge_kind": "ATTESTED_AT_PLACE" if idx_p == 0 else "CO_MENTIONED_PLACE",
                "label": f"Atestasi tempat ({y1})" if idx_p == 0 else f"Ko-sebutan wilayah ({y1})",
                "domain": dom,
                "epistemic_tier": ranji_tier if idx_p == 0 else "KANDIDAT_G6",
                "relation_status": "ARCHIVAL_ATTESTATION" if idx_p == 0 else "CO_OCCURRENCE_ONLY",
                "place_ids": [pid],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "RANJI_3D",
                "source_locator": loc_str,
                "quote": (ev0.get("quote") or "")[:220],
                "anti_conflation_note": "Tempat utama atestasi Ranji 3D." if idx_p == 0 else "Wilayah pendamping dari place_hint; dipisahkan sebagai ko-sebutan.",
                "is_identity_merge": False,
            })

    for re_item in viz["edges"]:
        src = ranji_holder_to_node.get(re_item.get("from"), re_item.get("from"))
        tgt = ranji_holder_to_node.get(re_item.get("to"), re_item.get("to"))
        if src not in nodes or tgt not in nodes:
            continue
        loc = re_item.get("locator") or {}
        loc_str = f"{loc.get('volume','')}:{loc.get('line_start','')}-{loc.get('line_end','')}" if loc else "viz_data.json"
        y1, y2 = _extract_years(f"{re_item.get('id','')} {loc.get('volume','')}", (nodes[src]["year_start"], nodes[tgt]["year_end"]))
        pids = list(dict.fromkeys((nodes[src].get("place_ids") or []) + (nodes[tgt].get("place_ids") or [])))
        if loc:
            edge_tier = _infer_ranji_tier(loc, str(re_item.get("caveat", "")))
        elif nodes[src].get("epistemic_tier") == "HTR_UNCHECKED" or nodes[tgt].get("epistemic_tier") == "HTR_UNCHECKED":
            edge_tier = "HTR_UNCHECKED"
        else:
            edge_tier = "KORPUS_CETAK"
        add_edge({
            "edge_id": f"RJ-E-{re_item['id']}",
            "source": src,
            "target": tgt,
            "edge_kind": re_item.get("type", "RANJI_RELATION"),
            "label": re_item.get("kin_term") or re_item.get("relation_type") or re_item.get("type"),
            "domain": _domain_for_places(pids, f"{nodes[src]['label']} {nodes[tgt]['label']}"),
            "epistemic_tier": edge_tier,
            "relation_status": "CANDIDATE_RELATION" if "CANDIDATE" in str(re_item.get("type", "")) else "ARCHIVAL_ATTESTATION",
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "RANJI_3D",
            "source_locator": loc_str,
            "quote": (re_item.get("quote") or "")[:220],
            "anti_conflation_note": re_item.get("caveat") or "",
            "is_identity_merge": False,
        })

    # All 12 alliance_edges from Ranji 3D (inter-polity alliances/claims/refuges)
    alliance_count = 0
    for al in viz.get("alliance_edges", []):
        src = legacy_key_to_place_id.get(al.get("from"))
        tgt = legacy_key_to_place_id.get(al.get("to"))
        if src in place_by_id and tgt in place_by_id:
            ev0 = (al.get("evidence") or [{}])[0]
            loc = ev0.get("locator") or {}
            loc_str = f"{loc.get('volume','')}:{loc.get('line_start','')}-{loc.get('line_end','')}" if loc else "viz_data.json"
            y = int(al.get("year") or 1663)
            pids = [src] if src == tgt else [src, tgt]
            add_edge({
                "edge_id": f"RJ-AL-{al['id']}",
                "source": src,
                "target": tgt,
                "edge_kind": f"ALLIANCE_{al.get('kind', 'LINK')}",
                "label": al.get("label", al["id"]),
                "domain": _domain_for_places(pids, al.get("label", "")),
                "epistemic_tier": "KORPUS_CETAK",
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": pids,
                "year_start": y,
                "year_end": y,
                "source_corpus": "RANJI_3D_ALLIANCE",
                "source_locator": loc_str,
                "quote": (ev0.get("quote") or ev0.get("claim") or "")[:220],
                "anti_conflation_note": f"Relasi antar-politi Ranji 3D ({al.get('kind')}); bukan penyatuan yurisdiksi tunggal.",
                "is_identity_merge": False,
            })
            alliance_count += 1

    # Cross-corpus candidate links: Passage overlap (ranji_graph_candidates.csv)
    with open(RANJI_CAND_PATH, encoding="utf-8", newline="") as fh:
        for idx, row in enumerate(csv.DictReader(fh), 1):
            rn = ranji_holder_to_node.get(row["ranji_id"])
            gn = row["graph_actor"]
            if rn in nodes and gn in nodes:
                pids = list(dict.fromkeys(nodes[rn].get("place_ids", []) + nodes[gn].get("place_ids", [])))
                y1, y2 = _extract_years(row.get("ranji_period"), (1660, 1681))
                add_edge({
                    "edge_id": f"XCORP-PASSAGE-{idx:03d}",
                    "source": rn,
                    "target": gn,
                    "edge_kind": "CROSS_CORPUS_CANDIDATE",
                    "label": "Disebut pada bagian yang sama (bukan penyatuan identitas)",
                    "domain": "PAINAN_PASISIA",
                    "epistemic_tier": "KANDIDAT_G6",
                    "relation_status": "CO_OCCURRENCE_ONLY",
                    "co_occurrence_only": True,
                    "place_ids": pids,
                    "year_start": y1,
                    "year_end": y2,
                    "source_corpus": "CROSSWALK_RANJI_G6",
                    "source_locator": f"{row.get('volume','')}:{row.get('ranji_lines','')} / G6:{row.get('graph_lines','')}",
                    "quote": row.get("ranji_quote", "")[:200],
                    "anti_conflation_note": row.get("join_semantics", ""),
                    "is_identity_merge": False,
                })

    # Cross-corpus title-form crosswalks (title_form_candidates.csv — wired via TITLE_CAND_PATH)
    siri_nara_rep = next((ranji_holder_to_node[h["id"]] for h in viz["holders"] if h.get("title_line_id") == "TITLE:SIRY_NARA" and h["id"] in ranji_holder_to_node), None)
    title_crosswalk_count = 0
    with open(TITLE_CAND_PATH, encoding="utf-8", newline="") as fh:
        for idx, row in enumerate(csv.DictReader(fh), 1):
            tline = row["title_line"]
            gn = row["graph_actor"]
            src_node = siri_nara_rep if tline == "TITLE:SIRY_NARA" and siri_nara_rep else "ENC:ACTOR:SRI_NARA_SALIDO_1720"
            if src_node in nodes and gn in nodes:
                pids = list(dict.fromkeys((nodes[src_node].get("place_ids") or []) + (nodes[gn].get("place_ids") or ["PL-SALIDO"])))
                add_edge({
                    "edge_id": f"XCORP-TITLE-{idx:03d}",
                    "source": src_node,
                    "target": gn,
                    "edge_kind": "CROSS_CORPUS_TITLE_FORM",
                    "label": f"Bentuk gelar sama: {row.get('matched_form', '')} (hipotesis)",
                    "domain": "PAINAN_PASISIA",
                    "epistemic_tier": "KANDIDAT_G6",
                    "relation_status": "CROSS_CORPUS_HYPOTHESIS",
                    "co_occurrence_only": True,
                    "place_ids": pids,
                    "year_start": 1667,
                    "year_end": 1673,
                    "source_corpus": "CROSSWALK_TITLE_FORM",
                    "source_locator": f"title_form_candidates.csv #{idx} ({tline})",
                    "quote": row.get("note", ""),
                    "anti_conflation_note": row.get("note", ""),
                    "is_identity_merge": False,
                })
                title_crosswalk_count += 1

    # 3. Source 3: Enklave Tambang Emas Salido (Actors + 20/20 Tier 1 + 17 GT_PAGEXML_NA + 23 VOC-MC + 25 RVJ + 18 Ships + 8 CARE + DOCX + Kroonenburg)
    salido_core_actors = [
        ("ENC:ACTOR:OLITSCH", "Dr. Benjamin Olitsch (Berghopman)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-PADANG"], 1681, 1682, "TRANSKRIPSI_PENELITI_DOCX", "ARCHIVE_ACTOR_VERIFIED", "Serah-terima Boven/Beneden Pagger 6 Jan 1682 (NA 7964_0055 HTR_DIVERIFIKASI_PENELITI) & inventaris harta peninggalan 8 Jul 1682 (penelitian-salida-1682.md)."),
        ("ENC:ACTOR:VAN_LEENEN", "Komandan Jan van Leenen", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-BAYANG", "PL-AIR_HAJI"], 1681, 1685, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Inspeksi Bayang/Tarusan 1682, serah-terima 7964_0055, dan ekspedisi ke Banda Sapuluah–Air Haji 1685 (8681_0215–0332)."),
        ("ENC:ACTOR:VOGEL", "Johann Wilhelm Vogel (Assaijeur)", ["PL-TAMBANG_SALIDO", "PL-PAINAN", "PL-SALIDO"], 1682, 1688, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Dual-assayer dengan Johan Hoffman (7964_0039/0041/0056 HTR_DIVERIFIKASI_PENELITI) & saksi etnografis topografi Painan–Salido (1704)."),
        ("ENC:ACTOR:HOFFMAN_ASSAIJEUR", "Johan Hoffman (Assaijeur)", ["PL-TAMBANG_SALIDO"], 1682, 1683, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Laporan kadar bijih 19 Mar 1682 (1087 lb, f 468:12:-; NA 7964_0056 HTR_DIVERIFIKASI_PENELITI)."),
        ("ENC:ACTOR:MULLER", "Gabriel Müller (Berghopman)", ["PL-TAMBANG_SALIDO", "PL-SALIDO"], 1687, 1690, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Rekap 142.460 lb bijih 1687 (NA 7531_0477) & pengaduan penambang 1689 atas pencucian ilegal 146.000 lb slam (VOC-MC-18)."),
        ("ENC:ACTOR:BOUDENS", "Abraham Boudens (Commandeur)", ["PL-PADANG", "PL-SALIDO", "PL-PAINAN"], 1693, 1697, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Pembelian Teluk Buton & pengalihan budak/material VOC ('heer Abraham Bouden's volck', VOC-MC-03/23, GM V: 792–793)."),
        ("ENC:ACTOR:METTENIUS", "Nicolaus Mettenius (Bergmeester)", ["PL-TAMBANG_SALIDO", "PL-SALIDO"], 1720, 1728, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Pembukaan ulang 1720 & inspeksi pemerasan bunga 8 stuivers/rd atas kuli upahan 3 Apr 1728 (NA 8519_0066, VOC-MC-04)."),
        ("ENC:ACTOR:BRUIJNINK", "Willem Maurits Bruijnink (Opperkoopman)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-PADANG"], 1732, 1734, "TRANSKRIPSI_PENELITI_DOCX", "ARCHIVE_ACTOR_VERIFIED", "Reaktivasi 1732, serah-terima Binnewijsend (NA 8526_0638 HTR_DIVERIFIKASI_PENELITI), dan sidang Vergaderinge van Justitie 14 Mar 1733 (NA 6891_0685 HTR_DIVERIFIKASI_PENELITI)."),
        ("ENC:ACTOR:BOLLMANN", "Johan Andreas Bollmann (Kepala Tambang)", ["PL-TAMBANG_SALIDO", "PL-SALIDO", "PL-PULAU_CINGKUK"], 1733, 1738, "TRANSKRIPSI_PENELITI_DOCX", "ARCHIVE_ACTOR_VERIFIED", "Laporan teknis 1736 (salido-1736.md), inisiator 20 akta visum kematian budak 1736–1737 & penutupan tambang 26 Jan 1738 (salida-1738.md, NA 8536_0230)."),
        ("ENC:ACTOR:STIGEHUIJS", "Christoffel Stigehuijs (Sekretaris Tambang)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], 1736, 1738, "TRANSKRIPSI_PENELITI_DOCX", "ARCHIVE_ACTOR_VERIFIED", "Pencatat resmi 20 akta visum forensik penghapusan buku aset manusia (afschrijving, salida-1738.md)."),
        ("ENC:ACTOR:ROTE_17", "17 Orang Budak Rote (Penebus Kemerdekaan Kolektif)", ["PL-SALIDO", "PL-PULAU_CINGKUK", "PL-PADANG"], 1690, 1690, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "11 dewasa + 6 anak menghimpun uang tunai (50 & 40 rx) demi menebus diri tetap di Pantai Barat (4 Agt 1690, NA 8494_0183–0184)."),
        ("ENC:ACTOR:DINA_PADANG", "Dina van Padang (terpisah dari Diana van Padang)", ["PL-PADANG", "PL-AMBON"], 1782, 1784, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Akta emansipasi di Ambon 27 Nov 1782 / reg. 1784 dengan bekal 25 rx (NA 6854_0765, HTR-SLV-07). Dijaga terpisah dari Diana van Padang (Batavia, NA 6847_0829)."),
        ("ENC:ACTOR:SRI_NARA_SALIDO_1720", "Panglima Sri Nara (Penyewa Tambang Salido 1720)", ["PL-SALIDO", "PL-TAMBANG_SALIDO", "PL-SUNGAI_PAGU"], 1673, 1720, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Sewa tambang 80 rd/tahun pada 18 Jan 1720 (NA 8510_0030, HTR-P2-09; koreksi HTR 1739->1720 via GM VII). Tidak disatukan otomatis dengan pemegang 1667–1687."),
        ("ENC:ACTOR:JURA_MEDA_1731", "Jura Meda van Indrapoura (1731)", ["PL-INDRAPURA", "PL-PADANG"], 1731, 1731, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Terdakwa perkara pengadilan Padang 1731 asal Indrapura (RVJ-08)."),
        ("ENC:ACTOR:TIOEDJOE_1729", "Tioedjoe (Terhukum Nias, 1729)", ["PL-SALIDO", "PL-TAMBANG_SALIDO", "PL-NIAS"], 1729, 1729, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Terhukum rantai Tambang Salido asal Nias 1729 bersama dua pelarian Pauh (RVJ-14)."),
        ("ENC:ACTOR:SIMADANG_1757", "Simadang van Saning Bakar (1757)", ["PL-PADANG"], 1757, 1757, "HTR_DIVERIFIKASI_PENELITI", "ARCHIVE_ACTOR_VERIFIED", "Kasus peradilan Padang 1757 terkait tiga budak Nias (NA 1.04.02 inv. 8582 scan 0143; RVJ-21)."),
        ("ENC:ACTOR:HURDT_1680", "Melchior Hurdt (Commandeur, 1680)", ["PL-PADANG", "PL-SALIDO"], 1680, 1680, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Pejabat VOC Westkust yang diperiksa Komisaris L. Pit pada 1680 (VOC-MC-07)."),
        ("ENC:ACTOR:DE_GRAEFF_1681", "Johan de Graeff (Luitenant-Bergmeester, 1681)", ["PL-TAMBANG_SALIDO", "PL-SALIDO", "PL-PADANG"], 1681, 1681, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Pimpinan tambang Salido yang dicopot Komisaris L. Pit pada 1681 (VOC-MC-08)."),
        ("ENC:ACTOR:DE_PAPE_1683", "Ds. Nathaniel de Pape (Pendeta VOC, 1683)", ["PL-PADANG", "PL-SALIDO"], 1683, 1683, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Pendeta VOC Padang yang diskors 1683 (VOC-MC-09)."),
        ("ENC:ACTOR:HOFMAN_1686", "Joannes Hofman (Administrateur, 1686–1692)", ["PL-PADANG", "PL-SALIDO"], 1686, 1692, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Administrateur VOC Padang–Salido dalam berkas audit 1686–1692 (VOC-MC-19)."),
        ("ENC:ACTOR:CROOST_1690", "Salomon Vermeeren & Isaacq Croost (Soldijboekhouders, 1690)", ["PL-PULAU_CINGKUK", "PL-PADANG"], 1690, 1690, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Pemegang buku gaji Pulau Cingkuk & sekretariat Padang (NA 8494_0053, PAY-1690-07)."),
        ("ENC:ACTOR:WEIJNS_1691", "Abraham Weijns (Mijns Administrateur, 1691)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], 1691, 1691, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Audit buku konsumsi tambang emas 4-bulanan & selisih 36 tong mesiu (NA 1498_1088, PAY-1691-10)."),
        ("ENC:ACTOR:WITMONT_1696", "Willem Witmont (Independent Fiscaal, 1696)", ["PL-PADANG", "PL-PULAU_CINGKUK"], 1696, 1696, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Pemeriksaan penyalahgunaan tukang/pekerja VOC dan tarif kostpenningen (NA 1578_0655 & 0827)."),
        ("ENC:ACTOR:SCHOESTER_1737", "W. J. Schoester (Residen Air Haji, 1737)", ["PL-AIR_HAJI", "PL-PADANG"], 1737, 1737, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Neraca sub-pos Air Haji ult. Feb 1737 memisahkan Europeesz vs Inlands soldijboek (NA 2411_0357)."),
        ("ENC:ACTOR:ZIGENHIRTT_1738", "Ernst August Zigenhirtt (Secunde Tambang, 1738)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], 1738, 1738, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Likuidasi rekening gaji penambang Eropa & permintaan kas 400 rd (NA 8536_0155)."),
        ("ENC:ACTOR:MALIM_SOETAN_1738", "Radja Nangsatti & Malim Soetan (Penyewa Tambang 1738)", ["PL-TAMBANG_SALIDO", "PL-SALIDO"], 1738, 1742, "TRANSKRIPSI_PENELITI_DOCX", "ARCHIVE_ACTOR_VERIFIED", "Kontrak sewa tahunan Tambang Salido sebesar 160 rd/tahun pasca-likuidasi Jan 1738 (salida-1738.md, NA 8536_0230)."),
        ("ENC:ACTOR:KROONENBURG_GARRISON_1739", "Garnisun & Huurlingen Pos Kroonenburg (1739–1742)", ["PL-KROONENBURG", "PL-SALIDO"], 1739, 1742, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Prajurit bayaran & permohonan 4 serdadu Bugis di Pos Kroonenburg pasca-penutupan Tambang Salido (NA 8539_0116/0123; 8542_0568/0758)."),
        ("PGY:ACTOR:TIGA_LOERAS_1685", "Penghulu Tiga Loeras / Tappang (1685–1760)", ["PL-TIGA_LURAH_TAPAN", "PL-INDRAPURA"], 1685, 1760, "HTR_UNCHECKED", "ARCHIVE_ACTOR_VERIFIED", "Sebutan kontemporer Tiga Loeras / Tappang dalam korpus HTR VOC 1685–1760 (0 kemunculan 'Basa Ampek Balai'; NA 8495_0262, 8551_0544)."),
        ("POL:ACTOR:PASAMAN_TRADERS_1664", "Orang Kaya & Bandar Lada Pasaman (1664–1672)", ["PL-PASAMAN", "PL-TIKU", "PL-PARIAMAN"], 1664, 1672, "KORPUS_CETAK", "ARCHIVE_ACTOR_VERIFIED", "Para pemegang otoritas dagang lada Pasaman dalam kontestasi poros Tiku–Pariaman (DR1664–1672)."),
    ]
    for k, lbl, pids, y1, y2, tier, idst, note in salido_core_actors:
        prim_dom = "PAGARUYUNG_RANTAU" if k.startswith("PGY:") else ("PAINAN_PASISIA" if k.startswith("POL:") else "ENCLOSURE_SALIDO")
        doms = _domains_list(prim_dom, pids, include_g6=(k in ("ENC:ACTOR:JURA_MEDA_1731", "PGY:ACTOR:TIGA_LOERAS_1685", "POL:ACTOR:PASAMAN_TRADERS_1664")))
        add_node({
            "key": k,
            "kind": "ACTOR",
            "label": lbl,
            "domain": prim_dom,
            "domains": doms,
            "epistemic_tier": tier,
            "identity_status": idst,
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "ENCLOSURE_SALIDO",
            "source_locator": note,
            "anti_conflation_note": note,
        })
        for pid in pids:
            add_edge({
                "edge_id": f"ENC-ACT-{k}-{pid}",
                "source": k,
                "target": pid,
                "edge_kind": "ENCLAVE_ACTOR_AT_PLACE",
                "label": f"Aktivitas tokoh ({y1}–{y2})",
                "domain": prim_dom,
                "domains": doms,
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pid],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "ENCLOSURE_SALIDO",
                "source_locator": note,
                "quote": note,
                "anti_conflation_note": note,
                "is_identity_merge": False,
            })

    # Include all 20 Tier 1 NA verified packets + all 17 GT_PAGEXML_NA packets
    pkt_lookup = {p["packet_id"]: p for p in enc["htr_packets"]}
    for pid_code, inv_scan in TIER1_PACKETS_20.items():
        pkt = pkt_lookup.get(pid_code, {})
        note_txt = pkt.get("critical_accounting_note") or pkt.get("verbatim_quote") or f"Pindai Tier 1 {inv_scan} terverifikasi citra NA."
        date_lbl = pkt.get("date_label") or "1682–1782"
        y1, y2 = _extract_years(date_lbl, (1682, 1738))
        pids = _match_place_ids(f"{note_txt} {pkt.get('verbatim_quote','')}", legacy_key_to_place_id, places) or ["PL-TAMBANG_SALIDO", "PL-SALIDO"]
        nkey = f"ENC:TIER1:{pid_code}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{pid_code}] NA {inv_scan} ({date_lbl})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI",
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "ENCLOSURE_SALIDO_TIER1",
            "source_locator": pkt.get("extract_file") or f"NA 1.04.02 {inv_scan}",
            "quote": (pkt.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"Tier 1 terverifikasi citra asli Nationaal Archief oleh peneliti (2026-12-23/24): {note_txt}",
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-T1-{pid_code}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "TIER1_VERIFIED_ARCHIVE",
                "label": f"Tier 1 Verified ({inv_scan})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI",
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "ENCLOSURE_SALIDO_TIER1",
                "source_locator": f"NA 1.04.02 {inv_scan}",
                "quote": note_txt[:220],
                "anti_conflation_note": "Telah dicocokkan ke citra scan Nationaal Archief.",
                "is_identity_merge": False,
            })

    gt_count = 0
    for pkt in enc["htr_packets"]:
        if pkt.get("reading_status") != "GT_PAGEXML_NA":
            continue
        pid_code = pkt["packet_id"]
        note_txt = pkt.get("critical_accounting_note") or pkt.get("verbatim_quote") or pid_code
        date_lbl = pkt.get("date_label") or "1682–1738"
        y1, y2 = _extract_years(date_lbl, (1737, 1738))
        pids = _match_place_ids(f"{note_txt} {pkt.get('verbatim_quote','')}", legacy_key_to_place_id, places) or ["PL-TAMBANG_SALIDO"]
        nkey = f"ENC:GT:{pid_code}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[GT {pid_code}] NA {pkt.get('inventory','')}_{pkt.get('scan','')} ({date_lbl})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": "GT_PAGEXML_NA",
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "ENCLOSURE_SALIDO_GT",
            "source_locator": pkt.get("extract_file") or f"NA {pkt.get('inventory','')}_{pkt.get('scan','')}",
            "quote": (pkt.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"Ground Truth PAGE-XML GLOBALISE NA: {note_txt}",
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-GT-{pid_code}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "GT_PAGEXML_ATTESTATION",
                "label": f"GT PAGE-XML ({pkt.get('inventory','')}_{pkt.get('scan','')})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": "GT_PAGEXML_NA",
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "ENCLOSURE_SALIDO_GT",
                "source_locator": pkt.get("extract_file") or "",
                "quote": note_txt[:220],
                "anti_conflation_note": "Ground Truth transkripsi tervalidasi.",
                "is_identity_merge": False,
            })
        gt_count += 1

    # 23 VOC Misconduct cases
    place_by_id = {p["place_id"]: p for p in places}
    colonial_malfeasance_cases: list[dict] = []
    mc_count = 0
    for c in enc["voc_misconduct"]["cases"]:
        mc_id = c["misconduct_id"]
        y = int(c.get("year") or 1690)
        tier = _map_enclosure_tier(c.get("verification_status", ""), c.get("source_layer", ""))
        pids = _match_place_ids(f"{c.get('place_context','')} {c.get('officials_and_actors','')} {c.get('modus_operandi','')}", legacy_key_to_place_id, places) or ["PL-SALIDO", "PL-PADANG"]
        nkey = f"ENC:MC:{mc_id}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{mc_id}] {c.get('officials_and_actors', mc_id)} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "term_origin": "VOC_COLONIAL_TERM",
            "role_category": "COLONIAL_OFFICIAL_MALFEASANCE",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_VOC_MISCONDUCT",
            "source_locator": f"{c.get('source_citation','')} ({c.get('file_path','')}:{c.get('line_start','')}-{c.get('line_end','')})",
            "quote": (c.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"{c.get('category','')}: {c.get('modus_operandi','')}",
        })
        colonial_malfeasance_cases.append({
            "case_id": mc_id,
            "node_key": nkey,
            "actor_bloc": "VOC",
            "category": (c.get("category") or "VOC_MISCONDUCT").strip(),
            "year": y,
            "date_label": (c.get("date_label") or str(y)).strip(),
            "place_ids": pids,
            "place_labels": [place_by_id[pid]["canonical_label"] for pid in pids if pid in place_by_id],
            "actors": (c.get("officials_and_actors") or mc_id).strip(),
            "modus_operandi": (c.get("modus_operandi") or "").strip(),
            "institutional_response": (c.get("batavia_or_audit_response") or "").strip(),
            "epistemic_tier": tier,
            "source_citation": (c.get("source_citation") or "").strip(),
            "file_path": (c.get("file_path") or "").strip(),
            "line_ref": f"{c.get('line_start','')}-{c.get('line_end','')}",
            "verbatim_excerpt": (c.get("verbatim_quote") or "").strip(),
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-MC-{mc_id}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "VOC_MISCONDUCT_CASE",
                "label": f"Perkara aparat {c.get('category', '')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_VOC_MISCONDUCT",
                "source_locator": c.get("source_citation", ""),
                "quote": (c.get("modus_operandi") or "")[:220],
                "anti_conflation_note": c.get("batavia_or_audit_response", ""),
                "is_identity_merge": False,
            })
        mc_count += 1

    # Colonial & Foreign Malfeasance Corpus (EIC, VOC luar Salido, & Perantara Asing)
    mal_csv_path = ROOT / "data/research/colonial_foreign_malfeasance_corpus.csv"
    mal_count = 0
    if mal_csv_path.is_file():
        with mal_csv_path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cid = (row.get("case_id") or "").strip()
                if not cid:
                    continue
                y_raw = (row.get("year") or "1700").strip()
                y = int(y_raw) if y_raw.isdigit() else 1700
                tier = (row.get("epistemic_tier") or "KORPUS_CETAK").strip()
                bloc = (row.get("actor_bloc") or "VOC").strip()
                raw_pids = [p.strip() for p in (row.get("place_ids") or "").split(";") if p.strip() in place_by_id]
                pids = raw_pids or ["PL-PADANG"]
                nkey = f"MAL:{cid}"
                dom = "ENCLOSURE_SALIDO" if "PL-SALIDO" in pids else "PAINAN_PASISIA"
                term_orig = "VOC_COLONIAL_TERM" if bloc == "VOC" else "MIXED"
                role_cat = (
                    "EIC_RESIDENT_PRIVATE_TRADE" if bloc == "EIC"
                    else ("FOREIGN_INTERMEDIARY" if bloc == "FOREIGN_INTERMEDIARY" else "COLONIAL_OFFICIAL_MALFEASANCE")
                )
                add_node({
                    "key": nkey,
                    "kind": "EVENT_EVIDENCE",
                    "label": f"[{cid}] {row.get('actors', cid)} ({row.get('date_label', y)})",
                    "domain": dom,
                    "epistemic_tier": tier,
                    "identity_status": "ARCHIVE_ACTOR_VERIFIED",
                    "term_origin": term_orig,
                    "role_category": role_cat,
                    "place_id": pids[0],
                    "place_ids": pids,
                    "year_start": y,
                    "year_end": y,
                    "source_corpus": f"MALFEASANCE_{bloc}",
                    "source_locator": f"{row.get('source_citation','')} ({row.get('file_path','')}:{row.get('line_ref','')})",
                    "quote": (row.get("verbatim_excerpt") or "")[:240],
                    "anti_conflation_note": f"{row.get('category','')}: {row.get('modus_operandi','')}",
                })
                for pl in pids:
                    add_edge({
                        "edge_id": f"MAL-{cid}-{pl}",
                        "source": nkey,
                        "target": pl,
                        "edge_kind": "COLONIAL_FOREIGN_MALFEASANCE",
                        "label": f"[{bloc}] {row.get('category', '')} ({y})",
                        "domain": dom,
                        "epistemic_tier": tier,
                        "relation_status": "ARCHIVAL_ATTESTATION",
                        "place_ids": [pl],
                        "year_start": y,
                        "year_end": y,
                        "source_corpus": f"MALFEASANCE_{bloc}",
                        "source_locator": row.get("source_citation", ""),
                        "quote": (row.get("modus_operandi") or "")[:220],
                        "anti_conflation_note": row.get("institutional_response", ""),
                        "is_identity_merge": False,
                    })
                colonial_malfeasance_cases.append({
                    "case_id": cid,
                    "node_key": nkey,
                    "actor_bloc": bloc,
                    "category": (row.get("category") or "").strip(),
                    "year": y,
                    "date_label": (row.get("date_label") or str(y)).strip(),
                    "place_ids": pids,
                    "place_labels": [place_by_id[pid]["canonical_label"] for pid in pids if pid in place_by_id],
                    "actors": (row.get("actors") or cid).strip(),
                    "modus_operandi": (row.get("modus_operandi") or "").strip(),
                    "institutional_response": (row.get("institutional_response") or "").strip(),
                    "epistemic_tier": tier,
                    "source_citation": (row.get("source_citation") or "").strip(),
                    "file_path": (row.get("file_path") or "").strip(),
                    "line_ref": (row.get("line_ref") or "").strip(),
                    "verbatim_excerpt": (row.get("verbatim_excerpt") or "").strip(),
                })
                mal_count += 1

    # 25 Raad van Justitie verdicts
    rvj_count = 0
    for v in enc["raad_justitie"]["verdicts"]:
        vid = v["verdict_id"]
        y = int(v.get("year") or 1733)
        tier = _map_enclosure_tier(v.get("verification_status", ""), v.get("source_layer", ""))
        pids = _match_place_ids(f"{v.get('place_context','')} {v.get('accused_and_actors','')} {v.get('offense_summary','')}", legacy_key_to_place_id, places) or ["PL-PADANG", "PL-TAMBANG_SALIDO"]
        nkey = f"ENC:RVJ:{vid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{vid}] {v.get('punishment_category', '')}: {v.get('accused_and_actors', vid)[:55]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_RAAD_JUSTITIE",
            "source_locator": f"{v.get('source_citation','')} ({v.get('file_path','')})",
            "quote": (v.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"{v.get('court_forum','')}: {v.get('sentence_summary','')}",
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-RVJ-{vid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "RAAD_VAN_JUSTITIE_VERDICT",
                "label": f"Vonis {v.get('punishment_category', '')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_RAAD_JUSTITIE",
                "source_locator": v.get("source_citation", ""),
                "quote": (v.get("sentence_summary") or "")[:220],
                "anti_conflation_note": v.get("causal_cross_test_note", ""),
                "is_identity_merge": False,
            })
        rvj_count += 1

    # 18 Ship Manifests
    ship_count = 0
    for s in enc["ship_manifests"]:
        mid = s["manifest_id"]
        y = int(s.get("year") or 1682)
        tier = _map_enclosure_tier(s.get("verification_status", ""), s.get("source_layer", ""))
        pids = _match_place_ids(f"{s.get('route_from','')} {s.get('route_to','')} {s.get('origin_group','')} {s.get('cargo_items_summary','')}", legacy_key_to_place_id, places) or ["PL-PULAU_CINGKUK", "PL-BATAVIA"]
        nkey = f"ENC:SHIP:{mid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{mid}] Kapal {s.get('ship_name', mid)} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_SHIP_MANIFEST",
            "source_locator": s.get("source_citation", ""),
            "quote": (s.get("cargo_items_summary") or s.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"Rute: {s.get('route_from','?')} -> {s.get('route_to','?')} | {s.get('enslaved_in_cargo_note') or s.get('cargo_items_summary','')}",
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-SHIP-{mid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "SLAVE_VOYAGE_OR_CARGO",
                "label": f"Manifes kapal {s.get('ship_name','')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_SHIP_MANIFEST",
                "source_locator": s.get("source_citation", ""),
                "quote": (s.get("cargo_items_summary") or "")[:220],
                "anti_conflation_note": "Angka populasi lintas tahun dipisahkan.",
                "is_identity_merge": False,
            })
        ship_count += 1

    # 8 CARE named individuals (anti-death work restoration)
    care_count = 0
    for cp in enc["care_named_individuals"]:
        pid_c = cp["person_id"]
        tier = _map_enclosure_tier("", "", cp.get("reading_status", ""))
        y1, y2 = _extract_years(cp.get("year_label"), (1736, 1737))
        pids = _match_place_ids(f"{cp.get('agency_or_event_note','')} {cp.get('origin_or_group','')} {cp.get('name','')}", legacy_key_to_place_id, places) or ["PL-TAMBANG_SALIDO"]
        nkey = f"ENC:CARE:{pid_c}"
        add_node({
            "key": nkey,
            "kind": "ACTOR",
            "label": f"{cp['name']} ({cp.get('origin_or_group', '')}, {cp.get('year_label', '')})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED" if tier == "HTR_DIVERIFIKASI_PENELITI" else "CANDIDATE_ACTOR",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "ENCLOSURE_CARE_INDIVIDUALS",
            "source_locator": f"{pid_c} · Packet {cp.get('packet_id','')} ({cp.get('year_label','')})",
            "quote": cp.get("colonial_term", ""),
            "anti_conflation_note": f"Pemulihan CARE anti-death work: {cp.get('agency_or_event_note','')}",
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-CARE-{pid_c}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "CARE_NAMED_PERSON",
                "label": f"Individu bernama ({cp.get('year_label', '')})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "ENCLOSURE_CARE_INDIVIDUALS",
                "source_locator": cp.get("packet_id", ""),
                "quote": cp.get("agency_or_event_note", "")[:220],
                "anti_conflation_note": "Dijaga sebagai individu terpisah.",
                "is_identity_merge": False,
            })
        care_count += 1

    # 3b. 6 Remaining Enclosure Salido Modules (payroll_ledgers, local_elite_debts, settlement_4layers, visum_afschrijving, assets_consumptie, mine_economics)
    payroll_ledgers_count = 0
    for row in enc.get("payroll_ledgers", {}).get("rows", []):
        lid = row["ledger_id"]
        y = int(row.get("year") or 1681)
        tier = _map_enclosure_tier(row.get("verification_status", ""), row.get("source_layer", ""))
        pids = _match_place_ids(
            f"{row.get('site_scope', '')} {row.get('ranks_or_actors', '')} {row.get('accounting_mechanism', '')}",
            legacy_key_to_place_id,
            places,
        ) or ["PL-TAMBANG_SALIDO", "PL-PADANG"]
        nkey = f"ENC:PAY:{lid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{lid}] Gaji/Beban {row.get('account_layer', '')}: {row.get('ranks_or_actors', lid)[:52]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_PAYROLL_LEDGERS",
            "source_locator": row.get("source_citation", ""),
            "quote": (row.get("verbatim_quote") or row.get("recorded_amount_raw") or "")[:240],
            "anti_conflation_note": f"{row.get('recorded_amount_raw', '')} — {row.get('critical_accounting_note', '')}"[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-PAY-{lid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "PAYROLL_SOLDIJ_LEDGER",
                "label": f"Buku gaji {row.get('account_layer', '')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_PAYROLL_LEDGERS",
                "source_locator": row.get("source_citation", ""),
                "quote": (row.get("recorded_amount_raw") or "")[:220],
                "anti_conflation_note": (row.get("critical_accounting_note") or "")[:220],
                "is_identity_merge": False,
            })
        payroll_ledgers_count += 1

    local_elite_debts_count = 0
    for row in enc.get("local_elite_debts", []):
        did = row["debt_id"]
        y = int(row.get("year") or 1681)
        tier = _map_enclosure_tier(row.get("verification_status", ""), row.get("source_layer", ""))
        pids = _match_place_ids(
            f"{row.get('site_scope', '')} {row.get('local_counterparty', '')} {row.get('political_effect_note', '')}",
            legacy_key_to_place_id,
            places,
        ) or ["PL-PULAU_CINGKUK", "PL-SALIDO"]
        nkey = f"ENC:DEBT:{did}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{did}] Utang/Kontrak {row.get('local_counterparty', did)[:52]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_LOCAL_ELITE_DEBTS",
            "source_locator": row.get("source_citation", ""),
            "quote": (row.get("amount_raw") or row.get("accounting_mechanism") or "")[:240],
            "anti_conflation_note": (row.get("political_effect_note") or row.get("accounting_mechanism") or "")[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-DEBT-{did}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "ELITE_DEBT_CONTRACT",
                "label": f"Piutang/kontrak {row.get('contract_type', '')[:28]} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_LOCAL_ELITE_DEBTS",
                "source_locator": row.get("source_citation", ""),
                "quote": (row.get("amount_raw") or "")[:220],
                "anti_conflation_note": (row.get("political_effect_note") or "")[:220],
                "is_identity_merge": False,
            })
        local_elite_debts_count += 1

    settlement_4layers_count = 0
    for row in enc.get("settlement_4layers", {}).get("cases", []):
        cid = row["case_id"]
        y = int(row.get("year") or 1682)
        tier = _map_enclosure_tier(row.get("verification_status", ""), row.get("source_layer", ""))
        pids = _match_place_ids(
            f"{row.get('place_context', '')} {row.get('actors_summary', '')} {row.get('analytical_summary', '')}",
            legacy_key_to_place_id,
            places,
        ) or ["PL-TAMBANG_SALIDO", "PL-PADANG"]
        nkey = f"ENC:SET:{cid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{cid}] Lapis {row.get('layer_num', '')} {row.get('settlement_pathway', '')}: {row.get('actors_summary', cid)[:48]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_SETTLEMENT_4LAYERS",
            "source_locator": f"{row.get('source_citation', '')} ({row.get('file_path', '')})",
            "quote": (row.get("verbatim_quote") or row.get("analytical_summary") or "")[:240],
            "anti_conflation_note": (row.get("analytical_summary") or "")[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-SET-{cid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "SETTLEMENT_4LAYERS_CASE",
                "label": f"Permukiman lapis {row.get('layer_num', '')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_SETTLEMENT_4LAYERS",
                "source_locator": row.get("source_citation", ""),
                "quote": (row.get("analytical_summary") or "")[:220],
                "anti_conflation_note": "Dijaga pada domain Enclosure Salido.",
                "is_identity_merge": False,
            })
        settlement_4layers_count += 1

    visum_afschrijving_count = 0
    for row in enc.get("visum_afschrijving", []):
        vid = row["visum_id"]
        y, _ = _extract_years(row.get("act_date", ""), (1736, 1737))
        tier = _map_enclosure_tier("", row.get("source_layer", ""))
        pids = _match_place_ids(
            f"{row.get('origin_recorded', '')} Tambang Salido Pulau Cingkuk",
            legacy_key_to_place_id,
            places,
        ) or ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"]
        nkey = f"ENC:VISUM:{vid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{vid}] Visum Afschrijving ({row.get('subject_count', 1)} jiwa): {row.get('subjects_named', vid)[:46]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_VISUM_AFSCHRIJVING",
            "source_locator": f"{row.get('file_path', '')} L{row.get('line_start', '')}-{row.get('line_end', '')} ({row.get('act_date', '')})",
            "quote": (row.get("verbatim_excerpt") or "")[:240],
            "anti_conflation_note": f"Pemeriksa: {row.get('surgeon_name', '')} / {row.get('secretary_name', '')} / {row.get('commander_requester', '')} | {row.get('accounting_function', '')}"[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-VISUM-{vid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "VISUM_AFSCHRIJVING_ACT",
                "label": f"Akta visum {vid} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_VISUM_AFSCHRIJVING",
                "source_locator": f"{row.get('file_path', '')} ({row.get('act_date', '')})",
                "quote": (row.get("recorded_cause") or "")[:220],
                "anti_conflation_note": (row.get("accounting_function") or "")[:220],
                "is_identity_merge": False,
            })
        visum_afschrijving_count += 1

    assets_consumptie_count = 0
    for row in enc.get("assets_consumptie", []):
        aid = row["asset_id"]
        y = int(row.get("year") or 1682)
        tier = _map_enclosure_tier(row.get("verification_status", ""), row.get("source_layer", ""))
        pids = _match_place_ids(
            f"{row.get('site_scope', '')} {row.get('item_name', '')}",
            legacy_key_to_place_id,
            places,
        ) or ["PL-TAMBANG_SALIDO"]
        nkey = f"ENC:ASSET:{aid}"
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[{aid}] Aset/Konsumsi {row.get('category', '')}: {row.get('item_name', aid)[:48]} ({y})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_ASSETS_CONSUMPTIE",
            "source_locator": row.get("source_citation", ""),
            "quote": (row.get("quantity_or_value_raw") or row.get("item_name") or "")[:240],
            "anti_conflation_note": (row.get("accounting_treatment") or "")[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-ASSET-{aid}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "ASSET_CONSUMPTIE_LIQUIDATION",
                "label": f"Aset {row.get('category', '')} ({y})",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_ASSETS_CONSUMPTIE",
                "source_locator": row.get("source_citation", ""),
                "quote": (row.get("quantity_or_value_raw") or "")[:220],
                "anti_conflation_note": (row.get("accounting_treatment") or "")[:220],
                "is_identity_merge": False,
            })
        assets_consumptie_count += 1

    mine_economics_count = 0
    for idx, row in enumerate(enc.get("mine_economics", []), start=1):
        y, _ = _extract_years(row.get("year_fiscal", ""), (1680, 1680))
        pids = _match_place_ids(
            f"{row.get('scope', '')} {row.get('confidence_note', '')} Padang Tambang Salido",
            legacy_key_to_place_id,
            places,
        ) or ["PL-PADANG", "PL-TAMBANG_SALIDO"]
        nkey = f"ENC:ECON:{idx:02d}"
        quote_econ = f"Winst/Rev: {row.get('revenue_raw') or '-'} | Lasten/Cost: {row.get('cost_raw') or '-'} | Net: {row.get('net_raw') or '-'} | Ore: {row.get('ore_qty_raw') or '-'}"[:240]
        add_node({
            "key": nkey,
            "kind": "EVENT_EVIDENCE",
            "label": f"[ECON-{idx:02d}] Neraca {row.get('metric_type', '')} {row.get('scope', '')} ({row.get('year_fiscal', y)})",
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": "KORPUS_CETAK",
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_MINE_ECONOMICS",
            "source_locator": f"{row.get('source_document', '')} · {row.get('source_ref', '')} ({row.get('year_fiscal', '')})",
            "quote": quote_econ,
            "anti_conflation_note": (row.get("confidence_note") or "Neraca periodik tanpa agregasi lintas buku.")[:260],
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-ECON-{idx:02d}-{pl}",
                "source": nkey,
                "target": pl,
                "edge_kind": "MINE_ECONOMICS_LEDGER",
                "label": f"Neraca {row.get('year_fiscal', y)}",
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": "KORPUS_CETAK",
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y,
                "year_end": y,
                "source_corpus": "ENCLOSURE_MINE_ECONOMICS",
                "source_locator": f"{row.get('source_document', '')} {row.get('source_ref', '')}",
                "quote": quote_econ[:220],
                "anti_conflation_note": (row.get("confidence_note") or "Neraca periodik tanpa agregasi lintas buku.")[:220],
                "is_identity_merge": False,
            })
        mine_economics_count += 1

    # Key TRANSKRIPSI_PENELITI_DOCX & Pos Kroonenburg nodes
    docx_kroon_nodes = [
        ("ENC:DOCX:1733_HUIJS_TEN_DONK", "Kapal 't Huijs ten Donk (201/208 budak Madagaskar & tutup buku f 171.441)", ["PL-PULAU_CINGKUK", "PL-TAMBANG_SALIDO", "PL-MADAGASKAR"], 1733, 1733, "TRANSKRIPSI_PENELITI_DOCX", "dari-sillida-1733.md L14-20, L134-148"),
        ("ENC:DOCX:1733_HET_DUIJFJEN", "Dewan Politik Salido: 4 Terhukum Kapal Het Duijfjen Tanpa Rantai (24 Agt 1733)", ["PL-TAMBANG_SALIDO", "PL-BATAVIA"], 1733, 1733, "TRANSKRIPSI_PENELITI_DOCX", "dari-sillida-1733.md L274-283"),
        ("ENC:DOCX:1738_VISUM_20", "Register 20 Akta Visum Forensik Kematian Budak (afschrijving, 1736–1737)", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-MADAGASKAR"], 1736, 1737, "TRANSKRIPSI_PENELITI_DOCX", "salida-1738.md L615-2119 (NA 8536)"),
        ("ENC:DOCX:1738_ABANDON", "Penutupan Tambang Salido 26 Jan 1738 (67 Padang, 172 Batavia, lastpost f 40.635)", ["PL-TAMBANG_SALIDO", "PL-PADANG", "PL-BATAVIA"], 1738, 1738, "TRANSKRIPSI_PENELITI_DOCX", "salida-1738.md L25-105 (NA 8536_0230)"),
        ("ENC:KROON:1721_1742", "Pos Kroonenburg & Pasca-Likuidasi (huurlingen 1739, perang 1740–1741, Bugis 1742)", ["PL-KROONENBURG", "PL-SALIDO", "PL-SUNGAI_PAGU"], 1721, 1742, "HTR_UNCHECKED", "NA 8511_0114, 8517_0031, 8539_0116/0123, GM X hlm. 655–656, 8542_0568/0758"),
    ]
    for k, lbl, pids, y1, y2, tier, loc_s in docx_kroon_nodes:
        add_node({
            "key": k,
            "kind": "EVENT_EVIDENCE",
            "label": lbl,
            "domain": "ENCLOSURE_SALIDO",
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "ENCLOSURE_SALIDO_DOCX",
            "source_locator": loc_s,
            "anti_conflation_note": loc_s,
        })
        for pl in pids:
            add_edge({
                "edge_id": f"ENC-DK-{k}-{pl}",
                "source": k,
                "target": pl,
                "edge_kind": "ENCLAVE_EVIDENCE_LINK",
                "label": lbl[:48],
                "domain": "ENCLOSURE_SALIDO",
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "ENCLOSURE_SALIDO_DOCX",
                "source_locator": loc_s,
                "quote": lbl,
                "anti_conflation_note": loc_s,
                "is_identity_merge": False,
            })

    # 4. Source 4: Politik Pasisia, Krisis EIC 1686-1687, Dewan Padang 1698 (anti-konflasi), Jalur Pagaruyung, 3 Wilayah Kosong, & 3 Tambo
    pol_nodes = [
        ("COUNCIL:PADANG_1698_PANGLIMA_RADJA", "Panglima-radja (Penandatangan CD4 DXCVII, Padang 1698)", "COUNCIL_OFFICE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-L6314", "Terpisah dari Radja d'Ilier, Radja de Padang, Dato Bandhara Padang, dan Radja Darat dalam selembar akta CD4 DXCVII (19 Jun 1698)."),
        ("COUNCIL:PADANG_1698_RADJA_DILIER", "Radja d'Ilier / Tuanku Panglima Raja di Hilir (CD4 DXCVII, Padang 1698)", "COUNCIL_OFFICE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-L6314; UndangAdatLembagaMinang.md L4568-4571", "Pemegang jabatan dewan terpisah dari Panglima-radja & Radja de Padang pada CD4 DXCVII (1698), dan terpisah secara geografis dari Radia d'Ilhier Baros (1690/1698)."),
        ("COUNCIL:PADANG_1698_RADJA_DE_PADANG", "Radja de Padang / Raja di Padang (Penandatangan CD4 DXCVII, Padang 1698)", "COUNCIL_OFFICE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-L6314", "Penandatangan terpisah dan simultan bersama Panglima-radja dan Radja d'Ilier dalam akta 19 Jun 1698."),
        ("COUNCIL:PADANG_1698_RADJA_DARAT", "Radja Darat (Penandatangan CD4 DXCVII, Padang 1698)", "COUNCIL_OFFICE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-L6314", "Bagian dari struktur dewan kolektif kota dagang Padang 1698."),
        ("COUNCIL:BAROS_1690_RADIA_DILHIER", "Radia d'Ilhier (Mage Radia) — Baros (CD3 DXXXII 1690 & CD4 DXCIX 1698)", "COUNCIL_OFFICE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BAROS"], 1690, 1698, "CD3.md L23549-23638; CD4.md L6597", "Pasangan dualistik Radia d'Houlou di Baros; dibedakan eksplisit dari orangkaya Panglima-radja Padang dan Radja d'Ilier Padang."),
        ("EIC:POTTS_BLOOME_1686", "Samuel Potts & Benjamin Bloome (EIC Batang Kapas–Silebar, 1686)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BATANG_KAPAS", "PL-SILEBAR", "PL-INDRAPURA"], 1686, 1687, "BL IOR G/35/198 ff. 87-90; NA 8492_0166-0176", "Surat 18 Sep 1686 (Bloome) menelanjangi klaim penyerahan Baros–Silebar dan menyebut posisi Batang Kapas sekadar 'Bravado' tanpa kemampuan militer melawan 'first Possession' VOC."),
        ("PGY:PIAMAN_PARA_1686", "Radja Piaman Para & 10/11 Mantri Banda Sapuluah (Rekrutmen Limo Kaum 1686)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-BANDA_SAPULUAH", "PL-BATANG_KAPAS", "PL-LIMO_KAUM", "PL-AMPING_PARAK"], 1686, 1687, "NA 8492_0068 L19-37; NA 8492_0166-0170", "Elite Banda Sapuluah yang menjemput utusan kecil Limo Kaum (Radjas Duachelas: cegam gam & celikan) ke Batang Kapas — contoh politisasi legitimasi dari bawah."),
        ("PGY:MONANCABO_1600_1632", "Fase Pra-Pagaruyung: Monancabo / Manincabo (0 Kemunculan Pagaruyung, 1600–1632)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-PADANG", "PL-PARIAMAN", "PL-ACEH"], 1600, 1632, "DR1624–1634; CD I; audit-sultan-alif L41–52", "Catatan pelaut Portugis (1512+) dan laporan awal VOC (1600–1632) memakai nama kolektif Monancabo/Manincabo dengan 0 kemunculan toponim Pagaruyung."),
        ("PGY:ACEH_JAMES_1615_NO_PGY", "Surat Emas Iskandar Muda ke Raja James I: Klaim Barus–Silebar Tanpa Pagaruyung (1615)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-ACEH", "PL-PAGARUYUNG", "PL-BAROS", "PL-TIKU", "PL-PARIAMAN", "PL-INDRAPURA", "PL-SILEBAR"], 1615, 1615, "MS. Laud Or. b. I (R); biostor-176520.md L1215–1240", "Surat diplomatik 1615/1024 H mencantumkan Barus–Silebar sebagai pihak maghrib Aceh tanpa menyebut Pagaruyung, sekaligus menolak izin dagang Inggris di Tiku–Pariaman ('negri dusun, lagi jauh deri-pada kita')."),
        ("PGY:SOLTAN_PAGAROYONGH_1641", "Soltan Pagaroyongh — Coninck der Manicabersen in Andragirj (10 Mei 1641)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-INDERAGIRI", "PL-SITIUNG", "PL-BATAVIA"], 1641, 1641, "DR1640–1641 L15092–15115", "Penyebutan perdana toponim Pagaruyung dalam korpus cetak VOC melalui Rantau Timur (Inderagiri): mengutus Nachoda Poete ke GG Antonio van Diemen dengan ungkapan 'Batavia is Pagaroyongh ende Pagaroyongh is Batavia', 33 tahun sebelum wafatnya Kaisar 1674."),
        ("PGY:RADJA_PAGGER_OEDJONG_1663", "Radja Pagger Oedjong & 4 Subalterne Regenten via Jambi (17 Mei 1663)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-JAMBI"], 1663, 1663, "DR1663 L9977–9985; pendamping HTR NA 7612_0404", "Laporan residen VOC Evert Michiels dari Jambi mencatat pemberontak Tanjung–Kumang bersekutu dengan 1 dari 4 subalterne regenten di bawah Radja Pagger Oedjong (disebut penguasa emas dan lada timur–barat Sumatra)."),
        ("PGY:BUNGA_SETANGKAI_1669", "Siry Sulthan Agmettha — Takhta 'Een Bondel Bloemkens' / Bunga Setangkai (1669)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-SUNGAI_TARAB", "PL-PADANG"], 1669, 1669, "DR1668–1669 L14166–14203", "Surat resmi 26 Sep 1076 H (dimuat 19 Mar 1669) ditulis di atas takhta 'een bondel bloemkens' (Bunga Setangkai), menyebut leluhur Iskandar Sulcornenny dan menegaskan Jacob Pits (Panglima Tsiaya Radja) sebagai wakil di pesisir."),
        ("PGY:ZULTHAN_CALIFATOELA_1679", "Zulthan Califatoela (Utusan Hulu Batang Hari ke Batavia, 1679)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-JAMBI", "PL-BATAVIA", "PL-PAGARUYUNG"], 1679, 1679, "DR1679 L14732-14761", "Mengirim 2 duta lewat Jambi menagih uang tahunan Baros–Silebar; ditolak Batavia sesudah audit Padang (DR1679)."),
        ("PGY:EAST_DIAS_1685", "Panglima Radja vs Ekspedisi Thomas Dias (Kuantan bukan Pagaruyung, 1685)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1683, 1685, "NA 7612_0404 (1663); 8589_0076 (1683); 8064_0178 (1685)", "Toponim Pagaruyung hadir perdana di Rantau Timur (1641–1685); pada 8064_0178 Panglima Radja menyanggah bahwa Dias hanya sampai Kuantan."),
        ("PGY:PADANG_GANTING_1702", "Touan Kali Machamedsa & Penghulu Padang Ganting (Doktrin Een Gelijck Gesag, 1702)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH"], 1702, 1702, "NA 8368_0420-0450", "Membongkar surat palsu dan merumuskan doktrin kesetaraan kuasa (een gelijck gesag) antara raja darat dan Panglima pesisir."),
        ("PGY:TIGA_LURAH_TAPAN", "Tiga Lurah (Tapan–Lunang–Silaut: 0 Kemunculan HTR Basa Ampek Balai)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-TIGA_LURAH_TAPAN", "PL-INDRAPURA"], 1685, 1760, "NA 8495_0262, 8551_0544, 8577_0027, 9489_0642; PP 50/1999", "Penyaringan 2.012 ZIP HTR VOC mencatat 0 kemunculan 'Basa Ampek Balai'/'Makhdum'; istilah sezaman adalah Tiga Loeras / Tappang."),
        # Menghubungkan wilayah yang sebelumnya 0 simpul (Kambang, Pasaman, Batipuah) + 3 simpul TAMBO_ADAT_SEBAGAI_GEJALA
        ("PGY:KAMBANG_GOLD_OUTLET", "Koridor Emas Sungai Pagu via Kambang & Batang Kapas (1686–1687)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-KAMBANG", "PL-SUNGAI_PAGU", "PL-BATANG_KAPAS"], 1686, 1687, "GM V L2701–2705; NA 8492_0239", "Saluran keluar alami emas Sungai Pagu menuju pesisir Banda Sapuluah melalui Kambang dan Batang Kapas."),
        ("POL:PASAMAN_1664_1672", "Bandar Lada Pasaman & Poros Tiku–Pariaman (1664–1672)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-TIKU", "PL-PARIAMAN"], 1664, 1672, "DR1664–1672; viz_data.json PLACE:PASAMAN", "Simpul dagang lada dan kontestasi pesisir utara antara Pasaman, Tiku, dan Pariaman."),
        ("PGY:BATIPUAH_1676", "Bandhara Panjangh dari Batipuah & Poros Sungai Tarab (1676)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-ULAKAN", "PL-PARIAMAN"], 1676, 1676, "GM IV L3224–3255 (23 Nov 1676)", "Dalam krisis suksesi 1674–1676, keempat rijxraden buntu lalu Bandhara Panjangh dari Batipuah bersama Bandara Pouty (Sungai Tarab) mengirim pasukan ke Ulakan–Pariaman."),
        ("POL:AGAM_REGENTEN_1682_1689", "Bergvolkeren & Regenten Agam (Poros Tiku–Pariaman–Ulakan, 1682–1689)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-TIKU", "PL-PARIAMAN", "PL-ULAKAN"], 1682, 1689, "GM IV hlm. 556, 558; GM V hlm. 86, 134, 227, 325", "Pembaruan persahabatan Agam–IX Koto (1683), dukungan tak langsung bagi Orangkaja Besar Tiku & Radja Macota, suaka Radja Ibrahim Pariaman sejak 1676, serta sengketa tol kapas Agam–Ulakan (1688–1689)."),
        ("POL:AGAM_POUNGLOUS_PRIAMAN_1694", "Pounglous Agam & Utusan Mahorom dari Dato Sirinarra (Komisi Pariaman, 1693–1694)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-PADANG"], 1693, 1694, "NA 1557_0860–0862; NA 8365_0537–0592 (HTR_UNCHECKED)", "Perundingan komisi Padang–Pariaman bersama Pounglous Agam mengenai pasokan beras/pangan dan gudang garam di Pariaman."),
        ("POL:AGAM_5_NAGARI_1714_1715", "Regenten Agam & 5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo, 1714–1715)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-KOTO_GADANG", "PL-PARIAMAN", "PL-PADANG", "PL-BATIPUAH", "PL-SUNGAI_TARAB"], 1714, 1715, "NA 8083_0425, 0433 (4 Nov 1714); NA 8377_0018 (HTR_UNCHECKED); GM VII hlm. 154", "Korespondensi resmi Padang kepada gesamentlijke Regenten van Agam dan pembukaan paksa jalur dagang ke Pariaman oleh 5 nagari Agam dengan pedang."),
        ("TAMBO:INDERAPURA_2023", "Naskah Tambo Inderapura (Salinan Abad ke-20 / Sisipan Halaman 139)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-INDRAPURA", "PL-PAGARUYUNG", "PL-TIGA_LURAH_TAPAN", "PL-PADANG"], 1900, 1936, "TAMBO INDERAPURA_2023.md L163-174, L4546-4577, L6447-6465, L7848-7861", "Dibaca sebagai gejala wacana legitimasi era penyalinan (penolakan sapiah balahan & Tuan Sayyidina, serta kisah Tuanku Panglima Raja di Padang/Maharaja Kacik), bukan penentu tarikh abad ke-17."),
        ("TAMBO:UU_ADAT_MINANG", "Undang-Undang Adat Lembaga Minangkabau (Silsilah Tuanku Panglimo Raja di Hilir)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-PADANG", "PL-LIMO_KAUM"], 1800, 1900, "UndangAdatLembagaMinang.md L1212-1213, L4568-4571, L4600-4602", "Teks adat menempatkan Tuanku nan Suluah bergelar Tuanku Panglimo Raja di Hilir (suku Jambak) sejajar tradisi Rang Kayo Kecil Padang sebagai gejala silsilah adat."),
        ("TAMBO:DARWIS_THAIB_1965", "Darwis Thaib Datuk Sidi Bandaro (1965): Adat Minangkabau & Paksi Pesisir", "EVENT_EVIDENCE", "PAINAN_PASISIA", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-BAYANG", "PL-BUNGO_PASANG", "PL-SUNGAI_PAGU", "PL-PAINAN"], 1965, 1965, "darwis-thaib-seluk-beluk-adat-minangkabau-1965-h112-121.md", "Merekam pola Bayang nan Tujuh, pasangan Bungo Pasang–Painan, 4 Basa Andiko Sungai Pagu, dan prinsip kato pusako 'Berdiri Radjo, sekato Alam'."),
    ]
    for k, lbl, kind, dom, tier, pids, y1, y2, loc_s, note in pol_nodes:
        add_node({
            "key": k,
            "kind": kind,
            "label": lbl,
            "domain": dom,
            "epistemic_tier": tier,
            "identity_status": "SEPARATE_OFFICE_HOLDER" if kind == "COUNCIL_OFFICE" else "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "PASISIA_PAGARUYUNG" if tier != "TAMBO_ADAT_SEBAGAI_GEJALA" else "TAMBO_GEJALA",
            "source_locator": loc_s,
            "anti_conflation_note": note,
            "researcher_gloss": _attach_gloss(lbl, "ACTOR", glosses_v2),
        })
        for pl in pids:
            add_edge({
                "edge_id": f"POL-{k}-{pl}",
                "source": k,
                "target": pl,
                "edge_kind": "TAMBO_DISCOURSE_LINK" if tier == "TAMBO_ADAT_SEBAGAI_GEJALA" else "POLITY_OR_COUNCIL_ATTESTATION",
                "label": f"Wacana adat ({y1})" if tier == "TAMBO_ADAT_SEBAGAI_GEJALA" else (f"Atestasi {y1}" + (f"–{y2}" if y2 != y1 else "")),
                "domain": dom,
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "PASISIA_PAGARUYUNG" if tier != "TAMBO_ADAT_SEBAGAI_GEJALA" else "TAMBO_GEJALA",
                "source_locator": loc_s,
                "quote": note,
                "anti_conflation_note": note,
                "is_identity_merge": False,
            })

    # 4b. Wilayah Pasisia Tengah–Utara (Pauh, Koto Tangah, Pariaman, Tiku, Ulakan, Pasaman, Air Bangis, Natal, Baros, Singkil)
    pasisia_north_actors = [
        ("POL:RADJA_POETI_1680", "Radja Poeti (Koto Tangah & Pauh, 1680)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-KOTO_TANGAH", "PL-PAUH", "PL-PADANG"], 1680, 1680, "CD3 p.230 (1680)", "Penghulu terkemuka koalisi Koto Tangah dan Pauh yang menghimpun pasukan menghadapi tekanan VOC di Padang pada 1680."),
        ("POL:KOTO_TANGAH_10_1682", "10 Utusan Penghulu Koto Tangah (1682)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-KOTO_TANGAH", "PL-PADANG"], 1682, 1682, "CD3 p.309 (1682)", "Sepuluh utusan resmi penguasa Koto Tangah yang menghadap otoritas VOC di Padang pada 1682."),
        ("POL:RADJA_PERA_PAUH_1716", "Radja Pera & 14 Penghulu Pauh (1716)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PAUH", "PL-PADANG", "PL-KOTO_TANGAH"], 1716, 1716, "CD4 p.487 (1716)", "Kolektivitas 14 penghulu Pauh di bawah Radja Pera dalam akta negosiasi kontrak damai Pauh–Padang 1716."),
        ("POL:ULAKAN_KOTO_TANGAH_BERG_1738", "Bergvolkeren Ulakan & Koto Tangah (1738)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ULAKAN", "PL-KOTO_TANGAH", "PL-PARIAMAN"], 1738, 1738, "buku-padang-1718 p.92", "Komunitas pegunungan pedalaman di belakang Ulakan dan Koto Tangah yang berinteraksi dalam jaringan keamanan dan niaga pesisir 1738."),
        ("POL:ABDUL_JALIL_1740", "Abdul Jalil (Pemimpin Pemberontakan 1740)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAUH", "PL-KOTO_TANGAH", "PL-PARIAMAN", "PL-SUNGAI_TARAB"], 1740, 1741, "linimasa_events.csv (1740)", "Pemimpin gerilya anti-VOC lintas Pauh, Koto Tangah, hingga Pariaman dengan legitimasi rujukan ke Sungai Tarab pada perang 1740–1741."),
        ("POL:PANGLIMA_JELEL_1782", "Panglima Jelel (Padang–Pauh–Koto Tangah, 1782)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-PAUH", "PL-KOTO_TANGAH"], 1782, 1782, "kathirithamby-1965 p.318", "Panglima lokal yang memimpin mobilisasi bersenjata antara Pauh, Koto Tangah, dan Padang pada akhir abad ke-18."),
        ("POL:SIRIJ_PADUCCA_TIKU_1660", "Sirij Paducca Maradja (Panglima Bandhaer Tiku, 1660)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-TIKU", "PL-PARIAMAN", "PL-ACEH"], 1660, 1662, "CD2 (1660); linimasa_events.csv", "Panglima bandar Aceh di Tiku yang mengatur akses lada di Tiku dan Pariaman sebelum Traktat Painan 1663."),
        ("POL:ORANGKAYA_BESAER_TIKU_1676", "Orangkaya Besaer Tiku Sultan Becopia (1676)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-TIKU", "PL-PARIAMAN", "PL-BATIPUAH", "PL-SUNGAI_TARAB"], 1676, 1676, "GM IV (1676); linimasa_events.csv", "Elit Tiku yang terlibat dalam pergolakan poros Tiku–Pariaman terhadap faksi Batipuah dan Sungai Tarab pasca krisis 1674–1676."),
        ("POL:UTUSAN_TOBO_ULAKAN_1705", "Utusan Tobo, Bintongan Tinggi, Ulakan, & Tiku (1705)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-ULAKAN", "PL-TIKU", "PL-PARIAMAN"], 1705, 1705, "NA 8498_0295/0301 (HTR_UNCHECKED)", "Delegasi gabungan Ulakan dan Tiku dalam laporan HTR VOC tahun 1705 terkait otoritas pesisir tengah-utara."),
        ("POL:PARIAMAN_PENGHULU_1712", "Penghulu & Orangkaya Pariaman: Mag Radja Nanda & Radja Lilla Wangsa (1712)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PARIAMAN", "PL-PADANG"], 1712, 1712, "linimasa_events.csv (1712)", "Dewan penghulu dan orangkaya Pariaman dalam korespondensi perdagangan dan kontrak dengan Padang 1712."),
        ("POL:SULTAN_MOEDA_TIKU_1712", "Sultan Moeda, Radja Jouhan Phalouan, & Radja Bongson (Tiku–Ulakan, 1712)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-TIKU", "PL-ULAKAN", "PL-PARIAMAN"], 1712, 1712, "NA 8503_0259 (HTR_UNCHECKED)", "Tiga figur penguasa di poros Tiku–Ulakan–Pariaman yang namanya tercatat pada berkas VOC 1712 (HTR belum dicek citra)."),
        ("POL:RAJA_IBRAHIM_KINALI_PASAMAN", "Raja Ibrahim & Raja Kinali (Tiku–Pasaman)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-TIKU", "PL-PASAMAN"], 1666, 1767, "linimasa_events.csv (Pasaman–Tiku)", "Penguasa lokal di koridor Tiku–Kinali–Pasaman yang menandai fragmentasi kekuasaan pesisir utara."),
        ("POL:REGENTEN_AIR_BANGIS_1693", "Regenten Air Bangis & Indermaradja (1693)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-AIR_BANGIS", "PL-NIAS", "PL-ACEH", "PL-PADANG"], 1693, 1693, "CD4 p.24 (1693)", "Para pemimpin adat (regenten) Air Bangis bersama Indermaradja dalam jalur politik maritim antara Aceh, Nias, Air Bangis, dan Padang."),
        ("POL:SULTHAN_LAWI_APY_1767", "Iman Maharadja Sulthan Lawi Apy (Pasaman–Air Bangis, 1767)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-AIR_BANGIS"], 1767, 1767, "CD6 p.301 (1767)", "Pemegang gelar di perairan Pasaman–Air Bangis dalam akta perjanjian pesisir utara 1767."),
        ("POL:BAGINDA_MAHARADJA_NATAL_1760", "Baginda Maharadja Lello & Dato's-bazaer Radja-putti-katy (Natal, 1760)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NATAL", "PL-NIAS", "PL-PADANG"], 1760, 1760, "CD6 p.210, 223 (1760)", "Penguasa dan dato besar di Natal yang menegosiasikan perjanjian 1760 di tengah rivalitas dagang pantai barat utara."),
        ("POL:DESTAING_NATAL_1760", "D'Estaing & Panglima Laut Aceh (Natal, 1760)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NATAL", "PL-ACEH", "PL-SILEBAR"], 1760, 1760, "CD6 (1760); linimasa_events.csv", "Ekspedisi Prancis di bawah D'Estaing bersama Panglima Laut Aceh yang mengguncang pos Natal dan pesisir selatan."),
        ("POL:REGENTEN_SINGKIL_1672_1707", "Regenten & Penghulu Singkil (1672–1707)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-SINGKIL", "PL-BAROS", "PL-ACEH"], 1672, 1707, "CD2 p.476; CD3 p.263; CD4 p.276", "Kolektivitas penguasa dan penghulu Singkil dalam tiga kontrak pantai utara (1672, 1681, 1707) di antara Baros dan Aceh."),
        ("POL:MAGAT_ACHMETCHIA_BAROS", "Magat Achmetchia / Radja Sittia Moeda & Radja Baroes (Baros)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BAROS", "PL-SINGKIL", "PL-PADANG"], 1668, 1700, "CD2–CD4; linimasa_events.csv (Baros)", "Pemegang otoritas pesisir Baros dalam relasi kontrak dengan Aceh, Singkil, dan pusat dagang Padang (terpisah dari figur Indrapura/Padang)."),
        ("POL:LIMA_PULUH_KOTA_1688", "Hoofdnegeri Lima Puluh Kota & Poros Patapahan (1688–1764)", "PANGLIMA_REGEN", "KORPUS_CETAK", ["PL-LIMA_PULUH_KOTA", "PL-SIAK_KUANTAN", "PL-PADANG", "PL-MALAKA"], 1688, 1764, "GM V:227 (L10780); NA 8552_0360; NA 8589_0076", "Satu-satunya sebutan eksplisit Lima Puluh Kota di arsip pesisir barat (GM V:227); arus emas dan rantau adatnya mengarah ke timur lewat Kampar–Patapahan–Siak."),
    ]
    for k, lbl, dom, tier, pids, y1, y2, loc_s, note in pasisia_north_actors:
        doms = _domains_list(dom, pids)
        add_node({
            "key": k,
            "kind": "ACTOR",
            "label": lbl,
            "domain": dom,
            "domains": doms,
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "PASISIA_UTARA_CURATED",
            "source_locator": loc_s,
            "anti_conflation_note": note,
            "researcher_gloss": _attach_gloss(lbl, "ACTOR", glosses_v2),
        })
        for pl in pids:
            add_edge({
                "edge_id": f"PNORTH-{k}-{pl}",
                "source": k,
                "target": pl,
                "edge_kind": "POLITY_OR_COUNCIL_ATTESTATION",
                "label": f"Atestasi Pasisia Tengah–Utara ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")",
                "domain": dom,
                "domains": doms,
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "PASISIA_UTARA_CURATED",
                "source_locator": loc_s,
                "quote": note,
                "anti_conflation_note": note,
                "is_identity_merge": False,
            })

    curated_v22_place_actors = [
        ("POL:AMPING_PARAK_4_PANGULU_1705", "Radja Piaman Parak & 4 Pangulu Amping Parak (Raja Perkasa, Mandana Bumi, Sri Maharaja, Raja Bagagar, 1705)", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-AMPING_PARAK", "PL-PELANGAI", "PL-KAMBANG"], 1705, 1705, "NA 8498_0393 (Gelombang 4 IIIF)", "Struktur penghulu Amping Parak (piaman parak/pramanparak) bersama empat pangulu nagari dalam berkas 1705 yang diperiksa IIIF."),
        ("POL:RADJA_LAKITAN_PELANGAI_1686", "Radja Lakitan, Nang Sattij, & Kepala Pelangai (1686)", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-LAKITAN", "PL-PELANGAI", "PL-SALIDO"], 1686, 1686, "NA 8491_0266 (Gelombang 4 IIIF)", "Koalisi pemimpin lokal Lakitan dan Pelangai dalam ketegangan politik Pesisir Selatan terhadap Salido tahun 1686."),
        ("POL:THOMAS_DE_LIMA_BANTAL_1687", "Vaandrig Thomas de Lima — Komandan Pos Bantal & Kontrak Indrapura (1687–1688)", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-BANTAL", "PL-INDRAPURA", "PL-AIR_HAJI", "PL-KAMBANG"], 1687, 1688, "NA 7619_0557; 8492_0322; 8493_0103 (Gelombang 4 IIIF)", "Komandan pos VOC di Bantal (Bantam/Bantheim/Bantajan di perbatasan Indrapura–Mukomuko Sumatra, bukan Banten di Jawa) serta pelaksana kontrak Indrapura 15 Jan 1687 dan Air Haji 1688."),
        ("POL:SAMPORNO_CAIJO_PUNGGASAN_1687", "Samporno Caijo & 9 Penghulu Punggasan (1687–1710)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PUNGGASAN", "PL-AIR_HAJI", "PL-PELANGAI"], 1687, 1710, "NA 8492_0207; 8501_0185 (HTR_UNCHECKED)", "Figur lokal dan dewan sembilan penghulu Punggasan dalam korespondensi Air Haji dan Banda Sapuluah 1687–1710."),
        ("POL:RADJA_PULUT_SURANTIAH_1691", "Radja Poulut Poulut & Nieuwe Radja Surantiah / Pirantie (1691–1780)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PULUT_PULUT", "PL-SURANTIAH", "PL-BAYANG", "PL-TARUSAN"], 1691, 1780, "NA 8495_0260; 8436_0673 (HTR_UNCHECKED)", "Pemimpin nagari Pulut-Pulut dan pemegang gelar Surantiah (Sorantij/Pirantie) dalam jaringan politik pesisir antara Bayang dan Tarusan."),
        ("POL:RADJA_ALAM_TOBOH_ULAKAN_1736_1751", "Radja Macappa / Pamuncak Maharadja Lelo & Radja Alam Toboh (1736–1751)", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-TOBOH", "PL-ULAKAN", "PL-PARIAMAN"], 1736, 1751, "NA 8553_0453 (Gelombang 4 IIIF); 8532_0265", "Elite adat Toboh dan Ulakan dalam mobilisasi perlawanan 1736–1751 (dijaga terpisah dari pemegang gelar Radja Alam di Padang, Salido, dan Pagaruyung)."),
        ("POL:PENGHULU_LIMAU_MANIH_1726", "Dua Penghulu Limau Manih (Gampo & Dato Bongsoe) & Penghulu Tanjung Saba (1726)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-LIMAU_MANIH", "PL-PAUH", "PL-PADANG"], 1726, 1726, "NA 8516_0166; 8516_0232 (HTR_UNCHECKED)", "Penghulu Limau Manih (Gampo dan Dato Bongsoe) bersama penghulu Tanjung Saba dalam sengketa jalur pedalaman di belakang Pauh dan Padang 1726."),
        ("POL:RADJA_PERA_PISANG_PAUH_1726", "Radja Pera (Penghulu Pisang / Nieuw Pauw), Macharadja Lela, & Orangkaija Moelia (1726)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PISANG_PAUH", "PL-PAUH", "PL-PADANG"], 1726, 1726, "NA 8515_0289; 8515_0303 (HTR_UNCHECKED)", "Kelompok penghulu Pisang/Nieuw Pauw di koridor Pauh–Padang yang dilaporkan memblokade akses pedagang pedalaman pada Januari 1726."),
        ("POL:SOUTAN_MANGHOUSSIJ_SUNGAI_LIMAU_1721", "Soutan Manghoussij — Hoofdregent Sungai Limau / Tanah Merah (1721)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SUNGAI_LIMAU", "PL-TIKU", "PL-PARIAMAN"], 1721, 1721, "NA 8510_0058 (HTR_UNCHECKED)", "Hoofdregent di Sungai Limau / Tanah Merah (wilayah pesisir Padang Pariaman antara Tiku dan Pariaman; terpisah dari Sungai Limun di hulu Jambi)."),
        ("POL:SOUTHAN_LARANG_SUNGAI_PINANG_1750", "Southan Larang — Kroon-Prins Tarusan & Kepala Sungai Pinang (1745–1750)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SUNGAI_PINANG", "PL-TARUSAN"], 1745, 1750, "NA 8552_0528 (HTR_UNCHECKED)", "Pewaris takhta Tarusan yang berkedudukan di Sungai Pinang (Songij pijnang) menurut laporan VOC 1745–1750."),
        ("POL:RADJA_MANTOGA_KOLANG_1691_1733", "Radja Mantoga — Kepala Kolang / Corlang & Poros Sorkam–Baros (1691–1733)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-KOLANG", "PL-BAROS", "PL-SINGKIL"], 1691, 1733, "NA 8495_0131; 8528_0026 (HTR_UNCHECKED)", "Pemimpin Kolang (Corlang) di pantai utara Tapanuli Tengah yang menjalin niaga kamper dan kemenyan pada poros Sorkam–Baros–Singkil."),
        ("POL:NATAL_MATRILINEAL_1693_1751", "Radia Indra Southan (1693), Cabang Siberia–Sirinatta, & Baginda Maharadja Lello (Ranji Natal 1751)", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-NATAL", "PL-AIR_BANGIS", "PL-BANDA_SAPULUAH", "PL-PADANG"], 1693, 1751, "NA 8553_0445–0446 (27 Des 1751, Gelombang 4 IIIF)", "Diagram silsilah matrilineal Natal (1693–1751) dari Radia Indra Southan (kontrak 1 Feb 1693) melalui putri Siberia & Sirinatta sampai tuntutan hak hoofdregent Baginda Maharadja Lello pada 27 Des 1751 atas dasar garis perempuan."),
        ("POL:SAPULUAH_BANDAR_PATIH_BUBUR_1751", "Perantau Sapuluboa Bandhara (Minangkabau), Ibu Patih Bubur (Air Bangis), Dato Bazaar Hasja Barad, & Dato Sirinarg Pandjang", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-BANDA_SAPULUAH", "PL-AIR_BANGIS", "PL-NATAL", "PL-PAGARUYUNG"], 1700, 1751, "NA 8553_0446 (Gelombang 4 IIIF)", "Menghubungkan perantau asal Sapuluah Buah Bandar (uijt de Sapuluboa bandhara uijt 't rijk van minangcabo) yang beristri perempuan Patih Bubur di wilayah Air Bangis hingga kedua putranya menikah dengan Titanti & Sinakat di Natal."),
    ]
    for k, lbl, dom, tier, pids, y1, y2, loc_s, note in curated_v22_place_actors:
        doms = _domains_list(dom, pids)
        add_node({
            "key": k,
            "kind": "ACTOR",
            "label": lbl,
            "domain": dom,
            "domains": doms,
            "epistemic_tier": tier,
            "identity_status": "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "WAVE4_AND_TOPONYM_CURATED",
            "source_locator": loc_s,
            "anti_conflation_note": note,
            "researcher_gloss": _attach_gloss(lbl, "ACTOR", glosses_v2),
        })
        for pl in pids:
            add_edge({
                "edge_id": f"CUR22-{k}-{pl}",
                "source": k,
                "target": pl,
                "edge_kind": "POLITY_OR_COUNCIL_ATTESTATION",
                "label": f"Atestasi Kurasi v2.2 ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")",
                "domain": dom,
                "domains": doms,
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "WAVE4_AND_TOPONYM_CURATED",
                "source_locator": loc_s,
                "quote": note,
                "anti_conflation_note": note,
                "is_identity_merge": False,
            })

    # 4c. Pengayaan wilayah tipis (<= 2 aktor atau 0 bukti) dengan simpul aktor & EVENT_EVIDENCE terkurasi
    sparse_enrichment = [
        ("EVD:RANJI_MATRILINEAL_NATAL_1751", "Diagram Silsilah Matrilineal Natal–Air Bangis–Sapuluah Buah Bandar (NA 8553_0445–0446, 27 Des 1751)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_DIVERIFIKASI_PENELITI", ["PL-NATAL", "PL-AIR_BANGIS", "PL-BANDA_SAPULUAH", "PL-PADANG"], 1693, 1751, "NA 8553_0445–0446 (27 Des 1751, Gelombang 4 IIIF)", "Dokumen geslagt register asli yang menuntut hak suksesi hoofdregent Natal 'uyt hoofde van de vrouwelijke Linie naar de absoluten over al in usance zynde practijk bij den inlander' (kebiasaan adat garis perempuan yang berlaku umum) serta menghubungkan Natal, Patih Bubur (Air Bangis), dan Sapuluboa Bandhara (Minangkabau)."),
        ("POL:AIR_HAJI_SOEKOE_1710", "Radja Aijerhadja, Suku Yang Ampek, & Penghulu Tiga Ibu (1710–1713)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-BANDA_SAPULUAH", "PL-PADANG"], 1710, 1713, "NA 8501_0185; 8504_0126", "Korespondensi Melayu dari Air Haji bersama Panghulu Tiga Ibu, Suku Yang Ampek (soekoe Jangampat), 9 Penghulu Punggasan, dan 5 Penghulu Sungai Tunu."),
        ("POL:RADJA_PALANGIT_SIKUMBANG_1711", "Jang Dipertuan Radja Palangit & Suku Sikumbang Nan Ampek (1711)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-BANDA_SAPULUAH", "PL-PULAU_CINGKUK"], 1711, 1711, "NA 8502_0306", "Surat 10 Okt 1711 kepada Opperhooft Nicolaas de Groot di Pulau Cingkuk yang menyinggung stammen Sicoembang Jangampat (Sikumbang Nan Ampek)."),
        ("POL:SUKU_MAGEK_BAROS_1713", "Suku Magek (Magat Soekoe) & Radja Manoewarsah di Baros (1713)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-BAROS", "PL-SINGKIL"], 1713, 1713, "NA 8504_0223", "Laporan 24 Apr 1713 bahwa Suku Magek (magat soekoe) menetap di Baros melalui peranan Radja Manoewarsah di tengah kontrak pasokan papan Sontamas."),
        ("POL:PADUCCA_MAGAT_1682", "Paducca Magat (Panglima Perang Padang–Pariaman, 1682–1684)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-PARIAMAN", "PL-LUBUK_ALUNG"], 1682, 1684, "NA 8488_0037, 0053, 0408; 8489_0512", "Panglima militer Padang yang memimpin 200–500 prajurit bersama Radja Boedjang dan menjadi saksi perjanjian di Pariaman/Tiku."),
        ("EVD:PADANG_GANTING_1702", "Bukti Arsip Doktrin Een Gelijck Gesag Padang Ganting (NA 8368, 1702)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH"], 1702, 1702, "NA 8368_0420-0450", "Surat & pemeriksaan 25 Sep 1702 mengenai keabsahan surat dan kesetaraan kuasa (een gelijck gesag) antara raja darat dan Panglima pesisir."),
        ("EVD:BATIPUAH_SUNGAI_TARAB_1676", "Bukti GM IV Mobilisasi Batipuah & Sungai Tarab ke Ulakan–Pariaman (1676)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-ULAKAN", "PL-PARIAMAN"], 1676, 1676, "GM IV L3224–3255 (23 Nov 1676)", "Catatan Generale Missiven tentang kebuntuan empat rijxraden dan pengiriman pasukan oleh Bandhara Panjangh (Batipuah) serta Bandara Pouty (Sungai Tarab)."),
        ("EVD:AGAM_GOLDMINE_BOVEN_TIKU_1697", "Tambang Emas Agam di Hulu Tiku & Rasio Bagi Hasil Adat 15/16 vs 1/16 (1682–1697)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-TIKU", "PL-SUNGAI_PAGU"], 1682, 1697, "GM V hlm. 844 (30 Nov 1697, L38530–38532); pendamping HTR NA 7533_0219 & NA 8488_0057", "Laporan tambang emas Agam di atas Tiku (boven Ticou) dengan pembagian hasil 15/16 pekerja dan 1/16 pemilik tambang."),
        ("EVD:LOEBOE_AGAMME_TOEDJOE_KOTTA_1722_1725", "Konflik Jalur Pesisir & Perbudakan: Pakandangan–Toedjoe Kottas vs Agam / Loeboe Agamme (1722–1725)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-PARIAMAN", "PL-PADANG"], 1722, 1725, "GM VII hlm. 599 (L27034–27038); GLOBALISE GM VIII hlm. 48 (L2130–2141); Dataverse IISH jpjj0m (1780)", "Sengketa akses dagang dan penjualan budak antara Toedjoe Kottas/Pakandangan dan Loeboe Agamme, sejalan dengan catatan budak asal Agam pada Acten van Transport 1780."),
        ("EVD:SIAK_KUANTAN_MALAKA_1685", "Bukti Rantau Timur: Ekspedisi Kuantan & Sanggahan Malaka (NA 8064, 1685)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1663, 1685, "NA 7612_0404; 8589_0076; 8064_0178", "Laporan Pantai Timur/Malaka tentang jangkauan ekspedisi Thomas Dias hingga Kuantan dan pengakuan atas nama Pagaruyung di Rantau Timur."),
        ("EVD:SINGKIL_CHINCOL_1712", "Bukti HTR Mobilisasi 400 Onderdanen Singkil/Chincol (NA 8503_0143, 1712)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SINGKIL", "PL-BAROS"], 1712, 1712, "NA 8503_0143", "Laporan VOC 1712 mengenai pergerakan penghulu bersama sekitar 400 onderdanen dari Singkil/Chincol ke pedalaman."),
        ("EVD:XIII_KOTO_SOLOK_1668", "Bukti Kontrak & Jalur Pedalaman XIII Koto / Kubuang Tigo Baleh", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-XIII_KOTO", "PL-PADANG", "PL-PAUH"], 1668, 1760, "CD2–CD6; linimasa_events.csv", "Simpul penghubung pedalaman Kubuang Tigo Baleh/XIII Koto dalam alur niaga emas dan konflik dengan pesisir Padang–Pauh."),
        ("EVD:LUBUK_ALUNG_1680", "Bukti Poros Lubuk Alung antara Padang, Pauh, & Pariaman", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-LUBUK_ALUNG", "PL-PARIAMAN", "PL-PAUH"], 1680, 1741, "CD3–CD5; NA 8488", "Koridor penghubung pesisir Padang–Pauh menuju Ulakan–Pariaman dalam pergerakan pasukan dan kontrak damai."),
        ("EVD:STADHOUDER_PITS_1667", "Fiksi Hukum Stadhouder VOC di Era Jacob Pits (Feb & 25 Jul 1667)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SALIDO", "PL-PADANG", "PL-PULAU_CINGKUK", "PL-PAGARUYUNG"], 1667, 1667, "GM III L34021–34022; CD II CCCXVI L16840–16913", "Kontrak 1663 Groenewegen belum memuat gelar Stadhouder maupun klaim Baros–Silebar; formula wali atas nama Coning der Westerstranden baru dirakit pada 1667 di bawah Jacob Pits (Bintara radja / Panglima Tsjaja Radja)."),
        ("EVD:BOOMERANG_TSJAIA_RADJA_1686", "Banting-Balik Gelar Panglijma Tsjaia Radja & Payung Banten di Silebar (12 Apr 1686)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATANG_KAPAS", "PL-BANDA_SAPULUAH", "PL-LIMO_KAUM", "PL-SILEBAR"], 1686, 1686, "NA 8491_0323 L11–32 (HTR_UNCHECKED); BL IOR G/35/198 L3 & L10", "Surat 12 Apr 1686 memindahkan gelar Commandeur off eijgente Panglijma tsjaia Radja (van sillebaer af tot bares toe) kepada komandan Inggris di Batang Kapas, sementara di Silebar (BL IOR L10) VOC memakai surat Raja Banten."),
        ("EVD:NIAS_STADHOUDER_FICTION_1693", "Ekstensi Fiksi Stadhouder ke Pulau Nias (7 Traktat Joannes Sas, 1693)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NIAS", "PL-PADANG"], 1693, 1693, "CD IV DIL–DLVI L2024–2031", "Akta kontrak Nias 1693 menundukkan kepala-kepala Nias kepada stadhouder van den Minangcabousen conink meski mengakui eksplisit 'schoon nog noyt vassalen off subjecten van coningen ... sijn geweest'."),
        ("EVD:ACEH_ISKANDAR_SULTANAH_1636_1641", "Wafat Iskandar Muda (1636), Iskandar Thani (1641), & Era Sultanah–Orang Kaya Aceh", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG"], 1636, 1641, "Djajadiningrat (1911) L4928, L5486–5506; Lombard L5331–5360, L6800–6828", "Wafatnya Iskandar Muda (27 Des 1636) dan Iskandar Thani (Feb 1641) diikuti naiknya Sultanah Taj al-Alam Safiyat al-Din serta menguatnya oligarki orang kaya dan panglima pelabuhan Pantai Barat."),
        ("EVD:ACEH_TRAKTAT_1659_LEDAKAN_1660", "Perang Perak–Blokade (1651–1657) & Traktat VOC–Sultanah Aceh 1659 (Beban 49.518 Real)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-SALIDO", "PL-PARIAMAN", "PL-TIKU", "PL-PADANG"], 1651, 1661, "CD II L7353–7485 (20 Jun / 5 Okt 1659); De Leeuw (1926) L476–635", "Traktat 1659 membebankan ganti rugi 49.518 3/4 Real kepada panglima Pantai Barat dan membuka loji tetap Padang (1660), memicu lonjakan aktivitas 1660-an hingga Traktat Painan 1663."),
        ("EVD:BENCANA_SALIDO_1681", "Gempa 7 Menit & Banjir Bandang Jebol Bendung Muaro Tambang Salido (15–16 Des 1681)", "EVENT_EVIDENCE", "ENCLOSURE_SALIDO", "HTR_UNCHECKED", ["PL-TAMBANG_SALIDO", "PL-SALIDO"], 1681, 1681, "NA 7964_0028 (HTR_UNCHECKED); bencana-alam-ekstraktif L27–76", "Gempa ±7–8 menit (15 Des 1681) disusul banjir bandang (16 Des 1681) menjebol bendung di atas Muaro Tambang dan melumpuhkan gerobak pasokan bijih."),
        ("EVD:KEPALA_KERBAU_SALIDO_1705", "Denda 1 Kepala Kerbau & 1 Budak → Penghancuran Negeri Salido (30 Mar 1705)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SALIDO", "PL-SUNGAI_PAGU", "PL-XIII_KOTO", "PL-BATANG_KAPAS"], 1705, 1705, "NA 8498_0357 L8–26 (HTR_UNCHECKED)", "Panglima Zilida mendenda kerabat Radja Carbo soal 1 kepala kerbau dan Nachoda Maharadja soal 1 budak; rakyat Sungai Pagu dan XIII Koto membalas dengan menghancurkan negeri Salido."),
        # 4d. Rantai Geopolitik Aceh (1607–1663): Efek Berantai Wafat Iskandar Muda & Iskandar Thani → Oligarki Orang Kaya → Traktat 1659 → Ledakan 1660–1663
        ("ACEH:ISKANDAR_MUDA_1607_1636", "Sultan Iskandar Muda (Aceh, 1607–27 Des 1636)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-BAROS", "PL-PASAMAN", "PL-TIKU", "PL-PARIAMAN", "PL-SALIDO", "PL-INDRAPURA", "PL-SILEBAR"], 1607, 1636, "DJAJADININGRAT.md L4928; KerajaanAcehZamanSultanIskandarMuda.md L4975–6828, L12444", "Penguasa sentralistik Aceh yang menaklukkan dan mengikat monopoli lada bandar-bandar Pantai Barat Sumatra hingga wafat pada 27 Des 1636."),
        ("ACEH:ISKANDAR_THANI_1636_1641", "Sultan Iskandar Thani (1636–15/18 Feb 1641)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-INDRAPURA", "PL-SALIDO"], 1636, 1641, "DJAJADININGRAT.md L4948, L5486–5496, L5644; HetPainanschContract.md L175–195; Lombard L12105–12107", "Menantu dan penerus Iskandar Muda; menolak membantu VOC merebut Malaka sebelum berpisah dengan Johor, lalu wafat pada Feb 1641 dan memicu krisis suksesi berdarah."),
        ("ACEH:SULTANAH_SAFIATUDDIN_1641_1675", "Sultanah Taj al-Alam Safiatuddin Syah (Ratu Aceh, 1641–1675)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG", "PL-SALIDO", "PL-INDRAPURA"], 1641, 1675, "DJAJADININGRAT.md L5496–5506, L5610–5628; CD2.md L7399–7485; HetPainanschContract.md L194–255, L594–635", "Putri Iskandar Muda dan janda Iskandar Thani; memerintah di tengah naiknya pengaruh orang kaya, menyetujui perdamaian 1659, serta tetap memungut pajak pelabuhan (Lombard L12108–12110)."),
        ("ACEH:ORANG_KAYA_COUNCIL_1641_1663", "Dewan Orang Kaya & Hulubalang Aceh (1641–1663)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG", "PL-SALIDO"], 1641, 1663, "DJAJADININGRAT.md L5504–5607; Lombard L3993–4149, L5331–5360; HetPainanschContract.md L197–220", "Oligarki bangsawan kota dan panglima pelabuhan yang memulihkan pengaruhnya pasca-1641 (karunia taraf), menghalangi pernikahan Sultanah dengan Sultan Johor, dan mengendalikan akses niaga pesisir."),
        ("ACEH:ENVOYS_SOURY_VLAMING_1643_1645", "Utusan VOC Pieter Soury (1643) & Arnold de Vlaming van Outshoorn (1645)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG", "PL-SALIDO", "PL-INDRAPURA", "PL-MANJUTO", "PL-SILEBAR"], 1643, 1645, "HetPainanschContract.md L234–255", "Misi diplomatik VOC ke istana Sultanah Safiatuddin terkait pembelian lada Inggris di Tiku serta sengketa klaim monopoli timah Perak dan Pantai Barat."),
        ("ACEH:VOORST_RADJA_LEJLA_1656_1657", "Anthony van Voorst (Blokade 1657) & Radja Lejla (Batang Kapas–Salido–Bayang, 1657)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-BATANG_KAPAS", "PL-SALIDO", "PL-BAYANG", "PL-TIKU", "PL-PARIAMAN", "PL-INDRAPURA"], 1656, 1657, "CD2.md L7369–7374; HetPainanschContract.md L476–593", "Menyusul penyitaan f 120.000 aset VOC oleh panglima Aceh (1656), blokade Van Voorst (1657) memutus perdagangan hingga Radja Lejla pertama kali meminta perlindungan VOC lepas dari Aceh."),
        ("ACEH:ENVOYS_1659_BORT_KEYSER", "Siry Bidie Indra, Siry Nara Wangsa, Balthasar Bort & Jacob Keyser (Traktat Aceh 1659)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-BATAVIA", "PL-PADANG", "PL-SALIDO", "PL-PARIAMAN", "PL-TIKU", "PL-INDRAPURA"], 1659, 1661, "CD2.md L7374–7485; HetPainanschContract.md L594–635", "Negosiator Aceh–VOC dalam Traktat 20 Jun / 5 Okt 1659 yang membebankan ganti rugi 49.518 3/4 Real langsung kepada panglima dan penduduk Pantai Barat."),
        ("ACEH:GROENEWEGEN_COUTER_KETTING_1660_1663", "Jan van Groenewegen, Jacob Couter, & Pieter Ketting (1660–1663)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-PADANG", "PL-SALIDO", "PL-PAINAN", "PL-INDRAPURA", "PL-TIKU", "PL-PARIAMAN"], 1660, 1663, "HetPainanschContract.md L598–671, L1123–1180; CD2 hlm. 251", "Pejabat VOC yang membuka loji Padang (1660) dan menagih utang Tiku f 28.000, Pariaman f 34.000, dan Salido f 29.000 pasca-Traktat 1659 hingga merakit koalisi Traktat Painan 1663."),
        # 4e. Rantai Pembanding Rantau Timur (1677–1785): Raja Kecik (1718) & Koridor Pagaruyung–Rembau–Malaka
        ("PGY:RADJA_IBRAHIM_REMBAU_1677", "Radja Ibrahim (Mobilisasi Naning & Rembau, 1677–1680)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-PAGARUYUNG"], 1677, 1680, "CD3.md L9076–9119", "Melayu Sumatra yang menggerakkan perlawanan politis-religius di Naning dan Rembau terhadap Malaka sebelum dibunuh pengikutnya sendiri dan berujung kontrak 1680."),
        ("PGY:THOMAS_DIAS_BLANCO_1684", "Thomas Dias & 2 Utusan Pagaruyung (2 Gesegelde Blanco's untuk Rembau, 1684)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-SIAK_KUANTAN", "PL-PAGARUYUNG"], 1684, 1686, "GeneraleMissiven_4.md L33960–33986", "Ekspedisi Thomas Dias dari Malaka ke pedalaman kembali 2 Nov 1684 membawa 2 surat kosong berstempel Pagaruyung, salah satunya untuk memerintah orang Rembau."),
        ("PGY:PUTRI_DJAMILAN_JAMBI_1708_1714", "Poetri Djamelang (Opperste Coningin der Manacabers) & Jejaring Jambi–Mangunjaya (1708–1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-JAMBI"], 1708, 1714, "NA 8372_0169–0170 (19 Nov 1708); NA 8444_0317–0318 (20–28 Mar 1711); NA 8445_0189 (10 Jan 1714); GM VI hlm. 766; GM VII hlm. 96–97", "Penguasa perempuan Pagaruyung yang utusannya (Braijan/Nadoor 1708) memantau perundingan Kiai Gede–Pringabaya, dirujuk Radja Ibrahim bersama lempeng perak 1698 (1711), serta mengirim surat kepada Sultan Kiai Gede terkait pembebasan Radja Ibrahim (1714)."),
        ("PGY:PUTRI_JAMILAN_BEVELBRIEF_1714", "Jang Dipertuan Poetri Jamilan & Radja Gagar Alam: Bevelbrief Cap Hitam Padang–Lima Kaum & Aduan Barrong (1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-PADANG"], 1714, 1714, "NA 8377_0129, 0156–0158, 0165, 0171 (19 Jul & 30 Nov 1714)", "Korespondensi resmi Gezaghebber Coenraad Fredrik Hofman dengan Radja Gagar Alam & Poetri Jamilan via Radja Mangsor (mengungkap penghasutan Dato du Pillan di Salayo atas utusan Lima Kaum serta hadiah air mawar & 2 kati kasumba), bevelbrief cap hitam pengukuhan Panglima Radja–Bandhara Padang, dan surat pembukaan Arab via Siri Maradja & Moulano Bazaar mengenai pembunuhan rakyat Pagaruyung oleh seorang Bugis di dekat barrong Radja Parampouan."),
        ("PGY:PUTRI_DJAMILAN_SUKSESI_1717", "Wafat Putri Jamilan Tua & Suksesi Gelar ke Putrinya (10 Nov 1717)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-PADANG"], 1717, 1717, "NA 8506_0127 (10 Nov 1717)", "Laporan resmi VOC Padang bahwa Putri Jamilan yang tua (de oude pontri djamelangh, ibu mertua Jang Dipertuan Gagar Alam) telah wafat dan putrinya langsung mewarisi gelar kehormatan tersebut (en haer dogter den voorsz: eertitul hebben aengenomen)—menunjukkan Putri Jamilan sebagai gelar jabatan matrilineal turun-temurun."),
        ("PGY:PUTRI_DJAMILAN_1717", "Putri Djamilan (Jang Dipertoewan Baginda Poetrie Djamilan) & Utusan Hadji Abdul Rachman–Nachoda Boeijong (1717)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-MALAKA", "PL-SIAK_KUANTAN"], 1711, 1717, "GeneraleMissiven_6.md L34360–34362; GeneraleMissiven_7.md L13565–13583; NA 8603_0088–0089 (15–20 Ags 1717)", "Penguasa perempuan Pagaruyung yang dalam surat Malaka 1717 (NA 8603_0088–0089) bergelar 'jang diper toewan baginda poetrie djamilan', menegaskan 'Djohor en Pagger Rojong, bij voorbeelt maer als een landschap is', mengirim seekor kuda hitam & 4 rotan melalui Hadji Abdul Rachman dan Nachoda Boeijong, serta memprotes serangan Bugis kepada Gubernur Willem Moerman."),
        ("PGY:RADJA_KETJIL_SIAK_1718", "Radja Ketjil / Sultan Abduldjalim Alam (Siak–Johor–Malaka, 1717–1746)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1717, 1746, "GeneraleMissiven_7.md L16241–16266, L21199; CD5.md L18023–18033", "Penakluk Johor (1718) yang berangkat dari Bengkalis lalu memerintah Siak; dipisahkan tegas dari 4 pemegang gelar Radja Kitchil Pantai Barat (1666–1693)."),
        ("PGY:RADJA_ALAM_MAHOMET_SIAK_1756", "Radja Alam & Radja Mahomet (Faksi Siak–Patapahan–Malaka, 1756–1761)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1756, 1761, "GM_13.txt L2289–2318, L12501–12507; GM_14.txt L3951–3968, L21692–21696", "Penerus konflik dinasti Siak yang memicu blokade Bukit Batu, ekspedisi Mapoura, dan gesekan dengan Pagaruyung atas Patapahan."),
        ("PGY:RADJA_HADIL_REMBAU_1758", "Radja Hadil van Rombouw, Dain Cambodia, & Ampat Soekoh's (Rembau–Sri Menanti, 1758–1779)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-PAGARUYUNG"], 1758, 1779, "GM_13.txt L12461–12487; CD6.md L8075–8140, L8810–8815, L17761–17780", "Penguasa sembilan negori Rembau dalam kontrak VOC Malaka (1758, 1759, 1764) bersama Dain Cambodia dan Ampat Soekoh's yang mencakup timah Sirimenanting."),
        ("PGY:SULTHAN_ACHMAT_REMBAU_1785", "Sulthan Achmat Ibeni Radja Baijang & Penghulu Abdul Ingsaf + Ampat Soekoes (Rembau, 1779–1785)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-PAGARUYUNG"], 1779, 1785, "CD6.md L17761–17813, L23397–23448; westenenk_nagari.md L1608–1609", "Setelah wafat Radja Hadil, Penghulu & Ampat Soekoes sempat menolak raja baru (11 Agt 1779) sebelum memilih Sulthan Achmat Ibeni Radja Baijang (19 Feb 1785); 0 kemunculan nama Melewar di korpus VOC."),
        ("EVD:RANTAU_TIMUR_KETJIL_REMBAU_1677_1785", "Bukti Rantau Timur: Blanco Rembau (1684), Putri Djamilan–Radja Ketjil (1717–1718), & Rembau (1779–1785)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-SIAK_KUANTAN", "PL-PAGARUYUNG"], 1677, 1785, "GM IV L33960; GM VII L13565, L16241; CD3 L9076; CD5 L18023; CD6 L17761, L23397", "Rantai pembanding Rantau Timur terhadap tesis Pasisia Barat dan catatan silensi nama Melewar dalam kontrak primer Malaka–Rembau."),
        # 4e-bis. Koridor Jambi – Hulu Batang Hari – Siguntur Dharmasraya – Kuantan/Indragiri (1684–1764)
        ("PGY:INDRAGIRI_KUANTAN_CORRIDOR_1684_1709", "Sulthan Siri Pada Moeda (Goenong Hijouw), Sulthan Kuantan, & Jang di Pertuan Indragiri (1684–1709)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-INDERAGIRI", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1684, 1709, "NA 8590_0180; NA 8064_0176 (25 Sep 1685, scan IIIF); NA 8591_0037, 0093; NA 8685_0012; NA 8598_0238", "Poros Sungai Indragiri–Kuantan (laporan ondercoopman Casper Temmek 25 Sep 1685: 1 etmaal Rheijsens ke dataran Minangkabau), surat kembar Gubernur Malaka ke Dato Bendahara Patapahan & Raja Indragiri (1704), serta utusan Minangkabau Sietia Palawan dan Nachoda Manahan (1709)."),
        ("PGY:TRIAD_BATANG_HARI_1708_1732", "Triad Hulu Batang Hari: Baginda Ratoe (Siguntur Dharmasraya), Zulthan Machometh (Batoedjingi), & Radja Itam (Sitiung, 1708–1732)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-JAMBI", "PL-SIGUNTUR_DHARMASRAYA", "PL-SITIUNG", "PL-PAGARUYUNG"], 1708, 1732, "GM VIII hlm. 47 (27 Mar 1726); NA 8372_0091 (5 Apr 1708), 0169; NA 8450_0087 (23 Mar/28 Jun 1723); NA 8485_0186, 0191 (9 Jun 1729); NA 8459_0179 (2 Mar 1733)", "Tiga onderconingen / bovenlandse regenten Minangkabau di hulu Batang Hari (Siguntur Dharmasraya–Batoedjingi–Sitiung) di bawah mandat Pagaruyung; diperkuat saksi paralel cetak GM VIII hlm. 47 serta audit visual scan IIIF NA (koreksi HTR 'niet'→'met' pada cap bersama 1723 dan 'radja Stam'→'radja Itam' pada 1729)."),
        ("PGY:RADJA_JBRAHIM_JUJUHAN_1711", "Radja Jbrahim (Utusan Radja Dibalik Goenong Hidjoe) & Poros Muara Jujuhan–Tabir–Tambesi (14 Jul 1711)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-KERINCI", "PL-PAGARUYUNG"], 1711, 1711, "NA 8444_0303, 0360–0361 (14 Jul 1711 fol. 94, scan IIIF)", "Surat utusan Minangkabau Radja Jbrahim kepada Residen VOC Jambi Abraham Patras (tarikh asli tinta NA 14 Jul 1711, koreksi HTR 10 Jul) serta pergerakan hulu hingga Muara Jujuhan, Tujuh Koto, Sungai Tabir, dan orang Kerinci."),
        ("PGY:POETRI_RENNO_BOULAKAN_1727", "Poetri Renno Boulakan (Coninginne der Maning Cabors) & Mediasi Pangeran Jambi (1727)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-JAMBI"], 1727, 1727, "NA 8452_0013–0018, 0145", "Ratu Minangkabau yang tercatat di OBP Jambi 1727 menugaskan Jang Dipertuan dan Radja Poeti memediasi pangeran Jambi yang mengungsi ke pedalaman Minangkabau."),
        ("PGY:BAGINDO_SIRI_ZULTHAN_POETIJ_1728_1730", "Bagindo Siri Zulthan (Radja Batsipat) & Dato Poetij (Niaga Lada Tambesi–Jambi, 1728–1730)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI"], 1728, 1730, "NA 8484_0071; NA 8455_0013; NA 8485_0165, 0191; NA 8456_0111", "Pangeran pedalaman Bagindo Siri Zulthan bernegosiasi 20 pikul lada di Loji Jambi, sementara penahanan Dato Poetij (9 Jun 1729) memicu surat ke Triad Batang Hari (radja Itam, zulthan machomat, Baginda Rathoe)."),
        ("PGY:JDP_SOMPOE_BOEO_JAMBI_1739_1742", "Jan Dipertuan Begindo Duljawal (Sompoe), Dato Melokang, & Kesaksian 3 Vorstendommen (Pagaruyung–Sompoe–Boeo, 1739–1742)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-BUO_SUMPUR_KUDUS", "PL-JAMBI"], 1739, 1742, "NA 8466_0141, 0176–0178 (21 Jan–2 Feb 1740, scan IIIF); NA 8468_0037, 0041; NA 7753_0104", "Dossier 4 tahun kehadiran pangeran kedua Rajo Tigo Selo (Sompoe/Sumpur Kudus) di Jambi–Limun–Rawas, barter 31 thail emas, serta kesaksian 2 Feb 1740 (fol. 152) atas tiga kerajaan Pagaruyung–Sompoe–Boeo berjarak 2 hari perjalanan satu sama lain (44 tahun sebelum Marsden)."),
        ("PGY:BAGINDA_RADJA_ZULTHAN_JAMBI_1761_1764", "Beginda Radja Zullthan (Putra Jam-Pat Tunan Zatti), Nachoda Soedin, & Arus Emas Limun (1743–1764)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-LIMUN_TAMBESI", "PL-PAGARUYUNG"], 1743, 1764, "NA 8409_0053; NA 8480_0022 (8 Des 1761, scan IIIF), 0049, 0059; NA 8481_0022, 0076", "Pangeran Gunung Hijau di Tungkal–Jambi disertai catatan etnografis berpenekanan Latin NB (Nota Bene) pada 8 Des 1761 bahwa juru tulis VOC Jambi menyebut semua orang pedalaman koridor ini Manicabers ('niet aan t Land maar aan t volk'), di tengah arus 150 thail emas (1743) dan Limoens stof Goud (1764); BUKAN atestasi Kerajaan Jambu Lipo."),
        ("EVD:BATANG_HARI_OPTICS_SILENCE_1708_1764", "Bukti Asimetri Optik Arsip Pantai Timur: Padatnya Jejaring Batang Hari vs 0 Hit Jambu Lipo (1.055.539 Hlm VOC)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-INDERAGIRI", "PL-PAGARUYUNG"], 1708, 1764, "NA 8372; 8444; 8450; 8466; 8480; 8485; 8505; scan 2.012 ZIP", "Sapuan penuh 2.012 ZIP VOC menemukan Sumpur Kudus–Buo (1740), Padang Sibusuk–Sumanik (1712/1716), Muara Jujuhan (1711), dan Siguntur Dharmasraya–Sitiung (1708–1732), namun 0 hit Jambu Lipo/Lubuk Tarok — mendukung analisis tambo sebagai gejala. Pagar anti-konflasi: sebutan 'Manicabers' pada OBP Jambi (NA 8480_0022) TIDAK boleh dimasukkan sebagai bagian dari atau disamakan dengan Kerajaan Jambu Lipo; 0 hit Jambu Lipo tetap terbuka terhadap beberapa hipotesis (non-interaksi fiskal VOC, pelembagaan/penamaan pasca-1780, atau ketertutupan di luar lensa pesisir)."),
        ("EVD:GM8_GM12_PRINT_CORROBORATION_1726_1751", "Saksi Paralel Cetak Jambi–Tanah Datar: Baginda Ratoe & Radja Itam (GM VIII 1726), Emas Limun–Tebo–Jujuhan, & 4 Hoofden Tanadatar (GM XII 1751)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-JAMBI", "PL-PAGARUYUNG"], 1631, 1751, "DR1631–1634 L15027; GM VIII hlm. 37 & 47 (27 Mar 1726); GM XII hlm. 107–108 (1751); Marsden L2407, L7376", "Penguatan korpus cetak independen atas Triad Batang Hari (Baginda Ratoe & Radja Itam), surat palsu Poetri Smelan untuk pendulang emas, sungai emas Tabessie–Tabier–Tebo–Toujouan–Limon, dan surat Sultan Palembang kepada 4 kepala Tanah Datar (1751)."),
        # 4e-ter. Pengayaan Opsi A + Opsi B (Gallop 2015, Drakard 1999, & GLOBALISE v2 1645–1789)
        ("PGY:SITIJONGH_PAGGER_OEDJONGH_1645", "Pemberontakan Dorp Sitijongh (Sitiung) & Pencegatan Surat Jambi ke Radja Pagaruyung (1645)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-INDERAGIRI", "PL-PAGARUYUNG"], 1645, 1645, "GLOBALISE v2 inv. 1155 (1645, L3253–3267, doi:10.34894/50ZYWS)", "Temuan pra-1681 paling awal atas Sitiung ('dorp sitijongh' di hulu Kuamang, 63 tahun sebelum Triad 1708) yang mencegat surat Pangeran Jambi kepada 'radia pagger Oedjongh ofte manicabousen Coninck' sehingga arus lada beralih ke Indragiri."),
        ("PGY:SOUTAN_ABDUL_JALIL_SURUASO_1716_1717", "Soutan Abdul Jalil (Radja Soeroeasa / Onder Broeder, 1716–1717) & Syarat Rijx-segel (1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SURUASO", "PL-PADANG", "PL-PAGARUYUNG"], 1714, 1717, "NA 8377_0128 (1714); NA 8505_0164, 0166; NA 8506_0019, 0157 (1716–1717)", "Menjawab misteri sigilografi Gallop (2015 hlm. 289–290): nama regnal 'Soutan Abdul Jalil' muncul nyata pada pangeran Suruaso yang berkunjung ke Padang (Nov 1716 – Jan 1717), beriringan dengan kasus penolakan surat tanpa 'gewoone rijx=segel' (1714)."),
        ("PGY:SULTAN_GULEMAT_ANAK_SUNGAI_1695_1719", "Sultan Gulemat, Tuanku Baginda Raja Makota (Anak Sungai / Mukomuko), & Regenten Kerinci (1695–1719)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-INDRAPURA", "PL-KERINCI", "PL-SILEBAR"], 1695, 1719, "GM IV hlm. 830; GM VII hlm. 270, 387, 541; NA 8503_0103 (1712); Gallop 2015 Fig. 3 (#623)", "Jejaring selatan pemegang cap patronase Minangkabau (Anak Sungai/Mukomuko) dan regent pegunungan Kerinci yang menghubungkan otoritas simbolik Pagaruyung dengan rivalitas VOC–EIC Bengkulu."),
        ("PGY:BATU_BAHARA_TAPUNG_KAMPAR_1690_1737", "Sentra Timah Tapung–Kampar Kanan (Srikubing–Kabun) & Batu Bahara–Buantan (Radja Kitjel, 1690–1737)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PADANG"], 1690, 1737, "GM V hlm. 50 (L2642–2643); NA 8618_0046 (1732); NA 8534_0342 (1737); Gallop 2015 #616 & #659", "Penghubung Pantai Timur dari sentra timah antara Tapung-Kiri & Kampar-Kanan (barat Patapahan) hingga Buantan ('Sirij Sulthan Abdul Jalil Rahametsa') dan Batu Bahara dalam laporan OBP Padang 1737."),
        ("EVD:GLOBALISE_V2_1645_1789_CONTINUITY", "Bukti GLOBALISE v2 Pra-1681 & Pasca-1780: Sitiung 1645, Naning 1664, Pulau Cingkuk 1779–1781, & Suruaso–Sungai Tarap 1788–1789", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-PADANG", "PL-PULAU_CINGKUK", "PL-SURUASO"], 1645, 1789, "GLOBALISE v2 doi:10.34894/50ZYWS inv. 1155, 1245, 8303, 3583, 3908 (1.031.952 baris; 0 hit Jambu Lipo)", "Menutup kesenjangan di luar jendela Zenodo 1681–1780 dan memperlihatkan bahwa hingga 1789 optik Padang tetap terkunci pada Huijzen Soeroeasse & Songetrap bersama Panglima & Penghulu Padang."),
        # 4f. Pengayaan Air Haji (PL-AIR_HAJI) & Wilayah Tipis Penting Lainnya
        ("POL:AIR_HAJI_NANGSATTIJ_1687", "Radja Aier Hadje vs Jang de Pertuan Nangsattij (20 Okt 1687)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-INDRAPURA"], 1687, 1687, "NA 8492_0357; linimasa_htr_batch_8492_1687.csv L6", "Surat Melayu Nangsattij yang menuding Radja Aier Hadje bersekutu dengan VOC menekan Indrapura dan Sultan Muhametchia."),
        ("POL:RADJA_PARAMPOAN_AIR_HAJI_1692", "Radja Parampoan di Air Haji (istri Panglima Radja Padang, 25 Apr 1692)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-INDRAPURA", "PL-PADANG"], 1692, 1692, "NA 8496_0077–0081; linimasa_htr_batch_carbouw_parampoan_1683_1707.csv L8", "Pemegang otoritas perempuan di Air Haji yang rumahnya digeledah VOC sehingga memicu surat rahasia ke Indrapura dan kemarahan Panglima Radja."),
        ("POL:RESIDENT_BOXEL_AIR_HAJI_1692", "Resident Boxel (Penggeledahan di Air Haji, 25 Apr 1692)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-PADANG"], 1692, 1692, "NA 8496_0077–0081", "Pejabat VOC yang menggeledah kediaman Radja Parampoan di Air Haji, menjadi pemicu mikro ketegangan adat–politik 1692."),
        ("POL:TAPAN_AIR_HAJI_1704", "Radia Aijeradja, Datou Panda, & 4 Penghulu Baru Tapan Kitsjil (9 Nov 1704)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-TIGA_LURAH_TAPAN", "PL-AIR_HAJI", "PL-INDRAPURA"], 1704, 1704, "NA 8497_0148/0150; linimasa_htr_batch_pagaruyung_tapan_1663_1736.csv L10", "Pelarian Datou Panda ke Tapan Kitsjil ditangani bersama Radia Aijeradja untuk mengangkat radia sittia Indra, sittir phalawan, datou sirrinarra, dan Lenang bongzoe."),
        ("POL:SILAUT_PASSISIR_1704", "Radia Passissir (Muda) di Silaut & 7 Menteri Tapan Bazaer (1704–1706)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-TIGA_LURAH_TAPAN", "PL-AIR_HAJI", "PL-INDRAPURA"], 1704, 1706, "NA 8497_0148/0150; NA 8499_0086–0087", "Dinamika suksesi selatan pasca-wafat Sultan Muhametchia yang dikabarkan dari Air Haji dan melibatkan Silaut serta Tapan Bazaer."),
        ("POL:PANGERAN_BENGKULU_1686", "Pangeran Sungai Lemau, Pangeran Sungai Itam, & Jenang Banten Karia Sutra Gistra (1685–1686)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-SILEBAR"], 1685, 1686, "BL IOR G/35/1–2; Veevers (2020) L8286–8298", "Pelarian malam dua pangeran Bengkulu dari Silebar saat dipaksa jenang Banten ke Jawa melumpuhkan ekspedisi 3.000 serdadu Banten–VOC."),
        ("POL:PENGHULU_BUNGO_PASANG_1687", "Penghulu & Regenten Bungo Pasang–Painan (1687)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BUNGO_PASANG", "PL-PAINAN", "PL-SALIDO"], 1687, 1687, "CD3 CDXCVIII; darwis-thaib-1965", "Penghulu kolektif di pasangan adat Bungo Pasang–Painan dalam struktur Akta Submissie 1687."),
        ("POL:EMPAT_PENGHULU_XIII_KOTO_SALIDO_1682", "4 Penghulu XIII Koto & 4 Penghulu Sungai Pagu (Dewan Salido, 1682–1705)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-XIII_KOTO", "PL-SUNGAI_PAGU", "PL-SALIDO"], 1682, 1705, "Vogel L23660; CD3 CDXCVIII; NA 8498_0357", "Komposisi dewan adat di balik Salido yang terlibat dalam peradilan tambang dan pembalasan penghancuran Salido 1705."),
        ("POL:PENGHULU_PADANG_GANTING_SURUASO_1687", "Dewan Penghulu Padang Ganting & Suruaso (1687–1702)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-SURUASO", "PL-PAGARUYUNG"], 1687, 1702, "NA 8368_0420–0450; NA 8492", "Penghulu darat Padang Ganting–Suruaso dalam verifikasi surat dan perundingan kesetaraan kuasa pesisir–darat."),
        ("POL:KROONENBURG_BUGIS_GARRISON_1742", "Posholder Kroonenburg & Detasemen 4 Serdadu Bugis (1739–1742)", "ACTOR", "ENCLOSURE_SALIDO", "HTR_UNCHECKED", ["PL-KROONENBURG", "PL-SALIDO", "PL-PAINAN"], 1739, 1742, "NA 8539_0116/0123; NA 8542_0568/0758", "Garnisun kecil dan serdadu Bugis yang mempertahankan Pos Kroonenburg setelah ambruknya sudut selatan pos dan perang 1740–1741."),
        ("ENC:ACTOR:HESSE_1682", "Elias Hesse (Berghschrijver Tambang Salido, 1681–1682)", "ACTOR", "ENCLOSURE_SALIDO", "HTR_DIVERIFIKASI_PENELITI", ["PL-TAMBANG_SALIDO", "PL-SALIDO", "PL-PULAU_CINGKUK"], 1681, 1682, "NA 7964_0055; 07_human_role_location_time.csv (P-HESSE)", "Juru tulis tambang rekan Johann Wilhelm Vogel yang mencatat inventaris 244 coppen per 6 Jan 1682 dan menulis kronik perjalanan tambang Salido."),
        ("POL:RADJA_PAUW_1663_1666", "Radja Pauw & Pejuang Pauh–Koto Tangah (Basis Anti-VOC / Pro-Aceh, 1663–1666)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PAUH", "PL-PADANG", "PL-KOTO_TANGAH", "PL-ACEH"], 1663, 1666, "DR1663 L4395; DR1665 L11662–11677; DR1666–1667 L8636–8654", "Kampung Pauh dan Koto Tangah menentang Padang/VOC sejak 1663 hingga ekspedisi militer VOC 1666–1667 menewaskan Radja Pauw beserta putranya dan ratusan penduduk Pauh."),
        ("POL:JOANNES_SAS_NIAS_1693", "Vaandrig Joannes Sas & Para Kepala 7 Kontrak Nias (23 Mar – 3 Mei 1693)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NIAS", "PL-BAROS", "PL-PADANG", "PL-TAMBANG_SALIDO"], 1693, 1693, "CD4.md L2024–2080 (DIL–DLVI); hagerdal_claims_cross_test.csv HC-02", "Meneken 7 kontrak monopoli slaven en levensmiddelen di Nias dengan fiksi stadhouder Minangkabau meski mengakui Nias belum pernah menjadi vasal raja mana pun."),
        ("ENC:ACTOR:NIAS_SLAVE_NETWORK_1671_1693", "Jejaring Pemasok Budak & Pangan Nias untuk Tambang Salido (1671–1693)", "ACTOR", "ENCLOSURE_SALIDO", "KORPUS_CETAK", ["PL-NIAS", "PL-TAMBANG_SALIDO", "PL-SALIDO", "PL-BAROS", "PL-PADANG"], 1671, 1693, "DR1678; GM III (1671); GM IV (1676); CD4 DIL–DLVI; hagerdal_claims_cross_test.csv HC-02", "Jalur pengadaan tenaga kerja paksa Nias lintas Baros, Padang, dan Tambang Emas Salido."),
        ("ACT:RADJA_TANCAS_1639_1648", "Radja Tancas / Tanckas (Pembesar Minangkabau–Pariaman, 1639–1648)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PARIAMAN", "PL-ACEH", "PL-PADANG", "PL-PULAU_CINGKUK"], 1639, 1648, "GM II hlm. 3–4 (12 Jan 1639, L442–462); DR1647–1648 hlm. 42–44 (Mar 1648, L2645–2745)", "Sempat melarikan diri dan dimurkai Sultan Iskandar Thani sebelum diampuni (Jan 1639); memesan cincin intan lewat piutang VOC 2.100 real & 90 bahar lada. Pada Mar 1648 berpangkalan di Pariaman dan menagih 28 bahar lada Padang–Pulau Cingkuk lewat utusan radja Bangsoe & radja Mangsor (pagar anti-konflasi: radja Mangsor tidak disatukan otomatis dengan Raja Indrapura radja Mangsorssa)."),
        ("EVD:INDRAPURA_ACEH_DYNASTY_1673", "Surat Historis Indrapura–Aceh (20 Jun 1673): Radja Boedjongh, Radja Malaforcha, & Asal-Usul Sri Nara", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-INDRAPURA", "PL-ACEH", "PL-SALIDO", "PL-SUNGAI_PAGU", "PL-PADANG"], 1673, 1673, "DR1673 hlm. 158–164 (20 Jun 1673, L8140–8435)", "Surat panjang Sultan Muhammad Syah Indrapura mengurai perkawinan silang Aceh–Indrapura, Radja Boedjongh 4 tahun di takhta Aceh, Radja Malaforcha menolak takhta Aceh demi memulangkan tawanan Indrapura, serta asal-usul Mamma Siry Narra (Sungai Pagu) dan Panglima Radja (Sungai Limau/Biring)."),
        # 4g. Pemodelan Lengkap Agam (PL-AGAM): Elite Adat/Lokal & Aktor Asing/Non-Lokal (1676–1780)
        ("POL:RADJA_IBRAHIM_PRIAMAN_AGAM_1676_1694", "Radja Ibrahim (Pariaman–Agam, 1676–1694) & Putranya Radja Mampoele", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PARIAMAN", "PL-AGAM", "PL-TIKU", "PL-INDRAPURA"], 1676, 1694, "GM5 hlm. 86 L4209–4221; GM4 L24824; NA 8488_0088; NA 8365_0538", "Satu dari 12 regent Pariaman yang mengungsi ke Agam pada 1676, memimpin tekanan Agam ke Pariaman (1682–1683), menjadi perantara EIC (1685), lalu tunduk ke VOC (1689); putranya Radja Mampoele tercatat 1693. Dipisahkan tegas dari Radja Ibrahim van Bato (1722), Radja Ibrahim van Ticou (1733–1736), dan Radja Ibrahim Rembau (1677)."),
        ("POL:RADJA_MACOTA_VII_KOTO_1682_1683", "Radja Macota (VII Koto, 1682–1683)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-VII_KOTO", "PL-PARIAMAN", "PL-AGAM", "PL-TIKU"], 1682, 1683, "GM4 hlm. 558 L24822–24825; NA 8589_0149, 0168", "Pemegang gelar Radja Macota VII Koto yang dibantu diam-diam oleh Agam melawan Padang/Pariaman (1682–1683). Dipisahkan kronologis dari Radja Macoeta VII Koto (1726–1733)."),
        ("POL:SULTHAN_BECOPIA_XII_KOTO_1683_1687", "Sulthan Becopia (XII Koto) & Menantunya Sultan Larangan (1683–1687)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-TIKU", "PL-ACEH", "PL-INDRAPURA"], 1683, 1687, "NA 8589_0149, 0232; NA 8492_0087, 0100; GM5 hlm. 135", "Memeras rombongan garam Agam menuju Pariaman dan menjual tawanan ke Aceh sebelum bentengnya diserbu ekspedisi Boudens (1687) dan pelariannya disergap pasukan pegunungan Agam."),
        ("POL:DATO_SIRINARRA_MAHOROM_AGAM_1694", "Hooft Regent Dato Sirinarra & Utusannya Mahorom (Pegunungan Agam, 1693–1694)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN"], 1693, 1694, "NA 1557_0860–0862; NA 8365_0537–0540", "Kepala regent pegunungan Agam Dato Sirinarra beserta utusannya Mahorom dalam perundingan beras, padi, dan hadiah kain di Pariaman (1693–1694). Dipisahkan tegas dari Dato Siri Nara di Salido dan Sungai Pagu."),
        ("POL:AGAM_GOLDMINE_OWNERS_1697", "Regenten / Pemilik Tambang Emas Agam di Hulu Tiku (1697)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-TIKU", "PL-SUNGAI_PAGU"], 1697, 1697, "GM5 hlm. 758, 844 L38530–38532; NA 7533_0219", "Pengelola tambang emas Agam di atas Tiku ('boven Ticou') yang menerapkan bagi hasil adat 15/16 bagian pekerja dan 1/16 bagian pemilik tambang."),
        ("POL:RADJA_JOUAN_ULAKAN_LOEBOEAGAM_1711_1713", "Radja Jouan Phalouwan Alam (Ulakan), Dato Bandhara Panjang, & Dewan IX Koto–Loubou Agam (1711–1713)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-ULAKAN", "PL-IX_KOTO", "PL-AGAM", "PL-PARIAMAN", "PL-BATIPUAH"], 1711, 1713, "NA 8502_0014–0015, 0072; NA 8504_0107, 0146–0148", "Jaringan kepala adat Ulakan, IX Koto, Batipuah, hingga Loubou/Saloebou Agam dari suaka Nagari Sigantang (1711) sampai surat Dato Bandhara Panjang (1713)."),
        ("POL:RADJA_SIJOENJANG_TIJOEN_1714", "Radja Sijoenjang & Priester Tijoen (Lawan 5 Nagari Agam, 1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SIJUNJUNG", "PL-AGAM", "PL-BATIPUAH", "PL-IX_KOTO", "PL-PARIAMAN", "PL-PAGARUYUNG"], 1714, 1714, "NA 8377_0018–0019, 0154; NA 8083_0425", "Panglima pihak pangeran Minangkabau bersama Tijoen yang berkonflik dengan 5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) dan akhirnya tersingkir ke Palimbatang."),
        ("POL:RADJA_MACOETA_VII_KOTO_1726_1733", "Hoofdpongoeloe Radja Macoeta (VII Koto, 1726–1733)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-VII_KOTO", "PL-V_KOTO", "PL-PARIAMAN", "PL-AGAM", "PL-ULAKAN"], 1726, 1733, "NA 8516_0133; NA 8518_0022, 0238; NA 8528_0485", "Kepala penghulu VII Koto (wafat Juni 1733) yang menutup akses pasar baru Agam di V Koto. Dipisahkan kronologis dari Radja Macota VII Koto (1682–1683)."),
        ("POL:RADJA_ANGE_SALOEBOE_AGAM_1733_1742", "Radja Ange / Angat (VII Koto) & Penghulu Saloeboe Agam (1733–1742)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-VII_KOTO", "PL-PARIAMAN", "PL-AGAM"], 1733, 1742, "NA 8528_0480, 0485; NA 8541_0610; NA 8542_0534–0535", "Penerus pasca-wafatnya Radja Macotta di VII Koto yang bersepakat dengan tiga penghulu Agam atas 6 nagari VII Koto (1733) serta menerima dua penghulu Saloeboe Agam untuk membuka kembali balai pasar padi (1742)."),
        ("POL:DATO_PATIA_BAWAN_AGAM_1753", "Dato Patia & Nachoda Caijd Bandhara (Utusan Bawan–Agam, 1753)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-TIKU", "PL-PASAMAN"], 1753, 1753, "NA 8556_0264", "Delegasi dari Bawan dan Agam (Loubou Rcapping, Malampa, Compoulan) yang memohon pembukaan kembali pasar Massang di utara Tiku di bawah proteksi VOC."),
        ("POL:BANDHARA_RADJA_DANAU_AGAM_1759", "Bandhara Radja (Maleh XII Koto) & Koalisi Danau–Agam vs Southan Kinalij (1759)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-DANAU", "PL-AGAM", "PL-TIKU", "PL-PARIAMAN", "PL-PASAMAN", "PL-AIR_BANGIS"], 1759, 1759, "NA 8564_0113", "Mantan kepala Nagari Maleh (XII Koto) yang menghimpun pasukan Danau (Maninjau) dan Agam menyerang pos Tiku; ditandingi tekanan VOC lewat Radja Passemang Southan Kinalij dan Bagindo Maharadja Lillo."),
        ("EXT:VOC_AGAM_MEDIATORS_1687_1727", "Pejabat VOC Koridor Agam–Pariaman (Boudens, Lesage, Steur, Harmensz, J.J. Sas, 1687–1727)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PADANG", "PL-PARIAMAN", "PL-AGAM"], 1687, 1727, "GM5 hlm. 135, 227; NA 1557_0860–0862; NA 8516_0133; NA 8518_0238", "Jajaran komandan, boekhouder, vaandrig, dan sekretaris VOC yang menangani ekspedisi Becopia, perundingan beras Dato Sirinarra, serta sengketa pasar Agam–VII Koto."),
        ("EXT:SISANTI_MAKASSAR_1683_1691", "Maccassaarsen Sisanti (Sekutu Pelarian ke Pegunungan, 1683–1691)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-PARIAMAN", "PL-KOTO_TANGAH", "PL-PADANG"], 1683, 1691, "GM4 L24826–24829; GM5 L12782, L19051", "Aktor Makassar yang melarikan diri bersama Radja Ibrahim ke pegunungan pedalaman (1683, sayembara 20 tahil emas / 320 rsd) dan kembali tercatat dalam pergerakan pelarian budak di Koto Tangah (1689–1691)."),
        ("EXT:BUGIS_GARRISON_AGAM_1715_1759", "Detasemen Serdadu Bugis pada Poros Agam–Pariaman–Tiku (1715 & 1759)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG", "PL-BATAVIA"], 1715, 1759, "GM7 hlm. 154 L7062–7064; NA 8564_0113", "19 serdadu Bugis dipulangkan ke Batavia setelah Agam mengakhiri perang (Jan 1715), dan 20 serdadu Bugis dikerahkan di bawah Willem van Lier menghadapi serangan Danau–Agam di Tiku (Mei 1759)."),
        ("EXT:ACEH_PAAP_SLAVE_CORRIDOR_1686_1736", "Jaringan Pembeli Budak Aceh & Atchinsen Paap Daan die Passie (1686–1736)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-ACEH", "PL-AGAM", "PL-IX_KOTO", "PL-VII_KOTO", "PL-PARIAMAN", "PL-TIKU"], 1686, 1736, "NA 8492_0087; NA 8531_0113, 0196", "Jaringan pelayar Aceh pembeli tawanan dari jalur garam Agam (1686–1687) serta pemuka agama Aceh ('eenen atchinsen Paap daan die passie') yang memimpin 200 orang dari pegunungan Agam / IX Koto turun ke VII Koto (1736)."),
        # 4h. Pendalaman Batipuah, 5 Kepala Nagari Agam (1714), & Episode Radja Akkat + 5 Gelar Suku (1757)
        ("POL:AGAM_5_NAGARI_HEADS_1714", "5 Kepala Nagari Agam (Datoe Bandhara Poetie, Touankalie, Datou Bongsoe, Datou Moeda, Siri Bandhara, 26 Apr 1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-V_KOTO", "PL-PARIAMAN"], 1714, 1714, "NA 8377_0153–0154", "Kelima kepala nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) dalam surat Padang 26 Apr 1714 yang memukul mundur Chieq van Sijoenjong dan mengajukan aliansi ke Soutan Jbrahim (V Koto)."),
        ("POL:SOUTAN_JBRAHIM_V_KOTO_1714", "Soutan Jbrahim (Hooft der Lima Cotta / V Koto, 1714)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-V_KOTO", "PL-AGAM", "PL-PARIAMAN"], 1714, 1714, "NA 8377_0154", "Kepala V Koto yang diminta beraliansi oleh kelima kepala nagari Agam dan didukung Dewan VOC Padang pada 1714."),
        ("POL:BATIPUAH_4_HOOFDREGENTEN_1686_1713", "4 Kepala Regent Batipuah (Datou Bandhara Panjang, Orangkaija Nang Gadang, Datou Bandhara Gommok, Datou Smarra / Maharadja / Radja Api, 1686–1713)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-IX_KOTO", "PL-AGAM", "PL-ULAKAN", "PL-PARIAMAN"], 1686, 1713, "NA 8491_0288, 0290; NA 8502_0218, 0235, 0278; NA 8504_0106, 0145", "Dewan empat hoofdregenten Batipuah dari Sabu–Andaleh hingga Sumpur–Malalo; ejaan HTR Orangkaija Nang Gadang / Datou Giddang dipisahkan dari gelar tradisi Tuan Gadang Batipuah."),
        ("POL:BATIPUAH_14_REGENTEN_1712", "Dewan 7 Regent Bawah + 7 Regent Atas Batipuah (14 Regent, 1712)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-PADANG"], 1712, 1712, "NA 8503_0339", "Surat kolektif tujuh regent bawah dan tujuh regent atas Batipuah kepada Padang dan 14 penghulu Pauh mengenai pemulihan niaga Padang–Pariaman."),
        ("POL:RADJA_BATIPOE_MACOUTA_1712_1713", "Radja Batipoe (Saudara Radja Macouta VII Koto) & Radja Majo (1712–1713)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-VII_KOTO", "PL-IX_KOTO", "PL-PARIAMAN"], 1712, 1713, "NA 8503_0357, 0359, 0376; NA 8504_0016, 0147", "Tokoh penghubung Batipuah dan VII Koto yang disebut saudara (broeder) kepala VII Koto Radja Macouta bersama Radja Majo."),
        ("POL:RADJA_AKKAT_5_SOEKOE_1757", "Radja Akkat (CANDIDATE_READING: Raja Adat?) & 5 Penghulu Suku Pariaman–Pakandangan–VIII Koto (1757)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-VII_KOTO", "PL-IX_KOTO", "PL-PARIAMAN", "PL-PAGARUYUNG"], 1757, 1757, "NA 8553_0209–0210, 0214, 0451", "Radja Akkat memisahkan diri dari pasukan Vorst van Paggerroeijang; putusan buang atas 5 penghulu suku: Dato de Paniale (Panyalai), Paducca Maget (Magek), Dato Dijomba (Jambak), Dato Ditanjong (Tanjuang), dan Dato Sicombang (Sikumbang), bersama Bagindo Malim dan Radja Macoeto."),
        ("EVD:BATIPUAH_4_14_REGENTEN_1686_1713", "Struktur 4 Hoofdregenten & 7+7 Regent Batipuah, Sensus 4.000 Jiwa (1695), & Jumlah Suku 9 Nagari (1713)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-IX_KOTO", "PL-AGAM"], 1686, 1713, "NA 8491_0288, 0290; NA 1557_1225; NA 8366_0090; NA 8502_0218, 0278; NA 8503_0339; NA 8504_0106–0107, 0145", "Bukti beruntun kelembagaan Batipuah: peran pedagang 4.000 jiwa (1695), perang Sumpur bergranat (1694), 4 kepala regent (1711), 7+7 regent (1712), dan rincian jumlah suku Pitalah–Sabu–Andaleh (1713)."),
        ("EVD:AGAM_5_NAGARI_HEADS_1714", "Surat 26 Apr 1714 kepada 5 Kepala Nagari Agam & Aliansi V Koto", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-V_KOTO", "PL-PARIAMAN"], 1714, 1714, "NA 8377_0153–0154", "Merekam lima nama/gelar kepala nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) dan persetujuan VOC atas aliansi mereka dengan Soutan Jbrahim (V Koto)."),
        ("EVD:RADJA_AKKAT_5_SOEKOE_1757", "Episode Radja Akkat & 5 Gelar Suku Pariaman–Pakandangan–VIII Koto (NA 8553)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-VII_KOTO", "PL-IX_KOTO", "PL-PARIAMAN", "PL-PAGARUYUNG"], 1757, 1757, "NA 8553_0209–0210, 0214, 0451", "Perbandingan bacaan HTR 8553_0209 vs 0451 atas 5 gelar suku (Panyalai, Magek, Jambak, Tanjuang, Sikumbang) dan kandidat bacaan Radja Akkat sebagai Raja Adat."),
        ("EVD:BATIPUAH_SILENSI_TUAN_GADANG_SIMAWANG", "Silensi 'Tuan Gadang' & 'Simawang' di Korpus VOC XVII–XVIII vs Lapisan Tradisi/Abad XIX", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-BATIPUAH", "PL-AGAM"], 1676, 1868, "GM/DR/CD & 2.012 zip HTR (0 hit); Westenenk L1553, L2506; UUALM L1222; Bickmore L15946", "Istilah persis 'Tuan Gadang' dan 'Simawang' mencatat 0 kemunculan di korpus VOC abad XVII–XVIII (Orangkaija Nang Gadang di Batipuah pada 1686/1711 dicatat terpisah); penyebutan Tuan Gadang, Suku Sikumbang Batipuah, dan Simawang/Samawang muncul di korpus tradisi/etnografi abad XIX–XX."),
        ("EXT:VOC_FIPS_TRADING_AGAM_1759", "Asisten VOC Thomas Fips & Boudewijnsz (Undangan Niaga Kain ke Loubou Agam, 1759)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-TIKU", "PL-AGAM", "PL-PARIAMAN"], 1759, 1759, "NA 8565_0015", "Pejabat niaga VOC yang mengirim muatan kain ke Tiku untuk menarik pedagang pegunungan dari Loubou Agam."),
        ("EXT:MOOR_CHINESE_AGAM_1694_1780", "Pedagang Moor Bengkulu (1694) & Jejaring Tionghoa–Melayu atas Budak Asal Agam (1780)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-PADANG", "PL-BATAVIA", "PL-SILEBAR"], 1694, 1780, "NA 1557_0860; jpjj0m_slave_prices_database.tab L942, L1332", "Kehadiran pedagang Moor dari Bengkulu pada sidang Pariaman 1694 bersama utusan Agam, serta dua akta Acten van Transport tahun 1780 (Padang & Batavia) atas dua orang diperbudak asal Agam."),
        ("EVD:AGAM_BECOPIA_SALT_1686_1687", "Pemerasan Jalur Garam Agam & Penyergapan Becopia (1686–1687)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-ACEH"], 1686, 1687, "NA 8492_0087, 0100; GM5 hlm. 135", "Catatan HTR tentang pemerasan rombongan garam Agam oleh Sulthan Becopia, penjualan tawanan ke Aceh, dan penyergapan balik oleh pasukan pegunungan Agam."),
        ("EVD:AGAM_VREEDEBURG_BASTION_1712", "Penamaan Empat Sudut Benteng Vreedeburg Pariaman: sudut Utara Agam (1712)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-SUNGAI_PAGU", "PL-XIII_KOTO", "PL-PAGARUYUNG"], 1712, 1712, "NA 8503_0372", "Pencatatan orientasi empat penjuru pedalaman pada empat bastion Vreedeburg: Tigablas Cotta (timur), Songi Pagon (selatan), Minangcabou (barat), dan Agam (utara)."),
        ("EVD:AGAM_ATCHIN_PAAP_1736", "Mobilisasi 200 Orang Pegunungan Agam–IX Koto di Bawah Atchinsen Paap (1736)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-ACEH", "PL-PARIAMAN", "PL-TIKU"], 1736, 1736, "NA 8531_0113, 0196", "Laporan Pariaman mengenai kedatangan 200 orang dari pegunungan Agam / IX Koto bersama seorang pemuka Aceh untuk membangun kubu di perbatasan Pariaman."),
        ("EVD:AGAM_MASSANG_DANAU_1753_1767", "Koridor Tiku–Massang–Danau–Agam: Pasar 1753, Perang 1759, & Evakuasi 1767", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-TIKU", "PL-PASAMAN", "PL-PARIAMAN"], 1753, 1767, "NA 8556_0264; NA 8564_0113; NA 8565_0015; NA 8572_0128", "Rangkaian arsip pertengahan abad ke-18 mengenai permintaan pasar Massang oleh Bawan–Agam (1753), serangan Danau–Agam ke Tiku (1759), dan pengungsian harta Tiku ke pegunungan Agam (1767)."),
        # 4i. Penebalan 8 Simpul Darek & Penyangga (Danau, Padang Ganting, Kerinci, Limo Kaum, V Koto, Sungai Tarab, XIII Koto, Suruaso) + Etnografi Suku
        ("EVD:DANAU_MANINJAU_SILENCE_VOC_1663_1780", "Batas Arsip VOC atas 'Danau' (1759) vs Toponim 'Maninjau' (0 Hit HTR/Cetak)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-DANAU", "PL-TIKU", "PL-AGAM"], 1663, 1780, "NA 8564_0113; soekoe_darek_htr_index.json (0 hit Maninjau)", "Arsip VOC mencatat keterlibatan pasukan 'Danau' bersama Agam pada 1759 (NA 8564_0113), sedangkan toponim 'Maninjau' mencatat 0 kemunculan dalam 2.012 zip HTR dan 46 korpus cetak."),
        ("EVD:MASANG_TICOU_JAMBAK_1725", "Sengketa Pasar Masang (Regen Tiku, Penduduk Gunung, & Suku Jambak, 1725)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-TIKU", "PL-AGAM", "PL-DANAU"], 1725, 1725, "GM VII hlm. 752 (GeneraleMissiven_7.md L31341–31345)", "Perselisihan para regen Tiku terkait pembukaan pasar di Masang untuk menarik penduduk pegunungan dan penolakan 'die van Jambak' atas perburuan kerbau liar."),
        ("EVD:DANAU_X_KOTO_ADAT_LAYER", "Lapisan Tradisi X Koto Danau Maninjau (IV Koto di Mudiak & VI Koto di Hilir)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-DANAU", "PL-IX_KOTO"], 1965, 1965, "Darwis Thaib (1965) hlm. 116–117 (L216–224)", "Tradisi adat menempatkan Maninjau, Sungai Batang, Tanjung Sani, dan Bayur sebagai IV Koto di mudiak serta VI Koto di hilir dalam ranah X Koto Danau Maninjau; dipisahkan dari lapisan VOC."),
        ("POL:PADANG_GANTING_PONGLOUS_LIMA_JANGS_1702", "Penghulu Lima Jangs Padang Ganting & Touan Kali Machamedsa (1702)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-PADANG"], 1702, 1702, "NA 8368_0448", "Surat 26 Juli 1702 dari Touan kali machamedsa dan 'ponglous lima jangs' di Padang Ganting kepada Panglima Raja serta 12 Penghulu Padang mengenai kesetaraan kuasa."),
        ("EVD:PADANG_GANTING_SURUASO_DAREK_COALITION_1715", "Koalisi Nagari Darek (Suruaso, Sungai Tarab, Batipuah, Pariangan, Sumanik, Padang Ganting, XIII Koto, 1713–1715)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-BATIPUAH", "PL-XIII_KOTO"], 1713, 1715, "NA 8083_0413, 0487; NA 8504_0155; NA 8505_0025", "Daftar gabungan nagari pedalaman dalam korespondensi perdamaian 1713–1715 yang menyebut berurutan Suruaso, Sungai Tarab, Batipuah, Pariangan, Sumanik, Padang Ganting, Saning Bakar, dan Sulit Air."),
        ("EVD:PADANG_GANTING_TANAH_DATAR_AXIS", "Status Sekutu Poros Padang Ganting–Sungai Tarab–Batipuah terhadap Pagaruyung–Suruaso (1687)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-SURUASO", "PL-SUNGAI_TARAB"], 1687, 1687, "NA 8492_0068", "Laporan intelijen VOC 11 Mar 1687 yang membedakan tanah pusaka raja (Minangkabau & Suruaso) dari tiga negeri sekutu utama: Padang Ganting, Sungai Tarab, dan Batipuah."),
        ("POL:12_DEPAUS_CORINCIEN_1668", "12 Depati/Tetua Kerinci ('12 Depaus off Outsten van Corincien') & Tommagon Katip Moeda (1668)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-KERINCI", "PL-MANJUTO"], 1668, 1668, "CD II CCCXXV hlm. 410–411 (L18629–18660)", "Dewan 12 depati Kerinci yang bersumpah di hadapan Radja Adil dan 18 mantri Manjuta bersama utusan VOC–Minangkabau Tommagon Katip Moeda."),
        ("POL:SOETA_WIEDJAJA_KRYNTJE_EIC_1709", "Pangerang Soeta Wiedjaja & Akses Kain EIC Bengkulu atas Kerinci ('Kryntje', 1709)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-KERINCI", "PL-SILEBAR", "PL-JAMBI"], 1709, 1709, "GM VI hlm. 579 (L25947–25954)", "Penguasa hulu yang memberi izin perdagangan kain bebas kepada EIC Bengkulu atas wilayah Kerinci di perbatasan Jambi–Minangkabau–Bengkulu."),
        ("EVD:KERINCI_MANJUTO_GOLD_ROUTE_1668", "Pengalihan Jalur Emas Kerinci dari Jambi ke Manjuta (2 Tahil Emas Kerinci, 1668)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-KERINCI", "PL-MANJUTO", "PL-INDRAPURA"], 1668, 1668, "CD II CCCXXV hlm. 410–411", "Perjanjian 1668 yang mewajibkan emas Kerinci dipasarkan ke Manjuta dan bukan lagi ke Jambi."),
        ("EVD:KERINCI_EIC_BENGKULU_FRONTIER_1709_1713", "Posisi Perbatasan Kerinci antara Jambi, Minangkabau, dan Bengkulu (1709–1713)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-KERINCI", "PL-SILEBAR", "PL-INDRAPURA"], 1709, 1713, "GM VI hlm. 579; GM VII hlm. 17 (L908–909)", "Penggambaran Kerinci dalam laporan VOC awal abad ke-18 sebagai wilayah pegunungan perbatasan Jambi, Minangkabau, dan Bengkulu."),
        ("EVD:LIMO_KAUM_30000_DEMOGRAPHY_1695", "Demografi & Tambang Limo Kaum ('Tinno kouwen': 30.000 Jiwa & 5 Kepala, 1695)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LIMO_KAUM", "PL-BATIPUAH", "PL-PARIAMAN"], 1695, 1695, "NA 8366_0090 L51–57", "Laporan geografi-demografi 1695 yang mencatat Limo Kaum diperintah lima kepala bagai raja dengan 30.000 jiwa ('deruig duijsend Coppan') bertani dan mengolah tambang emas."),
        ("POL:MENTRIE_CADSA_BATIPOE_LIMOKAUM_1743", "Mentrie Cadsa (Utusan Gabungan Batipuah & Limo Kaum, 1743)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LIMO_KAUM", "PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-PADANG"], 1743, 1743, "NA 8545_0131", "Utusan gabungan Batipuah ('balipoe') dan Limo Kaum yang tiba di Padang (27 Feb 1743) untuk menjemput Prins Radja Alam di tengah ketegangan dengan Bandhara Sungai Tarab."),
        ("EVD:SURUASO_LIMOKAUM_WAR_1721", "Perang Terbuka Suruaso vs Limo Kaum ('Limacaon', 1721)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-LIMO_KAUM", "PL-SURUASO", "PL-PADANG"], 1721, 1721, "GM VII hlm. 540, 564; NA 8510_0021", "Laporan 1721 tentang perang antara rakyat Suruaso dan Limo Kaum yang menunda kedatangan utusan tahunan Suruaso ke Padang."),
        ("EVD:LIMO_KAUM_COUNTERWEIGHT_1687", "Limo Kaum sebagai Penyeimbang Utama Minangkabau–Suruaso (1687)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LIMO_KAUM", "PL-PAGARUYUNG", "PL-SURUASO"], 1687, 1687, "NA 8492_0068", "Pengamatan intelijen VOC 1687 bahwa Limo Kaum bersama negeri-negeri bawahannya menjaga perimbangan kuasa terhadap Pagaruyung–Suruaso."),
        ("EVD:LIMO_KAUM_CANIAGO_TRADITION", "Lapisan Tradisi: Poros Limo Kaum Dua Belas Koto (Laras Bodi Caniago)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-LIMO_KAUM", "PL-SUNGAI_TARAB"], 1918, 1918, "UndangAdatLembagaMinang.md L3540–3556; Westenenk L2061–2140", "Naskah adat lokal dan etnografi awal abad XX menempatkan Limo Kaum sebagai poros utama Laras Caniago di Tanah Datar; dipisahkan dari sumber VOC."),
        ("POL:RADJA_MANGHOUSY_LIMACOTTA_1710", "Radja Manghousy (Tanah Merah) & Koalisi V Koto–Pariaman–Tiku (1710)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-V_KOTO", "PL-PARIAMAN", "PL-TIKU", "PL-ULAKAN"], 1710, 1710, "GM VI hlm. 690 (L38596–38600)", "Kepala regent Tanah Merah yang bersama Panglima Padang memulihkan persekutuan Pariaman, Tiku, V Koto ('Limacotta'), Sunur, Bintongan Tinggi, dan Ulakan dengan VOC."),
        ("EVD:V_KOTO_PRIAMAN_PROTEST_FIRE_1702", "Ketegangan V Koto ('Lima cotta') & Pagar VOC Pariaman (1702)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-V_KOTO", "PL-PARIAMAN"], 1702, 1702, "NA 8368_0260", "Catatan insiden protes, kepergian ke Lima Cotta, dan kebakaran pagar pos VOC di Pariaman (1702)."),
        ("EVD:V_KOTO_REUNIFICATION_1712", "Penyatuan Rakyat V Koto yang Terpecah bersama Tiku–Ulakan (1712)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-V_KOTO", "PL-PARIAMAN", "PL-ULAKAN"], 1712, 1712, "NA 8503_0006, 0152", "Korespondensi tahun 1712 mengenai upaya menyatukan kembali rakyat Lima Cotta yang terbagi agar memulihkan permukiman asal."),
        ("POL:HUIJSEN_SOUROUASSA_SONGITARAP_1707", "Utusan Bersama Rumah Suruaso & Sungai Tarab ('Huijsen Sourouassa en Songitarap', 1707)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SUNGAI_TARAB", "PL-SURUASO", "PL-PADANG"], 1707, 1707, "NA 7936_0012", "Kunjungan resmi utusan Rumah Suruaso dan Sungai Tarab ke Padang pada Agustus 1707 untuk menerima hadiah tahunan."),
        ("POL:BANDHARA_SONGJ_TRAP_1715_1743", "Dato Bandhara Sungai Tarab & Putra Utusan (1715 & 1743)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SUNGAI_TARAB", "PL-SURUASO", "PL-LIMO_KAUM", "PL-BATIPUAH"], 1715, 1743, "NA 8083_0415; NA 8545_0131", "Kehadiran putra Dato Bandhara Sungai Tarab dalam delegasi 1715 dan ketegangan lokal atas Bandhara Sungai Tarab pada laporan 1743."),
        ("EVD:SUNGAI_TARAB_BANDA_SAPULUAH_TRADITION", "Lapisan Tradisi Basa Ampek Balai: Rantau Bandaharo Sungai Tarab ke Banda Sapuluah–Bayang", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "TAMBO_ADAT_SEBAGAI_GEJALA", ["PL-SUNGAI_TARAB", "PL-BANDA_SAPULUAH", "PL-BAYANG"], 1918, 1918, "Westenenk (1915/1918) L1545–1613", "Rumus adat menyebut rantau Tuanku Titah Sungai Tarab mencakup Banda Sapuluah dan Bayang nan Tujuh; dicatat sebagai lapisan tradisi terpisah dari VOC."),
        ("POL:OULARGADAN_TIGABLAS_COTTA_1740", "Oulargadan van Tigablas Cotta (XIII Koto, 1740)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-XIII_KOTO", "PL-BAYANG", "PL-PADANG"], 1739, 1740, "NA 8539_0302", "Tokoh XIII Koto yang bersama Orang Caijo Niole dari Bayang tercatat dalam rapat Politie Padang (4 Jun 1739 / 14 Jan 1740)."),
        ("POL:PONGHOULS_13_COTTAS_CAPOK_1740S", "Penghulu XIII Koto (Mediasi Perkara 7 Pikol Kapuk Indrapura–Batang Kapas)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-XIII_KOTO", "PL-BATANG_KAPAS", "PL-INDRAPURA"], 1740, 1749, "NA 8436_0667", "Penghulu XIII Koto yang menegosiasikan pelepasan 7 pikol kapuk asal Indrapura yang ditahan di Batang Kapas."),
        ("EVD:XIII_KOTO_SANING_BAKAR_SULIT_AIR_1713_1715", "Koridor XIII Koto, Saning Bakar, Singkarak, & Sulit Air (1713–1715)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-XIII_KOTO", "PL-BATIPUAH", "PL-PADANG_GANTING", "PL-SURUASO"], 1713, 1715, "NA 8504_0155, 0282; NA 8083_0413, 0487", "Penyebutan beruntun Saning Bakar, Singkarak, Sulit Air, dan XIII Koto bersama Batipuah dan Suruaso dalam korespondensi perdamaian."),
        ("POL:DATO_BHANDARA_PRIANGAN_1715", "Dato Bhandara van Priangan (Delegasi Perdana ke Padang, Feb 1715)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PARIAMAN", "PL-PADANG"], 1715, 1715, "NA 8083_0415", "Tokoh Pariangan yang disebut sebelumnya belum pernah turun ke pesisir ('bevorens nooijt afgeweest'), hadir ke Padang bersama putra Bandhara Sungai Tarab dan keponakan Poeteij."),
        ("POL:GAGARALAM_SEEROEASSA_1715", "Sultan Radja Gagar Alam & Pangeran Radja Suruaso (Perjanjian 3 Des 1715)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SURUASO", "PL-PAGARUYUNG", "PL-PADANG"], 1715, 1715, "NA 8083_0487", "Penandatangan utama perjanjian perdamaian 3 Desember 1715 bersama para pembesar Darek dan penyangga."),
        ("EVD:DAREK_SUMANIK_PARIANGAN_ARCHIVE_SCOPE", "Batas Arsip VOC atas Sumanik, Sijunjung/Padang Sibusuk, Payakumbuh, & Pariangan (1715–1716)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SURUASO", "PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-SIJUNJUNG", "PL-LIMA_PULUH_KOTA"], 1715, 1716, "NA 8083_0487; NA 8505_0025; soekoe_darek_htr_index.json", "Sumanik ('sol manik'/'soemanik'), Padang Sibusuk ('padang Siboessoe'), Payakumbuh ('Paija Comboe'), dan Pariangan ('priangan') tercatat sebagai peserta kesepakatan Darek 1715–1716, namun gelar Machoedoem mencatat 0 kemunculan dalam 2.012 zip HTR dan 46 korpus cetak."),
        ("ETN:SOEKOE_4_GESLAGTEN_BANDA_SAPULUAH_1687_1711", "Etnografi Suku: 4 Geslagten (Malayu, Panai, Kampai, Tiga Laras) & Sikumbang Nan Ampek (1687–1711)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BANDA_SAPULUAH", "PL-SALIDO", "PL-SUNGAI_PAGU"], 1687, 1711, "CD3 hlm. 427; NA 7619_0530; NA 8368_0186; NA 8502_0281", "Empat suku utama perwakilan Banda Sapuluah dan Sungai Pagu (Malayu, Panai, Kampai, Tiga Laras) serta musyawarah Tiga Laras dan Sikumbang Nan Ampek Ibu di Pelangai (1711)."),
        ("ETN:SOEKOE_SILENCE_2_LARAS_1663_1780", "Etnografi Suku: Silensi Arsip VOC atas Piliang, Caniago, Bodi, Guci, & Bendang (1663–1780)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG", "PL-PARIAMAN", "PL-LIMO_KAUM", "PL-SURUASO"], 1663, 1780, "soekoe_darek_htr_index.json (2.012 zip HTR + 46 berkas cetak)", "Sapuan korpus VOC mencatat 0 kemunculan istilah Piliang, Caniago, Bodi (konteks suku), Guci, dan Bendang, berbeda dari tradisi etnografi abad XIX–XX."),
        # 4j. Penebalan 8 Simpul Pasisia & Rantau Tertipis (Kroonenburg, Bungo Pasang, Kambang, Lubuk Alung, Siak-Kuantan, Pasaman, Singkil, Air Bangis)
        ("EVD:KROONENBURG_SALIDO_DISMANTLE_1741", "Pembongkaran & Penarikan Material Pos Kroonenburg di Salido (1741)", "EVENT_EVIDENCE", "ENCLOSURE_SALIDO", "KORPUS_CETAK", ["PL-KROONENBURG", "PL-SALIDO", "PL-PADANG"], 1741, 1741, "GM X hlm. 656 (GM_10.txt L32158)", "Instruksi pengumpulan kembali sisa bagian pos Cronenburg di Salido setelah berakhirnya fase pertahanan."),
        ("EVD:KROONENBURG_GARRISON_LOGS_1721_1742", "Rangkaian Garnisun & Pasokan Pos Kroonenburg (1721–1742)", "EVENT_EVIDENCE", "ENCLOSURE_SALIDO", "HTR_UNCHECKED", ["PL-KROONENBURG", "PL-SALIDO", "PL-PULAU_CINGKUK"], 1721, 1742, "NA 8511_0114; NA 8517_0031; NA 8539_0116; NA 8542_0568", "Catatan beruntun mengenai garnisun, upahan, dan penempatan serdadu Bugis pada koridor Kroonenburg–Salido–Pulau Cingkuk."),
        ("EVD:KROONENBURG_SUNGAI_PAGU_FRONTIER_1740", "Kroonenburg sebagai Pos Penyangga terhadap Jalur Hulu Sungai Pagu (1740–1742)", "EVENT_EVIDENCE", "ENCLOSURE_SALIDO", "HTR_UNCHECKED", ["PL-KROONENBURG", "PL-SUNGAI_PAGU"], 1740, 1742, "NA 8539_0116, 0123; NA 8542_0758", "Pengawasan koridor hulu menuju Sungai Pagu dari pos Kroonenburg di pedalaman Salido."),
        ("POL:DATO_SIERE_NARE_BONGEPASSANG_1663", "Dato Siere Nare (Penguasa Bungo Pasang atas Nama Sungai Pagu, 1663)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BUNGO_PASANG", "PL-SALIDO", "PL-SUNGAI_PAGU"], 1663, 1663, "DR 1663 hlm. 698 (L34830–34855)", "Tokoh berpengaruh yang memegang kekuasaan di Bungo Pasang atas nama Sungai Pagu dan mengerahkan 300–400 pasukan bersenjata ke sekitar Salido pada Des 1663."),
        ("EVD:BUNGO_PASANG_1663_1667_DIPLOMACY", "Korespondensi Bungo Pasang & Perannya bersama Painan–Panjang (1663–1667)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BUNGO_PASANG", "PL-PAINAN", "PL-SALIDO"], 1663, 1667, "DR 1663 L34902–34965; DR 1666–1667 L6336", "Laporan harian Batavia mengenai posisi Bungo Pasang sebagai pangkalan Radja Panjang dan pengiriman surat langsung Bungo Pasang kepada Gubernur Jenderal Maetsuycker."),
        ("EVD:BUNGO_PASANG_CARBOU_VRYHEER_1681", "Kedudukan Vryheer Bungo Pasang–Painan (Sultan Sampurna / Radja Carbou, 1681)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-BUNGO_PASANG", "PL-PAINAN"], 1681, 1681, "CD III CDXLVII (10 Mar 1681)", "Pengakuan hak vryheer atas Painan dan Bungo Pasang oleh traktat VOC tahun 1681."),
        ("EVD:KAMBANG_GARRISON_WEAKNESS_1688", "Pelemahan Garnisun Kambang, Air Haji, & Batang Kapas serta Rekrutmen Nias (1688)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-KAMBANG", "PL-AIR_HAJI", "PL-BATANG_KAPAS", "PL-NIAS"], 1688, 1688, "NA 7531_0444", "Laporan 15 Feb 1688 mengenai melemahnya garnisun di Air Haji, Bantajan, Kambang, dan Batang Kapas serta rencana penambahan pekerja dari Nias."),
        ("EVD:KAMBANG_BANDA_SAPULUAH_CORRIDOR_1663_1687", "Kambang dalam Konfederasi 10 Bandar & Jalur Emas Sungai Pagu (1663–1687)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-KAMBANG", "PL-BANDA_SAPULUAH", "PL-SUNGAI_PAGU", "PL-BATANG_KAPAS"], 1663, 1687, "NA 7612_0262–0263; NA 7619_0536; DR 1663", "Posisi Kambang sebagai salah satu dari empat raja/bandar utama konfederasi Sapuluh Buah Bandar dan jalur keluar emas Sungai Pagu bersama Batang Kapas."),
        ("POL:BANDHARA_MOEDA_SINTOE_LOUBOUALONG_1730", "Bandhara Moeda, 9 Penghulu Batipuah, & Radja Jouhan Phalouwan Alam (Pembebasan Lubuk Alung, 1730)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LUBUK_ALUNG", "PL-ULAKAN", "PL-BATIPUAH"], 1730, 1730, "NA 8501_0187–0189", "Surat Radja Jouhan Phalouwan Alam (Ulakan, 2 Nov 1730) tentang pembebasan Sintuk–Lubuk Alung oleh Bandhara Moeda dan 9 penghulu Batipuah bersama Ulakan dan Tapakis."),
        ("EVD:LUBUK_ALUNG_SINTOE_UPRISING_1702_1730", "Dinamika Sintuk–Lubuk Alung: Peristiwa Radja Nangsattij (1702) hingga Pemulihan 1730", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-LUBUK_ALUNG", "PL-PARIAMAN", "PL-ULAKAN"], 1702, 1730, "NA 8368_0304; NA 8501_0187–0189", "Kesinambungan arsip mengenai Sintuk–Lubuk Alung dari rapat dewan 1702 tentang Radja Nangsattij hingga konsolidasi 1730."),
        ("POL:MENANGKABAUERS_SIAK_JOHOR_1710_1713", "Komunitas Minangkabau di Siak dalam Dinamika Johor–Malaka (1710–1713)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1710, 1713, "CD IV hlm. 414–418 (CD4.md L19765–19778)", "Ketegangan penguasa Johor dengan orang-orang Minangkabau di Siak dan perundingan pembaruan traktat bersama Malaka–Batavia."),
        ("EVD:SIAK_KUANTAN_TREATY_CHAIN_1685_1761", "Rantai Traktat Siak–Kuantan–Malaka (1685, 1713, & 1756)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA"], 1685, 1761, "CD III CDLXXXI (6 Apr 1685); CD IV; CD V; GM XIII", "Kesinambungan perjanjian niaga dan politik VOC atas koridor Siak–Kuantan dan Selat Malaka."),
        ("EVD:SIAK_KUANTAN_INLAND_LINK_1684_1718", "Jembatan Rantau Timur: Ekspedisi Kuantan (1684–1685) & Radja Ketjil Siak (1718)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-PAGARUYUNG"], 1684, 1718, "NA 8064_0178; GM VII", "Keterhubungan jalur Rantau Timur dari ekspedisi Thomas Dias di Kuantan hingga kebangkitan Radja Ketjil di Siak."),
        ("POL:REGENTEN_PASSAMAN_CONTRACT_1693", "Regenten, Penghulu, & Masyarakat Pasaman (Kontrak Persekutuan 5 Feb 1693)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PASAMAN", "PL-AIR_BANGIS", "PL-BAROS", "PL-PADANG"], 1693, 1693, "NA 8364_0360, 0363", "Kontrak 5 Februari 1693 yang ditandatangani di hadapan Nicolaas Spring dan Johannes Steur antara VOC dan seluruh regent serta masyarakat Pasaman."),
        ("POL:KONINGEN_PASSAMANG_KINALI_1765", "Raja Pasaman Besar, Pasaman Kecil, & Kinali vs Residen EIC Natal (1765)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PASAMAN", "PL-NATAL", "PL-PADANG"], 1760, 1767, "NA 7654_0173", "Surat Opperhoofd Padang memprotes upaya residen EIC di Natal Richard Maidman yang membujuk raja-raja Pasaman Besar, Pasaman Kecil, dan Kinali."),
        ("EVD:PASAMAN_POPPELMAN_EXPEDITION_1767", "Ekspedisi Daniël Poppelman di Pasaman–Kinali & Konteks Geografis Muara Sasak (1767)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-AIR_BANGIS"], 1767, 1767, "CD VI (CD6.md L12388–12402)", "Catatan historis-geografis mengenai negeri Pasaman di sungai dekat Sasak serta operasi Daniël Poppelman menduduki Kinali."),
        ("POL:RADJA_MINUASSA_SINCKEL_1693", "Radja Minuassa (Cucu Radja d'Houlou Singkil) & Jejaring Baros–Dairi (1693)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-SINGKIL", "PL-BAROS"], 1693, 1693, "CD IV hlm. 274 (CD4.md L6608–6618); CD4 L12000", "Penunjukan Radja Minuassa, cucu perempuan Radja d'Houlou di Singkil yang berkerabat dengan Radja Baros, sebagai juru bicara wilayah Dairi."),
        ("POL:RADJA_SITTIA_PANGSOR_CHINCOL_1710", "Radja Sittia Pangsor & Pangeia Wakiel (Utusan Keluarga Pangsor Aceh ke Singkil, 1710)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SINGKIL", "PL-ACEH", "PL-BAROS"], 1710, 1710, "NA 7536_0150", "Pengiriman dua orang Singkil dari keluarga Pangsor oleh pemerintah Aceh sebagai Panglima dan Pangeia Wakiel, yang memicu ketegangan Radja Baros dan Magat Soucat."),
        ("EVD:SINGKIL_CAMPHOR_PROEMOER_1710_1712", "Perdagangan Kapur Barus di Sungai Singkil & Proemoer (1710–1712)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SINGKIL", "PL-BAROS", "PL-AIR_BANGIS"], 1710, 1712, "NA 7541_0318; NA 7542_0153", "Persaingan pembelian kapur barus berharga tinggi di sungai Singkil dan keterangan tentang Proemoer di sebelah utara Singkil."),
        ("EVD:AIR_BANGIS_NORTH_PATROL_1693_1712", "Jalur Patroli Utara VOC: Air Bangis, Pasaman, Natal, & Tabuyung (1693–1712)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_BANGIS", "PL-PASAMAN", "PL-NATAL", "PL-BAROS"], 1693, 1712, "NA 7536_0155; NA 7541_0329; NA 7542_0153; NA 8364_0360", "Instruksi pelayaran dan patroli pantai utara dari Pasaman, Air Bangis, Tabuyung, dan Natal menuju Baros untuk mencegah penyelundupan."),
        ("EVD:AIR_BANGIS_POPULATION_COMMERCE_1767", "Kedudukan Strategis Muara Air Bangis di Pesisir Utara (1767)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-AIR_BANGIS", "PL-PASAMAN", "PL-TIKU"], 1767, 1767, "CD VI hlm. 289 (CD6.md L12389)", "Penggambaran peran muara dan pos Air Bangis sebagai simpul pengawasan pantai utara di selatan Natal dan utara Pasaman."),
        ("EVD:PASISIA_SOUTH_KROONENBURG_KAMBANG_BUNGO", "Koridor Selatan Salido–Kroonenburg–Bungo Pasang–Kambang (1663–1742)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-KROONENBURG", "PL-BUNGO_PASANG", "PL-KAMBANG"], 1663, 1742, "DR 1663 L34833–34965; NA 7531_0444; GM X hlm. 656", "Jejaring selatan dari Bungo Pasang (1663) ke garnisun Kambang (1688) dan pos Kroonenburg di pedalaman Salido (1721–1742)."),
        ("EVD:NORTH_WEST_RANTAU_LUBUK_SINGKIL_SIAK", "Jejaring Pesisir Tengah–Utara–Rantau Timur (Lubuk Alung, Singkil, Kambang, Siak–Kuantan, 1685–1730)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LUBUK_ALUNG", "PL-SINGKIL", "PL-SIAK_KUANTAN", "PL-KAMBANG"], 1685, 1730, "CD III CDLXXXI; NA 7541_0318; NA 8501_0187–0189", "Keterhubungan jalur niaga dan mobilitas elite lokal antara Lubuk Alung (1730), Kambang (1688), Singkil (1710), dan Siak–Kuantan (1685–1713)."),
        # 4k. Transformasi Kepemimpinan Padang: Panglima → Regen (1665–1757)
        ("POL:MAGESAMPORNA_PADANG_1666", "Magesamporna (Datu Bandhara Padang Pertama, 1666)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1666, 1666, "NA 8505_0029 (fol. 21)", "Kakak/saudara Panglima Radja Orang Kaya Ketjil (suku Belij Messian) yang menerima gelar baru Datu Bandhara ketika dewan Padang diperluas menjadi 12 penghulu (1666)."),
        ("POL:ORANGKAYA_BASAAR_PALAWAN_1666", "Orangkaya Basaar & Radja Palawan (2 Penghulu Pro-Aceh Disingkirkan, 1666)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-ACEH"], 1666, 1666, "NA 8505_0028 (fol. 20)", "Dua penghulu lama Padang yang memihak Aceh dan disingkirkan beserta seluruh keturunannya dalam penataan 1666."),
        ("POL:RADJA_ALAM_I_EXILES_KAAP_1705", "Empat Pengikut Radja Alam I yang Dibuang ke de Kaap (Radja Manorssa, Nachoda Lela, Ponglou Moara, Radja Nangsatty, 1705)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA", "PL-KAAP"], 1705, 1705, "GM6 hlm. 360 (fol. 142r–143r)", "Empat elite pendukung Radja Alam I yang dibawa Wan Abdul Bagus ke Batavia dan dibuang ke Tanjung Harapan (de Kaap) pada 1705."),
        ("POL:BERBANGSA_MARAH_LAUT_BANDA_1713_1715", "Marah Laut & Berbangsa Diradja (Dibuang ke Pulau Edam & Banda / Kasteel Belgica, 1713–1715)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA", "PL-BANDA"], 1713, 1715, "NA 8504_0180–0186; NA 8505_0029–0030; GM7 hlm. 15, 69, 168", "Panglima Padang Marah Laut dan Penghulu Berbangsa Diradja yang dimakzulkan 1713 atas aduan 10 penghulu Padang, ditahan di Pulau Edam, lalu dibuang ke Banda dengan sengketa maandgeld di Kasteel Belgica."),
        ("POL:PANGLIMA_DIRADJA_PADANG_1725_1726", "Panglima Diradja Padang (Dikirim ke Batavia, 1725–1726)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA", "PL-PAUH"], 1725, 1726, "GM8 hlm. 16, 49–50", "Panglima Padang yang bersama Datu Bandhara dituduh mengadakan pertemuan rahasia malam hari dengan Pauh/Hadje lalu dikirim ke Batavia atas kesaksian 10 penghulu Padang."),
        ("POL:RADJA_JOAN_PADANG_1725_1726", "Radja Joan / Johan (Putra Datu Bandhara Padang, 1725–1726)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA"], 1725, 1726, "GM8 hlm. 16, 49; NA 8516_0170", "Putra Datu Bandhara Padang yang dikirim ke Batavia dan dimintakan pemulangannya oleh kelompok pemberontak pada 30 Desember 1726."),
        ("POL:MAGAT_SATTIA_RADJA_PADANG_1730", "Magat Sattia Radja (Penghulu Padang, 1730)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1730, 1730, "GM9 hlm. 78", "Diangkat sebagai penghulu Padang pada 13 Agustus 1730 berdasarkan kriteria 'de naaste en bequaamste'."),
        ("POL:SYOHOR_PADANG_1742", "Syohor (Penghulu Padang Pengganti Radja Dilhier, 1742)", "ACTOR", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1742, 1742, "GM10 hlm. 878", "Diangkat menggantikan almarhum Radja Dilhier sebagai 'de naaste en bequaamste' di tengah penguatan subsidi denda bagi para regent setia."),
        ("POL:RADJA_ALAM_II_PADANG_1744_1755", "Radja Alam II (Panglima / Hoofdregent Padang, 1744–1755)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1744, 1755, "GM11 hlm. 260; GM12 hlm. 549; NA 8557_0293", "Pemegang kursi Panglima Padang pertengahan abad XVIII (suku Belij Messian) yang mundur karena uzur pada 17 Maret 1755; dipisahkan dari Radja Alam I (1700–1705)."),
        ("POL:RADJA_MANGSOR_PADANG_1756_1757", "Radja Mangsor (Wackiel Bandhara & Panglima Padang, 1756–1757)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA"], 1755, 1758, "NA 8557_0294; NA 8558_0032; NA 8559_0016–0017; GM13 hlm. 151–152, 261", "Kandidat garis langsung raja yang sempat kalah oleh Radja Lingang (1755), lalu diangkat Nov 1756 dan disahkan Batavia 31 Des 1757; dipisahkan dari Radja Mangsor 1692/1717/Batang Kapas."),
        ("POL:MARAH_INDO_PADANG_1756_1757", "Marah Indo / Maro Hindo (Wackiel Bandhara Padang, 1756–1757)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1756, 1757, "NA 8559_0017; GM13 hlm. 151", "Regent Padang yang diangkat menjadi Wackiel Bandhara menggantikan Radja Mangsor pada November 1756 dan disahkan Batavia pada 31 Desember 1757."),
        ("POL:SOETAN_BASAR_PADANG_1762", "Soetan Basar (Bandhara → Panglima Padang, 1762)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1762, 1762, "NA 8569_0184", "Bandhara senior yang dipilih dari 12 penghulu menjadi Panglima Padang pada 15 Maret 1762 ('een der oudste Regenten ... bekwaam tot Comp: dienst') disertai Soetan Boengsoe sebagai Bandhara."),
        ("EXT:VOC_PADANG_REGENT_ARCHITECTS_1665_1758", "Arsitek Kelembagaan Padang VOC (Cauw, Verspreet, Schepmoes, Patras, Van Herzeele)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA", "PL-SALIDO"], 1665, 1758, "DR1665; NA 8498; NA 8508; NA 8557; GM13 hlm. 151, 261", "Jajaran komisaris, gezaghebber, dan commandeur VOC yang membentuk serta mengendalikan kursi Panglima–Regent Padang sejak pengusiran Aceh hingga sengketa overvaart 1758."),
        ("EVD:PADANG_CONSTITUTION_8_TO_12_1666", "Memori Konstitusi & Silsilah Suku 12 Penghulu Padang (1666–1716)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1666, 1716, "NA 8505_0028–0031 (fol. 20–23)", "Dokumentasi transisi 8 penghulu setara menjadi 1 Panglima Radja + 12 penghulu + Datu Bandhara serta silsilah suku (Belij Messian, Samague, Tanjang, Mandejling, Maleijo, Jamba, Mandelika)."),
        ("EVD:PADANG_RECOGNITIE_LEDGER_1667_1753", "Audit Keuangan Recognitie & Algemeene Geregtigheijt Padang (1667–1753)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-SALIDO"], 1667, 1753, "NA 8508_0050, 0085–0090 (fol. 42, 77–82); CD2 CCCXXX; CD4 DXCVII; GM12 hlm. 331", "Laporan Abraham Patras (27 Mar 1719) mengenai pembagian 1/3–2/3 sejak Reglemen Verspreet (1667), pelepasan salimoet (1698), dan kemerosotan penerimaan dari f 11.656 (1671/72) ke f 2.085 (1717/18) dan rds. 1.044,42 (1752/53)."),
        ("EVD:PADANG_1705_REFORM_DCXXXII", "Reformasi 1705, Kontrak Suksesi CD4 DCXXXII, & Pembuangan ke de Kaap", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA", "PL-KAAP", "PL-PAUH", "PL-XIII_KOTO"], 1705, 1705, "NA 8498_0015–0020 (hlm. 7–12); CD4 DCXXXII hlm. 238–241; GM6 hlm. 359–361", "Penghapusan dominasi Padang atas negeri tetangga, pemakzulan Radja Alam I, penguncian hak veto/penggantian VOC (13 Agu 1705), serta pembuangan 4 pengikut Radja Alam ke Tanjung Harapan (de Kaap)."),
        ("EVD:PADANG_MARAH_LAUT_BANDA_EXILE_1713_1715", "Pemakzulan Marah Laut & Berbangsa Diradja serta Pembuangan ke Banda (1713–1715)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA", "PL-BANDA"], 1713, 1715, "NA 8504_0180–0186 (fol. 172–176); GM7 hlm. 15, 69, 168", "Pengaduan 10 penghulu Padang atas pemerasan dan Land verraad, penahanan di Pulau Edam, dan pembuangan ke Banda (Kasteel Belgica) dengan sengketa maandgeld."),
        ("EVD:PADANG_1755_BEKWAAM_VS_NAASTE", "Doktrin 'De Bequaamste en Naaste' & Dilema Suksesi Padang (1730–1756)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1730, 1756, "NA 8549_0089; NA 8552_0083; NA 8557_0293–0295; NA 8558_0032; NA 8559_0016–0017; GM12 hlm. 549", "Penerapan kriteria kolonial 'paling cakap dan paling dekat' hingga benturan terbuka 1755 antara Radja Lingang (cakap, bukan darah raja) dan Radja Mangsor (garis langsung raja)."),
        ("EVD:PADANG_1757_OVERVAART_SUSTERS_SOON", "Hak Overvaart & Suksesi Matrilineal Susters Soon dengan Veto VOC (1757–1758)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA"], 1757, 1758, "GM13 hlm. 151–152, 261", "Perintah Batavia (31 Des 1757) agar jabatan Padang diwariskan kepada susters soon sepanjang tidak ada keberatan pejabat VOC, serta penolakan Benteng Padang mengembalikan hak overvaart pada 25 Feb 1758."),
        # 4l. Transformasi Kepemimpinan Salido, Painan, & Indrapura (1665–1759) & Pemisahan 5 Radja Alam
        ("POL:SOUTAN_TJAJA_LADING_PAINAN_1712", "Soutan Tjaja Lading (Hooft Regent in de Pijnang, 1712)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-PAINAN", "PL-SALIDO"], 1712, 1712, "NA 8503_0020, 0240", "Pengganti almarhum Sultan Samporna sebagai hoofdregent Painan berdasarkan permohonan bersama dan kedekatan garis kerabat (uijt hoofde de naaste)."),
        ("POL:RADJA_CARBOUW_PAINAN_BATAVIA_1743", "Radja Carbouw Painan (Dibuang ke Batavia, 1743–1744)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-PAINAN", "PL-PULAU_CINGKUK", "PL-BATAVIA"], 1743, 1744, "NA 8543_0152; NA 8544_0162", "Penghulu Painan yang dikirim ke Batavia atas pelanggaran berulang hingga menyisakan dua penghulu di Painan; dibedakan dari Sultan Samporna/Radja Carbouw abad ke-17."),
        ("POL:RADJA_ADIEL_KITJIK_SALIDO_1752", "Radja Adiel & Radja Kitjik (Kursi Penghulu Salido, 1752)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-SALIDO", "PL-PULAU_CINGKUK"], 1752, 1752, "NA 8553_0174", "Dua penghulu Salido yang kursinya lowong pada 1752 sehingga diisi dua calon cakap (bequame subjecten) di bawah pengawasan Pulau Cingkuk."),
        ("POL:DATOE_MOEDA_BANDAHARA_HITAM_SUNGAI_PAGU_1759", "Datoe Moeda, Bandahara Hitam, & Istri Radja Alam (Sungai Pagu, 1759)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-SALIDO", "PL-SUNGAI_PAGU"], 1759, 1759, "NA 8564_0133", "Elite Salido yang menetap di Sungai Pagu dan dimohonkan kepulangannya oleh Panglima Siri Nara bersama 8 penghulu Salido pada 1759."),
        ("POL:PONGLOE_RADJA_ALAM_PADANG_1716", "Pongloe Radja Alam (Suku Balaimansiang, Kemenakan Radja Adil, Padang, 1716)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-PADANG"], 1716, 1716, "NA 8505_0030", "Penghulu Padang satu suku (Balaimansiang) yang menggantikan mamaknya Radja Adil; terpisah dari Panglima Radja Alam I (wafat 1708)."),
        ("POL:PRINS_BAGENDA_RADJA_ALAM_PAGARUYUNG_1726", "Prins Bagenda Radja Alam (Utusan Resmi Yang Dipertuan Pagaruyung, 1726)", "ACTOR", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-PAGARUYUNG", "PL-PADANG"], 1726, 1726, "NA 8526_0080", "Utusan resmi Jang Depertuan Minangkabau di Benteng Padang; menjadi pembanding langsung untuk memisahkan garis Pagaruyung dari suku Balaimansiang Padang."),
        ("EVD:SALIDO_RECOGNITIE_NASTE_BEQUAAM_1719_1752", "Recognitie Padang–Salido (1719), Tambang 80 Rds (1720), & Kriteria Naaste en Bequaamste (1745–1752)", "EVENT_EVIDENCE", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-SALIDO", "PL-PADANG", "PL-PULAU_CINGKUK"], 1719, 1752, "NA 8508_0185; NA 8510_0030; NA 8546_0159; NA 8553_0174", "Penerimaan uang recognitie oleh panglima dan penghulu Padang–Salido (1719), kontrak tambang 80 rds (1720), serta pernyataan kriteria ganda paling dekat dan paling cakap di Salido."),
        ("EVD:INDRAPURA_20_MANTRI_CONTRACT_1749_1756", "Dewan 20 Mantri Indrapura (Denda 220 Rds 1749) & Renovasi Kontrak Selatan (1755–1756)", "EVENT_EVIDENCE", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-INDRAPURA", "PL-PADANG"], 1749, 1756, "NA 8550_0057; NA 8557_0308; CD6 L2591", "Pelaporan denda adat 220 rds oleh 18 mantri kepada Gezaghebber Padang dan pembaruan kontrak bersama seluruh vorsten en regenten dari Tarusan hingga Indrapura."),
    ]
    for k, lbl, kind, dom, tier, pids, y1, y2, loc_s, note in sparse_enrichment:
        doms = _domains_list(dom, pids)
        if k.startswith(("POL:MAGESAMPORNA", "POL:ORANGKAYA_BASAAR", "POL:RADJA_ALAM_I", "POL:BERBANGSA", "POL:PANGLIMA_DIRADJA", "POL:RADJA_JOAN", "POL:MAGAT_SATTIA", "POL:SYOHOR", "POL:RADJA_ALAM_II", "POL:RADJA_MANGSOR", "POL:MARAH_INDO", "POL:SOETAN_BASAR", "EXT:VOC_PADANG", "EVD:PADANG_")) and "PANGLIMA_REGEN" not in doms:
            doms.append("PANGLIMA_REGEN")
        add_node({
            "key": k,
            "kind": kind,
            "label": lbl,
            "domain": dom,
            "domains": doms,
            "epistemic_tier": tier,
            "identity_status": "EVIDENCE_LOCUS_VERIFIED" if kind == "EVENT_EVIDENCE" else "ARCHIVE_ACTOR_VERIFIED",
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "SPARSE_PLACE_ENRICHMENT",
            "source_locator": loc_s,
            "anti_conflation_note": note,
            "researcher_gloss": _attach_gloss(lbl, kind, glosses_v2),
        })
        for pl in pids:
            add_edge({
                "edge_id": f"SPR-{k}-{pl}",
                "source": k,
                "target": pl,
                "edge_kind": "EVIDENCE_PLACE_LINK" if kind == "EVENT_EVIDENCE" else "POLITY_OR_COUNCIL_ATTESTATION",
                "label": f"Bukti arsip ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")" if kind == "EVENT_EVIDENCE" else f"Atestasi ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")",
                "domain": dom,
                "domains": doms,
                "epistemic_tier": tier,
                "relation_status": "ARCHIVAL_ATTESTATION",
                "place_ids": [pl],
                "year_start": y1,
                "year_end": y2,
                "source_corpus": "SPARSE_PLACE_ENRICHMENT",
                "source_locator": loc_s,
                "quote": note,
                "anti_conflation_note": note,
                "is_identity_merge": False,
            })

    # Structural separation & coalition edges
    structural_edges = [
        ("STRUCT-PADANG1698-1", "COUNCIL:PADANG_1698_PANGLIMA_RADJA", "COUNCIL:PADANG_1698_RADJA_DILIER", "SYNCHRONIC_SEPARATION", "Terpisah dalam tanda tangan CD4 DXCVII (19 Jun 1698)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-6314"),
        ("STRUCT-PADANG1698-2", "COUNCIL:PADANG_1698_RADJA_DILIER", "COUNCIL:PADANG_1698_RADJA_DE_PADANG", "SYNCHRONIC_SEPARATION", "Terpisah dalam tanda tangan CD4 DXCVII (19 Jun 1698)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG"], 1698, 1698, "CD4.md L6305-6314"),
        ("STRUCT-PADANG1698-3", "COUNCIL:PADANG_1698_RADJA_DILIER", "COUNCIL:BAROS_1690_RADIA_DILHIER", "GEOGRAPHIC_SEPARATION", "Radja d'Ilier Padang terpisah geografis dari Radia d'Ilhier Baros (CD4 DXCIX L6597)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BAROS"], 1690, 1698, "CD4.md L6593-6597"),
        ("STRUCT-EIC-1686", "EIC:POTTS_BLOOME_1686", "PGY:PIAMAN_PARA_1686", "BOTTOM_UP_COALITION", "Aliansi Batang Kapas–Limo Kaum–EIC 1686 (BL IOR G/35/198 × NA 8492_0068)", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-BATANG_KAPAS", "PL-LIMO_KAUM"], 1686, 1687, "NA 8492_0068 & BL IOR G/35/198"),
        ("STRUCT-SALIDO-1682", "ENC:ACTOR:VOGEL", "ENC:ACTOR:HOFFMAN_ASSAIJEUR", "DUAL_ASSAYER_CONTROL", "Pencatatan ganda (dual-assayer verification) 1682–1683", "ENCLOSURE_SALIDO", "HTR_DIVERIFIKASI_PENELITI", ["PL-TAMBANG_SALIDO"], 1682, 1683, "NA 7964_0039/0041/0056"),
        ("STRUCT-SALIDO-1738", "ENC:ACTOR:BOLLMANN", "ENC:ACTOR:STIGEHUIJS", "AFSCHRIJVING_PROTOCOL", "Pemeriksaan medis & akta visum notarial (20 akta 1736–1737 -> tutup 1738)", "ENCLOSURE_SALIDO", "TRANSKRIPSI_PENELITI_DOCX", ["PL-TAMBANG_SALIDO"], 1736, 1738, "salida-1738.md L615-2119"),
        ("STRUCT-NORTH-PAUH-KT-1740", "POL:RADJA_POETI_1680", "POL:ABDUL_JALIL_1740", "PASISIA_RESISTANCE_CORRIDOR", "Kesinambungan resistensi koridor Pauh–Koto Tangah (1680 → 1740)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PAUH", "PL-KOTO_TANGAH", "PL-PADANG"], 1680, 1741, "CD3 p.230; linimasa_events.csv 1740"),
        ("STRUCT-NORTH-PARIAMAN-TIKU-1676", "PGY:BATIPUAH_1676", "POL:ORANGKAYA_BESAER_TIKU_1676", "RANTAU_NORTH_COAST_LINK", "Pertemuan poros darat Batipuah–Sungai Tarab dengan Tiku–Pariaman (1676)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-TIKU", "PL-PARIAMAN", "PL-BATIPUAH", "PL-SUNGAI_TARAB"], 1676, 1676, "GM IV L3224-3255"),
        ("STRUCT-AGAM-PRIAMAN-CORRIDOR", "POL:AGAM_REGENTEN_1682_1689", "POL:AGAM_POUNGLOUS_PRIAMAN_1694", "RANTAU_NORTH_COAST_LINK", "Koridor dagang & diplomasi Agam–Tiku–Pariaman (1682–1694)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-TIKU"], 1682, 1694, "GM IV hlm. 556–558; GM V; NA 1557_0860–0862"),
        ("STRUCT-AGAM-5NAGARI-1715", "POL:AGAM_POUNGLOUS_PRIAMAN_1694", "POL:AGAM_5_NAGARI_1714_1715", "RANTAU_NORTH_COAST_LINK", "Jalur penghulu Agam ke Pariaman hingga aksi 5 nagari Agam (1694–1715)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN", "PL-BATIPUAH"], 1694, 1715, "NA 1557_0860–0862; NA 8083_0425; NA 8377_0018"),
        ("STRUCT-NORTH-PASAMAN-AIRBANGIS-1767", "POL:RAJA_IBRAHIM_KINALI_PASAMAN", "POL:SULTHAN_LAWI_APY_1767", "PASISIA_UTARA_CORRIDOR", "Koridor otoritas Tiku–Kinali–Pasaman–Air Bangis (1666–1767)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-AIR_BANGIS", "PL-TIKU"], 1666, 1767, "CD6 p.301; linimasa_events.csv"),
        ("STRUCT-NORTH-NATAL-SINGKIL-BAROS", "POL:BAGINDA_MAHARADJA_NATAL_1760", "POL:REGENTEN_SINGKIL_1672_1707", "PASISIA_UTARA_CORRIDOR", "Jalur pantai utara Natal–Baros–Singkil (1672–1760)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NATAL", "PL-BAROS", "PL-SINGKIL"], 1672, 1760, "CD2-CD6"),
        ("STRUCT-ACEH-1636", "ACEH:ISKANDAR_MUDA_1607_1636", "ACEH:ISKANDAR_THANI_1636_1641", "ACEH_SUCCESSION_CASCADE", "Suksesi Iskandar Muda (27 Des 1636) ke Iskandar Thani", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH"], 1636, 1636, "Djajadiningrat L4928"),
        ("STRUCT-ACEH-1641", "ACEH:ISKANDAR_THANI_1636_1641", "ACEH:SULTANAH_SAFIATUDDIN_1641_1675", "ACEH_SUCCESSION_CASCADE", "Wafat Iskandar Thani (Feb 1641) → naiknya Sultanah Safiatuddin", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH"], 1641, 1641, "Djajadiningrat L5486–5501"),
        ("STRUCT-ACEH-OK-1641", "ACEH:SULTANAH_SAFIATUDDIN_1641_1675", "ACEH:ORANG_KAYA_COUNCIL_1641_1663", "ACEH_SUCCESSION_CASCADE", "Kebangkitan oligarki Orang Kaya & panglima daerah (1641–1663)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN"], 1641, 1663, "Djajadiningrat L5504; Lombard L5331"),
        ("STRUCT-ACEH-1657", "ACEH:ORANG_KAYA_COUNCIL_1641_1663", "ACEH:VOORST_RADJA_LEJLA_1656_1657", "ACEH_SUCCESSION_CASCADE", "Penyitaan f 120.000 (1656) & blokade Pantai Barat (1657)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-SALIDO", "PL-BATANG_KAPAS"], 1656, 1657, "CD2 L7369–7374; De Leeuw L581"),
        ("STRUCT-ACEH-1659", "ACEH:VOORST_RADJA_LEJLA_1656_1657", "ACEH:ENVOYS_1659_BORT_KEYSER", "ACEH_SUCCESSION_CASCADE", "Traktat Aceh 1659 membebankan 49.518 3/4 Real ke Pantai Barat", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-SALIDO", "PL-PARIAMAN", "PL-TIKU"], 1659, 1659, "CD2 L7353–7485"),
        ("STRUCT-ACEH-1660", "ACEH:ENVOYS_1659_BORT_KEYSER", "ACEH:GROENEWEGEN_COUTER_KETTING_1660_1663", "ACEH_SUCCESSION_CASCADE", "Penagihan utang 1660–1662 memicu ledakan menuju Traktat Painan 1663", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-PAINAN", "PL-SALIDO"], 1660, 1663, "De Leeuw L594–671"),
        ("STRUCT-TIMUR-1684", "PGY:RADJA_IBRAHIM_REMBAU_1677", "PGY:THOMAS_DIAS_BLANCO_1684", "RANTAU_TIMUR_CHAIN", "Dari perlawanan Rembau 1677 ke 2 blanco Pagaruyung Thomas Dias 1684", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-PAGARUYUNG"], 1684, 1684, "CD3 L9076; GM IV L33960"),
        ("STRUCT-JAMILAN-JAMBI-1708", "PGY:PUTRI_DJAMILAN_JAMBI_1708_1714", "PGY:TRIAD_BATANG_HARI_1708_1732", "RANTAU_TIMUR_CHAIN", "Jejaring Putri Djamilan di Jambi (1708–1714): utusan Braijan, Radja Ibrahim & lempeng perak 1711, serta surat ke Kiai Gede 1714", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-JAMBI"], 1708, 1714, "NA 8372_0169–0170; NA 8444_0317–0318; NA 8445_0189"),
        ("STRUCT-JAMILAN-PADANG-1714", "PGY:PUTRI_JAMILAN_BEVELBRIEF_1714", "PGY:PUTRI_DJAMILAN_SUKSESI_1717", "RANTAU_TIMUR_CHAIN", "Dari ko-penguasa Bevelbrief Padang–Lima Kaum (1714) hingga wafat Putri Jamilan tua & suksesi gelar ke putrinya (10 Nov 1717)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-PADANG"], 1714, 1717, "NA 8377_0156, 0171; NA 8506_0127"),
        ("STRUCT-JAMILAN-MALAKA-1717", "PGY:PUTRI_DJAMILAN_SUKSESI_1717", "PGY:PUTRI_DJAMILAN_1717", "RANTAU_TIMUR_CHAIN", "Kesinambungan gelar Jang Dipertuan Baginda Poetri Djamilan antara Pagaruyung–Padang (1717) & surat Malaka (20 Ags 1717)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-MALAKA", "PL-PADANG"], 1717, 1717, "NA 8506_0127; NA 8603_0088; GM VII L13565"),
        ("STRUCT-TIMUR-1718", "PGY:PUTRI_DJAMILAN_1717", "PGY:RADJA_KETJIL_SIAK_1718", "RANTAU_TIMUR_CHAIN", "Legitimasi Putri Djamilan & pengasuhan Radja Ketjil (1717–1718)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-PAGARUYUNG", "PL-SIAK_KUANTAN", "PL-MALAKA"], 1717, 1718, "GM VI L34360; GM VII L13565, L16247"),
        ("STRUCT-TIMUR-1756", "PGY:RADJA_KETJIL_SIAK_1718", "PGY:RADJA_ALAM_MAHOMET_SIAK_1756", "RANTAU_TIMUR_CHAIN", "Konflik penerus Radja Ketjil di Siak–Malaka (1746–1761)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-SIAK_KUANTAN", "PL-MALAKA"], 1746, 1761, "CD5 L18023; GM XIII L2289"),
        ("STRUCT-TIMUR-1758", "PGY:RADJA_ALAM_MAHOMET_SIAK_1756", "PGY:RADJA_HADIL_REMBAU_1758", "RANTAU_TIMUR_CHAIN", "Koalisi Bugis–Minangkabau–Rembau & kontrak Radja Hadil (1758–1779)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-SIAK_KUANTAN"], 1758, 1779, "GM XIII L12461; CD6 L8075"),
        ("STRUCT-TIMUR-1785", "PGY:RADJA_HADIL_REMBAU_1758", "PGY:SULTHAN_ACHMAT_REMBAU_1785", "RANTAU_TIMUR_CHAIN", "Wafat Radja Hadil (1779, tanpa raja) → Sulthan Achmat Ibeni Radja Baijang (1785)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-MALAKA", "PL-PAGARUYUNG"], 1779, 1785, "CD6 L17761, L23397"),
        ("STRUCT-JAMBI-1684-INDRAGIRI", "PGY:SOLTAN_PAGAROYONGH_1641", "PGY:INDRAGIRI_KUANTAN_CORRIDOR_1684_1709", "RANTAU_TIMUR_CHAIN", "Kesinambungan poros sungai Indragiri–Kuantan–Malaka (1641 → 1684–1709)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-INDERAGIRI", "PL-SIAK_KUANTAN", "PL-MALAKA"], 1684, 1709, "NA 8590_0180; NA 8064_0176; NA 8685_0012"),
        ("STRUCT-JAMBI-1708-TRIAD", "PGY:RADJA_PAGGER_OEDJONG_1663", "PGY:TRIAD_BATANG_HARI_1708_1732", "RANTAU_TIMUR_CHAIN", "Dari 4 subalterne regenten (1663) ke Triad Hulu Batang Hari (Siguntur Dharmasraya–Batoedjingi–Sitiung, 1708–1732)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-PAGARUYUNG", "PL-SIGUNTUR_DHARMASRAYA", "PL-SITIUNG"], 1708, 1732, "NA 7612_0404; NA 8372_0091; NA 8450_0087; NA 8459_0179"),
        ("STRUCT-SITIUNG-1645-INTERCEPT", "PGY:SOLTAN_PAGAROYONGH_1641", "PL-SITIUNG", "RANTAU_TIMUR_CHAIN", "1645: dorp sitijongh (Sitiung) mencegat surat Jambi ke radia pagger Oedjongh ('hun Heere') & mengalihkan lada ke Indragiri (GLOBALISE v2 inv. 1155)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SITIUNG", "PL-PAGARUYUNG", "PL-JAMBI", "PL-INDERAGIRI"], 1645, 1645, "GLOBALISE v2 inv. 1155 L3253-3267"),
        ("STRUCT-SIGUNTUR-DHARM-1723-SEAL", "PGY:TRIAD_BATANG_HARI_1708_1732", "PL-SIGUNTUR_DHARMASRAYA", "RANTAU_TIMUR_CHAIN", "1723: Cap bersama Baginda Ratoe (Siguntur Dharmasraya) & formula kaki Gunung Berapi hingga kuala Jambi (NA 8450_0087; Gallop 2015 Fig. 5)", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-SIGUNTUR_DHARMASRAYA", "PL-PAGARUYUNG", "PL-JAMBI"], 1723, 1726, "NA 8450_0087; GM VIII:47"),
        ("STRUCT-SIJUNJUNG-1716-DAREK", "PL-SIJUNJUNG", "PL-PAGARUYUNG", "RANTAU_TIMUR_CHAIN", "1714-1716: Koridor Sijunjung–Padang Sibusuk–Sumanik & memorandum dua kelarasan (Bodi Caniago & Koto Piliang, NA 8505_0025)", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-SIJUNJUNG", "PL-PAGARUYUNG", "PL-BUO_SUMPUR_KUDUS", "PL-LIMA_PULUH_KOTA"], 1714, 1716, "NA 8505_0025; NA 8377_0018"),
        ("STRUCT-BUO-SOMPOE-1740-TRIO", "PGY:JDP_SOMPOE_BOEO_JAMBI_1739_1742", "PL-BUO_SUMPUR_KUDUS", "RANTAU_TIMUR_CHAIN", "2 Feb 1740: Kesaksian Dato Melokang di Jambi atas 3 takhta Rajo Tigo Selo (paggerCoejong, sompoe, boeo) 44 tahun sebelum Marsden", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-BUO_SUMPUR_KUDUS", "PL-PAGARUYUNG", "PL-JAMBI", "PL-SIJUNJUNG"], 1740, 1740, "NA 8466_0176-0177"),
        ("STRUCT-LIMUN-1751-PALEMBANG", "PGY:BAGINDA_RADJA_ZULTHAN_JAMBI_1761_1764", "PL-LIMUN_TAMBESI", "RANTAU_TIMUR_CHAIN", "1726-1764: Poros tambang emas Limun–Tambesi (surat palsu Poetri Smelan 1726, Triad 1732, & surat Palembang ke 4 Kepala Tanah Datar 1751)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-LIMUN_TAMBESI", "PL-JAMBI", "PL-PAGARUYUNG", "PL-SIGUNTUR_DHARMASRAYA"], 1726, 1764, "GM VIII:47; NA 8459_0179; GM XII:107-108"),
        ("STRUCT-50KOTA-PATAPAHAN-SIAK", "PL-LIMA_PULUH_KOTA", "PL-SIAK_KUANTAN", "RANTAU_TIMUR_CHAIN", "1683-1785: Koridor rantau timur Lima Puluh Kota / Payakumbuh → Patapahan → Siak (memintas monopoli VOC Padang; A = +0,798)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-LIMA_PULUH_KOTA", "PL-SIAK_KUANTAN", "PL-PAGARUYUNG"], 1683, 1785, "GM V:227; NA 8505_0025; Westenenk 1918"),
        ("STRUCT-JAMBI-1711-JUJUHAN", "PGY:TRIAD_BATANG_HARI_1708_1732", "PGY:RADJA_JBRAHIM_JUJUHAN_1711", "RANTAU_TIMUR_CHAIN", "Utusan Radja Jbrahim & jaringan dagang Muara Jujuhan–Tabir–Kerinci (1711)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-KERINCI", "PL-SIGUNTUR_DHARMASRAYA"], 1711, 1711, "NA 8444_0303, 0360–0361"),
        ("STRUCT-JAMBI-1729-POETIJ", "PGY:TRIAD_BATANG_HARI_1708_1732", "PGY:BAGINDO_SIRI_ZULTHAN_POETIJ_1728_1730", "RANTAU_TIMUR_CHAIN", "Kasus penahanan Dato Poetij & diplomasi lada Bagindo Siri Zulthan dengan Triad Batang Hari (1728–1730)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-SIGUNTUR_DHARMASRAYA", "PL-SITIUNG"], 1728, 1730, "NA 8484_0071; NA 8485_0191; NA 8456_0111"),
        ("STRUCT-JAMBI-1740-SOMPOE", "PGY:POETRI_RENNO_BOULAKAN_1727", "PGY:JDP_SOMPOE_BOEO_JAMBI_1739_1742", "RANTAU_TIMUR_CHAIN", "Kehadiran dinasti Darek di Jambi: Poetri Renno Boulakan (1727) → Jan Dipertuan Sompoe & Rajo Tigo Selo (1739–1742)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PAGARUYUNG", "PL-JAMBI", "PL-BUO_SUMPUR_KUDUS"], 1727, 1742, "NA 8452_0013; NA 8466_0176–0177; NA 8468_0037"),
        ("STRUCT-JAMBI-1761-ZULTHAN", "PGY:JDP_SOMPOE_BOEO_JAMBI_1739_1742", "PGY:BAGINDA_RADJA_ZULTHAN_JAMBI_1761_1764", "RANTAU_TIMUR_CHAIN", "Kesinambungan pangeran Minangkabau & niaga emas Limun di Jambi hingga 1764", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-JAMBI", "PL-PAGARUYUNG", "PL-LIMUN_TAMBESI"], 1743, 1764, "NA 8409_0053; NA 8480_0022; NA 8481_0022"),
        ("STRUCT-AIR-HAJI-1692", "POL:RESIDENT_BOXEL_AIR_HAJI_1692", "POL:RADJA_PARAMPOAN_AIR_HAJI_1692", "MICRO_TRIGGER_ACTION", "Penggeledahan rumah Radja Parampoan di Air Haji oleh Resident Boxel (25 Apr 1692)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-PADANG"], 1692, 1692, "NA 8496_0077–0081"),
        ("STRUCT-SALIDO-HESSE-VOGEL", "ENC:ACTOR:HESSE_1682", "ENC:ACTOR:VOGEL", "DUAL_ASSAYER_CONTROL", "Kolaborasi pencatatan tambang Elias Hesse & Johann Wilhelm Vogel (1681–1682)", "ENCLOSURE_SALIDO", "HTR_DIVERIFIKASI_PENELITI", ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], 1681, 1682, "NA 7964_0055; bsb10468472.txt"),
        ("STRUCT-NIAS-SALIDO-1693", "POL:JOANNES_SAS_NIAS_1693", "ENC:ACTOR:NIAS_SLAVE_NETWORK_1671_1693", "SLAVE_VOYAGE_OR_CARGO", "Ekstensi 7 kontrak Nias 1693 untuk jalur budak & pangan ke Tambang Salido", "ENCLOSURE_SALIDO", "KORPUS_CETAK", ["PL-NIAS", "PL-TAMBANG_SALIDO"], 1693, 1693, "CD4 DIL–DLVI; HC-02"),
        ("STRUCT-TANCAS-ACEH-1639", "ACT:RADJA_TANCAS_1639_1648", "ACEH:ISKANDAR_THANI_1636_1641", "ACEH_SUCCESSION_CASCADE", "Pengampunan Radja Tancas oleh Sultan Iskandar Thani & persembahan cincin intan (1639)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-ACEH", "PL-PARIAMAN"], 1639, 1639, "GM II hlm. 3–4 (12 Jan 1639, L442–462)"),
        ("STRUCT-INDRAPURA-ACEH-1673", "EVD:INDRAPURA_ACEH_DYNASTY_1673", "ACEH:ISKANDAR_MUDA_1607_1636", "EVIDENCE_PLACE_LINK", "Kesaksian historis surat Indrapura 1673 atas relasi dinasti dengan Aceh sebelum & semasa Iskandar Muda", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-INDRAPURA", "PL-ACEH"], 1673, 1673, "DR1673 hlm. 158–164 (L8356–8419)"),
        ("STRUCT-AGAM-IBRAHIM-SISANTI-1683", "POL:RADJA_IBRAHIM_PRIAMAN_AGAM_1676_1694", "EXT:SISANTI_MAKASSAR_1683_1691", "RANTAU_NORTH_COAST_LINK", "Pelarian bersama Radja Ibrahim dan Maccassaarsen Sisanti ke pegunungan pedalaman (1683)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-AGAM", "PL-PARIAMAN"], 1683, 1683, "GM4 L24824–24829"),
        ("STRUCT-AGAM-BECOPIA-ACEH-1687", "POL:SULTHAN_BECOPIA_XII_KOTO_1683_1687", "EXT:ACEH_PAAP_SLAVE_CORRIDOR_1686_1736", "RANTAU_NORTH_COAST_LINK", "Jalur penjualan tawanan oleh Sulthan Becopia kepada pelayar Aceh di tengah blokade garam Agam (1686–1687)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-ACEH", "PL-PARIAMAN"], 1686, 1687, "NA 8492_0087, 0100"),
        ("STRUCT-AGAM-SIRINARRA-VOC-1694", "POL:DATO_SIRINARRA_MAHOROM_AGAM_1694", "EXT:VOC_AGAM_MEDIATORS_1687_1727", "RANTAU_NORTH_COAST_LINK", "Diplomasi beras & hadiah kain antara utusan Agam Mahorom dan Boekhouder Steur di Pariaman (1694)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-PARIAMAN"], 1694, 1694, "NA 1557_0860–0862"),
        ("STRUCT-AGAM-5NAGARI-SIJOENJANG-1714", "POL:AGAM_5_NAGARI_1714_1715", "POL:RADJA_SIJOENJANG_TIJOEN_1714", "PASISIA_RESISTANCE_CORRIDOR", "Perlawanan 5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) atas Radja Sijoenjang (1714)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-BATIPUAH", "PL-PARIAMAN"], 1714, 1714, "NA 8377_0018–0019; NA 8083_0425"),
        ("STRUCT-AGAM-MACOETA-SEP-1726", "POL:RADJA_MACOTA_VII_KOTO_1682_1683", "POL:RADJA_MACOETA_VII_KOTO_1726_1733", "GEOGRAPHIC_SEPARATION", "Pemisahan kronologis pemegang gelar Radja Macota VII Koto (1682–1683 vs 1726–1733); tidak digabung lintas generasi", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PARIAMAN", "PL-AGAM"], 1682, 1733, "GM4 L24824 × NA 8518_0238 × NA 8528_0485"),
        ("STRUCT-AGAM-ATCHIN-PAAP-1736", "EXT:ACEH_PAAP_SLAVE_CORRIDOR_1686_1736", "POL:RADJA_ANGE_SALOEBOE_AGAM_1733_1742", "RANTAU_NORTH_COAST_LINK", "Tekanan 200 orang pegunungan Agam–IX Koto di bawah Atchinsen Paap terhadap wilayah Ragia Ange di VII Koto (1736)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-ACEH", "PL-PARIAMAN"], 1736, 1736, "NA 8531_0113, 0196"),
        ("STRUCT-AGAM-DANAU-BUGIS-1759", "POL:BANDHARA_RADJA_DANAU_AGAM_1759", "EXT:BUGIS_GARRISON_AGAM_1715_1759", "PASISIA_UTARA_CORRIDOR", "Bentrok koalisi Bandhara Radja (Danau & Agam) dengan 20 serdadu Bugis Willem van Lier di pos Tiku (Mei 1759)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-DANAU", "PL-TIKU", "PL-PARIAMAN"], 1759, 1759, "NA 8564_0113"),
        ("STRUCT-BATIPUAH-NANG-GADANG-1711", "POL:BATIPUAH_4_HOOFDREGENTEN_1686_1713", "POL:BATIPUAH_14_REGENTEN_1712", "RANTAU_NORTH_COAST_LINK", "Kesinambungan 4 hoofdregenten Batipuah (1686–1713) dengan majelis 7+7 regent Batipuah Bawah & Atas (1712)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-IX_KOTO"], 1686, 1713, "NA 8502_0218, 0278; NA 8503_0339; NA 8504_0106"),
        ("STRUCT-BATIPUAH-VIIKOTO-KIN-1712", "POL:RADJA_BATIPOE_MACOUTA_1712_1713", "POL:RADJA_MACOETA_VII_KOTO_1726_1733", "RANTAU_NORTH_COAST_LINK", "Hubungan saudara (broeder) antara Radja Batipoe dan kepala VII Koto Radja Macouta (NA 8503_0357, 1712)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-BATIPUAH", "PL-VII_KOTO", "PL-PARIAMAN"], 1712, 1727, "NA 8503_0357, 0376"),
        ("STRUCT-AGAM-5HEADS-VKOTO-1714", "POL:AGAM_5_NAGARI_HEADS_1714", "POL:SOUTAN_JBRAHIM_V_KOTO_1714", "RANTAU_NORTH_COAST_LINK", "Permohonan aliansi 5 Kepala Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) dengan Soutan Jbrahim (V Koto, Apr 1714)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-AGAM", "PL-V_KOTO", "PL-PARIAMAN"], 1714, 1714, "NA 8377_0153–0154"),
        ("STRUCT-AKKAT-5SOEKOE-1757", "POL:RADJA_AKKAT_5_SOEKOE_1757", "POL:RADJA_ANGE_SALOEBOE_AGAM_1733_1742", "PASISIA_RESISTANCE_CORRIDOR", "Keterkaitan Radja Akkat (kandidat bacaan Raja Adat) & 5 penghulu suku di koridor Pakandangan–VIII Koto–VII Koto (NA 8553)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-VII_KOTO", "PL-IX_KOTO", "PL-PARIAMAN"], 1733, 1757, "NA 8553_0209–0210, 0214, 0451"),
        ("STRUCT-SURUASO-SONGITARAP-1707", "POL:HUIJSEN_SOUROUASSA_SONGITARAP_1707", "POL:DATO_BHANDARA_PRIANGAN_1715", "RANTAU_NORTH_COAST_LINK", "Kesinambungan delegasi Rumah Suruaso dan Sungai Tarab (1707) hingga hadirnya Dato Bandhara Pariangan (1715)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG"], 1707, 1715, "NA 7936_0012; NA 8083_0415"),
        ("STRUCT-LIMOKAUM-BATIPUAH-1743", "POL:MENTRIE_CADSA_BATIPOE_LIMOKAUM_1743", "POL:BANDHARA_SONGJ_TRAP_1715_1743", "PASISIA_RESISTANCE_CORRIDOR", "Utusan gabungan Batipuah–Limo Kaum (1743) di tengah ketegangan terhadap Bandhara Sungai Tarab", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LIMO_KAUM", "PL-BATIPUAH", "PL-SUNGAI_TARAB"], 1743, 1743, "NA 8545_0131"),
        ("STRUCT-KERINCI-MANJUTO-1668-1709", "POL:12_DEPAUS_CORINCIEN_1668", "POL:SOETA_WIEDJAJA_KRYNTJE_EIC_1709", "RANTAU_NORTH_COAST_LINK", "Pergeseran orientasi niaga Kerinci dari kontrak Manjuta (1668) menuju orbit EIC Bengkulu via Soeta Wiedjaja (1709)", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-KERINCI", "PL-MANJUTO", "PL-SILEBAR"], 1668, 1709, "CD2 hlm. 410–411; GM6 hlm. 579"),
        ("STRUCT-SINGKIL-BAROS-ACEH-1693-1710", "POL:RADJA_MINUASSA_SINCKEL_1693", "POL:RADJA_SITTIA_PANGSOR_CHINCOL_1710", "PASISIA_UTARA_CORRIDOR", "Dinamika Singkil–Baros–Aceh dari diplomasi keluarga Radja d'Houlou (1693) hingga pengutusan keluarga Pangsor (1710)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SINGKIL", "PL-BAROS", "PL-ACEH"], 1693, 1710, "CD4 hlm. 274; NA 7536_0150"),
        ("STRUCT-PASAMAN-EIC-1693-1767", "POL:REGENTEN_PASSAMAN_CONTRACT_1693", "POL:KONINGEN_PASSAMANG_KINALI_1765", "PASISIA_UTARA_CORRIDOR", "Koridor Pasaman–Kinali dari kontrak 1693 hingga persaingan VOC–EIC 1765–1767", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PASAMAN", "PL-NATAL", "PL-AIR_BANGIS"], 1693, 1767, "NA 8364_0360; NA 7654_0173; CD6 L12402"),
        ("STRUCT-LUBUKALUNG-ULAKAN-1730", "POL:BANDHARA_MOEDA_SINTOE_LOUBOUALONG_1730", "POL:RADJA_BATIPOE_MACOUTA_1712_1713", "RANTAU_NORTH_COAST_LINK", "Keterlibatan 9 penghulu Batipuah bersama Bandhara Moeda & Ulakan membebaskan Sintuk–Lubuk Alung (1730)", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-LUBUK_ALUNG", "PL-ULAKAN", "PL-BATIPUAH"], 1712, 1730, "NA 8501_0187"),
        ("STRUCT-PADANG-EXILE-KAAP-1705", "POL:RADJA_ALAM_I_EXILES_KAAP_1705", "PL-KAAP", "EXILE_TRANSFER", "Pembuangan 4 pengikut Radja Alam I (Radja Manorssa, Nachoda Lela, Ponglou Moara, Radja Nangsatty) ke de Kaap (1705)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA", "PL-KAAP"], 1705, 1705, "GM6 hlm. 360"),
        ("STRUCT-PADANG-EXILE-BANDA-1714", "POL:BERBANGSA_MARAH_LAUT_BANDA_1713_1715", "PL-BANDA", "EXILE_TRANSFER", "Pembuangan Panglima Marah Laut & Penghulu Berbangsa Diradja dari Pulau Edam Batavia ke Banda / Kasteel Belgica (1714–1715)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-BATAVIA", "PL-BANDA"], 1713, 1715, "NA 8504_0180–0186; GM7 hlm. 69, 168"),
        ("STRUCT-PADANG-EXILE-BATAVIA-1726", "POL:PANGLIMA_DIRADJA_PADANG_1725_1726", "PL-BATAVIA", "EXILE_TRANSFER", "Pengiriman Panglima Diradja, Datu Bandhara, & Radja Joan dari Padang ke Batavia (1725–1726)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PADANG", "PL-BATAVIA"], 1725, 1726, "GM8 hlm. 49–50; NA 8516_0170"),
        ("STRUCT-PADANG-SEP-RADJA-ALAM", "EVD:PADANG_1705_REFORM_DCXXXII", "POL:RADJA_ALAM_II_PADANG_1744_1755", "GEOGRAPHIC_SEPARATION", "Pemisahan kronologis Radja Alam I (Panglima 1700–1705) dan Radja Alam II (Panglima 1744–1755); tidak digabung lintas generasi", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1700, 1755, "GM6 hlm. 125, 359 × GM11 hlm. 260 × NA 8557_0293"),
        ("STRUCT-PADANG-SEP-RADJA-MANGSOR", "EVD:PADANG_1755_BEKWAAM_VS_NAASTE", "POL:RADJA_MANGSOR_PADANG_1756_1757", "GEOGRAPHIC_SEPARATION", "Pemisahan Radja Mangsor Panglima Padang (1756–1757) dari Radja Mangsor 1692 (Indrapura), 1717 (Manjuto), dan 1755 (Batang Kapas)", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG"], 1755, 1758, "NA 8557_0294 × NA 8559_0016–0017 × GM13 hlm. 151"),
        ("STRUCT-RADJA-ALAM-PAGARUYUNG-SEP", "POL:PRINS_BAGENDA_RADJA_ALAM_PAGARUYUNG_1726", "POL:PONGLOE_RADJA_ALAM_PADANG_1716", "GEOGRAPHIC_SEPARATION", "Pemisahan Prins Bagenda Radja Alam (utusan Yang Dipertuan Pagaruyung, NA 8526_0080) dari garis Balaimansiang Padang (NA 8505_0029–0030)", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-PAGARUYUNG", "PL-PADANG"], 1716, 1726, "NA 8505_0029–0030 × NA 8526_0080"),
        ("STRUCT-SALIDO-SUNGAI-PAGU-1759", "POL:DATOE_MOEDA_BANDAHARA_HITAM_SUNGAI_PAGU_1759", "PL-SALIDO", "EXILE_TRANSFER", "Permohonan Panglima Siri Nara dan 8 penghulu Salido atas kepulangan Datoe Moeda, Bandahara Hitam, dan istri Radja Alam dari Sungai Pagu (1759)", "PANGLIMA_REGEN", "HTR_DIVERIFIKASI_PENELITI", ["PL-SALIDO", "PL-SUNGAI_PAGU"], 1759, 1759, "NA 8564_0133"),
    ]
    for eid, s, t, ek, lbl, dom, tier, pids, y1, y2, loc_s in structural_edges:
        add_edge({
            "edge_id": eid,
            "source": s,
            "target": t,
            "edge_kind": ek,
            "label": lbl,
            "domain": dom,
            "epistemic_tier": tier,
            "relation_status": "ARCHIVAL_ATTESTATION",
            "place_ids": pids,
            "year_start": y1,
            "year_end": y2,
            "source_corpus": "PASISIA_PAGARUYUNG" if dom != "ENCLOSURE_SALIDO" else "ENCLOSURE_SALIDO",
            "source_locator": loc_s,
            "quote": lbl,
            "anti_conflation_note": lbl,
            "is_identity_merge": False,
        })

    # Ensure every ACTOR / COUNCIL_OFFICE node has a direct link to every place in its place_ids
    # (fixes e.g. ACT-CAND-000057/61/65 on PL-INDRAPURA that were linked only to other actors)
    direct_pair_set = set()
    for e in edges:
        direct_pair_set.add((e["source"], e["target"]))
        direct_pair_set.add((e["target"], e["source"]))
    for nkey, nd in list(nodes.items()):
        if nd.get("kind") not in ("ACTOR", "COUNCIL_OFFICE"):
            continue
        for pid in nd.get("place_ids") or []:
            if pid in place_by_id and (nkey, pid) not in direct_pair_set:
                add_edge({
                    "edge_id": f"LINK-PL-{nkey}-{pid}",
                    "source": nkey,
                    "target": pid,
                    "edge_kind": "PLACE_CONTEXT_ATTESTATION",
                    "label": f"Keterkaitan wilayah ({nd['year_start']}–{nd['year_end']})",
                    "domain": nd["domain"],
                    "domains": nd.get("domains") or [nd["domain"]],
                    "epistemic_tier": nd["epistemic_tier"],
                    "relation_status": "CO_OCCURRENCE_ONLY",
                    "place_ids": [pid],
                    "year_start": nd["year_start"],
                    "year_end": nd["year_end"],
                    "source_corpus": "G6_PLACE_LINK" if nd["source_corpus"] == "G6" else nd["source_corpus"],
                    "source_locator": nd.get("source_locator", ""),
                    "quote": nd.get("quote") or nd.get("label", ""),
                    "anti_conflation_note": "Sisi keterkaitan wilayah langsung dari daftar tempat simpul (bukan penyatuan identitas).",
                    "is_identity_merge": False,
                })
                direct_pair_set.add((nkey, pid))
                direct_pair_set.add((pid, nkey))

    # Propagate edge domains to direct spoke edges and actor node.domains
    # + close any domain-filtered BFS islands across all places & domains.
    spoke_by_pair: dict[tuple[str, str], dict] = {}
    for e in edges:
        s, t = e["source"], e["target"]
        sn, tn = nodes.get(s), nodes.get(t)
        if not sn or not tn:
            continue
        if sn["kind"] == "PLACE" and tn["kind"] in ("ACTOR", "COUNCIL_OFFICE"):
            spoke_by_pair.setdefault((t, s), e)
        elif tn["kind"] == "PLACE" and sn["kind"] in ("ACTOR", "COUNCIL_OFFICE"):
            spoke_by_pair.setdefault((s, t), e)

    def _ensure_spoke(ak: str, pid: str, dom_list: list[str], src_edge: dict | None = None) -> None:
        nd = nodes.get(ak)
        if not nd or nd.get("kind") not in ("ACTOR", "COUNCIL_OFFICE") or pid not in place_by_id:
            return
        nd_doms = list(nd.get("domains") or ([nd["domain"]] if nd.get("domain") else []))
        for d in dom_list:
            if d not in nd_doms:
                nd_doms.append(d)
        nd["domains"] = nd_doms
        sp = spoke_by_pair.get((ak, pid))
        if sp is not None:
            sp_doms = list(sp.get("domains") or ([sp["domain"]] if sp.get("domain") else []))
            for d in dom_list:
                if d not in sp_doms:
                    sp_doms.append(d)
            sp["domains"] = sp_doms
        else:
            ref = src_edge or nd
            sp_new = {
                "edge_id": f"LINK-PL-{ak}-{pid}",
                "source": ak,
                "target": pid,
                "edge_kind": "PLACE_CONTEXT_ATTESTATION",
                "label": f"Keterkaitan wilayah ({ref.get('year_start', nd['year_start'])}–{ref.get('year_end', nd['year_end'])})",
                "domain": dom_list[0],
                "domains": list(dict.fromkeys(dom_list)),
                "epistemic_tier": ref.get("epistemic_tier", nd["epistemic_tier"]),
                "relation_status": "CO_OCCURRENCE_ONLY",
                "place_ids": [pid],
                "year_start": ref.get("year_start", nd["year_start"]),
                "year_end": ref.get("year_end", nd["year_end"]),
                "source_corpus": ref.get("source_corpus", nd["source_corpus"]),
                "source_locator": ref.get("source_locator", nd.get("source_locator", "")),
                "quote": ref.get("quote") or nd.get("label", ""),
                "anti_conflation_note": "Sisi keterkaitan wilayah untuk menjaga keterhubungan subgraf lintas domain.",
                "is_identity_merge": False,
            }
            add_edge(sp_new)
            spoke_by_pair[(ak, pid)] = sp_new

    for e in list(edges):
        sn = nodes.get(e["source"])
        tn = nodes.get(e["target"])
        if not sn or not tn:
            continue
        if sn.get("is_evidence_node") or tn.get("is_evidence_node"):
            continue
        edoms = list(e.get("domains") or ([e["domain"]] if e.get("domain") else []))
        epids = list(e.get("place_ids") or [])
        for ak, nd in ((e["source"], sn), (e["target"], tn)):
            if nd["kind"] not in ("ACTOR", "COUNCIL_OFFICE"):
                continue
            for pid in epids:
                if pid in (nd.get("place_ids") or []):
                    _ensure_spoke(ak, pid, edoms, e)

    # Guarantee 0 BFS-disconnected non-evidence actors for every (place, domain)
    for dom in ("ALL", "PAINAN_PASISIA", "ENCLOSURE_SALIDO", "PAGARUYUNG_RANTAU", "G6_BASELINE"):
        for pl in places:
            pid = pl["place_id"]
            adj_map: dict[str, set[str]] = defaultdict(set)
            vis_actors: dict[str, dict] = {}
            for e in edges:
                sn, tn = nodes.get(e["source"]), nodes.get(e["target"])
                if not sn or not tn or sn.get("is_evidence_node") or tn.get("is_evidence_node"):
                    continue
                edoms = e.get("domains") or ([e["domain"]] if e.get("domain") else [])
                if dom != "ALL" and dom not in edoms:
                    continue
                ep = e.get("place_ids") or []
                if pid not in ep and e["source"] != pid and e["target"] != pid:
                    continue
                adj_map[e["source"]].add(e["target"])
                adj_map[e["target"]].add(e["source"])
                for epk, nd in ((e["source"], sn), (e["target"], tn)):
                    if nd["kind"] in ("ACTOR", "COUNCIL_OFFICE"):
                        vis_actors[epk] = e
            if not vis_actors:
                continue
            seen_bfs = {pid}
            q_bfs = deque([pid])
            while q_bfs:
                cur = q_bfs.popleft()
                for nxt in adj_map.get(cur, ()):
                    if nxt not in seen_bfs:
                        seen_bfs.add(nxt)
                        q_bfs.append(nxt)
            for ak, ref_edge in list(vis_actors.items()):
                if ak not in seen_bfs:
                    _ensure_spoke(ak, pid, [dom if dom != "ALL" else nodes[ak]["domain"]], ref_edge)

    # Recompute place counts & integrity checks
    node_list = list(nodes.values())
    for nd in node_list:
        g_val, r_val, to_val = _classify_node_dh_attributes(nd)
        nd["gender"] = g_val
        nd["role_category"] = r_val
        nd["term_origin"] = to_val
    for e in edges:
        is_dir, dir_basis = _classify_edge_direction(e)
        e["directed"] = is_dir
        e["direction_basis"] = dir_basis
    node_key_set = set(nodes.keys())
    for pid, pnode in [(k, v) for k, v in nodes.items() if v["kind"] == "PLACE"]:
        rel_n = sum(1 for n in node_list if n["kind"] != "PLACE" and pid in (n.get("place_ids") or []))
        rel_e = sum(1 for e in edges if pid in (e.get("place_ids") or []) or e["source"] == pid or e["target"] == pid)
        pnode["connected_node_count"] = rel_n
        pnode["connected_edge_count"] = rel_e
        place_by_id[pid]["connected_node_count"] = rel_n
        place_by_id[pid]["connected_edge_count"] = rel_e

    orphans = [n["key"] for n in node_list if n["kind"] != "PLACE" and not n.get("place_ids")]
    dangling_active = [e["edge_id"] for e in edges if e["source"] not in node_key_set or e["target"] not in node_key_set]
    dangling_audit = [e["edge_id"] for e in g6_audit_edges if e["source"] not in node_key_set or e["target"] not in node_key_set]
    empty_places = [p["place_id"] for p in places if p["connected_node_count"] == 0 and p["connected_edge_count"] == 0]

    # Timeline (1600–1785) covering all domains
    timeline = [
        {"id": "TL-1600-MONANCABO", "year": 1600, "date_label": "1600–1632", "title": "Fase Pra-Pagaruyung (Monancabo / Manincabo): sumber awal Portugis (1512+) & VOC memakai nama kolektif Monancabo/Manincabo dengan 0 kemunculan toponim Pagaruyung", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-PADANG", "PL-PARIAMAN", "PL-ACEH"], "locator": "DR1624–1634; CD I; audit-sultan-alif L41–52"},
        {"id": "TL-1600", "year": 1600, "date_label": "1600–1637", "title": "Kontrak lada awal VOC–Aceh & hegemoni Iskandar Muda atas pantai barat", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG"], "locator": "CD I"},
        {"id": "TL-1615-ACEH-JAMES", "year": 1615, "date_label": "1615 (1024 H)", "title": "Surat Emas Sultan Iskandar Muda ke Raja James I: klaim diplomatik Aceh atas Barus–Pasaman–Tiku–Pariaman–Salido–Indrapura–Silebar tanpa menyebut Pagaruyung", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-PAGARUYUNG", "PL-BAROS", "PL-TIKU", "PL-PARIAMAN", "PL-INDRAPURA", "PL-SILEBAR"], "locator": "MS. Laud Or. b. I (R); biostor-176520.md L1215–1240"},
        {"id": "TL-1636", "year": 1636, "date_label": "27 Des 1636 – Feb 1641", "title": "Wafat Iskandar Muda (1636) & Iskandar Thani (1641): kebangkitan oligarki orang kaya era Sultanah Safiyat al-Din (Djajadiningrat; Lombard)", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG"], "locator": "Djajadiningrat L4928, L5486–5506; Lombard L5331–5360"},
        {"id": "TL-1639-TANCAS", "year": 1639, "date_label": "12 Jan 1639", "title": "Radja Tancas diampuni Sultan Iskandar Thani & memesan cincin intan lewat piutang VOC (2.100 real & 90 bahar lada)", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-PARIAMAN"], "locator": "GM II hlm. 3–4 (L442–462)"},
        {"id": "TL-1641", "year": 1641, "date_label": "10 Mei 1641", "title": "Penyebutan perdana 'Soltan Pagaroyongh' dalam korpus VOC melalui Inderagiri (Rantau Timur) dengan ungkapan 'Batavia is Pagaroyongh ende Pagaroyongh is Batavia'", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-INDERAGIRI", "PL-PAGARUYUNG", "PL-BATAVIA"], "locator": "DR1640–1641 L15092–15115"},
        {"id": "TL-1645-SITIJONGH", "year": 1645, "date_label": "1645", "title": "Sitiung (dorp sitijongh) mencegat surat Pangeran Jambi kepada radia pagger Oedjongh ('hun Heere') dan mengalihkan arus lada ke Indragiri", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-SITIUNG", "PL-PAGARUYUNG", "PL-JAMBI", "PL-INDERAGIRI"], "locator": "GLOBALISE v2 inv. 1155 L3253–3267"},
        {"id": "TL-1716-SIJUNJUNG-ADAT", "year": 1716, "date_label": "Ult. Jan 1716", "title": "Memorandum adat dua kelarasan (Stam tzjniago & Katommogongon) mencatat Sijunjung/Padang Sibusuk, Sumanik, Payakumbuh, Suruaso, & Sungai Tarap", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SIJUNJUNG", "PL-LIMA_PULUH_KOTA", "PL-PAGARUYUNG", "PL-SURUASO", "PL-SUNGAI_TARAB"], "locator": "NA 8505_0025 (scan IIIF diperiksa)"},
        {"id": "TL-1740-RAJO-TIGO-SELO", "year": 1740, "date_label": "2 Feb 1740", "title": "Kesaksian Dato Melokang di Jambi tentang 3 takhta Rajo Tigo Selo (paggerCoejong, sompoe, boeo) 44 tahun sebelum Marsden", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-BUO_SUMPUR_KUDUS", "PL-PAGARUYUNG", "PL-JAMBI", "PL-SIJUNJUNG"], "locator": "NA 8466_0176–0177 (scan IIIF diperiksa)"},
        {"id": "TL-1751-LIMUN-PALEMBANG", "year": 1751, "date_label": "1751", "title": "Sultan Palembang menyurati 4 Kepala Tanah Datar untuk mengikat distrik emas Limun (hulu Jambi) langsung tanpa melalui Padang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-LIMUN_TAMBESI", "PL-PAGARUYUNG", "PL-JAMBI", "PL-SIGUNTUR_DHARMASRAYA"], "locator": "GM XII hlm. 107–108 (L4984–4989)"},
        {"id": "TL-1779-1789-SURUASO-PADANG", "year": 1788, "date_label": "1779–1789", "title": "Utusan tahunan Huijzen Soeroeasse & Songetrap menjadi saksi kontrak bersumpah Al-Qur'an bersama Panglima & Penghulu Padang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG"], "locator": "GLOBALISE v2 inv. 8303, 3583, 3908"},
        {"id": "TL-1648-TANCAS", "year": 1648, "date_label": "Mar 1648", "title": "Surat Radja Tanckas ke Batavia menagih 28 bahar lada Padang–Pulau Cingkuk lewat jung Pariaman", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PARIAMAN", "PL-PADANG", "PL-PULAU_CINGKUK"], "locator": "DR1647–1648 hlm. 42–44 (L2645–2745)"},
        {"id": "TL-1659", "year": 1659, "date_label": "20 Jun / 5 Okt 1659", "title": "Traktat VOC–Sultanah Aceh pasca-Perang Perak (beban ganti rugi 49.518 Real di Pantai Barat → loji Padang 1660 & ledakan 1660–1663)", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-SALIDO", "PL-PARIAMAN", "PL-TIKU", "PL-PADANG"], "locator": "CD II L7353–7485; De Leeuw L476–635"},
        {"id": "TL-1663-PAGGER-OEDJONG", "year": 1663, "date_label": "17 Mei 1663", "title": "Laporan Evert Michiels dari Jambi mencatat Radja Pagger Oedjong beserta 4 subalterne regenten di hulu Tanjung–Kumang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-JAMBI"], "locator": "DR1663 L9977–9985; pendamping HTR NA 7612_0404"},
        {"id": "TL-1663", "year": 1663, "date_label": "6 Jul 1663", "title": "Traktat Painan (Jan van Groenewegen): koalisi pesisir anti-Aceh tanpa gelar Stadhouder maupun klaim Baros–Silebar; di timur muncul 'Radja Pagger Oedjong' via Jambi", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAINAN", "PL-PADANG", "PL-TIKU", "PL-INDRAPURA", "PL-JAMBI"], "locator": "CD II hlm. 251 (L11785–11950); DR1663 L9977; NA 7612_0404"},
        {"id": "TL-1667", "year": 1667, "date_label": "Feb & 25 Jul 1667", "title": "Kelahiran fiksi hukum Stadhouder VOC di era Jacob Pits (Bintara radja / Panglima Tsjaja Radja) atas nama Coning der Westerstranden", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-SALIDO", "PL-PADANG", "PL-PULAU_CINGKUK", "PL-PAGARUYUNG"], "locator": "GM III L34021–34022; CD II CCCXVI L16840–16913"},
        {"id": "TL-1669-BUNGA-SETANGKAI", "year": 1669, "date_label": "26 Sep 1076 H / 19 Mar 1669", "title": "Surat Siry Sulthan Agmettha ditulis di takhta 'een bondel bloemkens' (Bunga Setangkai) yang menegaskan Jacob Pits sebagai wakil pesisir", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-SUNGAI_TARAB", "PL-PADANG"], "locator": "DR1668–1669 L14166–14203"},
        {"id": "TL-1673-INDRAPURA-ACEH", "year": 1673, "date_label": "20 Jun 1673", "title": "Surat historis Sultan Muhammad Syah Indrapura mengurai pertalian dinasti Indrapura–Aceh serta asal-usul Sri Nara & Panglima Radja", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-INDRAPURA", "PL-ACEH", "PL-SALIDO", "PL-SUNGAI_PAGU", "PL-PADANG"], "locator": "DR1673 hlm. 158–164 (L8140–8435)"},
        {"id": "TL-1674", "year": 1674, "date_label": "17 Nov 1674", "title": "Wafatnya Kaisar Minangkabau Agmetchia memecah pedalaman ke de buytenkant vs de binnenkant (6 tahun sebelum '1680' Marsden)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-BATIPUAH"], "locator": "GM III: 943–944; GM IV L567–593"},
        {"id": "TL-1679", "year": 1679, "date_label": "5 Jun 1679", "title": "Zulthan Califatoela dari hulu Batang Hari mengutus duta lewat Jambi menagih uang tahunan; ditolak Batavia", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-JAMBI", "PL-BATAVIA"], "locator": "DR1679 L14732–14761"},
        {"id": "TL-1680", "year": 1680, "date_label": "20–24 Agt 1680", "title": "Nader Verbond Padang: penghulu mengaudit materai surat Suruaso, menolak valsche bevelbrieven, dan membatasi somba tahunan", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-SURUASO", "PL-PAUH", "PL-PAGARUYUNG"], "locator": "DR1680 L41434–41830"},
        {"id": "TL-1681", "year": 1681, "date_label": "27 Feb & 10 Mar 1681", "title": "Pematokan hukum enklave Salido–Painan (CDXLVI & CDXLVII Radja Carbou sebagai vryheer); 214 budak tiba di tambang", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-SALIDO", "PL-PAINAN", "PL-TAMBANG_SALIDO"], "locator": "CD III CDXLVI–CDXLVII; DR1681"},
        {"id": "TL-1681-BENCANA", "year": 1681, "date_label": "15–16 Des 1681", "title": "Gempa 7–8 menit & banjir bandang menjebol bendung Muaro Tambang Salido (pemicu ekologis krisis biaya)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-TAMBANG_SALIDO", "PL-SALIDO"], "locator": "NA 7964_0028"},
        {"id": "TL-1682", "year": 1682, "date_label": "6 Jan – 8 Jul 1682", "title": "Serah-terima Boven/Beneden Pagger (244 coppen, NA 7964_0055), dual-assayer Vogel–Hoffman, & inventaris Olitsch", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-PADANG"], "locator": "NA 7964_0039/0041/0055/0056; NA 8488_0403; penelitian-salida-1682.md"},
        {"id": "TL-1683-AGAM-TIKU-PRIAMAN", "year": 1683, "date_label": "19 Mar 1683", "title": "Pembaruan persahabatan Agam–IX Koto & peran Agam di antara Orangkaja Besar Tiku, Radja Macota, dan Pariaman", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-AGAM", "PL-TIKU", "PL-PARIAMAN"], "locator": "GM IV hlm. 556–558 (L24717–24825)"},
        {"id": "TL-1683-SIAK-PAGARUYUNG", "year": 1683, "date_label": "1 Mei – 16 Sep 1683", "title": "Jalur Rantau Timur (Siak–Patapahan–Malaka): Dato Bhandara melapor ke pagger roedjong, ancaman penarikan 4–5.000 pekerja lada Palembang, & surat jalan Sulthan Siri Pada Moeda Coning van paggar Oejong", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-JAMBI"], "locator": "NA 8589_0076, 0080–0081, 0103"},
        {"id": "TL-1684-REMBAU", "year": 1684, "date_label": "2 Nov 1684", "title": "Thomas Dias kembali dari Pagger Oudjangh ke Malaka membawa 2 gesegelde blanco's untuk Rembau", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-MALAKA", "PL-SIAK_KUANTAN", "PL-PAGARUYUNG"], "locator": "GM IV L33960–33986"},
        {"id": "TL-1685", "year": 1685, "date_label": "1685", "title": "Kampanye Joan van Leene ke Banda Sapuluah–Air Haji; di Malaka Panglima Radja menyatakan Thomas Dias hanya ke Kuantan", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BANDA_SAPULUAH", "PL-AIR_HAJI", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], "locator": "NA 8681_0215–0332; NA 8064_0178"},
        {"id": "TL-1686-PAGAR-ROEIJONG", "year": 1686, "date_label": "12 Apr – 10 Okt 1686", "title": "Kemunculan episodik perdana toponim Pagaruyung di Pantai Barat (7× pada 1686–1687): surat radja pager roeijong en sulten Jscander Zulcornijn & proklamasi 12 Apr 1686 memindahkan gelar Panglijma Tsjaia Radja (Baros–Silebar) ke Inggris di Batang Kapas", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-BATANG_KAPAS", "PL-BANDA_SAPULUAH", "PL-PULAU_CINGKUK"], "locator": "NA 8491_0275, 0295–0299, 0323"},
        {"id": "TL-1686", "year": 1686, "date_label": "Apr–Sep 1686", "title": "Krisis Batang Kapas & banting-balik gelar Panglijma Tsjaia Radja (Baros–Silebar) ke Inggris (NA 8491_0323) vs surat Raja Banten di Silebar (BL IOR)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-BATANG_KAPAS", "PL-LIMO_KAUM", "PL-BANDA_SAPULUAH", "PL-SILEBAR", "PL-PAGARUYUNG"], "locator": "BL IOR G/35/198 L3 & L10; NA 8491_0323; NA 8492_0068"},
        {"id": "TL-1687", "year": 1687, "date_label": "23 Jan – 25 Jul 1687", "title": "CD III CDXCVII (proyeksi retroaktif Stadhouder Baros–Silebar ke Groenewegen 1663), Akta Submissie (CDXCVIII), & tutup buku Effecten f 529.078 (NA 8492_0274)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BANDA_SAPULUAH", "PL-PULAU_CINGKUK", "PL-PAGARUYUNG"], "locator": "CD III CDXCVII–CDXCVIII; NA 8492_0260–0263, 0274"},
        {"id": "TL-1690", "year": 1690, "date_label": "4 Agt 1690", "title": "17 orang budak Rote menebus kemerdekaan secara tunai (50 & 40 rx) agar tetap di Pantai Barat; di Baros dilantik Radia d'Ilhier", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BAROS"], "locator": "NA 8494_0183–0184; CD3 DXXXII"},
        {"id": "TL-1693", "year": 1693, "date_label": "Jan–Mei 1693", "title": "7 traktat Vaandrig Joannes Sas di Nias memakai fiksi Stadhouder Minangkabau meski mengakui Nias belum pernah menjadi vasal raja mana pun", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-NIAS", "PL-PADANG"], "locator": "CD IV DIL–DLVI L2024–2031"},
        {"id": "TL-1695", "year": 1695, "date_label": "7 Jan 1695", "title": "Penghentian fase I: 92 budak tersehat (f 6.520:10:10) dikapalkan ke Batavia per Eenhoorn tanpa emansipasi", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BATAVIA"], "locator": "NA 8366_0014 (HTR-P2-08)"},
        {"id": "TL-1697-AGAM-GOUDMIJN", "year": 1697, "date_label": "30 Nov 1697", "title": "Laporan tambang emas Agam di hulu Tiku dengan rasio bagi hasil adat 15/16 pekerja dan 1/16 pemilik tambang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-AGAM", "PL-TIKU", "PL-SUNGAI_PAGU"], "locator": "GM V hlm. 844 (L38530–38532); NA 7533_0219"},
        {"id": "TL-1698", "year": 1698, "date_label": "19 Jun 1698", "title": "Akta Padang CD4 DXCVII memisahkan Panglima-radja, Dato Bandhara, Radja d'Ilier, Radja de Padang, & Radja Darat secara simultan", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-BAROS"], "locator": "CD4 DXCVII L6305–6314; DXCIX L6597"},
        {"id": "TL-1702", "year": 1702, "date_label": "25 Sep 1702", "title": "Touan Kali Machamedsa & Padang Ganting merumuskan doktrin kesetaraan kuasa 'een gelijck gesag' raja darat vs panglima pesisir", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH", "PL-PAGARUYUNG"], "locator": "NA 8368_0420–0450"},
        {"id": "TL-1705-SALIDO", "year": 1705, "date_label": "30 Mar 1705", "title": "Denda 1 kepala kerbau & 1 budak oleh Panglima Zilida memicu rakyat Sungai Pagu & XIII Koto menghancurkan negeri Salido", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-SALIDO", "PL-SUNGAI_PAGU", "PL-XIII_KOTO", "PL-BATANG_KAPAS"], "locator": "NA 8498_0357"},
        {"id": "TL-1710-CAMPONG-PAGAR", "year": 1710, "date_label": "23 Agt / 3 Nov 1710", "title": "Surat Sultan Indramachia dari Campong paggar roeijang merekonstruksi ulang memori piagam moyangnya (Goenong Perappi) atas kontrak Padang–VOC", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-PADANG"], "locator": "NA 8501_0213–0214"},
        {"id": "TL-1713-PAGARUYUNG", "year": 1713, "date_label": "Feb–Nov 1713", "title": "Puncak krisis 1713: tuntutan 2 batu nisan Priaman oleh Achmetchia, memori perjanjian Groenewegen oleh Batipuh, peralihan ke Radja Gagar Alam, & surat damai Putri Jamilan", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-PARIAMAN", "PL-BATIPUAH", "PL-SURUASO", "PL-PAUH", "PL-PADANG"], "locator": "GM VII hlm. 15 L825–849; pendamping HTR NA 8504_0033–0368"},
        {"id": "TL-1708-1714-DJAMILAN-JAMBI", "year": 1708, "date_label": "19 Nov 1708 – 10 Jan 1714", "title": "Putri Djamilan ('opperste Coningin der Manacabers') di Jambi: utusan Braijan (1708), klaim lempeng perak Radja Ibrahim (1711), & surat pembebasan ke Kiai Gede (1714)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-JAMBI"], "locator": "NA 8372_0169–0170; NA 8444_0317–0318; NA 8445_0189; GM VI:766; GM VII:96–97"},
        {"id": "TL-1714-DJAMILAN-BEVELBRIEF", "year": 1714, "date_label": "19 Jul & 30 Nov 1714", "title": "Korespondensi Hofman ↔ Radja Gagar Alam & Jang Dipertuan Poetri Jamilan + bevelbrief cap hitam pengukuhan Panglima Radja & Bandhara Padang serta Lima Kaum", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-PADANG"], "locator": "NA 8377_0129, 0156–0157, 0165, 0171"},
        {"id": "TL-1717-DJAMILAN", "year": 1717, "date_label": "20 Ags – 10 Nov 1717", "title": "Surat penuh Jang Dipertoewan Baginda Poetrie Djamilan ke Malaka (NA 8603_0088), wafat Putri Jamilan tua & suksesi gelar ke putrinya (NA 8506_0127), serta penaklukan Johor oleh Radja Ketjil", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAGARUYUNG", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PADANG"], "locator": "NA 8603_0088; NA 8506_0127; GM VII L13565–13583, L16241–16266"},
        {"id": "TL-1720", "year": 1720, "date_label": "18 Jan 1720", "title": "Panglima Sri Nara menyewa tambang Salido 80 rd/tahun (NA 8510_0030 HTR_DIVERIFIKASI_PENELITI; koreksi bacaan HTR 1739->1720)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-TAMBANG_SALIDO"], "locator": "NA 8510_0030 × GM VII L21287"},
        {"id": "TL-1732", "year": 1732, "date_label": "25 Apr – Nov 1732", "title": "Kapal Jagt Binnewijsend mengangkut 190 budak Madagaskar → 160 Padang → 154 Cingkuk → 151 penyintas (NA 11257 × 8526_0638)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-MADAGASKAR", "PL-PADANG", "PL-PULAU_CINGKUK"], "locator": "NA 11257; NA 8526_0638"},
        {"id": "TL-1733", "year": 1733, "date_label": "1733–1734", "title": "Sidang Vergaderinge van Justitie (6891_0683/0685), 't Huijs ten Donk (201/208), pindah RS, tutup buku f 171.441, & vonis 9372_0023", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-BAROS"], "locator": "dari-sillida-1733.md; NA 6891_0683/0685; NA 9372_0023; NA 8528_0028"},
        {"id": "TL-1737", "year": 1737, "date_label": "8 Okt 1736 – 10 Des 1737", "title": "20 akta visum forensik dokter bedah untuk legalisasi afschrijving 36 kematian budak menjelang tutup tambang", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], "locator": "salida-1738.md L615–2119 (NA 8536)"},
        {"id": "TL-1738", "year": 1738, "date_label": "26 Jan 1738", "title": "Likuidasi resmi Tambang Salido (NA 8536_0230): 67 budak ke Padang (40 terpilih), 172 ke Batavia, sewa lokal 160 rd/th, lastpost f 40.635", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PADANG", "PL-BATAVIA"], "locator": "salida-1738.md L25–105"},
        {"id": "TL-1739", "year": 1739, "date_label": "1739–1742", "title": "Pos Kroonenburg mempekerjakan huurlingen (1739), menarik meriam saat perang 1740–1741, & memohon 4 serdadu Bugis (1742)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-KROONENBURG", "PL-SALIDO", "PL-PAINAN"], "locator": "NA 8539_0116/0123; GM X: 655–656; NA 8542_0568/0758"},
        {"id": "TL-1746", "year": 1746, "date_label": "17 Mar 1746", "title": "Laporan Padang–Baros pasca-perang awal 1740-an terkait dinamika emas dan pos Pantai Barat (NA 8547_0023)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-BAROS"], "locator": "NA 8547_0023"},
        {"id": "TL-1749", "year": 1749, "date_label": "31 Jan 1749", "title": "Jurnal & korespondensi Padang–Nias–Baros tentang arus niaga dan tenaga kerja Pantai Barat (NA 8550_0012)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-NIAS", "PL-BAROS"], "locator": "NA 8550_0012"},
        {"id": "TL-1756", "year": 1756, "date_label": "14 Des 1756", "title": "Register surat Padang mengenai komoditas emas dan lada Pantai Barat menjelang akhir dekade 1750-an (NA 8559_0029)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG"], "locator": "NA 8559_0029"},
        {"id": "TL-1758-REMBAU", "year": 1758, "date_label": "1 Jan 1758 – 11 Nov 1759", "title": "Kontrak VOC Malaka–Linggi–Rembau: Radja Hadil, Dain Cambodia, & Ampat Soekoh's (termasuk timah Sirimenanting)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-MALAKA", "PL-PAGARUYUNG"], "locator": "GM XIII L12461–12487; CD6 L8075–8140, L8810–8815"},
        {"id": "TL-1762", "year": 1762, "date_label": "18 Apr 1762", "title": "Boedel Cingkuk: 28 budak berpasangan keluarga & piutang komisi 5.116 rx atas D' konining van Zillida, Radja Carbouw, dkk.", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PULAU_CINGKUK", "PL-PAINAN", "PL-SALIDO"], "locator": "NA 6855_0612–0613 (HTR-SLV-05/06)"},
        {"id": "TL-1767", "year": 1767, "date_label": "28 Feb 1767", "title": "Laporan Padang–Baros menyebut Radja van Troesang (Tarusan) serta aktivitas emas pesisir (NA 8572_0046)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-TARUSAN", "PL-PADANG", "PL-BAROS"], "locator": "NA 8572_0046"},
        {"id": "TL-1782", "year": 1782, "date_label": "27 Nov 1782 (reg. 1784)", "title": "Emansipasi Dina van Padang di Ambon dengan bekal 25 rx (terpisah dari Diana van Padang Batavia 6847_0829)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PADANG", "PL-AMBON"], "locator": "NA 6854_0765 (HTR-SLV-07)"},
        {"id": "TL-1779-1785-REMBAU", "year": 1785, "date_label": "11 Agt 1779 & 19 Feb 1785", "title": "Kontrak Rembau: penolakan raja baru pasca-Radja Hadil (1779) lalu pengukuhan Sulthan Achmat Ibeni Radja Baijang (1785)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-MALAKA", "PL-PAGARUYUNG"], "locator": "CD6 L17761–17813, L23397–23448"},
        {"id": "TL-1687-AGAM-BECOPIA", "year": 1687, "date_label": "1687", "title": "Sulthan Becopia memeras rombongan garam Agam & menjual tawanan ke Aceh sebelum disergap pasukan pegunungan Agam", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-ACEH"], "locator": "NA 8492_0087, 0100; GM5 hlm. 135"},
        {"id": "TL-1694-AGAM-SIRINARRA", "year": 1694, "date_label": "25 Jan 1694", "title": "Utusan Agam Mahorom (wakil Dato Sirinarra) berunding di Pariaman bersama Boekhouder Steur, Panglima Radja, & pedagang Moor Bengkulu", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-SILEBAR"], "locator": "NA 1557_0860–0862"},
        {"id": "TL-1702-AGAM-PRIAMAN", "year": 1702, "date_label": "23 Jan – 5 Feb 1702", "title": "Koalisi Pariaman, Pauh, Koto Tangah, Ulakan, Agam, V/VII/VIII/IX Koto mengusir Korporal Leendert Orim & membakar pagar Pariaman", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-PAUH", "PL-KOTO_TANGAH", "PL-ULAKAN"], "locator": "NA 8368_0179, 0184, 0240"},
        {"id": "TL-1712-AGAM-VREEDEBURG", "year": 1712, "date_label": "1712", "title": "Penamaan 4 bastion benteng Vreedeburg Pariaman menurut 4 wilayah pedalaman: Tigablas Cotta, Songi Pagon, Minangcabou, & sudut utara Agam", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-SUNGAI_PAGU", "PL-XIII_KOTO", "PL-PAGARUYUNG"], "locator": "NA 8503_0372"},
        {"id": "TL-1714-AGAM-5NAGARI", "year": 1714, "date_label": "6 Apr – 4 Nov 1714", "title": "Perlawanan 5 Nagari Agam (Koto Gadang, Sianok, Guguak, Tabek Sarojo, Koto Tuo) atas Radja Sijoenjang; berujung pemulangan 19 serdadu Bugis (Jan 1715)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-BATIPUAH", "PL-BATAVIA"], "locator": "NA 8377_0018–0019; NA 8083_0425; GM7 hlm. 154"},
        {"id": "TL-1726-AGAM-MACOETA", "year": 1726, "date_label": "1725–1727", "title": "Sengketa perbudakan Loeboe Agamme vs Toedjoe Kottas & penutupan pasar baru Agam di V Koto oleh Radja Macoeta (misi Harmensz & J.J. Sas)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-AGAM", "PL-PARIAMAN", "PL-PADANG"], "locator": "GM8 hlm. 48; NA 8516_0133; NA 8518_0022, 0238"},
        {"id": "TL-1736-AGAM-ATCHIN-PAAP", "year": 1736, "date_label": "1736", "title": "Pemuka agama Aceh ('Atchinsen Paap Daan die Passie') memimpin 200 orang dari pegunungan Agam / IX Koto turun ke VII Koto", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-ACEH", "PL-PARIAMAN", "PL-TIKU"], "locator": "NA 8531_0113, 0196"},
        {"id": "TL-1742-AGAM-SALOEBOE-BALLE", "year": 1742, "date_label": "24 Jan 1742", "title": "Dua penghulu Saloeboe Agam (60 orang) menemui Radja Angat & regent Pariaman memohon pembukaan kembali balai pasar padi di VII Koto", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-PARIAMAN"], "locator": "NA 8541_0610; NA 8542_0534–0535"},
        {"id": "TL-1753-AGAM-MASSANG", "year": 1753, "date_label": "1753", "title": "Delegasi Bawan dan Agam (Dato Patia & Nachoda Caijd Bandhara) memohon pembukaan kembali pasar Massang di utara Tiku", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-TIKU", "PL-PASAMAN"], "locator": "NA 8556_0264"},
        {"id": "TL-1759-AGAM-DANAU-TIKU", "year": 1759, "date_label": "Mei 1759", "title": "Bandhara Radja bersama pasukan Danau–Agam menyerang pos Tiku (dihadapi 20 serdadu Bugis Willem van Lier) di tengah undangan niaga kain Thomas Fips ke Loubou Agam", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-TIKU", "PL-PARIAMAN", "PL-PASAMAN"], "locator": "NA 8564_0113; NA 8565_0015"},
        {"id": "TL-1780-AGAM-TRANSPORT", "year": 1780, "date_label": "4 Jan & 14 Mar 1780", "title": "Dua akta Acten van Transport (Padang & Batavia) mencatat dua laki-laki diperbudak asal Agam dalam jejaring Tionghoa–Melayu", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-AGAM", "PL-PADANG", "PL-BATAVIA"], "locator": "jpjj0m_slave_prices_database.tab L942, L1332"},
        {"id": "TL-1686-BATIPUAH-BANDHARA", "year": 1686, "date_label": "10 Okt 1686", "title": "Surat Jacobus Couper ke Datou Bandara Panjang (gouverneur Batipuah) & penghulu Batipuah (Orangkaija Nang Gadang, Datou Sontan Moeda, Datou Satij, Datou Giddang)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BATIPUAH", "PL-IX_KOTO", "PL-PARIAMAN"], "locator": "NA 8491_0288, 0290, 0292"},
        {"id": "TL-1695-BATIPUAH-SENSUS", "year": 1695, "date_label": "27 Okt 1695", "title": "Laporan geografi VOC jalur Pariaman–VIII/IX Koto ke Batipuah (4.000 jiwa pedagang bersama Bungo Tanjuang & Sumpur) dan Limo Kaum (30.000 jiwa)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BATIPUAH", "PL-IX_KOTO", "PL-LIMO_KAUM", "PL-PARIAMAN"], "locator": "NA 8366_0090"},
        {"id": "TL-1711-BATIPUAH-4REGENT", "year": 1711, "date_label": "27 Mei & 2 Jul 1711", "title": "Surat 4 Kepala Regent Batipuah mendamaikan Pitalah–Bungo Tanjuang–Gunuang Rajo–Tanjuang Barulak vs Sumpur–Malalo", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BATIPUAH", "PL-IX_KOTO", "PL-ULAKAN"], "locator": "NA 8502_0218, 0235, 0278"},
        {"id": "TL-1712-BATIPUAH-14REGENT", "year": 1712, "date_label": "25 Nov 1712", "title": "Surat 7 Regent Bawah + 7 Regent Atas Batipuah (14 Regent) & kunjungan Radja Batipoe (saudara Radja Macouta VII Koto)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BATIPUAH", "PL-VII_KOTO", "PL-PADANG"], "locator": "NA 8503_0339, 0357, 0376"},
        {"id": "TL-1714-AGAM-5HEADS", "year": 1714, "date_label": "26 Apr 1714", "title": "Surat Padang ke 5 Kepala Nagari Agam (Datoe Bandhara Poetie, Touankalie, Datou Bongsoe, Datou Moeda, Siri Bandhara) & aliansi Soutan Jbrahim (V Koto)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-AGAM", "PL-V_KOTO", "PL-PARIAMAN"], "locator": "NA 8377_0153–0154"},
        {"id": "TL-1757-RADJA-AKKAT-5SOEKOE", "year": 1757, "date_label": "27 Des 1757", "title": "Episode Radja Akkat (kandidat bacaan Raja Adat?) & 5 penghulu suku (Panyalai, Magek, Jambak, Tanjuang, Sikumbang) di Pakandangan–VIII Koto–Pariaman", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-VII_KOTO", "PL-IX_KOTO", "PL-PARIAMAN", "PL-PAGARUYUNG"], "locator": "NA 8553_0209–0210, 0214, 0451"},
        {"id": "TL-1665-PADANG-ACEH", "year": 1665, "date_label": "13 Jan 1665", "title": "Pengusiran Panglima Aceh dari Padang, Salido, Tiku, dan Pariaman oleh ekspedisi Komisaris Jacob Cauw", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-SALIDO", "PL-ACEH"], "locator": "DR1665 hlm. 5–6"},
        {"id": "TL-1666-PADANG-KONSTITUSI", "year": 1666, "date_label": "1666 (rek. 31 Jan 1716)", "title": "Rekayasa konstitusi Padang: 8 penghulu setara menjadi 1 Panglima Radja (Orang Kaya Ketjil) + 12 penghulu + Datu Bandhara (Magesamporna); 2 penghulu pro-Aceh disingkirkan", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG"], "locator": "NA 8505_0028–0029 (fol. 20–21)"},
        {"id": "TL-1667-PADANG-RECOGNITIE", "year": 1667, "date_label": "23 Mei 1667", "title": "Reglemen Recognitie / Algemeene Geregtigheijt Verspreet: bagi hasil 1/3 Panglima Radja & 2/3 dua belas penghulu Padang", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-SALIDO"], "locator": "NA 8508_0086 (fol. 78)"},
        {"id": "TL-1700-PADANG-RADJA-ALAM", "year": 1700, "date_label": "2 Jun & 1 Des 1700", "title": "Wafatnya Panglima Radja I & pemilihan sementara Radja Alam I (susters soon dan menantu) dengan approbatie Batavia", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG"], "locator": "GM6 hlm. 125 (fol. 259v–260r)"},
        {"id": "TL-1705-PADANG-DCXXXII", "year": 1705, "date_label": "21 Jul – 22 Nov 1705", "title": "Pemakzulan Radja Alam I, pencabutan dominasi Padang, pelantikan Marah Laut & kontrak suksesi CD4 DCXXXII, serta pembuangan 4 pengikut ke de Kaap", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-BATAVIA", "PL-KAAP", "PL-PAUH"], "locator": "NA 8498_0015–0020; CD4 DCXXXII; GM6 hlm. 359–361"},
        {"id": "TL-1713-PADANG-BANDA", "year": 1713, "date_label": "22 Mar 1713 – Feb 1714", "title": "Gugatan 10 penghulu Padang, pemakzulan Marah Laut & Berbangsa Diradja, penahanan di Pulau Edam, dan pembuangan ke Banda (Kasteel Belgica)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-BATAVIA", "PL-BANDA"], "locator": "NA 8504_0180–0186; GM7 hlm. 15, 69, 168"},
        {"id": "TL-1714-PADANG-BEVELBRIEF", "year": 1714, "date_label": "30 Nov 1714", "title": "Bevel brief berstempel hitam Yang di-Pertuan Gagar Alam & Puteri Jamilan mengukuhkan Panglima Radja Darat & Bandhara Maradja Bazaar bersama 12 regent Padang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-PAGARUYUNG"], "locator": "NA 8377_0171 (fol. 49)"},
        {"id": "TL-1719-PADANG-PATRAS", "year": 1719, "date_label": "27 Mar 1719", "title": "Audit buku besar Recognitie Padang oleh Abraham Patras: merosot dari f 11.656 (1671/72) menjadi f 684–2.085 (1717/18)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-SALIDO"], "locator": "NA 8508_0050, 0085–0090 (fol. 42, 77–82)"},
        {"id": "TL-1726-PADANG-BATAVIA", "year": 1726, "date_label": "30 Nov 1725 – 30 Des 1726", "title": "Kesaksian 10 penghulu Padang & Radja Parampoan: pengiriman Panglima Diradja, Datu Bandhara (wafat Batavia), dan Radja Joan ke Batavia", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-BATAVIA"], "locator": "GM8 hlm. 16, 49–50; NA 8516_0170"},
        {"id": "TL-1745-PADANG-RADJA-ALAM-II", "year": 1745, "date_label": "31 Des 1745", "title": "Penerapan doktrin 'de naaste en bequaamste' & naiknya Radja Alam II menjadi Panglima Padang (digantikan Radja Lingang sebagai penghulu)", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG"], "locator": "GM11 hlm. 260; GM9 hlm. 78; GM10 hlm. 878"},
        {"id": "TL-1755-PADANG-LINGANG-MANGSOR", "year": 1755, "date_label": "23 Apr 1755 – 22 Des 1756", "title": "Pensiunnya Radja Alam II & benturan 'bekwaam' (Radja Lingang) vs 'naaste' (Radja Mangsor), disusul naiknya Radja Mangsor Nov 1756", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG"], "locator": "NA 8557_0293–0295; NA 8559_0016–0017; GM12 hlm. 549"},
        {"id": "TL-1758-PADANG-OVERVAART", "year": 1758, "date_label": "31 Des 1757 – 25 Feb 1758", "title": "Pengesahan Radja Mangsor & suksesi susters soon dengan veto VOC, serta penolakan Benteng Padang mengembalikan hak overvaart", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-BATAVIA"], "locator": "GM13 hlm. 151–152, 261"},
        {"id": "TL-1712-PAINAN-TJAJA-LADING", "year": 1712, "date_label": "1712", "title": "Pengangkatan Soutan Tjaja Lading sebagai Hooft Regent in de Pijnang menggantikan Sultan Samporna dengan alasan kedekatan kerabat (naaste)", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PAINAN", "PL-SALIDO"], "locator": "NA 8503_0020, 0240"},
        {"id": "TL-1719-SALIDO-RECOGNITIE", "year": 1719, "date_label": "1719–1720", "title": "Penerimaan uang recognitie oleh panglima dan penghulu Padang serta Salido, disusul perpanjangan kontrak tambang 80 rds", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-PADANG"], "locator": "NA 8508_0185; NA 8510_0030"},
        {"id": "TL-1726-PAGARUYUNG-BAGENDA-RADJA-ALAM", "year": 1726, "date_label": "1726", "title": "Prins Bagenda Radja Alam hadir di Benteng Padang sebagai utusan resmi Jang Depertuan Pagaruyung (terpisah dari suku Balaimansiang Padang)", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PAGARUYUNG", "PL-PADANG"], "locator": "NA 8526_0080"},
        {"id": "TL-1743-PAINAN-CARBOUW-BATAVIA", "year": 1743, "date_label": "1743–1744", "title": "Pembuangan Radja Carbouw (penghulu Painan) ke Batavia hingga hanya tersisa dua penghulu Painan melapor ke Pulau Cingkuk", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PAINAN", "PL-PULAU_CINGKUK", "PL-BATAVIA"], "locator": "NA 8543_0152; NA 8544_0162"},
        {"id": "TL-1745-SALIDO-NAASTE-BEQUAAM", "year": 1745, "date_label": "1745–1752", "title": "Pernyataan Regenten Salido atas kriteria 'de Naaste en Bequaamste' dan pencarian dua subjek cakap untuk kursi Radja Adiel & Radja Kitjik", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-PULAU_CINGKUK"], "locator": "NA 8546_0159; NA 8553_0174"},
        {"id": "TL-1759-SALIDO-SUNGAI-PAGU", "year": 1759, "date_label": "1759", "title": "Panglima Siri Nara dan 8 penghulu Salido memohon pemulangan Datoe Moeda, Bandahara Hitam, dan istri Radja Alam dari Sungai Pagu", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-SUNGAI_PAGU"], "locator": "NA 8564_0133"},
        {"id": "TL-1683-PATAPAHAN-DATO-BENDAHARA", "year": 1683, "date_label": "1 Mei – 8 Sep 1683", "title": "Dato Bendahara Patapahan menolak surat Laksamana Johor, melapor ke Pagaruyung, dan menerima surat Gubernur Malaka", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], "locator": "NA 8589_0076, 0103"},
        {"id": "TL-1686-TIKU-EERSTE-REGENT", "year": 1686, "date_label": "12 Apr 1686", "title": "Panglima Radja Ebrahim dirumuskan sebagai 'eerste regent representerende d'E. Comp.' di Tiku bersama dewan 6 penghulu", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-TIKU", "PL-PARIAMAN"], "locator": "NA 8491_0019; CD6 L3221"},
        {"id": "TL-1688-LIMA-PULUH-KOTA-EMAS", "year": 1688, "date_label": "27 Des 1688", "title": "Di tengah konflik tol Ulakan–Agam, hoofdnegeri van de Lima Puluh Kota tercatat berkeinginan memasok emas ke Padang", "domain": "PANGLIMA_REGEN", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-LIMA_PULUH_KOTA", "PL-ULAKAN", "PL-AGAM", "PL-PADANG"], "locator": "GM V:227 (L10761–10780)"},
        {"id": "TL-1712-BARUS-PARIAMAN-TIKU", "year": 1712, "date_label": "1712–1721", "title": "Daur-ulang putra Radja Lelewangsa sebagai Radja Baros; pemakzulan & pardon Radja Ibrahim van Batoe di Pariaman; kontrak Radja Malaspa di Tiku", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-BAROS", "PL-PARIAMAN", "PL-TIKU"], "locator": "NA 8503_0062, 0100; NA 8510_0060"},
        {"id": "TL-1731-BARUS-BEQUAAMSTE", "year": 1731, "date_label": "1731", "title": "Residen Barus menilai Orang Kaya Balee paling cakap (bequaamste) tetapi menunda pengangkatan penuh demi sekutu lama Radja Baros", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-BAROS"], "locator": "NA 8524_0218, 0395"},
        {"id": "TL-1752-PATAPAHAN-BLOKADE", "year": 1752, "date_label": "1750–1764", "title": "VOC Padang mendesak penutupan jalur Patapahan agar emas gunung tidak mengalir ke Siak–Malaka, sementara Radja Alam Siak berperang di Kampar (1761)", "domain": "PANGLIMA_REGEN", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-LIMA_PULUH_KOTA", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PADANG"], "locator": "NA 8552_0360; NA 8569_0087; NA 8651_0039"},
        {"id": "TL-1684-INDRAGIRI-KUANTAN", "year": 1684, "date_label": "28 Sep 1684 – 1709", "title": "Surat Sulthan Siri Pada Moeda (Goenong Hijouw) ke Malaka, laporan navigasi 1 etmaal Sungai Indragiri ke Darek (1685), & surat kembar Malaka ke Patapahan–Indragiri (1704)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-INDERAGIRI", "PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], "locator": "NA 8590_0180; NA 8064_0176; NA 8591_0037; NA 8685_0012; NA 8598_0238"},
        {"id": "TL-1708-SIGUNTUR-DHARMASRAYA", "year": 1708, "date_label": "1708", "title": "OBP Jambi mencatat Triad Hulu Batang Hari: Baginda Ratoe (Siguntur Dharmasraya), Radja Mahometh (Batoedjingi), & Radja Hitam (Sitiung/Sation)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "NA 8372_0091, 0169"},
        {"id": "TL-1711-JUJUHAN-BATANG-HARI", "year": 1711, "date_label": "1711", "title": "Utusan Radja Jbrahim (Radja Dibalik Goenong Hidjoe) menyurati Residen Abraham Patras di Jambi; arsip merekam Muara Jujuhan, Tujuh Koto, Sungai Tabir, & Kerinci", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-JAMBI", "PL-KERINCI", "PL-PAGARUYUNG"], "locator": "NA 8444_0303, 0360–0361"},
        {"id": "TL-1723-SIGUNTUR-CAP-BERSAMA", "year": 1723, "date_label": "28 Jun 1723 – 1732", "title": "Surat cap bersama Baginda Ratoe Siguntur & Toean Moehamet Gagah tentang batas 3 regent hulu Pagaruyung (hingga Salagoende), berlanjut pada korespondensi Triad 1729–1732 & Dato Poetij", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "NA 8450_0087; NA 8485_0186, 0191; NA 8486_0061; NA 8459_0179"},
        {"id": "TL-1740-JAMBI-RAJO-TIGO-SELO", "year": 1740, "date_label": "21 Jan – 2 Feb 1740", "title": "Jan Dipertuan Begindo Duljamal (Sompoe) menukar 31 thail emas di Loji Jambi; Dato Melokang menerangkan 3 vorstendommen Minangkabau (PaggerCoejong, Sompoe, Boeo) 44 tahun sebelum Marsden", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PAGARUYUNG", "PL-JAMBI"], "locator": "NA 8466_0176–0177; NA 8468_0037, 0041"},
        {"id": "TL-1761-JAMBI-BAGINDA-RADJA-ZULTHAN", "year": 1761, "date_label": "1743 – 1764", "title": "Baginda Radja Zulthan (putra Yang Dipertuan Sakti, Gunung Hijau) di Tungkal–Jambi dengan catatan etnografis istilah 'Manicabers', di tengah arus 150 thail emas (1743) & Limoens stof Goud (1764)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "NA 8409_0053; NA 8480_0022, 0049; NA 8481_0022, 0076"},
        {"id": "TL-1631-DR-JAMBI-MANICABERS", "year": 1631, "date_label": "1631 – 1641", "title": "Korpus Cetak Dagh-Register mencatat ketergantungan tol lada Jambi pada pedagang 'Manicabers', kredit 10.413 pikul lada di geberchte van Manicabo, & batas perang Jambi–Manicaber di sungai Sousounan", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "DR1631–1634 L15027, L18141, L19628; DR1640–1641 L6492"},
        {"id": "TL-1726-GM8-BAGINDA-RATOE-SMELAN", "year": 1726, "date_label": "27 Mar 1726", "title": "Saksi cetak GM VIII hlm. 37 & 47: emas Tabessie–Tabier–Tebo–Toujouan–Limon, perang Baginda Ratoe vs confrater Radja Itam, & surat palsu Poetri Smelan (Putri Jamilan) untuk pendulang emas", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "GM VIII hlm. 37 (L1588–1594) & hlm. 47 (L2061–2068)"},
        {"id": "TL-1751-GM12-TANADATAR-LIMOEN", "year": 1751, "date_label": "1751", "title": "Saksi cetak GM XII hlm. 107–108: Sultan Palembang menyurati 'de vier hoofden op Tanadatar' (Basa Ampek Balai) demi mengalihkan distrik emas Limun dari Jambi ke Palembang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-JAMBI", "PL-PAGARUYUNG"], "locator": "GM XII hlm. 107–108 (L4984–5041)"},
        {"id": "TL-1645-SITIJONGH-PAGGER-OEDJONGH", "year": 1645, "date_label": "1645", "title": "Temuan GLOBALISE v2: Pemberontak 'dorp sitijongh' (Sitiung) di hulu Kuamang mencegat surat Jambi ke 'radia pagger Oedjongh', mengalihkan lada ke Indragiri", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-JAMBI", "PL-INDERAGIRI", "PL-PAGARUYUNG"], "locator": "GLOBALISE v2 inv. 1155 L3253–3267 (doi:10.34894/50ZYWS)"},
        {"id": "TL-1714-1717-RIJXSEGEL-ABDUL-JALIL", "year": 1716, "date_label": "1714 – 1717", "title": "Syarat fisik 'rijx=segel' di Padang (1714) & kehadiran pangeran Suruaso 'Soutan Abdul Jalil' (1716–1717) yang memecahkan misteri sigilografi Gallop (2015)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-SURUASO", "PL-PADANG"], "locator": "NA 8377_0128; NA 8505_0164, 0166; NA 8506_0019, 0157"},
        {"id": "TL-1716-ANAK-SUNGAI-GULEMAT", "year": 1716, "date_label": "1695 – 1719", "title": "Sultan Gulemat & Raja Makota Anak Sungai (Mukomuko) pemegang cap patronase Minangkabau (#623) serta utusan pegunungan Kerinci (1712)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-INDRAPURA", "PL-KERINCI"], "locator": "GM IV hlm. 830; GM VII hlm. 270, 387; NA 8503_0103; Gallop 2015 Fig. 3"},
        {"id": "TL-1779-1789-SOUROUASSA-SONGITRAP-PADANG", "year": 1788, "date_label": "1779 – 1789", "title": "Temuan GLOBALISE v2 pasca-1780: kunjungan tahunan & kontrak bersumpah Al-Qur'an utusan 'Huijzen Soeroeasse & Songetrap' bersama Panglima & Penghulu Padang", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-SURUASO", "PL-PULAU_CINGKUK"], "locator": "GLOBALISE v2 inv. 8303 L367; inv. 3583 L515, L8443; inv. 3908 L1200–1220"},
    ]

    for tl in timeline:
        if tl.get("epistemic_tier") == "HTR_UNCHECKED":
            tl["epistemic_tier"] = _promote_verified_htr_tier(
                tl.get("epistemic_tier", ""),
                f"{tl.get('locator', '')} {tl.get('title', '')}",
                verified_pool,
            )

    network_metrics = dict(viz.get("network_metrics", {}) or {})
    network_metrics["graph_v2_temporal"] = _compute_graph_v2_temporal(edges, nodes, places)
    network_metrics["absence_risk_by_place"] = _compute_absence_risk_by_place(places, node_list, edges)
    network_metrics["model_bridge_audit"] = _build_model_bridge_audit(places, edges, nodes, legacy_key_to_place_id)

    rp_nodes = [n for n in node_list if n.get("role_category") == "FEMALE_ADAT_SOVEREIGN_OR_REGENT"]
    rp_places = sorted({pid for n in rp_nodes for pid in (n.get("place_ids") or [])})
    rp_years = [y for n in rp_nodes for y in (n.get("year_start"), n.get("year_end")) if isinstance(y, int)]
    network_metrics["dh_typology_summary"] = {
        "gender_breakdown": dict(Counter(n["gender"] for n in node_list if n["kind"] != "PLACE")),
        "role_category_breakdown": dict(Counter(n["role_category"] for n in node_list if n["kind"] != "PLACE")),
        "term_origin_breakdown": dict(Counter(n["term_origin"] for n in node_list if n["kind"] != "PLACE")),
        "directed_edges_count": sum(1 for e in edges if e.get("directed") is True),
        "undirected_edges_count": sum(1 for e in edges if e.get("directed") is False),
        "direction_basis_breakdown": dict(Counter(e.get("direction_basis") for e in edges)),
        "raja_perempuan_subgraph_summary": {
            "node_count": len(rp_nodes),
            "node_keys": [n["key"] for n in rp_nodes],
            "connected_places": rp_places,
            "year_span": [min(rp_years), max(rp_years)] if rp_years else None,
            "epistemic_tier_breakdown": dict(Counter(n["epistemic_tier"] for n in rp_nodes)),
        },
    }

    esta_linked_count = sum(1 for p in places if (p.get("external_ids") or {}).get("esta_location_id"))
    rel_counter = Counter(e["relation_status"] for e in edges if e["source_corpus"] == "G6")
    out = {
        "schema": "westkust_graph_v2/2.1.1",
        "source_hashes": {
            "person_place_graph_source": _sha256(ROOT / "data/research/graph/person_place_graph_source.json"),
            "researcher_decisions_g6": _sha256(DECISIONS_G6_PATH),
            "westkust_places_v2": _sha256(PLACES_V2_PATH),
            "viz_data": _sha256(VIZ_DATA_PATH),
            "enclosure_data": _sha256(ENCLOSURE_DATA_PATH),
        },
        "metadata": {
            "title": "Graf Jejaring Wilayah–Aktor–Bukti Pantai Barat Sumatra, Darek & Rantau Timur (v2.1.1)",
            "year_range": [1600, 1799],
            "legacy_key_to_place_id": legacy_key_to_place_id,
            "domains": [
                {"id": "ALL", "label": "Semua Korpus (Lintas-Arsip)", "description": "Menampilkan seluruh jejaring dengan pemisahan badge domain dan lapis bukti."},
                {"id": "PANGLIMA_REGEN", "label": "Transformasi Panglima → Regen (Barus–Indrapura & Rantau Timur, 1665–1775)", "description": "Koridor Tengah–Selatan (12/8 Penghulu & 20 Mantri), Koridor Utara (Pariaman 12 Regenten, Tiku 6 Penghulu, Barus Hulu–Hilir, poros Agam), serta Rantau Timur Lima Puluh Kota–Patapahan–Kampar–Siak."},
                {"id": "PAINAN_PASISIA", "label": "Kontrak Painan & Politik Pasisia (1624–1716)", "description": "G6 baseline, Dagh-Register, CD II–IV, Ranji Pesisir, & Dewan Padang 1698."},
                {"id": "ENCLOSURE_SALIDO", "label": "Enklave Tambang Emas Salido (1680–1784)", "description": "Tesis akuntansi: 20/20 Tier 1 NA, 17 GT NA, 23 VOC-MC, 25 RVJ, 18 Kapal, 8 CARE, 23 buku gaji/soldij, 8 utang elite lokal, 48 kasus permukiman 4 lapis, 20 akta visum afschrijving, 10 aset/likuidasi, 20 neraca ekonomi, transkripsi 1682–1738, & Kroonenburg."},
                {"id": "PAGARUYUNG_RANTAU", "label": "Jalur Pagaruyung, Darek Timur & Rantau Timur (1631–1789)", "description": "Kajian terpisah Pasisia vs Pagaruyung–Suruaso, Sijunjung–Buo–Sumpur Kudus, Siguntur Dharmasraya–Sitiung–Limun–Jambi, Inderagiri–Kuantan, & Siak."},
                {"id": "G6_BASELINE", "label": "Baseline Adjudikasi G6 (1624–1681)", "description": "Khusus 70 simpul / 101 sisi G6 dengan 37 keputusan relasi dan koreksi lokator."},
            ],
            "epistemic_tiers": [
                {"id": "REVIEWED_G6", "label": "Tinjauan Peneliti G6 (125 Keputusan)", "color": "#1d6f5f"},
                {"id": "HTR_DIVERIFIKASI_PENELITI", "label": "HTR Terverifikasi Peneliti (Tier 1 Salido & 16 Folio SWK/Agam/Batipuah)", "color": "#2b6cb0"},
                {"id": "GT_PAGEXML_NA", "label": "Ground Truth PAGE-XML NA (GLOBALISE)", "color": "#1c7ed6"},
                {"id": "TRANSKRIPSI_PENELITI_DOCX", "label": "Transkripsi Manual Peneliti (1682–1738)", "color": "#0b7285"},
                {"id": "KORPUS_CETAK", "label": "Korpus Cetak Resmi (CD/DR/GM/BL)", "color": "#4a5568"},
                {"id": "KANDIDAT_G6", "label": "Kandidat / Ko-sebutan Lintas Korpus", "color": "#b07d1c"},
                {"id": "HTR_UNCHECKED", "label": "HTR Unchecked (Menunggu Cek Citra NA)", "color": "#8c6d46"},
                {"id": "TAMBO_ADAT_SEBAGAI_GEJALA", "label": "Tambo Adat (Sebagai Gejala Sosial)", "color": "#7b4f9d"},
                {"id": "AUDIT_DITOLAK", "label": "Ditolak (Hanya Audit)", "color": "#b3261e"},
            ],
            "era_presets": [
                {"id": "all", "label": "Semua (1600–1799)", "start": 1600, "end": 1799},
                {"id": "aceh", "label": "Pra-1663 (Aceh & Rantau Timur)", "start": 1600, "end": 1662},
                {"id": "painan", "label": "1663–1681 (Kontrak Painan–G6)", "start": 1663, "end": 1681},
                {"id": "enclave_eic", "label": "1682–1687 (Enklave & Krisis EIC)", "start": 1682, "end": 1687},
                {"id": "salido_late", "label": "1688–1738 (Krisis & Likuidasi Salido)", "start": 1688, "end": 1738},
                {"id": "post_mine", "label": "1739–1799 (Kroonenburg, Rajo Tigo Selo & Diaspora)", "start": 1739, "end": 1799},
            ],
            "fair_care_metadata": {
                "dataset_version": "2.1.1",
                "license": "CC-BY-4.0",
                "citation": "Ikbal, M. (2026). Graf Jejaring Wilayah–Aktor–Bukti Pantai Barat Sumatra, Darek & Rantau Timur (Graf v2.1.1). Silida.org.",
                "persistent_project_url": "https://silida.org/atlas/riset/graf/",
                "external_uri_status": f"INTERNAL_PERSISTENT_URI_ACTIVE; ESTA_HCUBNK_LINKED_{esta_linked_count}_OF_{len(places)}",
                "care_principles": {
                    "collective_benefit": "Membuka jejak aktor lokal, perempuan adat, dan komunitas nagari tanpa memusatkan sejarah pada narasi kolonial tunggal.",
                    "authority_to_control": "Memisahkan istilah administratif VOC dari gelar adat Minangkabau melalui atribut term_origin dan menjaga batas ranah studi.",
                    "responsibility": "Menandai status epistemic_tier secara eksplisit agar pembacaan mesin HTR_UNCHECKED tidak diperlakukan setara dengan citra terverifikasi.",
                    "ethics": "Menjaga martabat aktor perempuan serta pekerja yang diperbudak/terhukum tanpa penggabungan identitas spekulatif.",
                },
                "epistemic_audit_counts": {
                    "nodes_by_tier": dict(Counter(n["epistemic_tier"] for n in node_list)),
                    "edges_by_tier": dict(Counter(e["epistemic_tier"] for e in edges)),
                },
            },
        },
        "places": places,
        "nodes": node_list,
        "edges": edges,
        "audit_edges": g6_audit_edges,
        "audit_rejected_actors": g6["rejected_audit"],
        "title_lines": title_lines_v2["title_lines"],
        "researcher_glosses": glosses_v2,
        "timeline": timeline,
        "colonial_malfeasance_cases": sorted(colonial_malfeasance_cases, key=lambda x: (x["year"], x["case_id"])),
        "network_metrics": network_metrics,
        "adjudication_summary": {
            "g6_total_decisions_in_csv": 125,
            "g6_identity_split_applied": g6["researcher_decisions_applied"],
            "g6_relation_decisions_applied": g6["researcher_relation_decisions_applied"],
            "g6_relation_breakdown": dict(rel_counter),
            "g6_audit_rejected_edges": len(g6_audit_edges),
            "tier1_na_verified_count": len(TIER1_PACKETS_20),
            "tier1_na_packets": TIER1_PACKETS_20,
            "place_registry_v2_count": len(places),
            "gt_pagexml_count": gt_count,
            "voc_misconduct_count": mc_count,
            "colonial_foreign_malfeasance_count": mal_count,
            "raad_justitie_count": rvj_count,
            "ship_manifests_count": ship_count,
            "care_individuals_count": care_count,
            "payroll_ledgers_count": payroll_ledgers_count,
            "local_elite_debts_count": local_elite_debts_count,
            "settlement_4layers_count": settlement_4layers_count,
            "visum_afschrijving_count": visum_afschrijving_count,
            "assets_consumptie_count": assets_consumptie_count,
            "mine_economics_count": mine_economics_count,
            "alliance_edges_count": alliance_count,
            "title_form_crosswalk_count": title_crosswalk_count,
            "tambo_nodes_count": 3,
            "orphaned_nodes_count": len(orphans),
            "dangling_active_edges_count": len(dangling_active),
            "dangling_audit_edges_count": len(dangling_audit),
            "empty_places_count": len(empty_places),
            "anti_conflation_guards": [
                {"id": "GUARD-PADANG-1698", "title": "Pemisahan Dewan Kota Padang (CD4 DXCVII, 19 Jun 1698)", "summary": "Panglima-radja, Dato Bandhara Padang, Radja d'Ilier, Radja de Padang, dan Radja Darat meneken secara simultan dalam selembar akta yang sama sebagai jabatan terpisah; Radia d'Ilhier Baros (1690/1698) juga dipisahkan geografis."},
                {"id": "GUARD-KEYSER-MULTICLAIM", "title": "Fragmentasi Klaim 'Keyser van Minangkabau' (1674–1692)", "summary": "Menolak penyatuan ke satu figur: terpecah antara Agmetchia (†1674), Zulthan Califatoela (Batang Hari 1679), Suruaso (1680), rekrutmen Limo Kaum–EIC di Batang Kapas (1686), dan Indrapura (Shannon H = 2,380 bit)."},
                {"id": "GUARD-CROSS-CORPUS", "title": "Pagar Lintas Korpus G6 ↔ Ranji 3D ↔ Salido", "summary": "Simpul G6 (ACT-CAND-*) tidak pernah dilebur diam-diam ke pemegang Ranji 3D (RANJI:*) atau aktor Salido (ENC:*); ko-kemunculan hanya ditautkan sebagai sisi hipotesis CROSS_CORPUS_CANDIDATE / CROSS_CORPUS_TITLE_FORM."},
                {"id": "GUARD-TAPAN-HTR", "title": "Tiga Lurah Tapan vs Nomenklatur Modern Basa Ampek Balai", "summary": "Penyaringan 2.012 ZIP HTR VOC mencatat 0 kemunculan 'Basa Ampek Balai'/'Makhdum' di Pesisir Selatan; nama abad ke-17–18 adalah Tiga Loeras / Tappang (kecamatan dibentuk lewat PP 50/1999)."},
                {"id": "GUARD-DINA-DIANA", "title": "Pemisahan Budak Perempuan Padang (Diana vs Dina)", "summary": "Diana van Padang (Batavia, NA 6847_0829) dan Dina van Padang (Ambon, NA 6854_0765) dijaga sebagai dua individu terpisah."},
                {"id": "GUARD-RAJA-PEREMPUAN", "title": "Pemisahan Pemegang Gelar Radja Parampoan (1688–1721)", "summary": "Radja Parampoan merupakan jabatan politik perempuan multi-pemegang (bisa dipegang dua orang serentak di Padang 1705 maupun Indrapura 1707) dan dilarang dilebur lintas lokus atau dekade."},
                {"id": "GUARD-RADJA-KETJIL-MELEWAR", "title": "Pemisahan 5 Radja Ketjil/Kitchil & Silensi Nama Melewar (1666–1785)", "summary": "Radja Ketjil penakluk Johor 1718 / penguasa Siak (Sultan Abduldjalim Alam, asuhan Putri Djamilan) dipisahkan tegas dari Orangcaya Quitchil (1666–1667), Touan Mameth Quitchil (1675), Radja Kitchil putra Panglima Radja (†1693), dan Setongel alias Radja Kitchil (Batahan 1693); sementara nama Melewar mencatat 0 kemunculan di korpus VOC lokal dibanding Radja Hadil (1758–1779) dan Sulthan Achmat Ibeni Radja Baijang (1785)."},
                {"id": "GUARD-PADANG-RADJA-ALAM-I-II", "title": "Pemisahan Kronologis Radja Alam I (1700–1705) vs Radja Alam II (1744–1755)", "summary": "Radja Alam I yang dimakzulkan pada 1705 dan melarikan diri ke XIII Kota (NA 8498) dijaga terpisah dari Radja Alam II (suku Belij Messian) yang naik menjadi Panglima Padang pada 1744 dan mengundurkan diri karena usia lanjut pada 17 Maret 1755 (GM11 hlm. 260; NA 8557_0293)."},
                {"id": "GUARD-PADANG-RADJA-MANGSOR", "title": "Pemisahan Pemegang Gelar Radja Mangsor (Indrapura/Manjuto/Batang Kapas vs Padang 1756–1757)", "summary": "Radja Mangsor Panglima Padang (garis langsung raja, diangkat Nov 1756 & disahkan 31 Des 1757, NA 8557_0294 & GM13 hlm. 151) dipisahkan tegas dari Radja Mangsor 1692 (Indrapura), 1717 (Manjuto), dan 1755 (Batang Kapas)."},
                {"id": "GUARD-RADJA-ALAM-5-HOMONYMS", "title": "Pemisahan 5 Pemegang Gelar Radja Alam (Balaimansiang Padang vs Salido vs Pagaruyung vs Siak)", "summary": "Panglima Radja Alam Padang (suku Balaimansiang, NA 8498 & 8505_0029, wafat 1708) dan Pongloe Radja Alam Padang (1716, NA 8505_0030) dipisahkan dari Radja Alam Salido/Sungai Pagu (suku Melayu, NA 8519/8524), Prins Bagenda Radja Alam utusan Jang Depertuan Pagaruyung (NA 8526_0080), dan Radja Alam putra Raja Kecil di Siak."},
                {"id": "GUARD-COUNCIL-12-8-20", "title": "Pembedaan Dewan Adat: 12 Penghulu Padang vs 8 Penghulu Salido vs Hooft Regent Painan vs 20 Mantri Indrapura", "summary": "Keempat wilayah berada di bawah mekanisme recognitie dan seleksi naaste en bequaamste VOC dengan struktur dewan yang berbeda: Padang memakai 12 penghulu, Salido memakai Panglima Siri Nara + 8 penghulu (4+4), Painan memakai Hooft Regent, dan Indrapura memakai Sultan/Keizer + 20 mantri."},
            ],
        },
        "summary": {
            "total_places": len(places),
            "total_nodes": len(node_list),
            "actor_and_event_nodes": sum(1 for n in node_list if n["kind"] != "PLACE"),
            "total_active_edges": len(edges),
            "total_audit_edges": len(g6_audit_edges),
            "domains_breakdown": dict(Counter(n["domain"] for n in node_list)),
            "epistemic_breakdown": dict(Counter(e["epistemic_tier"] for e in edges)),
            "timeline_events": len(timeline),
        },
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for geo_name in ENCLOSURE_GEOJSON_FILES:
            src_geo = ENCLOSURE_WEB_DATA_DIR / geo_name
            if src_geo.is_file():
                shutil.copy2(src_geo, output_path.parent / geo_name)
        if ETNOGRAFI_DATA_SRC.is_file():
            shutil.copy2(ETNOGRAFI_DATA_SRC, output_path.parent / "etnografi_data.json")
        if SURAT_DATA_SRC.is_file():
            shutil.copy2(SURAT_DATA_SRC, output_path.parent / "surat_data.json")
        if PALEOGRAPHY_QUEUE_PATH.is_file():
            with PALEOGRAPHY_QUEUE_PATH.open(newline="", encoding="utf-8") as pqf:
                pq_items = list(csv.DictReader(pqf))
            pq_payload = {
                "schema": "paleography_queue/1",
                "total": len(pq_items),
                "verified_count": sum(
                    1 for r in pq_items if (r.get("verification_status") or "").strip().upper() in ("VERIFIED_MATCH", "VERIFIED_CORRECTED")
                ),
                "pending_count": sum(
                    1 for r in pq_items if (r.get("verification_status") or "").strip().upper() == "PENDING_IMAGE_CHECK"
                ),
                "needs_visual_check_count": sum(
                    1 for r in pq_items if (r.get("verification_status") or "").strip().upper() == "NEEDS_VISUAL_CHECK"
                ),
                "items": pq_items,
            }
            (output_path.parent / "paleography_queue.json").write_text(
                json.dumps(pq_payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
            )
        if NAGARI_CROSSWALK_PATH.is_file():
            with NAGARI_CROSSWALK_PATH.open(newline="", encoding="utf-8") as ncf:
                nc_items = list(csv.DictReader(ncf))
            (output_path.parent / "nagari_soekoe_crosswalk.json").write_text(
                json.dumps({"schema": "nagari_soekoe_crosswalk/1", "total": len(nc_items), "items": nc_items}, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8",
            )
    return out


if __name__ == "__main__":
    result = build_graph_v2()
    print("WROTE:", DEFAULT_OUT)
    print("SUMMARY:", json.dumps(result["summary"], ensure_ascii=False))
    adj = result["adjudication_summary"]
    print("INTEGRITY:", {k: adj[k] for k in ("orphaned_nodes_count", "dangling_active_edges_count", "dangling_audit_edges_count", "empty_places_count")})
    print("ADDED_COUNTS:", {k: adj[k] for k in ("gt_pagexml_count", "voc_misconduct_count", "colonial_foreign_malfeasance_count", "raad_justitie_count", "ship_manifests_count", "care_individuals_count", "alliance_edges_count", "title_form_crosswalk_count", "tambo_nodes_count")})
