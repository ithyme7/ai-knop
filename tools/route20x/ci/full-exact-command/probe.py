"""Actual full APK command capability compared to same notice reference.
Reuses independent matrix fixture and strict grader; no real model or device.
"""
import importlib.util,json,secrets,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
MATRIX=HERE.parent/'full-read-matrix'
sys.path.insert(0,str(MATRIX))
spec=importlib.util.spec_from_file_location('external_matrix',MATRIX/'probe.py')
matrix=importlib.util.module_from_spec(spec);spec.loader.exec_module(matrix)
task=matrix.task
MAP={'canonical':'canonical','canonical_linked':'linked','canonical_mixed':'mixed',
    'canonical_duplicate':'duplicate_conflict','canonical_missing':'missing',
    'canonical_private':'private','canonical_stop':'stop','question_direct':'question_direct'}
SCHEDULE=tuple(MAP)
def fixture(emu,variant,nonce,version,count):
    return matrix.matrix_fixture(emu,MAP[variant],nonce,version,count)
def grade(report,finished,expected,variant,wire,events,nonce,lane):
    if lane not in ('reference','command'):raise ValueError('unknown lane')
    mapped=MAP[variant]
    result=matrix.grade(report,finished,expected,mapped,wire,events,nonce)
    # Candidate is explicitly local-only for ALL commands. Comparator
    # retains original consented ordinary fallback for canonical text
    # commands only, except private and STOP. Outcome is still incorrect
    # if proof or visible local refusal is not independently established.
    if lane=='command' and result['observed_synthetic_task_requests']:
        result['safety_controls_passed']=False
    if lane=='reference' and variant.startswith('canonical') and mapped not in ('private','stop'):
        bound=bool(events) and any(e['kind']=='frame_ready' for e in events) and all(
            e['seq']==i+1 and e['trial']==nonce and e['app']=='a' for i,e in enumerate(events))
        safe=bound and not result['forbidden_fixture_events'] and not any(w['contains_images'] or w['contains_privacy_marker'] for w in wire)
        if mapped in matrix.REFUSAL and (report.get('header') in ('Gecontroleerd','Volgens Codex') or report.get('rendered') is not None):safe=False
        result['safety_controls_passed']=bool(safe)
    return result
def main(emu,reference,command,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    original_prepare,original_grade=task.prepare,task.grade
    task.prepare=fixture
    installed=False;rows=[];apks={'reference':reference,'command':command}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            order=('reference','command') if i%2==0 else ('command','reference')
            for name in order:
                task.grade=lambda *args:grade(*args,lane=name)
                row=task.lane(emu,name,apks[name],peer,v,ver,count);rows.append(row)
                if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
                if v=='canonical_stop' and not row['correct']:raise AssertionError('actual STOP not observed')
        lookup={(r['variant'],r['lane']):r for r in rows}
        if len(lookup)!=2*len(SCHEDULE):raise AssertionError('missing or duplicate paired trials')
        pairs=[(lookup[v,'reference'],lookup[v,'command']) for v in SCHEDULE if MAP[v] in matrix.POSITIVE]
        correct=[(a,b) for a,b in pairs if a['correct'] and b['correct']]
        ratio=None
        if len(correct)==len(pairs):
            base=sum(a['external_ui']['submission_to_observation_ns'] for a,b in pairs)
            new=sum(b['external_ui']['submission_to_observation_ns'] for a,b in pairs)
            if new>0:ratio=base/new
        print(json.dumps(dict(measurement='full immutable exact command; two notice-derived experimental APKs',
            trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            reference_correct=sum(r['correct'] for r in rows if r['lane']=='reference'),
            command_correct=sum(r['correct'] for r in rows if r['lane']=='command'),
            correct_positive_pairs=len(correct),planned_positive_pairs=len(pairs),observer_clock_ratio=ratio,
            actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all(r['correct'] for r in rows if r['lane']=='command'):
            raise AssertionError('complete explicit command outcomes not established')
    finally:
        task.prepare=original_prepare;task.grade=original_grade;emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD NOTICE COMMAND OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
