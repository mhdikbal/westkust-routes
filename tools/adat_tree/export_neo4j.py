"""Ekspor benih pohon adat (dan klaim sekunder) ke Neo4j: Cypher idempoten + CSV.

Benih JSON tetap sumber tunggal; validator (schema.validate) adalah gerbang. Ekspor ini hanya memetakan isi benih,
tidak menambah relasi baru, tidak menghitung skor, dan membawa kutipan+lokator pada setiap relasi bukti.

Pemakaian:
    python3 -B tools/adat_tree/export_neo4j.py --out outputs/neo4j-export/latest
    cypher-shell -u neo4j -p <sandi> -f outputs/neo4j-export/latest/adat_tree.cypher
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from adat_tree import schema as S  # noqa: E402

SEED = ROOT / "data" / "research" / "adat_tree" / "adat_tree_seed.json"
CLAIMS = ROOT / "data" / "research" / "adat_tree" / "secondary_claims.json"
LABELS = ("TitleLine", "Holder", "Structure", "Seat", "PlaceNote", "Alias", "Evidence", "SecondaryClaim")


def _loc(loc):
    return {"volume": loc.get("volume", ""), "file": loc.get("file", ""), "line_start": int(loc.get("line_start", 0)),
            "line_end": int(loc.get("line_end", 0)), "letter_id": loc.get("letter_id", "")}


def _period(p):
    a, _, b = str(p).partition("-")
    return int(a), int(b or a)


def build_graph(seed, claims=None):
    nodes, rels, seen_ev = [], [], {}
    label_of = {}

    def node(label, i, props):
        nodes.append({"label": label, "id": i, "props": props}); label_of[i] = label

    def rel(typ, a, b, props, key=None):
        rels.append({"type": typ, "start": a, "end": b, "start_label": label_of[a], "end_label": label_of[b],
                     "props": dict(props, rel_id=key or f"{typ}:{a}->{b}")})

    def evidence(owner, evs):
        for e in evs or []:
            loc = _loc(e["locator"])
            h = hashlib.sha1(e["quote"].encode("utf-8")).hexdigest()[:10]
            eid = f"EV:{loc['volume']}:{loc['letter_id'] or ''}:{loc['line_start']}-{loc['line_end']}:{h}"
            if eid not in seen_ev:
                seen_ev[eid] = True
                node("Evidence", eid, dict(loc, quote=e["quote"]))
            rel("ATTESTED_BY", owner, eid, {}, key=f"ATTESTED_BY:{owner}->{eid}")

    for t in sorted(seed["title_lines"], key=lambda x: x["title_line_id"]):
        rg = t.get("researcher_gloss") or ""
        gl = {"researcher_gloss": rg.get("gloss", ""), "researcher_gloss_status": rg.get("status", ""), "researcher_gloss_date": rg.get("date", ""),
              "researcher_gloss_secondary": rg.get("secondary_support", "")} if isinstance(rg, dict) else {"researcher_gloss": rg}
        node("TitleLine", t["title_line_id"], dict({"label": t["label"], "layer": t["layer"], "holder_model": t["holder_model"],
                                                     "multi_polity": bool(t.get("multi_polity", False)), "source_forms": list(t["source_forms"]),
                                                     "note": t.get("note") or ""}, **gl))
    for h in sorted(seed["holders"], key=lambda x: x["holder_id"]):
        a, b = _period(h["period"])
        node("Holder", h["holder_id"], {"holder_kind": h["holder_kind"], "period_start": a, "period_end": b, "source_form": h["source_form"],
                                         "place_hint": h.get("place_hint") or "", "polity": h.get("polity") or "",
                                         "identity_status": h["identity_status"], "note": h.get("note") or ""})
    for x in sorted(seed.get("structures", []), key=lambda x: x["structure_id"]):
        node("Structure", x["structure_id"], {"label": x["label"], "researcher_gloss": x.get("researcher_gloss") or "", "gloss_status": x.get("gloss_status") or ""})
    for x in sorted(seed.get("seats", []), key=lambda x: x["seat_id"]):
        node("Seat", x["seat_id"], {"label": x["label"], "designation_kind": x["designation_kind"], "source_forms": list(x["source_forms"]),
                                     "researcher_gloss": x.get("researcher_gloss") or "", "gloss_status": x.get("gloss_status") or ""})
    for p in sorted(seed.get("place_notes", []), key=lambda x: x["place_note_id"]):
        node("PlaceNote", p["place_note_id"], {"source_form": p["source_form"], "gloss": p["gloss"], "gloss_status": p["gloss_status"], "note": p.get("note") or ""})
    for a in sorted(seed.get("alias_statements", []), key=lambda x: x["alias_id"]):
        node("Alias", a["alias_id"], {"alias_forms": list(a["alias_forms"]), "scope": a["scope"], "note": a.get("note") or ""})

    # bukti pada simpul
    for k, idk in (("holders", "holder_id"), ("structures", "structure_id"), ("seats", "seat_id"), ("place_notes", "place_note_id"), ("alias_statements", "alias_id")):
        for x in sorted(seed.get(k, []), key=lambda x: x[idk]):
            evidence(x[idk], x.get("evidence"))

    for h in sorted(seed["holders"], key=lambda x: x["holder_id"]):
        if h["holder_kind"] == "TITLED_AT_TIME":
            rel("HOLDS_TITLE", h["holder_id"], h["title_line_id"], {"period": h["period"]})
    for t in sorted(seed["title_lines"], key=lambda x: x["title_line_id"]):
        if t.get("exonym_of"):
            rel("EXONYM_OF", t["title_line_id"], t["exonym_of"], {})
        for c in t.get("exonym_candidate_of") or []:
            rel("EXONYM_CANDIDATE_OF", t["title_line_id"], c, {"status": "CANDIDATE"})
    for a in sorted(seed.get("alias_statements", []), key=lambda x: x["alias_id"]):
        rel("ALIAS_OF", a["alias_id"], a["holder_id"], {})
    for k in sorted(seed["kin_edges"], key=lambda x: x["edge_id"]):
        rel("KIN", k["from_id"], k["to_id"], dict(_loc(k["locator"]), edge_id=k["edge_id"], relation_type=k["relation_type"],
                                                  kin_term_source=k["kin_term_source"], interpretation_caveat=k.get("interpretation_caveat") or "",
                                                  confidence=k["confidence"], attested_by_source=bool(k["attested_by_source"]), quote=k["quote"]),
            key=k["edge_id"])
    for lk in sorted(seed.get("holder_links", []), key=lambda x: x["link_id"]):
        rel("POSSIBLE_SAME_HOLDER", lk["a"], lk["b"], {"status": lk["status"], "basis": lk.get("basis") or ""}, key=lk["link_id"])
    for x in sorted(seed.get("seats", []), key=lambda x: x["seat_id"]):
        rel("SEAT_IN", x["seat_id"], x["structure_id"], {})
    for x in sorted(seed.get("structure_edges", []), key=lambda x: x["edge_id"]):
        rel(x["kind"], x["from_id"], x["to_id"], dict(_loc(x["locator"]), edge_id=x["edge_id"], confidence=x["confidence"], quote=x["quote"],
                                                      note=x.get("note") or ""), key=x["edge_id"])

    for c in sorted((claims or {}).get("claims", []), key=lambda x: x["claim_id"]):
        src = (claims.get("sources") or {}).get(c["source"], {})
        node("SecondaryClaim", c["claim_id"], {"source": c["source"], "author": src.get("author", ""), "year": src.get("year", 0), "page": c["page"],
                                                "quote": c["quote"], "summary_id": c.get("summary_id") or "", "relation_to_primary": c["relation_to_primary"],
                                                "identity_confirmed": bool(c["identity_confirmed"]), "links": list(c.get("links", [])), "note": c.get("note") or ""})
        for i in c.get("links", []):
            if i in label_of and label_of[i] in ("Holder", "TitleLine", "PlaceNote"):
                rel("ABOUT", c["claim_id"], i, {})
    return {"nodes": nodes, "rels": rels}


def _lit(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if v is None:
        return "null"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_lit(x) for x in v) + "]"
    return json.dumps(str(v), ensure_ascii=False)


def _map(d):
    return "{" + ", ".join(f"{k}: {_lit(d[k])}" for k in sorted(d)) + "}"


def to_cypher(g):
    out = ["// Pohon adat Pantai Barat: ekspor dari benih tervalidasi. Jangan disunting tangan; jalankan ulang export_neo4j.py."]
    for lab in LABELS:
        out.append(f"CREATE CONSTRAINT {lab.lower()}_id IF NOT EXISTS FOR (n:{lab}) REQUIRE n.id IS UNIQUE")
    for n in g["nodes"]:
        out.append(f"MERGE (n:{n['label']} {{id: {_lit(n['id'])}}}) SET n += {_map(n['props'])}")
    for r in g["rels"]:
        p = dict(r["props"]); key = p.pop("rel_id")
        out.append(f"MATCH (a:{r['start_label']} {{id: {_lit(r['start'])}}}), (b:{r['end_label']} {{id: {_lit(r['end'])}}}) "
                   f"MERGE (a)-[r:{r['type']} {{rel_id: {_lit(key)}}}]->(b) SET r += {_map(p)}")
    return ";\n".join(out) + ";\n"


README = """# Ekspor Neo4j pohon adat

Berkas di folder ini dihasilkan oleh `tools/adat_tree/export_neo4j.py` dari `data/research/adat_tree/adat_tree_seed.json`
dan `secondary_claims.json`. Benih JSON adalah sumber tunggal; ekspor hanya jalan bila validator (`schema.validate`) lolos.

- `adat_tree.cypher`: pernyataan idempoten (MERGE). Muat dengan `cypher-shell -f adat_tree.cypher` atau tempel di Neo4j Browser.
- `nodes.csv`, `relationships.csv`: id, label/jenis, dan properti dalam JSON.

Aturan yang dibawa dari benih: identitas pemegang tidak pernah CONFIRMED; POSSIBLE_SAME_HOLDER hanya CANDIDATE;
relasi KIN, MEMBAWAHI, ASAL_USUL_WILAYAH membawa kutipan dan lokator; istilah kerabat Belanda dicatat apa adanya.
Tidak ada relasi mamak-kemenakan atau skor kepercayaan yang disimpulkan oleh ekspor ini.
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "outputs" / "neo4j-export" / "latest"))
    a = ap.parse_args(argv)
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    errs = S.validate(seed)
    if errs:
        raise SystemExit("benih tidak lolos validator:\n" + "\n".join(errs))
    claims = json.loads(CLAIMS.read_text(encoding="utf-8")) if CLAIMS.exists() else {"claims": []}
    g = build_graph(seed, claims)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "adat_tree.cypher").write_text(to_cypher(g), encoding="utf-8")
    with open(out / "nodes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "label", "props_json"])
        for n in g["nodes"]:
            w.writerow([n["id"], n["label"], json.dumps(n["props"], ensure_ascii=False, sort_keys=True)])
    with open(out / "relationships.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["rel_id", "type", "start", "end", "props_json"])
        for r in g["rels"]:
            p = dict(r["props"]); key = p.pop("rel_id")
            w.writerow([key, r["type"], r["start"], r["end"], json.dumps(p, ensure_ascii=False, sort_keys=True)])
    (out / "README.md").write_text(README, encoding="utf-8")
    print(f"{len(g['nodes'])} simpul, {len(g['rels'])} relasi -> {out}")


if __name__ == "__main__":
    main()
