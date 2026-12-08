"""Pure control-plane primitives for the bounded Model 3 runner.

This module deliberately has no imports from the Hawkes implementation.  It
owns only scheduling, state durability, resume identity, and progress events.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence


STATE_SCHEMA_VERSION = 1
OUTPUT_SCHEMA_VERSION = 1
RUNNER_VERSION = "cap-aware-control-v1"
TERMINAL_STATUSES = frozenset({
    "NOT_STARTED", "RUNNING", "STOPPING_CAP_RESERVE", "STOPPING_SIGNAL",
    "STOPPING_NO_SAFE_NEXT_UNIT", "COMPLETED", "PARTIAL_RESUMABLE",
    "FAILED_NONRESUMABLE", "PREFLIGHT_ONLY",
})
RESULT_TERMINAL_STATUSES = frozenset({
    "SUCCESS", "SIMULATION_FAILED", "FIT_FAILED", "NONFINITE_ESTIMATE",
    "CI_UNUSABLE", "RESIDUAL_FAILED", "RUNTIME_CAP_NOT_STARTED",
    "FAILED_TERMINAL",
})
EXIT_CODES = {
    "COMPLETED": 0,
    "PREFLIGHT_ONLY": 0,
    "PREFLIGHT_BLOCKED": 20,
    "STOPPING_CAP_RESERVE": 30,
    "STOPPING_SIGNAL": 31,
    "FAILED_NONRESUMABLE": 40,
    "UNEXPECTED_FAILURE": 50,
}
PROGRESS_FIELDS = (
    "event_id", "run_id", "timestamp_utc", "monotonic_elapsed_seconds",
    "event_type", "key", "stored_terminal_count", "pending_count",
    "active_key", "cap_seconds", "active_budget_seconds",
    "seconds_to_shutdown_reserve", "memory_available_bytes",
    "disk_free_bytes", "state_sha256", "message",
)
EVENT_TYPES = frozenset({
    "PREFLIGHT_PASS", "PREFLIGHT_FAIL", "RUN_START", "HEARTBEAT",
    "KEY_START", "KEY_COMPLETE", "KEY_FAIL", "CHECKPOINT_WRITE",
    "CAP_RESERVE_ENTER", "SIGNAL_RECEIVED", "NO_SAFE_NEXT_UNIT",
    "RUN_COMPLETE", "RUN_PARTIAL_RESUMABLE", "RUN_FAILED_NONRESUMABLE",
})
STATE_REQUIRED = frozenset({
    "schema_version", "run_id", "study_id", "runner_version",
    "started_at_utc", "updated_at_utc", "monotonic_elapsed_seconds",
    "configured_cap_seconds", "shutdown_reserve_seconds",
    "active_budget_seconds", "scheduling_buffer_seconds",
    "heartbeat_interval_seconds", "checkpoint_interval_seconds",
    "input_manifest_sha256", "implementation_manifest_sha256",
    "configuration_sha256", "seed_map_sha256",
    "canonical_exposure_sha256", "requested_key_universe_sha256",
    "stored_terminal_key_count", "pending_key_count", "active_key",
    "active_key_started_at_utc", "completed_this_session",
    "failed_this_session", "last_completed_key", "last_checkpoint_path",
    "stop_reason", "terminal_status",
})
IDENTITY_REQUIRED = frozenset({
    "input_manifest_sha256", "implementation_manifest_sha256",
    "configuration_sha256", "seed_map_sha256",
    "canonical_exposure_sha256", "requested_key_universe_sha256",
})


class ControlError(RuntimeError):
    """A deterministic runner-control or integrity failure."""


@dataclass(frozen=True)
class RunnerConfig:
    cap_seconds: float
    shutdown_reserve_seconds: float
    scheduling_buffer_seconds: float
    checkpoint_interval_seconds: float
    heartbeat_interval_seconds: float

    @classmethod
    def from_minutes(
        cls,
        cap_minutes: float,
        shutdown_reserve_minutes: float = 15,
        scheduling_buffer_minutes: float = 5,
        checkpoint_interval_seconds: float = 300,
        heartbeat_interval_seconds: float = 60,
    ) -> "RunnerConfig":
        values = {
            "cap_minutes": cap_minutes,
            "shutdown_reserve_minutes": shutdown_reserve_minutes,
            "scheduling_buffer_minutes": scheduling_buffer_minutes,
            "checkpoint_interval_seconds": checkpoint_interval_seconds,
            "heartbeat_interval_seconds": heartbeat_interval_seconds,
        }
        for name, value in values.items():
            if isinstance(value, bool):
                raise ControlError(f"{name} must be a finite positive duration")
            try:
                number = float(value)
            except (TypeError, ValueError) as exc:
                raise ControlError(f"{name} must be a finite positive duration") from exc
            if not math.isfinite(number) or number <= 0:
                raise ControlError(f"{name} must be a finite positive duration")
        if float(checkpoint_interval_seconds) > 300:
            raise ControlError("checkpoint interval may not exceed 300 seconds")
        cap = float(cap_minutes) * 60.0
        reserve = float(shutdown_reserve_minutes) * 60.0
        buffer = float(scheduling_buffer_minutes) * 60.0
        if cap <= reserve + buffer:
            raise ControlError("cap must exceed shutdown reserve plus scheduling buffer")
        return cls(cap, reserve, buffer,
                   float(checkpoint_interval_seconds),
                   float(heartbeat_interval_seconds))

    @property
    def active_budget_seconds(self) -> float:
        return self.cap_seconds - self.shutdown_reserve_seconds

    def as_dict(self) -> dict[str, float]:
        return {
            "cap_seconds": self.cap_seconds,
            "shutdown_reserve_seconds": self.shutdown_reserve_seconds,
            "active_budget_seconds": self.active_budget_seconds,
            "scheduling_buffer_seconds": self.scheduling_buffer_seconds,
            "heartbeat_interval_seconds": self.heartbeat_interval_seconds,
            "checkpoint_interval_seconds": self.checkpoint_interval_seconds,
        }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def key_text(key: Any) -> str:
    if isinstance(key, (tuple, list)):
        return "|".join(str(part) for part in key)
    return str(key)


def _protected_components(path: Path) -> list[str]:
    forbidden = ("phase_d", "phase-d", "phased", "historical", "as86",
                 "corpus", "v2a", "v2-a", "v2_a")
    return [part for part in path.parts
            if any(tag in part.casefold().replace(" ", "_") for tag in forbidden)]


def validate_output_root(output_root: Path | str) -> Path:
    root = Path(output_root).expanduser().resolve()
    if _protected_components(root):
        raise ControlError(f"protected output root rejected: {root}")
    return root


def validate_output_path(output_root: Path | str, path: Path | str) -> Path:
    root = validate_output_root(output_root)
    target = Path(path).expanduser().resolve()
    if target != root and root not in target.parents:
        raise ControlError(f"output path outside configured root: {target}")
    relative = target.relative_to(root) if target != root else Path()
    if _protected_components(relative):
        raise ControlError(f"protected output path rejected: {target}")
    return target


def fsync_directory(path: Path) -> bool:
    """Attempt directory durability; return False only where unsupported."""
    flags = getattr(os, "O_DIRECTORY", 0) | os.O_RDONLY
    try:
        fd = os.open(path, flags)
    except OSError:
        return False
    try:
        os.fsync(fd)
        return True
    except OSError as exc:
        if exc.errno in (22, 45, 95):
            return False
        raise
    finally:
        os.close(fd)


def atomic_write_bytes(
    path: Path | str,
    data: bytes,
    *,
    validator: Callable[[Path], None] | None = None,
    allow_replace: bool = False,
    before_replace: Callable[[Path, Path], None] | None = None,
) -> str:
    """Write and validate a same-directory temporary file before atomic rename."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not allow_replace:
        raise ControlError(f"refusing to overwrite existing output: {target}")
    fd, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp",
                                          dir=target.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if validator is not None:
            validator(temporary)
        digest = sha256_bytes(temporary.read_bytes())
        if before_replace is not None:
            before_replace(temporary, target)
        if target.exists() and not allow_replace:
            raise ControlError(f"refusing to overwrite existing output: {target}")
        os.replace(temporary, target)
        fsync_directory(target.parent)
        return digest
    except Exception:
        # Keep a complete or incomplete .tmp as forensic evidence.  It is never
        # scanned as a terminal result and never replaces the previous state.
        raise


def _validate_json_file(path: Path, expected: Mapping[str, Any] | None = None) -> None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ControlError(f"invalid JSON temporary file: {path}") from exc
    if not isinstance(value, dict):
        raise ControlError("serialized state/result must be a JSON object")
    if expected is not None and any(value.get(k) != v for k, v in expected.items()):
        raise ControlError("serialized JSON identity/schema validation failed")


def atomic_write_json(path: Path | str, value: Mapping[str, Any], *,
                      allow_replace: bool = False,
                      before_replace: Callable[[Path, Path], None] | None = None,
                      state: bool = False) -> str:
    payload = canonical_json(dict(value))

    def validate(candidate: Path) -> None:
        _validate_json_file(candidate)
        parsed = json.loads(candidate.read_text(encoding="utf-8"))
        if state:
            validate_state(parsed)
        if parsed != dict(value):
            raise ControlError("serialized JSON differs from in-memory value")

    return atomic_write_bytes(path, payload, validator=validate,
                              allow_replace=allow_replace,
                              before_replace=before_replace)


def validate_state(state: Mapping[str, Any]) -> None:
    missing = sorted(STATE_REQUIRED - set(state))
    if missing:
        raise ControlError(f"runner state missing required fields: {missing}")
    if state["schema_version"] != STATE_SCHEMA_VERSION:
        raise ControlError("runner state schema version mismatch")
    if state["terminal_status"] not in TERMINAL_STATUSES:
        raise ControlError("runner state terminal status is invalid")
    for name in ("configured_cap_seconds", "shutdown_reserve_seconds",
                 "active_budget_seconds", "scheduling_buffer_seconds",
                 "heartbeat_interval_seconds", "checkpoint_interval_seconds",
                 "monotonic_elapsed_seconds"):
        value = state[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ControlError(f"runner state {name} must be finite numeric")
    if state["configured_cap_seconds"] - state["shutdown_reserve_seconds"] != state["active_budget_seconds"]:
        raise ControlError("runner state active budget arithmetic mismatch")


def append_progress(path: Path | str, row: Mapping[str, Any]) -> None:
    if set(row) != set(PROGRESS_FIELDS):
        raise ControlError("progress event does not match the exact event schema")
    if row["event_type"] not in EVENT_TYPES:
        raise ControlError(f"invalid progress event type: {row['event_type']}")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    exists = target.exists()
    with target.open("a", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=PROGRESS_FIELDS, lineterminator="\n")
        if not exists:
            writer.writeheader()
        writer.writerow({field: row[field] for field in PROGRESS_FIELDS})
        stream.flush()
        os.fsync(stream.fileno())


def load_terminal_result(path: Path | str) -> dict[str, Any] | None:
    """Only a final JSON result with explicit terminal marker counts as stored."""
    candidate = Path(path)
    if not candidate.is_file() or candidate.name.endswith(".tmp"):
        return None
    try:
        value = json.loads(candidate.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(value, dict) or not value.get("terminal"):
        return None
    if value.get("terminal_status") not in RESULT_TERMINAL_STATUSES:
        return None
    return value


def validate_resume_state(state: Mapping[str, Any], expected_identity: Mapping[str, Any]) -> None:
    validate_state(state)
    missing = sorted(set(expected_identity) - set(state))
    if missing:
        raise ControlError(f"RUNNER_RESUME_BLOCKED_MANIFEST_MISMATCH: missing identity {missing}")
    changed = sorted(k for k, value in expected_identity.items() if state.get(k) != value)
    if changed:
        raise ControlError(f"RUNNER_RESUME_BLOCKED_MANIFEST_MISMATCH: {changed}")


def arm_duration_max(observations: Iterable[Mapping[str, Any]]) -> dict[str, float]:
    """Maximum finite positive observed duration, separately for each arm."""
    maxima: dict[str, float] = {}
    for row in observations:
        arm = str(row.get("arm_id", ""))
        try:
            duration = float(row.get("elapsed_seconds", ""))
        except (TypeError, ValueError):
            continue
        if arm and math.isfinite(duration) and duration > 0 and row.get("terminal_status") in (None, "", "SUCCESS", "CI_UNUSABLE"):
            maxima[arm] = max(maxima.get(arm, 0.0), duration)
    return maxima


def system_resource_probe(path: Path | str) -> tuple[int | None, int | None]:
    """Return available memory and filesystem free bytes using OS facilities."""
    memory: int | None = None
    disk: int | None = None
    try:
        disk = int(shutil.disk_usage(Path(path)).free)
    except OSError:
        pass
    try:
        if platform.system() == "Darwin":
            text = subprocess.run(["vm_stat"], check=True, capture_output=True,
                                  text=True, timeout=3).stdout
            match = re.search(r"page size of (\d+) bytes", text)
            page_size = int(match.group(1)) if match else 4096
            counters: dict[str, int] = {}
            for line in text.splitlines():
                if ":" not in line:
                    continue
                label, value = line.split(":", 1)
                try:
                    counters[label.strip()] = int(value.strip().strip(".").replace(",", ""))
                except ValueError:
                    continue
            pages = sum(counters.get(name, 0) for name in
                        ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"))
            memory = pages * page_size
        else:
            page_size = int(os.sysconf("SC_PAGE_SIZE"))
            try:
                available_pages = int(os.sysconf("SC_AVPHYS_PAGES"))
                memory = page_size * available_pages
            except (ValueError, OSError):
                if sys.platform.startswith("linux"):
                    for line in Path("/proc/meminfo").read_text().splitlines():
                        if line.startswith("MemAvailable:"):
                            memory = int(line.split()[1]) * 1024
                            break
    except (OSError, ValueError, subprocess.SubprocessError):
        memory = None
    return memory, disk


class RunController:
    """Deterministic, cap-aware scheduler with per-key atomic result files."""

    def __init__(
        self,
        *,
        config: RunnerConfig,
        run_id: str,
        study_id: str,
        requested_keys: Sequence[Any],
        stored_terminal_keys: Iterable[Any],
        seed_map: Mapping[Any, int],
        arm_durations: Mapping[str, float],
        output_root: Path | str,
        identity: Mapping[str, Any],
        monotonic: Callable[[], float] = time.monotonic,
        utc_now: Callable[[], str] | None = None,
        resources: Callable[[], tuple[int | None, int | None]] | None = None,
        background_heartbeat: bool = False,
        state_path: Path | str | None = None,
        progress_path: Path | str | None = None,
    ) -> None:
        self.config = config
        self.run_id = run_id
        self.study_id = study_id
        self.requested = tuple(requested_keys)
        self.requested_set = set(self.requested)
        if len(self.requested_set) != len(self.requested):
            raise ControlError("requested-key universe contains duplicates")
        self.stored = set(stored_terminal_keys)
        if not self.stored <= self.requested_set:
            raise ControlError("stored terminal key is outside requested universe")
        self.seed_map = dict(seed_map)
        self.arm_durations = dict(arm_durations)
        self.root = validate_output_root(output_root)
        self.result_root = validate_output_path(self.root, self.root / "results")
        self.state_path = validate_output_path(
            self.root, state_path if state_path is not None else self.root / "CAP_AWARE_RUNNER_STATE.json")
        self.progress_path = validate_output_path(
            self.root, progress_path if progress_path is not None else self.root / "CAP_AWARE_PROGRESS_LEDGER.csv")
        self.identity = dict(identity)
        missing_identity = sorted(k for k in IDENTITY_REQUIRED if not self.identity.get(k))
        if missing_identity:
            raise ControlError(f"resume identity is incomplete: {missing_identity}")
        self.monotonic = monotonic
        self.utc_now = utc_now or (lambda: datetime.now(timezone.utc).isoformat())
        self.resources = resources or (lambda: (None, None))
        self.background_heartbeat = background_heartbeat
        self._lock = threading.RLock()
        self._signal: int | None = None
        self.active_key: Any | None = None
        self.started = self.monotonic()
        self.last_checkpoint_elapsed = 0.0
        self.last_heartbeat_elapsed = 0.0
        self.completed_this_session = 0
        self.failed_this_session = 0
        self.last_completed_key: str | None = None
        self.started_at_utc = self.utc_now()
        self.stop_reason: str | None = None
        self.terminal_status = "NOT_STARTED"
        if self.state_path.exists():
            try:
                state = json.loads(self.state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ControlError("existing resume state is unreadable") from exc
            validate_resume_state(state, self.identity)
            if state["run_id"] != self.run_id or state["study_id"] != self.study_id:
                raise ControlError("RUNNER_RESUME_BLOCKED_MANIFEST_MISMATCH: run/study id")
            if state["terminal_status"] == "RUNNING" and state.get("active_key"):
                raise ControlError("resume blocked: prior state has an active key")
            if state["terminal_status"] == "FAILED_NONRESUMABLE":
                raise ControlError("resume blocked: prior state is FAILED_NONRESUMABLE")

    def elapsed(self) -> float:
        return max(0.0, self.monotonic() - self.started)

    def remaining_to_reserve(self) -> float:
        return self.config.active_budget_seconds - self.elapsed()

    def key_arm(self, key: Any) -> str:
        if isinstance(key, (tuple, list)) and key:
            return str(key[0])
        return str(key).split("|", 1)[0]

    def result_path(self, key: Any) -> Path:
        if isinstance(key, (tuple, list)) and len(key) >= 2:
            filename = f"{key[0]}-{int(key[1]):04d}.json"
        else:
            safe = key_text(key).replace("/", "_").replace("\\", "_")
            filename = f"{safe}.json"
        return validate_output_path(self.root, self.result_root / filename)

    def _state(self) -> dict[str, Any]:
        now_elapsed = self.elapsed()
        stored_count = len(self.stored)
        pending_count = len(self.requested_set - self.stored)
        identity = dict(self.identity)
        return {
            "schema_version": STATE_SCHEMA_VERSION,
            "run_id": self.run_id,
            "study_id": self.study_id,
            "runner_version": RUNNER_VERSION,
            "started_at_utc": self.started_at_utc,
            "updated_at_utc": self.utc_now(),
            "monotonic_elapsed_seconds": now_elapsed,
            "configured_cap_seconds": self.config.cap_seconds,
            "shutdown_reserve_seconds": self.config.shutdown_reserve_seconds,
            "active_budget_seconds": self.config.active_budget_seconds,
            "scheduling_buffer_seconds": self.config.scheduling_buffer_seconds,
            "heartbeat_interval_seconds": self.config.heartbeat_interval_seconds,
            "checkpoint_interval_seconds": self.config.checkpoint_interval_seconds,
            "input_manifest_sha256": identity.get("input_manifest_sha256"),
            "implementation_manifest_sha256": identity.get("implementation_manifest_sha256"),
            "configuration_sha256": identity.get("configuration_sha256"),
            "seed_map_sha256": identity.get("seed_map_sha256"),
            "canonical_exposure_sha256": identity.get("canonical_exposure_sha256"),
            "requested_key_universe_sha256": identity.get("requested_key_universe_sha256"),
            **{k: v for k, v in identity.items() if k not in {
                "input_manifest_sha256", "implementation_manifest_sha256",
                "configuration_sha256", "seed_map_sha256",
                "canonical_exposure_sha256", "requested_key_universe_sha256"}},
            "stored_terminal_key_count": stored_count,
            "pending_key_count": pending_count,
            "active_key": key_text(self.active_key) if self.active_key is not None else None,
            "active_key_started_at_utc": self.active_key_started_at_utc if hasattr(self, "active_key_started_at_utc") else None,
            "completed_this_session": self.completed_this_session,
            "failed_this_session": self.failed_this_session,
            "last_completed_key": self.last_completed_key,
            "last_checkpoint_path": str(self.state_path),
            "stop_reason": self.stop_reason,
            "terminal_status": self.terminal_status,
        }

    def checkpoint(self, event_type: str = "CHECKPOINT_WRITE", key: Any = None,
                   message: str = "") -> str:
        with self._lock:
            state = self._state()
            digest = atomic_write_json(self.state_path, state, allow_replace=True, state=True)
            self.last_checkpoint_elapsed = self.elapsed()
            self._append_event(event_type, key, digest, message)
            return digest

    def _append_event(self, event_type: str, key: Any = None,
                      state_digest: str | None = None, message: str = "") -> None:
        if event_type not in EVENT_TYPES:
            raise ControlError(f"invalid progress event type: {event_type}")
        memory, disk = self.resources()
        row = {
            "event_id": f"{self.run_id}-{time.time_ns()}-{event_type}",
            "run_id": self.run_id,
            "timestamp_utc": self.utc_now(),
            "monotonic_elapsed_seconds": self.elapsed(),
            "event_type": event_type,
            "key": key_text(key) if key is not None else "",
            "stored_terminal_count": len(self.stored),
            "pending_count": len(self.requested_set - self.stored),
            "active_key": key_text(self.active_key) if self.active_key is not None else "",
            "cap_seconds": self.config.cap_seconds,
            "active_budget_seconds": self.config.active_budget_seconds,
            "seconds_to_shutdown_reserve": self.remaining_to_reserve(),
            "memory_available_bytes": memory if memory is not None else "",
            "disk_free_bytes": disk if disk is not None else "",
            "state_sha256": state_digest or "",
            "message": message,
        }
        append_progress(self.progress_path, row)

    def request_stop(self, signum: int) -> None:
        with self._lock:
            self._signal = signum
            self.stop_reason = f"SIGNAL_{signal.Signals(signum).name}"
            self.terminal_status = "STOPPING_SIGNAL"
            self.checkpoint("SIGNAL_RECEIVED", self.active_key, self.stop_reason)

    def heartbeat(self, force: bool = False) -> None:
        with self._lock:
            elapsed = self.elapsed()
            due = elapsed - self.last_heartbeat_elapsed >= self.config.heartbeat_interval_seconds
            checkpoint_due = elapsed - self.last_checkpoint_elapsed >= self.config.checkpoint_interval_seconds
            if force or due or checkpoint_due:
                self.last_heartbeat_elapsed = elapsed
                digest = self.checkpoint("HEARTBEAT", self.active_key,
                                         "periodic checkpoint" if checkpoint_due else "heartbeat")

    def _safe_next_duration(self, key: Any) -> float | None:
        value = self.arm_durations.get(self.key_arm(key))
        if value is None or isinstance(value, bool):
            return None
        try:
            duration = float(value)
        except (TypeError, ValueError):
            return None
        return duration if math.isfinite(duration) and duration > 0 else None

    def _pre_schedule(self, key: Any, pending: set[Any], active: Any | None) -> tuple[Path, int, float] | None:
        if key not in self.requested_set:
            raise ControlError(f"key outside requested universe: {key_text(key)}")
        if key not in pending:
            raise ControlError(f"key is not pending: {key_text(key)}")
        if key in self.stored:
            raise ControlError(f"stored terminal key cannot be rerun: {key_text(key)}")
        if active is not None or self.active_key is not None:
            raise ControlError("another key is already active")
        if key not in self.seed_map:
            raise ControlError(f"seed missing from frozen map: {key_text(key)}")
        seed = self.seed_map[key]
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise ControlError(f"invalid frozen seed for key: {key_text(key)}")
        result_path = self.result_path(key)
        if result_path.exists():
            if load_terminal_result(result_path) is not None:
                raise ControlError(f"duplicate terminal result blocks overwrite: {result_path}")
            raise ControlError(f"existing nonterminal output blocks overwrite: {result_path}")
        duration = self._safe_next_duration(key)
        return result_path, seed, duration if duration is not None else -1.0

    def _monitor(self, stop: threading.Event) -> None:
        while not stop.wait(self.config.heartbeat_interval_seconds):
            try:
                self.heartbeat(force=True)
            except Exception:
                # The main runner observes any persistence error through the
                # recorded controller failure at the next unit boundary.
                self.stop_reason = "HEARTBEAT_WRITE_FAILED"
                self.terminal_status = "FAILED_NONRESUMABLE"
                return

    def run(self, work: Callable[[Any, int, Callable[[], None]], Mapping[str, Any]],
            *, selected_keys: Sequence[Any] | None = None) -> dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        self.result_root.mkdir(parents=True, exist_ok=True)
        pending = set(self.requested_set - self.stored)
        ordered = tuple(selected_keys) if selected_keys is not None else self.requested
        self.terminal_status = "RUNNING"
        self.checkpoint("RUN_START", message="bounded run started")
        try:
            for key in ordered:
                if key in self.stored:
                    continue
                if key not in pending:
                    raise ControlError(f"selected key is not pending: {key_text(key)}")
                if self._signal is not None:
                    self.stop_reason = f"SIGNAL_{signal.Signals(self._signal).name}"
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(31)
                prepared = self._pre_schedule(key, pending, self.active_key)
                assert prepared is not None
                result_path, seed, predicted = prepared
                if predicted < 0:
                    self.stop_reason = "RUNNER_NEXT_UNIT_DURATION_NOT_ESTABLISHED"
                    self.terminal_status = "STOPPING_NO_SAFE_NEXT_UNIT"
                    self.checkpoint("NO_SAFE_NEXT_UNIT", key, self.stop_reason)
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    digest = self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(30)
                elapsed = self.elapsed()
                if elapsed >= self.config.active_budget_seconds:
                    self.stop_reason = "ACTIVE_WORK_BUDGET_REACHED"
                    self.terminal_status = "STOPPING_CAP_RESERVE"
                    self.checkpoint("CAP_RESERVE_ENTER", key, self.stop_reason)
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(30)
                if elapsed + predicted + self.config.scheduling_buffer_seconds >= self.config.active_budget_seconds:
                    self.stop_reason = "NO_SAFE_NEXT_UNIT_BEFORE_SHUTDOWN_RESERVE"
                    self.terminal_status = "STOPPING_NO_SAFE_NEXT_UNIT"
                    self.checkpoint("NO_SAFE_NEXT_UNIT", key, self.stop_reason)
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(30)
                with self._lock:
                    self.active_key = key
                    self.active_key_started_at_utc = self.utc_now()
                    self.checkpoint("KEY_START", key, f"predicted_duration_seconds={predicted}")
                monitor_stop = threading.Event()
                monitor = None
                if self.background_heartbeat:
                    monitor = threading.Thread(target=self._monitor, args=(monitor_stop,), daemon=True)
                    monitor.start()
                try:
                    result = dict(work(key, seed, self.heartbeat))
                except Exception as exc:
                    with self._lock:
                        self.failed_this_session += 1
                        self.stop_reason = f"WORK_FAILURE:{type(exc).__name__}:{exc}"
                        self.active_key = None
                        self.terminal_status = "FAILED_NONRESUMABLE"
                        digest = self.checkpoint("KEY_FAIL", key, self.stop_reason)
                        self._append_event("RUN_FAILED_NONRESUMABLE", key, digest, self.stop_reason)
                    return self.result(50)
                finally:
                    monitor_stop.set()
                    if monitor is not None:
                        monitor.join(timeout=2)
                if self.terminal_status == "FAILED_NONRESUMABLE":
                    return self.result(50)
                if result.get("terminal_status") not in RESULT_TERMINAL_STATUSES:
                    raise ControlError("work result lacks an explicit terminal status")
                payload = {
                    "schema_version": OUTPUT_SCHEMA_VERSION,
                    "key": key_text(key),
                    "seed": seed,
                    "terminal": True,
                    **result,
                }
                atomic_write_json(result_path, payload, allow_replace=False)
                with self._lock:
                    self.stored.add(key)
                    pending.remove(key)
                    self.completed_this_session += 1
                    self.last_completed_key = key_text(key)
                    self.active_key = None
                    self.active_key_started_at_utc = None
                    self.checkpoint("KEY_COMPLETE", key, f"result_sha256={sha256_bytes(canonical_json(payload))}")
                    self._append_event("CHECKPOINT_WRITE", key,
                                       sha256_bytes(self.state_path.read_bytes()), "per-unit checkpoint")
                if self._signal is not None:
                    self.stop_reason = f"SIGNAL_{signal.Signals(self._signal).name}"
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    digest = self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(31)
                if self.elapsed() >= self.config.active_budget_seconds and pending:
                    self.stop_reason = "ACTIVE_WORK_BUDGET_REACHED"
                    self.terminal_status = "STOPPING_CAP_RESERVE"
                    self.checkpoint("CAP_RESERVE_ENTER", key, self.stop_reason)
                    self.terminal_status = "PARTIAL_RESUMABLE"
                    self.checkpoint("RUN_PARTIAL_RESUMABLE", key, self.stop_reason)
                    return self.result(30)
            if self.requested_set - self.stored:
                self.terminal_status = "PARTIAL_RESUMABLE"
                self.stop_reason = "SELECTED_WORK_SET_COMPLETE_PENDING_OTHER_KEYS"
                digest = self.checkpoint("RUN_PARTIAL_RESUMABLE", message=self.stop_reason)
                self._append_event("RUN_PARTIAL_RESUMABLE", state_digest=digest, message=self.stop_reason)
                return self.result(30)
            self.terminal_status = "COMPLETED"
            self.stop_reason = None
            digest = self.checkpoint("RUN_COMPLETE", message="requested work set complete")
            return self.result(0)
        except ControlError as exc:
            self.terminal_status = "FAILED_NONRESUMABLE"
            self.stop_reason = str(exc)
            try:
                digest = self.checkpoint("RUN_FAILED_NONRESUMABLE", message=self.stop_reason)
                self._append_event("RUN_FAILED_NONRESUMABLE", state_digest=digest, message=self.stop_reason)
            except Exception:
                pass
            return self.result(40)

    def result(self, exit_code: int) -> dict[str, Any]:
        return {
            "terminal_status": self.terminal_status,
            "stop_reason": self.stop_reason,
            "exit_code": exit_code,
            "elapsed_seconds": self.elapsed(),
            "stored_terminal_count": len(self.stored),
            "pending_count": len(self.requested_set - self.stored),
            "work_units_executed_this_session": self.completed_this_session,
            "state_path": str(self.state_path),
            "progress_path": str(self.progress_path),
        }


def preflight_summary(config: RunnerConfig, *, requested: int, stored: int,
                      pending: int, intersection: int,
                      durations_by_arm: Mapping[str, float], work_executed: int = 0) -> dict[str, Any]:
    if requested != stored + pending or intersection != 0:
        raise ControlError("requested/stored/pending resume arithmetic failed")
    if work_executed != 0:
        raise ControlError("preflight-only executed study work")
    return {
        **config.as_dict(),
        "requested_keys": requested,
        "stored_terminal_keys": stored,
        "pending_keys": pending,
        "stored_pending_intersection": intersection,
        "duration_predictors_by_arm_seconds": dict(durations_by_arm),
        "work_units_executed": 0,
        "terminal_status": "PREFLIGHT_ONLY",
    }

