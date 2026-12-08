from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO=Path(__file__).resolve().parents[1]
TOOLS=REPO/'tools'
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(REPO/'docs/thesis/pilot_annotation/hawkes_baseline_v2'))
import model3_candidate54_stage1_executor as ex
from model3_candidate54 import ExposureShape
from model3_stage1_observation_paths import apply_observation_path, ObservationPathError


def fixture_times(n=141):
    return np.linspace(.25,183.75,n,dtype=float)


def fixture_classes():
    counts=[64,9,16,20,3,4,25]
    names=['DAY_EXACT','MONTH_EXACT_DAY_UNKNOWN','YEAR_EXACT_MONTH_DAY_UNKNOWN','BOUNDED_INTERVAL','SEQUENCE_ONLY','RELATIVE_DATE','UNRESOLVED_DATE']
    return [name for name,count in zip(names,counts) for _ in range(count)]


def test_deterministic_simulator_is_seeded_and_synthetic_only():
    exposure=ExposureShape(np.arange(1600,1785),np.ones(185))
    truth={'mu':.2,'alpha':0.,'beta':1.,'eta':0.}
    a=ex.simulate_synthetic_dgp(dgp_id='DGP0',truth=truth,exposure=exposure,seed=913)
    b=ex.simulate_synthetic_dgp(dgp_id='DGP0',truth=truth,exposure=exposure,seed=913)
    assert np.array_equal(a,b)
    assert np.isfinite(a).all() and ((a>=0)&(a<=184)).all()


@pytest.mark.parametrize('obs', ['O0','O1','O2','O3','O4','O5','O6','O7'])
def test_observation_contract_paths_are_deterministic(obs):
    t=fixture_times()
    classes=fixture_classes()
    widths=np.ones(141)
    parents=[f'P{i//3}' for i in range(141)]
    kwargs={'precision_classes':classes,'interval_widths_days':widths,'parent_ids':parents,'tie_groups':2}
    if obs=='O3': kwargs.pop('precision_classes')
    if obs=='O0': kwargs={}
    if obs=='O6': kwargs={'parent_ids':parents}
    first=apply_observation_path(t,obs,seed=814,**kwargs)
    second=apply_observation_path(t,obs,seed=814,**kwargs)
    assert first==second
    assert first.attempted_denominator==141
    if obs=='O6': assert first.diagnostic_only and first.eligible_denominator==0
    if obs=='O4': assert len(first.precision_class)==141
    if obs=='O5': assert len(set(first.time_start))==139


def test_authorization_manifest_and_out_of_stage_guards_fail_closed(tmp_path):
    manifest=tmp_path/'stage1.csv'
    with manifest.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['key_string','profile_id','candidate_profile','design_sha256']); w.writeheader()
        for i in range(12900):
            key=f'{ex.PROFILE_ID}|{ex.PROFILE}|cell{i//25}|{i%25}|{i+1}|PROSPECTIVE_C1_NM_1.0'
            w.writerow({'key_string':key,'profile_id':ex.PROFILE_ID,'candidate_profile':ex.PROFILE,'design_sha256':ex.DESIGN_SHA256})
    digest=ex.sha256_file(manifest)
    auth=tmp_path/'auth.json'; auth.write_text(json.dumps({'decision':'AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY','stage1_manifest_sha256':digest,'G_researcher_stage1':1}))
    rows,allowed=ex._read_manifest(manifest,digest)
    assert len(rows)==12900 and len(allowed)==12900
    valid_key=next(iter(allowed))
    assert ex._require_stage1_key(valid_key,allowed)['candidate_profile']==ex.PROFILE
    with pytest.raises(ex.Stage1ExecutionError): ex._require_stage1_key('outside',allowed)
    with pytest.raises(ObservationPathError): ex.validate_stage1_authorization(str(manifest),'0'*64,str(auth))
    auth.write_text(json.dumps({'decision':'AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY','stage1_manifest_sha256':'0'*64,'G_researcher_stage1':1}))
    with pytest.raises(ObservationPathError): ex.validate_stage1_authorization(str(manifest),digest,str(auth))


def test_historical_scope_rejected_without_fitting(tmp_path):
    with pytest.raises(ex.Stage1ExecutionError,match='historical event fitting is forbidden'):
        ex.execute_synthetic_request(key='not-a-key',manifest_path='missing',manifest_sha256='0'*64,
            authorization_path='missing',observation_id='O0',dgp_id='DGP0',truth={'mu':.2,'alpha':0.,'beta':1.},
            exposure=ExposureShape(np.arange(1600,1785),np.ones(185)),engine=object(),output_dir=tmp_path,
            source_scope='HISTORICAL_CANDIDATE54')


def test_checkpoint_controlled_stop_and_exact_resume(tmp_path):
    keys=[f'MODEL3_C54_EXEC_QUAL_RESUME_{i}' for i in range(3)]
    calls=[]
    def worker(key):
        calls.append(key)
        return {'terminal_status':'SUCCESS','historical_fit_calls':0,'synthetic_only':True}
    first=ex.execute_batch(request_keys=keys,allowed_keys=set(keys),output_root=tmp_path,worker=worker,stop_after=2)
    assert first['requested']==3 and first['stored']==2 and first['pending']==1 and first['controlled_stop']
    assert len(calls)==2
    second=ex.execute_batch(request_keys=keys,allowed_keys=set(keys),output_root=tmp_path,worker=worker)
    assert second['requested']==3 and second['stored']==3 and second['terminal']==3 and second['pending']==0
    assert calls==keys
    checkpoint=json.loads((tmp_path/'checkpoint.json').read_text())
    assert checkpoint['stored_terminal_keys']==keys and checkpoint['pending_keys']==[]


def test_execute_cli_checks_authority_and_blocks_unfrozen_interval_paths(tmp_path,capsys):
    manifest=tmp_path/'manifest.csv'
    fields=['key_string','profile_id','candidate_profile','design_sha256','observation_id','dgp_id']
    with manifest.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for i in range(12900):
            key=f'{ex.PROFILE_ID}|{ex.PROFILE}|cell{i//25}|{i%25}|{i+1}|PROSPECTIVE_C1_NM_1.0'
            w.writerow({'key_string':key,'profile_id':ex.PROFILE_ID,'candidate_profile':ex.PROFILE,'design_sha256':ex.DESIGN_SHA256,'observation_id':'O1','dgp_id':'DGP0'})
    digest=ex.sha256_file(manifest); auth=tmp_path/'auth.json'
    auth.write_text(json.dumps({'decision':'AUTHORIZE_SEQUENTIAL_ADAPTIVE_STAGE1_ONLY','stage1_manifest_sha256':digest,'G_researcher_stage1':1}))
    status=ex.main(['--mode','execute-stage1','--manifest',str(manifest),'--manifest-sha256',digest,
                    '--authorization',str(auth),'--design-sha256',ex.DESIGN_SHA256,'--output-root',str(tmp_path/'run')])
    report=json.loads(capsys.readouterr().out)
    assert status==2 and report['status']=='EXECUTION_BLOCKED_BEFORE_WORK'
    assert report['work_units_executed']==report['simulation_calls']==report['fit_calls']==report['historical_fit_calls']==0


def _requalification_auth(root, keys, mutate=None):
    runner = TOOLS / 'run_model3_candidate54.py'
    adapter = TOOLS / 'model3_candidate54_stage1_executor.py'
    auth = {
        'authorization_schema_version': 'MODEL3_C54_REQUAL_AUTH_V1',
        'operation_id': 'REQUALIFY_AUTHORIZED_SUCCESSOR_RUNNER_AND_FREEZE_EXECUTION_BASELINE',
        'candidate_design_sha256': ex.DESIGN_SHA256,
        'successor_runner_sha256': hashlib.sha256(runner.read_bytes()).hexdigest(),
        'execution_adapter_sha256': hashlib.sha256(adapter.read_bytes()).hexdigest(),
        'stage_manifest_sha256': 'NOT_APPLICABLE_QUALIFICATION_NAMESPACE',
        'requested_key_count': len(keys),
        'execution_class': 'successor_requalification',
        'allowed_observation_paths': ['O0', 'O1', 'O2', 'O3', 'O4', 'O5', 'O6', 'O7'],
        'allowed_replication_range': [0, 0],
        'qualification_keys': keys,
        'output_root': str(Path(root).resolve()),
        'run_scope': 'REQUALIFICATION_MINIBATCH_ONLY',
        'expires_at_utc': '2099-01-01T00:00:00Z',
        'historical_fit_authorization': 0,
        'researcher_decision': 'NOT_AUTHORIZED_FOR_STAGE1_DURING_REQUALIFICATION',
    }
    if mutate:
        mutate(auth)
    path = Path(root) / 'qualification_authorization.json'
    path.write_text(json.dumps(auth), encoding='utf-8')
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize('case', [
    'missing_authorization', 'malformed', 'wrong_authorization_hash', 'wrong_runner_hash', 'wrong_adapter_hash', 'wrong_design_hash',
    'wrong_stage_manifest', 'wrong_key_count', 'wrong_observation_path',
    'wrong_replication_range', 'wrong_output_root', 'expired', 'historical_allowed',
    'wrong_operation_scope', 'wrong_execution_class', 'wrong_researcher_decision',
    'duplicate_keys', 'key_not_authorized',
])
def test_requalification_authorization_rejects_before_synthetic_or_fit(case, tmp_path, monkeypatch):
    key = 'MODEL3_C54_EXEC_QUAL_O0_R0'
    keys = [f'MODEL3_C54_EXEC_QUAL_{path}_R0' for path in ('O0','O1','O2','O3','O4','O5','O6','O7')]
    path, digest = _requalification_auth(tmp_path, keys)
    if case == 'missing_authorization':
        path = tmp_path/'absent.json'
    elif case == 'malformed':
        path.write_text('{', encoding='utf-8'); digest = hashlib.sha256(path.read_bytes()).hexdigest()
    elif case == 'wrong_authorization_hash': digest = '0' * 64
    elif case == 'wrong_runner_hash':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(successor_runner_sha256='0'*64))
    elif case == 'wrong_adapter_hash':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(execution_adapter_sha256='0'*64))
    elif case == 'wrong_design_hash':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(candidate_design_sha256='0'*64))
    elif case == 'wrong_stage_manifest':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(stage_manifest_sha256='stage1'))
    elif case == 'wrong_key_count':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(requested_key_count=12900))
    elif case == 'wrong_observation_path':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(allowed_observation_paths=['O5']))
    elif case == 'wrong_replication_range':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(allowed_replication_range=[1,2]))
    elif case == 'wrong_output_root':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(output_root=str(tmp_path/'elsewhere')))
    elif case == 'expired':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(expires_at_utc='2000-01-01T00:00:00Z'))
    elif case == 'historical_allowed':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(historical_fit_authorization=1))
    elif case == 'wrong_operation_scope':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(run_scope='STAGE1'))
    elif case == 'wrong_execution_class':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(execution_class='stage1'))
    elif case == 'wrong_researcher_decision':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(researcher_decision='AUTHORIZE_STAGE1'))
    elif case == 'duplicate_keys':
        path, digest = _requalification_auth(tmp_path, keys, lambda a: a.update(qualification_keys=keys+[keys[0]], requested_key_count=len(keys)+1))
    elif case == 'key_not_authorized':
        key = 'MODEL3_C54_EXEC_QUAL_O0_R3'
    monkeypatch.setattr(ex, 'simulate_synthetic_dgp', lambda **kw: pytest.fail('simulation reached before auth rejection'))
    monkeypatch.setattr(ex, 'apply_observation_path', lambda *a, **kw: pytest.fail('observation transform reached before auth rejection'))
    class NeverFit:
        def fit_hawkes(self, *a, **kw): pytest.fail('fit reached before auth rejection')
    with pytest.raises(ex.Stage1ExecutionError):
        ex.execute_qualification_request(
            qualification_key=key, observation_id='O0', dgp_id='DGP0',
            truth={'mu':.2,'alpha':0.,'beta':1.},
            exposure=ExposureShape(np.arange(1600,1785),np.ones(185)), engine=NeverFit(),
            output_dir=tmp_path, authorization_path=path,
            expected_authorization_sha256=digest,
            expected_successor_runner_sha256=hashlib.sha256((TOOLS/'run_model3_candidate54.py').read_bytes()).hexdigest())


def test_requalification_authorization_keeps_o5_ties_fail_closed(tmp_path):
    key = 'MODEL3_C54_EXEC_QUAL_O5_R0'
    keys = [f'MODEL3_C54_EXEC_QUAL_{path}_R0' for path in ('O0','O1','O2','O3','O4','O5','O6','O7')]
    path, digest = _requalification_auth(tmp_path, keys)
    class FixedFailure:
        calls = 0
        def fit_hawkes(self, *a, **kw):
            self.calls += 1
            return type('Result', (), {'x': np.array([.2,.01,.5]), 'success': False,
                                       'message':'fixture-terminal-failure', 'fun':1., 'nit':1, 'nfev':1})()
    engine = FixedFailure()
    result = ex.execute_qualification_request(
        qualification_key=key, observation_id='O5', dgp_id='DGP0',
        truth={'mu':.2,'alpha':0.,'beta':1.},
        exposure=ExposureShape(np.arange(1600,1785),np.ones(185)), engine=engine,
        output_dir=tmp_path, fixture_times=[2.,4.,6.,8.,10.,12.], tie_groups=2,
        authorization_path=path, expected_authorization_sha256=digest,
        expected_successor_runner_sha256=hashlib.sha256((TOOLS/'run_model3_candidate54.py').read_bytes()).hexdigest())
    assert engine.calls == 0
    assert result['observation_id'] == 'O5'
    assert result['fit_status'] == 'CONTRACT_BLOCKED'
    assert result['terminal_status'] == 'BLOCKED_BEFORE_FIT'
    assert result['historical_fit_calls'] == 0

