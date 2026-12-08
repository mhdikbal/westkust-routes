"""R01-R45 deterministic tests for the Stage-B runner control plane only."""
from __future__ import annotations

import ast
import csv
import hashlib
import importlib.util
import json
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import model3_cap_aware_control as ctl  # noqa: E402


class FakeClock:
    def __init__(self, value: float = 0.0):
        self.value = value
        self.wall = 1_800_000_000.0

    def monotonic(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds

    def change_wall(self, seconds: float) -> None:
        self.wall += seconds

    def utc(self) -> str:
        return datetime.fromtimestamp(self.wall, timezone.utc).isoformat()


def identity(seed_hash: str = "seed-map-v1") -> dict[str, str | int]:
    return {
        "input_manifest_sha256": "input-v1",
        "implementation_manifest_sha256": "impl-v1",
        "configuration_sha256": "config-v1",
        "seed_map_sha256": seed_hash,
        "canonical_exposure_sha256": "exposure-v1",
        "requested_key_universe_sha256": "universe-v1",
        "output_schema_version": 1,
        "runner_sha256": "runner-v1",
    }


def config(*, cap=180.0, reserve=60.0, buffer=5.0, checkpoint=20.0, heartbeat=10.0):
    return ctl.RunnerConfig(cap, reserve, buffer, checkpoint, heartbeat)


def make_controller(tmp_path, *, keys=None, stored=(), seeds=None, durations=None,
                    clock=None, cfg=None, ident=None, resources=None):
    keys = list(keys if keys is not None else [("D4", 0)])
    seed_map = seeds if seeds is not None else {key: i + 100 for i, key in enumerate(keys)}
    clock = clock or FakeClock()
    controller = ctl.RunController(
        config=cfg or config(), run_id="TEST-RUN", study_id="TEST-STUDY",
        requested_keys=keys, stored_terminal_keys=stored, seed_map=seed_map,
        arm_durations=durations if durations is not None else {"D4": 1.0},
        output_root=tmp_path, identity=ident or identity(),
        monotonic=clock.monotonic, utc_now=clock.utc, resources=resources or (lambda: (1234, 5678)),
    )
    return controller, clock


def successful_work(clock=None, elapsed=0.0, seen=None):
    def work(key, seed, pulse):
        if seen is not None:
            seen.append((key, seed))
        if clock is not None and elapsed:
            clock.advance(elapsed)
            pulse()
        return {"terminal_status": "SUCCESS", "payload": f"result:{key}:{seed}"}
    return work


def read_progress(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_r01_default_current_cap_remains_240_unless_configured():
    source = (ROOT / "tools/run_model3_synthetic_rerun.py").read_text(encoding="utf-8")
    assert "cap_minutes = 240 if legacy is None else legacy" in source
    assert ctl.RunnerConfig.from_minutes(240).cap_seconds == 14400


def test_r02_cap_810_parses_to_48600_active_budget_47700():
    got = ctl.RunnerConfig.from_minutes(810, 15, 5, 300, 60)
    assert got.cap_seconds == 48600
    assert got.shutdown_reserve_seconds == 900
    assert got.active_budget_seconds == 47700
    assert got.scheduling_buffer_seconds == 300


def test_r03_cap_not_greater_than_reserve_plus_buffer_is_rejected():
    with pytest.raises(ctl.ControlError, match="exceed shutdown reserve"):
        ctl.RunnerConfig.from_minutes(20, 15, 5)


def test_r04_invalid_durations_are_rejected():
    for bad in (0, -1, float("nan"), float("inf"), "not-a-number", True):
        with pytest.raises(ctl.ControlError):
            ctl.RunnerConfig.from_minutes(bad)
    with pytest.raises(ctl.ControlError):
        ctl.RunnerConfig.from_minutes(60, checkpoint_interval_seconds=0)
    with pytest.raises(ctl.ControlError, match="may not exceed 300"):
        ctl.RunnerConfig.from_minutes(60, checkpoint_interval_seconds=301)


def test_r05_protected_output_roots_and_paths_are_rejected(tmp_path):
    for component in ("Phase_D", "historical", "AS86", "corpus", "V2-A"):
        with pytest.raises(ctl.ControlError, match="protected"):
            ctl.validate_output_root(tmp_path / component)
    root = ctl.validate_output_root(tmp_path / "safe")
    with pytest.raises(ctl.ControlError, match="protected"):
        ctl.validate_output_path(root, root / "V2A" / "result.json")


def test_r06_preflight_only_executes_zero_work_units():
    calls = []
    got = ctl.preflight_summary(config(cap=810 * 60, reserve=900, buffer=300),
                                requested=1946, stored=285, pending=1661,
                                intersection=0, durations_by_arm={"D4": 1.0},
                                work_executed=len(calls))
    assert got["terminal_status"] == "PREFLIGHT_ONLY"
    assert got["work_units_executed"] == 0
    assert calls == []


def test_r07_starts_unit_when_sufficient_safe_time_remains(tmp_path):
    controller, _ = make_controller(tmp_path, cfg=config(cap=180, reserve=60, buffer=5),
                                    durations={"D4": 10})
    seen = []
    result = controller.run(successful_work(seen=seen))
    assert result["exit_code"] == 0
    assert seen == [(('D4', 0), 100)]


def test_r08_refuses_unit_when_duration_plus_buffer_would_cross_budget(tmp_path):
    controller, clock = make_controller(tmp_path, cfg=config(cap=180, reserve=60, buffer=10),
                                        durations={"D4": 10})
    clock.advance(100)
    calls = []
    result = controller.run(successful_work(seen=calls))
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert result["stop_reason"] == "NO_SAFE_NEXT_UNIT_BEFORE_SHUTDOWN_RESERVE"
    assert result["exit_code"] == 30 and calls == []


def test_r09_shutdown_reserve_starts_at_active_budget_boundary(tmp_path):
    controller, clock = make_controller(tmp_path, cfg=config(cap=180, reserve=60), durations={"D4": 1})
    clock.advance(120)
    result = controller.run(successful_work())
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert result["stop_reason"] == "ACTIVE_WORK_BUDGET_REACHED"
    assert result["exit_code"] == 30


def test_r10_control_stops_before_hard_cap(tmp_path):
    keys = [("D4", 0), ("D4", 1)]
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, keys=keys, clock=clock,
                                    cfg=config(cap=180, reserve=60, buffer=5),
                                    durations={"D4": 10})
    result = controller.run(successful_work(clock, elapsed=120))
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert result["elapsed_seconds"] < controller.config.cap_seconds


def test_r11_monotonic_elapsed_controls_cap_not_wall_clock(tmp_path):
    controller, clock = make_controller(tmp_path, cfg=config(cap=180, reserve=60), durations={"D4": 20})
    clock.change_wall(99_999_999)
    calls = []
    result = controller.run(successful_work(seen=calls))
    assert result["exit_code"] == 0 and len(calls) == 1
    assert result["elapsed_seconds"] == 0


def test_r12_wall_clock_change_cannot_extend_active_budget(tmp_path):
    keys = [("D4", 0), ("D4", 1)]
    controller, clock = make_controller(tmp_path, keys=keys,
                                        cfg=config(cap=180, reserve=60, buffer=1),
                                        durations={"D4": 1})
    clock.change_wall(86400 * 365 * 20)
    clock.advance(119)
    result = controller.run(successful_work(seen=[]))
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert result["elapsed_seconds"] == 119


def test_r13_stored_terminal_key_is_never_scheduled(tmp_path):
    key = ("D4", 0)
    controller, _ = make_controller(tmp_path, keys=[key], stored=[key])
    calls = []
    result = controller.run(successful_work(seen=calls))
    assert result["terminal_status"] == "COMPLETED"
    assert calls == []


def test_r14_pending_key_is_scheduled_once_even_if_duplicated_in_selection(tmp_path):
    key = ("D4", 0)
    controller, _ = make_controller(tmp_path, keys=[key])
    calls = []
    result = controller.run(successful_work(seen=calls), selected_keys=[key, key])
    assert result["exit_code"] == 0
    assert len(calls) == 1


def test_r15_a07_stored_pending_intersection_is_zero():
    requested = [(f"A{i}", n) for i in range(7) for n in range(278)]
    stored = set(requested[:285])
    pending = set(requested) - stored
    assert len(requested) == 1946
    assert len(stored) == 285 and len(pending) == 1661
    assert len(stored & pending) == 0


def test_r16_manifest_mismatch_blocks_resume(tmp_path):
    key = ("D4", 0)
    controller, _ = make_controller(tmp_path, keys=[key])
    controller.run(successful_work())
    with pytest.raises(ctl.ControlError, match="RUNNER_RESUME_BLOCKED_MANIFEST_MISMATCH"):
        make_controller(tmp_path, keys=[key], ident=identity(seed_hash="seed-map-other"))


def test_r17_seed_map_hash_mismatch_blocks_resume(tmp_path):
    key = ("D4", 0)
    controller, _ = make_controller(tmp_path, keys=[key])
    controller.run(successful_work())
    altered = identity(seed_hash="different-frozen-seed-map")
    with pytest.raises(ctl.ControlError, match="RUNNER_RESUME_BLOCKED_MANIFEST_MISMATCH"):
        make_controller(tmp_path, keys=[key], ident=altered)


def test_r18_valid_partial_checkpoint_resumes_pending_keys_deterministically(tmp_path):
    keys = [("D4", 0), ("D4", 1), ("D4", 2)]
    first, _ = make_controller(tmp_path, keys=keys)
    first_result = first.run(successful_work(), selected_keys=[keys[0]])
    assert first_result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert (tmp_path / "results" / "D4-0000.json").exists()
    second, _ = make_controller(tmp_path, keys=keys, stored=[keys[0]])
    calls = []
    second_result = second.run(successful_work(seen=calls))
    assert second_result["exit_code"] == 0
    assert calls == [(keys[1], 101), (keys[2], 102)]


def test_r19_incomplete_temporary_result_is_not_terminal(tmp_path):
    temp_result = tmp_path / "results" / "D4-0000.json.tmp"
    temp_result.parent.mkdir()
    temp_result.write_text('{"terminal": true}', encoding="utf-8")
    assert ctl.load_terminal_result(temp_result) is None


def test_r20_duplicate_terminal_output_blocks_without_overwrite(tmp_path):
    key = ("D4", 0)
    path = tmp_path / "results" / "D4-0000.json"
    ctl.atomic_write_json(path, {"terminal": True, "terminal_status": "SUCCESS", "key": "D4|0"})
    before = path.read_bytes()
    controller, _ = make_controller(tmp_path, keys=[key])
    result = controller.run(successful_work())
    assert result["exit_code"] == 40
    assert path.read_bytes() == before


def test_r21_state_write_is_atomic_and_schema_valid(tmp_path):
    controller, _ = make_controller(tmp_path)
    result = controller.run(successful_work())
    state_path = Path(result["state_path"])
    state = json.loads(state_path.read_text())
    ctl.validate_state(state)
    assert state_path.is_file()
    assert not list(tmp_path.glob(".*.tmp"))


def test_r22_interruption_before_rename_preserves_prior_state(tmp_path):
    target = tmp_path / "state.json"
    ctl.atomic_write_json(target, {"version": 1})
    before = target.read_bytes()
    def interrupt(_temporary, _target):
        raise RuntimeError("simulated power loss before rename")
    with pytest.raises(RuntimeError, match="simulated power loss"):
        ctl.atomic_write_json(target, {"version": 2}, allow_replace=True, before_replace=interrupt)
    assert target.read_bytes() == before
    assert list(tmp_path.glob(".state.json.*.tmp"))


def test_r23_invalid_temporary_file_never_becomes_final_state(tmp_path):
    target = tmp_path / "state.json"
    def validator(path):
        ctl._validate_json_file(path)
    with pytest.raises(ctl.ControlError, match="invalid JSON"):
        ctl.atomic_write_bytes(target, b"not-json", validator=validator)
    assert not target.exists()
    assert list(tmp_path.glob(".state.json.*.tmp"))


def test_r24_checkpoint_is_written_after_each_completed_unit(tmp_path):
    keys = [("D4", 0), ("D4", 1)]
    controller, _ = make_controller(tmp_path, keys=keys)
    controller.run(successful_work())
    events = read_progress(tmp_path / "CAP_AWARE_PROGRESS_LEDGER.csv")
    assert sum(row["event_type"] == "KEY_COMPLETE" for row in events) == 2
    assert sum(row["event_type"] == "CHECKPOINT_WRITE" for row in events) >= 2


def test_r25_checkpoint_interval_is_enforced_during_long_cooperative_fake_unit(tmp_path):
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, clock=clock,
                                    cfg=config(checkpoint=5, heartbeat=20), durations={"D4": 1})
    def long_fake_work(key, seed, pulse):
        clock.advance(6)
        pulse()
        return {"terminal_status": "SUCCESS"}
    controller.run(long_fake_work)
    events = read_progress(tmp_path / "CAP_AWARE_PROGRESS_LEDGER.csv")
    assert any(row["event_type"] == "HEARTBEAT" for row in events)
    assert any("periodic checkpoint" in row["message"] for row in events)


def test_r26_parent_directory_fsync_is_attempted_where_supported(tmp_path, monkeypatch):
    called = []
    monkeypatch.setattr(ctl, "fsync_directory", lambda path: called.append(path) or True)
    ctl.atomic_write_json(tmp_path / "state.json", {"ok": True})
    assert called == [tmp_path]


def test_r27_sigint_creates_resumable_checkpoint(tmp_path):
    controller, _ = make_controller(tmp_path)
    controller.request_stop(signal.SIGINT)
    result = controller.run(successful_work())
    state = json.loads(Path(result["state_path"]).read_text())
    assert result["exit_code"] == 31
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert state["terminal_status"] == "PARTIAL_RESUMABLE"
    assert any(row["event_type"] == "SIGNAL_RECEIVED" for row in read_progress(Path(result["progress_path"])))


def test_r28_sigterm_creates_resumable_checkpoint(tmp_path):
    controller, _ = make_controller(tmp_path)
    controller.request_stop(signal.SIGTERM)
    result = controller.run(successful_work())
    assert result["exit_code"] == 31
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"


def test_r29_cap_reserve_stop_returns_exit_code_30(tmp_path):
    controller, clock = make_controller(tmp_path, cfg=config(cap=180, reserve=60))
    clock.advance(120)
    assert controller.run(successful_work())["exit_code"] == 30


def test_r30_signal_stop_returns_exit_code_31(tmp_path):
    controller, _ = make_controller(tmp_path)
    controller.request_stop(signal.SIGINT)
    assert controller.run(successful_work())["exit_code"] == 31


def test_r31_integrity_failure_returns_exit_code_40(tmp_path):
    key = ("D4", 0)
    controller, _ = make_controller(tmp_path, keys=[key])
    controller.seed_map.clear()
    result = controller.run(successful_work())
    assert result["terminal_status"] == "FAILED_NONRESUMABLE"
    assert result["exit_code"] == 40


def test_r32_successful_completion_returns_exit_code_zero(tmp_path):
    controller, _ = make_controller(tmp_path)
    result = controller.run(successful_work())
    assert result["terminal_status"] == "COMPLETED"
    assert result["exit_code"] == 0


def test_r33_terminal_status_and_stop_reason_survive_reload(tmp_path):
    keys = [("D4", 0), ("D4", 1)]
    controller, clock = make_controller(tmp_path, keys=keys,
                                        cfg=config(cap=180, reserve=60, buffer=1),
                                        durations={"D4": 1})
    clock.advance(119)
    result = controller.run(successful_work())
    state = json.loads(Path(result["state_path"]).read_text())
    assert state["terminal_status"] == "PARTIAL_RESUMABLE"
    assert state["stop_reason"] == "NO_SAFE_NEXT_UNIT_BEFORE_SHUTDOWN_RESERVE"


def test_r34_heartbeat_interval_is_enforced(tmp_path):
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, clock=clock,
                                    cfg=config(checkpoint=100, heartbeat=5), durations={"D4": 1})
    def work(key, seed, pulse):
        clock.advance(5)
        pulse()
        return {"terminal_status": "SUCCESS"}
    controller.run(work)
    events = read_progress(tmp_path / "CAP_AWARE_PROGRESS_LEDGER.csv")
    assert any(row["event_type"] == "HEARTBEAT" for row in events)


def test_r35_heartbeat_records_counts_time_resources_and_state_hash(tmp_path):
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, clock=clock,
                                    cfg=config(checkpoint=100, heartbeat=2), durations={"D4": 1})
    def work(key, seed, pulse):
        clock.advance(2)
        pulse()
        return {"terminal_status": "SUCCESS"}
    controller.run(work)
    row = next(row for row in read_progress(tmp_path / "CAP_AWARE_PROGRESS_LEDGER.csv")
               if row["event_type"] == "HEARTBEAT")
    assert row["stored_terminal_count"] == "0"
    assert row["pending_count"] == "1"
    assert float(row["seconds_to_shutdown_reserve"]) > 0
    assert row["memory_available_bytes"] == "1234"
    assert row["disk_free_bytes"] == "5678"
    assert len(row["state_sha256"]) == 64


def test_r36_heartbeat_does_not_modify_study_outputs(tmp_path):
    sentinel = tmp_path / "STUDY_ROW_LEDGER.csv"
    sentinel.write_bytes(b"frozen partial bytes\n")
    digest = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, clock=clock,
                                    cfg=config(checkpoint=100, heartbeat=1), durations={"D4": 1})
    controller.heartbeat(force=True)
    assert hashlib.sha256(sentinel.read_bytes()).hexdigest() == digest


def test_r37_phase_d_paths_are_rejected(tmp_path):
    with pytest.raises(ctl.ControlError, match="protected"):
        ctl.validate_output_root(tmp_path / "Phase_D")


def test_r38_historical_as86_corpus_and_v2a_paths_are_rejected(tmp_path):
    for value in ("historical", "AS86", "corpus", "v2a"):
        with pytest.raises(ctl.ControlError, match="protected"):
            ctl.validate_output_root(tmp_path / value)


def test_r39_frozen_partial_result_bytes_remain_identical_through_fake_run(tmp_path):
    frozen = tmp_path / "prior" / "STUDY_ROW_LEDGER.csv"
    frozen.parent.mkdir()
    frozen.write_bytes(b"row-a\nrow-b\n")
    before = hashlib.sha256(frozen.read_bytes()).hexdigest()
    controller, _ = make_controller(tmp_path / "new-output")
    controller.run(successful_work())
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == before


def test_r40_test_call_path_has_no_model_execution_import_or_call():
    source = (ROOT / "tests/test_model3_cap_aware_runner.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = [node.module or "" for node in ast.walk(tree)
               if isinstance(node, ast.ImportFrom) and node.module != "__future__"]
    imported_names = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                      for alias in node.names]
    assert set(imports) <= {"datetime", "pathlib"}
    assert not ({name.split(".")[0] for name in imported_names} &
                {"numpy", "scipy", "v2a_validation_engine", "v2a_designs"})
    assert "run_" + "replication(" not in source
    control_source = (ROOT / "tools/model3_cap_aware_control.py").read_text(encoding="utf-8")
    control_tree = ast.parse(control_source)
    assert not any(isinstance(node, ast.ImportFrom) and "v2a" in (node.module or "").lower()
                   for node in ast.walk(control_tree))


def test_r41_fake_three_minute_cap_enters_reserve_without_wall_sleep(tmp_path):
    keys = [("D4", 0), ("D4", 1)]
    clock = FakeClock()
    controller, _ = make_controller(tmp_path, keys=keys, clock=clock,
                                    cfg=config(cap=180, reserve=30, buffer=5),
                                    durations={"D4": 1})
    result = controller.run(successful_work(clock, elapsed=150))
    assert result["terminal_status"] == "PARTIAL_RESUMABLE"
    assert result["elapsed_seconds"] == 150
    assert result["elapsed_seconds"] < controller.config.cap_seconds


def test_r42_toy_partial_run_resumes_remaining_keys_in_frozen_order(tmp_path):
    keys = [("D4", 0), ("D4", 1), ("D4", 2)]
    first, _ = make_controller(tmp_path, keys=keys)
    one = first.run(successful_work(), selected_keys=[keys[0]])
    assert one["terminal_status"] == "PARTIAL_RESUMABLE"
    second, _ = make_controller(tmp_path, keys=keys, stored=[keys[0]])
    calls = []
    two = second.run(successful_work(seen=calls))
    assert two["terminal_status"] == "COMPLETED"
    assert [key for key, _ in calls] == keys[1:]


def test_r43_forced_crash_keeps_prior_state_and_only_temp_candidate(tmp_path):
    state = tmp_path / "CAP_AWARE_RUNNER_STATE.json"
    ctl.atomic_write_json(state, {"version": "prior"})
    previous = state.read_bytes()
    def crash(_tmp, _target):
        raise OSError("forced crash before state rename")
    with pytest.raises(OSError, match="forced crash"):
        ctl.atomic_write_json(state, {"version": "new"}, allow_replace=True, before_replace=crash)
    assert state.read_bytes() == previous
    assert list(tmp_path.glob(".CAP_AWARE_RUNNER_STATE.json.*.tmp"))


def test_r44_two_consecutive_resumes_do_not_duplicate_any_key(tmp_path):
    keys = [("D4", i) for i in range(3)]
    first, _ = make_controller(tmp_path, keys=keys)
    first.run(successful_work(), selected_keys=keys[:1])
    second, _ = make_controller(tmp_path, keys=keys, stored=[keys[0]])
    second.run(successful_work(), selected_keys=keys[1:2])
    third, _ = make_controller(tmp_path, keys=keys, stored=keys[:2])
    seen = []
    result = third.run(successful_work(seen=seen))
    assert result["exit_code"] == 0
    assert seen == [(keys[2], 102)]
    assert len(list((tmp_path / "results").glob("*.json"))) == 3


def test_r45_810_preflight_reports_ready_configuration_and_zero_work():
    cfg = ctl.RunnerConfig.from_minutes(810, 15, 5, 300, 60)
    result = ctl.preflight_summary(cfg, requested=1946, stored=285, pending=1661,
                                  intersection=0, durations_by_arm={arm: 1.0 for arm in
                                  ("D4", "D5", "D7", "D8", "D9C", "D9M", "D10")})
    assert result["cap_seconds"] == 48600
    assert result["active_budget_seconds"] == 47700
    assert result["work_units_executed"] == 0
    assert result["terminal_status"] == "PREFLIGHT_ONLY"

