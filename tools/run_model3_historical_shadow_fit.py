#!/usr/bin/env python3
"""Fail-closed, one-fit historical shadow executor for Model 3.

The default and preflight paths are standard-library only. The validated
Model 3 engine is imported lazily, and only after the explicit authorization
environment variable, token, all frozen hashes, and output protections pass.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Callable


TERMINAL_STATUSES = {
    "PREFLIGHT_ONLY_ZERO_HISTORICAL_FITS",
    "FIT_SUCCESS",
    "FIT_FAILED",
    "NONFINITE_ESTIMATE",
    "PARAMETER_DOMAIN_VIOLATION",
    "CI_UNUSABLE",
    "RESIDUAL_FAILED",
    "INPUT_HASH_MISMATCH",
    "OUTPUT_PROTECTION_FAILURE",
}
WARNING_D4 = "WARNING_D4_STYLE_BOUNDARY_BEHAVIOR"
WARNING_D9C = "WARNING_D9C_STYLE_PROFILE_FAILURE"
TIME_ORIGIN = "1600-01-01"
TIME_DENOMINATOR_DAYS_PER_YEAR = 365.2425


class ExecutorError(RuntimeError):
    def __init__(self, status: str, message: str):
        super().__init__(message)
        self.status = status


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_config_hash(config: dict[str, Any]) -> str:
    payload = {key: value for key, value in config.items() if key != "configuration_sha256"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _load_config(path: Path) -> dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ExecutorError("INPUT_HASH_MISMATCH", f"invalid configuration JSON: {exc}") from exc
    if not isinstance(config, dict) or config.get("configuration_sha256") != _canonical_config_hash(config):
        raise ExecutorError("INPUT_HASH_MISMATCH", "configuration self-hash mismatch")
    return config


def _resolve_path(raw: str, base: Path) -> Path:
    path = Path(raw).expanduser()
    return path.resolve() if path.is_absolute() else (base / path).resolve()


def _overlaps(a: Path, b: Path) -> bool:
    return a == b or a in b.parents or b in a.parents


def _check_output_protection(output_dir: Path, inputs: list[Path], protected: list[Path]) -> None:
    target = output_dir.resolve()
    for input_path in inputs:
        if _overlaps(target, input_path.resolve()):
            raise ExecutorError("OUTPUT_PROTECTION_FAILURE", f"output/input overlap: {target} <-> {input_path}")
    for protected_path in protected:
        p = protected_path.resolve()
        if _overlaps(target, p):
            raise ExecutorError("OUTPUT_PROTECTION_FAILURE", f"output overlaps protected path: {target} <-> {p}")
    if target.exists():
        if not target.is_dir() or any(target.iterdir()):
            raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "output directory must be new and empty")
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "output directory must not already exist")


def _verify_hashes(config: dict[str, Any], config_path: Path, base: Path) -> tuple[dict[str, Path], list[Path]]:
    frozen = config.get("frozen_inputs")
    if not isinstance(frozen, dict) or not frozen:
        raise ExecutorError("INPUT_HASH_MISMATCH", "frozen_inputs mapping is required")
    resolved: dict[str, Path] = {}
    paths = [config_path.resolve()]
    for name, record in frozen.items():
        if not isinstance(record, dict) or not record.get("path") or not record.get("sha256"):
            raise ExecutorError("INPUT_HASH_MISMATCH", f"incomplete frozen input record: {name}")
        path = _resolve_path(str(record["path"]), base)
        if not path.is_file():
            raise ExecutorError("INPUT_HASH_MISMATCH", f"frozen input missing: {name}: {path}")
        actual = sha256_file(path)
        if actual.lower() != str(record["sha256"]).lower():
            raise ExecutorError("INPUT_HASH_MISMATCH", f"frozen input hash mismatch: {name}: {path}")
        resolved[name] = path
        paths.append(path)
    return resolved, paths


def _csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError("missing header")
            return list(reader.fieldnames), list(reader)
    except Exception as exc:
        raise ExecutorError("INPUT_HASH_MISMATCH", f"invalid CSV input {path}: {exc}") from exc


def _validate_exposure(path: Path) -> set[int]:
    fields, rows = _csv_rows(path)
    if not {"year", "cd_documents_all_accepted"}.issubset(fields):
        raise ExecutorError("INPUT_HASH_MISMATCH", "canonical exposure schema mismatch")
    years: list[int] = []
    for index, row in enumerate(rows, start=2):
        try:
            year = int(row["year"])
            value = float(row["cd_documents_all_accepted"])
        except Exception as exc:
            raise ExecutorError("INPUT_HASH_MISMATCH", f"invalid exposure row {index}") from exc
        if not math.isfinite(value) or value < 0:
            raise ExecutorError("INPUT_HASH_MISMATCH", f"invalid exposure value at row {index}")
        years.append(year)
    expected = list(range(1600, 1785))
    if years != expected:
        raise ExecutorError("INPUT_HASH_MISMATCH", "canonical exposure must contain ordered years 1600..1784")
    return set(years)


def _validate_subset(path: Path, config: dict[str, Any], exposure_years: set[int]) -> list[dict[str, str]]:
    fields, rows = _csv_rows(path)
    required = {"event_id", "exact_date_iso", "numeric_time_years", "calendar_year", "source_row_sha256"}
    if not required.issubset(fields):
        raise ExecutorError("INPUT_HASH_MISMATCH", f"subset missing required columns: {sorted(required - set(fields))}")
    expected_n = int(config.get("expected_subset_rows", 59))
    if len(rows) != expected_n or expected_n != 59:
        raise ExecutorError("INPUT_HASH_MISMATCH", f"exact-date subset must contain exactly 59 rows; got {len(rows)}")
    ids = [row["event_id"] for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset event IDs must be nonempty and unique")
    expected_ids = config.get("included_event_ids")
    if expected_ids and ids != expected_ids:
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset membership/order differs from frozen event-ID list")
    times: list[float] = []
    dates: list[str] = []
    for row in rows:
        try:
            year, month, day = (int(part) for part in row["exact_date_iso"].split("-"))
            import datetime
            event_date = datetime.date(year, month, day)
            numeric_time = float(row["numeric_time_years"])
            calendar_year = int(row["calendar_year"])
        except Exception as exc:
            raise ExecutorError("INPUT_HASH_MISMATCH", f"invalid exact subset date/time for {row.get('event_id')}") from exc
        expected_time = (event_date - datetime.date(1600, 1, 1)).days / TIME_DENOMINATOR_DAYS_PER_YEAR
        if not math.isfinite(numeric_time) or not math.isclose(numeric_time, expected_time, rel_tol=0.0, abs_tol=1e-12):
            raise ExecutorError("INPUT_HASH_MISMATCH", f"numeric time does not reproduce from exact date: {row['event_id']}")
        if numeric_time < 0 or numeric_time > 184 or calendar_year != year or year not in exposure_years:
            raise ExecutorError("INPUT_HASH_MISMATCH", f"subset window/exposure mapping invalid: {row['event_id']}")
        times.append(numeric_time)
        dates.append(event_date.isoformat())
    if any(a >= b for a, b in zip(times, times[1:])) or any(a >= b for a, b in zip(dates, dates[1:])):
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset timestamps must be strictly increasing with no ties")
    return rows


def _validate_inclusion_ledger(path: Path, subset_rows: list[dict[str, str]], source_path: Path) -> None:
    fields, ledger = _csv_rows(path)
    required = {"event_id", "subset_included", "exclusion_primary_reason", "source_row_number", "adjudication_row_sha256"}
    if not required.issubset(fields) or len(ledger) != 141:
        raise ExecutorError("INPUT_HASH_MISMATCH", "inclusion ledger must have its required schema and exactly 141 rows")
    ids = [row["event_id"] for row in ledger]
    if len(set(ids)) != 141 or any(not value for value in ids):
        raise ExecutorError("INPUT_HASH_MISMATCH", "inclusion ledger event IDs must be unique and nonempty")
    included = [row for row in ledger if row["subset_included"] == "YES"]
    excluded = [row for row in ledger if row["subset_included"] == "NO"]
    if len(included) != 59 or len(excluded) != 82:
        raise ExecutorError("INPUT_HASH_MISMATCH", "inclusion ledger must reconcile to 59 included and 82 excluded")
    if any(not row["exclusion_primary_reason"] for row in excluded):
        raise ExecutorError("INPUT_HASH_MISMATCH", "inclusion ledger contains an unexplained exclusion")
    included_ids = {row["event_id"] for row in included}
    subset_ids = {row["event_id"] for row in subset_rows}
    if included_ids != subset_ids:
        raise ExecutorError("INPUT_HASH_MISMATCH", "inclusion ledger included IDs differ from subset IDs")
    if any(row.get("dedup_case") in ("DEDUP-05", "DEDUP-06") for row in included):
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset contains an open DEDUP-05/06 event")
    if any(row.get("exact_tie_group") for row in included):
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset contains a frozen exact-time tie")
    # Verify each accepted row's provenance hash against the exact original
    # physical CSV row. The historical source uses one metadata preamble line.
    raw_lines = source_path.read_bytes().splitlines(keepends=True)
    if len(raw_lines) != 143:
        raise ExecutorError("INPUT_HASH_MISMATCH", "historical source physical line structure changed")
    try:
        header = next(csv.reader([raw_lines[1].decode("utf-8-sig").rstrip("\r\n")]))
        source_rows = list(csv.DictReader([raw_lines[1].decode("utf-8-sig").rstrip("\r\n")] +
                                          [line.decode("utf-8-sig").rstrip("\r\n") for line in raw_lines[2:]]))
    except Exception as exc:
        raise ExecutorError("INPUT_HASH_MISMATCH", f"cannot parse historical source rows: {exc}") from exc
    if "event_id" not in header or len(source_rows) != 141:
        raise ExecutorError("INPUT_HASH_MISMATCH", "historical source schema/row count changed")
    source_raw_hashes = {row["event_id"]: hashlib.sha256(raw_lines[index + 2]).hexdigest()
                         for index, row in enumerate(source_rows)}
    ledger_by_id = {row["event_id"]: row for row in ledger}
    for subset_row in subset_rows:
        source_hash = source_raw_hashes.get(subset_row["event_id"])
        ledger_hash = ledger_by_id[subset_row["event_id"]].get("source_row_sha256")
        if not source_hash or source_hash != ledger_hash or source_hash != subset_row.get("source_row_sha256"):
            raise ExecutorError("INPUT_HASH_MISMATCH", f"source physical row hash mismatch: {subset_row['event_id']}")


def _verify_auth(config: dict[str, Any], token: str | None, base: Path) -> None:
    if os.environ.get("MODEL3_HISTORICAL_SHADOW_FIT_AUTHORIZED") != "YES":
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "historical fit authorization environment variable is absent")
    if not token:
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "authorization token is required")
    expected_token_hash = config.get("authorization_token_sha256")
    manifest = config.get("authorization_manifest")
    if not expected_token_hash or not isinstance(manifest, dict) or not manifest.get("path") or not manifest.get("sha256"):
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "frozen authorization manifest/token binding is not present")
    path = _resolve_path(manifest["path"], base)
    if not path.is_file() or sha256_file(path) != manifest["sha256"]:
        raise ExecutorError("INPUT_HASH_MISMATCH", "authorization manifest hash mismatch")
    fields, rows = _csv_rows(path)
    gate_rows = [r for r in rows if r.get("gate_id") == "G_authorization"]
    if len(gate_rows) != 1 or gate_rows[0].get("value") != "1":
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "frozen authorization manifest does not grant authorization")
    actual_token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    if actual_token_hash != expected_token_hash or gate_rows[0].get("authorization_token_sha256") != actual_token_hash:
        raise ExecutorError("OUTPUT_PROTECTION_FAILURE", "authorization token does not match frozen manifest")


def _json_safe(value: Any) -> Any:
    if hasattr(value, "tolist"):
        return _json_safe(value.tolist())
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if hasattr(value, "item"):
        return _json_safe(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(_json_safe(payload), sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n"
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def atomic_write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def _load_engine(engine_path: Path):
    spec = importlib.util.spec_from_file_location("model3_validated_historical_engine", engine_path)
    if spec is None or spec.loader is None:
        raise ExecutorError("FIT_FAILED", "cannot load validated Model 3 engine")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_executor(
    config_path: str | Path,
    event_subset: str | Path,
    canonical_exposure: str | Path,
    output_dir: str | Path,
    *,
    preflight_only: bool = False,
    authorization_token: str | None = None,
    fit_function: Callable[..., Any] | None = None,
    eta_ci_function: Callable[..., Any] | None = None,
    residual_function: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    config_path = Path(config_path).resolve()
    base = config_path.parent
    config = _load_config(config_path)
    frozen, protected_inputs = _verify_hashes(config, config_path, base)
    subset_name = config.get("subset_input_key", "event_subset")
    exposure_name = config.get("exposure_input_key", "canonical_exposure")
    if subset_name not in frozen or exposure_name not in frozen:
        raise ExecutorError("INPUT_HASH_MISMATCH", "subset/exposure input keys are not frozen")
    subset_path = Path(event_subset).resolve()
    exposure_path = Path(canonical_exposure).resolve()
    if subset_path != frozen[subset_name] or exposure_path != frozen[exposure_name]:
        raise ExecutorError("INPUT_HASH_MISMATCH", "CLI input paths differ from frozen configuration")
    protected = [_resolve_path(p, base) for p in config.get("protected_paths", [])]
    _check_output_protection(Path(output_dir), protected_inputs, protected)
    exposure_years = _validate_exposure(exposure_path)
    subset_rows = _validate_subset(subset_path, config, exposure_years)
    ledger_name = config.get("inclusion_ledger_input_key", "inclusion_ledger")
    source_name = config.get("historical_source_input_key", "historical_source")
    if ledger_name not in frozen or source_name not in frozen:
        raise ExecutorError("INPUT_HASH_MISMATCH", "source and 141-row inclusion ledger must be frozen inputs")
    _validate_inclusion_ledger(frozen[ledger_name], subset_rows, frozen[source_name])
    pre_hashes = {name: sha256_file(path) for name, path in frozen.items()}
    result: dict[str, Any] = {
        "schema_version": "MODEL3_HISTORICAL_EXECUTOR_RESULT_V1",
        "dataset_label": "EXACT_DATE_SUBSET_SENSITIVITY_DATASET",
        "status": "PREFLIGHT_ONLY_ZERO_HISTORICAL_FITS" if preflight_only else "FIT_FAILED",
        "historical_fit_calls": 0,
        "requested_fit_count": 0 if preflight_only else 1,
        "event_count": len(subset_rows),
        "input_sha256_before": pre_hashes,
        "warnings": [],
        "inferential_status": "NOT_PERMITTED",
        "configuration_sha256": config["configuration_sha256"],
        "engine_sha256": config.get("engine_sha256"),
    }
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=False)
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    try:
        if not preflight_only:
            _verify_auth(config, authorization_token, base)
            engine_path = frozen.get(config.get("engine_input_key", "validated_engine"))
            if engine_path is None:
                raise ExecutorError("INPUT_HASH_MISMATCH", "validated engine is not a frozen input")
            engine = _load_engine(engine_path)
            fit = fit_function or engine.fit_hawkes
            ci = eta_ci_function or engine.eta_profile_ci
            residuals = residual_function or engine.time_rescaling_residuals
            if result["historical_fit_calls"] != 0:
                raise ExecutorError("FIT_FAILED", "fit call already active")
            times = [float(row["numeric_time_years"]) for row in subset_rows]
            x0 = config.get("starting_values", {}).get("primary_x0", [0.3, 0.3, 0.6])
            stdout_stream = contextlib.redirect_stdout(stdout_capture)
            stderr_stream = contextlib.redirect_stderr(stderr_capture)
            with stdout_stream, stderr_stream:
                result["historical_fit_calls"] = 1
                try:
                    fit_result = fit(times, float(config.get("observation_end", 184.0)), mu_of_t=engine.cd_density_at, x0=x0)
                except Exception as exc:
                    raise ExecutorError("FIT_FAILED", f"primary optimizer failed; no retry: {type(exc).__name__}: {exc}") from exc
                if not bool(getattr(fit_result, "success", False)):
                    result.update(status="FIT_FAILED", optimizer_success=False,
                                  optimizer_message=str(getattr(fit_result, "message", "unspecified optimizer failure")))
                else:
                    params = _json_safe(getattr(fit_result, "x", None))
                    fun = _json_safe(getattr(fit_result, "fun", None))
                    if not isinstance(params, list) or len(params) != 3 or any(v is None or not math.isfinite(float(v)) for v in params) or fun is None or not math.isfinite(float(fun)):
                        result.update(status="NONFINITE_ESTIMATE", estimates=params, objective=fun, optimizer_success=True)
                    else:
                        mu, alpha, beta = [float(v) for v in params]
                        eta = alpha / beta if beta != 0 else math.inf
                        if not (mu > 0 and alpha >= 0 and beta > 0 and alpha < beta and 0 <= eta < 1):
                            result.update(status="PARAMETER_DOMAIN_VIOLATION", estimates=params, eta=eta, optimizer_success=True)
                        else:
                            profile = ci(times, float(config.get("observation_end", 184.0)), confidence_level=float(config.get("eta_ci_confidence_level", 0.95)), mu_shape=engine.cd_density_at)
                            residual_values = residuals(params, times, float(config.get("observation_end", 184.0)), mu_of_t=engine.cd_density_at)
                            profile_json = _json_safe(profile)
                            residual_json = _json_safe(residual_values)
                            usable = profile_json.get("status") in ("USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE")
                            warnings: list[str] = []
                            if alpha <= float(config.get("boundary_alpha_tolerance", 1e-8)) or eta >= 1.0 - float(config.get("boundary_eta_tolerance", 1e-8)):
                                warnings.append(WARNING_D4)
                            if not usable:
                                warnings.append(WARNING_D9C)
                            result.update(status="FIT_SUCCESS" if usable else "CI_UNUSABLE", optimizer_success=True,
                                optimizer_message=str(getattr(fit_result, "message", "")), estimates=params,
                                objective=float(fun), eta=eta, eta_profile=profile_json,
                                residual_diagnostics={"values": residual_json, "count": len(residual_json) if isinstance(residual_json, list) else None},
                                warnings=warnings, inferential_status="DESCRIPTIVE_ONLY" if usable else "NOT_PERMITTED")
            # A diagnostic exception is a terminal failure; no fit retry occurs.
            if result["historical_fit_calls"] != 1:
                raise ExecutorError("FIT_FAILED", "authorized path did not make exactly one primary fit call")
        post_hashes = {name: sha256_file(path) for name, path in frozen.items()}
        if post_hashes != pre_hashes:
            raise ExecutorError("INPUT_HASH_MISMATCH", "frozen input changed during executor run")
        result["input_sha256_after"] = post_hashes
        result["stdout"] = stdout_capture.getvalue()
        result["stderr"] = stderr_capture.getvalue()
        if result["status"] not in TERMINAL_STATUSES:
            result["status"] = "FIT_FAILED"
        atomic_write_json(output / "result.json", result)
        atomic_write_text(output / "stdout.log", result["stdout"])
        atomic_write_text(output / "stderr.log", result["stderr"])
        return result
    except ExecutorError as exc:
        result.update(status=exc.status, error=str(exc), input_sha256_after={name: sha256_file(path) for name, path in frozen.items()},
                      stdout=stdout_capture.getvalue(), stderr=stderr_capture.getvalue())
        atomic_write_json(output / "result.json", result)
        atomic_write_text(output / "stdout.log", result["stdout"])
        atomic_write_text(output / "stderr.log", result["stderr"])
        raise
    except Exception as exc:
        result.update(status="RESIDUAL_FAILED" if result["historical_fit_calls"] else "FIT_FAILED", error=f"{type(exc).__name__}: {exc}",
                      input_sha256_after={name: sha256_file(path) for name, path in frozen.items()},
                      stdout=stdout_capture.getvalue(), stderr=stderr_capture.getvalue())
        atomic_write_json(output / "result.json", result)
        atomic_write_text(output / "stdout.log", result["stdout"])
        atomic_write_text(output / "stderr.log", result["stderr"])
        raise ExecutorError(result["status"], result["error"]) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--event-subset", required=True)
    parser.add_argument("--canonical-exposure", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--authorization-token")
    args = parser.parse_args(argv)
    try:
        result = run_executor(args.config, args.event_subset, args.canonical_exposure, args.output_dir,
                              preflight_only=args.preflight_only, authorization_token=args.authorization_token)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "PREFLIGHT_ONLY_ZERO_HISTORICAL_FITS" else 0
    except ExecutorError as exc:
        print(json.dumps({"status": exc.status, "error": str(exc), "historical_fit_calls": 0}, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
