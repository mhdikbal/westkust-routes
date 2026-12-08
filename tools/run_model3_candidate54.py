#!/usr/bin/env python3
"""Explicit Candidate-54 synthetic design builder and zero-work preflight.

This CLI has no study-execution mode. It validates the frozen Candidate-54
profile, enumerates isolated work keys, and reports preflight counters only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import sys
from pathlib import Path
from typing import Any

from model3_candidate54 import (
    CANDIDATE_PROFILE, ESTIMATOR_VERSION, N_CANDIDATE, PROFILE_ID, T0, T1,
    TIME_ORIGIN, TIME_UNIT, Candidate54Error, build_requested_keys,
    candidate54_key, canonical_json_bytes, load_candidate, prior_key_universe,
    sha256_bytes,
)


HOLD_IDS = {
    "EVT-1681-CD3-239-27a2", "EVT-1682-CD3-309-b42a",
    "EVT-1686-buku-vogel-1690-458-fa01", "EVT-1687-CD3-436-b331",
    "EVT-1781-kathirithamby-1965-314-6c8a",
}


def _rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise Candidate54Error(f"CSV has no header: {path}")
        return list(reader)


def build_design_manifest(*, candidate_json: str | Path, candidate_sha256: str,
                          event_id_sha256: str, event_time_sha256: str,
                          n59_cell_register: str | Path,
                          design_matrix: str | Path,
                          reconciliation: str | Path,
                          dgp_specification: str | Path,
                          metrics_specification: str | Path,
                          environment_pins: str | Path) -> dict[str, Any]:
    """Create a versioned N=54 profile without modifying N=59/N=141 inputs."""
    src_cells = [r for r in _rows(n59_cell_register) if int(r["event_count_target"]) == 59]
    if len(src_cells) != 516:
        raise Candidate54Error(f"expected 516 executable N=59 cells, got {len(src_cells)}")
    matrix = _rows(design_matrix)
    rec = _rows(reconciliation)
    matrix_by_source = {f"DESIGN_ROW_{i:04d}": r for i, r in enumerate(matrix, start=1)}
    rec_by_cellrow = {r.get("source_design_row_id", ""): r for r in rec if r.get("event_count_target") == "59"}
    cells=[]
    for row in src_cells:
        source_row_ids = [x for x in row["source_design_row_ids"].split("|") if x]
        source_row = source_row_ids[0] if source_row_ids else ""
        # Preserve cell-level estimator/truth/arm values from frozen registers.
        mr = matrix_by_source.get(source_row)
        rr = rec_by_cellrow.get(source_row)
        if mr is None or rr is None:
            # Source design row IDs may be recorded as a comma-separated list.
            source_row = source_row.replace(",", "").strip()
            mr = matrix_by_source.get(source_row)
            rr = rec_by_cellrow.get(source_row)
        if mr is None or rr is None:
            raise Candidate54Error(f"cannot map N=59 source design row: {row['source_design_row_ids']}")
        if rr["applicability_status"] != "EXECUTABLE" or int(rr["net_fit_requests"]) != int(row["expected_fit_requests"]):
            raise Candidate54Error(f"source N=59 cell/reconciliation mismatch: {row['executable_cell_id']}")
        cell_id="C54_"+hashlib.sha256(f"{PROFILE_ID}|54|{row['executable_cell_id']}".encode()).hexdigest()[:16]
        cells.append({
            "cell_id":cell_id,"source_candidate59_cell_id":row["executable_cell_id"],
            "source_design_row_id":source_row,"dgp_id":row["dgp_id"],
            "dgp_parameter_set_id":row["dgp_parameter_set_id"],
            "known_truth":mr["known_truth"],"event_count_target":54,
            "observation_id":row["observation_mechanism_id"],
            "synthetic_arm_id":row["synthetic_arm_id"],
            "outer_replicates":int(row["outer_replicates"]),
            "interval_draws_per_replicate":int(row["interval_draws_per_replicate"]),
            "fit_configuration_id":row["fit_configuration_id"],
            "kernel_id":row["kernel_id"],
            "expected_fit_requests":int(row["expected_fit_requests"]),
            "failure_denominator":row["failure_denominator"],
            "primary_metrics":row["primary_metrics"],
            "seed_derivation_rule":"SHA256(PROFILE_ID|candidate_count|cell_id|DGP|observation|arm|replicate|fit_config|estimator_version), first 8 bytes big-endian unsigned; Candidate-54 namespace only; no modulo",
            "execution_mode":rr["execution_class"],
        })
    requested=sum(int(c["expected_fit_requests"]) for c in cells)
    if requested != 206400 or len(cells) != 516:
        raise Candidate54Error(f"N=54 design reconciliation mismatch cells={len(cells)} requests={requested}")
    payload={
        "schema_version":"MODEL3_CANDIDATE54_DESIGN_V1",
        "design_id":PROFILE_ID,"candidate_profile":CANDIDATE_PROFILE,
        "candidate_count":N_CANDIDATE,"candidate_path":str(candidate_json),
        "candidate_sha256":candidate_sha256,"ordered_event_id_sha256":event_id_sha256,
        "ordered_event_time_sha256":event_time_sha256,
        "observation_contract":{"T0":T0,"T1":T1,"time_unit":TIME_UNIT,
                                "origin":TIME_ORIGIN,"days_per_year":365.2425,
                                "exposure_duration":T1-T0,"endpoint":"right-censored at T1"},
        "synthetic_generation":{"scope":"UNCONDITIONAL_FIXED_EXPOSURE",
            "law":"process-implied event count; never force N=54",
            "candidate_event_times_used_for_generation":False,
            "historical_records_accessed":False},
        "estimator":{"contract_id":"PROSPECTIVE_C1","baseline":"EXPOSURE_SHAPED",
            "optimizer":"NELDER_MEAD","estimator_version":ESTIMATOR_VERSION,
            "kernel":"univariate exponential; strict-past history",
            "parameter_domain":"mu>0, alpha>=0, beta>0, alpha<beta",
            "eta":"alpha/beta"},
        "parameter_grid_contract":{
            "authorized_values":"Copied row-by-row from the frozen Candidate-59 executable cells; no new truth values",
            "half_life_formula":"ln(2)/beta tropical years",
            "expected_count_moments":"NOT_AVAILABLE_WITHOUT_AN_AUTHORIZED_ANALYTIC_OR_PILOT_MECHANISM; no simulation used",
            "event_count_rule":"Unconditional process-implied count under fixed exposure; do not condition or reject until N=54",
        },
        "fit_and_interval_rules":{
            "fit_configuration":"Each source cell's frozen fit_configuration_id and fit configuration are retained",
            "failure_denominator":"All requested fit units remain attempted; FIT_FAILED and CI_UNUSABLE are retained",
            "eta_interval":"Existing constrained profile-likelihood contract; no silent Wald substitution",
            "eta_zero_boundary":"alpha=0 is nonregular; beta is not identified from the null; boundary-aware status and interval eligibility are explicit",
            "replicate_rule":"Exactly the inherited 400 outer replicates per executable cell; no replacement for failure",
        },
        "expected_output_schema":{
            "version":1,
            "required_fields":["fit_request_id","design_id","candidate_profile","cell_id","replication_id","seed","fit_status","failure_class","convergence_status","mu_hat","alpha_hat","beta_hat","eta_hat","objective_value","iterations","function_evaluations","profile_interval_status","compensator_summary","input_sha256","configuration_sha256","runner_sha256","contract_sha256"],
            "result_scope":"Synthetic fit result only; the frozen historical Candidate-54 event times are never supplied to the estimator",
        },
        "stop_conditions":[
            "Reject any candidate, event-ID, event-time, HOLD, design, environment, or source-cell hash mismatch before work",
            "Reject duplicate keys, duplicate seeds, or any K54 intersection with K59/K141",
            "Reject missing/changed fit cells, denominator rules, or output schema",
            "On future authorized execution, quarantine partial output and do not retry terminal scientific failures",
        ],
        "seed_policy":{"version":"C54_NAMESPACED_SHA256_V1",
            "relation_to_prior":"new profile namespace; Candidate-59/141 seed maps unchanged",
            "seed_bits":64,"collision_policy":"preflight rejects any collision"},
        "denominator_rules":{"attempted":"all requested synthetic fits",
            "FIT_FAILED":"retained in attempted denominator",
            "CI_UNUSABLE":"retained in attempted denominator; CI coverage eligibility follows existing metric contract",
            "unconditional_fixed_exposure":"primary; generated N is not conditioned to 54"},
        "replication_policy":"inherit frozen 400 outer replicates per executable source cell; no replacement for failures",
        "requested_work_units":requested,"executable_cell_count":len(cells),
        "source_artifacts":{
            "n59_executable_cell_register":{"path":str(n59_cell_register),"sha256":sha256_bytes(Path(n59_cell_register).read_bytes())},
            "full_design_matrix":{"path":str(design_matrix),"sha256":sha256_bytes(Path(design_matrix).read_bytes())},
            "fit_request_reconciliation":{"path":str(reconciliation),"sha256":sha256_bytes(Path(reconciliation).read_bytes())},
            "dgp_specification":{"path":str(dgp_specification),"sha256":sha256_bytes(Path(dgp_specification).read_bytes())},
            "metrics_specification":{"path":str(metrics_specification),"sha256":sha256_bytes(Path(metrics_specification).read_bytes())}},
        "cells":cells,
    }
    payload["requested_key_universe_sha256"]=sha256_bytes(canonical_json_bytes([
        [PROFILE_ID,CANDIDATE_PROFILE,c["cell_id"],rep,c["dgp_id"],c["observation_id"],c["synthetic_arm_id"],c["fit_configuration_id"],ESTIMATOR_VERSION]
        for c in cells for rep in range(c["outer_replicates"])]))
    payload["design_sha256"]=sha256_bytes(canonical_json_bytes(payload))
    # Bind the existing synthetic runner environment contract, not the unrelated
    # benchmark's conditional-on-count execution setting.
    payload["source_artifacts"]["environment_pins"]={
        "path":str(environment_pins),"sha256":sha256_bytes(Path(environment_pins).read_bytes())}
    payload.pop("design_sha256",None)
    payload["design_sha256"]=sha256_bytes(canonical_json_bytes(payload))
    return payload


def validate_design(design: Mapping[str, Any], *, expected_design_sha256: str | None = None) -> str:
    body=dict(design); recorded=body.pop("design_sha256",None)
    actual=sha256_bytes(canonical_json_bytes(body))
    if not recorded or recorded != actual:
        raise Candidate54Error("Candidate-54 design self-hash mismatch")
    if expected_design_sha256 and actual != expected_design_sha256:
        raise Candidate54Error("Candidate-54 design hash differs from frozen identity")
    if design.get("design_id") != PROFILE_ID or design.get("candidate_profile") != CANDIDATE_PROFILE:
        raise Candidate54Error("wrong or unrecognized Candidate-54 profile")
    if design.get("candidate_count") != 54 or design.get("observation_contract") != {
        "T0":0.0,"T1":184.0,"time_unit":"tropical_year","origin":"1600-01-01T00:00:00",
        "days_per_year":365.2425,"exposure_duration":184.0,"endpoint":"right-censored at T1"}:
        raise Candidate54Error("Candidate-54 observation contract mismatch")
    if len(design.get("cells",[])) != 516:
        raise Candidate54Error("Candidate-54 executable cell count mismatch")
    if sum(int(c["expected_fit_requests"]) for c in design["cells"]) != int(design.get("requested_work_units",-1)):
        raise Candidate54Error("Candidate-54 work-unit count does not reconcile")
    return actual


def build_staged_requested_keys(design: Mapping[str, Any], *,
                                replicate_stop: int,
                                cell_ids: set[str] | None = None) -> list[tuple[str, str, str, int, int, str]]:
    """Enumerate a deterministic replication prefix for selected frozen cells.

    The full design is validated before selection. Replicate IDs always begin
    at zero, so a later stage is a strict superset of an earlier stage for any
    cell that remains unresolved. This function only constructs keys; it does
    not generate data, simulate, fit, or write terminal results.
    """
    validate_design(design)
    if not isinstance(replicate_stop, int) or isinstance(replicate_stop, bool) or replicate_stop < 1:
        raise Candidate54Error("staged replicate_stop must be a positive integer")
    cells = design["cells"]
    known_ids = {str(c["cell_id"]) for c in cells}
    selected = known_ids if cell_ids is None else set(cell_ids)
    if not selected or not selected <= known_ids:
        raise Candidate54Error("staged cell selection is empty or outside the frozen design")
    keys=[]
    for cell in cells:
        if str(cell["cell_id"]) not in selected:
            continue
        stop=min(replicate_stop, int(cell["outer_replicates"]))
        for rep in range(stop):
            keys.append(candidate54_key(str(cell["cell_id"]),rep,
                dgp_id=str(cell["dgp_id"]),observation_id=str(cell["observation_id"]),
                arm_id=str(cell["synthetic_arm_id"]),
                fit_configuration_id=str(cell["fit_configuration_id"])))
    if len(set(keys)) != len(keys) or len({k[4] for k in keys}) != len(keys):
        raise Candidate54Error("staged Candidate-54 key or seed collision")
    return keys


def preflight(*, candidate_path: str | Path, design_path: str | Path,
              hold_path: str | Path, prior_cell_register: str | Path,
              expected_candidate_sha256: str, expected_event_id_sha256: str,
              expected_event_time_sha256: str,
              expected_hold_sha256: str, expected_design_sha256: str | None = None,
              environment_pins: str | Path | None = None) -> dict[str, Any]:
    candidate=load_candidate(candidate_path,expected_candidate_sha256=expected_candidate_sha256,
        expected_event_id_sha256=expected_event_id_sha256,
        expected_event_time_sha256=expected_event_time_sha256)
    if sha256_bytes(Path(hold_path).read_bytes()) != expected_hold_sha256:
        raise Candidate54Error("HOLD reserve hash mismatch")
    hold_rows=_rows(hold_path)
    hold_ids={r["event_id"] for r in hold_rows}
    if hold_ids != HOLD_IDS or hold_ids & {r["event_id"] for r in candidate["records"]}:
        raise Candidate54Error("HOLD reserve set mismatch or candidate overlap")
    design=json.loads(Path(design_path).read_text(encoding="utf-8"))
    design_hash=validate_design(design,expected_design_sha256=expected_design_sha256)
    if design["candidate_sha256"] != expected_candidate_sha256:
        raise Candidate54Error("design bound to a different candidate freeze")
    if environment_pins is None:
        raise Candidate54Error("frozen environment pins are required")
    pin_path=Path(environment_pins)
    pin_sha=sha256_bytes(pin_path.read_bytes())
    expected_pin_record=design.get("source_artifacts",{}).get("environment_pins",{})
    if expected_pin_record.get("sha256")!=pin_sha:
        raise Candidate54Error("environment pin manifest hash mismatch")
    pins={}
    for line in pin_path.read_text(encoding="utf-8").splitlines():
        if "==" in line:
            key,value=line.split("==",1);pins[key.strip().lower()]=value.strip()
    actual_python=".".join(map(str,sys.version_info[:3]))
    actual_versions={"python":actual_python}
    for pkg in ("numpy","scipy","pytest"):
        try: actual_versions[pkg]=importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError: actual_versions[pkg]=None
    env_mismatches={k:{"expected":v,"actual":actual_versions.get(k)} for k,v in pins.items()
                    if actual_versions.get(k)!=v}
    if env_mismatches:
        raise Candidate54Error(f"runtime dependency pin mismatch: {env_mismatches}")
    cells=design["cells"]
    keys=build_requested_keys(cells)
    request_count=int(design["requested_work_units"])
    if len(keys)!=request_count:
        raise Candidate54Error("requested key count differs from work-unit count")
    with Path(prior_cell_register).open("r",newline="",encoding="utf-8-sig") as stream:
        old_rows=list(csv.DictReader(stream))
    k59=prior_key_universe(old_rows,59); k141=prior_key_universe(old_rows,141)
    key_texts=["|".join(map(str,k)) for k in keys]
    k54_texts=set(key_texts)
    # Prior key namespaces are deliberately fully qualified and isolated.
    k59_texts={"|".join(map(str,k)) for k in k59}
    k141_texts={"|".join(map(str,k)) for k in k141}
    inter59=k54_texts & k59_texts; inter141=k54_texts & k141_texts
    if inter59 or inter141:
        raise Candidate54Error("Candidate-54 terminal-key namespace collision")
    from model3_cap_aware_control import system_resource_probe, validate_output_root
    resource_path=Path(design_path).resolve().parent
    validate_output_root(resource_path)
    available_memory,available_disk=system_resource_probe(resource_path)
    return {
        "status":"PREFLIGHT_ONLY",
        "profile_id":PROFILE_ID,"candidate_profile":CANDIDATE_PROFILE,
        "candidate_sha256":expected_candidate_sha256,"design_sha256":design_hash,
        "ordered_event_id_sha256":expected_event_id_sha256,
        "ordered_event_time_sha256":expected_event_time_sha256,
        "candidate_count":54,"hold_reserve_count":5,
        "requested_work_units":request_count,"terminal_key_count":len(keys),
        "pending_work_units":request_count,"requested_key_universe_sha256":sha256_bytes(canonical_json_bytes(key_texts)),
        "K54_count":len(k54_texts),"K59_count":len(k59_texts),"K141_count":len(k141_texts),
        "K54_intersection_K59_count":len(inter59),"K54_intersection_K141_count":len(inter141),
        "K54_intersection_K59_empty":not inter59,"K54_intersection_K141_empty":not inter141,
        "work_units_executed":0,"simulation_calls":0,"fit_calls":0,"historical_fit_calls":0,
        "seed_count":len({k[4] for k in keys}),"seed_unique":len({k[4] for k in keys})==len(keys),
        "available_memory_bytes_before_execution":available_memory,
        "available_disk_bytes_before_execution":available_disk,
        "runtime_versions":actual_versions,"environment_pins_sha256":pin_sha,
        "candidate_event_times_used_as_synthetic_input":False,
        "historical_data_loaded_for_fit":False,
    }


def create_cap_aware_controller(*, requested_keys, seeds, design_hash: str,
                                candidate_hash: str, key_universe_hash: str,
                                output_root: str | Path, cap_minutes: float,
                                reserve_minutes: float, scheduling_buffer_minutes: float,
                                checkpoint_seconds: float, heartbeat_seconds: float,
                                estimated_unit_seconds: float,
                                stored_terminal_keys=()):
    """Construct the existing cap-aware controller without starting work."""
    from model3_cap_aware_control import RunController, RunnerConfig
    from model3_cap_aware_control import system_resource_probe
    config=RunnerConfig.from_minutes(cap_minutes,reserve_minutes,scheduling_buffer_minutes,
                                     checkpoint_seconds,heartbeat_seconds)
    key_values=tuple(requested_keys)
    keys=tuple("|".join(map(str,key)) for key in key_values)
    stored=tuple("|".join(map(str,key)) if not isinstance(key,str) else key
                 for key in stored_terminal_keys)
    seed_map=dict(zip(keys,seeds))
    if len(seed_map)!=len(keys) or len(seed_map)!=len(seeds):
        raise Candidate54Error("cap-aware controller requires one unique seed per requested key")
    controller=RunController(
        config=config,run_id=PROFILE_ID,study_id=PROFILE_ID,
        requested_keys=keys,stored_terminal_keys=stored,seed_map=seed_map,
        arm_durations={PROFILE_ID:float(estimated_unit_seconds)},
        output_root=output_root,
        identity={
            "input_manifest_sha256":candidate_hash,
            "implementation_manifest_sha256":design_hash,
            "configuration_sha256":design_hash,
            "seed_map_sha256":key_universe_hash,
            "canonical_exposure_sha256":"c0f9cfc5c5bcb19dc66db9ae37656ef303705c030021774d7d9bf24b0bc8144b",
            "requested_key_universe_sha256":key_universe_hash,
            "output_schema_version":1,
            "runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        resources=lambda:system_resource_probe(output_root),
    )
    return controller


def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("preflight-only",),required=True)
    parser.add_argument("--candidate",required=True)
    parser.add_argument("--design",required=True)
    parser.add_argument("--hold-reserve",required=True)
    parser.add_argument("--prior-cell-register",required=True)
    parser.add_argument("--environment-pins",required=True)
    parser.add_argument("--candidate-sha256",required=True)
    parser.add_argument("--event-id-sha256",required=True)
    parser.add_argument("--event-time-sha256",required=True)
    parser.add_argument("--hold-sha256",required=True)
    parser.add_argument("--design-sha256")
    parser.add_argument("--output",required=True)
    args=parser.parse_args(argv)
    try:
        result=preflight(candidate_path=args.candidate,design_path=args.design,
            hold_path=args.hold_reserve,prior_cell_register=args.prior_cell_register,
            expected_candidate_sha256=args.candidate_sha256,
            expected_event_id_sha256=args.event_id_sha256,
            expected_event_time_sha256=args.event_time_sha256,
            expected_hold_sha256=args.hold_sha256,expected_design_sha256=args.design_sha256,
            environment_pins=args.environment_pins)
        output=Path(args.output)
        output.write_bytes(canonical_json_bytes(result))
        print(json.dumps(result,ensure_ascii=False,sort_keys=True))
        return 0
    except (Candidate54Error,OSError,ValueError,KeyError) as exc:
        print(json.dumps({"status":"PREFLIGHT_BLOCKED","error":str(exc)},sort_keys=True),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())

