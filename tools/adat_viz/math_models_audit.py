"""Audit & Benchmark 5 Pemodelan Matematis Tambahan pada Korpus Ranji (Read-Only).

Model yang diuji secara kuantitatif pada korpus riil (`tools/adat_viz/data/viz_data.json`):
1. Correspondence Analysis (SVD pada matriks kontingensi Tempat x Garis Gelar) + Fiedler Ordering
   -> Mengukur inersia chi-square asosiasi wilayah-gelar & urutan optimal kolom/nagari.
2. Deteksi Komunitas Leiden (`igraph.community_leiden`) vs Zona Geografis (NMI & Modularity Q)
   -> Mengukur keselarasan jejaring arsip dengan 5 zona geografis & mengidentifikasi broker lintas komunitas.
3. Core-Periphery (`k`-core) + PageRank + Betweenness untuk Semantic Zoom (LOD Label)
   -> Memecahkan penumpukan label saat zoom-out secara matematis.
4. Deteksi Ledakan Temporal (Poisson Burst Z-Score & Regime Window, 1600-1799)
   -> Menemukan jendela krisis/lonjakan arsip secara objektif untuk bab linimasa otomatis.
5. Geometri Edge Bundling 3D (Kurva Bezier Kubik Berbobot Zona, beta = 0..0.85)
   -> Mengukur pengurangan kekusutan garis lintas-nagari ("spaghetti effect") di ruang 3D.

Pemakaian:
    MPLCONFIGDIR=/tmp/mpl_cache .venv/bin/python tools/adat_viz/math_models_audit.py
"""
from __future__ import annotations

import json
import math
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import igraph as ig
import networkx as nx
import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
VIZ_PATH = ROOT / "tools/adat_viz/data/viz_data.json"
OUT_JSON = ROOT / "tools/adat_viz/data/math_models_audit.json"


def parse_year(period: Any) -> int:
    if isinstance(period, (list, tuple)) and period:
        return int(period[0])
    m = re.match(r"^(\d{4})", str(period or ""))
    return int(m.group(1)) if m else 1700


def model_1_correspondence_analysis(holders: list[dict[str, Any]]) -> dict[str, Any]:
    """Correspondence Analysis (SVD) atas matriks kontingensi Place x TitleLine."""
    t0 = time.perf_counter()
    pairs = [(h.get("place_id") or "PLACE:UMUM", h.get("title_line_id") or "UNBOUND") for h in holders]
    # Fokus ke pemegang yang punya title_line agar struktur jabatan murni terlihat
    titled_pairs = [(p, t) for p, t in pairs if t != "UNBOUND"]
    place_counts = Counter(p for p, _ in titled_pairs)
    title_counts = Counter(t for _, t in titled_pairs)
    places = sorted(p for p, c in place_counts.items() if c >= 2)
    titles = sorted(t for t, c in title_counts.items() if c >= 2)

    p_idx = {p: i for i, p in enumerate(places)}
    t_idx = {t: j for j, t in enumerate(titles)}
    N = np.zeros((len(places), len(titles)), dtype=np.float64)
    for p, t in titled_pairs:
        if p in p_idx and t in t_idx:
            N[p_idx[p], t_idx[t]] += 1.0

    # Hapus baris/kolom nol bila ada
    row_ok = N.sum(axis=1) > 0
    col_ok = N.sum(axis=0) > 0
    N = N[row_ok][:, col_ok]
    places = [p for p, ok in zip(places, row_ok) if ok]
    titles = [t for t, ok in zip(titles, col_ok) if ok]

    total = float(N.sum())
    P = N / total
    r = P.sum(axis=1, keepdims=True)
    c = P.sum(axis=0, keepdims=True)
    E = r @ c
    # Matriks residu terstandar S = Dr^{-1/2} (P - rc^T) Dc^{-1/2}
    S = (P - E) / np.sqrt(np.maximum(E, 1e-12))
    U, sv, Vt = np.linalg.svd(S, full_matrices=False)
    eigvals = sv ** 2
    total_inertia = float(eigvals.sum())
    chi2_stat = total * total_inertia
    dof = (N.shape[0] - 1) * (N.shape[1] - 1)
    p_val = float(stats.chi2.sf(chi2_stat, dof)) if dof > 0 else 1.0
    cramers_v = math.sqrt(chi2_stat / (total * max(1, min(N.shape) - 1)))

    # Koordinat prinsipal 2D
    row_coords = (U[:, :2] * sv[:2]) / np.sqrt(np.maximum(r, 1e-12))
    col_coords = (Vt[:2, :].T * sv[:2]) / np.sqrt(np.maximum(c.T, 1e-12))

    # Urutan seriation 1D berdasarkan dimensi 1 CA
    place_seriation = [
        {"place": places[i], "dim1": round(float(row_coords[i, 0]), 3), "dim2": round(float(row_coords[i, 1]), 3), "n": int(N[i].sum())}
        for i in np.argsort(row_coords[:, 0])
    ]
    title_seriation = [
        {"title": titles[j], "dim1": round(float(col_coords[j, 0]), 3), "dim2": round(float(col_coords[j, 1]), 3), "n": int(N[:, j].sum())}
        for j in np.argsort(col_coords[:, 0])
    ]

    return {
        "matrix_shape": [int(N.shape[0]), int(N.shape[1])],
        "n_titled_observations": int(total),
        "total_inertia": round(total_inertia, 4),
        "chi2_stat": round(chi2_stat, 2),
        "dof": int(dof),
        "chi2_p_value": float(f"{p_val:.3e}"),
        "cramers_v": round(cramers_v, 4),
        "variance_explained_dim1_2_pct": [
            round(float(eigvals[0] / max(total_inertia, 1e-9) * 100), 1),
            round(float(eigvals[1] / max(total_inertia, 1e-9) * 100), 1),
        ],
        "place_seriation_extremes": {
            "negative_pole": place_seriation[:5],
            "positive_pole": place_seriation[-5:],
        },
        "title_seriation_extremes": {
            "negative_pole": title_seriation[:5],
            "positive_pole": title_seriation[-5:],
        },
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _normalized_mutual_info(labels_a: list[int], labels_b: list[int]) -> float:
    """Hitung NMI(A, B) persis tanpa ketergantungan scikit-learn."""
    n = len(labels_a)
    if n == 0:
        return 0.0
    ca = Counter(labels_a)
    cb = Counter(labels_b)
    cab = Counter(zip(labels_a, labels_b))
    ha = -sum((v / n) * math.log(v / n) for v in ca.values())
    hb = -sum((v / n) * math.log(v / n) for v in cb.values())
    mi = sum((v / n) * math.log((v * n) / (ca[a] * cb[b])) for (a, b), v in cab.items())
    denom = 0.5 * (ha + hb)
    return float(mi / denom) if denom > 0 else 0.0


def model_2_leiden_and_brokers(viz: dict[str, Any]) -> dict[str, Any]:
    """Komunitas Leiden (`igraph`) pada graf Ranji + uji keselarasan NMI terhadap zona geografis."""
    t0 = time.perf_counter()
    holders = viz["holders"]
    edges = viz["edges"]
    places_by_id = {p["id"]: p for p in viz["places"]}
    id_to_idx = {h["id"]: i for i, h in enumerate(holders)}

    weight_by_type = {
        "KIN": 3.0,
        "CANDIDATE_SAME_HOLDER": 2.5,
        "ALIAS": 2.5,
        "SAME_PASSAGE": 2.0,
        "TITLE_CHAIN": 1.2,
        "PLACE_LINK": 0.6,
    }
    edge_weights: dict[tuple[int, int], float] = defaultdict(float)
    for e in edges:
        u = id_to_idx.get(e.get("from"))
        v = id_to_idx.get(e.get("to"))
        if u is None or v is None or u == v:
            continue
        a, b = (u, v) if u < v else (v, u)
        edge_weights[(a, b)] += weight_by_type.get(e.get("type") or "", 1.0)

    g = ig.Graph(n=len(holders), edges=list(edge_weights.keys()), directed=False)
    g.es["weight"] = list(edge_weights.values())

    # Leiden pada komponen non-isolat untuk stabilitas struktural
    non_iso = [v.index for v in g.vs if g.degree(v.index) > 0]
    sub = g.induced_subgraph(non_iso)
    part = sub.community_leiden(objective_function="modularity", weights="weight", resolution=1.0, n_iterations=-1)

    zone_names = sorted({(places_by_id.get(h.get("place_id") or "") or {}).get("zone") or "UNKNOWN" for h in holders})
    z_idx = {z: i for i, z in enumerate(zone_names)}
    geo_labels = [
        z_idx[(places_by_id.get(holders[orig_i].get("place_id") or "") or {}).get("zone") or "UNKNOWN"]
        for orig_i in non_iso
    ]
    leiden_labels = list(part.membership)
    nmi_geo = _normalized_mutual_info(leiden_labels, geo_labels)

    # Identifikasi broker lintas-komunitas (participation coefficient Guimera-Amaral)
    comm_of_orig = {non_iso[i]: leiden_labels[i] for i in range(len(non_iso))}
    brokers = []
    for sub_i, orig_i in enumerate(non_iso):
        nbrs = sub.neighbors(sub_i)
        deg = len(nbrs)
        if deg < 3:
            continue
        c_counts = Counter(leiden_labels[nb] for nb in nbrs)
        # Participation coefficient P_i = 1 - sum_s (k_is / k_i)^2
        p_coeff = 1.0 - sum((cnt / deg) ** 2 for cnt in c_counts.values())
        if p_coeff > 0.0:
            h = holders[orig_i]
            brokers.append({
                "id": h["id"],
                "label": h["label"],
                "period": h["period"],
                "place": h.get("place_id"),
                "degree": deg,
                "communities_bridged": len(c_counts),
                "participation_coeff": round(p_coeff, 3),
            })
    brokers.sort(key=lambda r: (-r["participation_coeff"], -r["degree"]))

    # Top komunitas terbesar
    comm_sizes = Counter(leiden_labels)
    top_comms = []
    for cid, sz in comm_sizes.most_common(8):
        members = [holders[non_iso[i]] for i, c in enumerate(leiden_labels) if c == cid]
        top_places = Counter(m.get("place_id") for m in members).most_common(2)
        top_titles = Counter(m.get("title_line_id") or "UNBOUND" for m in members).most_common(2)
        top_comms.append({
            "community_id": cid,
            "size": sz,
            "top_places": top_places,
            "top_titles": top_titles,
        })

    return {
        "n_non_isolates": len(non_iso),
        "n_communities": len(comm_sizes),
        "leiden_modularity_Q": round(float(part.modularity), 4),
        "nmi_vs_geographic_zones": round(nmi_geo, 4),
        "top_communities": top_comms,
        "top_cross_community_brokers": brokers[:10],
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def model_3_semantic_zoom_lod(viz: dict[str, Any]) -> dict[str, Any]:
    """Core-Periphery (k-core) + PageRank + Betweenness untuk peringkat Semantic Zoom (LOD)."""
    t0 = time.perf_counter()
    holders = viz["holders"]
    edges = viz["edges"]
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

    # Normalisasi komposit LOD score in [0, 1]
    max_pr = max(pr.values()) or 1.0
    max_btw = max(btw.values()) or 1.0
    max_core = max(core_num.values()) or 1
    by_id = {h["id"]: h for h in holders}

    scored = []
    for hid in G.nodes():
        h = by_id[hid]
        # Bonus kecil bila punya relasi KIN atau bukti ganda
        ev_bonus = min(1.0, len(h.get("evidence") or []) / 3.0)
        lod_score = (
            0.40 * (pr[hid] / max_pr)
            + 0.30 * (btw[hid] / max_btw)
            + 0.20 * (core_num[hid] / max_core)
            + 0.10 * ev_bonus
        )
        scored.append({
            "id": hid,
            "label": h["label"],
            "period": h["period"],
            "place": h.get("place_id"),
            "k_core": int(core_num[hid]),
            "pagerank": round(float(pr[hid]), 5),
            "betweenness": round(float(btw[hid]), 4),
            "lod_score": round(float(lod_score), 4),
        })
    scored.sort(key=lambda r: -r["lod_score"])

    k_dist = dict(sorted(Counter(core_num.values()).items()))
    # Tiga tingkat LOD zoom kamera
    tier_l0 = [r for r in scored[:35]]  # Zoom jauh (<55%): 35 landmark utama
    tier_l1 = [r for r in scored if r["k_core"] >= 2]  # Zoom sedang (55-100%)
    return {
        "k_core_distribution": k_dist,
        "max_k_core": int(max_core),
        "lod_tier_counts": {
            "L0_macro_landmarks_zoom_out": len(tier_l0),
            "L1_structural_core_k_ge_2": len(tier_l1),
            "L2_full_detail_all_holders": len(holders),
        },
        "top_12_macro_landmarks": tier_l0[:12],
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def model_4_temporal_bursts(holders: list[dict[str, Any]]) -> dict[str, Any]:
    """Deteksi ledakan temporal (Poisson Burst Z-Score 5-tahunan) pada deret atestasi 1600-1799."""
    t0 = time.perf_counter()
    years = [parse_year(h.get("period")) for h in holders]
    y_min, y_max = 1600, 1799
    counts = np.zeros(y_max - y_min + 1, dtype=np.int32)
    for y in years:
        if y_min <= y <= y_max:
            counts[y - y_min] += 1

    # Agregasi jendela 5-tahunan (non-overlapping) untuk stabilitas Poisson
    bins = []
    for start in range(y_min, y_max + 1, 5):
        end = min(y_max, start + 4)
        c = int(counts[start - y_min : end - y_min + 1].sum())
        bins.append((start, end, c))

    vals = np.array([b[2] for b in bins], dtype=np.float64)
    lam = float(vals.mean())
    std_p = math.sqrt(max(lam, 1e-6))

    bursts = []
    for start, end, c in bins:
        z = (c - lam) / std_p
        # Exact upper-tail Poisson p-value P(X >= c)
        p_tail = float(stats.poisson.sf(c - 1, lam)) if c > 0 else 1.0
        if z >= 2.0:
            # Top places in this burst window
            win_places = Counter(
                h.get("place_id") for h in holders if start <= parse_year(h.get("period")) <= end
            ).most_common(3)
            bursts.append({
                "window": f"{start}-{end}",
                "count": c,
                "expected_poisson": round(lam, 2),
                "z_score": round(z, 2),
                "poisson_p_value": float(f"{p_tail:.3e}"),
                "top_places": win_places,
            })

    # Indeks dispersi (Variance / Mean) menguji apakah atestasi homogen (Poisson=1) atau bergelombang (overdispersed >1)
    dispersion_idx = float(vals.var(ddof=1) / max(lam, 1e-9))

    return {
        "n_holders_1600_1799": int(counts.sum()),
        "bin_width_years": 5,
        "mean_per_5yr_bin": round(lam, 2),
        "dispersion_index_var_over_mean": round(dispersion_idx, 2),
        "overdispersed_clustered": dispersion_idx > 2.0,
        "significant_burst_windows_z_ge_2": sorted(bursts, key=lambda b: -b["z_score"]),
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def model_5_edge_bundling_clutter(viz: dict[str, Any]) -> dict[str, Any]:
    """Ukur pengurangan dispersi spasial (ink-clutter) menggunakan Cubic Bezier Edge Bundling 3D."""
    t0 = time.perf_counter()
    holders = viz["holders"]
    edges = viz["edges"]
    places_by_id = {p["id"]: p for p in viz["places"]}
    pos = {h["id"]: np.array([float(h["x"]), float(h["y"]), float(h["z"])], dtype=np.float64) for h in holders}
    zone_of = {
        h["id"]: (places_by_id.get(h.get("place_id") or "") or {}).get("zone") or "UNKNOWN"
        for h in holders
    }

    # Hitung centroid tiap zona
    zone_pts: dict[str, list[np.ndarray]] = defaultdict(list)
    for h in holders:
        zone_pts[zone_of[h["id"]]].append(pos[h["id"]])
    zone_centroid = {z: np.mean(pts, axis=0) for z, pts in zone_pts.items()}

    # Ambil edge lintas-tempat / lintas-zona untuk diukur
    cross_edges = []
    for e in edges:
        u, v = e.get("from"), e.get("to")
        if u in pos and v in pos and u != v and zone_of[u] != zone_of[v]:
            cross_edges.append((u, v, zone_of[u], zone_of[v]))

    # Kelompokkan edge berdasarkan pasangan zona (koridor)
    corridor_groups: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for u, v, zu, zv in cross_edges:
        key = (zu, zv) if zu < zv else (zv, zu)
        corridor_groups[key].append((u, v))

    results = []
    for beta in [0.0, 0.45, 0.70, 0.85]:
        # Untuk setiap edge, titik tengah t=0.5 dari Bezier kubik dengan kontrol C1, C2 ditarik ke centroid koridor:
        # B(0.5) = 0.125*P0 + 0.375*C1 + 0.375*C2 + 0.125*P1
        # C1 = (1-beta)*lerp(P0,P1,1/3) + beta*centroid_zu (dengan y mengikuti lerp agar alur waktu terjaga)
        # C2 = (1-beta)*lerp(P0,P1,2/3) + beta*centroid_zv
        spreads = []
        len_ratios = []
        for (zu, zv), pairs in corridor_groups.items():
            if len(pairs) < 2:
                continue
            mids = []
            for u, v in pairs:
                p0, p1 = pos[u], pos[v]
                q1 = (2.0 * p0 + p1) / 3.0
                q2 = (p0 + 2.0 * p1) / 3.0
                cu = zone_centroid[zone_of[u]].copy()
                cv = zone_centroid[zone_of[v]].copy()
                cu[1] = q1[1]
                cv[1] = q2[1]
                # Tarik kontrol secara proporsional terhadap jarak lurus agar lengkungan tetap mulus (<1.25x)
                straight = float(np.linalg.norm(p1 - p0)) + 1e-6
                du = cu - q1
                dv = cv - q2
                max_pull = 0.45 * straight
                if np.linalg.norm(du) > max_pull:
                    du = du * (max_pull / (np.linalg.norm(du) + 1e-9))
                if np.linalg.norm(dv) > max_pull:
                    dv = dv * (max_pull / (np.linalg.norm(dv) + 1e-9))
                c1 = q1 + beta * du
                c2 = q2 + beta * dv
                mid = 0.125 * p0 + 0.375 * c1 + 0.375 * c2 + 0.125 * p1
                mids.append(mid)
                pts = [p0]
                for t in (0.25, 0.5, 0.75, 1.0):
                    mt = 1.0 - t
                    pt = (mt**3) * p0 + 3 * (mt**2) * t * c1 + 3 * mt * (t**2) * c2 + (t**3) * p1
                    pts.append(pt)
                curved = sum(float(np.linalg.norm(pts[k + 1] - pts[k])) for k in range(4))
                len_ratios.append(curved / straight)
            arr = np.array(mids)
            # Dispersi rata-rata titik tengah di dalam satu koridor (semakin kecil = semakin rapi terbundel)
            spreads.append(float(np.mean(np.linalg.norm(arr - arr.mean(axis=0), axis=1))))

        mean_spread = float(np.mean(spreads)) if spreads else 0.0
        mean_ratio = float(np.mean(len_ratios)) if len_ratios else 1.0
        results.append({
            "beta": beta,
            "mean_corridor_midpoint_spread": round(mean_spread, 2),
            "mean_curve_length_overhead": round(mean_ratio, 3),
        })

    base_spread = results[0]["mean_corridor_midpoint_spread"] or 1.0
    for r in results:
        r["clutter_spread_reduction_pct"] = round((1.0 - r["mean_corridor_midpoint_spread"] / base_spread) * 100.0, 1)

    return {
        "n_cross_zone_edges": len(cross_edges),
        "n_zone_corridors": len(corridor_groups),
        "beta_sweep": results,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def main() -> None:
    t_all = time.perf_counter()
    viz = json.loads(VIZ_PATH.read_text(encoding="utf-8"))
    holders = viz["holders"]

    m1 = model_1_correspondence_analysis(holders)
    m2 = model_2_leiden_and_brokers(viz)
    m3 = model_3_semantic_zoom_lod(viz)
    m4 = model_4_temporal_bursts(holders)
    m5 = model_5_edge_bundling_clutter(viz)

    out = {
        "corpus": {"n_holders": len(holders), "n_edges": len(viz["edges"]), "total_runtime_ms": round((time.perf_counter() - t_all) * 1000.0, 2)},
        "model_1_correspondence_analysis": m1,
        "model_2_leiden_communities_and_brokers": m2,
        "model_3_semantic_zoom_lod": m3,
        "model_4_temporal_bursts": m4,
        "model_5_3d_edge_bundling": m5,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"=== 5 Pemodelan Matematis Tambahan (n={len(holders)}, total={out['corpus']['total_runtime_ms']} ms) ===")
    print(f"\n[1] Correspondence Analysis (Tempat x Gelar, {m1['matrix_shape']}, n={m1['n_titled_observations']}):")
    print(f"    chi2={m1['chi2_stat']} (df={m1['dof']}, p={m1['chi2_p_value']}), Cramer's V={m1['cramers_v']}, Dim1+2={m1['variance_explained_dim1_2_pct']}% ({m1['runtime_ms']} ms)")
    print("    Kutub negatif:", [(x["place"].replace("PLACE:", ""), x["dim1"]) for x in m1["place_seriation_extremes"]["negative_pole"]])
    print("    Kutub positif:", [(x["place"].replace("PLACE:", ""), x["dim1"]) for x in m1["place_seriation_extremes"]["positive_pole"]])

    print(f"\n[2] Komunitas Leiden (`igraph`, {m2['n_non_isolates']} non-isolat, {m2['runtime_ms']} ms):")
    print(f"    Komunitas={m2['n_communities']}, Modularity Q={m2['leiden_modularity_Q']}, NMI vs 5 Zona Geografis={m2['nmi_vs_geographic_zones']}")
    print("    Top 5 Broker Lintas-Komunitas (Participation Coeff):")
    for b in m2["top_cross_community_brokers"][:5]:
        print(f"      P={b['participation_coeff']} deg={b['degree']} comm={b['communities_bridged']} | {b['id']} ({b['label']}, {b['period']}, {b['place']})")

    print(f"\n[3] Core-Periphery (k-core) + Semantic Zoom LOD ({m3['runtime_ms']} ms):")
    print(f"    Distribusi k-core: {m3['k_core_distribution']} | LOD: L0={m3['lod_tier_counts']['L0_macro_landmarks_zoom_out']}, L1(k>=2)={m3['lod_tier_counts']['L1_structural_core_k_ge_2']}, L2={m3['lod_tier_counts']['L2_full_detail_all_holders']}")
    print("    Top 5 Landmark Makro:")
    for r in m3["top_12_macro_landmarks"][:5]:
        print(f"      LOD={r['lod_score']} k={r['k_core']} PR={r['pagerank']} Btw={r['betweenness']} | {r['id']} ({r['period']})")

    print(f"\n[4] Deteksi Ledakan Temporal Poisson (5-tahunan, {m4['runtime_ms']} ms):")
    print(f"    Mean/5thn={m4['mean_per_5yr_bin']}, Indeks Dispersi (Var/Mean)={m4['dispersion_index_var_over_mean']} (overdispersed={m4['overdispersed_clustered']})")
    for b in m4["significant_burst_windows_z_ge_2"][:6]:
        print(f"      {b['window']}: n={b['count']} (E={b['expected_poisson']}, Z=+{b['z_score']}, p={b['poisson_p_value']}) top={b['top_places'][:2]}")

    print(f"\n[5] Edge Bundling 3D Bezier Kubik ({m5['n_cross_zone_edges']} edge lintas-zona, {m5['runtime_ms']} ms):")
    for r in m5["beta_sweep"]:
        print(f"      beta={r['beta']:.2f}: spread={r['mean_corridor_midpoint_spread']} (-{r['clutter_spread_reduction_pct']}%), overhead_len={r['mean_curve_length_overhead']}x")
    print(f"\nWritten: {OUT_JSON}")


if __name__ == "__main__":
    main()
