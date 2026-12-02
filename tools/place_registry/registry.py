"""Stable place registry: namespace config, UUIDv5 place IDs, variants, legacy-node map,
five-edge evidence locators, search alias, read-only graph resolution, rollback.

Design rules (artefak 90, 85, 98-101):
- place_id = "PLACE:PL-" + uuid5(namespace, "place-registry-record:" + registry_record_key)
- the seed never depends on label, graph-node key, coordinates or output order
- the namespace is read from tracked configuration only (no environment override)
- lexical variant relations are never historical edges and are excluded from metrics
- the graph input is never mutated; resolution returns a new structure
"""
import copy
import hashlib
import json
import os
import re
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "research" / "place_registry"
CONFIG_PATH = DATA_DIR / "registry_config.json"
CONFIG_HASH_PATH = DATA_DIR / "registry_config.sha256"
SEED_RX = re.compile(r"^place-registry-record:[A-Z0-9](?:[A-Z0-9-]*[A-Z0-9])?$")
PREDICATE = "PERSON_PLACE_CANDIDATE"


def _sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def normalize_form(s):
    return unicodedata.normalize("NFC", s).strip().casefold()


# ---------------- namespace configuration ----------------
def load_config(path=None):
    """Namespace is read from tracked configuration only; the environment is never consulted."""
    return json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))


def config_sha256(path=None):
    return _sha256_file(path or CONFIG_PATH)


def recorded_config_sha256():
    return CONFIG_HASH_PATH.read_text(encoding="utf-8").split()[0]


def create_namespace_config(overwrite_guard_dir=DATA_DIR):
    """Generate the production namespace (UUIDv4) exactly once; refuse to overwrite."""
    d = Path(overwrite_guard_dir)
    cfg_path, hash_path = d / "registry_config.json", d / "registry_config.sha256"
    if cfg_path.exists() or hash_path.exists():
        raise FileExistsError("namespace already created; it is immutable")
    ns = uuid.uuid4()
    cfg = {
        "registry_schema_version": "1.0",
        "place_registry_uuid_namespace": str(ns),
        "place_id_algorithm": "uuid5",
        "place_id_prefix": "PLACE:PL-",
        "seed_prefix": "place-registry-record:",
        "namespace_provenance": {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "tool": "tools/place_registry/registry.py:create_namespace_config (uuid.uuid4)",
            "process_id": os.getpid(),
            "environment_override": "PROHIBITED",
        },
    }
    d.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    hash_path.write_text(_sha256_file(cfg_path) + "  registry_config.json\n", encoding="utf-8")
    return cfg


# ---------------- stable ID ----------------
def validate_seed(seed):
    if not seed:
        raise ValueError("EMPTY_SEED")
    if seed != seed.strip() or any(c.isspace() for c in seed):
        raise ValueError("WHITESPACE_IN_SEED")
    if not seed.isascii() or unicodedata.normalize("NFC", seed) != seed:
        raise ValueError("NON_ASCII_OR_NON_NFC_SEED")
    if not SEED_RX.match(seed):
        raise ValueError("SEED_SYNTAX")
    return seed


def compute_place_id(namespace, seed, **_ignored_metadata):
    """Label, slug, legacy node, coordinates and order are accepted and ignored by design."""
    return "PLACE:PL-" + str(uuid.uuid5(namespace, validate_seed(seed)))


def assert_no_collision(reg, seed, place_id):
    key = seed.split(":", 1)[1] if seed.startswith("place-registry-record:") else seed
    for p in reg.places:
        if p["place_id"] == place_id and p["registry_record_key"] != key:
            raise ValueError("UUID_COLLISION")
        if p["registry_record_key"] == key and p["place_id"] != place_id:
            raise ValueError("KEY_REMAP")


# ---------------- registry ----------------
@dataclass
class Registry:
    places: list
    variants: list
    legacy: list
    relations: list
    edge_evidence: list

    @property
    def place(self):
        return self.places[0]


def load_registry(data_dir=None):
    d = Path(data_dir or DATA_DIR)
    place = json.loads((d / "painan_registry_record.json").read_text(encoding="utf-8"))
    vl = json.loads((d / "painan_variant_and_legacy_map.json").read_text(encoding="utf-8"))
    ev = json.loads((d / "edge_evidence_locators.json").read_text(encoding="utf-8"))
    return Registry([place], vl["variants"], vl["legacy_node_map"], vl["lexical_relations"], ev["edges"])


def search(reg, text):
    """Resolve a query to a place_id via canonical label or SAME_PLACE search aliases only."""
    q = normalize_form(text)
    for p in reg.places:
        if q == p["canonical_label_normalized"]:
            return p["place_id"]
    for v in reg.variants:
        if v["is_search_alias"] and v["identity_decision"] == "SAME_PLACE" and q == v["source_form_normalized"]:
            return v["place_id"]
    return None


# ---------------- graph resolution (read-only) ----------------
def _record_id(e):
    loc = e.get("source_locator") or {}
    if loc.get("volume") and loc.get("fragment"):
        return f"{loc['volume']}:{loc['fragment']}"
    return "NULL_SOURCE_LOCATOR:" + e["id"]


def composite_key(e, target):
    return "|".join([e["source"], target, e["predicate"], _record_id(e), (e.get("provenance") or {}).get("passage_key") or "NULL_PASSAGE:" + e["id"]])


def resolve_graph(graph, reg):
    """Return a resolved copy: legacy place nodes mapped to the canonical place; the input is untouched.
    Edges flagged HELD_UNSUPPORTED keep their legacy target and carry evidence_hold=True (preserved, not lost)."""
    g = copy.deepcopy(graph)
    lmap = {m["legacy_node_id"]: m for m in reg.legacy}
    evid = {x["edge_id"]: x for x in reg.edge_evidence}
    pid = reg.place["place_id"]
    edges, accounted = [], []
    for e in g["edges"]:
        x = evid.get(e["id"])
        if x:
            accounted.append(e["id"])
        held = bool(x and x["migration_status"] == "HELD_UNSUPPORTED")
        if e["target"] in lmap and not held:
            e["target"] = lmap[e["target"]]["place_id"]
        e["evidence_hold"] = held
        edges.append(e)
    ckeys = {e["id"]: composite_key(e, e["target"]) for e in edges}
    dup = len(ckeys) - len(set(ckeys.values()))
    display = []
    for n in g["nodes"]:
        m = lmap.get(n["id"])
        if m:
            continue
        display.append(n)
    display.append({"id": pid, "type": "PLACE", "label": reg.place["canonical_label"], "status": reg.place["entity_status"], "legacy_nodes": sorted(lmap)})
    degree = {}
    for e in edges:
        if e["predicate"] == "LEXICAL_VARIANT_OF" or e["evidence_hold"]:
            continue
        degree[e["target"]] = degree.get(e["target"], 0) + 1
    display_edges = [e for e in edges if not e["evidence_hold"]]
    degree_all = {}
    for e in edges:
        if e["predicate"] != "LEXICAL_VARIANT_OF":
            degree_all[e["target"]] = degree_all.get(e["target"], 0) + 1
    return {
        "graph": g, "nodes": g["nodes"], "edges": edges, "display_nodes": display, "display_edges": display_edges,
        "composite_keys": ckeys, "duplicate_composite_keys": dup, "target_edges_accounted": accounted,
        "lost_edges": len(graph["edges"]) - len(edges),
        "lexical_edges_in_metrics": sum(1 for e in edges if e["predicate"] == "LEXICAL_VARIANT_OF"),
        "historical_edges_added": len(edges) - len(graph["edges"]),
        "place_degree": degree, "place_degree_including_held": degree_all,
    }


def build_rollback_manifest(graph, reg):
    return {
        "graph_sha256_canonical": canonical_hash(graph),
        "edge_targets": {e["id"]: e["target"] for e in graph["edges"]},
        "registry_added": {"places": [p["place_id"] for p in reg.places], "variants": [v["variant_id"] for v in reg.variants],
                           "legacy": [m["legacy_node_id"] for m in reg.legacy]},
    }


def rollback(resolved, manifest):
    """Restore pre-migration targets from the manifest; provenance and source forms are never removed."""
    g = copy.deepcopy(resolved["graph"])
    for e in g["edges"]:
        e["target"] = manifest["edge_targets"][e["id"]]
        e.pop("evidence_hold", None)
    return g


def validate_registry(reg, schema=None):
    """Return a list of schema violations (empty = valid)."""
    sc = schema or json.loads((DATA_DIR / "place_registry_schema.json").read_text(encoding="utf-8"))
    en, bad = sc["enums"], []
    chk = lambda name, rec, field, enum=None: bad.append((name, field, rec.get(field))) if rec.get(field) not in en[enum or field] else None
    for p in reg.places:
        for f in ("entity_status", "entity_type", "identity_decision_status", "confidence"):
            chk("place", p, f)
        for f in ("place_id", "registry_record_key", "canonical_label", "canonical_label_normalized", "registry_schema_version", "created_at", "created_by_process", "identity_decision_authority"):
            if not p.get(f):
                bad.append(("place", f, None))
    for v in reg.variants:
        for f in ("variant_type", "identity_decision", "confidence"):
            chk("variant", v, f)
        for f in ("source_form", "source_form_normalized", "identity_authority"):
            if not v.get(f):
                bad.append(("variant", f, None))
        if v["identity_decision"] == "SAME_PLACE" and not v.get("identity_authority"):
            bad.append(("variant", "authority_required", None))
    for m in reg.legacy:
        chk("legacy", m, "mapping_type"); chk("legacy", m, "mapping_status")
        if not m.get("migration_batch_id") or not m.get("mapping_evidence"):
            bad.append(("legacy", "batch_or_evidence", None))
    ids = {p["place_id"] for p in reg.places}
    for rec in list(reg.variants) + list(reg.legacy) + list(reg.relations):
        if rec["place_id"] not in ids:
            bad.append(("fk", "place_id", rec["place_id"]))
    for e in reg.edge_evidence:
        chk("edge", e, "adjudication_disposition"); chk("edge", e, "adjudication_confidence"); chk("edge", e, "migration_status")
    return bad
