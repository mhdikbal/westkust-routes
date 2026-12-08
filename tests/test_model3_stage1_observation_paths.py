import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from model3_stage1_observation_paths import (
    ObservationPathError,
    apply_observation_path,
    validate_stage1_authorization,
    validate_stage1_request_keys,
)


LATENT = [1.0, 4.25, 10.5, 21.75, 90.0, 183.0]
CLASSES = [
    "DAY_EXACT", "MONTH_EXACT_DAY_UNKNOWN", "YEAR_EXACT_MONTH_DAY_UNKNOWN",
    "BOUNDED_INTERVAL", "UNRESOLVED_DATE", "CONFLICTING_DATES",
]
WIDTHS = [0, 12, 365, 20, 0, 0]


@pytest.mark.parametrize("observation", ["O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7"])
def test_all_o1_o7_paths_are_deterministic_fixture_only(observation):
    kwargs = {"seed": 1234}
    if observation in {"O3", "O4", "O7"}:
        kwargs["interval_widths_days"] = [12, 12, 365, 20, 7, 2] if observation == "O3" else WIDTHS
    if observation in {"O4", "O7"}:
        kwargs["precision_classes"] = CLASSES
    if observation == "O5":
        kwargs["tie_groups"] = 2
    if observation == "O6":
        kwargs["parent_ids"] = ["p1", "p1", "p2", "p3", "p3", "p4"]
    first = apply_observation_path(LATENT, observation, **kwargs)
    second = apply_observation_path(LATENT, observation, **kwargs)
    assert first == second
    assert first.attempted_denominator == len(LATENT)
    assert first.eligible_denominator == sum(first.included_for_fit)
    assert first.diagnostic_only is (observation == "O6")
    assert observation in {"O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7"}


def test_o5_seed_controls_tie_selection():
    a = apply_observation_path(LATENT, "O5", seed=2, tie_groups=2)
    b = apply_observation_path(LATENT, "O5", seed=3, tie_groups=2)
    assert a.time_start != b.time_start
    assert sum(a.time_start[i] == a.time_start[j] for i in range(6) for j in range(i + 1, 6)) == 2


def test_o4_and_o7_fail_closed_without_explicit_precision_contract():
    with pytest.raises(ObservationPathError):
        apply_observation_path(LATENT, "O4", seed=1)
    with pytest.raises(ObservationPathError):
        apply_observation_path(LATENT, "O7", seed=1)


def test_o7_retains_attempted_denominator_and_31_day_eligibility():
    result = apply_observation_path(LATENT, "O7", seed=1,
                                   precision_classes=CLASSES,
                                   interval_widths_days=WIDTHS)
    assert result.attempted_denominator == 6
    assert result.eligible_denominator == 3
    assert result.included_for_fit == (True, True, False, True, False, False)


def test_authorization_is_bound_to_exact_stage1_manifest(tmp_path):
    manifest = tmp_path / "stage1.csv"
    with manifest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["key_string"])
        writer.writeheader()
        for i in range(12900):
            writer.writerow({"key_string": f"K{i}"})
    import hashlib
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    auth = tmp_path / "authorization.json"
    auth.write_text(json.dumps({"decision": "AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY",
                                "stage1_manifest_sha256": digest,
                                "G_researcher_stage1": 1}), encoding="utf-8")
    assert validate_stage1_authorization(str(manifest), digest, str(auth))["key_count"] == 12900
    auth.write_text(json.dumps({"decision": "AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY",
                                "stage1_manifest_sha256": "wrong",
                                "G_researcher_stage1": 1}), encoding="utf-8")
    with pytest.raises(ObservationPathError):
        validate_stage1_authorization(str(manifest), digest, str(auth))


def test_key_validation_rejects_outside_and_duplicate_requests(tmp_path):
    import hashlib
    manifest = tmp_path / "stage1.csv"
    with manifest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["key_string"])
        writer.writeheader()
        writer.writerows({"key_string": f"K{i}"} for i in range(12900))
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert validate_stage1_request_keys(["K0", "K1"], str(manifest), digest)["accepted"]
    with pytest.raises(ObservationPathError):
        validate_stage1_request_keys(["K0", "OUTSIDE"], str(manifest), digest)
    with pytest.raises(ObservationPathError):
        validate_stage1_request_keys(["K0", "K0"], str(manifest), digest)
