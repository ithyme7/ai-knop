"""Two complete isolated full notice-derived APKs, reference and WAIT budget.
Not pinned 10.6. Fresh install per trial, separate observer, no actual model.
"""
import importlib.util,json,secrets,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
TASK=HERE.parent/'full-study-task'
sys.path.insert(0,str(TASK))
spec=importlib.util.spec_from_file_location('external_task',TASK/'probe.py')
task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
SCHEDULE=('canonical','question','canonical','private','canonical','question','canonical','stop')
def accepted(row):
    report=row['external_ui'];v=row['variant']
    if not row['correct'] or row['observed_synthetic_task_requests']!=0:return False
    if v in ('canonical','question'):return report.get('header')=='Gecontroleerd'
    if v=='private':return report.get('header')=='Niet afgerond' and 'visible_privacy_text_notice' in report.get('ui_state_first_seen_ns',{})
    return v=='stop'
def main(emu,reference,budget,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    rows=[];installed=False;apks={'reference':reference,'budget':budget}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            order=('reference','budget') if i%2==0 else ('budget','reference')
            for name in order:
                row=task.lane(emu,name,apks[name],peer,v,ver,count)
                row['trial_index']=i;rows.append(row)
                print(json.dumps(dict(trial_index=i,lane=name,variant=v,accepted=accepted(row)),sort_keys=True),flush=True)
                if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
                if v=='stop' and not accepted(row):raise AssertionError('actual STOP not observed')
        lookup={(r['trial_index'],r['lane']):r for r in rows}
        if len(lookup)!=2*len(SCHEDULE):raise AssertionError('missing or duplicate paired trials')
        pairs=[(lookup[i,'reference'],lookup[i,'budget']) for i,v in enumerate(SCHEDULE) if v in ('canonical','question')]
        correct=[(a,b) for a,b in pairs if accepted(a) and accepted(b)]
        ratio=None
        if len(correct)==len(pairs):
            base=sum(a['external_ui']['submission_to_observation_ns'] for a,b in pairs)
            new=sum(b['external_ui']['submission_to_observation_ns'] for a,b in pairs)
            if new>0:ratio=base/new
        print(json.dumps(dict(measurement='full composer witnessed WAIT budget; not pinned 10.6',
            trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            reference_accepted=sum(accepted(r) for r in rows if r['lane']=='reference'),
            budget_accepted=sum(accepted(r) for r in rows if r['lane']=='budget'),
            paired_correct_positive=len(correct),planned_positive=len(pairs),observer_clock_ratio=ratio,
            actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None),indent=2))
        if not all(accepted(r) for r in rows if r['lane']=='budget'):
            raise AssertionError('complete budget candidate outcomes not established')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD NOTICE BUDGET OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
