"""Modul Integrasi Matematis Terpadu untuk Pipeline Ekspor Ranji 3D (`export_viz.py`).

Menggabungkan seluruh model teruji secara 100% deterministik (tanpa timestamp/runtime non-deterministik,
tanpa kata 'CONFIRMED', dan non-destruktif terhadap koordinat warisan `x/y/z` & `cluster`):

1. Time Warping KDE-CDF PCHIP (`bw=0.15, alpha=0.55`) -> tabel `time_warp_lut` (1600..1799).
2. Tata Letak 3D Bebas Tabrakan (`place_scale=1.0, lam_anchor=1.50, r_min=2.4`) -> Stress Majorization + cKDTree.
3. Tata Letak Pohon 2D Sugiyama Eksplisit (*Dummy Bend-Nodes* + VPSC O(n) + *Shelf Bin-Packing 16:9*)
   untuk fokus utama (`ALL`, `KIN`, `PADANG`, `SILLIDA`, `PAINAN`, `INDRAPURA`, `PASISIA_UTARA`, `DAREK`, `SIAK_KUANTAN`).
4. Klaster Super-Node Isolat (*SciPy Complete-Linkage*, `max_year_span=10` thn).
5. Entity Resolution Non-Destruktif (*Fellegi-Sunter EM + Cannot-Link*) -> jalur tokoh kandidat, seri kolektif,
   antrean tinjauan duplikat teknis, dan tautan mobilitas lintas tempat.
6. Pemodelan Jejaring & Temporal:
   - *Semantic Zoom LOD* (`PageRank + Betweenness + k-core`)
   - Komunitas *Leiden* (`igraph`) & broker lintas-komunitas (*Participation Coefficient*)
   - Deteksi Ledakan Temporal *Poisson* 5-tahunan (`era_bursts`)
   - *Correspondence Analysis* SVD (`Tempat x Garis Gelar`).

Catatan stabilitas: memakai `workers=1` pada `rapidfuzz.process.cdist` saat dijalankan satu proses dengan
`igraph` C-extension agar 100% deterministik dan bebas konflik teardown thread pada Python 3.14/macOS.
"""
from __future__ import annotations

import math
import os
import random
import re
from collections import Counter, defaultdict
from typing import Any

# Pastikan matplotlib (jika diimpor transitif oleh igraph) memakai direktori cache aman sandbox
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")

import igraph as ig
import networkx as nx
import numpy as np
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

from adat_viz import category_cleaner as CC
from adat_viz import dedup_engine as DE
from adat_viz import layout_math_solver as LMS
from adat_viz import layout_math_sweep as LMSW
from adat_viz import math_models_audit as MMA
from adat_viz import sumatra_map_3d as SMAP
from adat_viz import tambo_adat_layer as TAL

# Preset parameter matematis yang sudah dikunci dari Sweep A-D
LOCKED_PARAMS = {
    "layout_3d": {"place_scale": 1.0, "lam_anchor": 1.50, "r_min": 2.4},
    "time_warp": {"bw": 0.15, "alpha": 0.55},
    "tree_2d": {"engine": "igraph_sugiyama_dummy_vpsc_shelf_16_9", "card_w": 220.0, "card_h": 72.0, "gap_x": 26.0, "gap_y": 34.0},
    "isolate_lod": {"method": "scipy_complete_linkage", "max_year_span": 10},
    "dedup": {"engine": "fellegi_sunter_em_cannot_link", "max_track_span": 25},
}


def _build_time_warp_lut(holders: list[dict[str, Any]], year_min: int, year_max: int) -> tuple[dict[str, float], PchipInterpolator]:
    """Bangun kurva warping waktu KDE-CDF PCHIP yang monoton ketat pada 1600..1799."""
    years = np.array([h["period"][0] for h in holders], dtype=np.float64)
    bw = LOCKED_PARAMS["time_warp"]["bw"]
    alpha = LOCKED_PARAMS["time_warp"]["alpha"]
    kde = stats.gaussian_kde(years, bw_method=bw)
    grid = np.arange(year_min, year_max + 1, dtype=np.float64)
    pdf = kde(grid)
    cdf = np.cumsum(pdf)
    cdf = (cdf - cdf[0]) / max(cdf[-1] - cdf[0], 1e-12)
    linear = (grid - year_min) / max(year_max - year_min, 1.0)
    span = float(year_max - year_min)
    y_vals = span * ((1.0 - alpha) * linear + alpha * cdf)
    pchip = PchipInterpolator(grid, y_vals)
    lut = {str(int(yr)): round(float(val), 3) for yr, val in zip(grid, y_vals)}
    return lut, pchip


def _build_3d_zero_collision(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    places: list[dict[str, Any]],
    pchip: PchipInterpolator,
) -> tuple[dict[str, dict[str, float]], dict[str, Any]]:
    """Hitung koordinat 3D nol-tabrakan (Warped-Y + Stress Majorization + cKDTree)."""
    p = LOCKED_PARAMS["layout_3d"]
    n = len(holders)
    ids = [h["id"] for h in holders]
    id_to_i = {hid: i for i, hid in enumerate(ids)}
    pl_by_id = {pl["id"]: pl for pl in places}

    y_warped = np.array([float(pchip(h["period"][0])) for h in holders], dtype=np.float64)
    anchors_xz = np.zeros((n, 2), dtype=np.float64)
    for i, h in enumerate(holders):
        pl = pl_by_id.get(h["place_id"])
        ax = float(pl["slot_x"]) * p["place_scale"] if pl else float(h["cluster"]["x"])
        az = float(pl["lane_z"]) * p["place_scale"] if pl else float(h["cluster"]["z"])
        anchors_xz[i] = [ax, az]

    # Inisialisasi deterministik di sekeliling jangkar (spiral tipis per tempat-tahun)
    pos = np.zeros((n, 3), dtype=np.float64)
    cell_k: Counter[tuple[str, int]] = Counter()
    for i, h in enumerate(holders):
        key = (h["place_id"], h["period"][0])
        k = cell_k[key]
        cell_k[key] += 1
        rad = 0.0 if k == 0 else min(3.2, 0.9 * math.sqrt(k))
        ang = k * 2.399963229728653
        pos[i, 0] = anchors_xz[i, 0] + rad * math.cos(ang)
        pos[i, 1] = y_warped[i]
        pos[i, 2] = anchors_xz[i, 1] + rad * math.sin(ang)

    # Bobot sisi: same-place kuat, cross-place diredupkan 0.25x agar tidak menyeret node keluar nagari
    w_type = {"KIN": 2.4, "CANDIDATE_SAME_HOLDER": 1.8, "ALIAS": 1.8, "SAME_PASSAGE": 1.2, "TITLE_CHAIN": 0.9, "PLACE_LINK": 0.35}
    e_pairs: list[tuple[int, int, float]] = []
    for e in edges:
        u = id_to_i.get(e.get("from"))
        v = id_to_i.get(e.get("to"))
        if u is None or v is None or u == v:
            continue
        w = w_type.get(e.get("type") or "", 0.5)
        if holders[u]["place_id"] != holders[v]["place_id"]:
            w *= 0.25
        e_pairs.append((u, v, w))

    # Laplacian stress majorization terjangkar (12 iterasi)
    lam = p["lam_anchor"]
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in e_pairs:
        adj[u].append((v, w))
        adj[v].append((u, w))

    for _ in range(12):
        nxt = pos.copy()
        for i in range(n):
            num_x = lam * anchors_xz[i, 0]
            num_z = lam * anchors_xz[i, 1]
            den = lam
            for nb, w in adj[i]:
                num_x += w * pos[nb, 0]
                num_z += w * pos[nb, 2]
                den += w
            nxt[i, 0] = num_x / den
            nxt[i, 2] = num_z / den
        pos[:, 0] = nxt[:, 0]
        pos[:, 2] = nxt[:, 2]

    # Pemisahan keras 3D via cKDTree (Y terkunci ke y_warped; dorong pada bidang XZ)
    r_min = p["r_min"]
    iters_used = 0
    for it in range(120):
        iters_used = it + 1
        tree = cKDTree(pos)
        pairs = sorted(tree.query_pairs(r=r_min))
        if not pairs:
            break
        disp = np.zeros((n, 2), dtype=np.float64)
        for u, v in pairs:
            dx = pos[v, 0] - pos[u, 0]
            dy = pos[v, 1] - pos[u, 1]
            dz = pos[v, 2] - pos[u, 2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            # Jarak XZ yang dibutuhkan agar jarak 3D >= r_min + epsilon
            need_xz = math.sqrt(max(0.0, (r_min + 0.02) ** 2 - dy * dy))
            cur_xz = math.hypot(dx, dz)
            if cur_xz < 1e-6:
                ang = ((u * 73 + v * 137) % 360) * (math.pi / 180.0)
                ux, uz = math.cos(ang), math.sin(ang)
                push = 0.55 * need_xz
            else:
                ux, uz = dx / cur_xz, dz / cur_xz
                push = 0.55 * max(0.0, need_xz - cur_xz)
            disp[u, 0] -= ux * push
            disp[u, 1] -= uz * push
            disp[v, 0] += ux * push
            disp[v, 1] += uz * push
        pos[:, 0] += disp[:, 0]
        pos[:, 2] += disp[:, 1]
        # Tarikan jangkar lembut pada 45 iterasi awal sebelum pemisahan keras selesai (mengikuti Sweep A Pareto)
        if it < 45:
            pull = 0.14 * (1.0 - it / 45.0)
            pos[:, 0] += pull * (anchors_xz[:, 0] - pos[:, 0])
            pos[:, 2] += pull * (anchors_xz[:, 1] - pos[:, 2])

    # Metrik verifikasi eksak
    tree_fin = cKDTree(pos)
    rem_coll = len(tree_fin.query_pairs(r=r_min - 1e-3))
    dists, _ = tree_fin.query(pos, k=2)
    min_pair_dist = float(np.min(dists[:, 1])) if n >= 2 else r_min
    drifts = np.hypot(pos[:, 0] - anchors_xz[:, 0], pos[:, 2] - anchors_xz[:, 1])

    coords = {
        ids[i]: {
            "x": round(float(pos[i, 0]), 3),
            "y": round(float(pos[i, 1]), 3),
            "z": round(float(pos[i, 2]), 3),
        }
        for i in range(n)
    }
    metrics = {
        "collisions_3d": int(rem_coll),
        "min_pair_dist": round(min_pair_dist, 3),
        "mean_anchor_drift": round(float(np.mean(drifts)), 3),
        "p95_anchor_drift": round(float(np.percentile(drifts, 95)), 3),
        "iters": int(iters_used),
    }
    return coords, metrics


def _build_2d_trees_pack(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    places: list[dict[str, Any]],
) -> dict[str, Any]:
    """Prakomputasi tata letak Pohon 2D Sugiyama + Dummy Bends + VPSC + Shelf 16:9 untuk fokus utama."""
    pl_zone = {pl["id"]: pl.get("zone") for pl in places}
    h_by_id = {h["id"]: h for h in holders}

    # Hanya gunakan sisi struktural utama untuk pohon 2D (KIN, CANDIDATE, TITLE_CHAIN)
    kin_edges = [e for e in edges if e.get("type") == "KIN" and e["from"] in h_by_id and e["to"] in h_by_id]
    struct_edges = [
        e for e in edges
        if e.get("type") in ("KIN", "CANDIDATE_SAME_HOLDER", "TITLE_CHAIN")
        and e["from"] in h_by_id and e["to"] in h_by_id
    ]

    def _run_slice(sub_holders: list[dict[str, Any]], sub_edges: list[dict[str, Any]]) -> dict[str, Any]:
        hset = {h["id"] for h in sub_holders}
        es = [e for e in sub_edges if e["from"] in hset and e["to"] in hset and e["from"] != e["to"]]
        if not sub_holders:
            return {"n_nodes": 0, "n_edges": 0, "canvas_w": 0, "canvas_h": 0, "edge_crossings": 0, "card_overlaps": 0, "nodes": {}, "edges": []}
        e_pairs = [(e["from"], e["to"]) for e in es]
        pos_2d, placed_polys, met = LMSW.eval_component_sugiyama_polyline_and_pack(
            sub_holders, e_pairs, pack_2d=True, return_geometry=True
        )
        poly_by_pair: dict[tuple[str, str], list[tuple[float, float]]] = {}
        for pu, pv, pts in placed_polys:
            poly_by_pair[(pu, pv)] = pts
            poly_by_pair[(pv, pu)] = list(reversed(pts))
        compact_nodes = {hid: [round(float(xy[0]), 1), round(float(xy[1]), 1)] for hid, xy in sorted(pos_2d.items())}
        compact_edges = []
        for e in es:
            pts = poly_by_pair.get((e["from"], e["to"])) or [pos_2d[e["from"]], pos_2d[e["to"]]]
            compact_edges.append({
                "id": e["id"],
                "from": e["from"],
                "to": e["to"],
                "type": e["type"],
                "rel": e.get("relation_type"),
                "pts": [[round(float(px), 1), round(float(py), 1)] for px, py in pts],
            })
        return {
            "n_nodes": int(met["n_nodes"]),
            "n_edges": int(met["n_edges"]),
            "canvas_w": round(float(met["canvas_w"]), 1),
            "canvas_h": round(float(met["canvas_h"]), 1),
            "aspect_ratio": round(float(met["aspect_ratio_w_over_h"]), 2),
            "edge_crossings": int(met["polyline_crossings"]),
            "card_overlaps": int(met["card_overlaps"]),
            "nodes": compact_nodes,
            "edges": compact_edges,
        }

    # Bangun irisan non-isolat untuk ALL agar bersih, plus fokus per wilayah/zona utama
    deg_struct: Counter[str] = Counter()
    for e in struct_edges:
        deg_struct[e["from"]] += 1
        deg_struct[e["to"]] += 1

    kin_ids = {e["from"] for e in kin_edges} | {e["to"] for e in kin_edges}
    slices_def = {
        "KIN": ([h for h in holders if h["id"] in kin_ids], kin_edges),
        "ALL_CONNECTED": ([h for h in holders if deg_struct[h["id"]] > 0], struct_edges),
        "PLACE:PADANG": ([h for h in holders if h["place_id"] == "PLACE:PADANG" and deg_struct[h["id"]] > 0], struct_edges),
        "PLACE:SILLIDA": ([h for h in holders if h["place_id"] == "PLACE:SILLIDA"], struct_edges),
        "PLACE:PAINAN": ([h for h in holders if h["place_id"] == "PLACE:PAINAN"], struct_edges),
        "PLACE:INDRAPURA": ([h for h in holders if h["place_id"] == "PLACE:INDRAPURA" and deg_struct[h["id"]] > 0], struct_edges),
        "ZONE:PASISIA_UTARA": ([h for h in holders if pl_zone.get(h["place_id"]) == "PASISIA_UTARA" and deg_struct[h["id"]] > 0], struct_edges),
        "ZONE:DAREK": ([h for h in holders if pl_zone.get(h["place_id"]) == "DAREK" and deg_struct[h["id"]] > 0], struct_edges),
        "PLACE:SIAK_KUANTAN": ([h for h in holders if h["place_id"] == "PLACE:SIAK_KUANTAN"], struct_edges),
    }
    return {k: _run_slice(hs, es) for k, (hs, es) in slices_def.items()}


def _build_region_rich_trees(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    sumatra_map: dict[str, Any],
    dedup_report: dict[str, Any],
) -> dict[str, Any]:
    """Bangun 9 pohon Sugiyama 16:9 per wilayah aktif dengan 4 lapis tautan transparan:
    (1) KIN, (2) CANDIDATE_SAME_HOLDER / FS_TRACK, (3) TITLE_CHAIN / COL_SERIES, (4) ALIAS / SAME_PASSAGE / CO_ATTEST.
    """
    h_by_id = {h["id"]: h for h in holders}

    # Kelompokkan lokator pasase arsip (jendela 25 baris) untuk mendeteksi ko-atestasi satu dokumen
    loc_groups: dict[tuple[str, str, int], list[str]] = defaultdict(list)
    for h in holders:
        for ev in (h.get("evidence") or []):
            loc = ev.get("locator") or {}
            if loc.get("volume") and loc.get("file") and loc.get("line_start"):
                key = (str(loc["volume"]), str(loc["file"]), int(loc["line_start"]) // 25)
                loc_groups[key].append(h["id"])

    # Siapkan sisi Fellegi-Sunter Tier 2 (Jalur Kandidat) & Tier 4 (Seri Kolektif)
    fs_edges: list[dict[str, Any]] = []
    for trk in dedup_report.get("tier2_candidate_tracks", []):
        hs = trk["holder_ids"]
        for a, b in zip(hs, hs[1:]):
            fs_edges.append({
                "id": f"FS:{trk['track_id']}:{a}__{b}",
                "from": a, "to": b, "type": "FS_TRACK", "relation_type": trk["track_id"],
            })
    col_edges: list[dict[str, Any]] = []
    for ser in dedup_report.get("tier4_collective_series", []):
        hs = ser["holder_ids"]
        for a, b in zip(hs, hs[1:]):
            col_edges.append({
                "id": f"CS:{ser['series_id']}:{a}__{b}",
                "from": a, "to": b, "type": "COL_SERIES", "relation_type": ser["series_id"],
            })

    out: dict[str, Any] = {}
    for reg in sumatra_map.get("regions", []):
        rid = reg["id"]
        rset = set(reg["holder_ids"])
        seen_pairs: set[tuple[str, str]] = set()
        reg_edges: list[dict[str, Any]] = []

        # Union-Find untuk memastikan sisi ko-atestasi (CO_ATTEST / SAME_PASSAGE) hanya menyambungkan komponen terpisah (bebas siklus kusut!)
        parent: dict[str, str] = {hid: hid for hid in rset}

        def _find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def _add(e_obj: dict[str, Any], tree_only: bool = False) -> None:
            u, v = e_obj["from"], e_obj["to"]
            if u not in rset or v not in rset or u == v:
                return
            pk = (u, v) if u < v else (v, u)
            if pk in seen_pairs:
                return
            ru, rv = _find(u), _find(v)
            if tree_only and ru == rv:
                return
            seen_pairs.add(pk)
            if ru != rv:
                parent[ru] = rv
            reg_edges.append(e_obj)

        # Prioritas sisi: 1. KIN -> 2. CANDIDATE / FS_TRACK -> 3. ALIAS / TITLE_CHAIN / COL_SERIES -> 4. SAME_PASSAGE / CO_ATTEST (hanya penyambung antarkomponen!)
        for etype in ("KIN", "CANDIDATE_SAME_HOLDER", "ALIAS", "TITLE_CHAIN"):
            for e in edges:
                if e.get("type") == etype:
                    _add(e, tree_only=False)
        for e in fs_edges:
            _add(e, tree_only=True)
        for e in col_edges:
            _add(e, tree_only=True)
        for e in edges:
            if e.get("type") == "SAME_PASSAGE":
                _add(e, tree_only=True)
        # Tambahkan jembatan ko-atestasi (1 naskah/pasal <=25 baris) hanya bila menyatukan dua komponen terpisah (spanning forest!)
        for key in sorted(loc_groups):
            in_r = sorted({hid for hid in loc_groups[key] if hid in rset})
            if 2 <= len(in_r) <= 8:
                for a, b in zip(in_r, in_r[1:]):
                    _add({
                        "id": f"CO:{key[0]}:{key[2]}:{a}__{b}",
                        "from": a, "to": b, "type": "CO_ATTEST", "relation_type": f"{key[0]}",
                    }, tree_only=True)

        # Bangun tata letak Sugiyama 16:9 untuk seluruh tokoh yang punya >=1 tautan di wilayah ini
        deg: Counter[str] = Counter()
        for e in reg_edges:
            deg[e["from"]] += 1
            deg[e["to"]] += 1
        sub_holders = sorted([h_by_id[hid] for hid in rset if deg[hid] > 0], key=lambda x: (x["period"][0], x["id"]))
        if not sub_holders:
            out[f"REGION:{rid}"] = {
                "n_nodes": 0, "n_edges": 0, "canvas_w": 0, "canvas_h": 0,
                "edge_crossings": 0, "card_overlaps": 0, "nodes": {}, "edges": [],
            }
            continue

        e_pairs = [(e["from"], e["to"]) for e in reg_edges]
        ig.set_random_number_generator(random.Random(42))
        pos_2d, placed_polys, met = LMSW.eval_component_sugiyama_polyline_and_pack(
            sub_holders, e_pairs, pack_2d=True, return_geometry=True
        )
        poly_by_pair: dict[tuple[str, str], list[tuple[float, float]]] = {}
        for pu, pv, pts in placed_polys:
            poly_by_pair[(pu, pv)] = pts
            poly_by_pair[(pv, pu)] = list(reversed(pts))
        compact_nodes = {hid: [round(float(xy[0]), 1), round(float(xy[1]), 1)] for hid, xy in sorted(pos_2d.items())}
        compact_edges = []
        for e in reg_edges:
            pts = poly_by_pair.get((e["from"], e["to"])) or [pos_2d[e["from"]], pos_2d[e["to"]]]
            compact_edges.append({
                "id": e["id"],
                "from": e["from"],
                "to": e["to"],
                "type": e["type"],
                "rel": e.get("relation_type"),
                "pts": [[round(float(px), 1), round(float(py), 1)] for px, py in pts],
            })
        out[f"REGION:{rid}"] = {
            "n_nodes": int(met["n_nodes"]),
            "n_edges": int(met["n_edges"]),
            "canvas_w": round(float(met["canvas_w"]), 1),
            "canvas_h": round(float(met["canvas_h"]), 1),
            "aspect_ratio": round(float(met["aspect_ratio_w_over_h"]), 2),
            "edge_crossings": int(met["polyline_crossings"]),
            "card_overlaps": int(met["card_overlaps"]),
            "nodes": compact_nodes,
            "edges": compact_edges,
        }
    return out


def _build_isolate_supernodes(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    coords_3d: dict[str, dict[str, float]],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Kelompokkan isolat struktural (degree 0 pada KIN/TITLE_CHAIN/CANDIDATE) dengan SciPy Complete-Linkage (10 thn)."""
    hset = {h["id"] for h in holders}
    deg: Counter[str] = Counter()
    for e in edges:
        if e.get("type") in ("KIN", "CANDIDATE_SAME_HOLDER", "TITLE_CHAIN") and e["from"] in hset and e["to"] in hset:
            deg[e["from"]] += 1
            deg[e["to"]] += 1

    isolates = [h for h in holders if deg[h["id"]] == 0]
    by_bucket: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for h in isolates:
        role_key = h.get("title_line_id") or h.get("kind") or "UNBOUND"
        by_bucket[(h["place_id"], role_key)].append(h)

    max_span = float(LOCKED_PARAMS["isolate_lod"]["max_year_span"])
    supernodes: list[dict[str, Any]] = []
    holder_to_super: dict[str, str] = {}
    seq = 1

    for (pl_id, role_key), hs in sorted(by_bucket.items()):
        hs_sorted = sorted(hs, key=lambda x: (x["period"][0], x["id"]))
        if len(hs_sorted) == 1:
            groups = [hs_sorted]
        else:
            yrs = np.array([[float(x["period"][0])] for x in hs_sorted], dtype=np.float64)
            Z = linkage(yrs, method="complete", metric="cityblock")
            labels = fcluster(Z, t=max_span, criterion="distance")
            gmap: dict[int, list[dict[str, Any]]] = defaultdict(list)
            for x, lb in zip(hs_sorted, labels):
                gmap[int(lb)].append(x)
            groups = [sorted(v, key=lambda x: (x["period"][0], x["id"])) for _, v in sorted(gmap.items())]

        for grp in groups:
            if len(grp) < 2:
                continue
            sid = f"ISO:{seq:03d}"
            seq += 1
            pts = np.array([[coords_3d[x["id"]]["x"], coords_3d[x["id"]]["y"], coords_3d[x["id"]]["z"]] for x in grp])
            cx, cy, cz = np.mean(pts, axis=0)
            y0 = min(x["period"][0] for x in grp)
            y1 = max(x["period"][1] for x in grp)
            for x in grp:
                holder_to_super[x["id"]] = sid
            supernodes.append({
                "id": sid,
                "place_id": pl_id,
                "role_key": role_key,
                "n": len(grp),
                "year_min": int(y0),
                "year_max": int(y1),
                "x": round(float(cx), 3),
                "y": round(float(cy), 3),
                "z": round(float(cz), 3),
                "holder_ids": [x["id"] for x in grp],
                "sample_labels": [x["label"] for x in grp[:3]],
            })
    return supernodes, holder_to_super


def build_math_engine(
    seed: dict[str, Any],
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    places: list[dict[str, Any]],
    year_min: int,
    year_max: int,
) -> dict[str, Any]:
    """Bangun muatan `math_engine` deterministik + perkaya setiap holder dengan `math3d`."""
    # 1. Time Warp KDE-CDF PCHIP
    time_warp_lut, pchip = _build_time_warp_lut(holders, year_min, year_max)

    # 2. Koordinat 3D nol-tabrakan
    coords_3d, metrics_3d = _build_3d_zero_collision(holders, edges, places, pchip)

    # 3. Pohon 2D Sugiyama + Dummy Bends + Shelf 16:9 (seed deterministik untuk igraph)
    ig.set_random_number_generator(random.Random(42))
    trees_2d = _build_2d_trees_pack(holders, edges, places)

    # 4. Super-node Isolat (Complete-Linkage 10 thn)
    isolate_supernodes, holder_to_iso = _build_isolate_supernodes(holders, edges, coords_3d)

    # 5. Klasifikasi Kategori Geografis Bayesian (Model 1) + Entity Resolution Terfilter (Model 2)
    viz_stub = {"holders": holders, "edges": edges, "places": places}
    category_cleaning = CC.classify_holder_categories(holders, edges, seed)
    dedup_report = _run_dedup_in_memory(seed, viz_stub, region_by_holder=category_cleaning["region_by_holder"])
    holder_to_track: dict[str, str] = {}
    for trk in dedup_report["tier2_candidate_tracks"]:
        for hid in trk["holder_ids"]:
            holder_to_track[hid] = trk["track_id"]
    holder_to_col_ser: dict[str, str] = {}
    for ser in dedup_report["tier4_collective_series"]:
        for hid in ser["holder_ids"]:
            holder_to_col_ser[hid] = ser["series_id"]

    # 6. 4 Pemodelan Terpilih (CA, Leiden+Brokers, Semantic Zoom LOD, Poisson Bursts)
    ca_res = MMA.model_1_correspondence_analysis(holders)
    ca_res.pop("runtime_ms", None)

    ig.set_random_number_generator(random.Random(42))
    leiden_res = MMA.model_2_leiden_and_brokers(viz_stub)
    leiden_res.pop("runtime_ms", None)

    lod_res = MMA.model_3_semantic_zoom_lod(viz_stub)
    lod_res.pop("runtime_ms", None)

    burst_res = MMA.model_4_temporal_bursts(holders)
    burst_res.pop("runtime_ms", None)
    # Tambahkan koordinat y_warped pada tiap jendela ledakan agar 3D bisa menggambar pita era presisi
    for b in burst_res["significant_burst_windows_z_ge_2"]:
        a_str, b_str = b["window"].split("-")
        b["y_warped_start"] = time_warp_lut.get(a_str, float(int(a_str) - year_min))
        b["y_warped_end"] = time_warp_lut.get(b_str, float(int(b_str) - year_min))

    # Hitung per-holder LOD, k-core, PageRank, Leiden community & participation coeff
    per_holder_net = _compute_per_holder_network_attrs(holders, edges)
    l0_ids = {r["id"] for r in lod_res["top_12_macro_landmarks"]}
    # Perluas L0 hingga 35 landmark makro berdasarkan skor LOD komposit
    all_ranked = sorted(per_holder_net.items(), key=lambda kv: (-kv[1]["lod_score"], kv[0]))
    l0_set = {hid for hid, _ in all_ranked[:35]}

    # Bangun peta `holders_math3d` (disimpan di sidecar `math_pack.json` agar viz_data.json tetap ramping)
    seed_by_id = {sh["holder_id"]: sh for sh in seed.get("holders", [])}

    def _epistemic_source(h_obj: dict[str, Any]) -> str:
        sh = seed_by_id.get(h_obj["id"], {})
        note = (sh.get("note") or h_obj.get("note") or "").upper()
        evs = sh.get("evidence") or h_obj.get("evidence") or []
        vols = [str((e.get("locator") or {}).get("volume") or "").upper() for e in evs]
        if "[HTR_UNCHECKED]" in note or "HTR_UNCHECKED" in note:
            return "HTR_UNCHECKED"
        if any(v.startswith(("DR", "CD", "GM")) for v in vols):
            return "KORPUS_CETAK"
        if any(v.startswith("LIT-") for v in vols):
            return "LITERATUR"
        if any(v.startswith("NA") for v in vols):
            return "HTR_VERIFIED" if "DIVERIFIKASI" in note else "HTR_UNCHECKED"
        return "KORPUS_CETAK"

    holders_math3d: dict[str, dict[str, Any]] = {}
    for h in holders:
        hid = h["id"]
        c3 = coords_3d[hid]
        net = per_holder_net[hid]
        lod_tier = 0 if hid in l0_set else (1 if net["k_core"] >= 2 else 2)
        holders_math3d[hid] = {
            "x": c3["x"],
            "y": c3["y"],
            "z": c3["z"],
            "lod_tier": lod_tier,
            "lod_score": net["lod_score"],
            "k_core": net["k_core"],
            "pagerank": net["pagerank"],
            "leiden_comm": net["leiden_comm"],
            "participation": net["participation"],
            "epistemic_source": _epistemic_source(h),
            "track_id": holder_to_track.get(hid),
            "collective_series_id": holder_to_col_ser.get(hid),
            "isolate_cluster_id": holder_to_iso.get(hid),
        }

    # 7. Peta Relief Sumatera 3D + 9 Plot Wilayah Bersih + Jembatan Keterhubungan Terfilter
    er_payload = {
        "caution": "Pengelompokan kandidat bersifat non-destruktif; kemiripan fonetik/ejaan bukan penyatuan identitas historis.",
        "fellegi_sunter_em": dedup_report["fellegi_sunter_em"],
        "cannot_link_vetoes": dedup_report["cannot_link_vetoes"]["counts"],
        "tiers_summary": dedup_report["tiers_summary"],
        "visual_load_projection": dedup_report["visual_load_projection"],
        "candidate_cleaning": dedup_report["candidate_cleaning"],
        "tier1_hard_duplicates": dedup_report["tier1_hard_duplicates"],
        "tier2_candidate_tracks": dedup_report["tier2_candidate_tracks"],
        "tier3_cross_place_mobility": dedup_report["tier3_cross_place_mobility"],
        "tier4_collective_series": dedup_report["tier4_collective_series"],
    }
    sumatra_map = SMAP.build_sumatra_map_3d(
        holders, edges, time_warp_lut, er_payload, year_min, category_cleaning=category_cleaning
    )
    # 7B. Pohon 2D Sugiyama 4-lapis per wilayah aktif (menghubungkan 52%-85% tokoh per wilayah secara transparan)
    trees_2d.update(_build_region_rich_trees(holders, edges, sumatra_map, dedup_report))

    quality_metrics = {
        **metrics_3d,
        "sumatra_map_collisions_3d": sumatra_map["map_collisions_3d"],
        "sumatra_regions": len(sumatra_map["regions"]),
        "sumatra_active_holders": sumatra_map["active_holders_count"],
        "sumatra_quarantined_holders": sumatra_map["quarantined_holders_count"],
        "sumatra_bridges": len(sumatra_map["bridges"]),
        "candidates_pruned": dedup_report["candidate_cleaning"]["pruned_total"],
        "cannot_link_pairs": dedup_report["meta"]["cannot_link_pairs"],
        "cannot_link_violations": dedup_report["meta"]["cannot_link_violations"],
        "trees_2d_crossings": {k: v["edge_crossings"] for k, v in trees_2d.items()},
    }
    category_cleaning_public = {
        "model": category_cleaning["model"],
        "counts": category_cleaning["counts"],
        "recovered_holders": category_cleaning["recovered_holders"],
        "quarantined_holders": category_cleaning["quarantined_holders"],
    }
    tambo_adat_layer = TAL.build_tambo_adat_layer(seed)
    full_pack = {
        "available": True,
        "params": LOCKED_PARAMS,
        "quality_metrics": quality_metrics,
        "category_cleaning": category_cleaning_public,
        "tambo_adat_layer": tambo_adat_layer,
        "time_warp_lut": time_warp_lut,
        "holders_math3d": holders_math3d,
        "sumatra_map": sumatra_map,
        "trees_2d": trees_2d,
        "isolate_supernodes": {
            "max_year_span": LOCKED_PARAMS["isolate_lod"]["max_year_span"],
            "count": len(isolate_supernodes),
            "holders_grouped": len(holder_to_iso),
            "clusters": isolate_supernodes,
        },
        "entity_resolution": er_payload,
        "semantic_zoom_lod": {
            "k_core_distribution": {str(k): int(v) for k, v in lod_res["k_core_distribution"].items()},
            "tier_counts": lod_res["lod_tier_counts"],
            "l0_macro_ids": sorted(l0_set),
            "top_12_landmarks": lod_res["top_12_macro_landmarks"],
        },
        "leiden_communities": {
            "n_communities": leiden_res["n_communities"],
            "modularity_Q": leiden_res["leiden_modularity_Q"],
            "nmi_vs_geographic_zones": leiden_res["nmi_vs_geographic_zones"],
            "top_brokers": leiden_res["top_cross_community_brokers"],
        },
        "era_bursts": burst_res,
        "correspondence_analysis": ca_res,
    }
    manifest = {
        "available": True,
        "pack_file": "data/math_pack.json",
        "params": LOCKED_PARAMS,
        "quality_metrics": quality_metrics,
    }
    return manifest, full_pack


def _compute_per_holder_network_attrs(holders: list[dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Hitung atribut jaringan per simpul (k-core, PageRank, LOD score, komunitas Leiden, participation coeff)."""
    G = nx.Graph()
    for h in holders:
        G.add_node(h["id"])
    for e in edges:
        u, v = e.get("from"), e.get("to")
        if u in G and v in G and u != v:
            w = 2.5 if e.get("type") == "KIN" else (1.5 if e.get("type") == "TITLE_CHAIN" else 1.0)
            if G.has_edge(u, v):
                G[u][v]["weight"] += w
            else:
                G.add_edge(u, v, weight=w)

    core_num = nx.core_number(G)
    pr = nx.pagerank(G, weight="weight")
    btw = nx.betweenness_centrality(G, normalized=True)
    max_pr = max(pr.values()) or 1.0
    max_btw = max(btw.values()) or 1.0
    max_core = max(core_num.values()) or 1

    # Leiden via igraph pada urutan deterministik
    ids = [h["id"] for h in holders]
    id_to_i = {hid: i for i, hid in enumerate(ids)}
    w_type = {"KIN": 3.0, "CANDIDATE_SAME_HOLDER": 2.5, "ALIAS": 2.5, "SAME_PASSAGE": 2.0, "TITLE_CHAIN": 1.2, "PLACE_LINK": 0.6}
    ew: dict[tuple[int, int], float] = defaultdict(float)
    for e in edges:
        u = id_to_i.get(e.get("from"))
        v = id_to_i.get(e.get("to"))
        if u is None or v is None or u == v:
            continue
        a, b = (u, v) if u < v else (v, u)
        ew[(a, b)] += w_type.get(e.get("type") or "", 1.0)

    ig_edges = sorted(ew.keys())
    g = ig.Graph(n=len(ids), edges=ig_edges, directed=False)
    g.es["weight"] = [ew[k] for k in ig_edges]
    non_iso = [v.index for v in g.vs if g.degree(v.index) > 0]
    sub = g.induced_subgraph(non_iso)
    ig.set_random_number_generator(random.Random(42))
    part = sub.community_leiden(objective_function="modularity", weights="weight", resolution=1.0, n_iterations=-1)
    comm_by_id: dict[str, int] = {}
    part_coeff_by_id: dict[str, float] = {}
    for sub_i, orig_i in enumerate(non_iso):
        hid = ids[orig_i]
        comm_by_id[hid] = int(part.membership[sub_i])
        nbrs = sub.neighbors(sub_i)
        if len(nbrs) >= 2:
            cc = Counter(part.membership[nb] for nb in nbrs)
            part_coeff_by_id[hid] = round(1.0 - sum((c / len(nbrs)) ** 2 for c in cc.values()), 3)
        else:
            part_coeff_by_id[hid] = 0.0

    by_id = {h["id"]: h for h in holders}
    out: dict[str, dict[str, Any]] = {}
    for hid in ids:
        h = by_id[hid]
        ev_bonus = min(1.0, len(h.get("evidence") or []) / 3.0)
        lod = (
            0.40 * (pr[hid] / max_pr)
            + 0.30 * (btw[hid] / max_btw)
            + 0.20 * (core_num[hid] / max_core)
            + 0.10 * ev_bonus
        )
        out[hid] = {
            "k_core": int(core_num[hid]),
            "pagerank": round(float(pr[hid]), 5),
            "lod_score": round(float(lod), 4),
            "leiden_comm": comm_by_id.get(hid, -1),
            "participation": part_coeff_by_id.get(hid, 0.0),
        }
    return out


def _run_dedup_in_memory(
    seed: dict[str, Any],
    viz_stub: dict[str, Any],
    region_by_holder: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Jalankan Fellegi-Sunter + Cannot-Link deterministik (`workers=1`) langsung di memori."""
    import tempfile
    from pathlib import Path
    import json

    # Gunakan berkas sementara kecil hanya jika perlu; lebih bersih: panggil logika dedup_engine dengan workers=1
    with tempfile.TemporaryDirectory() as td:
        sp = Path(td) / "seed.json"
        vp = Path(td) / "viz.json"
        sp.write_text(json.dumps(seed, ensure_ascii=False), encoding="utf-8")
        vp.write_text(json.dumps(viz_stub, ensure_ascii=False), encoding="utf-8")
        report, _ = DE.run_dedup_audit(seed_path=sp, viz_path=vp, workers=1, region_by_holder=region_by_holder)
    # Buang metrik waktu & cpu_count agar output 100% deterministik antar mesin
    report["meta"].pop("rapidfuzz_cdist_ms", None)
    report["meta"].pop("total_runtime_ms", None)
    report["meta"].pop("cpu_count", None)
    return report
