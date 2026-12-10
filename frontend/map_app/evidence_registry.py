"""Read-only loader for the approved nine-edge evidence registry."""

import json
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType


REGISTRY_PATH = Path(__file__).resolve().parent / "evidence_registry" / "evidence_registry_v1.json"
REQUIRED_FIELDS = {
    "evidence_id", "registry_version", "edge_ids", "relation_types",
    "evidence_label", "source_id", "source_title", "source_type",
    "source_artifact_path_internal", "source_artifact_public_url",
    "source_url_status", "volume_or_unit", "entry_or_document_date_text",
    "date_role", "valid_time_start", "valid_time_end", "date_precision",
    "pdf_page", "printed_page", "folio", "scan_id", "markdown_path_internal",
    "markdown_line_start", "markdown_line_end", "locator_display", "excerpt_text",
    "excerpt_language", "excerpt_role", "excerpt_display_policy",
    "excerpt_start_locator", "excerpt_end_locator", "excerpt_is_complete_passage",
    "excerpt_ellipsis_policy", "researcher_translation", "translation_status",
    "textual_role", "source_voice", "translation_role", "source_dependency_cluster",
    "actor_ids", "actor_attribution_status", "represented_collective_ids",
    "representation_scope", "locus_ids", "phase_ids", "claim_or_relation_type",
    "evidence_vector", "uncertainty_vector", "researcher_decision", "approval_status",
    "interpretation_boundary", "reopening_condition", "public_visibility",
    "access_policy", "created_from_package", "created_from_manifest_sha256",
    "record_sha256",
}


def _freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


@lru_cache(maxsize=1)
def load_registry():
    """Read the fixed, versioned registry; never resolve a request path."""
    payload = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    if payload.get("registry_id") != "PAINAN_STEMM_EVIDENCE_REGISTRY_V1":
        raise ValueError("Unexpected evidence registry identity")
    records = payload.get("records", [])
    indexed = {}
    approved_edges = set(payload.get("approved_edge_ids", []))
    for record in records:
        missing = REQUIRED_FIELDS.difference(record)
        if missing:
            raise ValueError(f"Evidence record is missing required fields: {sorted(missing)}")
        evidence_id = record["evidence_id"]
        if evidence_id in indexed:
            raise ValueError("Duplicate evidence ID in registry")
        if not set(record["edge_ids"]).issubset(approved_edges):
            raise ValueError("Evidence record references an unknown network edge")
        if record["source_id"] not in {"docs/DR166.md", "docs/DR1663.md"}:
            raise ValueError("Unexpected source identity")
        if not record["locator_display"] or not record["interpretation_boundary"]:
            raise ValueError("Evidence record is missing its locator or interpretation boundary")
        indexed[evidence_id] = _freeze(record)
    return MappingProxyType(indexed)


def public_link_context(url_for):
    """Return only fields needed by the network drawer, excluding local paths."""
    result = {}
    for evidence_id, record in load_registry().items():
        result[evidence_id] = {
            "url": url_for(evidence_id),
            "evidence_label": record["evidence_label"],
            "source_title": record["source_title"],
            "locator_display": record["locator_display"],
            "textual_role": record["textual_role"],
            "translation_role": record["translation_role"],
            "source_dependency_cluster": record["source_dependency_cluster"],
            "researcher_decision": record["researcher_decision"],
            "interpretation_boundary": record["interpretation_boundary"],
            "excerpt_text": record["excerpt_text"],
            "excerpt_language": record["excerpt_language"],
            "excerpt_role": record["excerpt_role"],
            "excerpt_display_policy": record["excerpt_display_policy"],
            "relation_types": list(record["relation_types"]),
        }
    return result
