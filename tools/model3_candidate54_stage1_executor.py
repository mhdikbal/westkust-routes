"""Fail-closed synthetic Stage-1 execution adapter.

The module never accepts a historical event file. It verifies Stage-1 keys and
authorization before work, simulates only synthetic DGP data, applies the
frozen observation transform, and invokes the unchanged PROSPECTIVE_C1 engine
only when the observation contract supplies exact point times. Interval paths
remain terminally blocked because the frozen estimator has no interval-time
likelihood or authorized draw rule.
"""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from model3_candidate54 import (
    Candidate54Error, ExposureShape, exposure_poisson_loglik,
    profile_eta_for_estimate, multi_start_fit, compensator_increments,
    canonical_json_bytes, sha256_bytes,
)
from model3_stage1_observation_paths import (
    apply_observation_path, ObservationPathError,
    validate_stage1_authorization, validate_stage1_request_keys,
)

DESIGN_SHA256 = 'e116ea4b02a65648739e1aebef11cad73b40cafa2347381331e362a993c9e5b1'
STAGE1_MANIFEST_SHA256 = 'f04ec0bc3101736830a223073b17ec51bd4421acb5b6ad221a5e9ca3998692c7'
PROFILE_ID = 'MODEL3_CANDIDATE54_SYNTHETIC_V1'
PROFILE = 'CANDIDATE54'
T0, T1 = 0.0, 184.0


class Stage1ExecutionError(RuntimeError):
    pass


def validate_requalification_authorization(*, authorization_path: str | Path,
                                           expected_authorization_sha256: str,
                                           qualification_key: str,
                                           observation_id: str,
                                           output_dir: str | Path,
                                           expected_successor_runner_sha256: str,
                                           design_sha256: str = DESIGN_SHA256,
                                           now_utc: datetime | None = None) -> dict[str, Any]:
    """Validate a one-operation synthetic qualification authorization.

    This authority is intentionally distinct from Stage-1 authorization. It
    binds a finite qualification-key list and a private output root before
    any synthetic generation, observation transform, or fit call can occur.
    """
    path = Path(authorization_path)
    if not path.is_file() or sha256_file(path) != expected_authorization_sha256:
        raise Stage1ExecutionError("qualification authorization file hash mismatch")
    try:
        auth = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Stage1ExecutionError("qualification authorization is missing or malformed") from exc
    required = {
        "authorization_schema_version", "operation_id", "candidate_design_sha256",
        "successor_runner_sha256", "execution_adapter_sha256", "stage_manifest_sha256",
        "requested_key_count", "execution_class", "allowed_observation_paths",
        "allowed_replication_range", "qualification_keys", "output_root",
        "run_scope", "expires_at_utc", "historical_fit_authorization",
        "researcher_decision",
    }
    if not isinstance(auth, dict) or not required <= set(auth):
        raise Stage1ExecutionError("qualification authorization schema is incomplete")
    if auth["authorization_schema_version"] != "MODEL3_C54_REQUAL_AUTH_V1":
        raise Stage1ExecutionError("unsupported qualification authorization schema")
    if auth["operation_id"] != "REQUALIFY_AUTHORIZED_SUCCESSOR_RUNNER_AND_FREEZE_EXECUTION_BASELINE":
        raise Stage1ExecutionError("qualification authorization operation scope mismatch")
    if auth["candidate_design_sha256"] != design_sha256 or design_sha256 != DESIGN_SHA256:
        raise Stage1ExecutionError("qualification authorization design hash mismatch")
    if auth["successor_runner_sha256"] != expected_successor_runner_sha256:
        raise Stage1ExecutionError("qualification authorization successor-runner hash mismatch")
    successor_runner = Path(__file__).with_name("run_model3_candidate54.py")
    if not successor_runner.is_file() or sha256_file(successor_runner) != expected_successor_runner_sha256:
        raise Stage1ExecutionError("current successor-runner bytes differ from authorized hash")
    if auth["execution_adapter_sha256"] != sha256_file(__file__):
        raise Stage1ExecutionError("qualification authorization execution-adapter hash mismatch")
    if auth["stage_manifest_sha256"] != "NOT_APPLICABLE_QUALIFICATION_NAMESPACE":
        raise Stage1ExecutionError("Stage-1 manifest cannot authorize qualification keys")
    if auth["execution_class"] != "successor_requalification":
        raise Stage1ExecutionError("qualification execution class is not authorized")
    if auth["historical_fit_authorization"] != 0:
        raise Stage1ExecutionError("historical fitting is forbidden in qualification")
    if auth["researcher_decision"] != "NOT_AUTHORIZED_FOR_STAGE1_DURING_REQUALIFICATION":
        raise Stage1ExecutionError("qualification authorization cannot authorize Stage 1")
    if auth["run_scope"] != "REQUALIFICATION_MINIBATCH_ONLY":
        raise Stage1ExecutionError("qualification authorization run scope mismatch")
    try:
        expiry = datetime.fromisoformat(str(auth["expires_at_utc"]).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Stage1ExecutionError("qualification authorization expiry is invalid") from exc
    if expiry.tzinfo is None:
        raise Stage1ExecutionError("qualification authorization expiry must include a timezone")
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None or now >= expiry.astimezone(timezone.utc):
        raise Stage1ExecutionError("qualification authorization is expired or has invalid clock scope")
    keys = auth["qualification_keys"]
    if (not isinstance(keys, list) or not keys or len(keys) != len(set(keys))
            or auth["requested_key_count"] != len(keys)):
        raise Stage1ExecutionError("qualification authorization key count or uniqueness mismatch")
    if not isinstance(auth["allowed_observation_paths"], list):
        raise Stage1ExecutionError("qualification observation-path allowlist is invalid")
    if observation_id not in auth["allowed_observation_paths"]:
        raise Stage1ExecutionError("observation path is outside qualification authorization")
    bounds = auth["allowed_replication_range"]
    if (not isinstance(bounds, list) or len(bounds) != 2
            or any(not isinstance(x, int) or isinstance(x, bool) for x in bounds)
            or bounds[0] < 0 or bounds[1] < bounds[0]):
        raise Stage1ExecutionError("qualification replication range is invalid")
    if not qualification_key.startswith("MODEL3_C54_EXEC_QUAL_") or qualification_key not in keys:
        raise Stage1ExecutionError("qualification key is outside its isolated authorized namespace")
    if any(token in qualification_key for token in ("K59", "K141", "STAGE1", "BENCHMARK")):
        raise Stage1ExecutionError("qualification key collides with a protected keyspace")
    suffix = qualification_key.removeprefix("MODEL3_C54_EXEC_QUAL_").split("_")
    if len(suffix) != 2 or suffix[0] != observation_id or not suffix[1].startswith("R"):
        raise Stage1ExecutionError("qualification key does not match its observation/replication scope")
    try:
        replication = int(suffix[1][1:])
    except ValueError as exc:
        raise Stage1ExecutionError("qualification key has an invalid replication identifier") from exc
    if not bounds[0] <= replication <= bounds[1]:
        raise Stage1ExecutionError("qualification replication is outside authorized range")
    if Path(auth["output_root"]).resolve() != Path(output_dir).resolve():
        raise Stage1ExecutionError("qualification output root differs from authorization")
    return {"authorized": True, "requested_key_count": len(keys),
            "execution_class": "successor_requalification", "replication": replication,
            "historical_fit_authorization": 0}


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _atomic_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.terminal-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(canonical_json_bytes(obj)); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, path)
    except Exception:
        try: os.unlink(temp)
        except OSError: pass
        raise


def _json_safe(value: Any) -> Any:
    if isinstance(value, np.generic): return value.item()
    if isinstance(value, dict): return {str(k):_json_safe(v) for k,v in value.items()}
    if isinstance(value, (list,tuple)): return [_json_safe(v) for v in value]
    return value


def _read_manifest(path: str | Path, expected_sha256: str) -> tuple[list[dict[str,str]], set[str]]:
    p=Path(path)
    if not p.is_file() or sha256_file(p)!=expected_sha256:
        raise Stage1ExecutionError('Stage-1 key manifest hash mismatch')
    with p.open(newline='',encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    keys=[r.get('key_string','') for r in rows]
    if len(rows)!=12900 or len(set(keys))!=12900 or any(not k for k in keys):
        raise Stage1ExecutionError('Stage-1 key manifest must contain 12,900 unique nonempty keys')
    if any(r.get('profile_id')!=PROFILE_ID or r.get('candidate_profile')!=PROFILE or r.get('design_sha256')!=DESIGN_SHA256 for r in rows):
        raise Stage1ExecutionError('Stage-1 manifest contains a wrong profile or design identity')
    return rows,set(keys)


def _require_stage1_key(key: str, allowed: set[str]) -> dict[str,str]:
    if key not in allowed:
        raise Stage1ExecutionError('request key is outside the frozen Stage-1 manifest')
    fields=key.split('|')
    if len(fields)!=6 or fields[0]!=PROFILE_ID or fields[1]!=PROFILE:
        raise Stage1ExecutionError('request key is malformed or outside Candidate-54 namespace')
    return {'profile_id':fields[0],'candidate_profile':fields[1],'cell_id':fields[2],
            'replication_id':fields[3],'seed':fields[4],'estimator_version':fields[5]}


def _piecewise_q(t: float) -> float:
    raw=3.0 if any(a<=t<b for a,b in ((20.0,40.0),(80.0,100.0),(140.0,160.0))) else 0.4
    return raw / ((3.0*60.0 + 0.4*124.0)/184.0)


def simulate_synthetic_dgp(*, dgp_id: str, truth: Mapping[str,float], exposure: ExposureShape,
                           seed: int, t0: float=T0, t1: float=T1) -> np.ndarray:
    """PCG64 Ogata simulation for frozen DGP0-DGP11 truth specifications."""
    if t0!=T0 or t1!=T1: raise Stage1ExecutionError('observation window differs from frozen [0,184]')
    rng=np.random.Generator(np.random.PCG64(int(seed)))
    mu=float(truth['mu']); alpha=float(truth.get('alpha',0.0)); beta=float(truth.get('beta',1.0))
    if not (np.isfinite([mu,alpha,beta]).all() and mu>0 and alpha>=0 and beta>0):
        raise Stage1ExecutionError('DGP truth is outside its frozen parameter domain')
    if dgp_id not in {f'DGP{i}' for i in range(12)}: raise Stage1ExecutionError('unknown frozen DGP family')
    qmax=3.0/((3.0*60.0+0.4*124.0)/184.0) if dgp_id=='DGP6' else 1.0
    baseline_upper=mu*float(np.max(exposure.normalized_values))*qmax
    mixture=None
    if dgp_id=='DGP11':
        eta=float(truth.get('eta',0.4)); betas=(0.2,3.0); weights=(0.5,0.5)
        mixture=tuple((eta*w*b,b) for w,b in zip(weights,betas))
        alpha_total=0.0
    else: alpha_total=alpha
    events=[]; t=float(t0); event_cap=100000
    while t<t1:
        if mixture is None:
            excitation=sum(alpha_total*np.exp(-beta*(t-s)) for s in events)
        else:
            excitation=sum(a*np.exp(-b*(t-s)) for s in events for a,b in mixture)
        bound=baseline_upper+excitation
        if not np.isfinite(bound) or bound<=0: break
        t += float(rng.exponential(1.0/bound))
        if t>=t1: break
        q=_piecewise_q(t) if dgp_id=='DGP6' else 1.0
        intensity=mu*float(exposure.at([t])[0])*q
        if mixture is None: intensity+=sum(alpha_total*np.exp(-beta*(t-s)) for s in events)
        else: intensity+=sum(a*np.exp(-b*(t-s)) for s in events for a,b in mixture)
        if rng.uniform()*bound <= intensity: events.append(t)
        if len(events)>event_cap: raise Stage1ExecutionError('synthetic DGP event cap exceeded')
    return np.asarray(events,dtype=float)


def execute_synthetic_request(*, key: str, manifest_path: str, manifest_sha256: str,
                              authorization_path: str, observation_id: str,
                              dgp_id: str, truth: Mapping[str,float],
                              exposure: ExposureShape, engine: Any,
                              output_dir: str | Path, source_scope: str='SYNTHETIC_GENERATED',
                              fixed_precision_classes=None, interval_widths_days=None,
                              parent_ids=None, tie_groups=None) -> dict[str,Any]:
    """Execute one authorized key. Unsupported interval likelihood fails closed."""
    if source_scope!='SYNTHETIC_GENERATED':
        raise Stage1ExecutionError('historical event fitting is forbidden')
    rows,allowed=_read_manifest(manifest_path,manifest_sha256)
    key_info=_require_stage1_key(key,allowed)
    validate_stage1_authorization(manifest_path,manifest_sha256,authorization_path)
    request=next(r for r in rows if r['key_string']==key)
    if request.get('observation_id')!=observation_id or request.get('dgp_id')!=dgp_id:
        raise Stage1ExecutionError('request metadata differs from frozen manifest')
    seed=int(key_info['seed']); start=time.time()
    latent=simulate_synthetic_dgp(dgp_id=dgp_id,truth=truth,exposure=exposure,seed=seed)
    obs=apply_observation_path(latent,observation_id,seed=seed,precision_classes=fixed_precision_classes,
        interval_widths_days=interval_widths_days,parent_ids=parent_ids,tie_groups=tie_groups)
    base={'fit_request_id':key,'design_id':DESIGN_SHA256,'cell_id':key_info['cell_id'],
          'replication_id':int(key_info['replication_id']),'seed':seed,'observation_id':observation_id,
          'dgp_id':dgp_id,'input_sha256':sha256_bytes(np.asarray(latent,dtype='<f8').tobytes()),
          'configuration_sha256':sha256_bytes(canonical_json_bytes({'dgp':dgp_id,'observation':observation_id,'truth':dict(truth)})),
          'runner_sha256':sha256_file(__file__),'contract_sha256':DESIGN_SHA256,
          'attempted_denominator':int(len(latent)),'interval_eligible_denominator':int(obs.eligible_denominator),
          'fit_status':'NOT_RUN','failure_class':None,'convergence_status':'NOT_RUN',
          'profile_interval_status':'NOT_EVALUABLE','comparator_status':'NOT_RUN',
          'historical_fit_calls':0,'started_unix':start}
    if obs.diagnostic_only:
        base.update({'fit_status':'NOT_APPLICABLE_DIAGNOSTIC_ONLY','convergence_status':'DIAGNOSTIC_ONLY','comparator_status':'NOT_APPLICABLE','diagnostic_only':True})
    elif observation_id!='O0':
        base.update({'fit_status':'CONTRACT_BLOCKED','failure_class':'NO_FROZEN_INTERVAL_TIME_LIKELIHOOD_OR_SCENARIO_DRAW_RULE',
                     'convergence_status':'NOT_RUN_FAIL_CLOSED','comparator_status':'NOT_RUN','diagnostic_only':False})
    elif len(latent)==0:
        base.update({'fit_status':'FIT_FAILED','failure_class':'EMPTY_SYNTHETIC_EVENT_VECTOR','convergence_status':'TERMINAL_EMPTY_INPUT','comparator_status':'NOT_RUN'})
    else:
        fit=engine.fit_hawkes(np.asarray(latent,dtype=float),T1,mu_of_t=exposure.at,x0=(0.3,0.3,0.6))
        params=[float(v) for v in fit.x]
        base.update({'fit_status':'SUCCESS' if bool(fit.success) else 'FIT_FAILED',
            'convergence_status':str(fit.message),'parameters':params,
            'mu_hat':params[0],'alpha_hat':params[1],'beta_hat':params[2],
            'eta_hat':params[1]/params[2] if params[2]>0 else None,
            'branching_hat':params[1]/params[2] if params[2]>0 else None,
            'objective_value':float(fit.fun),'iterations':int(getattr(fit,'nit',0)),
            'function_evaluations':int(getattr(fit,'nfev',0))})
        if bool(fit.success):
            base['profile_interval']=profile_eta_for_estimate(params,latent,engine=engine,exposure_shape=exposure.at)
            base['profile_interval_status']=base['profile_interval'].get('status')
            base['multi_start']=multi_start_fit(latent,engine=engine,exposure_shape=exposure.at)
            base['compensator']=compensator_increments(params,latent,exposure=exposure)
            base['comparator']=exposure_poisson_loglik(latent,exposure)
            base['comparator_status']='PAIRED_SAME_SYNTHETIC_INPUT'
        else:
            base['failure_class']='OPTIMIZER_REPORTED_FAILURE'
    base['finished_unix']=time.time()
    base=_json_safe(base)
    base['terminal_sha256']=sha256_bytes(canonical_json_bytes(base))
    _atomic_json(Path(output_dir)/f'{hashlib.sha256(key.encode()).hexdigest()}.json',base)
    return base


def execute_qualification_request(*, qualification_key: str, observation_id: str,
                                  dgp_id: str, truth: Mapping[str,float],
                                  exposure: ExposureShape, engine: Any,
                                  output_dir: str | Path, fixture_times=None,
                                  authorization_path: str | Path | None = None,
                                  expected_authorization_sha256: str | None = None,
                                  expected_successor_runner_sha256: str | None = None,
                                  precision_classes=None, interval_widths_days=None,
                                  parent_ids=None, tie_groups=None) -> dict[str,Any]:
    """Run one isolated engineering key outside all historical/study keyspaces."""
    if not qualification_key.startswith('MODEL3_C54_EXEC_QUAL_'):
        raise Stage1ExecutionError('qualification key must use isolated execution-qualification namespace')
    if any(token in qualification_key for token in ('K59','K141','STAGE1')):
        raise Stage1ExecutionError('qualification key collides with a protected study keyspace')
    if authorization_path is None or expected_authorization_sha256 is None or expected_successor_runner_sha256 is None:
        raise Stage1ExecutionError('explicit qualification authorization is required before work')
    validate_requalification_authorization(
        authorization_path=authorization_path,
        expected_authorization_sha256=expected_authorization_sha256,
        qualification_key=qualification_key, observation_id=observation_id,
        output_dir=output_dir,
        expected_successor_runner_sha256=expected_successor_runner_sha256,
    )
    seed=int.from_bytes(hashlib.sha256(qualification_key.encode()).digest()[:8],'big')
    latent=(np.asarray(fixture_times,dtype=float) if fixture_times is not None else
            simulate_synthetic_dgp(dgp_id=dgp_id,truth=truth,exposure=exposure,seed=seed))
    observation=apply_observation_path(latent,observation_id,seed=seed,
        precision_classes=precision_classes,interval_widths_days=interval_widths_days,
        parent_ids=parent_ids,tie_groups=tie_groups)
    result={'qualification_key':qualification_key,'dgp_id':dgp_id,'observation_id':observation_id,
        'seed':seed,'input_sha256':sha256_bytes(np.asarray(latent,dtype='<f8').tobytes()),
        'attempted_denominator':int(len(latent)),'interval_eligible_denominator':observation.eligible_denominator,
        'historical_fit_calls':0,'diagnostic_only':observation.diagnostic_only,
        'terminal':True,'fit_status':'NOT_RUN','failure_class':None}
    if observation.diagnostic_only:
        result.update({'fit_status':'NOT_APPLICABLE_DIAGNOSTIC_ONLY','terminal_status':'DIAGNOSTIC_ONLY'})
    elif observation_id!='O0':
        result.update({'fit_status':'CONTRACT_BLOCKED','failure_class':'NO_FROZEN_INTERVAL_TIME_LIKELIHOOD_OR_SCENARIO_DRAW_RULE',
                       'terminal_status':'BLOCKED_BEFORE_FIT','observed_interval_count':sum(a!=b for a,b in zip(observation.time_start,observation.time_end))})
    elif len(latent)==0:
        result.update({'fit_status':'FIT_FAILED','failure_class':'EMPTY_SYNTHETIC_EVENT_VECTOR','terminal_status':'FIT_FAILED'})
    else:
        fit=engine.fit_hawkes(np.asarray(latent,dtype=float),T1,mu_of_t=exposure.at,x0=(0.3,0.3,0.6))
        params=[float(v) for v in fit.x]
        result.update({'fit_status':'SUCCESS' if bool(fit.success) else 'FIT_FAILED',
            'convergence_status':str(fit.message),'parameters':params,'mu_hat':params[0],
            'alpha_hat':params[1],'beta_hat':params[2],
            'eta_hat':params[1]/params[2] if params[2]>0 else None,
            'objective_value':float(fit.fun),'iterations':int(getattr(fit,'nit',0)),
            'function_evaluations':int(getattr(fit,'nfev',0)),'terminal_status':'FIT_TERMINAL'})
        if bool(fit.success):
            result.update({'profile_interval':profile_eta_for_estimate(params,latent,engine=engine,exposure_shape=exposure.at),
                'multi_start':multi_start_fit(latent,engine=engine,exposure_shape=exposure.at),
                'compensator':compensator_increments(params,latent,exposure=exposure),
                'comparator':exposure_poisson_loglik(latent,exposure),
                'comparator_status':'PAIRED_SAME_SYNTHETIC_INPUT'})
    result=_json_safe(result)
    result['output_sha256']=sha256_bytes(canonical_json_bytes(result))
    _atomic_json(Path(output_dir)/f'{hashlib.sha256(qualification_key.encode()).hexdigest()}.json',result)
    return result


def validate_execution_authority(*, manifest_path: str, manifest_sha256: str,
                                 authorization_path: str, design_sha256: str=DESIGN_SHA256) -> dict[str,Any]:
    if design_sha256!=DESIGN_SHA256: raise Stage1ExecutionError('wrong Candidate-54 frozen design identity')
    auth=validate_stage1_authorization(manifest_path,manifest_sha256,authorization_path)
    return {**auth,'design_sha256':design_sha256,'execution_mode':'STAGE1_ONLY','historical_fit_permitted':False}


def execute_batch(*, request_keys: list[str], allowed_keys: set[str], output_root: str | Path,
                  worker, stop_after: int | None=None, heartbeat_seconds: float=1.0) -> dict[str,Any]:
    """Sequential atomic terminal store with resumable exact-key checkpoints."""
    if len(request_keys)!=len(set(request_keys)) or not set(request_keys)<=allowed_keys:
        raise Stage1ExecutionError('batch contains duplicate or out-of-stage keys')
    root=Path(output_root); root.mkdir(parents=True,exist_ok=True)
    terminal_dir=root/'terminal'; terminal_dir.mkdir(exist_ok=True)
    checkpoint=root/'checkpoint.json'; heartbeat=root/'heartbeat.json'; progress=root/'progress.json'
    stored={}
    for file in terminal_dir.glob('*.json'):
        item=json.loads(file.read_text(encoding='utf-8')); key=item.get('fit_request_id') or item.get('qualification_key')
        if key not in allowed_keys or key not in request_keys: raise Stage1ExecutionError('stored terminal key is outside this batch')
        if key in stored: raise Stage1ExecutionError('duplicate terminal result for request key')
        stored[key]=item
    order={k:i for i,k in enumerate(request_keys)}
    completed=set(stored); pending=[k for k in request_keys if k not in completed]
    prior={}
    if checkpoint.exists():
        prior=json.loads(checkpoint.read_text(encoding='utf-8'))
        if prior.get('requested_keys_sha256')!=sha256_bytes(canonical_json_bytes(request_keys)):
            raise Stage1ExecutionError('checkpoint identity does not match exact request order')
        if set(prior.get('stored_terminal_keys',[]))!=completed:
            raise Stage1ExecutionError('checkpoint and terminal store disagree')
    limit=len(pending) if stop_after is None else max(0,min(int(stop_after),len(pending)))
    executed=0; last_heartbeat=0.0
    for key in pending[:limit]:
        result=worker(key)
        result=dict(result); result['fit_request_id']=key
        if result.get('historical_fit_calls',0)!=0: raise Stage1ExecutionError('historical fit counter must remain zero')
        target=terminal_dir/f'{hashlib.sha256(key.encode()).hexdigest()}.json'
        _atomic_json(target,_json_safe(result)); stored[key]=result; completed.add(key); executed+=1
        now=time.time()
        if now-last_heartbeat>=heartbeat_seconds:
            _atomic_json(heartbeat,{'updated_unix':now,'stored':len(completed),'requested':len(request_keys),'pending':len(request_keys)-len(completed)})
            last_heartbeat=now
        _atomic_json(progress,{'stored':len(completed),'requested':len(request_keys),'pending':len(request_keys)-len(completed),'last_key':key})
        _atomic_json(checkpoint,{'schema_version':1,'requested_keys_sha256':sha256_bytes(canonical_json_bytes(request_keys)),
            'stored_terminal_keys':sorted(completed,key=order.__getitem__),'pending_keys': [x for x in request_keys if x not in completed],
            'controlled_stop':len(completed)<len(request_keys)})
    if not checkpoint.exists():
        _atomic_json(checkpoint,{'schema_version':1,'requested_keys_sha256':sha256_bytes(canonical_json_bytes(request_keys)),
            'stored_terminal_keys':sorted(completed,key=order.__getitem__),'pending_keys':[x for x in request_keys if x not in completed],
            'controlled_stop':len(completed)<len(request_keys)})
    return {'requested':len(request_keys),'stored':len(completed),'terminal':len(completed),
            'pending':len(request_keys)-len(completed),'work_units_executed':executed,
            'controlled_stop':len(completed)<len(request_keys),'checkpoint_sha256':sha256_file(checkpoint)}


def main(argv: list[str] | None=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('execute-stage1',),required=True)
    parser.add_argument('--manifest',required=True); parser.add_argument('--manifest-sha256',required=True)
    parser.add_argument('--authorization',required=True); parser.add_argument('--design-sha256',default=DESIGN_SHA256)
    parser.add_argument('--output-root',required=True)
    args=parser.parse_args(argv)
    try:
        validate_execution_authority(manifest_path=args.manifest,manifest_sha256=args.manifest_sha256,
            authorization_path=args.authorization,design_sha256=args.design_sha256)
        rows,_=_read_manifest(args.manifest,args.manifest_sha256)
        paths=sorted({r.get('observation_id','') for r in rows})
        unresolved=[p for p in paths if p not in {'O0','O6'}]
        if unresolved:
            raise Stage1ExecutionError('execution safely withheld before work: frozen C1 estimator has no authorized interval-time likelihood or draw rule for '+','.join(unresolved))
        raise Stage1ExecutionError('execution coordinator requires a full per-cell frozen DGP configuration; no work was launched')
    except (Stage1ExecutionError,ObservationPathError,OSError,ValueError,KeyError) as exc:
        print(json.dumps({'status':'EXECUTION_BLOCKED_BEFORE_WORK','error':str(exc),'work_units_executed':0,'simulation_calls':0,'fit_calls':0,'historical_fit_calls':0},sort_keys=True))
        return 2


if __name__=='__main__': raise SystemExit(main())

