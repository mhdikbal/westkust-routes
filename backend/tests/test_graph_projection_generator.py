"""Uji generator proyeksi graf kanonik (scripts/build_person_place_graph_projection.py)."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("gen", REPO / "scripts" / "build_person_place_graph_projection.py")
gen = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gen)
SRC_PATH = REPO / "data" / "research" / "graph" / "person_place_graph_source.json"
OUT_PATH = REPO / "data" / "research" / "graph" / "person_place_graph_projection.json"
APPROVED = ["PP-000028", "PP-000029", "PP-000035"]
DEFERRED = ["PP-000033", "PP-000034"]
PROV_FIELDS = {"date_as_written", "locator", "provenance_correction"}


@pytest.fixture(scope="module")
def src():
    return json.loads(SRC_PATH.read_text(encoding="utf-8"))


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build(src, **kw):
    return gen.build_projection(src, with_generator_block=False, **kw)


def payload(e):
    return {k: v for k, v in e.items() if k not in PROV_FIELDS}


def test_source_reconstructs_70_nodes_101_edges(src):
    g = build(src)
    assert (len(g["layer_b_nodes"]), len(g["layer_b_edges"])) == (70, 101)
    assert len({n["key"] for n in g["layer_b_nodes"]}) == 70 and len({e["edge_id"] for e in g["layer_b_edges"]}) == 101


def test_baseline_fingerprint_is_reproduced_without_corrections(src):
    assert sha(gen.dumps(build(src, apply_corrections=False))) == src["source_provenance"]["reconstructed_from_sha256"]


def test_corrected_projection_fingerprint_matches_recorded_pass_e_output(src):
    assert sha(gen.dumps(build(src))) == src["source_provenance"]["pass_e_corrected_sha256"]


def test_output_is_deterministic_across_runs(src):
    a = gen.dumps(gen.build_projection(copy.deepcopy(src), source_sha256="x"))
    b = gen.dumps(gen.build_projection(copy.deepcopy(src), source_sha256="x"))
    assert a == b


def test_three_approved_corrections_present(src):
    g = {e["edge_id"]: e for e in build(src)["layer_b_edges"]}
    for k in APPROVED:
        e = g[k]
        assert e["date_as_written"] == "1637-02-13" and e["locator"]["page"] == "41"
        pc = e["provenance_correction"]
        assert pc["before"]["date_as_written"] == "1636" and pc["verified_source_locator"]["pdf_page"] == 55
        assert "PARALLEL_WITNESS" in pc["parallel_witness"]


def test_other_98_edges_equivalent_and_payload_never_changes(src):
    base = {e["edge_id"]: e for e in build(src, apply_corrections=False)["layer_b_edges"]}
    new = {e["edge_id"]: e for e in build(src)["layer_b_edges"]}
    changed = [k for k in base if json.dumps(base[k], sort_keys=True) != json.dumps(new[k], sort_keys=True)]
    assert sorted(changed) == APPROVED
    for k in base:
        assert payload(base[k]) == payload(new[k]), k  # subjek, tipe, objek, status, ejaan, kutipan tidak berubah


def test_deferred_edges_unchanged_and_flag_stays_outside_projection(src):
    base = {e["edge_id"]: e for e in build(src, apply_corrections=False)["layer_b_edges"]}
    new = {e["edge_id"]: e for e in build(src)["layer_b_edges"]}
    for k in DEFERRED:
        assert base[k] == new[k] and new[k]["date_as_written"] == "1636" and "provenance_correction" not in new[k]
    assert {f["edge_id"] for f in src["review_flags"]} == set(DEFERRED) and all(f["status"] == "SOURCE_SUPPORT_MISMATCH" and f["payload_changed"] is False for f in src["review_flags"])
    assert "SOURCE_SUPPORT_MISMATCH" not in gen.dumps(build(src))


def test_nodes_identical_and_no_reviewed_relation(src):
    assert build(src)["layer_b_nodes"] == build(src, apply_corrections=False)["layer_b_nodes"]
    assert build(src)["layer_a_reviewed_relations"] == []
    bad = copy.deepcopy(src); bad["projection_envelope"]["layer_a_reviewed_relations"] = [{"x": 1}]
    with pytest.raises(gen.GraphSourceError):
        gen.build_projection(bad)


def test_duplicate_and_dangling_ids_fail(src):
    d = copy.deepcopy(src); d["nodes"].append(copy.deepcopy(d["nodes"][0])); d["expected_counts"]["nodes"] = 71
    with pytest.raises(gen.GraphSourceError, match="duplikat"):
        gen.validate_source(d)
    m = copy.deepcopy(src); m["edges"][0]["target"] = "TOPONYM:TIDAK-ADA"
    with pytest.raises(gen.GraphSourceError, match="menggantung"):
        gen.validate_source(m)
    c = copy.deepcopy(src); c["edges"].pop()
    with pytest.raises(gen.GraphSourceError, match="jumlah"):
        gen.validate_source(c)


def test_corrections_cannot_touch_deferred_edges_or_wrong_preconditions(src):
    f = copy.deepcopy(src); f["metadata_corrections"][0]["edge_id"] = "PP-000033"
    with pytest.raises(gen.GraphSourceError):
        gen.validate_source(f)
    p = copy.deepcopy(src); p["metadata_corrections"][0]["expected_before"]["date_as_written"] = "9999"
    with pytest.raises(gen.GraphSourceError, match="prasyarat"):
        gen.validate_source(p)
    w = copy.deepcopy(src); w["metadata_corrections"][0]["set"]["source"] = "ACT-CAND-000001"
    with pytest.raises(gen.GraphSourceError):
        gen.validate_source(w)


def test_tracked_projection_equals_generator_output():
    raw = SRC_PATH.read_bytes()
    want = gen.dumps(gen.build_projection(json.loads(raw.decode("utf-8")), source_sha256=hashlib.sha256(raw).hexdigest()))
    assert OUT_PATH.read_text(encoding="utf-8") == want
    out = json.loads(want)
    assert out["generator"]["version"] == gen.GENERATOR_VERSION and out["generator"]["corrections_applied"] == APPROVED
