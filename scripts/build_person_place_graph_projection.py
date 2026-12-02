#!/usr/bin/env python3
"""Bangun data/research/graph/person_place_graph_projection.json dari sumber kanonik terlacak.

Sumber : data/research/graph/person_place_graph_source.json
Keluaran: data/research/graph/person_place_graph_projection.json (deterministik)

Aturan (keputusan DF-2):
  * mempertahankan 70 node dan 101 edge (jumlah tersimpan pada sumber, bukan ditebak);
  * memvalidasi ID dan referensi; GAGAL pada ID duplikat atau endpoint menggantung;
  * menerapkan HANYA koreksi metadata yang tercantum pada `metadata_corrections` (tanggal, locator, provenance);
    payload relasi (sumber, tipe, target, status, ejaan sumber, kutipan) tidak pernah diubah;
  * `review_flags` (mis. SOURCE_SUPPORT_MISMATCH) TIDAK ditulis ke proyeksi: payload produksi tidak diubah;
  * urutan edge menurut ID; urutan node = urutan baseline pada sumber (baseline tidak terurut menurut kunci);
  * JSON stabil: indent=2, ensure_ascii=False, newline akhir; merekam versi skema dan versi generator.
Hanya pustaka standar Python. Tidak menyentuh database, runtime, atau Graphify.

  python scripts/build_person_place_graph_projection.py            # tulis keluaran
  python scripts/build_person_place_graph_projection.py --check    # gagal bila keluaran terlacak berbeda
  python scripts/build_person_place_graph_projection.py --no-corrections --stdout-sha   # sidik jari baseline (tanpa koreksi)
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

GENERATOR_NAME = "build_person_place_graph_projection.py"
GENERATOR_VERSION = "1.0.0"
SOURCE_SCHEMA = "person_place_graph_source/1.0.0"
REPO = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO / "data" / "research" / "graph" / "person_place_graph_source.json"
DEFAULT_OUTPUT = REPO / "data" / "research" / "graph" / "person_place_graph_projection.json"

# peta medan kanonik sumber -> medan proyeksi (lokasi di objek sumber)
EDGE_FIELD_MAP = {
    "edge_id": ("id",), "edge_kind": ("predicate",), "source": ("source",), "target": ("target",), "projection_status": ("status",),
    "date_as_written": ("date_or_interval",), "locator": ("source_locator",),
    "document_key": ("provenance", "document_key"), "document_label": ("provenance", "document_label"), "passage_key": ("provenance", "passage_key"),
    "source_spelling": ("provenance", "source_spelling"), "quote_short": ("provenance", "quote_short"), "dossier_id": ("provenance", "dossier_id"), "provenance_valid": ("provenance", "provenance_valid"),
    "status_label": ("presentation", "status_label"), "reason_not_approved": ("presentation", "reason_not_approved"), "display_reason": ("presentation", "display_reason"), "style": ("presentation", "style"),
}
NODE_FIELD_MAP = {"key": ("id",), "kind": ("type",), "label": ("label",), "projection_status": ("status",)}
NODE_META_FIELDS = ("actor_type", "dossier_id", "identity_status_source", "split_from", "split_into", "status_label", "unresolved")


class GraphSourceError(ValueError):
    pass


def _get(obj, path):
    for p in path:
        obj = obj[p]
    return obj


def _edge_to_projection(e):
    out = {}
    for k in e["projection_key_order"]:
        if k in EDGE_FIELD_MAP:
            out[k] = copy.deepcopy(_get(e, EDGE_FIELD_MAP[k]))
        elif k == "provenance_correction":
            continue  # hanya diterapkan dari metadata_corrections
        else:
            out[k] = copy.deepcopy(e["extra"][k])
    return out


def _node_to_projection(n):
    out = {}
    for k in n["projection_key_order"]:
        if k in NODE_FIELD_MAP:
            out[k] = copy.deepcopy(_get(n, NODE_FIELD_MAP[k]))
        else:
            out[k] = copy.deepcopy(n["place_or_actor_metadata"][k])
    return out


def validate_source(src):
    if src.get("schema_version") != SOURCE_SCHEMA:
        raise GraphSourceError(f"schema_version sumber harus {SOURCE_SCHEMA}")
    nodes, edges = src["nodes"], src["edges"]
    nid = [n["id"] for n in nodes]
    eid = [e["id"] for e in edges]
    for kind, ids in (("node", nid), ("edge", eid)):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            raise GraphSourceError(f"ID {kind} duplikat: {dup}")
    exp = src["expected_counts"]
    if (len(nodes), len(edges)) != (exp["nodes"], exp["edges"]):
        raise GraphSourceError(f"jumlah {len(nodes)}/{len(edges)} != {exp['nodes']}/{exp['edges']}")
    if eid != sorted(eid):
        raise GraphSourceError("edge harus terurut menurut ID")
    ns = set(nid)
    dangling = [(e["id"], k) for e in edges for k in ("source", "target") if e[k] not in ns]
    if dangling:
        raise GraphSourceError(f"endpoint menggantung: {dangling[:5]}")
    ebyid = {e["id"]: e for e in edges}
    for c in src["metadata_corrections"]:
        e = ebyid.get(c["edge_id"])
        if e is None:
            raise GraphSourceError(f"koreksi untuk edge tidak ada: {c['edge_id']}")
        if e["date_or_interval"] != c["expected_before"]["date_as_written"] or e["source_locator"]["fragment"] != c["expected_before"]["locator_fragment"]:
            raise GraphSourceError(f"prasyarat koreksi tidak cocok untuk {c['edge_id']}")
        if set(c["set"]) - {"date_as_written", "locator"} or set(c["set"].get("locator", {})) - {"page", "fragment"}:
            raise GraphSourceError(f"koreksi hanya boleh mengubah tanggal dan locator.page/fragment: {c['edge_id']}")
    flagged = {f["edge_id"] for f in src["review_flags"]}
    if flagged & {c["edge_id"] for c in src["metadata_corrections"]}:
        raise GraphSourceError("edge bertanda SOURCE_SUPPORT_MISMATCH tidak boleh dikoreksi")
    if src["projection_envelope"].get("layer_a_reviewed_relations"):
        raise GraphSourceError("tidak ada ReviewedRelation yang boleh dipromosikan")


def build_projection(src, apply_corrections=True, with_generator_block=True, source_sha256=""):
    validate_source(src)
    env = src["projection_envelope"]
    edges = [_edge_to_projection(e) for e in src["edges"]]
    if apply_corrections:
        by = {e["edge_id"]: e for e in edges}
        for c in src["metadata_corrections"]:
            e = by[c["edge_id"]]
            if "date_as_written" in c["set"]:
                e["date_as_written"] = c["set"]["date_as_written"]
            for k, v in c["set"].get("locator", {}).items():
                e["locator"][k] = v
            e["provenance_correction"] = copy.deepcopy(c["provenance_correction"])
    out = {}
    for k in src["projection_top_key_order"]:
        if k == "layer_b_nodes":
            out[k] = [_node_to_projection(n) for n in src["nodes"]]
        elif k == "layer_b_edges":
            out[k] = edges
        else:
            out[k] = copy.deepcopy(env[k])
    if with_generator_block:
        out["generator"] = {"name": GENERATOR_NAME, "version": GENERATOR_VERSION, "source_schema_version": src["schema_version"], "source_sha256": source_sha256, "corrections_applied": [c["edge_id"] for c in src["metadata_corrections"]] if apply_corrections else []}
    return out


def dumps(projection):
    return json.dumps(projection, indent=2, ensure_ascii=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    ap.add_argument("--check", action="store_true", help="bandingkan dengan keluaran terlacak; exit 1 bila berbeda")
    ap.add_argument("--no-corrections", action="store_true", help="tanpa koreksi (untuk sidik jari baseline)")
    ap.add_argument("--stdout-sha", action="store_true", help="cetak SHA-256 keluaran tanpa blok generator dan tanpa menulis")
    a = ap.parse_args(argv)
    raw = a.source.read_bytes()
    src = json.loads(raw.decode("utf-8"))
    try:
        if a.stdout_sha:
            text = dumps(build_projection(src, apply_corrections=not a.no_corrections, with_generator_block=False))
            print(hashlib.sha256(text.encode("utf-8")).hexdigest())
            return 0
        text = dumps(build_projection(src, apply_corrections=not a.no_corrections, source_sha256=hashlib.sha256(raw).hexdigest()))
    except GraphSourceError as exc:
        print(f"GAGAL: {exc}", file=sys.stderr)
        return 2
    if a.check:
        cur = a.output.read_text(encoding="utf-8") if a.output.exists() else None
        if cur != text:
            print("keluaran terlacak berbeda dari hasil generator", file=sys.stderr)
            return 1
        print("keluaran terlacak sama dengan hasil generator")
        return 0
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(text, encoding="utf-8")
    print(f"ditulis {a.output} ({len(src['nodes'])} node / {len(src['edges'])} edge)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
