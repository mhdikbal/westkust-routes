"""Fail-closed synthetic observation transforms for Candidate-54 fixtures.

This module consumes synthetic latent times only.  It never reads historical
records and never calls an estimator.  A separate Stage-1 executor must bind
these transformed observations to the frozen fit contract and explicit
reauthorization.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import numpy as np


OBSERVATION_IDS = frozenset({"O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7"})
PRECISION_CLASSES = (
    "DAY_EXACT", "MONTH_EXACT_DAY_UNKNOWN", "YEAR_EXACT_MONTH_DAY_UNKNOWN",
    "BOUNDED_INTERVAL", "SEQUENCE_ONLY", "RELATIVE_DATE",
    "CONFLICTING_DATES", "UNRESOLVED_DATE",
)


class ObservationPathError(ValueError):
    """An observation path cannot be applied under its frozen contract."""


@dataclass(frozen=True)
class ObservationResult:
    observation_id: str
    time_start: tuple[float | None, ...]
    time_end: tuple[float | None, ...]
    precision_class: tuple[str, ...]
    included_for_fit: tuple[bool, ...]
    attempted_denominator: int
    eligible_denominator: int
    diagnostic_only: bool = False


def _times(values: Sequence[float], t0: float, t1: float) -> np.ndarray:
    t = np.asarray(values, dtype=float)
    if t.ndim != 1 or not t.size or not np.isfinite(t).all():
        raise ObservationPathError("synthetic latent times must be a nonempty finite vector")
    if np.any((t < t0) | (t > t1)) or (t.size > 1 and np.any(np.diff(t) < 0)):
        raise ObservationPathError("synthetic latent times must be ordered within the frozen window")
    return t


def _year_bounds(t: float, t0: float, t1: float) -> tuple[float, float]:
    lo = max(t0, float(math.floor(t)))
    hi = min(t1, float(math.floor(t)) + 1.0)
    return lo, hi


def apply_observation_path(
    latent_times: Sequence[float], observation_id: str, *, seed: int,
    t0: float = 0.0, t1: float = 184.0,
    precision_classes: Sequence[str] | None = None,
    interval_widths_days: Sequence[float] | None = None,
    parent_ids: Sequence[str] | None = None,
    tie_groups: int | None = None,
) -> ObservationResult:
    """Apply a frozen synthetic observation path; no history or fitting.

    O4 requires an explicit frozen class vector.  O3 requires explicit
    source-design interval widths.  O5 requires its design-specific tie count;
    the frozen specification only defines counts for N=59 and N=141, so callers
    must pass a count rather than this function inventing one.
    """
    if observation_id not in OBSERVATION_IDS:
        raise ObservationPathError(f"unknown observation path: {observation_id}")
    t = _times(latent_times, t0, t1)
    n = len(t)
    starts: list[float | None] = [float(x) for x in t]
    ends: list[float | None] = [float(x) for x in t]
    classes = ["DAY_EXACT"] * n
    included = [True] * n
    diagnostic_only = False

    if observation_id == "O0":
        pass
    elif observation_id == "O1":
        for i, x in enumerate(t):
            year = math.floor(float(x))
            month = min(11, int((float(x) - year) * 12.0))
            starts[i] = max(t0, year + month / 12.0)
            ends[i] = min(t1, year + (month + 1) / 12.0)
            classes[i] = "MONTH_EXACT_DAY_UNKNOWN"
    elif observation_id == "O2":
        for i, x in enumerate(t):
            starts[i], ends[i] = _year_bounds(float(x), t0, t1)
            classes[i] = "YEAR_EXACT_MONTH_DAY_UNKNOWN"
    elif observation_id == "O3":
        if interval_widths_days is None or len(interval_widths_days) != n:
            raise ObservationPathError("O3 requires one frozen interval-width margin per synthetic event")
        widths = np.asarray(interval_widths_days, dtype=float)
        if not np.isfinite(widths).all() or np.any(widths <= 0):
            raise ObservationPathError("O3 interval widths must be finite and positive")
        for i, (x, width_days) in enumerate(zip(t, widths)):
            half_width_years = float(width_days) / (2.0 * 365.2425)
            starts[i] = max(t0, float(x) - half_width_years)
            ends[i] = min(t1, float(x) + half_width_years)
            classes[i] = "BOUNDED_INTERVAL"
    elif observation_id == "O4":
        if precision_classes is None or len(precision_classes) != n:
            raise ObservationPathError("O4 requires an explicit design-frozen precision-class vector")
        classes = list(precision_classes)
        if any(c not in PRECISION_CLASSES for c in classes):
            raise ObservationPathError("O4 contains an unknown precision class")
        widths = None
        if interval_widths_days is not None:
            if len(interval_widths_days) != n:
                raise ObservationPathError("O4 width vector length mismatch")
            widths = np.asarray(interval_widths_days, dtype=float)
        for i, (x, cls) in enumerate(zip(t, classes)):
            if cls == "DAY_EXACT":
                starts[i] = ends[i] = float(x)
            elif cls == "MONTH_EXACT_DAY_UNKNOWN":
                year = math.floor(float(x)); month = min(11, int((float(x) - year) * 12.0))
                starts[i] = max(t0, year + month / 12.0)
                ends[i] = min(t1, year + (month + 1) / 12.0)
            elif cls == "YEAR_EXACT_MONTH_DAY_UNKNOWN":
                starts[i], ends[i] = _year_bounds(float(x), t0, t1)
            elif cls == "BOUNDED_INTERVAL":
                if widths is None or not math.isfinite(float(widths[i])) or widths[i] <= 0:
                    raise ObservationPathError("O4 bounded rows require finite positive frozen width margins")
                half = float(widths[i]) / (2.0 * 365.2425)
                starts[i] = max(t0, float(x) - half); ends[i] = min(t1, float(x) + half)
            else:
                starts[i] = ends[i] = None
                included[i] = False
    elif observation_id == "O5":
        if tie_groups is None:
            raise ObservationPathError("O5 requires the frozen tie-group count for its event-count target")
        if tie_groups < 0 or tie_groups * 2 > n:
            raise ObservationPathError("O5 tie-group count is outside the valid range")
        rng = np.random.Generator(np.random.PCG64(int(seed)))
        order = rng.permutation(n)
        for g in range(tie_groups):
            i, j = int(order[2 * g]), int(order[2 * g + 1])
            shared = (float(t[i]) + float(t[j])) / 2.0
            starts[i] = ends[i] = shared; starts[j] = ends[j] = shared
    elif observation_id == "O6":
        if parent_ids is None or len(parent_ids) != n:
            raise ObservationPathError("O6 requires frozen synthetic parent-size metadata")
        diagnostic_only = True
        included = [False] * n
    elif observation_id == "O7":
        if precision_classes is None or len(precision_classes) != n:
            raise ObservationPathError("O7 requires an explicit synthetic precision-class vector")
        if interval_widths_days is None or len(interval_widths_days) != n:
            raise ObservationPathError("O7 requires explicit interval widths for the 31-day rule")
        classes = list(precision_classes)
        widths = np.asarray(interval_widths_days, dtype=float)
        if not np.isfinite(widths).all() or np.any(widths < 0):
            raise ObservationPathError("O7 interval widths must be finite and nonnegative")
        for i, cls in enumerate(classes):
            included[i] = cls in {"DAY_EXACT", "MONTH_EXACT_DAY_UNKNOWN"} or (
                cls == "BOUNDED_INTERVAL" and widths[i] <= 31.0
            )
            if not included[i]:
                starts[i] = ends[i] = None
            elif cls == "MONTH_EXACT_DAY_UNKNOWN":
                year = math.floor(float(t[i])); month = min(11, int((float(t[i]) - year) * 12.0))
                starts[i] = max(t0, year + month / 12.0)
                ends[i] = min(t1, year + (month + 1) / 12.0)
            elif cls == "BOUNDED_INTERVAL":
                half = float(widths[i]) / (2.0 * 365.2425)
                starts[i] = max(t0, float(t[i]) - half); ends[i] = min(t1, float(t[i]) + half)
    return ObservationResult(
        observation_id, tuple(starts), tuple(ends), tuple(classes), tuple(included),
        attempted_denominator=n, eligible_denominator=sum(included),
        diagnostic_only=diagnostic_only,
    )


def validate_stage1_authorization(manifest_path: str, expected_sha256: str,
                                  authorization_path: str) -> dict:
    """Validate a future explicit reauthorization without launching work."""
    import csv
    import hashlib
    import json
    from pathlib import Path

    manifest = Path(manifest_path)
    if not manifest.is_file() or hashlib.sha256(manifest.read_bytes()).hexdigest() != expected_sha256:
        raise ObservationPathError("Stage-1 manifest identity mismatch")
    with manifest.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    keys = [r.get("key_string", "") for r in rows]
    if len(rows) != 12900 or len(set(keys)) != 12900 or any(not k for k in keys):
        raise ObservationPathError("Stage-1 manifest must contain exactly 12,900 unique keys")
    auth_path = Path(authorization_path)
    try:
        auth = json.loads(auth_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ObservationPathError("explicit Stage-1 reauthorization file is missing or invalid") from exc
    if (auth.get("decision") != "AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY"
            or auth.get("stage1_manifest_sha256") != expected_sha256
            or auth.get("G_researcher_stage1") != 1):
        raise ObservationPathError("Stage-1 authorization does not bind the exact manifest")
    return {"manifest_sha256": expected_sha256, "key_count": len(keys), "authorized": True}


def validate_stage1_request_keys(requested_keys: Sequence[str], manifest_path: str,
                                 expected_sha256: str) -> dict:
    """Reject duplicates and any request outside the frozen Stage-1 key set."""
    import csv
    import hashlib
    from pathlib import Path

    path = Path(manifest_path)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha256:
        raise ObservationPathError("Stage-1 manifest identity mismatch")
    with path.open(newline="", encoding="utf-8-sig") as stream:
        allowed = {row.get("key_string", "") for row in csv.DictReader(stream)}
    proposed = list(requested_keys)
    if len(proposed) != len(set(proposed)):
        raise ObservationPathError("duplicate Stage-1 request key")
    outside = sorted(set(proposed) - allowed)
    if outside:
        raise ObservationPathError(f"request key outside exact Stage-1 manifest: {outside[0]}")
    return {"requested": len(proposed), "allowed": len(allowed), "outside_count": 0,
            "duplicate_count": 0, "accepted": True}
