"""Candidate-54 synthetic-only qualification helpers.

This additive module does not load historical data into a fitting function.
The frozen candidate is read only by the zero-work preflight. Synthetic unit
execution accepts only an in-memory synthetic event vector and a namespaced
Candidate-54 design key.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np


PROFILE_ID = "MODEL3_CANDIDATE54_SYNTHETIC_V1"
CANDIDATE_PROFILE = "CANDIDATE54"
ESTIMATOR_VERSION = "PROSPECTIVE_C1_NM_1.0"
N_CANDIDATE = 54
T0 = 0.0
T1 = 184.0
TIME_UNIT = "tropical_year"
TIME_ORIGIN = "1600-01-01T00:00:00"
DAYS_PER_YEAR = 365.2425
CANONICAL_EXPOSURE_SHA256 = "c0f9cfc5c5bcb19dc66db9ae37656ef303705c030021774d7d9bf24b0bc8144b"
MULTISTART_DELTA_TOL = 1e-6  # frozen C1 fatol


class Candidate54Error(ValueError):
    """Fail-closed Candidate-54 contract or input error."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def canonical_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def load_engine(engine_path: str | Path):
    path = Path(engine_path).resolve()
    spec = importlib.util.spec_from_file_location("model3_candidate54_engine", path)
    if spec is None or spec.loader is None:
        raise Candidate54Error(f"cannot load frozen engine: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ordered_hash(values: Sequence[str]) -> str:
    return sha256_bytes(("\n".join(values) + "\n").encode("utf-8"))


def load_candidate(path: str | Path, *, expected_candidate_sha256: str,
                   expected_event_id_sha256: str, expected_event_time_sha256: str) -> dict[str, Any]:
    candidate_path = Path(path)
    raw = candidate_path.read_bytes()
    if sha256_bytes(raw) != expected_candidate_sha256:
        raise Candidate54Error("candidate freeze hash mismatch")
    candidate = json.loads(raw)
    records = candidate.get("records")
    if candidate.get("candidate_denominator") != N_CANDIDATE or not isinstance(records, list) or len(records) != N_CANDIDATE:
        raise Candidate54Error("Candidate-54 record count mismatch")
    ids = [r.get("event_id", "") for r in records]
    time_text = [r.get("event_time", "") for r in records]
    if any(not x for x in ids) or len(set(ids)) != N_CANDIDATE:
        raise Candidate54Error("Candidate-54 event IDs must be complete and unique")
    times = np.asarray([float(x) for x in time_text], dtype=float)
    if not np.all(np.isfinite(times)) or np.any((times < T0) | (times > T1)) or np.any(np.diff(times) <= 0):
        raise Candidate54Error("candidate times must be finite, strictly increasing, and within [0,184]")
    if len(set(time_text)) != N_CANDIDATE:
        raise Candidate54Error("Candidate-54 exact event times must be unique")
    if ordered_hash(ids) != expected_event_id_sha256:
        raise Candidate54Error("ordered event-ID hash mismatch")
    if ordered_hash(time_text) != expected_event_time_sha256:
        raise Candidate54Error("ordered event-time hash mismatch")
    if set(ids) & set(candidate.get("hold_ids_excluded", [])):
        raise Candidate54Error("HOLD reserve overlaps canonical candidate")
    return candidate


@dataclass(frozen=True)
class ExposureShape:
    years: np.ndarray
    normalized_values: np.ndarray
    window_start: float = T0
    window_end: float = T1

    def __post_init__(self) -> None:
        years = np.asarray(self.years, dtype=int)
        values = np.asarray(self.normalized_values, dtype=float)
        if years.ndim != 1 or values.ndim != 1 or years.size != 185 or values.size != 185:
            raise Candidate54Error("exposure requires exactly 185 one-dimensional annual entries")
        if not np.array_equal(years, np.arange(1600, 1785, dtype=int)):
            raise Candidate54Error("exposure years must be ordered 1600..1784")
        if not np.all(np.isfinite(values)) or np.any(values < 0):
            raise Candidate54Error("exposure values must be finite and nonnegative")
        if not (math.isfinite(self.window_start) and math.isfinite(self.window_end)
                and self.window_start == T0 and self.window_end == T1):
            raise Candidate54Error("exposure window must match the accepted [0,184] contract")
        if self.integral(self.window_start, self.window_end) <= 0:
            raise Candidate54Error("exposure integral over the accepted window must be positive")

    def at(self, times: float | Sequence[float] | np.ndarray) -> np.ndarray:
        t = np.asarray(times, dtype=float)
        if not np.all(np.isfinite(t)) or np.any((t < self.window_start) | (t > self.window_end)):
            raise Candidate54Error("exposure lookup outside accepted window")
        y = np.floor(1600.0 + t).astype(int)
        y = np.clip(y, 1600, 1784)
        return self.normalized_values[y - 1600]

    def integral(self, start: float, end: float) -> float:
        if not (math.isfinite(start) and math.isfinite(end)
                and self.window_start <= start <= end <= self.window_end):
            raise Candidate54Error("exposure integration bounds outside accepted window")
        if start == end:
            return 0.0
        total = 0.0
        cursor = float(start)
        while cursor < end:
            year_index = min(int(math.floor(cursor)), 183)
            edge = min(float(year_index + 1), float(end))
            if edge <= cursor:
                raise Candidate54Error("exposure integration failed to advance")
            total += float(self.normalized_values[year_index]) * (edge - cursor)
            cursor = edge
        if not math.isfinite(total) or total < 0:
            raise Candidate54Error("exposure integral must be finite and nonnegative")
        return total


def exposure_from_csv(path: str | Path, *, expected_sha256: str = CANONICAL_EXPOSURE_SHA256) -> ExposureShape:
    p = Path(path)
    actual = sha256_file(p)
    if actual != expected_sha256:
        raise Candidate54Error("canonical exposure SHA-256 mismatch")
    with p.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"year", "cd_documents_all_accepted"}.issubset(reader.fieldnames):
            raise Candidate54Error("canonical exposure schema mismatch")
        rows = list(reader)
    if len(rows) != 185:
        raise Candidate54Error("canonical exposure requires 185 annual rows")
    years = np.asarray([int(r["year"]) for r in rows], dtype=int)
    raw = np.asarray([float(r["cd_documents_all_accepted"]) for r in rows], dtype=float)
    if not np.all(np.isfinite(raw)) or np.any(raw < 0) or float(raw.mean()) <= 0:
        raise Candidate54Error("canonical exposure values invalid")
    # Preserve the accepted normalization: arithmetic mean over the 185 frozen rows.
    return ExposureShape(years, raw / float(raw.mean()))


def exposure_poisson_loglik(times: Sequence[float], exposure: ExposureShape,
                            *, scale: float | None = None) -> dict[str, float]:
    t = np.asarray(times, dtype=float)
    if t.ndim != 1 or not np.all(np.isfinite(t)) or np.any((t < T0) | (t > T1)):
        raise Candidate54Error("Poisson comparator times must be finite and within [0,184]")
    if t.size > 1 and np.any(np.diff(t) <= 0):
        raise Candidate54Error("Poisson comparator times must be strictly increasing")
    w_events = np.asarray(exposure.at(t), dtype=float)
    if t.size and np.any(w_events <= 0):
        raise Candidate54Error("zero exposure at an observed event is incompatible")
    w_integral = exposure.integral(T0, T1)
    if not math.isfinite(w_integral) or w_integral <= 0:
        raise Candidate54Error("exposure integral must be positive and finite")
    estimate = float(t.size / w_integral)
    c = estimate if scale is None else float(scale)
    if not math.isfinite(c) or c <= 0:
        raise Candidate54Error("comparator scale must be positive and finite")
    if t.size:
        ll = float(np.log(c * w_events).sum() - c * w_integral)
    else:
        ll = float(-c * w_integral)
    if not math.isfinite(ll):
        raise Candidate54Error("exposure comparator likelihood is nonfinite")
    return {"scale_hat": estimate, "scale_used": c, "shape_integral": w_integral,
            "loglik": ll, "event_count": int(t.size)}


def candidate54_key(cell_id: str, replicate_id: int, *, dgp_id: str,
                    observation_id: str, arm_id: str,
                    fit_configuration_id: str) -> tuple[str, str, str, int, int, str]:
    if not cell_id or replicate_id < 0:
        raise Candidate54Error("invalid Candidate-54 cell or replicate")
    identity = (PROFILE_ID, CANDIDATE_PROFILE, cell_id, dgp_id, observation_id,
                arm_id, str(replicate_id), fit_configuration_id, ESTIMATOR_VERSION)
    seed_digest = hashlib.sha256("|".join(identity).encode("utf-8")).digest()
    seed = int.from_bytes(seed_digest[:8], "big", signed=False)
    return (PROFILE_ID, CANDIDATE_PROFILE, cell_id, int(replicate_id), seed, ESTIMATOR_VERSION)


def build_requested_keys(cells: Sequence[Mapping[str, Any]]) -> list[tuple[str, str, str, int, int, str]]:
    keys = []
    for cell in cells:
        n_rep = int(cell["outer_replicates"])
        for rep in range(n_rep):
            keys.append(candidate54_key(str(cell["cell_id"]), rep,
                                        dgp_id=str(cell["dgp_id"]),
                                        observation_id=str(cell["observation_id"]),
                                        arm_id=str(cell["synthetic_arm_id"]),
                                        fit_configuration_id=str(cell["fit_configuration_id"])))
    if len(set(keys)) != len(keys):
        raise Candidate54Error("duplicate Candidate-54 requested key")
    seeds = [key[4] for key in keys]
    if len(set(seeds)) != len(seeds):
        raise Candidate54Error("Candidate-54 deterministic seed collision")
    return keys


def prior_key_universe(rows: Iterable[Mapping[str, str]], event_count: int) -> set[tuple[str, str, str, int, int, str]]:
    profile = f"CANDIDATE{event_count}"
    result = set()
    for row in rows:
        if int(row["event_count_target"]) != event_count:
            continue
        n_rep = int(row["outer_replicates"])
        for rep in range(n_rep):
            token = (f"20261016|{row['dgp_id']}|{event_count}|{row['observation_mechanism_id']}|"
                     f"{row['synthetic_arm_id']}|{rep}")
            seed = int.from_bytes(hashlib.sha256(token.encode()).digest()[:8], "big") % (2**32 - 1)
            result.add(("MODEL3_141_SHARED_DESIGN", profile, row["executable_cell_id"], rep,
                        seed, row["fit_configuration_id"]))
    return result


def classify_eta_boundary(params: Sequence[float]) -> dict[str, Any]:
    mu, alpha, beta = (float(x) for x in params)
    if not (math.isfinite(mu) and math.isfinite(alpha) and math.isfinite(beta)):
        return {"eta": None, "status": "NONFINITE_PARAMETERS", "beta_inference": "NOT_EVALUABLE"}
    if mu <= 0 or alpha < 0 or beta <= 0 or alpha >= beta:
        return {"eta": None, "status": "PARAMETER_DOMAIN_VIOLATION", "beta_inference": "NOT_EVALUABLE"}
    eta = alpha / beta
    if alpha == 0.0:
        return {"eta": 0.0, "status": "NULL_BOUNDARY", "beta_inference": "NOT_IDENTIFIED_UNDER_ALPHA_ZERO"}
    return {"eta": eta, "status": "INTERIOR_OR_UPPER_BOUNDARY_CHECK_REQUIRED",
            "beta_inference": "PROFILE_AND_INFORMATION_DIAGNOSTICS_REQUIRED"}


def profile_eta(times: Sequence[float], *, engine: Any, T: float = T1,
                exposure_shape=None) -> dict[str, Any]:
    t = np.asarray(times, dtype=float)
    if t.size == 0:
        return {"status": "NOT_ELIGIBLE_ZERO_EVENTS", "ci_status": "NOT_EVALUABLE",
                "reason": "NO_EVENTS", "wald_substitution": False}
    result = engine.eta_profile_ci(t, T, confidence_level=0.95,
                                   mu_shape=exposure_shape, requested=True)
    result = dict(result)
    result["wald_substitution"] = False
    result["profile_grid_ordered"] = True
    result["interval_eligible"] = result.get("status") in {"USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE"}
    if not result["interval_eligible"]:
        result["interval_ineligibility_reason"] = result.get("failure_reason") or result.get("status")
    return result


def profile_eta_for_estimate(params: Sequence[float], times: Sequence[float], *,
                             engine: Any, T: float = T1,
                             exposure_shape=None) -> dict[str, Any]:
    boundary=classify_eta_boundary(params)
    if boundary["status"] == "NULL_BOUNDARY":
        return {"method":"CONSTRAINED_PROFILE_LIKELIHOOD",
                "status":"NOT_REGULAR_NULL_BOUNDARY",
                "estimate":0.0,"lower":0.0,"upper":None,
                "ci_status":"NOT_EVALUABLE","interval_eligible":False,
                "interval_ineligibility_reason":"ETA_ZERO_ALPHA_BETA_NOT_IDENTIFIED",
                "beta_inference":"NOT_IDENTIFIED_UNDER_ALPHA_ZERO",
                "wald_substitution":False,"optimizer_called":False}
    if boundary["status"] == "PARAMETER_DOMAIN_VIOLATION":
        return {"method":"CONSTRAINED_PROFILE_LIKELIHOOD",
                "status":"PARAMETER_DOMAIN_VIOLATION","ci_status":"NOT_EVALUABLE",
                "interval_eligible":False,"interval_ineligibility_reason":"PARAMETER_DOMAIN_VIOLATION",
                "wald_substitution":False,"optimizer_called":False}
    result=profile_eta(times,engine=engine,T=T,exposure_shape=exposure_shape)
    result["optimizer_called"]=True
    return result


def multi_start_fit(times: Sequence[float], *, engine: Any, T: float = T1,
                    exposure_shape=None,
                    starts: Sequence[Sequence[float]] = ((0.3, 0.3, 0.6), (0.3, 0.15, 0.6), (0.3, 0.3, 1.0)),
                    agreement_tolerance: float = MULTISTART_DELTA_TOL) -> dict[str, Any]:
    if len(starts) < 3:
        raise Candidate54Error("multi-start diagnostic requires at least three deterministic starts")
    if not math.isfinite(agreement_tolerance) or agreement_tolerance <= 0:
        raise Candidate54Error("multi-start likelihood tolerance must be positive and finite")
    results = []
    for index, start in enumerate(starts):
        if len(start) != 3:
            raise Candidate54Error("each multi-start vector must contain mu, alpha, beta")
        mu, alpha, beta = map(float, start)
        if not (mu > 0 and alpha >= 0 and beta > 0 and alpha < beta):
            raise Candidate54Error(f"multi-start vector {index} violates C1 parameter domain")
        fit = engine.fit_hawkes(np.asarray(times, dtype=float), T,
                                mu_of_t=exposure_shape, x0=(mu, alpha, beta))
        pars = tuple(float(x) for x in fit.x)
        finite = bool(np.all(np.isfinite(pars)) and math.isfinite(float(fit.fun)))
        domain = bool(finite and pars[0] > 0 and pars[1] >= 0 and pars[2] > 0 and pars[1] < pars[2])
        results.append({"start_index": index, "start": list(map(float, start)),
                        "success": bool(fit.success), "message": str(fit.message),
                        "objective": float(fit.fun) if math.isfinite(float(fit.fun)) else None,
                        "loglik": -float(fit.fun) if math.isfinite(float(fit.fun)) else None,
                        "parameters": list(pars), "finite": finite, "domain_valid": domain,
                        "iterations": int(getattr(fit, "nit", 0)),
                        "function_evaluations": int(getattr(fit, "nfev", 0))})
    valid = [r for r in results if r["success"] and r["finite"] and r["domain_valid"]]
    if not valid:
        return {"status": "NO_VALID_CONVERGED_START", "agreement_tolerance": agreement_tolerance,
                "valid_start_count": 0, "results": results, "best": None}
    best = max(valid, key=lambda r: r["loglik"])
    delta = max(r["loglik"] for r in valid) - min(r["loglik"] for r in valid)
    return {"status": "AGREEMENT" if delta <= agreement_tolerance else "DISAGREEMENT",
            "agreement_tolerance": agreement_tolerance, "delta_multi": delta,
            "valid_start_count": len(valid), "results": results, "best": best}


def compensator_increments(params: Sequence[float], times: Sequence[float], *,
                           exposure: ExposureShape, T: float = T1) -> dict[str, Any]:
    mu, alpha, beta = map(float, params)
    t = np.asarray(times, dtype=float)
    if not (math.isfinite(mu) and math.isfinite(alpha) and math.isfinite(beta)
            and mu > 0 and alpha >= 0 and beta > 0 and alpha < beta):
        raise Candidate54Error("compensator parameters violate C1 domain")
    if t.ndim != 1 or not np.all(np.isfinite(t)) or np.any((t < T0) | (t > T)) or (t.size > 1 and np.any(np.diff(t) <= 0)):
        raise Candidate54Error("compensator times must be finite, ordered, unique, and in [0,T]")
    increments=[]
    previous=0.0
    prior=[]
    for ti in t:
        baseline=mu*exposure.integral(previous,float(ti))
        excitation=0.0
        for tj in prior:
            excitation += (alpha/beta)*(math.exp(-beta*(previous-tj))-math.exp(-beta*(float(ti)-tj)))
        z=baseline+excitation
        if not math.isfinite(z) or z < -1e-12:
            raise Candidate54Error("compensator increments must be finite and nonnegative")
        increments.append(max(0.0,z))
        prior.append(float(ti))
        previous=float(ti)
    cumulative=np.cumsum(increments)
    if cumulative.size and np.any(np.diff(cumulative)<0):
        raise Candidate54Error("compensator must be monotone")
    return {"increments":increments,"cumulative":cumulative.tolist(),
            "time_rescaling_uniform":(1.0-np.exp(-np.asarray(increments))).tolist(),
            "event_count":int(t.size),"first_event_from_T0":True,
            "terminal_tail_included":False}


def qualify_synthetic_diagnostics(times: Sequence[float], params: Sequence[float], *,
                                  engine: Any, exposure: ExposureShape,
                                  T: float = T1) -> dict[str, Any]:
    """Run the diagnostic trio on synthetic fixture data only."""
    multi=multi_start_fit(times,engine=engine,T=T,exposure_shape=exposure.at)
    profile=profile_eta_for_estimate(params,times,engine=engine,T=T,
                                     exposure_shape=exposure.at)
    compensator=compensator_increments(params,times,exposure=exposure,T=T)
    return {"profile_likelihood":profile,"multi_start":multi,
            "compensator":compensator,
            "diagnostic_data_scope":"SYNTHETIC_FIXTURE_ONLY"}


def synthetic_unit_fit(times: Sequence[float], *, source_scope: str,
                       engine: Any, exposure_shape=None, T: float = T1,
                       fit_function=None) -> dict[str, Any]:
    """Fit a small synthetic fixture/unit only; never accepts historical scope."""
    if source_scope != "SYNTHETIC_GENERATED":
        raise Candidate54Error("historical input access is forbidden in Candidate-54 runner")
    fit_callable = fit_function or engine.fit_hawkes
    t=np.asarray(times,dtype=float)
    fit=fit_callable(t,T,mu_of_t=exposure_shape,x0=(0.3,0.3,0.6))
    return {"fit_status":"SUCCESS" if fit.success else "FIT_FAILED",
            "convergence_status":str(fit.message),"parameters":[float(x) for x in fit.x],
            "objective_value":float(fit.fun),"seed_and_key_domain":PROFILE_ID}

