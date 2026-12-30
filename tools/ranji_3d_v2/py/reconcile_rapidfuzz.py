"""Rekonsiliasi ejaan lintas korpus Regen x Penghulu <-> Adat Tree menggunakan rapidfuzz."""
import re


def _norm(s: str) -> str:
    return re.sub(r"\([^)]*\)", " ", (s or "").lower()).replace("-", " ").strip()


def _years_from_label(s: str) -> tuple[int, int]:
    ys = [int(x) for x in re.findall(r"\b(1[67]\d{2})\b", s or "")]
    return (min(ys), max(ys)) if ys else (1600, 1799)


NODE_PLACE_MAP = {
    "PADANG": {"PLACE:PADANG", "PLACE:PAUH"},
    "SALIDO": {"PLACE:SILLIDA", "PLACE:TAMBANG_SALIDO", "PLACE:PULAU_CINGKUK"},
    "PAINAN": {"PLACE:PAINAN"},
    "INDRAPURA": {"PLACE:INDRAPURA"},
    "PARIAMAN": {"PLACE:PRIAMAN"},
    "TIKU": {"PLACE:TIKU"},
    "BARUS": {"PLACE:BAROS"},
    "PATAPAHAN_KAMPAR": {"PLACE:SIAK_KUANTAN", "PLACE:LUAR"},
    "SIAK_MALAKA": {"PLACE:SIAK_KUANTAN", "PLACE:MALAKA", "PLACE:LUAR"},
    "TARUSAN_BAYANG": {"PLACE:TARUSAN", "PLACE:BAYANG"},
    "BANDA_AIR_HAJI": {"PLACE:AIR_HAJI", "PLACE:BANDAR_X"},
    "SUNGAI_PAGU": {"PLACE:SUNGAI_PAGU"},
    "LIMO_KAUM": {"PLACE:LIMO_KAUM"},
    "PAGARUYUNG": {"PLACE:PAGARUYUNG", "PLACE:SURUASO", "PLACE:MINANGKABAU"},
    "BATAVIA": {"PLACE:BATAVIA", "PLACE:LUAR"},
}


def reconcile_elites(elites: list[dict], lifelines: list[dict], holders: list[dict]) -> tuple[dict, dict]:
    """Cocokkan ejaan tokoh Regen x Penghulu terhadap pemegang 3D; kembalikan (lf_links, summary)."""
    try:
        from rapidfuzz import fuzz
    except ImportError:
        return {}, {"available": False, "matched_count": 0, "total_elites": len(elites), "variant_pairs": []}

    def best_match(name: str, node_id: str, y0: int, y1: int):
        target_places = NODE_PLACE_MAP.get(node_id, set())
        q = _norm(name)
        best = None
        for h in holders:
            if h["y1"] < y0 - 15 or h["y0"] > y1 + 15:
                continue
            cand = _norm(h["source_form"])
            base = float(fuzz.token_set_ratio(q, cand))
            bonus = 12.0 if h["place_id"] in target_places else 0.0
            score = base + bonus
            if base >= 64.0 and (best is None or score > best[0]):
                best = (score, base, h)
        return best

    variant_pairs = []
    elite_links = {}
    matched_count = 0
    for e in elites:
        y0, y1 = _years_from_label(e.get("period_label", ""))
        best = best_match(e.get("display_name", ""), e.get("node_id", ""), y0, y1)
        if best:
            matched_count += 1
            _, raw_score, h = best
            elite_links[e["elite_id"]] = h["holder_id"]
            variant_pairs.append({
                "elite_id": e["elite_id"],
                "regen_name": e["display_name"],
                "holder_id": h["holder_id"],
                "holder_label": h["source_form"],
                "place_id": h["place_id"],
                "similarity": round(raw_score, 1),
            })

    lf_links = {}
    for r in lifelines:
        best = best_match(r.get("name", ""), r.get("polity", ""), r.get("start_year", 1600), r.get("end_year", 1799))
        if best:
            _, _, h = best
            lf_links[r["id"]] = {"matched_holder_id": h["holder_id"], "matched_place_id": h["place_id"]}

    variant_pairs.sort(key=lambda x: (-x["similarity"], x["elite_id"]))
    return lf_links, {
        "available": True,
        "engine": "rapidfuzz.fuzz.token_set_ratio",
        "total_elites": len(elites),
        "matched_count": matched_count,
        "unmatched_count": len(elites) - matched_count,
        "elite_links": elite_links,
        "variant_pairs": variant_pairs[:18],
        "caution": "Pencocokan ejaan membantu navigasi lintas korpus; kemiripan ortografi bukan penyatuan identitas historis.",
    }
