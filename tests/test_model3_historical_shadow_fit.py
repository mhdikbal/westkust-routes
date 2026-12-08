"""H01-H25: fake-only tests for the fail-closed historical executor."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
import ast
import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from tools import run_model3_historical_shadow_fit as runner  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_csv(path: Path, fields: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _refresh_config(case: dict[str, Path | dict], *, refresh_inputs: bool = True) -> dict:
    config_path = case["config"]
    config = json.loads(config_path.read_text())
    if refresh_inputs:
        for record in config["frozen_inputs"].values():
            record["sha256"] = _sha(Path(record["path"]))
        engine_record = config["frozen_inputs"]["validated_engine"]
        config["engine_sha256"] = engine_record["sha256"]
    config.pop("configuration_sha256", None)
    config["configuration_sha256"] = runner._canonical_config_hash(config)
    config_path.write_text(json.dumps(config, sort_keys=True, indent=2) + "\n")
    case["config_data"] = config
    return config


def _case(tmp_path: Path) -> dict:
    root = tmp_path / "inputs"
    root.mkdir()
    source = root / "source.csv"
    with source.open("w", newline="", encoding="utf-8") as handle:
        handle.write("# fixture preamble\n")
        writer = csv.writer(handle)
        writer.writerow(["event_id"])
        for index in range(141):
            writer.writerow([f"EVT-{index:03d}"])
    source_lines = source.read_bytes().splitlines(keepends=True)
    row_hashes = [hashlib.sha256(source_lines[index + 2]).hexdigest() for index in range(141)]
    ledger = root / "inclusion.csv"
    ledger_rows = []
    for index in range(141):
        ledger_rows.append({
            "event_id": f"EVT-{index:03d}",
            "subset_included": "YES" if index < 59 else "NO",
            "exclusion_primary_reason": "" if index < 59 else "TEST_EXCLUDED",
            "source_row_number": index + 3,
            "adjudication_row_sha256": "a" * 64,
            "source_row_sha256": row_hashes[index],
            "dedup_case": "",
            "exact_tie_group": "",
        })
    ledger_fields = list(ledger_rows[0])
    _write_csv(ledger, ledger_fields, ledger_rows)
    subset = root / "subset.csv"
    subset_rows = []
    for index in range(59):
        day = index
        date = (datetime.date(1600, 1, 1) + datetime.timedelta(days=day)).isoformat()
        subset_rows.append({
            "event_id": f"EVT-{index:03d}",
            "exact_date_iso": date,
            "numeric_time_years": format(day / 365.2425, ".17g"),
            "calendar_year": 1600,
            "source_row_sha256": row_hashes[index],
        })
    subset_fields = list(subset_rows[0])
    _write_csv(subset, subset_fields, subset_rows)
    exposure = root / "exposure.csv"
    _write_csv(exposure, ["year", "cd_documents_all_accepted"],
               [{"year": year, "cd_documents_all_accepted": 1} for year in range(1600, 1785)])
    engine = root / "fake_engine.py"
    engine.write_text("def cd_density_at(t):\n    return 1.0\n", encoding="utf-8")
    sentinel = root / "extra.txt"
    sentinel.write_text("frozen", encoding="utf-8")
    config = root / "config.json"
    records = {
        "historical_source": source,
        "inclusion_ledger": ledger,
        "event_subset": subset,
        "canonical_exposure": exposure,
        "validated_engine": engine,
        "support_sentinel": sentinel,
    }
    payload = {
        "schema_version": "TEST_CONFIG_V1",
        "expected_subset_rows": 59,
        "observation_end": 184.0,
        "eta_ci_confidence_level": 0.95,
        "starting_values": {"primary_x0": [0.3, 0.3, 0.6]},
        "frozen_inputs": {key: {"path": str(path), "sha256": _sha(path)} for key, path in records.items()},
        "subset_input_key": "event_subset",
        "exposure_input_key": "canonical_exposure",
        "inclusion_ledger_input_key": "inclusion_ledger",
        "historical_source_input_key": "historical_source",
        "engine_input_key": "validated_engine",
        "protected_paths": [],
        "engine_sha256": _sha(engine),
        "boundary_alpha_tolerance": 1e-8,
        "boundary_eta_tolerance": 1e-8,
    }
    payload["configuration_sha256"] = runner._canonical_config_hash(payload)
    config.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    return {"config": config, "subset": subset, "exposure": exposure, "source": source,
            "ledger": ledger, "engine": engine, "sentinel": sentinel, "root": root,
            "config_data": payload, "subset_rows": subset_rows}


def _run(case: dict, output: Path, **kwargs):
    return runner.run_executor(case["config"], case["subset"], case["exposure"], output, **kwargs)


def _authorized_case(case: dict, tmp_path: Path, token: str = "researcher-approved-token") -> str:
    manifest = tmp_path / "authorization.csv"
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    _write_csv(manifest, ["gate_id", "value", "authorization_token_sha256"],
               [{"gate_id": "G_authorization", "value": "1", "authorization_token_sha256": token_hash}])
    config = case["config_data"]
    config["authorization_token_sha256"] = token_hash
    config["authorization_manifest"] = {"path": str(manifest), "sha256": _sha(manifest)}
    case["config_data"] = config
    config.pop("configuration_sha256", None)
    config["configuration_sha256"] = runner._canonical_config_hash(config)
    case["config"].write_text(json.dumps(config, sort_keys=True, indent=2) + "\n")
    return token


def _fake_fit(params=(0.3, 0.1, 0.6), success=True):
    calls = []
    def fit(times, horizon, *, mu_of_t, x0):
        calls.append((list(times), horizon, x0))
        return SimpleNamespace(success=success, x=list(params), fun=3.0, message="fake optimizer")
    return fit, calls


def _usable_ci(*args, **kwargs):
    return {"status": "USABLE_TWO_SIDED", "lower": 0.01, "upper": 0.9, "coverage": "NOT_EVALUABLE"}


def _residuals(*args, **kwargs):
    return [0.2, 0.4, 0.6]


def test_H01_preflight_only_executes_zero_fits(tmp_path):
    case = _case(tmp_path)
    result = _run(case, tmp_path / "out", preflight_only=True)
    assert result["status"] == "PREFLIGHT_ONLY_ZERO_HISTORICAL_FITS"
    assert result["historical_fit_calls"] == 0


def test_H02_exact_subset_count_59_is_accepted(tmp_path):
    case = _case(tmp_path)
    assert _run(case, tmp_path / "out", preflight_only=True)["event_count"] == 59


def test_H03_subset_count_other_than_59_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = case["subset_rows"][:-1]
    _write_csv(case["subset"], list(rows[0]), rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="exactly 59"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H04_duplicate_event_id_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = case["subset_rows"]
    rows[-1]["event_id"] = rows[0]["event_id"]
    _write_csv(case["subset"], list(rows[0]), rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="unique"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H05_exact_timestamp_tie_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = case["subset_rows"]
    rows[1]["exact_date_iso"] = rows[0]["exact_date_iso"]
    rows[1]["numeric_time_years"] = rows[0]["numeric_time_years"]
    _write_csv(case["subset"], list(rows[0]), rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="strictly increasing"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H06_decreasing_numeric_time_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = case["subset_rows"]
    rows[0], rows[1] = rows[1], rows[0]
    _write_csv(case["subset"], list(rows[0]), rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="strictly increasing"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H07_out_of_window_time_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = case["subset_rows"]
    rows[-1]["exact_date_iso"] = "1785-01-01"
    rows[-1]["numeric_time_years"] = format((datetime.date(1785, 1, 1) - datetime.date(1600, 1, 1)).days / 365.2425, ".17g")
    rows[-1]["calendar_year"] = "1785"
    _write_csv(case["subset"], list(rows[0]), rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="window/exposure"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H08_missing_exposure_year_is_rejected(tmp_path):
    case = _case(tmp_path)
    rows = [{"year": y, "cd_documents_all_accepted": 1} for y in range(1600, 1785) if y != 1601]
    _write_csv(case["exposure"], ["year", "cd_documents_all_accepted"], rows)
    _refresh_config(case)
    with pytest.raises(runner.ExecutorError, match="ordered years 1600..1784"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H09_source_hash_mismatch_is_rejected(tmp_path):
    case = _case(tmp_path)
    case["source"].write_text(case["source"].read_text() + "\n", encoding="utf-8")
    with pytest.raises(runner.ExecutorError, match="hash mismatch"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H10_configuration_hash_mismatch_is_rejected(tmp_path):
    case = _case(tmp_path)
    payload = json.loads(case["config"].read_text())
    payload["observation_end"] = 183.0
    case["config"].write_text(json.dumps(payload))
    with pytest.raises(runner.ExecutorError, match="configuration self-hash"):
        _run(case, tmp_path / "out", preflight_only=True)


def test_H11_nonempty_output_directory_is_rejected(tmp_path):
    case = _case(tmp_path)
    output = tmp_path / "out"
    output.mkdir()
    (output / "prior.json").write_text("frozen")
    with pytest.raises(runner.ExecutorError, match="new and empty"):
        _run(case, output, preflight_only=True)


def test_H12_protected_input_output_overlap_is_rejected(tmp_path):
    case = _case(tmp_path)
    payload = case["config_data"]
    protected = tmp_path / "protected-output-root"
    protected.mkdir()
    payload["protected_paths"] = [str(protected)]
    case["config_data"] = payload
    payload.pop("configuration_sha256", None)
    payload["configuration_sha256"] = runner._canonical_config_hash(payload)
    case["config"].write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    with pytest.raises(runner.ExecutorError, match="protected path"):
        _run(case, protected / "out", preflight_only=True)


def test_H13_missing_authorization_is_rejected(tmp_path, monkeypatch):
    case = _case(tmp_path)
    monkeypatch.delenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", raising=False)
    fit, calls = _fake_fit()
    with pytest.raises(runner.ExecutorError, match="environment variable"):
        _run(case, tmp_path / "out", fit_function=fit, eta_ci_function=_usable_ci, residual_function=_residuals)
    assert calls == []


def test_H14_wrong_authorization_token_is_rejected(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, calls = _fake_fit()
    with pytest.raises(runner.ExecutorError, match="does not match"):
        _run(case, tmp_path / "out", authorization_token=token + "-wrong", fit_function=fit,
             eta_ci_function=_usable_ci, residual_function=_residuals)
    assert calls == []


def test_H15_exactly_one_fit_call_when_authorized_in_fake_test(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, calls = _fake_fit()
    result = _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
                  eta_ci_function=_usable_ci, residual_function=_residuals)
    assert len(calls) == result["historical_fit_calls"] == 1
    assert result["status"] == "FIT_SUCCESS"


def test_H16_primary_fit_exception_is_terminal_without_retry(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    calls = []
    def fail_once(*args, **kwargs):
        calls.append(1)
        raise RuntimeError("controlled fake failure")
    with pytest.raises(runner.ExecutorError, match="no retry"):
        _run(case, tmp_path / "out", authorization_token=token, fit_function=fail_once,
             eta_ci_function=_usable_ci, residual_function=_residuals)
    saved = json.loads((tmp_path / "out" / "result.json").read_text())
    assert calls == [1] and saved["historical_fit_calls"] == 1 and saved["status"] == "FIT_FAILED"


def test_H17_atomic_result_write_succeeds(tmp_path):
    target = tmp_path / "atomic.json"
    runner.atomic_write_json(target, {"status": "OK", "n": 3})
    assert json.loads(target.read_text()) == {"status": "OK", "n": 3}


def test_H18_interrupted_atomic_write_preserves_prior_valid_state(tmp_path):
    target = tmp_path / "atomic.json"
    runner.atomic_write_json(target, {"status": "PRIOR_VALID"})
    before = target.read_bytes()
    with mock.patch.object(runner.os, "replace", side_effect=OSError("simulated interruption")):
        with pytest.raises(OSError, match="simulated interruption"):
            runner.atomic_write_json(target, {"status": "NEW"})
    assert target.read_bytes() == before


def test_H19_input_hash_is_rechecked_after_fake_execution(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit()
    def tampering_fake(*args, **kwargs):
        result = fit(*args, **kwargs)
        case["sentinel"].write_text("changed by fake", encoding="utf-8")
        return result
    with pytest.raises(runner.ExecutorError, match="changed during"):
        _run(case, tmp_path / "out", authorization_token=token, fit_function=tampering_fake,
             eta_ci_function=_usable_ci, residual_function=_residuals)


def test_H20_D4_boundary_warning_is_serialized(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit(params=(0.3, 0.0, 0.6))
    result = _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
                  eta_ci_function=_usable_ci, residual_function=_residuals)
    assert runner.WARNING_D4 in result["warnings"]
    assert runner.WARNING_D4 in json.loads((tmp_path / "out" / "result.json").read_text())["warnings"]


def test_H21_D9C_profile_warning_is_serialized(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit()
    failed_ci = lambda *args, **kwargs: {"status": "UNUSABLE_PROFILE_FAILURE", "failure_reason": "fake"}
    result = _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
                  eta_ci_function=failed_ci, residual_function=_residuals)
    assert runner.WARNING_D9C in result["warnings"]


def test_H22_unusable_ci_prohibits_inferential_status(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit()
    failed_ci = lambda *args, **kwargs: {"status": "UNUSABLE_PROFILE_FAILURE"}
    result = _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
                  eta_ci_function=failed_ci, residual_function=_residuals)
    assert result["status"] == "CI_UNUSABLE"
    assert result["inferential_status"] == "NOT_PERMITTED"


def test_H23_result_and_diagnostics_survive_serialization_reload(tmp_path, monkeypatch):
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit()
    result = _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
                  eta_ci_function=_usable_ci, residual_function=_residuals)
    loaded = json.loads((tmp_path / "out" / "result.json").read_text())
    assert loaded["status"] == result["status"] and loaded["eta_profile"] == result["eta_profile"]
    assert loaded["residual_diagnostics"]["values"] == [0.2, 0.4, 0.6]
    assert (tmp_path / "out" / "stdout.log").exists() and (tmp_path / "out" / "stderr.log").exists()


def test_H24_tests_do_not_call_the_real_model_fit():
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "fit_hawkes"]
    assert calls == []
    assert any(isinstance(node, ast.FunctionDef) and node.name == "_fake_fit" for node in tree.body)


def test_H25_source_and_adjudication_artifacts_remain_unchanged(tmp_path, monkeypatch):
    source = REPO / "docs/thesis/colab/MODEL_3B_EVENT_SOURCE_PROVENANCE_WORKING.csv"
    adjudication = Path("/Users/ladangid/Documents/model3-historical-time-adjudication/MODEL3_HISTORICAL_TIME_ADJUDICATION_20261015T141427WIB/CODEX_MODEL3_HISTORICAL_TIME_ADJUDICATION.csv")
    before = (_sha(source), _sha(adjudication))
    case = _case(tmp_path)
    token = _authorized_case(case, tmp_path)
    monkeypatch.setenv("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED", "YES")
    fit, _ = _fake_fit()
    _run(case, tmp_path / "out", authorization_token=token, fit_function=fit,
         eta_ci_function=_usable_ci, residual_function=_residuals)
    assert (_sha(source), _sha(adjudication)) == before
