"""Deterministic loader for generated, approved Batch 6 letter records."""
import json
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "letter_corpus_b6.json"
ALLOWED_EDGE_TYPES = {
    "SENT", "RECEIVED", "HAS_TOPIC", "PERFORMS_SPEECH_ACT", "REQUESTS_ACTION",
    "MENTIONS_ACTOR", "MENTIONS_LOCUS", "MENTIONS_COMMODITY",
}


@lru_cache(maxsize=1)
def load_letter_corpus():
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if payload.get("schemaVersion") != "LETTER_CORPUS_RUNTIME_B6_V1":
        raise ValueError("Unexpected letter corpus runtime schema")
    if (payload.get("canonicalLetterCount"), payload.get("networkNodeCount"), payload.get("networkEdgeCount")) != (13, 230, 340):
        raise ValueError("Letter corpus runtime reconciliation failed")
    ids = [row["canonicalLetterId"] for row in payload.get("records", [])]
    if len(ids) != 13 or len(set(ids)) != 13:
        raise ValueError("Canonical letter identities are incomplete or duplicated")
    node_ids = {node["id"] for node in payload["networkNodes"]}
    edge_ids = [edge["id"] for edge in payload["networkEdges"]]
    if len(set(edge_ids)) != 340:
        raise ValueError("Duplicate network edge identity")
    for edge in payload["networkEdges"]:
        if edge["source"] not in node_ids or edge["target"] not in node_ids:
            raise ValueError("Network edge has an unresolved node reference")
        if edge["type"] not in ALLOWED_EDGE_TYPES or not edge["approvedAssignmentId"] or not edge["sourcePointer"]:
            raise ValueError("Network edge violates evidence contract")
    return payload


def letter_by_id(canonical_letter_id):
    for record in load_letter_corpus()["records"]:
        if record["canonicalLetterId"] == canonical_letter_id:
            return record
    return None
