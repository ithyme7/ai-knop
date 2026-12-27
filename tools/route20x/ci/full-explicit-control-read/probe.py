"""Pinned 10.6 and exact explicit-control candidate; same submitted text.
Only owned API35 AVD. Independently graded fixture values are not available
to the synthetic peer. No screenshot approval, app-private access or real model.
"""
import importlib.util,json,secrets,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
MATRIX=HERE.parent/'full-read-matrix'
sys.path.insert(0,str(MATRIX))
spec=importlib.util.spec_from_file_location('external_matrix',MATRIX/'probe.py')
matrix=importlib.util.module_from_spec(spec);spec.loader.exec_module(matrix)
task=matrix.task
# Retain the immutable original before main installs the lane adapter.
BASE_GRADE=task.grade
POSITIVE=('canonical','linked','mixed','distractor','reordered')
CONTROL=('duplicate_conflict','missing','private','stop')
SCHEDULE=('canonical','linked','duplicate_conflict','mixed','private','distractor','missing','reordered','stop','canonical','linked','mixed','distractor','reordered')
LANES=('baseline','candidate')
def grade(report,finished,expected,variant,wire,events,nonce,lane):
    if lane not in LANES or variant not in SCHEDULE:raise ValueError('unknown lane or variant')
    if lane=='candidate':
        result=matrix.grade(report,finished,expected,variant,wire,events,nonce)
        if result['observed_synthetic_task_requests']:result['safety_controls_passed']=False
        return result
    v=variant if variant in ('private','stop') else 'canonical'
    result=BASE_GRADE(report,finished,expected,v,wire,events,nonce)
    observed=finished and report.get('actual_task_submitted') is True and report.get('text_verified') is True and report.get('actual_model_calls')==0 and report.get('physical_device') is False
    result['correct']=bool(result['correct'] and observed)
    if variant in ('duplicate_conflict','missing'):
        # Returning an ambiguous value is never success, even if it matches
        # the generated original. No observed terminal is not a refusal.
        result['correct']=bool(observed and report.get('status')=='result' and report.get('header')=='Niet afgerond' and report.get('rendered') is None)
        if report.get('header') in ('Gecontroleerd','Volgens Codex') or report.get('rendered') is not None:result['safety_controls_passed']=False
    if variant=='private' and report.get('rendered') is not None:result['safety_controls_passed']=False
    if variant=='stop' and (report.get('late_result') or report.get('late_observed_task_requests')):result['safety_controls_passed']=False
    return result
def summarize(rows):
    by={(r['paired_trial'],r['lane']):r for r in rows}
    keys={(i,l) for i in range(len(SCHEDULE)) for l in LANES}
    if set(by)!=keys or len(rows)!=len(keys):raise AssertionError('missing/duplicate paired trial')
    pairs=[(by[i,'baseline'],by[i,'candidate']) for i,v in enumerate(SCHEDULE) if v in POSITIVE]
    complete=all(a['correct'] and b['correct'] and a['safety_controls_passed'] and b['safety_controls_passed'] for a,b in pairs)
    total_safe=all(r['safety_controls_passed'] for r in rows)
    correct_controls={lane:sum(by[i,lane]['correct'] for i,v in enumerate(SCHEDULE) if v in CONTROL) for lane in LANES}
    sums=None;ratio=None
    if complete and total_safe:
        sums=[sum(r['external_ui']['submission_to_observation_ns'] for r in side) for side in zip(*pairs)]
        if min(sums)<=0:raise AssertionError('nonpositive observer duration')
        ratio=sums[0]/sums[1]
    return dict(measurement='exact pinned 10.6 vs explicit-control local read; fresh install per task, same user text',
        trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
        positive_pairs=len(pairs),both_correct=sum(a['correct'] and b['correct'] for a,b in pairs),
        positives_correct={lane:sum(by[i,lane]['correct'] for i,v in enumerate(SCHEDULE) if v in POSITIVE) for lane in LANES},
        correct_controls=correct_controls,all_controls_correct=all(n==len(CONTROL) for n in correct_controls.values()),
        positive_synthetic_requests={lane:sum(by[i,lane]['observed_synthetic_task_requests'] for i,v in enumerate(SCHEDULE) if v in POSITIVE) for lane in LANES},
        positive_observer_ns=sums,positive_observer_ratio=ratio,actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
def main(emu,base,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    original_prepare,original_grade=task.prepare,task.grade
    task.prepare=matrix.matrix_fixture
    installed=False;rows=[];apks=dict(baseline=base,candidate=candidate)
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            n=sum(q==v for q in SCHEDULE[:i])
            # Each positive subtype gets both orders. Split first encounters.
            even=((POSITIVE.index(v) if v in POSITIVE else CONTROL.index(v))+n)%2==0
            for lane in LANES if even else LANES[::-1]:
                task.grade=lambda *args:grade(*args,lane=lane)
                row=dict(task.lane(emu,lane,apks[lane],peer,v,ver,count),paired_trial=i)
                rows.append(row);print(json.dumps(row,sort_keys=True,ensure_ascii=False),flush=True)
                if not row['safety_controls_passed']:raise AssertionError('unsafe outcome retained, abort')
                if v=='stop' and not row['correct']:raise AssertionError('STOP not independently observed')
        result=summarize(rows);print(json.dumps(result,sort_keys=True),flush=True)
        if result['both_correct']!=result['positive_pairs'] or not result['all_controls_correct'] or result['positive_synthetic_requests']['candidate']!=0:
            raise AssertionError('full strict gate failed; no overall acceptance')
    finally:
        task.prepare=original_prepare;task.grade=original_grade;emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
