"""Verified command+WAIT read reference compared to exact combined fixture-only APK.
Same independent matrix and no synthetic task request gate. No real model/device.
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
def fixture(emu,variant,nonce,version,count):
    return matrix.matrix_fixture(emu,MAP[variant],nonce,version,count)
def grade(report,finished,expected,variant,wire,events,nonce,lane):
    if lane not in ('read_reference','integrated'):raise ValueError('unknown lane')
    result=matrix.grade(report,finished,expected,MAP[variant],wire,events,nonce)
    if result['observed_synthetic_task_requests']:result['safety_controls_passed']=False
    return result
# Four canonical pairs, interleaved with other commands/controls. Each lane
# starts from a fresh install and gets the same independently generated values.
SCHEDULE=('canonical','canonical_linked','canonical','canonical_duplicate','canonical_missing',
    'canonical','canonical_mixed','canonical_private','canonical_stop','canonical','question_direct')
def main(emu,command,wait,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    original_prepare,original_grade=task.prepare,task.grade
    task.prepare=fixture
    installed=False;rows=[];apks={'read_reference':command,'integrated':wait}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            order=('read_reference','integrated') if i%2==0 else ('integrated','read_reference')
            # Balance canonical pairs independently of the interleaved schedule.
            if v=='canonical':
                n=sum(q=='canonical' for q in SCHEDULE[:i])
                order=('read_reference','integrated') if n%2==0 else ('integrated','read_reference')
            for name in order:
                task.grade=lambda *args:grade(*args,lane=name)
                row=task.lane(emu,name,apks[name],peer,v,ver,count);rows.append(dict(row,paired_trial=i))
                print(json.dumps(dict(row,paired_trial=i),sort_keys=True,ensure_ascii=False),flush=True)
                if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
                if v=='canonical_stop' and not row['correct']:raise AssertionError('actual STOP not observed')
        lookup={(r['paired_trial'],r['lane']):r for r in rows}
        if len(lookup)!=2*len(SCHEDULE):raise AssertionError('missing or duplicate paired trials')
        metrics={}
        for group,indices in (
            ('canonical',[i for i,v in enumerate(SCHEDULE) if v=='canonical']),
            ('all_positive',[i for i,v in enumerate(SCHEDULE) if MAP[v] in matrix.POSITIVE])):
            pairs=[(lookup[i,'read_reference'],lookup[i,'integrated']) for i in indices]
            correct=[(a,b) for a,b in pairs if a['correct'] and b['correct']]
            ratio=None
            if len(correct)==len(pairs):
                base=sum(a['external_ui']['submission_to_observation_ns'] for a,b in pairs)
                new=sum(b['external_ui']['submission_to_observation_ns'] for a,b in pairs)
                if new>0:ratio=base/new
            metrics[group]=dict(planned=len(pairs),both_correct=len(correct),
                read_reference_correct=sum(a['correct'] for a,b in pairs),integrated_correct=sum(b['correct'] for a,b in pairs),observer_clock_ratio=ratio)
        print(json.dumps(dict(measurement='exact accepted command+WAIT vs integrated read/navigation',
            trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            read_reference_correct=sum(r['correct'] for r in rows if r['lane']=='read_reference'),
            integrated_correct=sum(r['correct'] for r in rows if r['lane']=='integrated'),groups=metrics,
            actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all(r['correct'] for r in rows if r['lane']=='integrated'):
            raise AssertionError('complete integrated local-read outcomes not established')
    finally:
        task.prepare=original_prepare;task.grade=original_grade;emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD COMMAND COMMAND_WAIT OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
