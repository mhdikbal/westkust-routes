"""Layer 1 Python ETL terpadu untuk Ranji 3D v2.

Menyatukan 4 sumber read-only:
- data/research/adat_tree/adat_tree_seed.json (521 pemegang, 56 kerabat, 28 garis gelar)
- tools/adat_viz/data/viz_data.json (pemetaan place_id & 720 roster attestations)
- tools/regen_swk/out/regen_bundle.json (13 dewan, 44 elite, 73 transisi, 35 lifelines)
- tools/diaspora_minang/out/diaspora_bundle.json (43 tokoh & 37 pelayaran/pembuangan)

Menghasilkan: tools/ranji_3d_v2/out/raw_unified.json
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from graph_analytics import compute_analytics  # noqa: E402
from reconcile_rapidfuzz import reconcile_elites  # noqa: E402

SEED_PATH = ROOT / "data/research/adat_tree/adat_tree_seed.json"
VIZ_V1_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
REGEN_PATH = ROOT / "tools/regen_swk/out/regen_bundle.json"
DIASPORA_PATH = ROOT / "tools/diaspora_minang/out/diaspora_bundle.json"
OUT_PATH = ROOT / "tools/ranji_3d_v2/out/raw_unified.json"

# Peta topologis 4 lajur geografis Minangkabau (X = Utara->Selatan, Z = Laut/Pasisia/Darek/Rantau Timur)
POLITY_TOPOLOGY = {
    # Lajur Laut & Portal Pembuangan (Z = +28)
    "PLACE:BATAVIA": ("Batavia (VOC / Pembuangan)", "LAUT_EXILE", -26.0, 28.0),
    "PLACE:BANDA": ("Kepulauan Banda (Pembuangan)", "LAUT_EXILE", -6.0, 28.0),
    "PLACE:KAAP": ("Tanjung Harapan (Kaap)", "LAUT_EXILE", 14.0, 28.0),
    "PLACE:ACEH": ("Kesultanan Aceh", "LAUT_EXILE", -46.0, 24.0),
    "PLACE:BATAVIA_PORT": ("Benteng VOC", "LAUT_EXILE", 34.0, 28.0),
    # Lajur Pasisia Barat (Z = +8, Utara -> Selatan)
    "PLACE:SINGKIL": ("Singkil", "PASISIA", -54.0, 8.0),
    "PLACE:BAROS": ("Barus", "PASISIA", -46.0, 8.0),
    "PLACE:NATAL": ("Natal", "PASISIA", -38.0, 8.0),
    "PLACE:AIR_BANGIS": ("Air Bangis", "PASISIA", -31.0, 8.0),
    "PLACE:PASAMAN": ("Pasaman", "PASISIA", -25.0, 8.0),
    "PLACE:TIKU": ("Tiku", "PASISIA", -19.0, 8.0),
    "PLACE:ULAKAN": ("Ulakan", "PASISIA", -13.0, 8.0),
    "PLACE:PRIAMAN": ("Pariaman", "PASISIA", -7.0, 8.0),
    "PLACE:LUBUK_ALUNG": ("Lubuk Alung", "PASISIA", -1.0, 8.0),
    "PLACE:COTTATENGA": ("Koto Tangah", "PASISIA", 4.0, 8.0),
    "PLACE:PADANG": ("Padang", "PASISIA", 10.0, 8.0),
    "PLACE:PAUH": ("Pauh", "PASISIA", 15.0, 4.0),
    "PLACE:TARUSAN": ("Tarusan", "PASISIA", 21.0, 8.0),
    "PLACE:SIGUNTUR": ("Siguntur", "PASISIA", 25.0, 5.0),
    "PLACE:BAYANG": ("Bayang", "PASISIA", 29.0, 8.0),
    "PLACE:SILLIDA": ("Salido & Cingkuk", "PASISIA", 35.0, 8.0),
    "PLACE:PAINAN": ("Painan", "PASISIA", 41.0, 8.0),
    "PLACE:BONGA_PASSAN": ("Bungo Pasang", "PASISIA", 45.0, 5.0),
    "PLACE:BANDAR_X": ("Banda Sapuluah", "PASISIA", 49.0, 8.0),
    "PLACE:BATANGCAPAS": ("Batang Kapas", "PASISIA", 53.0, 5.0),
    "PLACE:AIR_HAJI": ("Air Haji", "PASISIA", 57.0, 8.0),
    "PLACE:INDRAPURA": ("Indrapura", "PASISIA", 63.0, 8.0),
    "PLACE:MENJUTA": ("Manjuto", "PASISIA", 69.0, 8.0),
    "PLACE:SILEBAR": ("Silebar", "PASISIA", 75.0, 8.0),
    # Lajur Darek / Bukit Barisan (Z = -14)
    "PLACE:DANAU": ("Danau Maninjau", "DAREK", -18.0, -14.0),
    "PLACE:AGAM": ("Luhak Agam", "DAREK", -10.0, -14.0),
    "PLACE:V_KOTO": ("V Koto", "DAREK", -3.0, -10.0),
    "PLACE:VII_KOTO": ("VII Koto", "DAREK", 3.0, -10.0),
    "PLACE:IX_KOTO": ("VIII–IX Koto", "DAREK", 9.0, -10.0),
    "PLACE:BATIPUAH": ("Batipuah", "DAREK", 15.0, -14.0),
    "PLACE:SUNGAI_TARAP": ("Sungai Tarap", "DAREK", 22.0, -14.0),
    "PLACE:LIMO_KAUM": ("Limo Kaum", "DAREK", 29.0, -14.0),
    "PLACE:SURUASO": ("Suruaso", "DAREK", 36.0, -14.0),
    "PLACE:PAGARUYUNG": ("Pagaruyung", "DAREK", 43.0, -14.0),
    "PLACE:MINANGKABAU": ("Minangkabau (Umum)", "DAREK", 50.0, -14.0),
    "PLACE:KUBUANG_TIGO_BALEH": ("Kubuang XIII", "DAREK", 57.0, -14.0),
    "PLACE:SUNGAI_PAGU": ("Sungai Pagu", "DAREK", 64.0, -14.0),
    "PLACE:KERINCI": ("Kerinci", "DAREK", 71.0, -14.0),
    # Lajur Rantau Timur (Z = -34)
    "PLACE:SIAK_KUANTAN": ("Patapahan · Kampar · Siak", "RANTAU_TIMUR", 12.0, -34.0),
    "PLACE:INDERAGIRI": ("Indragiri", "RANTAU_TIMUR", 28.0, -34.0),
    "PLACE:JAMBI": ("Jambi", "RANTAU_TIMUR", 44.0, -34.0),
    "PLACE:MALAKA": ("Malaka", "RANTAU_TIMUR", -8.0, -34.0),
    "PLACE:LUAR": ("Rantau Luar", "RANTAU_TIMUR", 58.0, -34.0),
    "PLACE:UMUM": ("Pesisir (Tak Tentu)", "PASISIA", 0.0, 14.0),
}

MAJOR_FLOOR_LABELS = {
    "PLACE:BAROS", "PLACE:NATAL", "PLACE:AIR_BANGIS", "PLACE:TIKU", "PLACE:PRIAMAN", "PLACE:PADANG", "PLACE:SILLIDA",
    "PLACE:PAINAN", "PLACE:BANDAR_X", "PLACE:AIR_HAJI", "PLACE:INDRAPURA",
    "PLACE:AGAM", "PLACE:LIMO_KAUM", "PLACE:PAGARUYUNG", "PLACE:SUNGAI_PAGU",
    "PLACE:SIAK_KUANTAN", "PLACE:BATAVIA", "PLACE:BANDA", "PLACE:KAAP",
}

REGEN_NODE_TO_PLACE = {
    "PADANG": "PLACE:PADANG", "SALIDO": "PLACE:SILLIDA", "PAINAN": "PLACE:PAINAN",
    "INDRAPURA": "PLACE:INDRAPURA", "PARIAMAN": "PLACE:PRIAMAN", "TIKU": "PLACE:TIKU",
    "BARUS": "PLACE:BAROS", "PATAPAHAN_KAMPAR": "PLACE:SIAK_KUANTAN",
    "SIAK_MALAKA": "PLACE:SIAK_KUANTAN", "TARUSAN_BAYANG": "PLACE:TARUSAN",
    "BANDA_AIR_HAJI": "PLACE:AIR_HAJI", "SUNGAI_PAGU": "PLACE:SUNGAI_PAGU",
    "LIMO_KAUM": "PLACE:LIMO_KAUM", "PAGARUYUNG": "PLACE:PAGARUYUNG",
    "BATAVIA": "PLACE:BATAVIA",
}

DIASPORA_NODE_TO_PLACE = {
    "PADANG": "PLACE:PADANG", "SALIDO": "PLACE:SILLIDA", "PAINAN": "PLACE:PAINAN",
    "INDRAPURA": "PLACE:INDRAPURA", "BARUS": "PLACE:BAROS", "PARIAMAN": "PLACE:PRIAMAN",
    "TIKU": "PLACE:TIKU", "PAGARUYUNG": "PLACE:PAGARUYUNG", "SUNGAI_PAGU": "PLACE:SUNGAI_PAGU",
    "BATAVIA": "PLACE:BATAVIA", "BANDA_BELGICA": "PLACE:BANDA", "KAAP": "PLACE:KAAP",
    "KAAP_GOEDE_HOOP": "PLACE:KAAP", "NATAL_TAPANULI": "PLACE:NATAL",
    "AIR_BANGIS": "PLACE:AIR_BANGIS", "BANDA_SAPULUAH": "PLACE:BANDAR_X",
    "AMPING_PARAK": "PLACE:BANDAR_X", "KAMBANG": "PLACE:BANDAR_X", "LAKITAN": "PLACE:BANDAR_X",
    "AIR_HAJI": "PLACE:AIR_HAJI", "SINGKEL": "PLACE:SINGKIL", "TARUSAN": "PLACE:TARUSAN",
    "LIMA_KOTO": "PLACE:V_KOTO", "PATAPAHAN": "PLACE:SIAK_KUANTAN",
    "SIAK": "PLACE:SIAK_KUANTAN", "MELAKA": "PLACE:MALAKA",
    "SILEBAR": "PLACE:SILEBAR", "ACEH": "PLACE:ACEH", "INDRAGIRI": "PLACE:INDERAGIRI",
    "JAMBI": "PLACE:JAMBI", "MALAKA": "PLACE:MALAKA",
}


def _parse_period(p: str) -> tuple[int, int]:
    m = re.match(r"^(\d{4})(?:-(\d{4}))?$", str(p or "").strip())
    if not m:
        return (1663, 1663)
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return (a, b)


def _classify_role(h: dict, place_id: str) -> str:
    tid = h.get("title_line_id") or ""
    lbl = (h.get("source_form") or "").lower()
    if place_id in ("PLACE:SIAK_KUANTAN", "PLACE:MALAKA", "PLACE:INDERAGIRI", "PLACE:JAMBI", "PLACE:BATAVIA", "PLACE:BANDA", "PLACE:KAAP", "PLACE:LUAR") or "patapahan" in lbl:
        return "RANTAU_TIMUR"
    if place_id in ("PLACE:PAGARUYUNG", "PLACE:SURUASO", "PLACE:LIMO_KAUM", "PLACE:SUNGAI_TARAP", "PLACE:MINANGKABAU", "PLACE:BATIPUAH", "PLACE:AGAM") or tid in ("TITLE:JANG_DE_PERTUAN", "TITLE:KEYSER_MINANCABO", "TITLE:CONINCK_MINANCABO"):
        return "DAREK"
    if tid in ("TITLE:PANGLIMA_RADJA_PADANG", "TITLE:PANGLIMA_TSIAYA_RADJA", "TITLE:PANGLIMA_ACEH_PESISIR", "TITLE:SIRY_NARA", "TITLE:SIRI_NARA_PESISIR_UTARA") or re.search(r"panglima|siri\s*nara|sirij\s*narra|sri\s*nara", lbl):
        return "PANGLIMA"
    if tid == "TITLE:REGENT" or re.search(r"regent|hooft\s*regent|hoofd\s*regent", lbl):
        return "REGENT"
    if tid in ("TITLE:PENGHULU_PONGLOU", "TITLE:MANTRI", "TITLE:BENDAHARA") or re.search(r"ponglou|ponghoul|penghulu|panghoeloe|mantri|bandhara|bendahara", lbl):
        return "PENGHULU"
    return "OTHER"


def _short_label(s: str) -> str:
    s = re.sub(r"\s*\[OCR:[^\]]+\]", "", s or "").strip()
    return (s[:46] + "…") if len(s) > 47 else s


def main():
    seed_raw = SEED_PATH.read_bytes()
    seed = json.loads(seed_raw.decode("utf-8"))
    v1 = json.loads(VIZ_V1_PATH.read_text(encoding="utf-8"))
    regen = json.loads(REGEN_PATH.read_text(encoding="utf-8"))
    dias = json.loads(DIASPORA_PATH.read_text(encoding="utf-8")) if DIASPORA_PATH.exists() else {}

    v1_place_by_hid = {h["id"]: h["place_id"] for h in v1.get("holders", [])}
    v1_attest_by_place = {}
    for a in v1.get("attestations", []):
        v1_attest_by_place.setdefault(a["place_id"], []).append({
            "id": a["id"], "year": a["year"], "actor": a["actor"],
            "place": a.get("place", ""), "source": a.get("source", ""),
        })

    tl_layer = {t["title_line_id"]: t["layer"] for t in seed["title_lines"]}

    holders = []
    voc_excluded = []
    shards_raw = {}

    for h in seed["holders"]:
        hid = h["holder_id"]
        if h["holder_kind"] == "EUROPEAN_BESTOWED":
            voc_excluded.append({"id": hid, "label": h["source_form"], "reason": "EUROPEAN_BESTOWED"})
            continue
        pid = v1_place_by_hid.get(hid, "PLACE:UMUM")
        if pid not in POLITY_TOPOLOGY:
            pid = "PLACE:UMUM"
        y0, y1 = _parse_period(h["period"])
        role = _classify_role(h, pid)
        layer = tl_layer.get(h.get("title_line_id"), "LOCAL_GELAR")
        holders.append({
            "holder_id": hid,
            "display_label": _short_label(h["source_form"]),
            "source_form": h["source_form"],
            "role_class": role,
            "holder_kind": h["holder_kind"],
            "identity_status": h["identity_status"],
            "epistemic_layer": layer,
            "place_id": pid,
            "y0": y0,
            "y1": y1,
            "title_line_id": h.get("title_line_id"),
            "polity": h.get("polity", "OTHER"),
            "note": h.get("note", ""),
        })
        shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
        shards_raw[pid]["holders"].append({
            "id": hid,
            "label": h["source_form"],
            "period": h["period"],
            "role_class": role,
            "identity_status": h["identity_status"],
            "note": h.get("note", ""),
            "evidence": h.get("evidence", [])[:3],
        })

    for pid, ats in v1_attest_by_place.items():
        if pid in POLITY_TOPOLOGY:
            shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
            shards_raw[pid]["attestations"] = sorted(ats, key=lambda x: x["year"])[:80]

    # Kurasi Ranji Matrilineal Natal-Air Bangis-Sapuluah Buah Bandar (NA 8553_0445-0446, HTR_CHECKED)
    natal_quote = "uyt hoofde van de vrouwelijke Linie naar de absoluten over al in usance zynde practijk bij den inlander (NA 8553_0446 L87-97)."
    natal_holders_spec = [
        ("H:NATAL_1693_RADIA_INDRA_SOUTHAN", "Radia Indra Southan & Baginda (Eerste Regent Natal, 1693)", "PLACE:NATAL", 1693, 1693, "REGENT", "L4-L16", "Regent perdana Natal (kontrak 1 Feb 1693), berasal dari tanah Batak, beristri Baginda dan beranak dua putri: Siberia (sulung) & Sirinatta (bungsu)."),
        ("H:NATAL_1710_SIBERIA", "Siberia (Putri Sulung Radia Indra Southan)", "PLACE:NATAL", 1705, 1720, "OTHER", "L15-L37", "Putri sulung Radia Indra Southan & Baginda dalam ranji 27 Des 1751; melahirkan Titanti & Sinakat."),
        ("H:NATAL_1710_SIRINATTA", "Sirinatta & Dato Nachoda Boentje van Nilabo", "PLACE:NATAL", 1705, 1720, "OTHER", "L14-L39", "Putri bungsu Radia Indra Southan; menikah dengan Dato Nachoda Boentje dari Nilabo dan melahirkan Sinagara serta Radja Putich."),
        ("H:NATAL_1725_RADJA_PUTICH", "Radja Putich (Hoofdregent Natal, wafat tanpa keturunan)", "PLACE:NATAL", 1720, 1740, "REGENT", "L37-L69", "Putra Sirinatta; pernah menjabat hoofd regent Natal lalu wafat tanpa keturunan."),
        ("H:NATAL_1725_SINAGARA", "Sinagara & Tidaja van Nilabo (orang tua Pipitha)", "PLACE:NATAL", 1725, 1751, "REGENT", "L35-L85", "Putri Sirinatta; menikah dengan Tidaja dari Nilabo dan melahirkan Pipitha; Tidaja menguasai jabatan hooft regent Natal."),
        ("H:BANDAR_X_1700_AYAH_SAPULUAH", "Leluhur dari Sapuluboa Bandhara (Minangkabau)", "PLACE:BANDAR_X", 1700, 1720, "OTHER", "L44-L54", "Ayah Dato Bazaar Hasja Barad dan Dato Sirinarg Pandjang yang disebut berasal dari 'uijt de Sapuluboa bandhara uijt 't rijk van minangcabo'."),
        ("H:AIR_BANGIS_1705_IBU_PATIH_BUBUR", "Perempuan Patih Bubur (Wilayah Air Bangis)", "PLACE:AIR_BANGIS", 1705, 1725, "OTHER", "L50-L59", "Ibu dari Dato Bazaar Hasja Barad dan Dato Sirinarg Pandjang; tercatat sebagai 'een vrouws persoon van Patih Bubur in het gebiet van Aijer Banges'."),
        ("H:NATAL_1730_DATO_BAZAAR_HASJA_BARAD", "Dato Bazaar Hasja Barad & Titanti", "PLACE:NATAL", 1725, 1745, "PENGHULU", "L34-L45", "Saudara kandung Dato Sirinarg Pandjang dari ayah asal Sapuluboa Bandhara dan ibu Patih Bubur (Air Bangis); menikah dengan Titanti (putri Siberia)."),
        ("H:NATAL_1730_DATO_SIRINARG_PANDJANG", "Dato Sirinarg Pandjang & Sinakat", "PLACE:NATAL", 1725, 1745, "PENGHULU", "L34-L45", "Saudara kandung Dato Bazaar Hasja Barad dari ayah asal Sapuluboa Bandhara dan ibu Patih Bubur (Air Bangis); menikah dengan Sinakat (putri Siberia)."),
        ("H:NATAL_1751_BAGINDA_MAHARADJA_LELLO", "Baginda Maharadja Lello (Ranji Matrilineal Natal 1751)", "PLACE:NATAL", 1751, 1751, "REGENT", "L67-L97", "Pemohon sah jabatan hoofd regent Natal pada 27 Des 1751 atas dasar garis perempuan (vrouwelijke Linie); tercatat sebagai hoofdregent Natal pada CD6 (1760)."),
    ]
    for hid, lbl, pid, y0, y1, role, loc_lines, note_s in natal_holders_spec:
        period_str = f"{y0}" if y0 == y1 else f"{y0}-{y1}"
        holders.append({
            "holder_id": hid,
            "display_label": _short_label(lbl),
            "source_form": lbl,
            "role_class": role,
            "holder_kind": "NAMED_INDIVIDUAL",
            "identity_status": "UNRESOLVED",
            "epistemic_layer": "HTR_CHECKED_GENEALOGY",
            "place_id": pid,
            "y0": y0,
            "y1": y1,
            "title_line_id": None,
            "polity": pid,
            "note": f"{note_s} Gelar bukan identitas lintas wilayah.",
        })
        shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
        shards_raw[pid]["holders"].append({
            "id": hid,
            "label": lbl,
            "period": period_str,
            "role_class": role,
            "identity_status": "UNRESOLVED",
            "note": f"{note_s} (HTR_CHECKED Gelombang 4 IIIF).",
            "evidence": [{
                "locator": {"file": "data/research/htr_extracts/NL-HaNA_1.04.02_8553_0446.txt", "lines": loc_lines},
                "quote": natal_quote,
            }],
        })

    # Edges: KIN + TITLE_CHAIN + TRANSITION + EXILE_ARC + SMUGGLING_ARC
    edges = []
    kin_touch = set()
    for k in seed["kin_edges"]:
        edges.append({
            "edge_id": k["edge_id"],
            "from_id": k["from_id"],
            "to_id": k["to_id"],
            "edge_kind": "KIN",
            "relation_type": k.get("relation_type", "OTHER"),
            "confidence": k.get("confidence", "MEDIUM"),
            "caution": "Istilah kerabat berasal dari laporan VOC, bukan silsilah adat terkonfirmasi.",
        })
        kin_touch.update([k["from_id"], k["to_id"]])

    natal_kin_edges = [
        ("KIN:NAT8553:01", "H:NATAL_1693_RADIA_INDRA_SOUTHAN", "H:NATAL_1710_SIBERIA", "PARENT_OF"),
        ("KIN:NAT8553:02", "H:NATAL_1693_RADIA_INDRA_SOUTHAN", "H:NATAL_1710_SIRINATTA", "PARENT_OF"),
        ("KIN:NAT8553:03", "H:NATAL_1710_SIRINATTA", "H:NATAL_1725_SINAGARA", "PARENT_OF"),
        ("KIN:NAT8553:04", "H:NATAL_1710_SIRINATTA", "H:NATAL_1725_RADJA_PUTICH", "PARENT_OF"),
        ("KIN:NAT8553:05", "H:BANDAR_X_1700_AYAH_SAPULUAH", "H:NATAL_1730_DATO_BAZAAR_HASJA_BARAD", "PARENT_OF"),
        ("KIN:NAT8553:06", "H:BANDAR_X_1700_AYAH_SAPULUAH", "H:NATAL_1730_DATO_SIRINARG_PANDJANG", "PARENT_OF"),
        ("KIN:NAT8553:07", "H:AIR_BANGIS_1705_IBU_PATIH_BUBUR", "H:NATAL_1730_DATO_BAZAAR_HASJA_BARAD", "PARENT_OF"),
        ("KIN:NAT8553:08", "H:AIR_BANGIS_1705_IBU_PATIH_BUBUR", "H:NATAL_1730_DATO_SIRINARG_PANDJANG", "PARENT_OF"),
        ("KIN:NAT8553:09", "H:NATAL_1710_SIBERIA", "H:NATAL_1730_DATO_BAZAAR_HASJA_BARAD", "MATRILINEAL_LINE"),
        ("KIN:NAT8553:10", "H:NATAL_1730_DATO_SIRINARG_PANDJANG", "H:NATAL_1751_BAGINDA_MAHARADJA_LELLO", "MATRILINEAL_CLAIM"),
    ]
    for eid, src_id, dst_id, rel_type in natal_kin_edges:
        edges.append({
            "edge_id": eid,
            "from_id": src_id,
            "to_id": dst_id,
            "edge_kind": "KIN",
            "relation_type": rel_type,
            "confidence": "HIGH",
            "caution": "Diagram silsilah matrilineal tertulis Baginda Maharadja Lello kepada Dewan Padang (NA 8553_0445-0446, 27 Des 1751, HTR_CHECKED).",
        })
        kin_touch.update([src_id, dst_id])

    # TITLE_CHAIN
    by_line = {}
    for h in holders:
        tid = h.get("title_line_id")
        if tid:
            key = (tid, h["place_id"]) if tid == "TITLE:RADJA_NANGSATTI" else (tid, None)
            if tid == "TITLE:RADJA_NANGSATTI" and h["place_id"] == "PLACE:UMUM":
                continue
            by_line.setdefault(key, []).append(h)
    for (tid, _), arr in sorted(by_line.items()):
        arr.sort(key=lambda x: (x["y0"], x["holder_id"]))
        for i in range(len(arr) - 1):
            edges.append({
                "edge_id": f"TC:{tid}:{i+1}",
                "from_id": arr[i]["holder_id"],
                "to_id": arr[i + 1]["holder_id"],
                "edge_kind": "TITLE_CHAIN",
                "relation_type": "TITLE_CHAIN",
                "confidence": "MEDIUM",
                "caution": "Rantai garis gelar menurut urutan tahun (bukan suksesi dan bukan identitas orang yang sama).",
            })

    # Regen councils, lifelines, transitions
    for c in regen.get("councils", []):
        pid = REGEN_NODE_TO_PLACE.get(c.get("node_id"), "PLACE:PADANG")
        shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
        shards_raw[pid]["councils"].append(c)

    for tr in regen.get("transitions", []):
        pid = REGEN_NODE_TO_PLACE.get(tr.get("node_id"), "PLACE:PADANG")
        shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
        shards_raw[pid]["transitions"].append(tr)

    # Diaspora exile arcs
    exile_places_touch = set()
    for v in dias.get("voyages", []):
        src = DIASPORA_NODE_TO_PLACE.get(v.get("from_node_id"))
        dst = DIASPORA_NODE_TO_PLACE.get(v.get("to_node_id"))
        if src and dst and src != dst and src in POLITY_TOPOLOGY and dst in POLITY_TOPOLOGY:
            edges.append({
                "edge_id": f"EX:{v['voyage_id']}",
                "from_id": src,
                "to_id": dst,
                "edge_kind": "EXILE_ARC" if v.get("stream_type") == "EXILE_FORCED" else "RANTAU_ARC",
                "year": int(v["year"]) if str(v.get("year", "")).isdigit() else 1705,
                "label": v.get("summary_id", ""),
                "locator": v.get("locator", ""),
                "caution": "Rute pelayaran/pengasingan lintas korpus diaspora Minangkabau.",
            })
            exile_places_touch.update([src, dst])
            shards_raw.setdefault(src, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
            shards_raw[src]["exiles"].append(v)

    # Smuggling arcs (from regen_bundle)
    smug_arcs = [
        ("SMUG:PATAPAHAN_SIAK", "PLACE:PAGARUYUNG", "PLACE:SIAK_KUANTAN", 1752, "Penyelundupan emas jalur darat timur Patapahan–Kampar–Siak (inv. 8552, 8569)"),
        ("SMUG:NATAL_EIC", "PLACE:BAROS", "PLACE:NATAL", 1755, "Aliran emas & lada pesisir utara ke pos EIC Inggris Natal–Bengkulu"),
        ("SMUG:ACEH_NORTH", "PLACE:TIKU", "PLACE:ACEH", 1688, "Jalur perlawanan niaga pesisir utara ke Aceh"),
    ]
    for eid, s, d, yr, lbl in smug_arcs:
        edges.append({
            "edge_id": eid, "from_id": s, "to_id": d,
            "edge_kind": "SMUGGLING_ARC", "year": yr, "label": lbl,
            "caution": "Jalur perlawanan dagang berdasarkan laporan pengawasan VOC.",
        })

    # Polities
    holder_counts = {}
    for h in holders:
        holder_counts[h["place_id"]] = holder_counts.get(h["place_id"], 0) + 1

    polities = []
    for pid, (lbl, mzone, px, pz) in POLITY_TOPOLOGY.items():
        n_h = holder_counts.get(pid, 0)
        n_ex = len(shards_raw.get(pid, {}).get("exiles", []))
        if n_h == 0 and n_ex == 0 and pid not in MAJOR_FLOOR_LABELS:
            continue
        c_list = shards_raw.get(pid, {}).get("councils", [])
        polities.append({
            "polity_id": pid,
            "label": lbl,
            "macro_zone": mzone,
            "x": px,
            "z": pz,
            "n_holders": n_h,
            "n_exiles": n_ex,
            "council_badge": c_list[0]["council_size"] if c_list else "",
            "major_label": pid in MAJOR_FLOOR_LABELS,
            "shard_slug": pid.replace("PLACE:", "").lower(),
        })

    tl_records = regen.get("models", {}).get("tenure_lifelines", {}).get("records", [])
    lf_links, recon = reconcile_elites(regen.get("elites", []), tl_records, holders)
    for r in tl_records:
        pid = REGEN_NODE_TO_PLACE.get(r.get("polity"), "PLACE:PADANG")
        item = dict(r)
        if r["id"] in lf_links:
            item.update(lf_links[r["id"]])
        shards_raw.setdefault(pid, {"holders": [], "attestations": [], "councils": [], "transitions": [], "lifelines": [], "exiles": []})
        shards_raw[pid]["lifelines"].append(item)

    analytics, holder_scores, place_scores = compute_analytics(holders, edges, polities, regen.get("models", {}))
    analytics["spelling_reconciliation"] = recon

    for p in polities:
        p["betweenness_nx"] = place_scores.get(p["polity_id"], 0.0)

    elite_holder_ids = set(recon.get("elite_links", {}).values())
    for h in holders:
        hid = h["holder_id"]
        b = holder_scores.get(hid, 0.0)
        h["betweenness_nx"] = b
        if hid in elite_holder_ids or hid in kin_touch or b > 0 or h["y0"] >= 1775 or "regen_penghulu_sync" in h["note"]:
            h["lod_tier"] = 0
        elif h["title_line_id"] is not None or h["role_class"] in ("PANGLIMA", "REGENT"):
            h["lod_tier"] = 1
        else:
            h["lod_tier"] = 2

    tour_chapters = [
        {
            "num": 1, "era": "1663–1665", "title": "Kontrak Painan & Warisan Panglima",
            "year": 1665, "lens": "role", "focus_polity": "PLACE:PAINAN",
            "camera": [46.0, 38.0, 48.0], "target": [38.0, 18.0, 8.0],
            "summary": "Melalui Perjanjian Painan (1663) dan pengusiran garnisun Aceh (1665), VOC mewarisi struktur Panglima di pesisir barat sambil berhadapan dengan dewan penghulu lokal.",
        },
        {
            "num": 2, "era": "1683–1687", "title": "Limo Kaum, Pagaruyung, & Rantau Timur Patapahan",
            "year": 1685, "lens": "role", "focus_polity": "PLACE:SIAK_KUANTAN",
            "camera": [36.0, 56.0, 18.0], "target": [26.0, 42.0, -18.0],
            "summary": "Pada dekade 1680-an, klaim gelar raja muncul di berbagai arena pesisir dan Darek, sementara Dato Bendahara Patapahan menjaga jalur niaga Rantau Timur dan melapor ke Pagaruyung.",
        },
        {
            "num": 3, "era": "1705–1759", "title": "Dari Panglima ke Regen Bergaji & Dewan Penghulu",
            "year": 1705, "lens": "role", "focus_polity": "PLACE:PADANG",
            "camera": [22.0, 86.0, 52.0], "target": [14.0, 62.0, 8.0],
            "summary": "Setelah kejatuhan Radja Alam (1705), VOC menggeser puncak kepemimpinan pribumi ke Regen ber-recognitie dengan kriteria bequaamste & naaste, menjepit penghulu antara legitimasi nagari dan Kompeni.",
        },
        {
            "num": 4, "era": "1712–1764", "title": "Pembuangan Lintas Samudra & Jalur Penyelundupan",
            "year": 1714, "lens": "exile", "focus_polity": "PLACE:SILLIDA",
            "camera": [15.0, 96.0, 74.0], "target": [10.0, 66.0, 6.0],
            "summary": "Elite yang dimakzulkan dibuang ke Batavia, Banda, Tanjung Harapan, hingga Sungai Pagu, sementara jaringan niaga lokal mengalirkan emas dan lada ke jalur timur Patapahan–Siak serta pos Inggris Natal.",
        },
        {
            "num": 5, "era": "1781–1793", "title": "Senja VOC Padang & Panggung Akhir Abad ke-18",
            "year": 1781, "lens": "centrality", "focus_polity": "PLACE:PADANG",
            "camera": [24.0, 146.0, 46.0], "target": [10.0, 128.0, 8.0],
            "summary": "Menjelang akhir abad ke-18, perebutan kursi Panglima/Regent Padang terus berlangsung di tengah peralihan kuasa ke Inggris (1781) dan Prancis (1793), melibatkan Radja Djalil, Radja Djohan, dan Radja di Ilir.",
        },
        {
            "num": 6, "era": "1693–1751", "title": "Ranji Matrilineal Natal–Air Bangis–Sapuluah Buah Bandar",
            "year": 1751, "lens": "archive", "focus_polity": "PLACE:NATAL",
            "camera": [-28.0, 108.0, 56.0], "target": [-34.0, 96.0, 8.0],
            "summary": "Silsilah 27 Des 1751 (NA 8553_0445–0446) melacak keturunan Radia Indra Southan di Natal yang bersambung dengan perantau Sapuluah Buah Bandar dan perempuan Patih Bubur (Air Bangis) atas dasar hak garis perempuan.",
        },
    ]

    bundle = {
        "meta": {
            "schema": "ranji_v2/1",
            "seed_sha256": hashlib.sha256(seed_raw).hexdigest(),
            "year_range": [1600, 1799],
            "epistemic_notice": "Gelar bukan identitas individu; seluruh pemegang berstatus UNRESOLVED. Rantai gelar tidak bermakna suksesi.",
        },
        "polities": polities,
        "holders": holders,
        "voc_excluded": voc_excluded,
        "edges": edges,
        "analytics": analytics,
        "tour_chapters": tour_chapters,
        "shards_raw": shards_raw,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT_PATH.relative_to(ROOT)} (holders={len(holders)}, polities={len(polities)}, edges={len(edges)})")


if __name__ == "__main__":
    main()
