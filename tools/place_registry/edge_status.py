"""Additive edge-status overlay (Pass G2C1): soft removal of unsupported edges.

The protected graph source is never edited and the physical edge record is never deleted.
An overlay record only marks an edge inactive in the default historical graph; audit mode
still returns it with its disposition. Rollback reactivates exactly the named edge.
"""
import copy
import json
from datetime import datetime, timezone
from pathlib import Path

from . import registry as R

OVERLAY_PATH = R.DATA_DIR / "edge_status_overlay.json"
EDGE_STATUS_DOMAIN = {"UNRESOLVED", "WEAK_CANDIDATE", "STRONG_CANDIDATE", "SPLIT_COMPLETED", "CO_MENTION_ONLY", "REJECTED_UNSUPPORTED"}
DISPOSITION_DOMAIN = {"UNSUPPORTED_EDGE_REMOVE", "REQUIRES_FURTHER_SOURCE_CHECK", "VALID_EDGE_WITH_PARALLEL_TEXT_EVIDENCE", "VALID_EDGE_WITH_BROADER_CONTEXT",
                      "VALID_EDGE_CORRECT_LOCATOR_REQUIRED", "VALID_EDGE_LITERAL_IN_SOURCE_PASSAGE"}
ROLLBACK_DOMAIN = {"AVAILABLE", "APPLIED"}
REQUIRED = ("edge_id", "edge_status", "active_in_historical_graph", "adjudication_disposition", "rejection_reason", "adjudication_evidence",
            "supersedes_previous_status", "adjudicated_at", "adjudication_process", "rollback_status", "notes")


def load_overlay(path=None):
    return loads_overlay(Path(path or OVERLAY_PATH).read_text(encoding="utf-8"))


def loads_overlay(text):
    return json.loads(text)


def dumps_overlay(overlay):
    return json.dumps(overlay, indent=2, ensure_ascii=False) + "\n"


def get_record(overlay, edge_id):
    for r in overlay["records"]:
        if r["edge_id"] == edge_id:
            return r
    return None


def validate_overlay(overlay):
    """Return a list of violations (empty = valid)."""
    bad = []
    for r in overlay.get("records", []):
        for f in REQUIRED:
            if f not in r or r[f] in (None, ""):
                bad.append((r.get("edge_id"), "missing:" + f))
        if r.get("edge_status") not in EDGE_STATUS_DOMAIN:
            bad.append((r.get("edge_id"), "edge_status", r.get("edge_status")))
        if not isinstance(r.get("active_in_historical_graph"), bool):
            bad.append((r.get("edge_id"), "active_in_historical_graph"))
        if r.get("adjudication_disposition") not in DISPOSITION_DOMAIN:
            bad.append((r.get("edge_id"), "adjudication_disposition"))
        if r.get("rollback_status") not in ROLLBACK_DOMAIN:
            bad.append((r.get("edge_id"), "rollback_status"))
        if r.get("edge_status") == "REJECTED_UNSUPPORTED" and r.get("active_in_historical_graph") is not False:
            bad.append((r.get("edge_id"), "rejected_must_be_inactive"))
    ids = [r.get("edge_id") for r in overlay.get("records", [])]
    if len(ids) != len(set(ids)):
        bad.append(("*", "duplicate_edge_id"))
    return bad


def new_rejected_record(edge_id, previous_status, evidence, notes):
    return {
        "edge_id": edge_id, "edge_status": "REJECTED_UNSUPPORTED", "active_in_historical_graph": False,
        "adjudication_disposition": "UNSUPPORTED_EDGE_REMOVE", "rejection_reason": "LOCATOR_AND_SOURCE_DO_NOT_SUPPORT_EDGE",
        "adjudication_evidence": evidence, "supersedes_previous_status": previous_status,
        "adjudicated_at": datetime.now(timezone.utc).isoformat(), "adjudication_process": "Pass G2C1 (tools/place_registry/edge_status.py)",
        "rollback_status": "AVAILABLE", "notes": notes,
    }


def rollback_soft_removal(overlay, edge_id):
    """Return a new overlay in which only `edge_id` is reactivated at its previous status."""
    out = copy.deepcopy(overlay)
    rec = get_record(out, edge_id)
    if rec is None:
        raise KeyError(edge_id)
    rec["edge_status"] = rec["supersedes_previous_status"]
    rec["active_in_historical_graph"] = True
    rec["rollback_status"] = "APPLIED"
    return out


def _effective(edge, overlay_rec):
    status = overlay_rec["edge_status"] if overlay_rec else edge["status"]
    active = overlay_rec["active_in_historical_graph"] if overlay_rec else True
    return status, active


def resolve_active(graph, reg, overlay, audit=False):
    """Registry resolution plus the soft-removal filter. Default mode returns only active edges;
    audit mode returns every physical edge with status, activity flag, and disposition."""
    base = R.resolve_graph(graph, reg)
    recs = {r["edge_id"]: r for r in overlay["records"]}
    allq = []
    for e in base["edges"]:
        rec = recs.get(e["id"])
        status, active = _effective(e, rec)
        e = dict(e)
        e["edge_status"] = status
        e["active_in_historical_graph"] = active
        e["adjudication_disposition"] = rec["adjudication_disposition"] if rec else None
        allq.append(e)
    active_edges = [e for e in allq if e["active_in_historical_graph"]]
    chosen = allq if audit else active_edges
    pid = reg.place["place_id"]
    actor_degree = {}
    for e in chosen:
        actor_degree[e["source"]] = actor_degree.get(e["source"], 0) + 1
    return {
        "physical_edges": [e["id"] for e in allq], "edges": chosen, "display_edges": active_edges if not audit else allq,
        "rejected_unsupported_count": sum(1 for e in allq if e["edge_status"] == "REJECTED_UNSUPPORTED"),
        "painan_supported_degree": sum(1 for e in active_edges if e["target"] == pid), "actor_degree": actor_degree,
        "registry": base,
    }


def painan_evidence(reg, overlay, audit=False):
    """Painan evidence records. Rejected edges are excluded unless audit=True (then flagged)."""
    recs = {r["edge_id"]: r for r in overlay["records"]}
    out = []
    for x in reg.edge_evidence:
        rec = recs.get(x["edge_id"])
        active = rec["active_in_historical_graph"] if rec else True
        if not active and not audit:
            continue
        out.append({"edge_id": x["edge_id"], "source_locator": x["source_locator"], "evidence_locator": x["evidence_locator"],
                    "place_form_locator": x["place_form_locator"], "source_locator_known_misplaced": x["source_locator_known_misplaced"],
                    "adjudication_disposition": rec["adjudication_disposition"] if rec else x["adjudication_disposition"], "active": active})
    return out
