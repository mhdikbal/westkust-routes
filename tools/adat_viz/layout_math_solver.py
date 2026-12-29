"""Eksperimen & Tolok Ukur Pemodelan Matematis Tata Letak Ranji 2D/3D (Python: scipy, networkx, igraph, numpy).

Read-only terhadap tools/adat_viz/data/viz_data.json; menulis ringkasan angka ke
tools/adat_viz/data/layout_math_benchmark.json tanpa menyentuh UI ataupun viz_data.json.
"""
from __future__ import annotations

import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path

import igraph as ig
import networkx as nx
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.stats import gaussian_kde

ROOT = Path(__file__).resolve().parents[2]
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
OUT_BENCH = ROOT / "tools/adat_viz/data/layout_math_benchmark.json"

CARD_W = 220.0
CARD_H = 76.0
GAP_X = 24.0
GAP_Y = 26.0
MIN_SEP_X = CARD_W + GAP_X
MIN_SEP_Y = CARD_H + GAP_Y
R_MIN_3D = 2.4


# ---------------------------------------------------------------------------
# 1. Monotone KDE-CDF PCHIP Time Warping
# ---------------------------------------------------------------------------
def build_time_warp(years_arr: np.ndarray, alpha: float = 0.65, height: float = 180.0, y_min: int = 1600, y_max: int = 1799):
    grid = np.arange(y_min, y_max + 1, dtype=float)
    lin = (grid - y_min) / (y_max - y_min)
    if alpha <= 0.0:
        vals = height * lin
    else:
        kde = gaussian_kde(years_arr.astype(float), bw_method=0.18)
        pdf = kde(grid)
        cdf = np.cumsum(pdf)
        cdf = (cdf - cdf[0]) / max(1e-12, (cdf[-1] - cdf[0]))
        vals = height * ((1.0 - alpha) * lin + alpha * cdf)
    return PchipInterpolator(grid, vals)


def benchmark_time_warping(holders: list[dict]) -> list[dict]:
    years = np.array([h["period"][0] for h in holders], dtype=float)
    grid = np.arange(1600, 1800, dtype=float)
    out = []
    for alpha in (0.0, 0.50, 0.65, 0.75):
        fn = build_time_warp(years, alpha=alpha, height=180.0)
        ys_grid = fn(grid)
        diffs = np.diff(ys_grid)
        y_1705, y_1717 = float(fn(1705)), float(fn(1717))
        y_1765, y_1799 = float(fn(1765)), float(fn(1799))
        # Kepadatan maksimum per 1 satuan tinggi (bin 1 unit)
        h_ys = fn(years)
        bins = Counter(int(math.floor(v)) for v in h_ys)
        out.append({
            "alpha": alpha,
            "strictly_monotone": bool(np.all(diffs > 0)),
            "min_dy_per_year": round(float(np.min(diffs)), 4),
            "share_1705_1717_pct": round((y_1717 - y_1705) / 180.0 * 100.0, 2),
            "share_1765_1799_pct": round((y_1799 - y_1765) / 180.0 * 100.0, 2),
            "max_holders_per_unit_y": max(bins.values()),
            "p95_holders_per_unit_y": round(float(np.percentile(list(bins.values()), 95)), 2),
        })
    return out


# ---------------------------------------------------------------------------
# 2. Exact VPSC 1D Separation Projection (Pool-Adjacent-Violators, O(n) exact)
# ---------------------------------------------------------------------------
def vpsc_separate_1d(targets: np.ndarray, min_sep: float) -> np.ndarray:
    """Selesaikan min sum (x_i - t_i)^2 s.t. x_{i+1} - x_i >= min_sep secara eksak dalam O(n)."""
    n = len(targets)
    if n <= 1:
        return targets.copy()
    # Substitusi z_i = x_i - i * min_sep -> z_i tak menurun (isotonic regression / PAV)
    shift = np.arange(n, dtype=float) * min_sep
    z_tgt = targets - shift
    # Pool-Adjacent-Violators: tiap blok = [sum_val, count, start_idx, end_idx]
    blocks: list[list[float]] = []
    for i, val in enumerate(z_tgt):
        blocks.append([float(val), 1.0, i, i])
        while len(blocks) >= 2:
            b1 = blocks[-2]
            b2 = blocks[-1]
            if b1[0] / b1[1] > b2[0] / b2[1]:
                b1[0] += b2[0]
                b1[1] += b2[1]
                b1[3] = b2[3]
                blocks.pop()
            else:
                break
    z_opt = np.empty(n, dtype=float)
    for s, c, a, b in blocks:
        z_opt[int(a) : int(b) + 1] = s / c
    return z_opt + shift


# ---------------------------------------------------------------------------
# 3. Geometry Metrics: Exact Segment Crossings & Card Overlaps
# ---------------------------------------------------------------------------
def _ccw(ax, ay, bx, by, cx, cy):
    return (cy - ay) * (bx - ax) > (by - ay) * (cx - ax)


def _segments_cross(p1, p2, p3, p4) -> bool:
    return (_ccw(*p1, *p3, *p4) != _ccw(*p2, *p3, *p4)) and (_ccw(*p1, *p2, *p3) != _ccw(*p1, *p2, *p4))


def evaluate_2d_layout(pos: dict[str, tuple[float, float]], edges: list[tuple[str, str]], runtime_ms: float) -> dict:
    # 1. Card overlaps (bounding box CARD_W x CARD_H)
    ids = list(pos.keys())
    overlaps = 0
    for i in range(len(ids)):
        xi, yi = pos[ids[i]]
        for j in range(i + 1, len(ids)):
            xj, yj = pos[ids[j]]
            if abs(xi - xj) < CARD_W - 0.5 and abs(yi - yj) < CARD_H - 0.5:
                overlaps += 1

    # 2. Exact edge crossings (non-incident edges)
    valid_e = [(u, v) for (u, v) in edges if u in pos and v in pos and u != v]
    crossings = 0
    edge_lens = []
    for i, (u1, v1) in enumerate(valid_e):
        p1, p2 = pos[u1], pos[v1]
        edge_lens.append(math.hypot(p2[0] - p1[0], p2[1] - p1[1]))
        for j in range(i + 1, len(valid_e)):
            u2, v2 = valid_e[j]
            if u1 in (u2, v2) or v1 in (u2, v2):
                continue
            p3, p4 = pos[u2], pos[v2]
            if _segments_cross(p1, p2, p3, p4):
                crossings += 1

    xs = [p[0] for p in pos.values()] or [0.0]
    ys = [p[1] for p in pos.values()] or [0.0]
    return {
        "n_nodes": len(pos),
        "n_edges": len(valid_e),
        "edge_crossings": crossings,
        "card_overlaps": overlaps,
        "mean_edge_len_px": round(float(np.mean(edge_lens)), 1) if edge_lens else 0.0,
        "total_edge_len_px": round(float(np.sum(edge_lens)), 1) if edge_lens else 0.0,
        "canvas_w": round(max(xs) - min(xs) + CARD_W, 1),
        "canvas_h": round(max(ys) - min(ys) + CARD_H, 1),
        "runtime_ms": round(runtime_ms, 2),
    }


def _classify_role_simple(h: dict) -> int:
    lbl = (h.get("label") or "").lower()
    tid = h.get("title_line_id") or ""
    if "panglima" in lbl or "PANGLIMA" in tid or "SIRY_NARA" in tid:
        return 1
    if "regent" in lbl or tid == "TITLE:REGENT":
        return 2
    if "ponglou" in lbl or "penghulu" in lbl or "mantri" in lbl or "bandhara" in lbl or tid in ("TITLE:PENGHULU_PONGLOU", "TITLE:MANTRI", "TITLE:BENDAHARA"):
        return 3
    if h.get("place_id") in ("PLACE:PAGARUYUNG", "PLACE:SURUASO", "PLACE:LIMO_KAUM", "PLACE:MINANGKABAU"):
        return 0
    return 4


def layout_baseline_role_grid(nodes: list[dict]) -> dict[str, tuple[float, float]]:
    buckets = defaultdict(list)
    for h in sorted(nodes, key=lambda x: (x["period"][0], x["id"])):
        buckets[_classify_role_simple(h)].append(h)
    pos = {}
    for col_i, (_, arr) in enumerate(sorted(buckets.items())):
        x = col_i * MIN_SEP_X
        for row_i, h in enumerate(arr):
            pos[h["id"]] = (x, row_i * MIN_SEP_Y)
    return pos


def layout_scipy_barycenter_vpsc(nodes: list[dict], edges: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    """Sugiyama murni Python/SciPy: layer kronologis, 8 sweep barycenter, proyeksi eksak VPSC."""
    nmap = {h["id"]: h for h in nodes}
    adj = defaultdict(list)
    for u, v in edges:
        if u in nmap and v in nmap and u != v:
            adj[u].append(v)
            adj[v].append(u)

    # Assign layers by distinct sorted years (compact monotone layers)
    uniq_years = sorted({h["period"][0] for h in nodes})
    yr_to_layer = {y: i for i, y in enumerate(uniq_years)}
    layers: list[list[str]] = [[] for _ in uniq_years]
    for h in sorted(nodes, key=lambda x: (x["period"][0], x["id"])):
        layers[yr_to_layer[h["period"][0]]].append(h["id"])

    # Initial x order
    x_pos = {}
    for L in layers:
        for i, hid in enumerate(L):
            x_pos[hid] = i * MIN_SEP_X

    # 8 sweeps (down + up) barycenter ordering + exact VPSC separation
    for sweep in range(8):
        rng = range(len(layers)) if sweep % 2 == 0 else range(len(layers) - 1, -1, -1)
        for li in rng:
            L = layers[li]
            if not L:
                continue
            bary = []
            for idx, hid in enumerate(L):
                nbs = [x_pos[nb] for nb in adj[hid] if nb in x_pos and yr_to_layer[nmap[nb]["period"][0]] != li]
                score = float(np.mean(nbs)) if nbs else x_pos[hid]
                bary.append((score, idx, hid))
            bary.sort(key=lambda t: (t[0], t[1]))
            ordered = [t[2] for t in bary]
            layers[li] = ordered
            targets = np.array([t[0] for t in bary], dtype=float)
            xs = vpsc_separate_1d(targets, MIN_SEP_X)
            # Center gently around 0
            xs -= np.mean(xs)
            for hid, xv in zip(ordered, xs):
                x_pos[hid] = float(xv)

    pos = {}
    for li, L in enumerate(layers):
        y = li * MIN_SEP_Y
        for hid in L:
            pos[hid] = (x_pos[hid], y)
    return pos


def layout_igraph_sugiyama(nodes: list[dict], edges: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    """Sugiyama C-core (igraph) diikuti proyeksi VPSC agar 0 tumpukan kartu 220x76."""
    ordered = sorted(nodes, key=lambda x: (x["period"][0], x["id"]))
    idx_of = {h["id"]: i for i, h in enumerate(ordered)}
    uniq_years = sorted({h["period"][0] for h in ordered})
    yr_to_layer = {y: i for i, y in enumerate(uniq_years)}
    layer_vec = [yr_to_layer[h["period"][0]] for h in ordered]

    g = ig.Graph(n=len(ordered), directed=True)
    e_pairs = []
    for u, v in edges:
        if u in idx_of and v in idx_of and u != v:
            iu, iv = idx_of[u], idx_of[v]
            if layer_vec[iu] <= layer_vec[iv]:
                e_pairs.append((iu, iv))
            else:
                e_pairs.append((iv, iu))
    if e_pairs:
        g.add_edges(e_pairs)

    lay = g.layout_sugiyama(layers=layer_vec, maxiter=200)
    coords = lay.coords[: len(ordered)]

    # Kelompokkan per layer dan terapkan VPSC 1D eksak di atas urutan X dari igraph Sugiyama
    by_layer: dict[int, list[tuple[float, str]]] = defaultdict(list)
    for i, h in enumerate(ordered):
        by_layer[layer_vec[i]].append((float(coords[i][0]) * MIN_SEP_X, h["id"]))

    pos = {}
    for li, arr in by_layer.items():
        arr.sort(key=lambda t: (t[0], t[1]))
        targets = np.array([t[0] for t in arr], dtype=float)
        xs = vpsc_separate_1d(targets, MIN_SEP_X)
        xs -= np.mean(xs)
        y = li * MIN_SEP_Y
        for (_, hid), xv in zip(arr, xs):
            pos[hid] = (float(xv), y)
    return pos


def layout_igraph_component_sugiyama(nodes: list[dict], edges: list[tuple[str, str]]) -> dict[str, tuple[float, float]]:
    """Dekomposisi komponen terhubung -> Sugiyama C (igraph) per komponen + VPSC + pengepakan horizontal."""
    nmap = {h["id"]: h for h in nodes}
    G = nx.Graph()
    for h in nodes:
        G.add_node(h["id"])
    for u, v in edges:
        if u in nmap and v in nmap and u != v:
            G.add_edge(u, v)

    comps = sorted(nx.connected_components(G), key=lambda c: (-len(c), min(nmap[x]["period"][0] for x in c), sorted(c)[0]))
    # Kelompokkan isolate ke dalam 1 blok rapi di sisi kanan agar tidak melintasi sisi komponen
    connected_comps = [c for c in comps if len(c) > 1]
    iso_ids = [next(iter(c)) for c in comps if len(c) == 1]

    pos: dict[str, tuple[float, float]] = {}
    cursor_x = 0.0
    comp_gap = MIN_SEP_X * 0.65

    for comp in connected_comps:
        sub_nodes = [nmap[hid] for hid in comp]
        sub_edges = [(u, v) for (u, v) in edges if u in comp and v in comp]
        sub_pos = layout_igraph_sugiyama(sub_nodes, sub_edges)
        xs = [p[0] for p in sub_pos.values()]
        min_x, max_x = min(xs), max(xs)
        shift_x = cursor_x - min_x
        for hid, (px, py) in sub_pos.items():
            pos[hid] = (px + shift_x, py)
        cursor_x = (max_x - min_x) + cursor_x + CARD_W + comp_gap

    if iso_ids:
        iso_nodes = sorted([nmap[hid] for hid in iso_ids], key=lambda h: (h["period"][0], h["id"]))
        cols = max(1, min(4, math.ceil(math.sqrt(len(iso_nodes)))))
        for i, h in enumerate(iso_nodes):
            c_i = i % cols
            r_i = i // cols
            pos[h["id"]] = (cursor_x + c_i * MIN_SEP_X, r_i * MIN_SEP_Y)
    return pos


def benchmark_2d_layouts(holders: list[dict], edges: list[dict]) -> dict:
    hmap = {h["id"]: h for h in holders}
    struct_edges = [(e["from"], e["to"]) for e in edges if e["type"] in ("KIN", "TITLE_CHAIN", "CANDIDATE_SAME_HOLDER") and e["from"] in hmap and e["to"] in hmap]
    kin_edges = [(e["from"], e["to"]) for e in edges if e["type"] == "KIN" and e["from"] in hmap and e["to"] in hmap]

    non_iso_ids = {u for e in struct_edges for u in e}
    kin_ids = {u for e in kin_edges for u in e}

    suites = {
        "padang_non_isolates": ([h for h in holders if h["place_id"] == "PLACE:PADANG" and h["id"] in non_iso_ids], struct_edges),
        "kin_forest_94": ([h for h in holders if h["id"] in kin_ids], kin_edges),
        "salido_all": ([h for h in holders if h["place_id"] == "PLACE:SILLIDA"], struct_edges),
        "full_non_isolates_301": ([h for h in holders if h["id"] in non_iso_ids], struct_edges),
    }

    results = {}
    for name, (sub_nodes, sub_edges) in suites.items():
        sub_ids = {h["id"] for h in sub_nodes}
        e_in = [(u, v) for (u, v) in sub_edges if u in sub_ids and v in sub_ids]
        row = {}
        for mname, fn in [
            ("baseline_role_grid", lambda: layout_baseline_role_grid(sub_nodes)),
            ("scipy_barycenter_vpsc", lambda: layout_scipy_barycenter_vpsc(sub_nodes, e_in)),
            ("igraph_sugiyama_vpsc", lambda: layout_igraph_sugiyama(sub_nodes, e_in)),
            ("igraph_component_sugiyama", lambda: layout_igraph_component_sugiyama(sub_nodes, e_in)),
        ]:
            t0 = time.perf_counter()
            pos = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            row[mname] = evaluate_2d_layout(pos, e_in, dt)
        results[name] = row
    return results


# ---------------------------------------------------------------------------
# 4. 3D Constrained Stress Majorization + KD-Tree Hard Separation
# ---------------------------------------------------------------------------
def solve_3d_layout(holders: list[dict], edges: list[dict], places: list[dict], r_min: float = R_MIN_3D) -> tuple[np.ndarray, dict]:
    t0 = time.perf_counter()
    n = len(holders)
    idx_of = {h["id"]: i for i, h in enumerate(holders)}
    pmap = {p["id"]: p for p in places}

    # Baseline v1 cluster coords
    v1_pts = np.array([[h["cluster"]["x"], h["cluster"]["y"], h["cluster"]["z"]] for h in holders], dtype=float)

    # Warped Y (locked strictly to time)
    years = np.array([h["period"][0] for h in holders], dtype=float)
    y_fn = build_time_warp(years, alpha=0.65, height=180.0)
    ys = y_fn(years)

    # Anchors from place (slot_x, lane_z)
    anchors = np.array([[pmap[h["place_id"]]["slot_x"], pmap[h["place_id"]]["lane_z"]] for h in holders], dtype=float)

    # Build weighted structural adjacency
    w_edges = []
    deg = np.zeros(n, dtype=int)
    weights_by_type = {"KIN": 3.0, "CANDIDATE_SAME_HOLDER": 2.0, "TITLE_CHAIN": 1.2}
    for e in edges:
        w = weights_by_type.get(e["type"])
        if w and e["from"] in idx_of and e["to"] in idx_of and e["from"] != e["to"]:
            iu, iv = idx_of[e["from"]], idx_of[e["to"]]
            w_edges.append((iu, iv, w))
            deg[iu] += 1
            deg[iv] += 1

    # Initial (X, Z): deterministic spiral around anchor; isolates pushed slightly wider
    xz = anchors.copy()
    cell_cnt = Counter()
    golden = 2.399963229728653
    for i, h in enumerate(holders):
        key = (h["place_id"], h["period"][0])
        k = cell_cnt[key]
        cell_cnt[key] += 1
        base_r = 2.6 if deg[i] == 0 else 0.0
        r = base_r + (1.4 * math.sqrt(k) if k > 0 else 0.0)
        ang = (k + (i % 7)) * golden
        xz[i, 0] += r * math.cos(ang)
        xz[i, 1] += r * math.sin(ang)

    # 35 iterations of constrained stress majorization in (X, Z) with anchor gravity
    target_d = 3.2
    lam_anchor = 0.35
    for _ in range(35):
        num = lam_anchor * anchors
        den = np.full(n, lam_anchor, dtype=float)
        for u, v, w in w_edges:
            diff = xz[u] - xz[v]
            dist = float(np.hypot(diff[0], diff[1]))
            if dist > 1e-6:
                scale = target_d / dist
                pu = xz[v] + diff * scale
                pv = xz[u] - diff * scale
            else:
                pu = xz[v] + np.array([target_d, 0.0])
                pv = xz[u] - np.array([target_d, 0.0])
            num[u] += w * pu
            den[u] += w
            num[v] += w * pv
            den[v] += w
        xz = num / den[:, None]

    # Hard 3D separation using scipy.spatial.cKDTree (keeping Y locked!)
    pts = np.column_stack([xz[:, 0], ys, xz[:, 1]])
    for it in range(180):
        tree = cKDTree(pts)
        pairs = tree.query_pairs(r=r_min)
        if not pairs:
            break
        disp = np.zeros((n, 2), dtype=float)
        for i, j in pairs:
            dx = pts[i, 0] - pts[j, 0]
            dy = pts[i, 1] - pts[j, 1]
            dz = pts[i, 2] - pts[j, 2]
            dist3 = math.sqrt(dx * dx + dy * dy + dz * dz)
            req_xz = math.sqrt(max(0.01, (r_min * 1.03) ** 2 - dy * dy))
            cur_xz = math.hypot(dx, dz)
            if cur_xz < 1e-6:
                ang = ((i * 37 + j * 13 + it) % 360) * math.pi / 180.0
                ux, uz = math.cos(ang), math.sin(ang)
            else:
                ux, uz = dx / cur_xz, dz / cur_xz
            push = 0.55 * max(0.05, req_xz - cur_xz)
            disp[i, 0] += ux * push
            disp[i, 1] += uz * push
            disp[j, 0] -= ux * push
            disp[j, 1] -= uz * push
        pts[:, 0] += disp[:, 0]
        pts[:, 2] += disp[:, 1]

    dt = (time.perf_counter() - t0) * 1000.0

    def _stats_3d(arr: np.ndarray, label_ms: float) -> dict:
        tr = cKDTree(arr)
        colls = len(tr.query_pairs(r=r_min))
        dists, _ = tr.query(arr, k=2)
        min_d = float(np.min(dists[:, 1]))
        kin_lens = [float(np.linalg.norm(arr[idx_of[e["from"]]] - arr[idx_of[e["to"]]])) for e in edges if e["type"] == "KIN" and e["from"] in idx_of and e["to"] in idx_of]
        drifts = np.hypot(arr[:, 0] - anchors[:, 0], arr[:, 2] - anchors[:, 1])
        return {
            "collisions_3d": colls,
            "min_pair_dist_3d": round(min_d, 3),
            "mean_kin_edge_3d_len": round(float(np.mean(kin_lens)), 2) if kin_lens else 0.0,
            "mean_anchor_drift": round(float(np.mean(drifts)), 2),
            "runtime_ms": round(label_ms, 2),
        }

    return pts, {
        "r_min_3d": r_min,
        "v1_linear_spiral": _stats_3d(v1_pts, 0.0),
        "v2_warped_stress_kdtree": _stats_3d(pts, dt),
    }


# ---------------------------------------------------------------------------
# 5. Structural Decomposition & Expandable Super-Nodes
# ---------------------------------------------------------------------------
def benchmark_decomposition(holders: list[dict], edges: list[dict]) -> dict:
    hmap = {h["id"]: h for h in holders}
    kin_ids = {u for e in edges if e["type"] == "KIN" and e["from"] in hmap and e["to"] in hmap for u in (e["from"], e["to"])}
    struct_ids = {u for e in edges if e["type"] in ("KIN", "TITLE_CHAIN", "CANDIDATE_SAME_HOLDER") and e["from"] in hmap and e["to"] in hmap for u in (e["from"], e["to"])}
    isolates = [h for h in holders if h["id"] not in struct_ids]

    def era_of(y: int) -> str:
        if y <= 1664: return "1600-1664"
        if y <= 1704: return "1665-1704"
        if y <= 1764: return "1705-1764"
        return "1765-1799"

    super_nodes = defaultdict(list)
    for h in isolates:
        super_nodes[(h["place_id"], era_of(h["period"][0]))].append(h["id"])

    n_super = len(super_nodes)
    initial_folded_total = len(struct_ids) + n_super
    reduction_pct = round((1.0 - initial_folded_total / len(holders)) * 100.0, 1)
    top_super = [
        {"place_id": pid, "era": era, "n_isolates": len(ids)}
        for (pid, era), ids in sorted(super_nodes.items(), key=lambda kv: -len(kv[1]))[:8]
    ]
    return {
        "total_holders": len(holders),
        "stratum_a_kin_nodes": len(kin_ids),
        "stratum_b_chain_non_kin": len(struct_ids - kin_ids),
        "stratum_c_isolates_raw": len(isolates),
        "stratum_c_super_nodes": n_super,
        "initial_nodes_after_folding": initial_folded_total,
        "visual_load_reduction_pct": reduction_pct,
        "top_super_nodes": top_super,
    }


def run_all() -> dict:
    v = json.loads(VIZ_PATH.read_text(encoding="utf-8"))
    holders = v["holders"]
    edges = v["edges"]
    places = v["places"]

    report = {
        "corpus": {"holders": len(holders), "edges": len(edges), "places": len(places)},
        "exp1_time_warping": benchmark_time_warping(holders),
        "exp2_2d_layouts": benchmark_2d_layouts(holders, edges),
        "exp3_3d_layout": solve_3d_layout(holders, edges, places)[1],
        "exp4_decomposition": benchmark_decomposition(holders, edges),
    }
    OUT_BENCH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    rep = run_all()
    print("=== EKSPERIMEN 1: TIME WARPING (KDE-CDF PCHIP vs LINIER) ===")
    for r in rep["exp1_time_warping"]:
        print(f"  alpha={r['alpha']:.2f} | mono={r['strictly_monotone']} | 1705-1717={r['share_1705_1717_pct']:5.1f}% | 1765-1799={r['share_1765_1799_pct']:5.1f}% | max/unit={r['max_holders_per_unit_y']:2d}")

    print("\n=== EKSPERIMEN 2: 2D LAYOUT (BASELINE vs SCIPY VPSC vs IGRAPH SUGIYAMA C) ===")
    for sname, algos in rep["exp2_2d_layouts"].items():
        print(f"  [{sname}]")
        for aname, m in algos.items():
            print(f"    {aname:24s} | cross={m['edge_crossings']:4d} | overlap={m['card_overlaps']:2d} | mean_len={m['mean_edge_len_px']:6.1f}px | {m['runtime_ms']:6.2f}ms")

    print("\n=== EKSPERIMEN 3: 3D STRESS MAJORIZATION + cKDTree HARD SEPARATION (518 HOLDERS) ===")
    for k in ("v1_linear_spiral", "v2_warped_stress_kdtree"):
        m = rep["exp3_3d_layout"][k]
        print(f"  {k:26s} | coll_3d={m['collisions_3d']:4d} | min_dist={m['min_pair_dist_3d']:5.3f} | kin_len={m['mean_kin_edge_3d_len']:5.2f} | drift={m['mean_anchor_drift']:5.2f} | {m['runtime_ms']:6.2f}ms")

    print("\n=== EKSPERIMEN 4: DEKOMPOSISI 3 STRATA & SUPER-NODES ===")
    d = rep["exp4_decomposition"]
    print(f"  Raw={d['total_holders']} -> Stratum A(KIN)={d['stratum_a_kin_nodes']} + B(Chain)={d['stratum_b_chain_non_kin']} + C({d['stratum_c_isolates_raw']} isolates -> {d['stratum_c_super_nodes']} super-nodes) = {d['initial_nodes_after_folding']} (-{d['visual_load_reduction_pct']}%)")
    print(f"\nWrote {OUT_BENCH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
