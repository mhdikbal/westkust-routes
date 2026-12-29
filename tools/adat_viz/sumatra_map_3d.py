"""Proyeksi Peta Relief Sumatera 3D & Agregasi 10 Wilayah + Jembatan Keterhubungan (Offline, Deterministik).

Menghasilkan geometri vektor Pulau Sumatera, Nias, Kepulauan Mentawai, punggungan Bukit Barisan,
serta proyeksi koordinat `lat/lon` asli (dari 56 titik terverifikasi `graph_v2_data.json`) ke ruang
3D Three.js (`XZ` = peta Sumatera, `Y` = waktu kronologis `Warped-Y` 1600-1799).
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any

import numpy as np
from scipy.spatial import cKDTree

try:
    from . import category_cleaner as CC
except ImportError:
    import category_cleaner as CC

# Pusat proyeksi di koridor inti Padang-Pagaruyung; rotasi +34 deg agar Pasisia membentang rapi kiri->kanan di depan
LAT0 = -0.95
LON0 = 100.55
ROT_RAD = math.radians(34.0)
DEG_SCALE = 22.0
Y_TOWER_SCALE = 0.56  # Menjaga proporsi menara waktu tetap harmonis di atas relief pulau Sumatera

# Kontur akurat garis pantai Sumatera (lon, lat) searah jarum jam dari Banda Aceh
SUMATRA_COAST_LONLAT: list[tuple[float, float]] = [
    (95.32, 5.56), (95.95, 5.28), (97.14, 5.18), (97.78, 4.82), (98.25, 4.18),
    (98.68, 3.78), (99.45, 3.22), (99.92, 2.95), (100.55, 2.38), (100.95, 2.08),
    (101.45, 1.68), (102.15, 1.50), (102.82, 1.05), (103.32, 0.58), (103.52, -0.05),
    (103.85, -0.58), (104.22, -1.05), (104.48, -1.55), (104.92, -2.18), (105.52, -2.65),
    (105.85, -3.35), (105.92, -4.25), (105.85, -5.20), (105.68, -5.85), (105.15, -5.85),
    (104.58, -5.58), (104.12, -5.18), (103.68, -4.75), (103.10, -4.38), (102.45, -3.95),
    (102.25, -3.78), (101.82, -3.22), (101.42, -2.80), (101.08, -2.42), (100.90, -2.07),
    (100.80, -1.85), (100.68, -1.62), (100.56, -1.34), (100.44, -1.16), (100.34, -0.95),
    (100.28, -0.80), (100.12, -0.62), (99.92, -0.40), (99.65, -0.05), (99.36, 0.20),
    (99.10, 0.56), (98.82, 1.25), (98.76, 1.72), (98.40, 2.01), (97.80, 2.28),
    (97.32, 2.90), (96.95, 3.40), (96.12, 4.14), (95.62, 4.75), (95.24, 5.25),
]

# Punggungan Bukit Barisan (polygon dalam yang sedikit lebih tinggi untuk efek relief 3D)
BUKIT_BARISAN_LONLAT: list[tuple[float, float]] = [
    (96.45, 4.35), (97.65, 3.45), (98.55, 2.55), (99.35, 1.55), (99.95, 0.55),
    (100.42, -0.20), (100.72, -0.58), (100.95, -1.15), (101.35, -1.85), (101.85, -2.55),
    (102.55, -3.35), (103.35, -4.15), (104.25, -4.95), (104.05, -5.12), (103.05, -4.25),
    (102.15, -3.45), (101.40, -2.50), (100.92, -1.72), (100.55, -0.95), (100.18, -0.35),
    (99.55, 0.45), (98.95, 1.45), (98.05, 2.55), (97.10, 3.55), (96.20, 4.20),
]

# Gugus pulau lepas pantai barat Sumatera (Nias & Kepulauan Mentawai)
OFFSHORE_ISLANDS_LONLAT: list[tuple[str, list[tuple[float, float]]]] = [
    ("Nias", [(97.35, 1.48), (97.78, 1.42), (97.92, 0.95), (97.62, 0.58), (97.28, 0.88)]),
    ("Siberut", [(98.68, -0.95), (99.18, -1.08), (99.28, -1.62), (98.88, -1.78), (98.58, -1.35)]),
    ("Sipora", [(99.52, -2.02), (99.82, -2.14), (99.78, -2.38), (99.48, -2.26)]),
    ("Pagai Utara", [(99.95, -2.52), (100.28, -2.65), (100.22, -2.92), (99.92, -2.78)]),
    ("Pagai Selatan", [(100.22, -2.98), (100.58, -3.12), (100.48, -3.42), (100.16, -3.26)]),
]

# Definisi 9 Wilayah Geografis Aktif pada Peta Sumatera 3D (tanpa PESISIR_UMUM / tanpa entitas luar)
REGION_DEFS: list[dict[str, Any]] = CC.ACTIVE_REGION_DEFS

PLACE_TO_REGION: dict[str, str] = dict(CC.CANON_PLACE_TO_REGION)


def project_lonlat(lon: float, lat: float) -> tuple[float, float]:
    """Proyeksikan (lon, lat) ke koordinat bidang peta 3D (x, z) dengan rotasi +34 deg & pelonggaran inti lembut."""
    dx = (lon - LON0) * DEG_SCALE
    dz = -(lat - LAT0) * DEG_SCALE  # Selatan = +Z, Utara = -Z sebelum rotasi
    c, s = math.cos(ROT_RAD), math.sin(ROT_RAD)
    rx = dx * c - dz * s
    rz = dx * s + dz * c
    # Sedikit longgarkan koridor inti (-30..+30) agar Padang/Salido/Painan/Darek lega tanpa merusak bentuk Sumatera
    wx = rx + 11.0 * math.tanh(rx / 24.0)
    wz = rz + 7.5 * math.tanh(rz / 18.0)
    return (round(wx, 2), round(wz, 2))


def build_sumatra_map_3d(
    holders: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    time_warp_lut: dict[str, float],
    entity_resolution: dict[str, Any],
    year_min: int,
    category_cleaning: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Bangun data Peta Relief Sumatera 3D, 9 plot wilayah bersih, posisi menara nol-tabrakan, dan jembatan bersih."""
    # 1. Proyeksikan seluruh poligon relief Sumatera
    coast_xz = [list(project_lonlat(lon, lat)) for lon, lat in SUMATRA_COAST_LONLAT]
    barisan_xz = [list(project_lonlat(lon, lat)) for lon, lat in BUKIT_BARISAN_LONLAT]
    islands_xz = [
        {"name": name, "poly": [list(project_lonlat(lon, lat)) for lon, lat in pts]}
        for name, pts in OFFSHORE_ISLANDS_LONLAT
    ]
    # Penanda geografis referensi (Samudera Hindia / jalur Batavia, Selat Malaka, Aceh)
    landmarks = [
        {"id": "LM_ACEH", "label": "Aceh (Utara)", "pos": list(project_lonlat(95.32, 5.55))},
        {"id": "LM_MALAKA", "label": "Selat Malaka → Johor", "pos": list(project_lonlat(102.35, 1.95))},
        {"id": "LM_BATAVIA", "label": "Samudera Hindia · Jalur VOC Batavia ↘", "pos": list(project_lonlat(100.35, -3.45))},
    ]

    # 2. Posisikan 9 wilayah aktif di titik lat/lon asli; entri karantina (luar/tak tentu) tidak dipetakan ke pulau
    region_by_holder = (category_cleaning or {}).get("region_by_holder") or {}
    reg_holders: dict[str, list[dict[str, Any]]] = defaultdict(list)
    h_region: dict[str, str] = {}
    quarantined_ids: list[str] = []
    for h in holders:
        hid = h["id"]
        rid = region_by_holder.get(hid) if region_by_holder else PLACE_TO_REGION.get(h.get("place_id") or "")
        if not rid or rid not in CC.ACTIVE_REGION_IDS:
            quarantined_ids.append(hid)
            continue
        reg_holders[rid].append(h)
        h_region[hid] = rid

    reg_centers = np.array([project_lonlat(rd["lon"], rd["lat"]) for rd in REGION_DEFS], dtype=np.float64)
    reg_radii = np.array([
        round(min(7.4, 3.4 + math.sqrt(max(1, len(reg_holders[rd["id"]]))) * 0.34), 2)
        for rd in REGION_DEFS
    ], dtype=np.float64)

    # Relaksasi ringan antar-pusat pulau jika ada 2 cincin yang terlalu dekat (mis. Padang vs Agam/Pagaruyung)
    orig_centers = reg_centers.copy()
    for _ in range(40):
        moved = False
        for i in range(len(REGION_DEFS)):
            for j in range(i + 1, len(REGION_DEFS)):
                dx = reg_centers[j, 0] - reg_centers[i, 0]
                dz = reg_centers[j, 1] - reg_centers[i, 1]
                dist = math.hypot(dx, dz) + 1e-6
                min_gap = reg_radii[i] + reg_radii[j] + 4.8
                if dist < min_gap:
                    push = 0.52 * (min_gap - dist)
                    ux, uz = dx / dist, dz / dist
                    reg_centers[i, 0] -= ux * push
                    reg_centers[i, 1] -= uz * push
                    reg_centers[j, 0] += ux * push
                    reg_centers[j, 1] += uz * push
                    moved = True
        if not moved:
            break

    regions_out: list[dict[str, Any]] = []
    reg_center_by_id: dict[str, tuple[float, float, float]] = {}
    for idx, rd in enumerate(REGION_DEFS):
        rid = rd["id"]
        hs = sorted(reg_holders[rid], key=lambda x: (x["period"][0], x["id"]))
        yrs = [x["period"][0] for x in hs]
        cx, cz = float(reg_centers[idx, 0]), float(reg_centers[idx, 1])
        rad = float(reg_radii[idx])
        reg_center_by_id[rid] = (cx, cz, rad)
        regions_out.append({
            "id": rid,
            "label": rd["label"],
            "short": rd["short"],
            "zone": rd["zone"],
            "color": rd["color"],
            "lat": rd["lat"],
            "lon": rd["lon"],
            "x": round(cx, 2),
            "z": round(cz, 2),
            "geo_x": round(float(orig_centers[idx, 0]), 2),
            "geo_z": round(float(orig_centers[idx, 1]), 2),
            "radius": round(rad, 2),
            "n_holders": len(hs),
            "year_min": min(yrs) if yrs else year_min,
            "year_max": max(yrs) if yrs else year_min,
            "places": rd["places"],
            "holder_ids": [x["id"] for x in hs],
        })

    # 3. Tata menara tokoh nol-tabrakan DI DALAM cincin masing-masing wilayah (Y = Warped-Y * Y_TOWER_SCALE)
    def y_of(yr: int) -> float:
        k = str(yr)
        base = float(time_warp_lut.get(k, yr - year_min))
        return base * Y_TOWER_SCALE + 2.2  # +2.2 di atas permukaan daratan relief Sumatera

    map_coords: dict[str, dict[str, Any]] = {}
    all_pts = []
    all_ids = []
    r_min_local = 2.15

    for rd in REGION_DEFS:
        rid = rd["id"]
        cx, cz, rad = reg_center_by_id[rid]
        hs = sorted(reg_holders[rid], key=lambda x: (x["period"][0], x["id"]))
        if not hs:
            continue
        n_r = len(hs)
        pts = np.zeros((n_r, 3), dtype=np.float64)
        # Inisialisasi spiral emas di dalam cincin pulau (radius efektif <= rad - 0.6)
        r_cap = max(2.2, rad - 0.5)
        for k, h in enumerate(hs):
            frac = math.sqrt((k + 0.5) / max(1, n_r))
            ang = k * 2.399963229728653
            pts[k, 0] = cx + (r_cap * 0.72 * frac) * math.cos(ang)
            pts[k, 1] = y_of(h["period"][0])
            pts[k, 2] = cz + (r_cap * 0.72 * frac) * math.sin(ang)

        # Pemisahan keras cKDTree lokal di dalam menara wilayah (Y terkunci ke waktu!)
        for _ in range(90):
            tree = cKDTree(pts)
            pairs = sorted(tree.query_pairs(r=r_min_local))
            if not pairs:
                break
            disp = np.zeros((n_r, 2), dtype=np.float64)
            for u, v in pairs:
                dx = pts[v, 0] - pts[u, 0]
                dy = pts[v, 1] - pts[u, 1]
                dz = pts[v, 2] - pts[u, 2]
                need_xz = math.sqrt(max(0.0, (r_min_local + 0.03) ** 2 - dy * dy))
                cur_xz = math.hypot(dx, dz)
                if cur_xz < 1e-6:
                    ang = ((u * 67 + v * 131) % 360) * (math.pi / 180.0)
                    ux, uz = math.cos(ang), math.sin(ang)
                    push = 0.55 * need_xz
                else:
                    ux, uz = dx / cur_xz, dz / cur_xz
                    push = 0.55 * max(0.0, need_xz - cur_xz)
                disp[u, 0] -= ux * push
                disp[u, 1] -= uz * push
                disp[v, 0] += ux * push
                disp[v, 1] += uz * push
            pts[:, 0] += disp[:, 0]
            pts[:, 2] += disp[:, 1]
            # Jaga agar tetap berada di dalam radius cincin pulau (dengan kelonggaran +1.8 untuk pita sangat padat)
            rx = pts[:, 0] - cx
            rz = pts[:, 2] - cz
            rr = np.hypot(rx, rz)
            lim = rad + 1.6
            over = rr > lim
            if np.any(over):
                pts[over, 0] = cx + rx[over] * (lim / rr[over])
                pts[over, 2] = cz + rz[over] * (lim / rr[over])

        for k, h in enumerate(hs):
            map_coords[h["id"]] = {
                "x": round(float(pts[k, 0]), 2),
                "y": round(float(pts[k, 1]), 2),
                "z": round(float(pts[k, 2]), 2),
                "region_id": rid,
            }
            all_pts.append(pts[k])
            all_ids.append(h["id"])

    # Verifikasi tabrakan global pada peta 3D
    pts_arr = np.array(all_pts, dtype=np.float64) if all_pts else np.zeros((0, 3))
    map_collisions = len(cKDTree(pts_arr).query_pairs(r=r_min_local - 0.05)) if len(pts_arr) >= 2 else 0

    # 4. Bangun Jembatan Keterhubungan Antar-Wilayah (hanya pasangan yang benar-benar berbukti!)
    h_by_id = {h["id"]: h for h in holders}
    bridge_kin: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    bridge_mob: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    bridge_chain: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for e in edges:
        u, v = e.get("from"), e.get("to")
        if u not in h_region or v not in h_region:
            continue
        ru, rv = h_region[u], h_region[v]
        if ru == rv:
            continue
        pair = (ru, rv) if ru < rv else (rv, ru)
        if e.get("type") == "KIN":
            bridge_kin[pair].append({
                "id": e["id"],
                "from": u,
                "to": v,
                "rel": e.get("relation_type") or "OTHER",
                "term": e.get("kin_term") or "",
            })
        elif e.get("type") == "CANDIDATE_SAME_HOLDER":
            bridge_mob[pair].append({
                "holder_a": u,
                "holder_b": v,
                "source": "SEED_CANDIDATE",
                "prob": 0.95,
            })
        elif e.get("type") == "TITLE_CHAIN":
            bridge_chain[pair].append({"id": e["id"], "from": u, "to": v})

    # Tambahkan kandidat mobilitas lintas tempat (Tier 3 Fellegi-Sunter)
    seen_mob = {tuple(sorted([x["holder_a"], x["holder_b"]])) for lst in bridge_mob.values() for x in lst}
    for r in entity_resolution.get("tier3_cross_place_mobility", []):
        u, v = r["holder_a"], r["holder_b"]
        if u not in h_region or v not in h_region:
            continue
        ru, rv = h_region[u], h_region[v]
        if ru == rv:
            continue
        pk = (u, v) if u < v else (v, u)
        if pk in seen_mob:
            continue
        seen_mob.add(pk)
        pair = (ru, rv) if ru < rv else (rv, ru)
        bridge_mob[pair].append({
            "holder_a": u,
            "holder_b": v,
            "source": "FELLEGI_SUNTER_T3",
            "prob": r["fs_prob"],
            "dt": r["dt"],
        })

    all_pairs = sorted(set(bridge_kin) | set(bridge_mob) | set(bridge_chain))
    bridges_out = []
    for ra, rb in all_pairs:
        ks = bridge_kin.get((ra, rb), [])
        ms = bridge_mob.get((ra, rb), [])
        cs = bridge_chain.get((ra, rb), [])
        bridges_out.append({
            "id": f"BR:{ra}__{rb}",
            "from_region": ra,
            "to_region": rb,
            "kin_count": len(ks),
            "mobility_count": len(ms),
            "chain_count": len(cs),
            "kin_edges": ks,
            "mobility_pairs": ms[:12],
            "chain_sample": cs[:8],
        })
    bridges_out.sort(key=lambda b: (-b["kin_count"], -b["mobility_count"], -b["chain_count"], b["id"]))

    return {
        "projection": {"lat0": LAT0, "lon0": LON0, "rot_deg": 34.0, "y_tower_scale": Y_TOWER_SCALE},
        "map_collisions_3d": int(map_collisions),
        "active_holders_count": len(h_region),
        "quarantined_holders_count": len(quarantined_ids),
        "quarantined_holder_ids": sorted(quarantined_ids),
        "coast_poly": coast_xz,
        "barisan_poly": barisan_xz,
        "islands": islands_xz,
        "landmarks": landmarks,
        "regions": regions_out,
        "bridges": bridges_out,
        "holders_map3d": map_coords,
    }
