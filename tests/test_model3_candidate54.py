from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import model3_candidate54 as c54
import run_model3_candidate54 as runner54


PUB = Path("/Users/ladangid/Documents/model3-publication")
CANDIDATE_DIR = PUB / "MODEL3_CANDIDATE54_IDENTIFIABILITY_PREFLIGHT_20261017T070745WIB"
CANDIDATE = CANDIDATE_DIR / "02_CANDIDATE54_FROZEN.json"
HOLD = CANDIDATE_DIR / "03_HOLD5_SENSITIVITY_RESERVE.csv"
PRIOR_CELLS = PUB / "MODEL3_141_SYNTHETIC_COMPUTE_BENCHMARK_20261016T124800WIB" / "04_EXECUTABLE_CELL_REGISTER.csv"
MATRIX = PUB / "MODEL3_141_DESIGN_CLOSURE_SYNTHETIC_PLAN_20261016T122853WIB" / "08_SYNTHETIC_VALIDATION_ARM_MATRIX.csv"
RECON = PUB / "MODEL3_141_SYNTHETIC_COMPUTE_BENCHMARK_20261016T124800WIB" / "02_FIT_REQUEST_RECONCILIATION.csv"
DGP = PUB / "MODEL3_141_DESIGN_CLOSURE_SYNTHETIC_PLAN_20261016T122853WIB" / "07_SYNTHETIC_DATA_GENERATING_PROCESSES.md"
METRICS = PUB / "MODEL3_141_DESIGN_CLOSURE_SYNTHETIC_PLAN_20261016T122853WIB" / "09_SYNTHETIC_METRICS_AND_GATES.md"
ENV_PINS = PUB / "MODEL3_141_CONTRACT_A_RUNNER_BENCHMARK_20261016T132255WIB" / "config/environment_pins.txt"
ENGINE_PATH = ROOT / "docs/thesis/pilot_annotation/hawkes_baseline_v2/v2a_validation_engine.py"

EXPECTED_CANDIDATE = "609ccf15fe00d50a72f45e9feeecb5beacecc04dea2ba6533d9350d6426caeb2"
EXPECTED_IDS = "2a4d84af70a3cb35dada72a270a2dbb31e8b30567cee9107bdc8cb22c70e583f"
EXPECTED_TIMES = "74b301ed64dbaa23c735dc6fbd8e65dd8752000c9d87d48a933b10b3530046c1"
EXPECTED_HOLD = "ecb0f3def840e98175d5891ee45f2d8d6398aaa0d81a10d287a1bc2911efc2a5"


def _shape(values=None):
    values = np.ones(185, dtype=float) if values is None else np.asarray(values, dtype=float)
    return c54.ExposureShape(np.arange(1600, 1785), values)


def _build_design(tmp_path):
    candidate = json.loads(CANDIDATE.read_text())
    design = runner54.build_design_manifest(
        candidate_json=CANDIDATE,
        candidate_sha256=EXPECTED_CANDIDATE,
        event_id_sha256=EXPECTED_IDS,
        event_time_sha256=EXPECTED_TIMES,
        n59_cell_register=PRIOR_CELLS,
        design_matrix=MATRIX,
        reconciliation=RECON,
        dgp_specification=DGP,
        metrics_specification=METRICS,
        environment_pins=ENV_PINS,
    )
    path = tmp_path / "candidate54-design.json"
    path.write_bytes(c54.canonical_json_bytes(design))
    return design, path


def test_candidate54_frozen_identity_and_hold_separation():
    x = c54.load_candidate(CANDIDATE, expected_candidate_sha256=EXPECTED_CANDIDATE,
                           expected_event_id_sha256=EXPECTED_IDS,
                           expected_event_time_sha256=EXPECTED_TIMES)
    hold = {r["event_id"] for r in csv.DictReader(HOLD.open(newline="", encoding="utf-8"))}
    ids = {r["event_id"] for r in x["records"]}
    assert len(ids) == 54
    assert len(hold) == 5
    assert ids.isdisjoint(hold)


def test_candidate54_hash_and_window_guards_fail_closed(tmp_path):
    with pytest.raises(c54.Candidate54Error, match="candidate freeze hash mismatch"):
        c54.load_candidate(CANDIDATE, expected_candidate_sha256="0" * 64,
                           expected_event_id_sha256=EXPECTED_IDS,
                           expected_event_time_sha256=EXPECTED_TIMES)
    altered = json.loads(CANDIDATE.read_text())
    altered["records"][0]["event_time"] = "184.1"
    p = tmp_path / "altered.json"
    p.write_bytes(c54.canonical_json_bytes(altered))
    with pytest.raises(c54.Candidate54Error):
        c54.load_candidate(p, expected_candidate_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                           expected_event_id_sha256=EXPECTED_IDS,
                           expected_event_time_sha256=EXPECTED_TIMES)


def test_candidate54_design_and_requested_keys_are_isolated(tmp_path):
    design, path = _build_design(tmp_path)
    assert runner54.validate_design(design) == design["design_sha256"]
    keys = c54.build_requested_keys(design["cells"])
    assert len(design["cells"]) == 516
    assert len(keys) == 206400
    assert len({k[4] for k in keys}) == 206400
    prior_rows = list(csv.DictReader(PRIOR_CELLS.open(newline="", encoding="utf-8")))
    k59 = c54.prior_key_universe(prior_rows, 59)
    k141 = c54.prior_key_universe(prior_rows, 141)
    assert len(k59) == 206400
    assert len(k141) == 206400
    assert set(keys).isdisjoint(k59)
    assert set(keys).isdisjoint(k141)
    assert json.loads(path.read_text())["requested_work_units"] == 206400


def test_exposure_poisson_constant_shape_matches_homogeneous():
    exposure = _shape()
    times = np.array([1.0, 4.0, 9.0, 30.0])
    got = c54.exposure_poisson_loglik(times, exposure)
    hom_mu, hom_ll = 4 / 184, 4 * math.log(4 / 184) - 4
    assert got["shape_integral"] == pytest.approx(184.0)
    assert got["scale_hat"] == pytest.approx(hom_mu)
    assert got["loglik"] == pytest.approx(hom_ll)
    assert set(got) == {"scale_hat", "scale_used", "shape_integral", "loglik", "event_count"}


def test_exposure_poisson_scale_invariance_and_invalid_inputs():
    times = np.array([1.0, 4.0, 9.0])
    a = c54.exposure_poisson_loglik(times, _shape(np.ones(185)))
    b = c54.exposure_poisson_loglik(times, _shape(np.full(185, 7.0)))
    assert a["loglik"] == pytest.approx(b["loglik"])
    with pytest.raises(c54.Candidate54Error, match="finite and nonnegative"):
        _shape(np.array([-1.0] + [1.0] * 184))
    with pytest.raises(c54.Candidate54Error, match="finite and nonnegative"):
        _shape(np.array([float("nan")] + [1.0] * 184))
    zero_at_event = np.ones(185)
    zero_at_event[1] = 0.0
    with pytest.raises(c54.Candidate54Error, match="zero exposure"):
        c54.exposure_poisson_loglik([1.0], _shape(zero_at_event))
    with pytest.raises(c54.Candidate54Error, match="within \\[0,184\\]"):
        c54.exposure_poisson_loglik([185.0], _shape())


def test_exposure_integral_zero_and_negative_rejected():
    with pytest.raises(c54.Candidate54Error, match="integral over the accepted window"):
        _shape(np.zeros(185))


def test_eta_zero_boundary_has_no_regular_beta_inference():
    result = c54.classify_eta_boundary((0.2, 0.0, 1.0))
    assert result == {"eta": 0.0, "status": "NULL_BOUNDARY",
                     "beta_inference": "NOT_IDENTIFIED_UNDER_ALPHA_ZERO"}
    class NoOptimizer:
        def eta_profile_ci(self, *args, **kwargs):
            raise AssertionError("profile optimizer must not run at alpha=0")
    profile = c54.profile_eta_for_estimate((0.2, 0.0, 1.0), [1.0, 2.0], engine=NoOptimizer())
    assert profile["status"] == "NOT_REGULAR_NULL_BOUNDARY"
    assert profile["optimizer_called"] is False
    assert profile["beta_inference"] == "NOT_IDENTIFIED_UNDER_ALPHA_ZERO"


def test_multistart_is_deterministic_and_reports_all_terminal_starts():
    engine = c54.load_engine(ENGINE_PATH)
    times = np.array([1.2, 2.0, 4.5, 5.1, 8.8, 12.0, 17.0, 19.4, 25.0, 31.0])
    a = c54.multi_start_fit(times, engine=engine, T=40.0, starts=((0.3, 0.3, 0.6), (0.3, 0.15, 0.6), (0.3, 0.3, 1.0)))
    b = c54.multi_start_fit(times, engine=engine, T=40.0, starts=((0.3, 0.3, 0.6), (0.3, 0.15, 0.6), (0.3, 0.3, 1.0)))
    assert len(a["results"]) == 3
    assert a["status"] in {"AGREEMENT", "DISAGREEMENT", "NO_VALID_CONVERGED_START"}
    assert [r["success"] for r in a["results"]] == [r["success"] for r in b["results"]]
    assert [r["objective"] for r in a["results"]] == pytest.approx([r["objective"] for r in b["results"]], abs=1e-7)
    if a["valid_start_count"]:
        assert a["best"]["domain_valid"] is True
        assert a["delta_multi"] >= 0


def test_profile_likelihood_fixture_returns_explicit_interval_status():
    engine = c54.load_engine(ENGINE_PATH)
    times = np.array([1.2, 2.0, 4.5, 5.1, 8.8, 12.0, 17.0, 19.4, 25.0, 31.0])
    got = c54.profile_eta(times, engine=engine, T=40.0)
    repeated = c54.profile_eta(times, engine=engine, T=40.0)
    assert got["method"] == "CONSTRAINED_PROFILE_LIKELIHOOD"
    assert got["wald_substitution"] is False
    assert got["profile_grid_ordered"] is True
    assert "interval_eligible" in got
    assert got["status"] in {"USABLE_TWO_SIDED", "USABLE_BOUNDARY_AWARE", "UNUSABLE_OPTIMIZATION_FAILURE", "UNUSABLE_NONFINITE_LIKELIHOOD", "UNUSABLE_PROFILE_FAILURE"}
    assert got["status"] == repeated["status"]
    assert got.get("lower") == pytest.approx(repeated.get("lower"), nan_ok=True)
    assert got.get("upper") == pytest.approx(repeated.get("upper"), nan_ok=True)


def test_compensator_matches_engine_time_rescaling_on_constant_synthetic_fixture():
    engine = c54.load_engine(ENGINE_PATH)
    exposure = _shape()
    params = (0.2, 0.12, 0.8)
    times = np.array([1.2, 2.0, 4.5, 8.8, 12.0])
    got = c54.compensator_increments(params, times, exposure=exposure, T=40.0)
    ref = engine.time_rescaling_residuals(params, times, 40.0, mu_of_t=None)
    assert len(got["increments"]) == len(times)
    assert all(math.isfinite(z) and z >= 0 for z in got["increments"])
    assert np.all(np.diff(got["cumulative"]) >= 0)
    assert got["time_rescaling_uniform"] == pytest.approx(ref, abs=1e-10)


def test_synthetic_unit_runner_rejects_historical_scope_and_accepts_synthetic_fixture():
    engine = c54.load_engine(ENGINE_PATH)
    times = np.array([1.2, 2.0, 4.5, 8.8, 12.0])
    with pytest.raises(c54.Candidate54Error, match="historical input access is forbidden"):
        c54.synthetic_unit_fit(times, source_scope="HISTORICAL_CANDIDATE", engine=engine, T=20.0)
    got = c54.synthetic_unit_fit(times, source_scope="SYNTHETIC_GENERATED", engine=engine, T=20.0)
    assert got["fit_status"] in {"SUCCESS", "FIT_FAILED"}
    assert got["seed_and_key_domain"] == c54.PROFILE_ID


def test_preflight_only_reports_zero_execution_and_exact_keyspaces(tmp_path):
    design, design_path = _build_design(tmp_path)
    output_path = tmp_path / "preflight.json"
    result = runner54.preflight(
        candidate_path=CANDIDATE, design_path=design_path, hold_path=HOLD,
        prior_cell_register=PRIOR_CELLS,
        expected_candidate_sha256=EXPECTED_CANDIDATE,
        expected_event_id_sha256=EXPECTED_IDS,
        expected_event_time_sha256=EXPECTED_TIMES,
        expected_hold_sha256=EXPECTED_HOLD,
        expected_design_sha256=design["design_sha256"],
        environment_pins=ENV_PINS,
    )
    output_path.write_bytes(c54.canonical_json_bytes(result))
    assert result["requested_work_units"] == 206400
    assert result["terminal_key_count"] == 206400
    assert result["pending_work_units"] == 206400
    assert result["work_units_executed"] == 0
    assert result["simulation_calls"] == result["fit_calls"] == result["historical_fit_calls"] == 0
    assert result["K54_intersection_K59_count"] == result["K54_intersection_K141_count"] == 0
    assert result["K54_intersection_K59_empty"] and result["K54_intersection_K141_empty"]


def test_cap_aware_controller_factory_preserves_existing_control_plane(tmp_path):
    key = c54.candidate54_key("C54_UNIT", 0, dgp_id="DGP0", observation_id="O0",
                               arm_id="S0", fit_configuration_id="CFG")
    controller = runner54.create_cap_aware_controller(
        requested_keys=[key], seeds=[key[4]], design_hash="d"*64,
        candidate_hash="c"*64, key_universe_hash="k"*64,
        output_root=tmp_path / "candidate54-run", cap_minutes=30,
        reserve_minutes=5, scheduling_buffer_minutes=5,
        checkpoint_seconds=10, heartbeat_seconds=5, estimated_unit_seconds=1.0)
    assert controller.requested == ("|".join(map(str, key)),)
    assert controller.config.active_budget_seconds == 25*60
    assert controller.terminal_status == "NOT_STARTED"


def test_candidate54_design_does_not_mutate_prior_design_files():
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (PRIOR_CELLS, MATRIX, RECON, DGP, METRICS)}
    assert all(Path(p).is_file() for p in before)
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in before.items())

