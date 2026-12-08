"""Deterministic contract tests; they do not call an optimizer or simulator."""
import importlib.util
import hashlib
import json
import math
import builtins
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SOURCE = Path(__file__).parents[1] / "docs/thesis/colab/model3_hawkes_kaskade_event.py"
SPEC = importlib.util.spec_from_file_location("model3_legacy_hawkes", SOURCE)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


class HawkesContractTests(unittest.TestCase):
    def test_fixture_matches_hand_calculated_likelihood(self):
        mu, alpha, beta = 0.5, 0.2, 1.0
        times, start, end = [0.0, 1.0], 0.0, 2.0
        expected = math.log(mu) + math.log(mu + alpha * math.exp(-1))
        expected -= mu * (end - start)
        expected -= alpha / beta * ((1 - math.exp(-beta * (end-times[0]))) + (1 - math.exp(-beta * (end-times[1]))))
        self.assertAlmostEqual(MODEL.hawkes_log_likelihood((mu, alpha, beta), times, start, end), expected, places=13)

    def test_left_and_right_observation_boundaries(self):
        self.assertTrue(math.isfinite(MODEL.hawkes_log_likelihood((0.5, 0.0, 1.0), [0.0, 2.0], 0.0, 2.0)))

    def test_tied_times_are_rejected_without_order_contract(self):
        with self.assertRaisesRegex(ValueError, "ties require"):
            MODEL.validate_observations(["a", "b"], [1.0, 1.0], 0.0, 2.0)

    def test_empty_event_vector_is_rejected(self):
        with self.assertRaises(ValueError):
            MODEL.validate_observations([], [], 0.0, 2.0)

    def test_zero_duration_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive duration"):
            MODEL.validate_observations(["a"], [1.0], 1.0, 1.0)

    def test_event_outside_explicit_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            MODEL.validate_observations(["a"], [2.1], 0.0, 2.0)

    def test_nonfinite_event_times_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                MODEL.validate_observations(["a"], [value], 0.0, 2.0)

    def test_decay_underflow_is_explicit_zero(self):
        self.assertEqual(MODEL._decay(1.0, 1000.0), 0.0)

    def test_negative_decay_lag_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            MODEL._decay(1.0, -0.1)

    def test_invalid_parameter_domains_are_rejected(self):
        for params in ((0, 0, 1), (1, -1, 1), (1, 1, 0), (float("nan"), 0, 1), (1, float("inf"), 1)):
            with self.subTest(params=params), self.assertRaises(ValueError):
                MODEL.hawkes_log_likelihood(params, [0.5], 0.0, 1.0)

    def test_subcritical_contract_checks_branching_mass(self):
        with self.assertRaisesRegex(ValueError, "alpha/beta"):
            MODEL.validate_parameters(0.5, 2.0, 1.0, require_subcritical=True)
        self.assertEqual(MODEL.validate_parameters(0.5, 0.5, 1.0, require_subcritical=True), (0.5, 0.5, 1.0))

    def test_only_exact_day_dates_can_enter_point_time_fit(self):
        with self.assertRaisesRegex(ValueError, "EXACT_DAY"):
            MODEL.validate_observations(["a"], [0.5], 0.0, 1.0, ["YEAR_ONLY"])

    def test_resume_requires_matching_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "result.json").write_text('{"status":"SUCCESS"}')
            (out / "manifest.json").write_text('{"result_sha256":"bad"}')
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                MODEL.verify_resume(out)

    def test_resume_with_valid_manifest_returns_verified_result(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            result = out / "result.json"
            result.write_text('{"status":"SUCCESS"}')
            digest = hashlib.sha256(result.read_bytes()).hexdigest()
            (out / "manifest.json").write_text(json.dumps({"result_sha256": digest}))
            self.assertEqual(MODEL.verify_resume(out), result)

    def test_atomic_json_emits_valid_json(self):
        with tempfile.TemporaryDirectory() as d:
            result = Path(d) / "nested" / "payload.json"
            MODEL._atomic_json(result, {"value": 3})
            self.assertEqual(json.loads(result.read_text()), {"value": 3})
            self.assertEqual(list(result.parent.iterdir()), [result])

    def test_checkpoint_mode_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "unsupported"):
                MODEL.run(Path("missing.csv"), Path("missing.json"), Path(d) / "out", checkpoint=True)

    def test_legacy_year_only_input_is_rejected_before_estimation(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            source = d / "legacy.csv"
            source.write_text("year,event_date_raw,title\n1663,1663,example\n")
            config = d / "config.json"
            config.write_text(json.dumps({
                "observation_start": 0, "observation_end": 2,
                "mu_bounds": [0.01, 5], "alpha_bounds": [0, 5],
                "beta_bounds": [0.01, 5], "initial": [0.5, 0.2, 1],
                "require_subcritical": True, "seed": 17,
                "null_calibration": "NOT_CALIBRATED",
            }))
            with self.assertRaisesRegex(ValueError, "requires columns"):
                MODEL.run(source, config, d / "out")
            self.assertFalse((d / "out").exists())

    def test_missing_optimizer_dependency_fails_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            source = d / "exact.csv"
            source.write_text("canonical_event_id,event_time,date_precision,episode_id\na,0.5,EXACT_DAY,NONE\n")
            config = d / "config.json"
            config.write_text(json.dumps({
                "observation_start": 0, "observation_end": 2,
                "mu_bounds": [0.01, 5], "alpha_bounds": [0, 5],
                "beta_bounds": [0.01, 5], "initial": [0.5, 0.2, 1],
                "require_subcritical": True, "seed": 17,
                "null_calibration": "NOT_CALIBRATED",
            }))
            real_import = builtins.__import__
            def no_scipy(name, *args, **kwargs):
                if name.startswith("scipy"):
                    raise ImportError("fixture dependency unavailable")
                return real_import(name, *args, **kwargs)
            with patch("builtins.__import__", side_effect=no_scipy):
                with self.assertRaisesRegex(RuntimeError, "SciPy is required"):
                    MODEL.run(source, config, d / "out")
            self.assertFalse((d / "out").exists())

    def test_invalid_runner_exit_is_nonzero(self):
        with self.assertRaises(SystemExit) as raised:
            MODEL.main(["--input", "missing.csv", "--config", "missing.json", "--output-dir", "unused"])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
