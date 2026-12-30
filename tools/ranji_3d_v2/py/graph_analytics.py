"""Analitik graf networkx & uji eksak scipy untuk Ranji 3D v2."""


def compute_analytics(holders: list[dict], edges: list[dict], polities: list[dict], regen_models: dict) -> tuple[dict, dict, dict]:
    """Hitung sentralitas betweenness, komunitas tempat, dan uji eksak scipy."""
    import networkx as nx
    from scipy.stats import fisher_exact

    hmap = {h["holder_id"]: h for h in holders}
    pmap = {p["polity_id"]: p for p in polities}

    G = nx.Graph()
    for h in holders:
        G.add_node(h["holder_id"])

    Gp = nx.Graph()
    for p in polities:
        if p["polity_id"] != "PLACE:UMUM":
            Gp.add_node(p["polity_id"])

    for e in edges:
        u, v = e["from_id"], e["to_id"]
        if u in hmap and v in hmap and u != v:
            G.add_edge(u, v)
            pu, pv = hmap[u]["place_id"], hmap[v]["place_id"]
            if pu != pv and "PLACE:UMUM" not in (pu, pv) and pu in pmap and pv in pmap:
                w = Gp[pu][pv]["weight"] + 1 if Gp.has_edge(pu, pv) else 1
                Gp.add_edge(pu, pv, weight=w)
        elif u in pmap and v in pmap and u != v and "PLACE:UMUM" not in (u, v):
            w = Gp[u][v]["weight"] + 1 if Gp.has_edge(u, v) else 1
            Gp.add_edge(u, v, weight=w)

    # Hubungkan tempat yang berbagi garis gelar lokal yang sama
    by_title = {}
    for h in holders:
        tid, pid = h.get("title_line_id"), h["place_id"]
        if tid and pid != "PLACE:UMUM" and pid in pmap:
            by_title.setdefault(tid, set()).add(pid)
    for pids in by_title.values():
        plist = sorted(pids)
        for i in range(len(plist)):
            for j in range(i + 1, len(plist)):
                pu, pv = plist[i], plist[j]
                w = Gp[pu][pv]["weight"] + 1 if Gp.has_edge(pu, pv) else 1
                Gp.add_edge(pu, pv, weight=w)

    hb = nx.betweenness_centrality(G) if G.number_of_nodes() else {}
    pb = nx.betweenness_centrality(Gp) if Gp.number_of_nodes() else {}

    top_holders = [
        {
            "id": hid,
            "label": hmap[hid]["display_label"],
            "place_id": hmap[hid]["place_id"],
            "betweenness": round(float(score), 4),
            "degree": int(G.degree(hid)),
        }
        for hid, score in sorted(hb.items(), key=lambda kv: (-kv[1], -G.degree(kv[0]), kv[0]))[:15]
        if score > 0
    ]
    top_places = [
        {
            "polity_id": pid,
            "label": pmap[pid]["label"],
            "betweenness": round(float(score), 4),
            "degree": int(Gp.degree(pid)),
        }
        for pid, score in sorted(pb.items(), key=lambda kv: (-kv[1], -Gp.degree(kv[0]), kv[0]))[:10]
    ]

    comms_out = []
    mod_q = 0.0
    if Gp.number_of_edges() > 0:
        comms = list(nx.algorithms.community.greedy_modularity_communities(Gp, weight="weight"))
        mod_q = round(float(nx.algorithms.community.modularity(Gp, comms, weight="weight")), 3)
        for idx, c in enumerate(comms, 1):
            comms_out.append({
                "community_id": idx,
                "size": len(c),
                "places": [pmap[p]["label"] for p in sorted(c) if p in pmap],
            })

    # Uji eksak Fisher pada peran Panglima/Regen pra-1705 vs >=1705
    pre_pang = sum(1 for h in holders if h["y0"] < 1705 and h["role_class"] == "PANGLIMA")
    pre_reg = sum(1 for h in holders if h["y0"] < 1705 and h["role_class"] == "REGENT")
    post_pang = sum(1 for h in holders if h["y0"] >= 1705 and h["role_class"] == "PANGLIMA")
    post_reg = sum(1 for h in holders if h["y0"] >= 1705 and h["role_class"] == "REGENT")
    fisher_or, fisher_p = fisher_exact([[post_reg, post_pang], [pre_reg, pre_pang]])

    tl_surv = regen_models.get("tenure_lifelines", {}).get("survival_summary", {})
    smug = regen_models.get("local_roles_and_resistance", {}).get("smuggling_resistance", {}).get("stats", {})

    analytics = {
        "engine_nx": f"networkx {nx.__version__}",
        "modularity_q": mod_q,
        "n_communities": len(comms_out),
        "communities": comms_out,
        "top_bridging_holders": top_holders,
        "top_bridging_places": top_places,
        "scipy_role_shift": {
            "test": "Fisher exact (Regen vs Panglima: >=1705 vs <1705)",
            "odds_ratio": round(float(fisher_or), 3),
            "p_value": round(float(fisher_p), 6),
            "table": {"post_regent": post_reg, "post_panglima": pre_pang if False else post_pang, "pre_regent": pre_reg, "pre_panglima": pre_pang},
        },
        "survival_km": tl_surv,
        "smuggling_or": smug,
        "caution": "Sentralitas betweenness dan uji statistik mencerminkan kepadatan atestasi korpus VOC yang dibaca, bukan ukuran kuasa absolut.",
    }
    holder_scores = {hid: round(float(hb.get(hid, 0.0)), 5) for hid in hmap}
    place_scores = {pid: round(float(pb.get(pid, 0.0)), 5) for pid in pmap}
    return analytics, holder_scores, place_scores
