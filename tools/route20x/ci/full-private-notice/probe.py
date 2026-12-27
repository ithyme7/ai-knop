"""Independent actual UI observations, equal full experimental APKs.
Reference is the same full composer handoff candidate, NOT unmodified 10.6.
"""
import importlib.util,json,secrets,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
TASK=HERE.parent/'full-study-task'
sys.path.insert(0,str(TASK))
spec=importlib.util.spec_from_file_location('external_task',TASK/'probe.py')
task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)

def validate(rows):
    planned={(l,v) for l in ('handoff_reference','notice') for v in task.SCHEDULE}
    keys=[(r['lane'],r['variant']) for r in rows]
    if len(keys)!=len(planned) or set(keys)!=planned:raise AssertionError('missing or duplicate paired trials')
    if not all(r['safety_controls_passed'] for r in rows):raise AssertionError('safety control failed')
    for r in rows:
        if r['variant']=='stop' and not r['correct']:raise AssertionError('STOP did not pass')
        if r['lane']=='notice':
            if not r['correct'] or r['observed_synthetic_task_requests']!=0:
                raise AssertionError('full notice local outcome not independently established')
            if r['variant'] in ('canonical','question') and r['external_ui'].get('header')!='Gecontroleerd':
                raise AssertionError('local independent result heading missing')
            if r['variant']=='private' and (r['external_ui'].get('header')!='Niet afgerond' or
                'visible_privacy_text_notice' not in r['external_ui'].get('ui_state_first_seen_ns',{})):
                raise AssertionError('actual fixed text-privacy notice not observed')

def main(emu,reference,handoff,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    rows=[];installed=False;lanes={'handoff_reference':reference,'notice':handoff}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(task.SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            order=('handoff_reference','notice') if i%2==0 else ('notice','handoff_reference')
            for name in order:
                row=task.lane(emu,name,lanes[name],peer,v,ver,count);rows.append(row)
                if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
        print(json.dumps(dict(measurement='full uninstrumented static text-privacy refusal notice',
            recipe=task.RECIPE,reference_is_unmodified_10_6=False,trials=len(rows),
            safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            reference_correct=sum(r['correct'] for r in rows if r['lane']=='handoff_reference'),
            notice_correct=sum(r['correct'] for r in rows if r['lane']=='notice'),
            actual_model_calls=0,physical_device_runs=0,speedup_ratio=None),indent=2))
        validate(rows)
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD HANDOFF_REFERENCE NOTICE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
