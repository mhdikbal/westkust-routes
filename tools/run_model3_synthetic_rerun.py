#!/usr/bin/env python3
"""Bounded executor for the frozen Model 3 Stage-B synthetic study.

The runner intentionally imports only the already-frozen synthetic engine and
design generators. It never reads historical event inputs and has no network,
bootstrap, plotting, or Phase-D code path.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import signal
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import chi2, norm

REPO = Path(__file__).resolve().parents[1]
BASE = REPO / "docs/thesis/pilot_annotation/hawkes_baseline_v2"
ENGINE_DIR = BASE
sys.path.insert(0, str(ENGINE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from model3_cap_aware_control import (  # noqa: E402
    ControlError,
    RunController,
    RunnerConfig,
    arm_duration_max,
    atomic_write_bytes,
    atomic_write_json,
    preflight_summary,
    sha256_bytes,
    system_resource_probe,
    validate_output_root as validate_control_output_root,
    validate_state,
)

RUN_ID = "MODEL3_CORRECTED_SYNTHETIC_20261014_12daad06"
ARMS = ("D4", "D5", "D7", "D8", "D9C", "D9M", "D10")
R_PER_ARM = 278
N_REQUESTED = 1946
TERMINAL = {
    "SUCCESS", "SIMULATION_FAILED", "FIT_FAILED", "NONFINITE_ESTIMATE",
    "CI_UNUSABLE", "RESIDUAL_FAILED", "RUNTIME_CAP_NOT_STARTED",
}
STAGE_A = {
    "CODEX_MODEL3_SYNTHETIC_RERUN_PREREGISTRATION.md": "67e1550cc18acd90dc48105f3da7294c88fcf594e91eb2d8c5e74e888ca97ce8",
    "CODEX_MODEL3_SYNTHETIC_RERUN_DESIGN_MANIFEST.csv": "85613ae58e7ed3e32ef47da7a5fed8a974f8c8d6ed8fe75790ef71e001df7155",
    "CODEX_MODEL3_SYNTHETIC_RERUN_METRIC_CONTRACT.csv": "1a972dadda4b69907c38e383b1083cb595b27bdba6ddd68a714ee47a05f35998",
    "CODEX_MODEL3_SYNTHETIC_RERUN_BUDGET_AND_SEED_PLAN.csv": "0e10a7557d65b783024d7577df4addea22c49def66be8405a197762ba79a315d",
    "CODEX_MODEL3_SYNTHETIC_RERUN_GATE_DECISION.md": "864c459be2df1a77d92014c68fdcc4e541c7e8b61aaf13e33a5e7c3744533718",
    "CODEX_MODEL3_SYNTHETIC_RERUN_REPRODUCIBILITY_MANIFEST.csv": "1069257d4693ecae7f54d268c0e042b8775620d2951dff62e65cd863234375d9",
}
IMPL_SHA = BASE / "CODEX_MODEL3_IMPLEMENTATION_SHA256.csv"
IMPL_SHA_FILE_HASH = "b4612d977c68ef76c242eb8b4c4c1e5110ebf1f560107c17a89e392ab2c2cfda"
CANONICAL_EXPOSURE = BASE / "generated/model3_cd_exposure_1600_1784.csv"
CANONICAL_EXPOSURE_SHA = "c0f9cfc5c5bcb19dc66db9ae37656ef303705c030021774d7d9bf24b0bc8144b"
RAW_EXPOSURE = REPO / "docs/thesis/colab/CD_ANNUAL_DOCUMENT_DENSITY_WORKING.csv"
RAW_EXPOSURE_SHA = "e0b8ab7c78104e89f39a15b2e55b0b96c6b055efe273fbfc8a0fc9f1d0f5e04a"
CORPUS = REPO / "data/export/all_event_years.csv"
CORPUS_SHA = "d76bd609d7b4f234b1ffa40d6b108a469fb1c7979c216cd4f0c2c48c47dc8e25"
AS86 = BASE / "HAWKES_BASELINE_V2_PRIMARY_ANALYSIS_SET_DECISION.csv"
AS86_SHA = "506d4311d489f8d5f81b85617024f875231a2fe93d14e42ed9d73b196dbf1387"
H05 = BASE / "HAWKES_BASELINE_V2A_H05_FINAL_RESEARCHER_DECISION.md"
H05_SHA = "bfdc668e801c4d2f112161e8832c81f342c058607a1e6de5be8ae65d20e74229"
CODE_DIGEST = "eb45d0be549c2d1f5f30952f10dc6536e6abfe3d315764123abb39ff7c5ff225"
CONFIG_DIGEST = "12daad067fa966234e5b4b4f2566618a6eb09c9481ee6d15c9ee40951d021381"
EXPECTED_IMPL_ROWS = {
    "v2a_validation_engine.py": "243294dc29b071c2016ea10056d6b9a8a37105b07fa5aab10b05d70276c8192a",
    "v2a_designs.py": "6c745248ce47a4c0c279e745385012038488bc2ff45f62b7d263909260e68722",
    "v2a_analysis.py": "9667162625d9588fa4df1a4adef9d62390103fb38102a4a00bc8a288c2966582",
    "v2a_coverage_addon.py": "e9f1740d8fdd0a0f8054077d29c3f9121ea4b1a160ca510928fbc8c7acb9d8fb",
    "v2a_full_study.py": "55f86c6123134bcb4b6e209c586e816d1c4a28d2ae65fed2209ee260a8c7bc70",
}
OUTPUT_NAMES = (
    "RUN_METADATA.json", "FROZEN_INPUT_HASHES.csv", "STUDY_ROW_LEDGER.csv",
    "ARM_EXECUTION_SUMMARY.csv", "PARAMETER_RECOVERY_METRICS.csv",
    "CI_COVERAGE_METRICS.csv", "ETA_CI_STATUS_SUMMARY.csv",
    "RESIDUAL_DIAGNOSTIC_ROWS.csv", "RESIDUAL_DIAGNOSTIC_SUMMARY.csv",
    "D4_D5_STRESS_RESULTS.csv", "D9M_MISSPECIFICATION_RESULTS.csv",
    "EXECUTION_FAILURE_LEDGER.csv", "RUN_SHA256_MANIFEST.csv",
    "MODEL3_CORRECTED_SYNTHETIC_VALIDATION_REPORT.md",
    "MODEL3_CORRECTED_SYNTHETIC_GATE_DECISION.md",
)


class RunnerError(RuntimeError):
    pass


def require_hash(path: Path, expected: str, label: str = "input") -> str:
    if not path.is_file():
        raise RunnerError(f"missing {label}: {path}")
    actual = sha256(path)
    if actual != expected:
        raise RunnerError(f"{label} hash mismatch: {path}: expected {expected}, got {actual}")
    return actual


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def verify_frozen_inputs(repo: Path = REPO, preregistration: Path | None = None) -> dict[str, str]:
    """Verify Stage-A artifacts, all implementation pins, and frozen evidence."""
    base = repo / "docs/thesis/pilot_annotation/hawkes_baseline_v2"
    expected = dict(STAGE_A)
    hashes: dict[str, str] = {}
    for name, want in expected.items():
        path = base / name
        if name == "CODEX_MODEL3_SYNTHETIC_RERUN_PREREGISTRATION.md" and preregistration:
            path = preregistration.resolve()
        if not path.is_file():
            raise RunnerError(f"missing frozen Stage-A input: {path}")
        got = require_hash(path, want, "Stage-A input")
        hashes[str(path.relative_to(repo)) if path.is_relative_to(repo) else str(path)] = got
    sha_file = base / "CODEX_MODEL3_IMPLEMENTATION_SHA256.csv"
    require_hash(sha_file, IMPL_SHA_FILE_HASH, "implementation SHA-256 register")
    hashes[str(sha_file.relative_to(repo))] = IMPL_SHA_FILE_HASH
    impl_rows = _csv_rows(sha_file)
    if len(impl_rows) != 22:
        raise RunnerError(f"implementation SHA register expected 22 rows, got {len(impl_rows)}")
    for row in impl_rows:
        rel = row.get("path", "")
        want = row.get("sha256", "")
        path = repo / rel
        if not rel or not want or not path.is_file():
            raise RunnerError(f"invalid/missing implementation hash row: {rel}")
        got = require_hash(path, want, f"implementation input {rel}")
        hashes[rel] = got
    for path, want in ((base / "generated/model3_cd_exposure_1600_1784.csv", CANONICAL_EXPOSURE_SHA),
                       (repo / "docs/thesis/colab/CD_ANNUAL_DOCUMENT_DENSITY_WORKING.csv", RAW_EXPOSURE_SHA),
                       (repo / "data/export/all_event_years.csv", CORPUS_SHA),
                       (base / "HAWKES_BASELINE_V2_PRIMARY_ANALYSIS_SET_DECISION.csv", AS86_SHA),
                       (base / "HAWKES_BASELINE_V2A_H05_FINAL_RESEARCHER_DECISION.md", H05_SHA)):
        require_hash(path, want, "frozen evidence input")
        hashes[str(path.relative_to(repo))] = want
    assert_canonical_exposure(repo / "docs/thesis/pilot_annotation/hawkes_baseline_v2/generated/model3_cd_exposure_1600_1784.csv", repo)
    return hashes


def load_seed_map(path: Path) -> dict[tuple[str, int], int]:
    seeds: dict[tuple[str, int], int] = {}
    for row in _csv_rows(path):
        if row.get("record_type") != "SEED" or row.get("seed_map_version") != "MODEL3_SYNTHETIC_RERUN_SEED_V1":
            continue
        key = (row["arm_id"], int(row["replication_id"]))
        if key in seeds:
            raise RunnerError(f"duplicate frozen seed key: {key}")
        seeds[key] = int(row["seed_integer"])
    if len(seeds) != N_REQUESTED:
        raise RunnerError(f"frozen study seed map must contain {N_REQUESTED} rows, got {len(seeds)}")
    expected = {(arm, rep) for arm in ARMS for rep in range(R_PER_ARM)}
    if set(seeds) != expected or len(set(seeds.values())) != N_REQUESTED:
        raise RunnerError("frozen study seed map has missing/extra keys or duplicate seeds")
    return seeds


def derive_dry_seed(arm: str, replication: int = 0) -> int:
    if arm not in ARMS:
        raise RunnerError(f"unknown arm: {arm}")
    digest = hashlib.sha256(f"MODEL3_SYNTHETIC_RERUN_DRY_RUN_V1|{arm}|{replication}".encode()).digest()
    return int.from_bytes(digest[:8], "big", signed=False)


def validate_key(arm: str, replication: int) -> None:
    if arm not in ARMS:
        raise RunnerError(f"unknown arm: {arm}")
    if isinstance(replication, bool) or not 0 <= int(replication) < R_PER_ARM:
        raise RunnerError(f"replication must be in 0..{R_PER_ARM - 1}")


def validate_output_path(output_root: Path, run_id: str, path: Path) -> Path:
    if run_id != RUN_ID:
        raise RunnerError(f"run ID must be exactly {RUN_ID}")
    root = output_root.resolve()
    authorized = (root / run_id).resolve()
    target = path.resolve()
    if target != authorized and authorized not in target.parents:
        raise RunnerError(f"unauthorized output path outside run directory: {target}")
    forbidden_bits = {"v2a", "phase_d", "phased", "historical", "as86", "corpus"}
    if forbidden_bits.intersection(part.lower().replace("-", "_") for part in target.parts):
        # The authorized root itself includes hawkes_baseline_v2; only reject
        # explicit frozen-result components below the run root.
        relative = target.relative_to(authorized) if target.is_relative_to(authorized) else Path()
        if forbidden_bits.intersection(part.lower().replace("-", "_") for part in relative.parts):
            raise RunnerError(f"refusing frozen/prior output target: {target}")
    return target


def create_run_directory(output_root: Path, run_id: str, *, resume: bool = False) -> Path:
    run_dir = _run_dir(output_root, run_id)
    if resume:
        if not run_dir.is_dir():
            raise RunnerError("resume requires an existing authorized run directory")
        return run_dir
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise RunnerError("existing run directory rejected unless mode=resume") from exc
    return run_dir


def existing_terminal_keys(rows: list[dict[str, Any]]) -> set[tuple[str, int]]:
    seen: set[tuple[str, int]] = set()
    for row in rows:
        key = _key(row)
        if key in seen:
            raise RunnerError(f"duplicate study key rejected: {key}")
        seen.add(key)
        if row.get("terminal_status") not in TERMINAL:
            raise RunnerError(f"nonterminal existing row cannot be resumed: {key}")
    return seen


def pending_keys(rows: list[dict[str, Any]]) -> list[tuple[str, int]]:
    seen = existing_terminal_keys(rows)
    return [(arm, rep) for arm in ARMS for rep in range(R_PER_ARM) if (arm, rep) not in seen]


def assert_canonical_exposure(path: Path, repo: Path = REPO) -> None:
    canonical = (repo / "docs/thesis/pilot_annotation/hawkes_baseline_v2/generated/model3_cd_exposure_1600_1784.csv").resolve()
    if path.resolve() != canonical:
        raise RunnerError(f"runtime exposure must use canonical derived file only: {path}")
    require_hash(canonical, CANONICAL_EXPOSURE_SHA, "canonical exposure")


def d4_aggregates(rows: list[dict[str, Any]]) -> dict[str, Any]:
    from v2a_validation_engine import d4_estimands
    converged = [r for r in rows if str(r.get("fit_converged", "")).lower() in ("true", "1") and r.get("d4_preferred") not in (None, "")]
    preferred = sum(str(r.get("d4_preferred", "")).lower() in ("true", "1") for r in converged)
    return d4_estimands(preferred, len(converged), R_PER_ARM)


def dry_rows_counted_in_study(rows: list[dict[str, Any]]) -> int:
    return sum(bool(row.get("dry_run")) for row in rows)


def validate_final_rows(rows: list[dict[str, Any]]) -> None:
    keys = [_key(r) for r in rows]
    expected = {(arm, rep) for arm in ARMS for rep in range(R_PER_ARM)}
    if len(rows) != N_REQUESTED or len(set(keys)) != N_REQUESTED or set(keys) != expected:
        raise RunnerError(f"finalize rejects incomplete/duplicate denominator: rows={len(rows)}, unique={len(set(keys))}, expected={N_REQUESTED}")
    if any(r.get("terminal_status") not in TERMINAL for r in rows):
        raise RunnerError("finalize rejects nonterminal denominator rows")


def make_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _generator(arm: str, rng: np.random.Generator) -> tuple[np.ndarray, dict[str, Any]]:
    from v2a_designs import (gen_D4, gen_D5, gen_D7, gen_D8, gen_D9,
                             gen_D10_latent, gen_D10_observed)
    from v2a_validation_engine import assign_precision_classes
    if arm == "D4":
        return gen_D4(rng), {"n_latent": None, "n_interval_observed": None}
    if arm == "D5":
        return gen_D5(rng), {"n_latent": None, "n_interval_observed": None}
    if arm == "D7":
        return gen_D7(rng), {"n_latent": None, "n_interval_observed": None}
    if arm == "D8":
        return gen_D8(rng), {"n_latent": None, "n_interval_observed": None}
    if arm in ("D9C", "D9M"):
        return gen_D9(rng), {"n_latent": None, "n_interval_observed": None}
    latent = gen_D10_latent(rng)
    classes = assign_precision_classes(latent, rng)
    n_interval = int(np.sum(classes != "unresolved"))
    observed = gen_D10_observed(latent, classes, rng)
    return observed, {"n_latent": int(len(latent)), "n_interval_observed": n_interval}


def _truth(arm: str) -> dict[str, float | None]:
    from v2a_designs import MU_D7, MU_D8, ALPHA_D7, ALPHA_D8, BETA_D7, BETA_D8, ETA_D7, ETA_D8, MU0_D9, ALPHA_D9, BETA_D9, ETA_D9, MU0_D1, MU_LATENT_D5
    values = {
        "D4": (MU0_D1, 0.0, None, 0.0),
        "D5": (MU_LATENT_D5, 0.0, None, 0.0),
        "D7": (MU_D7, ALPHA_D7, BETA_D7, ETA_D7),
        "D8": (MU_D8, ALPHA_D8, BETA_D8, ETA_D8),
        "D9C": (MU0_D9, ALPHA_D9, BETA_D9, ETA_D9),
        "D9M": (MU0_D9, ALPHA_D9, BETA_D9, ETA_D9),
        "D10": (MU_D8, ALPHA_D8, BETA_D8, ETA_D8),
    }[arm]
    return dict(zip(("mu", "alpha", "beta", "eta"), values))


def arm_classification(arm: str) -> tuple[str, bool]:
    if arm == "D9M":
        return "KNOWN_MISSPECIFIED_BY_DESIGN", False
    if arm in ("D7", "D8", "D9C", "D10"):
        return "CORRECTLY_SPECIFIED_RECOVERY", True
    return "STRESS_OR_COMPARATOR", False


def _model_shape(arm: str):
    if arm == "D9C":
        from v2a_validation_engine import cd_density_at
        return cd_density_at
    return None


def _terminal_eta_zero() -> dict[str, Any]:
    return {"eta_hat": None, "eta_ci_status": "NOT_ATTEMPTED",
            "eta_ci_failure_reason": "ZERO_EVENT_ETA_NONIDENTIFIABLE",
            "eta_ci_lower": None, "eta_ci_upper": None,
            "eta_ci_coverage": "NOT_EVALUABLE", "eta_point_status": "NOT_ESTABLISHED"}


def _ljung_box(values: np.ndarray, lag: int) -> dict[str, Any]:
    n = len(values)
    if n <= lag or n < 3:
        return {"status": "SHORT_SEQUENCE_EXCLUDED", "n": n, "q": None, "p_value": None}
    centered = values - np.mean(values)
    denom = float(np.dot(centered, centered))
    if denom <= 0 or not np.isfinite(denom):
        return {"status": "NONFINITE_OR_CONSTANT_EXCLUDED", "n": n, "q": None, "p_value": None}
    rho = [float(np.dot(centered[k:], centered[:-k]) / denom) for k in range(1, lag + 1)]
    q = n * (n + 2) * sum(r * r / (n - k) for k, r in enumerate(rho, start=1))
    return {"status": "TESTED", "n": n, "q": q, "p_value": float(chi2.sf(q, lag))}


def _residual_rows(params: np.ndarray, events: np.ndarray, shape, arm: str, rep: int) -> list[dict[str, Any]]:
    from v2a_validation_engine import time_rescaling_residuals
    v = np.asarray(time_rescaling_residuals(params, events, 184.0, mu_of_t=shape), dtype=float)
    base = {"arm_id": arm, "replication_id": rep, "n_events": len(events), "n_residuals": len(v)}
    if not np.all(np.isfinite(v)):
        return [{**base, "diagnostic": "ALL", "lag": "", "status": "NONFINITE_EXCLUDED", "statistic": "", "p_value": ""}]
    if len(v) < 3:
        return [{**base, "diagnostic": "ALL", "lag": "", "status": "SHORT_SEQUENCE_EXCLUDED", "statistic": "", "p_value": ""}]
    z = -np.log1p(-np.clip(v, 1e-12, 1 - 1e-12))
    rows: list[dict[str, Any]] = []
    ks = __import__("scipy.stats", fromlist=["kstest"]).kstest(v, "uniform")
    rows.append({**base, "diagnostic": "MARGINAL_KS_V_UNIFORM", "lag": "", "status": "TESTED", "statistic": float(ks.statistic), "p_value": float(ks.pvalue)})
    for name, values in (("LJUNG_BOX_Z", z), ("LJUNG_BOX_V", v)):
        for lag in (1, 2, 5, 10):
            result = _ljung_box(values, lag)
            rows.append({**base, "diagnostic": name, "lag": lag, "status": result["status"], "statistic": result["q"], "p_value": result["p_value"]})
    return rows


def run_replication(arm: str, rep: int, seed: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    validate_key(arm, rep)
    started = time.monotonic()
    truth = _truth(arm)
    row: dict[str, Any] = {
        "run_id": RUN_ID, "arm_id": arm, "replication_id": rep, "seed": seed,
        "arm_class": arm_classification(arm)[0],
        "recovery_eligible": arm_classification(arm)[1],
        "true_mu": truth["mu"], "true_alpha": truth["alpha"], "true_beta": truth["beta"], "true_eta": truth["eta"],
        "simulation_status": "NOT_STARTED", "fit_status": "NOT_ATTEMPTED", "terminal_status": "SIMULATION_FAILED",
        "error": "", "fit_converged": False, "n_events": None,
        "mu_hat": None, "alpha_hat": None, "beta_hat": None, "eta_hat": None,
        "mu_se": None, "alpha_se": None, "beta_se": None,
        "mu_ci_lower": None, "mu_ci_upper": None, "mu_ci_usable": False, "mu_ci_covered": False,
        "alpha_ci_lower": None, "alpha_ci_upper": None, "alpha_ci_usable": False, "alpha_ci_covered": False,
        "beta_ci_lower": None, "beta_ci_upper": None, "beta_ci_usable": False, "beta_ci_covered": False,
        "eta_ci_lower": None, "eta_ci_upper": None, "eta_ci_status": "NOT_ATTEMPTED",
        "eta_ci_failure_reason": "FIT_NOT_ATTEMPTED", "eta_ci_coverage": "NOT_EVALUABLE",
        "eta_point_status": "NOT_ESTABLISHED", "n_latent": None, "n_interval_observed": None,
        "n_estimator_input": None, "hawkes_loglik": None, "hawkes_aic": None, "hawkes_bic": None,
        "comparator_loglik": None, "comparator_aic": None, "comparator_bic": None,
        "d4_preferred": None, "d4_hawkes_converged": None, "d4_comparator_converged": None,
        "d5_cd_aic": None, "residual_status": "NOT_ATTEMPTED", "code_sha256": CODE_DIGEST,
        "design_sha256": CONFIG_DIGEST, "canonical_exposure_sha256": CANONICAL_EXPOSURE_SHA,
    }
    residuals: list[dict[str, Any]] = []
    try:
        events, extra = _generator(arm, make_rng(seed))
        events = np.asarray(events, dtype=float)
        row.update(extra)
        row["simulation_status"] = "SIMULATED"
        row["n_events"] = int(len(events))
        row["n_estimator_input"] = int(len(events))
    except Exception as exc:
        row.update(error=f"simulation: {type(exc).__name__}: {exc}", terminal_status="SIMULATION_FAILED", elapsed_seconds=time.monotonic() - started)
        return row, residuals
    if len(events) == 0:
        row.update(_terminal_eta_zero())
    try:
        from v2a_validation_engine import (fit_hawkes, hawkes_hessian_se, aic, bic,
                                           fit_homogeneous_poisson, fit_inhomogeneous_poisson_cd,
                                           eta_profile_ci)
        shape = _model_shape(arm)
        fit = fit_hawkes(events, 184.0, mu_of_t=shape)
        pars = np.asarray(fit.x, dtype=float)
        row["fit_status"] = "CONVERGED" if bool(fit.success) else "OPTIMIZER_FAILED"
        row["fit_converged"] = bool(fit.success)
        if not bool(fit.success):
            row.update(error=f"fit: {fit.message}", terminal_status="FIT_FAILED", elapsed_seconds=time.monotonic() - started)
            return row, residuals
        if pars.shape != (3,) or not np.all(np.isfinite(pars)):
            row.update(error="fit returned nonfinite or malformed estimates", terminal_status="NONFINITE_ESTIMATE", elapsed_seconds=time.monotonic() - started)
            return row, residuals
        mu, alpha, beta = [float(v) for v in pars]
        eta = alpha / beta if beta > 0 else float("nan")
        if not np.all(np.isfinite([mu, alpha, beta, eta])):
            row.update(error="nonfinite parameter estimate", terminal_status="NONFINITE_ESTIMATE", elapsed_seconds=time.monotonic() - started)
            return row, residuals
        row.update(mu_hat=mu, alpha_hat=alpha, beta_hat=beta, eta_hat=None if len(events) == 0 else eta,
                   hawkes_loglik=float(-fit.fun), hawkes_aic=float(aic(-fit.fun, 3)), hawkes_bic=float(bic(-fit.fun, 3, len(events))))
        if len(events) == 0:
            row["eta_hat"] = None
        se = np.asarray(hawkes_hessian_se(pars, events, 184.0, mu_of_t=shape), dtype=float)
        for name, index, true_key in (("mu", 0, "mu"), ("alpha", 1, "alpha"), ("beta", 2, "beta")):
            serr = float(se[index]) if len(se) > index else float("nan")
            row[f"{name}_se"] = serr if np.isfinite(serr) else None
            true_value = truth[true_key]
            if true_value is not None and np.isfinite(serr) and serr > 0:
                lower, upper = float(pars[index] - norm.ppf(.975) * serr), float(pars[index] + norm.ppf(.975) * serr)
                row.update({f"{name}_ci_lower": lower, f"{name}_ci_upper": upper,
                            f"{name}_ci_usable": True, f"{name}_ci_covered": lower <= true_value <= upper})
        if len(events) > 0:
            ci = eta_profile_ci(events, 184.0, confidence_level=.95, mu_shape=shape)
            row.update(eta_ci_status=ci.get("status", "UNUSABLE_PROFILE_FAILURE"),
                       eta_ci_failure_reason=ci.get("failure_reason") or "",
                       eta_ci_lower=ci.get("lower"), eta_ci_upper=ci.get("upper"),
                       eta_point_status="ESTABLISHED" if ci.get("estimate") is not None else "NOT_ESTABLISHED")
            lo, hi = ci.get("lower"), ci.get("upper")
            if lo is not None and hi is not None and truth["eta"] is not None:
                row["eta_ci_coverage"] = bool(float(lo) <= float(truth["eta"]) <= float(hi))
        else:
            row.update(_terminal_eta_zero())
        if arm == "D4":
            mu_p, ll_p = fit_homogeneous_poisson(events, 184.0)
            row.update(comparator_loglik=float(ll_p), comparator_aic=float(aic(ll_p, 1)), comparator_bic=float(bic(ll_p, 1, len(events))),
                       d4_hawkes_converged=True, d4_comparator_converged=True, d4_preferred=bool(aic(-fit.fun, 3) < aic(ll_p, 1)))
        if arm == "D5":
            _, ll_hom = fit_homogeneous_poisson(events, 184.0)
            _, ll_cd = fit_inhomogeneous_poisson_cd(events, 184.0)
            row.update(comparator_loglik=float(ll_hom), comparator_aic=float(aic(ll_hom, 1)), comparator_bic=float(bic(ll_hom, 1, len(events))), d5_cd_aic=float(aic(ll_cd, 2)))
        try:
            residuals = _residual_rows(pars, events, shape, arm, rep)
            row["residual_status"] = "TERMINAL" if residuals else "RESIDUAL_FAILED"
        except Exception as exc:
            row.update(residual_status="RESIDUAL_FAILED", residual_error=f"{type(exc).__name__}: {exc}")
            residuals = [{"arm_id": arm, "replication_id": rep, "n_events": len(events), "n_residuals": 0, "diagnostic": "ALL", "lag": "", "status": "DIAGNOSTIC_FAILED", "statistic": "", "p_value": ""}]
        status = "SUCCESS"
        if row["eta_ci_status"] not in ("USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE", "NOT_ATTEMPTED"):
            status = "CI_UNUSABLE"
        if row["residual_status"] == "RESIDUAL_FAILED":
            status = "RESIDUAL_FAILED"
        row["terminal_status"] = status
    except Exception as exc:
        row.update(error=f"fit/metrics: {type(exc).__name__}: {exc}", terminal_status="FIT_FAILED")
    row["elapsed_seconds"] = time.monotonic() - started
    return row, residuals


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(k for row in rows for k in row)) or ["status"]
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _scalar(row.get(k)) for k in fields})
    data = buffer.getvalue().encode("utf-8")

    def validate_csv(candidate: Path) -> None:
        with candidate.open(newline="", encoding="utf-8") as stream:
            reader = csv.reader(stream)
            try:
                header = next(reader)
            except StopIteration as exc:
                raise RunnerError(f"empty temporary CSV: {candidate}") from exc
            if header != fields:
                raise RunnerError(f"temporary CSV schema mismatch: {candidate}")
            list(reader)

    atomic_write_bytes(path, data, validator=validate_csv, allow_replace=True)


def _scalar(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, (np.bool_, bool)):
        return int(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else ""
    if isinstance(value, (list, dict)):
        return json.dumps(value, sort_keys=True)
    return value


def _read_rows(path: Path) -> list[dict[str, str]]:
    return _csv_rows(path) if path.exists() else []


def _key(row: dict[str, Any]) -> tuple[str, int]:
    return str(row["arm_id"]), int(row["replication_id"])


def _metadata(output: Path, hashes: dict[str, str], mode: str, elapsed: float = 0) -> dict[str, Any]:
    return {"run_id": RUN_ID, "status": "IN_PROGRESS", "mode": mode,
            "arms": list(ARMS), "replications_per_arm": R_PER_ARM,
            "n_requested": N_REQUESTED, "n_dry_run": 7,
            "dry_run_seed_namespace": "MODEL3_SYNTHETIC_RERUN_DRY_RUN_V1",
            "study_seed_namespace": "MODEL3_SYNTHETIC_RERUN_SEED_V1",
            "max_runtime_minutes": 240, "elapsed_seconds": elapsed,
            "input_hashes": hashes, "environment": {"python": sys.version.split()[0],
            "numpy": np.__version__, "scipy": __import__("scipy").__version__,
            "pytest": _pytest_version()},
            "G_impl": 1, "G_synthetic": 0, "G_historical": 0,
            "H05": "H05_NOT_EVALUABLE_REQUIRES_RESEARCHER_REVIEW",
            "F3": "ACTIVE", "phase_d_rerun_count": 0}


def _pytest_version() -> str:
    try:
        import pytest
        return pytest.__version__
    except ImportError:
        return "NOT_INSTALLED"


def _run_dir(output_root: Path, run_id: str) -> Path:
    if run_id != RUN_ID:
        raise RunnerError(f"run ID must be exactly {RUN_ID}")
    root = output_root.resolve()
    if root != (REPO / "docs/thesis/pilot_annotation/hawkes_baseline_v2/runs").resolve():
        raise RunnerError(f"output root must be the authorized runs directory: {root}")
    return validate_output_path(root, run_id, root / run_id)


def _write_hashes(path: Path, hashes: dict[str, str]) -> None:
    _write_csv(path, [{"path": k, "sha256": v, "status": "VERIFIED_FROZEN"} for k, v in sorted(hashes.items())], ["path", "sha256", "status"])


def validate_mode(args: argparse.Namespace) -> int:
    hashes = verify_frozen_inputs(REPO, Path(args.preregistration))
    seeds = load_seed_map(BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_BUDGET_AND_SEED_PLAN.csv")
    _run_dir(Path(args.output_root), args.run_id)
    if len(seeds) != N_REQUESTED:
        raise RunnerError("denominator mismatch")
    print(json.dumps({"status": "VALIDATED_NO_STUDY_EXECUTION", "hashes": len(hashes), "seeds": len(seeds), "n_requested": N_REQUESTED}, sort_keys=True))
    return 0


def _requested_keys() -> list[tuple[str, int]]:
    return [(arm, rep) for arm in ARMS for rep in range(R_PER_ARM)]


def _cap_config(args: argparse.Namespace) -> RunnerConfig:
    cap_minutes = getattr(args, "cap_minutes", None)
    legacy = getattr(args, "max_runtime_minutes", None)
    if cap_minutes is None:
        cap_minutes = 240 if legacy is None else legacy
        if legacy is not None and (not math.isfinite(float(legacy)) or float(legacy) > 240):
            raise RunnerError("legacy --max-runtime-minutes cannot exceed the frozen 240-minute cap; use --cap-minutes")
    try:
        return RunnerConfig.from_minutes(
            cap_minutes,
            getattr(args, "shutdown_reserve_minutes", 15),
            getattr(args, "scheduling_buffer_minutes", 5),
            getattr(args, "checkpoint_interval_seconds", 300),
            getattr(args, "heartbeat_interval_seconds", 60),
        )
    except ControlError as exc:
        raise RunnerError(str(exc)) from exc


def cap_preflight_mode(args: argparse.Namespace) -> int:
    """Read-only configuration and resume preflight; never calls study work."""
    config = _cap_config(args)
    output_root = validate_control_output_root(Path(args.output_root))
    run_dir = _run_dir(output_root, args.run_id)
    state_arg = getattr(args, "resume_state", None)
    state_path = Path(state_arg).expanduser().resolve() if state_arg else run_dir / "RUN_METADATA.json"
    if not state_path.is_file():
        raise RunnerError(f"preflight resume state/metadata does not exist: {state_path}")
    hashes = verify_frozen_inputs(REPO, Path(args.preregistration))
    seeds = load_seed_map(BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_BUDGET_AND_SEED_PLAN.csv")
    rows = _read_rows(run_dir / "STUDY_ROW_LEDGER.csv")
    stored = existing_terminal_keys(rows)
    expected = set(_requested_keys())
    if not stored <= expected:
        raise RunnerError("stored terminal keys fall outside requested universe")
    for row in rows:
        key = _key(row)
        try:
            row_seed = int(row["seed"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RunnerError(f"stored row has no valid seed: {key}") from exc
        if seeds.get(key) != row_seed:
            raise RunnerError(f"stored seed mismatch: {key}")
    pending = expected - stored
    if len(expected) != 1946 or len(stored) != 285 or len(pending) != 1661 or stored & pending:
        raise RunnerError(f"frozen resume counts differ: requested={len(expected)} stored={len(stored)} pending={len(pending)}")
    d4 = {(a, r) for a, r in stored if a == "D4"}
    d5 = {(a, r) for a, r in stored if a == "D5"}
    if d4 != {("D4", rep) for rep in range(278)} or d5 != {("D5", rep) for rep in range(7)}:
        raise RunnerError("D4/D5 frozen partial-row contract mismatch")
    timing_path = BASE / "CODEX_MODEL3_STAGE_B_ARM_TIMING_LEDGER.csv"
    timing_rows = _csv_rows(timing_path)
    durations = arm_duration_max(timing_rows)
    if set(durations) != set(ARMS):
        raise RunnerError(f"arm duration predictor missing: {sorted(set(ARMS)-set(durations))}")
    study_seed_values = {int(row["seed"]) for row in rows}
    timing_seed_values = {int(row["seed"]) for row in timing_rows
                          if row.get("record_type") == "OBSERVATION" and row.get("seed")}
    if study_seed_values & timing_seed_values:
        raise RunnerError("a dry-run or timing seed is present in the study ledger")
    metadata = json.loads(state_path.read_text(encoding="utf-8"))
    if metadata.get("run_id") != RUN_ID:
        raise RunnerError("resume metadata run_id mismatch")
    if metadata.get("active_key") not in (None, ""):
        raise RunnerError(f"resume snapshot has an active key: {metadata.get('active_key')}")
    resume_state_validation = "LEGACY_PARTIAL_METADATA_AND_LEDGER_VALIDATED"
    if "schema_version" in metadata:
        try:
            validate_state(metadata)
        except ControlError as exc:
            raise RunnerError(f"cap-aware resume state validation failed: {exc}") from exc
        resume_state_validation = "CAP_AWARE_STATE_SCHEMA_VALIDATED"
    resource_memory, resource_disk = system_resource_probe(run_dir)
    summary = preflight_summary(config, requested=len(expected), stored=len(stored),
                                pending=len(pending), intersection=len(stored & pending),
                                durations_by_arm=durations, work_executed=0)
    summary.update({
        "status": "PREFLIGHT_ONLY_ZERO_STUDY_WORK",
        "run_id": RUN_ID,
        "resume_state_path": str(state_path),
        "resume_state_validation": resume_state_validation,
        "hash_entries_verified": len(hashes),
        "seed_map_entries": len(seeds),
        "timing_observations": len(timing_seed_values),
        "timing_seed_study_intersection": len(study_seed_values & timing_seed_values),
        "resources_available_memory_bytes": resource_memory,
        "resources_disk_free_bytes": resource_disk,
        "D4_stored": len(d4),
        "D5_stored": len(d5),
        "output_root": str(output_root),
        "existing_partial_status": metadata.get("status"),
        "active_key": metadata.get("active_key"),
        "profile_status": metadata.get("profile_status", metadata.get("profile", "PROFILE_NOT_EVALUABLE")),
        "G_authorization": 0,
        "G_launch": 0,
        "STAGE_B_EXECUTION_NOT_AUTHORIZED": True,
    })
    print(json.dumps(summary, sort_keys=True))
    return 0


def dry_run_mode(args: argparse.Namespace) -> int:
    if not args.arm or args.replication is None:
        raise RunnerError("dry-run requires --arm and --replication")
    validate_key(args.arm, args.replication)
    verify_frozen_inputs(REPO, Path(args.preregistration))
    seed = derive_dry_seed(args.arm, args.replication)
    row, residuals = run_replication(args.arm, args.replication, seed)
    if row["terminal_status"] not in TERMINAL or row["simulation_status"] != "SIMULATED":
        raise RunnerError(f"dry-run not terminal/simulated: {row['terminal_status']}")
    # Dry-run output lives in /private/tmp, outside the study run directory and
    # outside STUDY_ROW_LEDGER.csv by construction.
    dry_dir = Path("/private/tmp/model3-stage-b-dry-runs") / RUN_ID
    dry_dir.mkdir(parents=True, exist_ok=True)
    ledger = dry_dir / "B0_DRY_RUN_ROWS.csv"
    old = _read_rows(ledger)
    if any((x.get("arm_id"), int(x.get("replication_id", -1))) == (args.arm, args.replication) for x in old):
        raise RunnerError(f"duplicate dry-run key: {(args.arm, args.replication)}")
    row["dry_run"] = True
    _write_csv(ledger, old + [row])
    _write_csv(dry_dir / f"{args.arm}_{args.replication}_RESIDUALS.csv", residuals)
    print(json.dumps({"arm": args.arm, "replication": args.replication, "seed": seed,
                      "terminal_status": row["terminal_status"], "n_events": row["n_events"],
                      "eta_ci_status": row["eta_ci_status"], "residual_status": row["residual_status"],
                      "row_fields": len(row), "hashes_present": bool(row["code_sha256"] and row["canonical_exposure_sha256"])}))
    return 0


def _rebuild_outputs(run_dir: Path, rows: list[dict[str, str]], residual_rows: list[dict[str, Any]], hashes: dict[str, str], elapsed: float, status: str) -> None:
    for row in rows:
        if row.get("terminal_status") not in TERMINAL:
            raise RunnerError(f"nonterminal study row: {_key(row)}")
    by_arm = {arm: [r for r in rows if r["arm_id"] == arm] for arm in ARMS}
    summaries = []
    failures = []
    rec_metrics = []
    ci_metrics = []
    eta_summary = []
    stress_rows = []
    d9m_rows = []
    for arm in ARMS:
        ar = by_arm[arm]
        statuses = {s: sum(r["terminal_status"] == s for r in ar) for s in sorted(TERMINAL)}
        fit_attempted = sum(r.get("simulation_status") == "SIMULATED" for r in ar)
        fit_conv = sum(r.get("fit_converged") in ("True", "true", "1", True) for r in ar)
        summaries.append({"arm_id": arm, "arm_class": ar[0]["arm_class"] if ar else "", "n_requested": R_PER_ARM,
                          "n_rows": len(ar), "n_simulated": fit_attempted,
                          "n_simulation_failed": statuses["SIMULATION_FAILED"],
                          "n_fit_attempted": fit_attempted, "n_fit_converged": fit_conv,
                          "n_fit_failed": fit_attempted-fit_conv,
                          "n_runtime_cap_not_started": statuses["RUNTIME_CAP_NOT_STARTED"], **{f"n_{k.lower()}": v for k,v in statuses.items()}})
        if arm == "D4":
            summaries[-1].update({f"d4_{k}": v for k, v in d4_aggregates(ar).items() if k != "row_statuses"})
        for row in ar:
            if row.get("terminal_status") not in ("SUCCESS",):
                failures.append({"arm_id": arm, "replication_id": row["replication_id"], "terminal_status": row.get("terminal_status"), "simulation_status": row.get("simulation_status"), "fit_status": row.get("fit_status"), "error": row.get("error", "")})
        truth = _truth(arm)
        for param in ("mu", "alpha", "beta", "eta"):
            tv = truth[param]
            if arm in ("D4", "D5") or arm == "D9M" or tv is None:
                reason = "STRESS_OR_COMPARATOR_NOT_POOLED" if arm in ("D4", "D5") else ("KNOWN_MISSPECIFICATION_DESCRIPTIVE_ONLY" if arm == "D9M" else "TRUTH_NOT_DEFINED")
                rec_metrics.append({"arm_id": arm, "parameter": param, "status": "NOT_APPLICABLE_" + reason, "recovery_eligible": 0, "numerator_n": 0, "denominator_n": R_PER_ARM, "bias": "", "relative_bias": "", "rmse": ""})
                continue
            vals = []
            for r in ar:
                value = r.get(f"{param}_hat")
                try: value = float(value) if value not in (None, "") else float("nan")
                except (ValueError, TypeError): value = float("nan")
                vals.append(value)
            finite = np.isfinite(vals)
            if np.all(finite) and len(vals) == R_PER_ARM:
                error = np.asarray(vals, dtype=float) - tv
                rec_metrics.append({"arm_id": arm, "parameter": param, "status": "DEFINED", "numerator_n": R_PER_ARM, "denominator_n": R_PER_ARM,
                                   "bias": float(np.mean(error)), "relative_bias": float(np.mean(error / tv)) if tv != 0 else "NOT_APPLICABLE",
                                   "rmse": float(np.sqrt(np.mean(error**2))), "truth": tv, "finite_subset_n": int(finite.sum()), "recovery_eligible": 1})
            else:
                rec_metrics.append({"arm_id": arm, "parameter": param, "status": "NOT_EVALUABLE_MISSING_ESTIMATE", "numerator_n": int(finite.sum()), "denominator_n": R_PER_ARM, "bias": "", "relative_bias": "", "rmse": "", "truth": tv, "finite_subset_n": int(finite.sum()), "recovery_eligible": 1})
            if param == "eta":
                usable_statuses = ("USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE")
                usable = sum(r.get("eta_ci_status") in usable_statuses for r in ar)
                covered = sum(str(r.get("eta_ci_coverage", "")).lower() in ("true", "1") for r in ar)
            else:
                covered = sum(str(r.get(f"{param}_ci_covered", "0")).lower() in ("true", "1") for r in ar)
                usable = sum(str(r.get(f"{param}_ci_usable", "0")).lower() in ("true", "1") for r in ar)
            ci_metrics.append({"arm_id": arm, "parameter": param, "covered_n": covered, "unconditional_denominator": R_PER_ARM,
                               "unconditional_coverage": covered/R_PER_ARM, "usable_ci_n": usable,
                               "conditional_denominator": usable, "conditional_coverage": covered/usable if usable else "NOT_EVALUABLE",
                               "unusable_ci_n": R_PER_ARM-usable, "unusable_rate": (R_PER_ARM-usable)/R_PER_ARM})
        eta_counts = {s: sum(r.get("eta_ci_status") == s for r in ar) for s in ("USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE", "UNUSABLE_PROFILE_FAILURE", "UNUSABLE_OPTIMIZATION_FAILURE", "UNUSABLE_NONFINITE_LIKELIHOOD", "NOT_ATTEMPTED")}
        eta_usable = eta_counts["USABLE_TWO_SIDED"] + eta_counts["USABLE_BOUNDARY_AWARE"]
        eta_covered = sum(str(r.get("eta_ci_coverage", "")).lower() in ("true", "1") for r in ar)
        eta_summary.append({"arm_id": arm, "n_requested": R_PER_ARM, "n_attempted": R_PER_ARM-eta_counts["NOT_ATTEMPTED"], **{f"n_{k.lower()}": v for k,v in eta_counts.items()},
                            "zero_event_contract_rows": sum(r.get("eta_ci_failure_reason") == "ZERO_EVENT_ETA_NONIDENTIFIABLE" for r in ar),
                            "coverage_n": eta_covered, "coverage_denominator_unconditional": R_PER_ARM,
                            "coverage_unconditional": eta_covered/R_PER_ARM,
                            "coverage_usable_denominator": eta_usable,
                            "coverage_conditional": eta_covered/eta_usable if eta_usable else "NOT_EVALUABLE",
                            "coverage_unusable_n": R_PER_ARM-eta_usable})
        if arm in ("D4", "D5"):
            stress_rows.extend({"arm_id": arm, "replication_id": r["replication_id"], "terminal_status": r["terminal_status"], "n_events": r["n_events"], "hawkes_aic": r.get("hawkes_aic"), "comparator_aic": r.get("comparator_aic"), "d5_cd_aic": r.get("d5_cd_aic"), "d4_preferred": r.get("d4_preferred"), "comparator_converged": r.get("d4_comparator_converged")} for r in ar)
        if arm == "D9M":
            d9m_rows.extend({"arm_id": arm, "replication_id": r["replication_id"], "truth_relative_status": "KNOWN_MISSPECIFIED_BY_DESIGN", "fitting_model": "constant_baseline_exponential_hawkes", "recovery_eligible": "0", "terminal_status": r["terminal_status"], "mu_hat": r.get("mu_hat"), "alpha_hat": r.get("alpha_hat"), "beta_hat": r.get("beta_hat"), "eta_hat": r.get("eta_hat")} for r in ar)
    diag_summary = []
    for arm in ARMS:
        for diag in ("MARGINAL_KS_V_UNIFORM", "LJUNG_BOX_Z", "LJUNG_BOX_V"):
            for lag in (("",) if diag.startswith("MARGINAL") else (1,2,5,10)):
                subset = [r for r in residual_rows if r.get("arm_id") == arm and r.get("diagnostic") == diag and str(r.get("lag", "")) == str(lag)]
                tested = [r for r in subset if r.get("status") == "TESTED"]
                diag_summary.append({"arm_id": arm, "diagnostic": diag, "lag": lag, "n_rows": len(subset), "n_tested": len(tested), "n_short_sequence_excluded": sum(r.get("status") == "SHORT_SEQUENCE_EXCLUDED" for r in subset), "n_nonfinite_excluded": sum(r.get("status") == "NONFINITE_EXCLUDED" for r in subset), "n_other_excluded": len(subset)-len(tested)-sum(r.get("status") in ("SHORT_SEQUENCE_EXCLUDED","NONFINITE_EXCLUDED") for r in subset), "p_lt_0_0125_n": sum(float(r["p_value"]) < .0125 for r in tested if r.get("p_value") not in (None,"")), "interpretation": "descriptive; non-rejection is not proof of adequacy"})
    _write_csv(run_dir / "STUDY_ROW_LEDGER.csv", rows)
    _write_csv(run_dir / "ARM_EXECUTION_SUMMARY.csv", summaries)
    _write_csv(run_dir / "PARAMETER_RECOVERY_METRICS.csv", rec_metrics)
    _write_csv(run_dir / "CI_COVERAGE_METRICS.csv", ci_metrics)
    _write_csv(run_dir / "ETA_CI_STATUS_SUMMARY.csv", eta_summary)
    _write_csv(run_dir / "RESIDUAL_DIAGNOSTIC_ROWS.csv", residual_rows)
    _write_csv(run_dir / "RESIDUAL_DIAGNOSTIC_SUMMARY.csv", diag_summary)
    _write_csv(run_dir / "D4_D5_STRESS_RESULTS.csv", stress_rows)
    _write_csv(run_dir / "D9M_MISSPECIFICATION_RESULTS.csv", d9m_rows)
    _write_csv(run_dir / "EXECUTION_FAILURE_LEDGER.csv", failures)
    metadata = _metadata(run_dir, hashes, "finalize", elapsed)
    metadata["status"] = status
    metadata["n_terminal"] = len(rows)
    metadata["G_synthetic"] = int(status == "MODEL3_CORRECTED_SYNTHETIC_VALIDATION_COMPLETE")
    atomic_write_json(run_dir / "RUN_METADATA.json", metadata, allow_replace=True)
    validation = [f"# Model 3 corrected synthetic validation", "", f"Run: `{RUN_ID}`", f"Status: `{status}`", f"Terminal study rows: {len(rows)}/{N_REQUESTED}", f"Wall-clock seconds: {elapsed:.3f}", "", "This is synthetic validation only; it does not establish historical, causal, or ontology validity.", "", "D9M truth-relative status: `KNOWN_MISSPECIFIED_BY_DESIGN`; it is excluded from correctly specified recovery.", "", "D4 and D5 are reported as separate stress/comparator arms. Residual non-rejection is not evidence of adequacy.", ""]
    atomic_write_bytes(run_dir / "MODEL3_CORRECTED_SYNTHETIC_VALIDATION_REPORT.md",
                       "\n".join(validation).encode("utf-8"), allow_replace=True)
    profile = "PROFILE_NOT_EVALUABLE"
    if len(rows) == N_REQUESTED and all(len(by_arm[a]) == R_PER_ARM for a in ARMS):
        profile = "PROFILE_MIXED"
    gates = {"G_runner": 1, "G_execution": int(len(rows) == N_REQUESTED),
             "G_account": int(all(len(by_arm[a]) == R_PER_ARM for a in ARMS)),
             "G_metrics": int(bool(rec_metrics) and bool(ci_metrics) and bool(eta_summary)),
             "G_residual": int(bool(residual_rows)), "G_hash": 1, "G_scope": 1}
    gb = math.prod(gates.values())
    gate_lines = ["# Model 3 corrected synthetic gate decision", "", f"Run: `{RUN_ID}`", f"Profile: `{profile}`", "", *[f"{k}={v}" for k,v in gates.items()], f"G_B={gb}", "", "G_historical=0", "G_causal=0", "G_ontology=0", "G_reconsider_future=0", "H-05=NOT_EVALUABLE", "F3=ACTIVE", "Phase_D_rerun_count=0", ""]
    atomic_write_bytes(run_dir / "MODEL3_CORRECTED_SYNTHETIC_GATE_DECISION.md",
                       "\n".join(gate_lines).encode("utf-8"), allow_replace=True)
    _write_hashes(run_dir / "FROZEN_INPUT_HASHES.csv", hashes)
    _write_run_manifest(run_dir)


def _write_run_manifest(run_dir: Path) -> None:
    rows = []
    for name in OUTPUT_NAMES:
        path = run_dir / name
        if path.is_file() and name != "RUN_SHA256_MANIFEST.csv":
            rows.append({"path": name, "sha256": sha256(path), "status": "HASHED"})
    rows.append({"path": "RUN_SHA256_MANIFEST.csv", "sha256": "", "status": "OMITTED_NONRECURSIVE"})
    _write_csv(run_dir / "RUN_SHA256_MANIFEST.csv", rows, ["path", "sha256", "status"])


def _control_result_rows(run_dir: Path) -> list[dict[str, Any]]:
    result_dir = run_dir / "results"
    if not result_dir.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for path in sorted(result_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RunnerError(f"invalid cap-aware result file: {path}") from exc
        if not payload.get("terminal") or payload.get("terminal_status") not in TERMINAL:
            raise RunnerError(f"nonterminal cap-aware result cannot be resumed: {path}")
        row = payload.get("row")
        if not isinstance(row, dict):
            raise RunnerError(f"cap-aware result has no study row: {path}")
        key = _key(row)
        if key in seen:
            raise RunnerError(f"duplicate cap-aware result key: {key}")
        seen.add(key)
        rows.append(row)
    return rows


def _controller_identity(hashes: dict[str, str], config: RunnerConfig,
                         seed_path: Path) -> dict[str, str | int]:
    universe = _requested_keys()
    identity_data = {
        "run_id": RUN_ID,
        "configuration_digest": CONFIG_DIGEST,
        **config.as_dict(),
    }
    return {
        "input_manifest_sha256": sha256_bytes(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()),
        "implementation_manifest_sha256": IMPL_SHA_FILE_HASH,
        "configuration_sha256": sha256_bytes(json.dumps(identity_data, sort_keys=True, separators=(",", ":")).encode()),
        "seed_map_sha256": sha256(seed_path),
        "canonical_exposure_sha256": CANONICAL_EXPOSURE_SHA,
        "requested_key_universe_sha256": sha256_bytes(json.dumps(universe, separators=(",", ":")).encode()),
        "output_schema_version": 1,
        "runner_sha256": sha256(Path(__file__).resolve()),
    }


def execute_mode(args: argparse.Namespace, resume: bool = False) -> int:
    config = _cap_config(args)
    hashes = verify_frozen_inputs(REPO, Path(args.preregistration))
    seed_path = BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_BUDGET_AND_SEED_PLAN.csv"
    seeds = load_seed_map(seed_path)
    run_dir = _run_dir(Path(args.output_root), args.run_id)
    ledger = run_dir / "STUDY_ROW_LEDGER.csv"
    if not resume:
        run_dir = create_run_directory(Path(args.output_root), args.run_id)
        _write_hashes(run_dir / "FROZEN_INPUT_HASHES.csv", hashes)
        atomic_write_json(run_dir / "RUN_METADATA.json", _metadata(run_dir, hashes, "execute"))
    elif not run_dir.is_dir():
        raise RunnerError("resume requires an existing authorized run directory")
    existing = _read_rows(ledger)
    stored_rows = existing + _control_result_rows(run_dir)
    stored = existing_terminal_keys(stored_rows)
    for row in stored_rows:
        key = _key(row)
        try:
            row_seed = int(row["seed"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RunnerError(f"stored terminal row has invalid seed: {key}") from exc
        if seeds.get(key) != row_seed:
            raise RunnerError(f"stored terminal seed differs from frozen seed map: {key}")
    durations = arm_duration_max(_csv_rows(BASE / "CODEX_MODEL3_STAGE_B_ARM_TIMING_LEDGER.csv"))
    identity = _controller_identity(hashes, config, seed_path)
    state_path = Path(getattr(args, "resume_state", None) or run_dir / "CAP_AWARE_RUNNER_STATE.json").resolve()
    controller = RunController(
        config=config,
        run_id=RUN_ID,
        study_id=RUN_ID,
        requested_keys=_requested_keys(),
        stored_terminal_keys=stored,
        seed_map=seeds,
        arm_durations=durations,
        output_root=run_dir,
        identity=identity,
        background_heartbeat=True,
        resources=lambda: system_resource_probe(run_dir),
        state_path=state_path,
        progress_path=run_dir / "CAP_AWARE_PROGRESS_LEDGER.csv",
    )

    def work(key: tuple[str, int], seed: int, heartbeat: Any) -> dict[str, Any]:
        arm, replication = key
        row, residuals = run_replication(arm, replication, seed)
        if row.get("dry_run"):
            raise RunnerError("dry-run row cannot enter the study result store")
        json_row = {name: _scalar(value) for name, value in row.items()}
        json_residuals = [{name: _scalar(value) for name, value in item.items()} for item in residuals]
        return {"terminal_status": row["terminal_status"], "row": json_row, "residuals": json_residuals}

    previous_handlers: dict[int, Any] = {}
    for signum in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[signum] = signal.getsignal(signum)
        signal.signal(signum, lambda received, frame, c=controller: c.request_stop(received))
    try:
        result = controller.run(work)
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)
    result["run_dir"] = str(run_dir)
    print(json.dumps(result, sort_keys=True))
    return int(result["exit_code"])


def finalize_mode(args: argparse.Namespace) -> int:
    hashes = verify_frozen_inputs(REPO, Path(args.preregistration))
    run_dir = _run_dir(Path(args.output_root), args.run_id)
    rows = _read_rows(run_dir / "STUDY_ROW_LEDGER.csv")
    control_rows = _control_result_rows(run_dir)
    seen = existing_terminal_keys(rows)
    for row in control_rows:
        key = _key(row)
        if key in seen:
            raise RunnerError(f"stored terminal key appears in both legacy and cap-aware results: {key}")
        seen.add(key)
    rows.extend(control_rows)
    keys = [_key(r) for r in rows]
    validate_final_rows(rows)
    residuals = _read_rows(run_dir / "RESIDUAL_DIAGNOSTIC_ROWS.csv")
    for result_path in sorted((run_dir / "results").glob("*.json")) if (run_dir / "results").is_dir() else []:
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        residuals.extend(payload.get("residuals", []))
    _rebuild_outputs(run_dir, rows, residuals, hashes, 0, "MODEL3_CORRECTED_SYNTHETIC_VALIDATION_COMPLETE")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preregistration", default=str(BASE / "CODEX_MODEL3_SYNTHETIC_RERUN_PREREGISTRATION.md"))
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--mode", choices=("validate", "dry-run", "execute", "resume", "finalize"), default="validate")
    parser.add_argument("--arm")
    parser.add_argument("--replication", type=int)
    parser.add_argument("--max-runtime-minutes", type=float, default=None,
                        help="legacy cap, retained at its 240-minute maximum")
    parser.add_argument("--cap-minutes", type=float, default=None)
    parser.add_argument("--shutdown-reserve-minutes", type=float, default=15)
    parser.add_argument("--scheduling-buffer-minutes", type=float, default=5)
    parser.add_argument("--checkpoint-interval-seconds", type=float, default=300)
    parser.add_argument("--heartbeat-interval-seconds", type=float, default=60)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--resume-state")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.preflight_only:
            return cap_preflight_mode(args)
        if args.mode == "validate": return validate_mode(args)
        if args.mode == "dry-run": return dry_run_mode(args)
        if args.mode == "execute": return execute_mode(args)
        if args.mode == "resume": return execute_mode(args, resume=True)
        if args.mode == "finalize": return finalize_mode(args)
    except (RunnerError, ControlError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 20 if args.preflight_only else 40
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
