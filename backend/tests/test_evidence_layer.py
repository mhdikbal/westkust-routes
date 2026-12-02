"""Validasi data bukti terlacak di data/research/evidence/ (register V4, overlay, skema 1.0.1, paket staging, predikat, registri tempat)."""
import copy
import csv
import json
from collections import Counter
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")

REPO = Path(__file__).resolve().parents[2]
E = REPO / "data" / "research" / "evidence"
LITERAL_FIELDS = {"evidence_quote", "sender_as_in_source", "recipient_as_in_source", "date_literal_check", "sender_literal_check", "recipient_literal_check"}
MAP_STATUS = {"EVIDENCE_LAYER_MAPPED", "SOURCE_EXPLORER_ONLY", "TIMELINE_LINKED", "PENDING_BOUNDARY", "NOT_ACQUIRED"}


def rcsv(name):
    with (E / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rjson(name):
    return json.loads((E / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def v4():
    return rcsv("letter_witness_register_v4.csv")


@pytest.fixture(scope="module")
def schema():
    return rjson("evidence_layer_schema_v1_0_1.json")


@pytest.fixture(scope="module")
def staging():
    return rjson("evidence_layer_staging.json")


@pytest.fixture(scope="module")
def validator(schema):
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


ID_FIELD = {"documents": "document_witness_id", "segments": "document_segment_id", "passages": "source_passage_id", "title_lexemes": "title_lexeme_id", "title_occurrences": "title_occurrence_id", "office_occurrences": "office_occurrence_id",
            "collective_bodies": "collective_body_id", "sender_assertions": "assertion_id", "recipient_assertions": "assertion_id", "relation_assertions": "relation_assertion_id", "event_witness_links": "event_witness_link_id",
            "source_witness_links": "source_witness_link_id", "reviewed_relations": "reviewed_relation_id", "legacy_edge_links": "legacy_edge_link_id"}


def integrity(p):
    """(kesalahan internal, referensi graf) — duplikat dan referensi internal menggantung."""
    err, graph, ids = [], [], {}
    def reg(i, w):
        if i in ids: err.append(f"duplikat {i}")
        ids[i] = w
    for arr, f in ID_FIELD.items():
        for o in p.get(arr, []): reg(o[f], arr)
    for m in p.get("mentions", []): reg(m.get("actor_mention_id") or m.get("place_mention_id"), "mentions")
    def need(i, w, nullable=False):
        if i is None:
            if not nullable: err.append(f"kosong {w}")
        elif i not in ids: err.append(f"menggantung {i} ({w})")
    for s in p.get("segments", []): need(s["document_witness_id"], "seg")
    for x in p.get("passages", []): need(x["document_segment_id"], "pass")
    for m in p.get("mentions", []):
        need(m["source_passage_id"], "mention")
        for k in ("linked_actor_candidate_id_or_null", "linked_place_candidate_id_or_null"):
            if m.get(k): graph.append(m[k])
    for t in p.get("title_occurrences", []) + p.get("office_occurrences", []):
        need(t["source_passage_id"], "occ"); need(t["title_lexeme_id"], "occ"); need(t["holder_mention_id_or_null"], "occ", True)
    for c in p.get("collective_bodies", []):
        need(c["document_witness_id"], "cb"); need(c["source_passage_id"], "cb")
        for a in c["member_assertion_ids"]: need(a, "cb")
    for a in p.get("sender_assertions", []) + p.get("recipient_assertions", []):
        need(a["document_witness_id"], "asr"); need(a["actor_mention_id"], "asr"); need(a["source_passage_id"], "asr"); need(a["collective_group_id_or_null"], "asr", True)
    for r in p.get("relation_assertions", []):
        for k in ("subject_ref", "object_ref"):
            v = r[k]
            if v.startswith(("ACT-CAND-", "TOPONYM:", "FORT:", "PP-")): graph.append(v)
            else: need(v, "RA")
        for q in r["source_passage_ids"]: need(q, "RA")
        need(r["document_witness_id"], "RA")
    for l in p.get("legacy_edge_links", []): need(l["document_witness_id"], "LEL"); need(l["source_passage_id"], "LEL"); graph.append(l["edge_id"])
    for rr in p.get("reviewed_relations", []):
        for a in rr["supporting_relation_assertion_ids"]: need(a, "RR")
    return err, graph


def test_v4_counts_and_uniqueness(v4):
    assert len(v4) == 160
    assert len({r["letter_id"] for r in v4}) == 160
    legacy = [r for r in v4 if r["row_origin"] != "PASS_C_NEW_VOLUME"]
    new = [r for r in v4 if r["row_origin"] == "PASS_C_NEW_VOLUME"]
    assert len(legacy) == 154 and len(new) == 6


def test_new_witnesses_have_source_and_locator_and_literal_separate_from_gloss(v4):
    for r in [x for x in v4 if x["row_origin"] == "PASS_C_NEW_VOLUME"]:
        assert r["source_path"] and r["locator"]
        assert r["sender_literal_check"] in ("LITERAL_IN_SOURCE", "NOT_STATED", "NOT_VERIFIED_LITERAL")
        assert "sender_editorial_gloss" in r and "sender_as_in_source" in r  # kolom literal dan gloss terpisah
        assert r["sender_as_in_source"] != r["sender_editorial_gloss"] or not r["sender_as_in_source"]
        assert r["researcher_decision"]


def test_corrections_overlay_is_additive_and_leaves_literal_fields_alone(v4):
    ov = rcsv("letter_witness_register_v4_corrections.csv")
    ids = {r["letter_id"] for r in v4}
    assert len(ov) == 12 and len({o["overlay_id"] for o in ov}) == 12
    assert {o["correction_type"] for o in ov} <= {"DATE_CORRECTION", "PARALLEL_WITNESS_FLAG", "PAGE_OFFSET_CORRECTION", "OCR_CLEAN_READING_CORRECTION", "BOUNDARY_NOTE"}
    for o in ov:
        assert o["target_register_row_id"] in ids or o["target_register_row_id"].startswith("DR1637 ("), o["overlay_id"]
        assert o["target_field"] not in LITERAL_FIELDS, o["overlay_id"]
        assert o["supersedes_field_value"] == o["previous_value"]
    date = [o for o in ov if o["correction_type"] == "DATE_CORRECTION"]
    assert len(date) == 1 and date[0]["target_register_row_id"] == "DR1637-L02" and date[0]["effective_value"].startswith("4 APRIL 1637")


def test_every_v4_row_has_exactly_one_effective_mapping(v4):
    mp = rcsv("letter_witness_register_v4_mapping.csv")
    assert [r["letter_id"] for r in mp] and sorted(r["letter_id"] for r in mp) == sorted(r["letter_id"] for r in v4)
    assert all(r["effective_mapping_status"] in MAP_STATUS for r in mp)
    c = Counter(r["effective_mapping_status"] for r in mp)
    assert c["EVIDENCE_LAYER_MAPPED"] == 6 and c["NOT_ACQUIRED"] == 4 and sum(c.values()) == 160


def test_staging_validates_and_is_internally_consistent(validator, staging):
    errs = sorted(validator.iter_errors(staging), key=lambda e: list(e.path))
    assert not errs, errs[:2]
    e, _ = integrity(staging)
    assert not e, e[:3]
    assert staging["schema_version"] == "1.0.1" and staging["reviewed_relations"] == []


def test_schema_accepts_empty_package_and_previous_version(validator):
    empty = {"schema_version": "1.0.0", "baseline": {"graph_nodes": 70, "graph_edges": 101, "timeline_rows": 198}, **{k: [] for k in ["documents", "segments", "passages", "mentions", "title_lexemes", "title_occurrences", "sender_assertions", "recipient_assertions", "relation_assertions", "event_witness_links", "source_witness_links", "reviewed_relations"]}}
    assert not list(validator.iter_errors(empty))


def test_negative_mutations_are_rejected(validator, staging):
    p = copy.deepcopy(staging); p["documents"].append(copy.deepcopy(p["documents"][0]))
    assert any("duplikat" in e for e in integrity(p)[0])
    p = copy.deepcopy(staging); p["passages"][0]["document_segment_id"] = "SEG:TIDAK-ADA"
    assert any("menggantung" in e for e in integrity(p)[0])
    p = copy.deepcopy(staging); p["relation_assertions"][0]["predicate"] = "RELATED_TO"
    assert list(validator.iter_errors(p))
    p = copy.deepcopy(staging); p["documents"][0]["unexpected"] = 1
    assert list(validator.iter_errors(p))
    p = copy.deepcopy(staging)
    p["reviewed_relations"].append({"object_type": "ReviewedRelation", "provenance": {"created_by_pass": "uji", "basis": "uji"}, "reviewed_relation_id": "RR:uji", "subject_graph_id": "AMENT:L02-ick", "predicate": "SENT_LETTER_TO", "object_graph_id": "TOPONYM:TP-C004",
                                    "supporting_relation_assertion_ids": ["RA:CRC-001"], "validity_start": None, "validity_end": None, "researcher_decision": "APPROVED", "review_status": "REVIEWED"})
    assert list(validator.iter_errors(p))


def test_graph_references_resolve_when_graph_is_tracked(staging):
    gp = REPO / "data" / "research" / "graph" / "person_place_graph_projection.json"
    if not gp.exists():
        pytest.skip("proyeksi graf terlacak belum ada pada checkout ini")
    g = json.loads(gp.read_text(encoding="utf-8"))
    ids = {n["key"] for n in g["layer_b_nodes"]} | {e["edge_id"] for e in g["layer_b_edges"]}
    _, refs = integrity(staging)
    assert refs and all(r in ids for r in refs)


def test_predicate_vocabulary_matches_schema_and_defines_gaps(schema):
    voc = rjson("evidence_layer_predicates.json")
    preds = {p["name"]: p for p in voc["predicates"]}
    enum = set(schema["$defs"]["RelationAssertion"]["properties"]["predicate"]["enum"])
    assert enum <= set(preds) and all(preds[n]["in_schema_1_0_1_enum"] for n in enum)
    gaps = {"RELOCATED_TRADE_TO", "ENGAGED_IN_INTERPLACE_CONFLICT_WITH", "REPORTED_GRANDCHILD_OF", "SUBMITTED_COLLECTIVE_TRADE_COMPLAINT_TO", "REQUESTED_ASSISTANCE_FROM"}
    assert gaps <= set(preds) and all(not preds[n]["in_schema_1_0_1_enum"] for n in gaps)
    assert "RELATED_TO" not in preds and voc["prohibited"] == ["RELATED_TO"]
    assert "REQUESTED_FROM" in preds and preds["REQUESTED_FROM"] is not preds["REQUESTED_ASSISTANCE_FROM"]
    assert preds["REQUESTED_FROM"]["minimum_source_evidence"] != preds["REQUESTED_ASSISTANCE_FROM"]["minimum_source_evidence"]
    for p in preds.values():
        for k in ("domain", "range", "minimum_source_evidence", "forbidden_inference", "example"):
            assert p[k], (p["name"], k)


def test_no_existing_assertion_was_migrated_to_a_new_predicate(staging, schema):
    enum = set(schema["$defs"]["RelationAssertion"]["properties"]["predicate"]["enum"])
    assert all(r["predicate"] in enum for r in staging["relation_assertions"])


def test_place_registry_precise_predicates_and_no_place_merge():
    rows = rcsv("place_relation_assertions.csv")
    voc = {p["name"] for p in rjson("evidence_layer_predicates.json")["predicates"]}
    place_ok = {"ROUTE_TO", "VOYAGE_STOP_AT", "LETTER_SENT_FROM", "LETTER_SENT_TO", "TRADE_WITH", "CLAIMED_AUTHORITY_OVER", "REPORTED_SUBORDINATION_TO", "MILITARY_ACTION_AT", "KINSHIP_LINKED_COURT_AT", "NEAR_OR_ADJACENT_TO", "CO_MENTION_ONLY"}
    assert len(rows) == 13 and len({r["assertion_id"] for r in rows}) == 13
    for r in rows:
        assert r["predicate"] != "RELATED_TO" and (r["predicate"] in place_ok or r["predicate"] in voc), r["assertion_id"]
        assert r["production_graph_status"] == "NOT_IN_PRODUCTION_GRAPH"
    blob = " ".join(" ".join(r.values()) for r in rows).lower()
    assert "digabung dengan" not in blob and "merged with" not in blob
