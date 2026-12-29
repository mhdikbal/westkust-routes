"""Sweep parameter matematis lanjutan untuk tata letak Ranji 2D & 3D (read-only terhadap UI & viz_data.json).

Menguji:
- Sweep A: Kalibrasi Pareto 3D (place_scale x lambda_anchor x r_min) -> 0 tabrakan & drift < 4.0
- Sweep B: Sugiyama polyline (dengan dummy bend nodes igraph) + Skyline 2D Bin-Packing (rasio aspek 16:9)
- Sweep C: Sensitivitas Time Warping (bw x alpha) untuk KDE-CDF PCHIP
- Sweep D: Pengelompokan hierarkis scipy (complete linkage) untuk 217 isolate super-nodes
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
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.stats import gaussian_kde

try:
    from adat_viz import layout_math_solver as S
except ImportError:
    import layout_math_solver as S

ROOT = Path(__file__).resolve().parents[2]
OUT_REPORT = ROOT / "tools/adat_viz/data/layout_math_sweep_report.json"


# ---------------------------------------------------------------------------
# Sweep A: Pareto Frontier 3D (0 collisions vs low anchor drift vs KIN compactness)
# ---------------------------------------------------------------------------
def run_3d_variant(holders, edges, places, place_scale: float, lam_anchor: float, r_min: float, alpha: float = 0.65) -> dict:
    t0 = time.perf_counter()
    n = len(holders)
    idx_of = {h["id"]: i for i, h in enumerate(holders)}
    pmap = {p["id"]: p for p in places}

    years = np.array([h["period"][0] for h in holders], dtype=float)
    y_fn = S.build_time_warp(years, alpha=alpha, height=180.0)
    ys = y_fn(years)

    # Skala spasi lantai wilayah (slot_x, lane_z) agar wilayah bertetangga punya ruang napas
    anchors = np.array(
        [[pmap[h["place_id"]]["slot_x"] * place_scale, pmap[h["place_id"]]["lane_z"] * place_scale] for h in holders],
        dtype=float,
    )

    w_edges = []
    deg = np.zeros(n, dtype=int)
    weights_by_type = {"KIN": 2.4, "CANDIDATE_SAME_HOLDER": 1.6, "TITLE_CHAIN": 0.9}
    for e in edges:
        w = weights_by_type.get(e["type"])
        if w and e["from"] in idx_of and e["to"] in idx_of and e["from"] != e["to"]:
            iu, iv = idx_of[e["from"]], idx_of[e["to"]]
            # Sisi lintas tempat diberi bobot lebih kecil agar tokoh tidak ditarik keluar dari wilayah asalnya
            same_place = holders[iu]["place_id"] == holders[iv]["place_id"]
            w_eff = w if same_place else w * 0.25
            w_edges.append((iu, iv, w_eff))
            deg[iu] += 1
            deg[iv] += 1

    xz = anchors.copy()
    cell_cnt = Counter()
    golden = 2.399963229728653
    for i, h in enumerate(holders):
        key = (h["place_id"], h["period"][0])
        k = cell_cnt[key]
        cell_cnt[key] += 1
        base_r = 1.6 if deg[i] == 0 else 0.0
        r = base_r + (1.25 * math.sqrt(k) if k > 0 else 0.0)
        ang = (k + (i % 7)) * golden
        xz[i, 0] += r * math.cos(ang)
        xz[i, 1] += r * math.sin(ang)

    target_d = r_min * 1.15
    for _ in range(30):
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

    # Alternating gentle anchor pull + cKDTree hard 3D separation (Y locked!)
    pts = np.column_stack([xz[:, 0], ys, xz[:, 1]])
    iters_used = 0
    for it in range(220):
        iters_used = it + 1
        tree = cKDTree(pts)
        pairs = tree.query_pairs(r=r_min)
        if not pairs:
            break
        disp = np.zeros((n, 2), dtype=float)
        for i, j in pairs:
            dx = pts[i, 0] - pts[j, 0]
            dy = pts[i, 1] - pts[j, 1]
            dz = pts[i, 2] - pts[j, 2]
            req_xz = math.sqrt(max(0.01, (r_min * 1.02) ** 2 - dy * dy))
            cur_xz = math.hypot(dx, dz)
            if cur_xz < 1e-6:
                ang = ((i * 37 + j * 13 + it) % 360) * math.pi / 180.0
                ux, uz = math.cos(ang), math.sin(ang)
            else:
                ux, uz = dx / cur_xz, dz / cur_xz
            push = 0.52 * max(0.04, req_xz - cur_xz)
            disp[i, 0] += ux * push
            disp[i, 1] += uz * push
            disp[j, 0] -= ux * push
            disp[j, 1] -= uz * push
        pts[:, 0] += disp[:, 0]
        pts[:, 2] += disp[:, 1]
        # Tarikan halus ke jangkar pada 60 iterasi awal agar tetap dekat wilayah asalnya
        if it < 60:
            pull = 0.03
            pts[:, 0] += pull * (anchors[:, 0] - pts[:, 0])
            pts[:, 2] += pull * (anchors[:, 1] - pts[:, 2])

    dt = (time.perf_counter() - t0) * 1000.0
    tr = cKDTree(pts)
    colls = len(tr.query_pairs(r=r_min))
    dists, _ = tr.query(pts, k=2)
    min_d = float(np.min(dists[:, 1]))
    drifts = np.hypot(pts[:, 0] - anchors[:, 0], pts[:, 2] - anchors[:, 1])
    kin_lens = [
        float(np.linalg.norm(pts[idx_of[e["from"]]] - pts[idx_of[e["to"]]]))
        for e in edges
        if e["type"] == "KIN" and e["from"] in idx_of and e["to"] in idx_of
    ]
    return {
        "place_scale": place_scale,
        "lam_anchor": lam_anchor,
        "r_min": r_min,
        "collisions_3d": colls,
        "min_pair_dist": round(min_d, 3),
        "mean_anchor_drift": round(float(np.mean(drifts)), 2),
        "p95_anchor_drift": round(float(np.percentile(drifts, 95)), 2),
        "mean_kin_len": round(float(np.mean(kin_lens)), 2) if kin_lens else 0.0,
        "iters": iters_used,
        "runtime_ms": round(dt, 2),
    }


def sweep_3d_pareto(holders, edges, places) -> list[dict]:
    configs = [
        (1.0, 0.35, 2.4),
        (1.0, 1.50, 2.4),
        (1.0, 2.50, 2.2),
        (1.5, 1.50, 2.4),
        (1.5, 2.50, 2.4),
        (1.5, 2.50, 2.0),
        (2.0, 2.00, 2.4),
        (2.0, 3.00, 2.2),
    ]
    return [run_3d_variant(holders, edges, places, ps, lam, rm) for (ps, lam, rm) in configs]


# ---------------------------------------------------------------------------
# Sweep B: Sugiyama Polyline (dummy bend points) + Skyline 2D Bin-Packing (16:9)
# ---------------------------------------------------------------------------
def _polyline_crossings(polylines: list[tuple[str, str, list[tuple[float, float]]]]) -> int:
    # Hitung perpotongan segmen antar-polyline non-insiden
    segs = []
    for ei, (u, v, pts) in enumerate(polylines):
        for k in range(len(pts) - 1):
            segs.append((ei, u, v, pts[k], pts[k + 1]))
    cross = 0
    for i in range(len(segs)):
        e1, u1, v1, p1, p2 = segs[i]
        for j in range(i + 1, len(segs)):
            e2, u2, v2, p3, p4 = segs[j]
            if e1 == e2 or u1 in (u2, v2) or v1 in (u2, v2):
                continue
            if S._segments_cross(p1, p2, p3, p4):
                cross += 1
    return cross


def eval_component_sugiyama_polyline_and_pack(
    nodes: list[dict],
    edges: list[tuple[str, str]],
    pack_2d: bool = True,
    return_geometry: bool = False,
):
    t0 = time.perf_counter()
    nmap = {h["id"]: h for h in nodes}
    G = nx.Graph()
    for h in nodes:
        G.add_node(h["id"])
    for u, v in edges:
        if u in nmap and v in nmap and u != v:
            G.add_edge(u, v)

    comps = sorted(nx.connected_components(G), key=lambda c: (-len(c), min(nmap[x]["period"][0] for x in c), sorted(c)[0]))
    comp_boxes = []

    for comp in comps:
        if len(comp) == 1:
            hid = next(iter(comp))
            comp_boxes.append({
                "w": S.CARD_W, "h": S.CARD_H,
                "pos": {hid: (0.0, 0.0)},
                "polylines": [],
            })
            continue
        sub_nodes = sorted([nmap[hid] for hid in comp], key=lambda x: (x["period"][0], x["id"]))
        sub_edges = [(u, v) for (u, v) in edges if u in comp and v in comp and u != v]
        idx_of = {h["id"]: i for i, h in enumerate(sub_nodes)}
        uniq_years = sorted({h["period"][0] for h in sub_nodes})
        yr_to_layer = {y: i for i, y in enumerate(uniq_years)}
        layer_vec = [yr_to_layer[h["period"][0]] for h in sub_nodes]

        # Bangun extended graph eksplisit dengan dummy bend nodes untuk sisi lintas-lapisan (>1 layer)
        n_real = len(sub_nodes)
        ext_layers = list(layer_vec)
        ext_edges = []
        edge_paths = []
        for u, v in sub_edges:
            iu, iv = idx_of[u], idx_of[v]
            if layer_vec[iu] > layer_vec[iv]:
                iu, iv = iv, iu
            la, lb = layer_vec[iu], layer_vec[iv]
            if lb - la <= 1:
                ext_edges.append((iu, iv))
                edge_paths.append((sub_nodes[iu]["id"], sub_nodes[iv]["id"], [iu, iv]))
            else:
                path = [iu]
                prev = iu
                for mid_l in range(la + 1, lb):
                    d_id = len(ext_layers)
                    ext_layers.append(mid_l)
                    ext_edges.append((prev, d_id))
                    path.append(d_id)
                    prev = d_id
                ext_edges.append((prev, iv))
                path.append(iv)
                edge_paths.append((sub_nodes[iu]["id"], sub_nodes[iv]["id"], path))

        g_ext = ig.Graph(n=len(ext_layers), directed=True)
        if ext_edges:
            g_ext.add_edges(ext_edges)

        lay = g_ext.layout_sugiyama(layers=ext_layers, maxiter=200)
        ext_coords = lay.coords

        # Peta semua simpul (nyata + dummy) per layer untuk VPSC
        by_layer = defaultdict(list)
        for vi in range(len(ext_layers)):
            ly = ext_layers[vi]
            by_layer[ly].append((float(ext_coords[vi][0]) * S.MIN_SEP_X, vi, vi < n_real))

        v_xy = {}
        for ly, arr in by_layer.items():
            arr.sort(key=lambda t: (t[0], t[1]))
            targets = np.array([t[0] for t in arr], dtype=float)
            xs = S.vpsc_separate_1d(targets, S.MIN_SEP_X * 0.45 if all(not t[2] for t in arr) else S.MIN_SEP_X)
            for (_, vi, _), xv in zip(arr, xs):
                v_xy[vi] = (float(xv), ly * S.MIN_SEP_Y)

        real_pos = {sub_nodes[i]["id"]: v_xy[i] for i in range(n_real)}
        polylines = [(u, v, [v_xy[x] for x in path]) for u, v, path in edge_paths]

        xs_all = [p[0] for p in v_xy.values()]
        ys_all = [p[1] for p in v_xy.values()]
        min_x, max_x = min(xs_all), max(xs_all)
        min_y, max_y = min(ys_all), max(ys_all)
        norm_pos = {hid: (px - min_x, py - min_y) for hid, (px, py) in real_pos.items()}
        norm_poly = [(u, v, [(px - min_x, py - min_y) for px, py in pts]) for u, v, pts in polylines]
        comp_boxes.append({
            "w": (max_x - min_x) + S.CARD_W,
            "h": (max_y - min_y) + S.CARD_H,
            "pos": norm_pos,
            "polylines": norm_poly,
        })

    # Packing: 1D strip vs 2D Shelf Bin-Packing mendekati rasio 16:9
    gap = 64.0
    total_area = sum((b["w"] + gap) * (b["h"] + gap) for b in comp_boxes)
    target_w = max(max((b["w"] for b in comp_boxes), default=800.0) + gap, math.sqrt(total_area * 1.75)) if pack_2d else 1e9

    placed_pos = {}
    placed_polys = []
    cx, cy, shelf_h = 0.0, 0.0, 0.0
    for b in comp_boxes:
        if pack_2d and cx > 0 and cx + b["w"] > target_w:
            cx = 0.0
            cy += shelf_h + gap
            shelf_h = 0.0
        for hid, (px, py) in b["pos"].items():
            placed_pos[hid] = (cx + px, cy + py)
        for u, v, pts in b["polylines"]:
            placed_polys.append((u, v, [(cx + px, cy + py) for px, py in pts]))
        cx += b["w"] + gap
        shelf_h = max(shelf_h, b["h"])

    dt = (time.perf_counter() - t0) * 1000.0
    straight_eval = S.evaluate_2d_layout(placed_pos, edges, dt)
    poly_cross = _polyline_crossings(placed_polys)
    aspect = round(straight_eval["canvas_w"] / max(1.0, straight_eval["canvas_h"]), 2)
    metrics = {
        **straight_eval,
        "polyline_crossings": poly_cross,
        "aspect_ratio_w_over_h": aspect,
        "pack_mode": "shelf_16_9" if pack_2d else "strip_1d",
    }
    if return_geometry:
        return placed_pos, placed_polys, metrics
    return metrics


def sweep_2d_refinements(holders, edges) -> dict:
    hmap = {h["id"]: h for h in holders}
    struct_edges = [(e["from"], e["to"]) for e in edges if e["type"] in ("KIN", "TITLE_CHAIN", "CANDIDATE_SAME_HOLDER") and e["from"] in hmap and e["to"] in hmap]
    kin_edges = [(e["from"], e["to"]) for e in edges if e["type"] == "KIN" and e["from"] in hmap and e["to"] in hmap]
    non_iso = {u for e in struct_edges for u in e}
    kin_ids = {u for e in kin_edges for u in e}

    out = {}
    for name, sub_nodes, sub_edges in [
        ("padang_non_isolates", [h for h in holders if h["place_id"] == "PLACE:PADANG" and h["id"] in non_iso], struct_edges),
        ("kin_forest_94", [h for h in holders if h["id"] in kin_ids], kin_edges),
        ("salido_all", [h for h in holders if h["place_id"] == "PLACE:SILLIDA"], struct_edges),
        ("full_non_isolates_301", [h for h in holders if h["id"] in non_iso], struct_edges),
    ]:
        sids = {h["id"] for h in sub_nodes}
        e_in = [(u, v) for (u, v) in sub_edges if u in sids and v in sids]
        out[name] = {
            "strip_1d": eval_component_sugiyama_polyline_and_pack(sub_nodes, e_in, pack_2d=False),
            "shelf_16_9": eval_component_sugiyama_polyline_and_pack(sub_nodes, e_in, pack_2d=True),
        }
    return out


# ---------------------------------------------------------------------------
# Sweep C: Sensitivitas Time Warping (bw x alpha)
# ---------------------------------------------------------------------------
def sweep_time_warp(holders) -> list[dict]:
    years = np.array([h["period"][0] for h in holders], dtype=float)
    grid = np.arange(1600, 1800, dtype=float)
    lin = (grid - 1600.0) / 199.0
    rows = []
    for bw in (0.10, 0.15, 0.22):
        kde = gaussian_kde(years, bw_method=bw)
        pdf = kde(grid)
        cdf = np.cumsum(pdf)
        cdf = (cdf - cdf[0]) / max(1e-12, cdf[-1] - cdf[0])
        for alpha in (0.55, 0.65):
            vals = 180.0 * ((1.0 - alpha) * lin + alpha * cdf)
            fn = PchipInterpolator(grid, vals)
            dy = np.diff(fn(grid))
            y_dense = float(fn(1717) - fn(1705)) / 180.0 * 100.0
            y_late = float(fn(1799) - fn(1765)) / 180.0 * 100.0
            rows.append({
                "bw": bw, "alpha": alpha,
                "min_dy": round(float(np.min(dy)), 4),
                "max_dy": round(float(np.max(dy)), 4),
                "share_1705_1717_pct": round(y_dense, 2),
                "share_1765_1799_pct": round(y_late, 2),
            })
    return rows


# ---------------------------------------------------------------------------
# Sweep D: Hierarchical Super-Node Clustering (scipy complete linkage on year)
# ---------------------------------------------------------------------------
def sweep_isolate_clustering(holders, edges) -> list[dict]:
    hmap = {h["id"]: h for h in holders}
    struct_ids = {u for e in edges if e["type"] in ("KIN", "TITLE_CHAIN", "CANDIDATE_SAME_HOLDER") and e["from"] in hmap and e["to"] in hmap for u in (e["from"], e["to"])}
    isolates = [h for h in holders if h["id"] not in struct_ids]
    by_place = defaultdict(list)
    for h in isolates:
        by_place[h["place_id"]].append(h)

    rows = []
    for max_span_yr in (5, 10, 15, 25):
        n_clusters = 0
        sizes = []
        spans = []
        for pid, arr in by_place.items():
            if len(arr) == 1:
                n_clusters += 1
                sizes.append(1)
                spans.append(0)
                continue
            yrs = np.array([[h["period"][0]] for h in arr], dtype=float)
            Z = linkage(yrs, method="complete")
            labels = fcluster(Z, t=max_span_yr, criterion="distance")
            grp = defaultdict(list)
            for h, lb in zip(arr, labels):
                grp[int(lb)].append(h["period"][0])
            for ys in grp.values():
                n_clusters += 1
                sizes.append(len(ys))
                spans.append(max(ys) - min(ys))
        init_total = len(struct_ids) + n_clusters
        rows.append({
            "max_year_span_threshold": max_span_yr,
            "super_nodes": n_clusters,
            "max_cluster_size": max(sizes),
            "median_cluster_size": round(float(np.median(sizes)), 1),
            "mean_cluster_year_span": round(float(np.mean(spans)), 1),
            "initial_total_nodes": init_total,
            "reduction_pct": round((1.0 - init_total / len(holders)) * 100.0, 1),
        })
    return rows


def main():
    v = json.loads(S.VIZ_PATH.read_text(encoding="utf-8"))
    holders, edges, places = v["holders"], v["edges"], v["places"]

    rep = {
        "sweep_a_3d_pareto": sweep_3d_pareto(holders, edges, places),
        "sweep_b_2d_polyline_and_pack": sweep_2d_refinements(holders, edges),
        "sweep_c_time_warp": sweep_time_warp(holders),
        "sweep_d_hierarchical_supernodes": sweep_isolate_clustering(holders, edges),
    }
    OUT_REPORT.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("=== SWEEP A: PARETO 3D (0 TABRAKAN vs ANCHOR DRIFT vs KIN LEN) ===")
    for r in rep["sweep_a_3d_pareto"]:
        print(f"  scale={r['place_scale']:.1f} lam={r['lam_anchor']:.2f} r={r['r_min']:.1f} | coll={r['collisions_3d']:2d} | min_d={r['min_pair_dist']:.3f} | drift={r['mean_anchor_drift']:4.2f} (p95={r['p95_anchor_drift']:5.2f}) | kin={r['mean_kin_len']:5.2f} | {r['runtime_ms']:5.1f}ms")

    print("\n=== SWEEP B: 2D POLYLINE (DUMMY BENDS) & SHELF 16:9 PACKING ===")
    for sname, modes in rep["sweep_b_2d_polyline_and_pack"].items():
        print(f"  [{sname}]")
        for mname, m in modes.items():
            print(f"    {mname:10s} | straight_cross={m['edge_crossings']:3d} | poly_cross={m['polyline_crossings']:3d} | overlap={m['card_overlaps']} | aspect={m['aspect_ratio_w_over_h']:5.2f} | {m['canvas_w']:.0f}x{m['canvas_h']:.0f} | {m['runtime_ms']:.2f}ms")

    print("\n=== SWEEP C: SENSITIVITAS KDE-CDF TIME WARPING (bw x alpha) ===")
    for r in rep["sweep_c_time_warp"]:
        print(f"  bw={r['bw']:.2f} alpha={r['alpha']:.2f} | dy=[{r['min_dy']:.3f}, {r['max_dy']:.3f}] | 1705-1717={r['share_1705_1717_pct']:5.1f}% | 1765-1799={r['share_1765_1799_pct']:5.1f}%")

    print("\n=== SWEEP D: HIERARCHICAL CLUSTERING (SCIPY COMPLETE LINKAGE) UNTUK 217 ISOLATE ===")
    for r in rep["sweep_d_hierarchical_supernodes"]:
        print(f"  max_span={r['max_year_span_threshold']:2d} thn | super_nodes={r['super_nodes']:3d} | max_sz={r['max_cluster_size']:2d} | mean_span={r['mean_cluster_year_span']:4.1f} thn | total={r['initial_total_nodes']} (-{r['reduction_pct']}%)")

    print(f"\nWrote {OUT_REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
