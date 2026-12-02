"""Validasi data/research/source_manifest.csv (korpus sumber berada di luar git)."""
import csv
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "research"))
import source_manifest as sm  # noqa: E402

COLS = ["source_id", "source_family", "year_start", "year_end", "local_relative_path", "file_name", "file_type", "sha256", "size_bytes", "page_count", "line_count",
        "processing_authority", "availability_status", "coverage_status", "parallel_witness_of", "duplicate_of", "license_or_access_note", "verification_status"]


@pytest.fixture(scope="module")
def rows():
    with (REPO / "data" / "research" / "source_manifest.csv").open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        assert r.fieldnames == COLS
        return list(r)


def test_has_rows_and_unique_keys(rows):
    assert len(rows) >= 90
    keys = [(r["source_id"], r["file_type"], r["local_relative_path"]) for r in rows]
    assert len(keys) == len(set(keys))


def test_no_absolute_or_parent_paths(rows):
    for r in rows:
        rel = r["local_relative_path"]
        assert not rel.startswith("/") and not re.match(r"^[A-Za-z]:", rel), rel
        assert ".." not in rel.split("/") and "/Users/" not in rel and "\\" not in rel, rel
        for k in ("processing_authority", "license_or_access_note", "coverage_status"):
            assert "/Users/" not in r[k], (r["source_id"], k)


def test_local_present_rows_have_hash_size(rows):
    for r in rows:
        if r["availability_status"] == "LOCAL_PRESENT":
            assert re.fullmatch(r"[0-9a-f]{64}", r["sha256"]), r["local_relative_path"]
            assert r["size_bytes"].isdigit() and int(r["size_bytes"]) > 0
        else:
            assert r["availability_status"] in ("REMOTE_ONLY", "LOCAL_SOURCE_REQUIRED")
            assert not r["sha256"] or r["availability_status"] == "LOCAL_SOURCE_REQUIRED"


def test_remote_only_rows_have_no_local_path(rows):
    remote = [r for r in rows if r["availability_status"] == "REMOTE_ONLY"]
    assert remote and all(not r["local_relative_path"] for r in remote)


def test_parallel_and_duplicate_references_resolve(rows):
    ids = {r["source_id"] for r in rows}
    for r in rows:
        if r["parallel_witness_of"]:
            assert r["parallel_witness_of"] in ids or r["parallel_witness_of"].startswith("DR-DR"), r["source_id"]
        if r["duplicate_of"]:
            assert r["duplicate_of"] in ids


def test_known_parallel_witnesses_recorded(rows):
    par = {(r["source_id"], r["parallel_witness_of"]) for r in rows if r["parallel_witness_of"]}
    assert ("DR-DR1637", "DR-DR1636") in par and ("DR-DR1643-1644", "DR-DR1641-1642") in par


def test_extensionless_duplicates_flagged_not_deleted(rows):
    dups = [r for r in rows if r["file_type"] == "pdf_duplicate_noext"]
    assert {r["file_name"] for r in dups} >= {"DR1672", "DR1674"}
    assert all(r["coverage_status"] == "DUPLICATE_SOURCE_FILE" for r in dups)


def test_dr1653_authority_is_root_markdown(rows):
    a = {r["processing_authority"] for r in rows if r["source_id"] == "DR-DR1653"}
    assert a == {"docs/DR1653.md"}


def test_present_files_match_manifest_size_and_small_hashes(rows):
    present = [r for r in rows if r["local_relative_path"] and (REPO / r["local_relative_path"]).is_file()]
    if not present:
        pytest.skip("LOCAL_SOURCE_REQUIRED: korpus lokal tidak tersedia pada checkout ini")
    for r in present:
        p = REPO / r["local_relative_path"]
        assert str(p.stat().st_size) == r["size_bytes"], r["local_relative_path"]
        if p.stat().st_size <= 3_000_000:
            assert sm.sha256(p) == r["sha256"], r["local_relative_path"]
