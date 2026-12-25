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
        ("PL-TIKU", ("tiku", "tico", "ticou", "tykou", "tickos", "bander chalifah", "bandar chalifah")),
        ("PL-ACEH", ("aceh", "atjeh", "atchin", "achin")),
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
        ("PL-BUNGO_PASANG", ("bungo pasang", "bonge passang", "bonga passan")),
        ("PL-BANDA_SAPULUAH", ("banda sapuluah", "sapoelaboad", "sapoelo", "10 bandar", "thien handel", "bandar x")),
        ("PL-BATANG_KAPAS", ("batang kapas", "batancapas", "batangcapas", "bantam capas", "batang capeh")),
        ("PL-KAMBANG", ("kambang", "cambang")),
        ("PL-AIR_HAJI", ("air haji", "ayer hadje", "adjerady", "ayer radje", "aijer hadji")),
        ("PL-TIGA_LURAH_TAPAN", ("tiga lurah", "tiga loeras", "tapan", "tappang", "lunang", "silaut")),
        ("PL-PAUH", ("pauh", "pauw")),
        ("PL-PASAMAN", ("pasaman", "passaman")),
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
        ("PL-PADANG_GANTING", ("padang ganting", "padang gantingh")),
        ("PL-BATIPUAH", ("batipuah", "batinpoe", "batipoe")),
        ("PL-KERINCI", ("kerinci", "corincien", "corintise")),
        ("PL-INDERAGIRI", ("inderagiri", "andragir", "indragiri")),
        ("PL-JAMBI", ("jambi", "jamby", "batang hari", "battingh karry")),
        ("PL-SIAK_KUANTAN", ("siak", "patapahan", "kuantan", "quantam")),
        ("PL-MALAKA", ("malaka", "malacca", "mallacca")),
        ("PL-SILEBAR", ("silebar", "sillebaar", "sillebaer", "bengkulu", "bencoolen", "bancaholon", "york fort")),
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
    if any(w in low for w in ("pagaruyung", "pagger oedjong", "limo kaum", "califatoela", "indermasyah", "padang ganting", "thomas dias", "kuantan", "tiga lurah", "batipuah")):
        return "PAGARUYUNG_RANTAU"
    if any(p in place_ids for p in ("PL-PAGARUYUNG", "PL-LIMO_KAUM", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG_GANTING", "PL-BATIPUAH", "PL-INDERAGIRI", "PL-JAMBI", "PL-SIAK_KUANTAN")):
        return "PAGARUYUNG_RANTAU"
    if any(p in place_ids for p in ("PL-TAMBANG_SALIDO", "PL-KROONENBURG", "PL-PULAU_CINGKUK")):
        return "ENCLOSURE_SALIDO"
    return "PAINAN_PASISIA"


def _domains_list(primary: str, place_ids: list, include_g6: bool = False) -> list:
    ds = [primary]
    if include_g6 and "PAINAN_PASISIA" not in ds:
        ds.append("PAINAN_PASISIA")
    if any(p in place_ids for p in ("PL-TAMBANG_SALIDO", "PL-KROONENBURG", "PL-PULAU_CINGKUK", "PL-SALIDO")) and "ENCLOSURE_SALIDO" not in ds:
        ds.append("ENCLOSURE_SALIDO")
    if any(p in place_ids for p in ("PL-PAGARUYUNG", "PL-LIMO_KAUM", "PL-SURUASO", "PL-SUNGAI_TARAB", "PL-PADANG_GANTING", "PL-BATIPUAH", "PL-INDERAGIRI", "PL-JAMBI", "PL-SIAK_KUANTAN")) and "PAGARUYUNG_RANTAU" not in ds:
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

    bins = [0] * ((1785 - 1600) // 5)
    for y in years:
        if 1600 <= y < 1785:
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

    nodes = {}
    edges = []
    seen_edge_ids = set()

    def add_node(node_dict: dict):
        k = node_dict["key"]
        if k not in nodes:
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
    ranji_holder_to_node = {}
    for h in viz["holders"]:
        hid = h["id"]
        nkey = f"RANJI:{hid}"
        ranji_holder_to_node[hid] = nkey
        primary_pid = legacy_key_to_place_id.get(h.get("place_id"))
        hint_pids = _match_place_ids(f"{h.get('place_id','')} {h.get('place_hint','')}", legacy_key_to_place_id, places)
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
        add_node({
            "key": nkey,
            "kind": "ACTOR",
            "label": f"{h['label']} ({y1}" + (f"–{y2}" if y2 != y1 else "") + ")",
            "domain": dom,
            "epistemic_tier": "KORPUS_CETAK",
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
                "epistemic_tier": "KORPUS_CETAK" if idx_p == 0 else "KANDIDAT_G6",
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
        add_edge({
            "edge_id": f"RJ-E-{re_item['id']}",
            "source": src,
            "target": tgt,
            "edge_kind": re_item.get("type", "RANJI_RELATION"),
            "label": re_item.get("kin_term") or re_item.get("relation_type") or re_item.get("type"),
            "domain": _domain_for_places(pids, f"{nodes[src]['label']} {nodes[tgt]['label']}"),
            "epistemic_tier": "KORPUS_CETAK",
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
            "place_id": pids[0],
            "place_ids": pids,
            "year_start": y,
            "year_end": y,
            "source_corpus": "ENCLOSURE_VOC_MISCONDUCT",
            "source_locator": f"{c.get('source_citation','')} ({c.get('file_path','')}:{c.get('line_start','')}-{c.get('line_end','')})",
            "quote": (c.get("verbatim_quote") or "")[:240],
            "anti_conflation_note": f"{c.get('category','')}: {c.get('modus_operandi','')}",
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
        ("PGY:PIAMAN_PARA_1686", "Radja Piaman Para & 10/11 Mantri Banda Sapuluah (Rekrutmen Limo Kaum 1686)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_DIVERIFIKASI_PENELITI", ["PL-BANDA_SAPULUAH", "PL-BATANG_KAPAS", "PL-LIMO_KAUM"], 1686, 1687, "NA 8492_0068 L19-37; NA 8492_0166-0170", "Elite Banda Sapuluah yang menjemput utusan kecil Limo Kaum (Radjas Duachelas: cegam gam & celikan) ke Batang Kapas — contoh politisasi legitimasi dari bawah."),
        ("PGY:ZULTHAN_CALIFATOELA_1679", "Zulthan Califatoela (Utusan Hulu Batang Hari ke Batavia, 1679)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-JAMBI", "PL-BATAVIA", "PL-PAGARUYUNG"], 1679, 1679, "DR1679 L14732-14761", "Mengirim 2 duta lewat Jambi menagih uang tahunan Baros–Silebar; ditolak Batavia sesudah audit Padang (DR1679)."),
        ("PGY:EAST_DIAS_1685", "Panglima Radja vs Ekspedisi Thomas Dias (Kuantan bukan Pagaruyung, 1685)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1683, 1685, "NA 7612_0404 (1663); 8589_0076 (1683); 8064_0178 (1685)", "Toponim Pagaruyung hadir perdana di Rantau Timur (1641–1685); pada 8064_0178 Panglima Radja menyanggah bahwa Dias hanya sampai Kuantan."),
        ("PGY:PADANG_GANTING_1702", "Touan Kali Machamedsa & Penghulu Padang Ganting (Doktrin Een Gelijck Gesag, 1702)", "ACTOR", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH"], 1702, 1702, "NA 8368_0420-0450", "Membongkar surat palsu dan merumuskan doktrin kesetaraan kuasa (een gelijck gesag) antara raja darat dan Panglima pesisir."),
        ("PGY:TIGA_LURAH_TAPAN", "Tiga Lurah (Tapan–Lunang–Silaut: 0 Kemunculan HTR Basa Ampek Balai)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-TIGA_LURAH_TAPAN", "PL-INDRAPURA"], 1685, 1760, "NA 8495_0262, 8551_0544, 8577_0027, 9489_0642; PP 50/1999", "Penyaringan 2.012 ZIP HTR VOC mencatat 0 kemunculan 'Basa Ampek Balai'/'Makhdum'; istilah sezaman adalah Tiga Loeras / Tappang."),
        # Menghubungkan wilayah yang sebelumnya 0 simpul (Kambang, Pasaman, Batipuah) + 3 simpul TAMBO_ADAT_SEBAGAI_GEJALA
        ("PGY:KAMBANG_GOLD_OUTLET", "Koridor Emas Sungai Pagu via Kambang & Batang Kapas (1686–1687)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-KAMBANG", "PL-SUNGAI_PAGU", "PL-BATANG_KAPAS"], 1686, 1687, "GM V L2701–2705; NA 8492_0239", "Saluran keluar alami emas Sungai Pagu menuju pesisir Banda Sapuluah melalui Kambang dan Batang Kapas."),
        ("POL:PASAMAN_1664_1672", "Bandar Lada Pasaman & Poros Tiku–Pariaman (1664–1672)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-TIKU", "PL-PARIAMAN"], 1664, 1672, "DR1664–1672; viz_data.json PLACE:PASAMAN", "Simpul dagang lada dan kontestasi pesisir utara antara Pasaman, Tiku, dan Pariaman."),
        ("PGY:BATIPUAH_1676", "Bandhara Panjangh dari Batipuah & Poros Sungai Tarab (1676)", "ACTOR", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-ULAKAN", "PL-PARIAMAN"], 1676, 1676, "GM IV L3224–3255 (23 Nov 1676)", "Dalam krisis suksesi 1674–1676, keempat rijxraden buntu lalu Bandhara Panjangh dari Batipuah bersama Bandara Pouty (Sungai Tarab) mengirim pasukan ke Ulakan–Pariaman."),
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

    # 4c. Pengayaan wilayah tipis (<= 2 aktor atau 0 bukti) dengan simpul aktor & EVENT_EVIDENCE terkurasi
    sparse_enrichment = [
        ("POL:AIR_HAJI_SOEKOE_1710", "Radja Aijerhadja, Suku Yang Ampek, & Penghulu Tiga Ibu (1710–1713)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-AIR_HAJI", "PL-BANDA_SAPULUAH", "PL-PADANG"], 1710, 1713, "NA 8501_0185; 8504_0126", "Korespondensi Melayu dari Air Haji bersama Panghulu Tiga Ibu, Suku Yang Ampek (soekoe Jangampat), 9 Penghulu Punggasan, dan 5 Penghulu Sungai Tunu."),
        ("POL:RADJA_PALANGIT_SIKUMBANG_1711", "Jang Dipertuan Radja Palangit & Suku Sikumbang Nan Ampek (1711)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-BANDA_SAPULUAH", "PL-PULAU_CINGKUK"], 1711, 1711, "NA 8502_0306", "Surat 10 Okt 1711 kepada Opperhooft Nicolaas de Groot di Pulau Cingkuk yang menyinggung stammen Sicoembang Jangampat (Sikumbang Nan Ampek)."),
        ("POL:SUKU_MAGEK_BAROS_1713", "Suku Magek (Magat Soekoe) & Radja Manoewarsah di Baros (1713)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-BAROS", "PL-SINGKIL"], 1713, 1713, "NA 8504_0223", "Laporan 24 Apr 1713 bahwa Suku Magek (magat soekoe) menetap di Baros melalui peranan Radja Manoewarsah di tengah kontrak pasokan papan Sontamas."),
        ("POL:PADUCCA_MAGAT_1682", "Paducca Magat (Panglima Perang Padang–Pariaman, 1682–1684)", "ACTOR", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-PADANG", "PL-PARIAMAN", "PL-LUBUK_ALUNG"], 1682, 1684, "NA 8488_0037, 0053, 0408; 8489_0512", "Panglima militer Padang yang memimpin 200–500 prajurit bersama Radja Boedjang dan menjadi saksi perjanjian di Pariaman/Tiku."),
        ("EVD:PADANG_GANTING_1702", "Bukti Arsip Doktrin Een Gelijck Gesag Padang Ganting (NA 8368, 1702)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH"], 1702, 1702, "NA 8368_0420-0450", "Surat & pemeriksaan 25 Sep 1702 mengenai keabsahan surat dan kesetaraan kuasa (een gelijck gesag) antara raja darat dan Panglima pesisir."),
        ("EVD:BATIPUAH_SUNGAI_TARAB_1676", "Bukti GM IV Mobilisasi Batipuah & Sungai Tarab ke Ulakan–Pariaman (1676)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-BATIPUAH", "PL-SUNGAI_TARAB", "PL-ULAKAN", "PL-PARIAMAN"], 1676, 1676, "GM IV L3224–3255 (23 Nov 1676)", "Catatan Generale Missiven tentang kebuntuan empat rijxraden dan pengiriman pasukan oleh Bandhara Panjangh (Batipuah) serta Bandara Pouty (Sungai Tarab)."),
        ("EVD:SIAK_KUANTAN_MALAKA_1685", "Bukti Rantau Timur: Ekspedisi Kuantan & Sanggahan Malaka (NA 8064, 1685)", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "HTR_UNCHECKED", ["PL-SIAK_KUANTAN", "PL-MALAKA", "PL-PAGARUYUNG"], 1663, 1685, "NA 7612_0404; 8589_0076; 8064_0178", "Laporan Pantai Timur/Malaka tentang jangkauan ekspedisi Thomas Dias hingga Kuantan dan pengakuan atas nama Pagaruyung di Rantau Timur."),
        ("EVD:SINGKIL_CHINCOL_1712", "Bukti HTR Mobilisasi 400 Onderdanen Singkil/Chincol (NA 8503_0143, 1712)", "EVENT_EVIDENCE", "PAINAN_PASISIA", "HTR_UNCHECKED", ["PL-SINGKIL", "PL-BAROS"], 1712, 1712, "NA 8503_0143", "Laporan VOC 1712 mengenai pergerakan penghulu bersama sekitar 400 onderdanen dari Singkil/Chincol ke pedalaman."),
        ("EVD:XIII_KOTO_SOLOK_1668", "Bukti Kontrak & Jalur Pedalaman XIII Koto / Kubuang Tigo Baleh", "EVENT_EVIDENCE", "PAGARUYUNG_RANTAU", "KORPUS_CETAK", ["PL-XIII_KOTO", "PL-PADANG", "PL-PAUH"], 1668, 1760, "CD2–CD6; linimasa_events.csv", "Simpul penghubung pedalaman Kubuang Tigo Baleh/XIII Koto dalam alur niaga emas dan konflik dengan pesisir Padang–Pauh."),
        ("EVD:LUBUK_ALUNG_1680", "Bukti Poros Lubuk Alung antara Padang, Pauh, & Pariaman", "EVENT_EVIDENCE", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-LUBUK_ALUNG", "PL-PARIAMAN", "PL-PAUH"], 1680, 1741, "CD3–CD5; NA 8488", "Koridor penghubung pesisir Padang–Pauh menuju Ulakan–Pariaman dalam pergerakan pasukan dan kontrak damai."),
    ]
    for k, lbl, kind, dom, tier, pids, y1, y2, loc_s, note in sparse_enrichment:
        doms = _domains_list(dom, pids)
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
        ("STRUCT-NORTH-PASAMAN-AIRBANGIS-1767", "POL:RAJA_IBRAHIM_KINALI_PASAMAN", "POL:SULTHAN_LAWI_APY_1767", "PASISIA_UTARA_CORRIDOR", "Koridor otoritas Tiku–Kinali–Pasaman–Air Bangis (1666–1767)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-PASAMAN", "PL-AIR_BANGIS", "PL-TIKU"], 1666, 1767, "CD6 p.301; linimasa_events.csv"),
        ("STRUCT-NORTH-NATAL-SINGKIL-BAROS", "POL:BAGINDA_MAHARADJA_NATAL_1760", "POL:REGENTEN_SINGKIL_1672_1707", "PASISIA_UTARA_CORRIDOR", "Jalur pantai utara Natal–Baros–Singkil (1672–1760)", "PAINAN_PASISIA", "KORPUS_CETAK", ["PL-NATAL", "PL-BAROS", "PL-SINGKIL"], 1672, 1760, "CD2-CD6"),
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

    # Timeline (1600–1784) covering all domains
    timeline = [
        {"id": "TL-1600", "year": 1600, "date_label": "1600–1637", "title": "Kontrak lada awal VOC–Aceh & hegemoni Iskandar Muda atas pantai barat", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-ACEH", "PL-TIKU", "PL-PARIAMAN", "PL-PADANG"], "locator": "CD I"},
        {"id": "TL-1641", "year": 1641, "date_label": "10 Mei 1641", "title": "Penyebutan perdana 'Soltan Pagaroyongh' dalam korpus VOC melalui Inderagiri (Rantau Timur)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-INDERAGIRI", "PL-PAGARUYUNG"], "locator": "DR1640–1641 L15100"},
        {"id": "TL-1663", "year": 1663, "date_label": "27 Jul 1663", "title": "Traktat Painan & fiksi hukum Stadhouder VOC (Baros–Silebar); di timur muncul 'Radja Pagger Oedjong' via Jambi", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PAINAN", "PL-PADANG", "PL-TIKU", "PL-INDRAPURA", "PL-JAMBI"], "locator": "CD II CCCXVI; DR1663 L9977; NA 7612_0404"},
        {"id": "TL-1674", "year": 1674, "date_label": "17 Nov 1674", "title": "Wafatnya Kaisar Minangkabau Agmetchia memecah pedalaman ke de buytenkant vs de binnenkant (6 tahun sebelum '1680' Marsden)", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-SURUASO", "PL-SUNGAI_TARAB", "PL-BATIPUAH"], "locator": "GM III: 943–944; GM IV L567–593"},
        {"id": "TL-1679", "year": 1679, "date_label": "5 Jun 1679", "title": "Zulthan Califatoela dari hulu Batang Hari mengutus duta lewat Jambi menagih uang tahunan; ditolak Batavia", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-JAMBI", "PL-BATAVIA"], "locator": "DR1679 L14732–14761"},
        {"id": "TL-1680", "year": 1680, "date_label": "20–24 Agt 1680", "title": "Nader Verbond Padang: penghulu mengaudit materai surat Suruaso, menolak valsche bevelbrieven, dan membatasi somba tahunan", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-SURUASO", "PL-PAUH"], "locator": "DR1680 L41434–41830"},
        {"id": "TL-1681", "year": 1681, "date_label": "27 Feb & 10 Mar 1681", "title": "Pematokan hukum enklave Salido–Painan (CDXLVI & CDXLVII Radja Carbou sebagai vryheer); 214 budak tiba di tambang", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-SALIDO", "PL-PAINAN", "PL-TAMBANG_SALIDO"], "locator": "CD III CDXLVI–CDXLVII; DR1681"},
        {"id": "TL-1682", "year": 1682, "date_label": "6 Jan – 8 Jul 1682", "title": "Serah-terima Boven/Beneden Pagger (244 coppen, NA 7964_0055), dual-assayer Vogel–Hoffman, & inventaris Olitsch", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-PADANG"], "locator": "NA 7964_0039/0041/0055/0056; NA 8488_0403; penelitian-salida-1682.md"},
        {"id": "TL-1685", "year": 1685, "date_label": "1685", "title": "Kampanye Joan van Leene ke Banda Sapuluah–Air Haji; di Malaka Panglima Radja menyatakan Thomas Dias hanya ke Kuantan", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-BANDA_SAPULUAH", "PL-AIR_HAJI", "PL-SIAK_KUANTAN", "PL-MALAKA"], "locator": "NA 8681_0215–0332; NA 8064_0178"},
        {"id": "TL-1686", "year": 1686, "date_label": "Apr–Sep 1686", "title": "Krisis Batang Kapas: Radja Piaman Para menjemput Limo Kaum + EIC (Potts/Bloome); muncul 7 halaman 'Pagaruyung' di SWK", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-BATANG_KAPAS", "PL-LIMO_KAUM", "PL-BANDA_SAPULUAH", "PL-SILEBAR"], "locator": "BL IOR G/35/198; NA 8492_0068, 0166–0176"},
        {"id": "TL-1687", "year": 1687, "date_label": "24 Jun & 25 Jul 1687", "title": "Akta Submissie (sabuk 100 roeden & Hooge Raad) + tutup buku Effecten f 529.078 vs lastpost f 138.310 (NA 8492_0274)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BANDA_SAPULUAH", "PL-PULAU_CINGKUK"], "locator": "CD III CDXCVIII; NA 8492_0260–0263, 0274"},
        {"id": "TL-1690", "year": 1690, "date_label": "4 Agt 1690", "title": "17 orang budak Rote menebus kemerdekaan secara tunai (50 & 40 rx) agar tetap di Pantai Barat; di Baros dilantik Radia d'Ilhier", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BAROS"], "locator": "NA 8494_0183–0184; CD3 DXXXII"},
        {"id": "TL-1695", "year": 1695, "date_label": "7 Jan 1695", "title": "Penghentian fase I: 92 budak tersehat (f 6.520:10:10) dikapalkan ke Batavia per Eenhoorn tanpa emansipasi", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-BATAVIA"], "locator": "NA 8366_0014 (HTR-P2-08)"},
        {"id": "TL-1698", "year": 1698, "date_label": "19 Jun 1698", "title": "Akta Padang CD4 DXCVII memisahkan Panglima-radja, Dato Bandhara, Radja d'Ilier, Radja de Padang, & Radja Darat secara simultan", "domain": "PAINAN_PASISIA", "epistemic_tier": "KORPUS_CETAK", "place_ids": ["PL-PADANG", "PL-BAROS"], "locator": "CD4 DXCVII L6305–6314; DXCIX L6597"},
        {"id": "TL-1702", "year": 1702, "date_label": "25 Sep 1702", "title": "Touan Kali Machamedsa & Padang Ganting merumuskan doktrin kesetaraan kuasa 'een gelijck gesag' raja darat vs panglima pesisir", "domain": "PAGARUYUNG_RANTAU", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG_GANTING", "PL-PADANG", "PL-PAUH"], "locator": "NA 8368_0420–0450"},
        {"id": "TL-1720", "year": 1720, "date_label": "18 Jan 1720", "title": "Panglima Sri Nara menyewa tambang Salido 80 rd/tahun (NA 8510_0030 HTR_DIVERIFIKASI_PENELITI; koreksi bacaan HTR 1739->1720)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-SALIDO", "PL-TAMBANG_SALIDO"], "locator": "NA 8510_0030 × GM VII L21287"},
        {"id": "TL-1732", "year": 1732, "date_label": "25 Apr – Nov 1732", "title": "Kapal Jagt Binnewijsend mengangkut 190 budak Madagaskar → 160 Padang → 154 Cingkuk → 151 penyintas (NA 11257 × 8526_0638)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-MADAGASKAR", "PL-PADANG", "PL-PULAU_CINGKUK"], "locator": "NA 11257; NA 8526_0638"},
        {"id": "TL-1733", "year": 1733, "date_label": "1733–1734", "title": "Sidang Vergaderinge van Justitie (6891_0683/0685), 't Huijs ten Donk (201/208), pindah RS, tutup buku f 171.441, & vonis 9372_0023", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK", "PL-BAROS"], "locator": "dari-sillida-1733.md; NA 6891_0683/0685; NA 9372_0023; NA 8528_0028"},
        {"id": "TL-1737", "year": 1737, "date_label": "8 Okt 1736 – 10 Des 1737", "title": "20 akta visum forensik dokter bedah untuk legalisasi afschrijving 36 kematian budak menjelang tutup tambang", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PULAU_CINGKUK"], "locator": "salida-1738.md L615–2119 (NA 8536)"},
        {"id": "TL-1738", "year": 1738, "date_label": "26 Jan 1738", "title": "Likuidasi resmi Tambang Salido (NA 8536_0230): 67 budak ke Padang (40 terpilih), 172 ke Batavia, sewa lokal 160 rd/th, lastpost f 40.635", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "TRANSKRIPSI_PENELITI_DOCX", "place_ids": ["PL-TAMBANG_SALIDO", "PL-PADANG", "PL-BATAVIA"], "locator": "salida-1738.md L25–105"},
        {"id": "TL-1739", "year": 1739, "date_label": "1739–1742", "title": "Pos Kroonenburg mempekerjakan huurlingen (1739), menarik meriam saat perang 1740–1741, & memohon 4 serdadu Bugis (1742)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-KROONENBURG", "PL-SALIDO", "PL-PAINAN"], "locator": "NA 8539_0116/0123; GM X: 655–656; NA 8542_0568/0758"},
        {"id": "TL-1746", "year": 1746, "date_label": "17 Mar 1746", "title": "Laporan Padang–Baros pasca-perang awal 1740-an terkait dinamika emas dan pos Pantai Barat (NA 8547_0023)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-BAROS"], "locator": "NA 8547_0023"},
        {"id": "TL-1749", "year": 1749, "date_label": "31 Jan 1749", "title": "Jurnal & korespondensi Padang–Nias–Baros tentang arus niaga dan tenaga kerja Pantai Barat (NA 8550_0012)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG", "PL-NIAS", "PL-BAROS"], "locator": "NA 8550_0012"},
        {"id": "TL-1756", "year": 1756, "date_label": "14 Des 1756", "title": "Register surat Padang mengenai komoditas emas dan lada Pantai Barat menjelang akhir dekade 1750-an (NA 8559_0029)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-PADANG"], "locator": "NA 8559_0029"},
        {"id": "TL-1762", "year": 1762, "date_label": "18 Apr 1762", "title": "Boedel Cingkuk: 28 budak berpasangan keluarga & piutang komisi 5.116 rx atas D' konining van Zillida, Radja Carbouw, dkk.", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PULAU_CINGKUK", "PL-PAINAN", "PL-SALIDO"], "locator": "NA 6855_0612–0613 (HTR-SLV-05/06)"},
        {"id": "TL-1767", "year": 1767, "date_label": "28 Feb 1767", "title": "Laporan Padang–Baros menyebut Radja van Troesang (Tarusan) serta aktivitas emas pesisir (NA 8572_0046)", "domain": "PAINAN_PASISIA", "epistemic_tier": "HTR_UNCHECKED", "place_ids": ["PL-TARUSAN", "PL-PADANG", "PL-BAROS"], "locator": "NA 8572_0046"},
        {"id": "TL-1782", "year": 1782, "date_label": "27 Nov 1782 (reg. 1784)", "title": "Emansipasi Dina van Padang di Ambon dengan bekal 25 rx (terpisah dari Diana van Padang Batavia 6847_0829)", "domain": "ENCLOSURE_SALIDO", "epistemic_tier": "HTR_DIVERIFIKASI_PENELITI", "place_ids": ["PL-PADANG", "PL-AMBON"], "locator": "NA 6854_0765 (HTR-SLV-07)"},
    ]

    network_metrics = dict(viz.get("network_metrics", {}) or {})
    network_metrics["graph_v2_temporal"] = _compute_graph_v2_temporal(edges, nodes, places)

    rel_counter = Counter(e["relation_status"] for e in edges if e["source_corpus"] == "G6")
    out = {
        "schema": "westkust_graph_v2/1.1",
        "source_hashes": {
            "person_place_graph_source": _sha256(ROOT / "data/research/graph/person_place_graph_source.json"),
            "researcher_decisions_g6": _sha256(DECISIONS_G6_PATH),
            "westkust_places_v2": _sha256(PLACES_V2_PATH),
            "viz_data": _sha256(VIZ_DATA_PATH),
            "enclosure_data": _sha256(ENCLOSURE_DATA_PATH),
        },
        "metadata": {
            "title": "Graf Jejaring Wilayah–Aktor–Bukti Pantai Barat Sumatra (v2)",
            "year_range": [1600, 1784],
            "legacy_key_to_place_id": legacy_key_to_place_id,
            "domains": [
                {"id": "ALL", "label": "Semua Korpus (Lintas-Arsip)", "description": "Menampilkan seluruh jejaring dengan pemisahan badge domain dan lapis bukti."},
                {"id": "PAINAN_PASISIA", "label": "Kontrak Painan & Politik Pasisia (1624–1716)", "description": "G6 baseline, Dagh-Register, CD II–IV, Ranji Pesisir, & Dewan Padang 1698."},
                {"id": "ENCLOSURE_SALIDO", "label": "Enklave Tambang Emas Salido (1680–1784)", "description": "Tesis akuntansi: 20/20 Tier 1 NA, 17 GT NA, 23 VOC-MC, 25 RVJ, 18 Kapal, 8 CARE, transkripsi 1682–1738, & Kroonenburg."},
                {"id": "PAGARUYUNG_RANTAU", "label": "Jalur Pagaruyung & Rantau Timur (1641–1713)", "description": "Kajian terpisah Pasisia vs Rantau Pagaruyung: Inderagiri–Jambi–Siak, Limo Kaum 1686, & Tiga Lurah Tapan."},
                {"id": "G6_BASELINE", "label": "Baseline Adjudikasi G6 (1624–1681)", "description": "Khusus 70 simpul / 101 sisi G6 dengan 37 keputusan relasi dan koreksi lokator."},
            ],
            "epistemic_tiers": [
                {"id": "REVIEWED_G6", "label": "Tinjauan Peneliti G6 (125 Keputusan)", "color": "#1d6f5f"},
                {"id": "HTR_DIVERIFIKASI_PENELITI", "label": "HTR Terverifikasi Citra NA (Tier 1 & Slv)", "color": "#2b6cb0"},
                {"id": "GT_PAGEXML_NA", "label": "Ground Truth PAGE-XML NA (GLOBALISE)", "color": "#1c7ed6"},
                {"id": "TRANSKRIPSI_PENELITI_DOCX", "label": "Transkripsi Manual Peneliti (1682–1738)", "color": "#0b7285"},
                {"id": "KORPUS_CETAK", "label": "Korpus Cetak Resmi (CD/DR/GM/BL)", "color": "#4a5568"},
                {"id": "KANDIDAT_G6", "label": "Kandidat / Ko-sebutan Lintas Korpus", "color": "#b07d1c"},
                {"id": "HTR_UNCHECKED", "label": "HTR Unchecked (Menunggu Cek Citra NA)", "color": "#8c6d46"},
                {"id": "TAMBO_ADAT_SEBAGAI_GEJALA", "label": "Tambo Adat (Sebagai Gejala Sosial)", "color": "#7b4f9d"},
                {"id": "AUDIT_DITOLAK", "label": "Ditolak (Hanya Audit)", "color": "#b3261e"},
            ],
            "era_presets": [
                {"id": "all", "label": "Semua (1600–1784)", "start": 1600, "end": 1784},
                {"id": "aceh", "label": "Pra-1663 (Aceh & Rantau Timur)", "start": 1600, "end": 1662},
                {"id": "painan", "label": "1663–1681 (Kontrak Painan–G6)", "start": 1663, "end": 1681},
                {"id": "enclave_eic", "label": "1682–1687 (Enklave & Krisis EIC)", "start": 1682, "end": 1687},
                {"id": "salido_late", "label": "1688–1738 (Krisis & Likuidasi Salido)", "start": 1688, "end": 1738},
                {"id": "post_mine", "label": "1739–1784 (Kroonenburg & Diaspora)", "start": 1739, "end": 1784},
            ],
        },
        "places": places,
        "nodes": node_list,
        "edges": edges,
        "audit_edges": g6_audit_edges,
        "audit_rejected_actors": g6["rejected_audit"],
        "title_lines": title_lines_v2["title_lines"],
        "researcher_glosses": glosses_v2,
        "timeline": timeline,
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
            "raad_justitie_count": rvj_count,
            "ship_manifests_count": ship_count,
            "care_individuals_count": care_count,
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
    return out


if __name__ == "__main__":
    result = build_graph_v2()
    print("WROTE:", DEFAULT_OUT)
    print("SUMMARY:", json.dumps(result["summary"], ensure_ascii=False))
    adj = result["adjudication_summary"]
    print("INTEGRITY:", {k: adj[k] for k in ("orphaned_nodes_count", "dangling_active_edges_count", "dangling_audit_edges_count", "empty_places_count")})
    print("ADDED_COUNTS:", {k: adj[k] for k in ("gt_pagexml_count", "voc_misconduct_count", "raad_justitie_count", "ship_manifests_count", "care_individuals_count", "alliance_edges_count", "title_form_crosswalk_count", "tambo_nodes_count")})
