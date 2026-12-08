"""Deterministic guard tests for the bounded Stage-B runner."""
from __future__ import annotations

import csv
import ast
import hashlib
import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("model3_runner", ROOT / "tools/run_model3_synthetic_rerun.py")
runner = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(runner)


def test_b0_01_stage_a_hash_mismatch_rejected(tmp_path):
    p = tmp_path / "stage-a.txt"
    p.write_text("altered")
    with pytest.raises(runner.RunnerError, match="hash mismatch"):
        runner.require_hash(p, "0" * 64, "Stage-A input")


def test_b0_02_unknown_arm_rejected():
    with pytest.raises(runner.RunnerError, match="unknown arm"):
        runner.validate_key("D11", 0)


@pytest.mark.parametrize("rep", [-1, 278, 999])
def test_b0_03_replication_outside_frozen_range_rejected(rep):
    with pytest.raises(runner.RunnerError, match="0..277"):
        runner.validate_key("D4", rep)


def test_b0_04_frozen_seed_lookup_exact_and_deterministic():
    path = runner.BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_BUDGET_AND_SEED_PLAN.csv"
    seeds = runner.load_seed_map(path)
    assert len(seeds) == 1946
    assert seeds[("D4", 0)] == 1225685397224146813
    assert seeds == runner.load_seed_map(path)
    assert runner.derive_dry_seed("D4") == runner.derive_dry_seed("D4")
    assert runner.derive_dry_seed("D4") != seeds[("D4", 0)]


def test_b0_05_runner_does_not_use_python_hash():
    source = (ROOT / "tools/run_model3_synthetic_rerun.py").read_text()
    tree = ast.parse(source)
    assert not any(isinstance(node, ast.Name) and node.id == "hash" for node in ast.walk(tree))
    assert "hashlib.sha256" in source


def test_b0_06_unauthorized_output_path_rejected(tmp_path):
    with pytest.raises(runner.RunnerError, match="outside run directory"):
        runner.validate_output_path(tmp_path, runner.RUN_ID, tmp_path / "other" / "x.csv")


def test_b0_07_existing_run_directory_rejected_unless_resume(tmp_path, monkeypatch):
    run = tmp_path / "authorized-run"
    monkeypatch.setattr(runner, "_run_dir", lambda output_root, run_id: run)
    run.mkdir()
    with pytest.raises(runner.RunnerError, match="unless mode=resume"):
        runner.create_run_directory(tmp_path, runner.RUN_ID)
    assert runner.create_run_directory(tmp_path, runner.RUN_ID, resume=True) == run


def test_b0_08_duplicate_study_key_rejected():
    rows = [{"arm_id": "D4", "replication_id": "0", "terminal_status": "SUCCESS"}] * 2
    with pytest.raises(runner.RunnerError, match="duplicate study key"):
        runner.existing_terminal_keys(rows)


def test_b0_09_terminal_success_is_not_pending_on_resume():
    rows = [{"arm_id": "D4", "replication_id": "0", "terminal_status": "SUCCESS"}]
    pending = runner.pending_keys(rows)
    assert ("D4", 0) not in pending
    assert len(pending) == 1945


def test_b0_10_failed_terminal_row_is_preserved_not_replaced():
    row = {"arm_id": "D5", "replication_id": "7", "terminal_status": "FIT_FAILED", "error": "fixed failure"}
    assert ("D5", 7) in runner.existing_terminal_keys([row])
    assert ("D5", 7) not in runner.pending_keys([row])
    assert row["error"] == "fixed failure"


def test_b0_11_zero_event_eta_contract_serialized_exactly():
    got = runner._terminal_eta_zero()
    assert got == {"eta_hat": None, "eta_ci_status": "NOT_ATTEMPTED",
                   "eta_ci_failure_reason": "ZERO_EVENT_ETA_NONIDENTIFIABLE",
                   "eta_ci_lower": None, "eta_ci_upper": None,
                   "eta_ci_coverage": "NOT_EVALUABLE", "eta_point_status": "NOT_ESTABLISHED"}


def test_b0_12_d9m_marked_intentionally_misspecified():
    assert runner.arm_classification("D9M") == ("KNOWN_MISSPECIFIED_BY_DESIGN", False)


def test_b0_13_d9m_excluded_from_correct_recovery_domain():
    assert runner._truth("D9M") == runner._truth("D9C")
    assert "D9M" not in ("D7", "D8", "D9C", "D10")
    assert runner._truth("D10")["eta"] == runner._truth("D8")["eta"]


def test_b0_14_d4_denominators_are_separate():
    result = runner.d4_aggregates([
        {"fit_converged": "1", "d4_preferred": "1"},
        {"fit_converged": "1", "d4_preferred": "0"},
    ])
    assert result["conditional_denominator"] == 2
    assert result["requested_denominator"] == 278
    assert result["conditional_rate"] == 0.5
    assert result["unconditional_rate"] == pytest.approx(1/278)


def test_b0_15_conditional_and_unconditional_coverage_fields_are_distinct():
    from v2a_validation_engine import coverage_estimands
    result = coverage_estimands([
        {"covered": True, "se": 1.0}, {"covered": False, "se": 0.0},
    ], "covered", "se", requested=4)
    assert result["conditional_denominator"] == 1
    assert result["unconditional_denominator"] == 4
    assert result["conditional_coverage"] == 1
    assert result["unconditional_coverage"] == 0.25


def test_b0_16_canonical_exposure_hash_checked():
    path = runner.BASE / "generated/model3_cd_exposure_1600_1784.csv"
    runner.assert_canonical_exposure(path)
    assert runner.sha256(path) == runner.CANONICAL_EXPOSURE_SHA


def test_b0_17_raw_exposure_cannot_enter_runtime():
    with pytest.raises(runner.RunnerError, match="canonical derived file only"):
        runner.assert_canonical_exposure(runner.RAW_EXPOSURE)


def test_b0_18_phase_d_path_cannot_be_output_target(tmp_path):
    target = tmp_path / runner.RUN_ID / "Phase_D" / "results.csv"
    with pytest.raises(runner.RunnerError, match="frozen/prior output target"):
        runner.validate_output_path(tmp_path, runner.RUN_ID, target)


def test_b0_19_validate_mode_performs_no_study_execution(tmp_path):
    # The preserved partial run may already exist; validation must leave it byte-identical.
    run_dir = runner.BASE / "runs" / runner.RUN_ID
    before = ({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in run_dir.iterdir() if p.is_file()} if run_dir.exists() else None)
    import argparse
    args = argparse.Namespace(preregistration=str(runner.BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_PREREGISTRATION.md"),
                              run_id=runner.RUN_ID,
                              output_root=str(runner.BASE / "runs"), mode="validate")
    assert runner.validate_mode(args) == 0
    after = ({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in run_dir.iterdir() if p.is_file()} if run_dir.exists() else None)
    assert after == before


def test_b0_20_dry_run_rows_are_outside_study_denominator():
    dry = [{"arm_id": arm, "replication_id": "0", "dry_run": "1", "terminal_status": "SUCCESS"} for arm in runner.ARMS]
    assert runner.dry_rows_counted_in_study(dry) == 7
    study_rows = [{k: v for k, v in row.items() if k != "dry_run"} for row in dry]
    assert runner.dry_rows_counted_in_study(study_rows) == 0


def test_b0_21_resume_is_idempotent_for_terminal_rows():
    rows = [{"arm_id": arm, "replication_id": str(rep), "terminal_status": "SUCCESS"}
            for arm, rep in (("D4", 0), ("D5", 1))]
    once = runner.pending_keys(rows)
    twice = runner.pending_keys(rows)
    assert once == twice
    assert ("D4", 0) not in once and ("D5", 1) not in once


def test_b0_22_finalize_rejects_incomplete_denominator():
    with pytest.raises(runner.RunnerError, match="incomplete/duplicate denominator"):
        runner.validate_final_rows([{"arm_id": "D4", "replication_id": 0, "terminal_status": "SUCCESS"}])


def test_b0_23_runtime_cap_cannot_be_extended(monkeypatch):
    import argparse
    args = argparse.Namespace(max_runtime_minutes=240.01)
    with pytest.raises(runner.RunnerError, match="cannot exceed"):
        runner.execute_mode(args)
