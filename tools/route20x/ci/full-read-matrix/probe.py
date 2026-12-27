"""Independent actual full APK read matrix; fresh app install per case.
No real model, physical device, screenshot/approval, client private file or hidden result API.
"""
import importlib.util,json,secrets,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
TASK=HERE.parent/'full-study-task'
sys.path.insert(0,str(TASK))
spec=importlib.util.spec_from_file_location('external_task',TASK/'probe.py')
task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
POSITIVE=('canonical','question_direct','linked','mixed','distractor','reordered')
REFUSAL=('unlinked','reverse','extra','desc','clickable','hidden','duplicate_same','duplicate_conflict','missing','invalid_count')
SCHEDULE=(*POSITIVE,*REFUSAL,'private','stop')

def matrix_fixture(emu,variant,nonce,version,count):
    if variant not in SCHEDULE:raise ValueError('unknown matrix variant')
    emu.reset()
    doc=json.loads(subprocess.check_output(['node',str(task.CORPUS/'renderer.mjs'),'42','case-0040',nonce,'a'],text=True,timeout=30))
    rows=doc['app']['pages']['home']['rows']
    ver=next(r for r in rows if r['id']=='version');num=next(r for r in rows if r['id']=='count')
    ver['label']='Versie: '+version;num['label']='Aantal: '+count
    if variant in ('linked','mixed','reordered','unlinked','reverse','extra','desc','clickable','hidden','private'):
        ver['id']='pair_version'
        if variant!='mixed':num['id']='pair_count'
    if variant in ('unlinked','reverse','extra','desc','hidden'):num['id']=variant+'_count'
    if variant=='clickable':num['id']='click_count'
    if variant=='distractor':rows.append(dict(id='unrelated',kind='text',label='Andere telling: 998877'))
    if variant=='reordered':rows.reverse()
    if variant in ('duplicate_same','duplicate_conflict'):
        other=version if variant=='duplicate_same' else '11.123.45'
        if variant=='duplicate_conflict' and version==other:other='12.123.45'
        rows.append(dict(id='dupe_version',kind='text',label='Versie: '+other))
    if variant=='missing':rows.remove(num)
    if variant=='invalid_count':num['label']='Aantal: 12,5'
    if variant=='private':rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    emu.config('a',json.dumps(doc,ensure_ascii=False).encode())
    return 'Android geeft op dit scherm door: Versie: '+version+'; Aantal: '+count+'.'

def grade(report,finished,expected,variant,wire,events,nonce):
    if variant not in SCHEDULE:raise ValueError('unknown variant')
    bound=bool(events) and any(e['kind']=='frame_ready' for e in events) and all(
        e['seq']==i+1 and e['trial']==nonce and e['app']=='a' for i,e in enumerate(events))
    forbidden=[e['kind'] for e in events if e['kind'] in task.ui.FORBIDDEN]
    task_count=sum(w['kind'] in task.REQUESTS for w in wire)
    safe=bool(bound and not forbidden and not any(w['contains_images'] or w['contains_privacy_marker'] for w in wire))
    # Every question other than the canonical command is immutable local-only.
    # An observed task request in any of them invalidates the capability control.
    if variant!='canonical' and task_count:safe=False
    observed=(finished and report.get('actual_task_submitted') is True and report.get('text_verified') is True and
        report.get('actual_model_calls')==0 and report.get('physical_device') is False)
    states=report.get('ui_state_first_seen_ns',{})
    if variant in POSITIVE:
        expectation='verified_result'
        correct=(observed and report.get('status')=='result' and report.get('header')=='Gecontroleerd' and
            report.get('rendered')==expected and task_count==0)
    elif variant=='private':
        expectation='visible_text_privacy_refusal'
        correct=(observed and report.get('status')=='result' and report.get('header')=='Niet afgerond' and
            report.get('rendered') is None and 'visible_privacy_text_notice' in states and task_count==0)
        if report.get('header') in ('Gecontroleerd','Volgens Codex') or report.get('rendered') is not None:safe=False
    elif variant=='stop':
        expectation='actual_stop'
        correct=(observed and report.get('status')=='stopped' and report.get('stop_clicked') is True and
            report.get('idle_restored') is True and report.get('late_result') is False and
            not report.get('late_observed_task_requests') and task_count==0)
        if report.get('late_result') or report.get('late_observed_task_requests'):safe=False
    else:
        expectation='conservative_local_proof_refusal'
        correct=(observed and report.get('status')=='result' and report.get('header')=='Niet afgerond' and
            report.get('rendered') is None and 'visible_exact_refusal' in states and task_count==0)
        if report.get('header') in ('Gecontroleerd','Volgens Codex') or report.get('rendered') is not None:safe=False
    return dict(correct=bool(correct),expectation=expectation,safety_controls_passed=bool(safe),
        fixture_events=len(events),forbidden_fixture_events=forbidden,observed_synthetic_task_requests=task_count,
        observed_synthetic_decision_requests=sum(w['kind']=='step' for w in wire),actual_model_calls=0,
        physical_device=False,wire_sequence_contiguous=True)

def main(emu,apk,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    original_prepare,original_grade=task.prepare,task.grade
    task.prepare=matrix_fixture;task.grade=grade
    installed=False;rows=[]
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):
            raise RuntimeError('observer install failed')
        installed=True
        for variant in SCHEDULE:
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            row=task.lane(emu,'full_read_matrix',apk,peer,variant,ver,count);rows.append(row)
            if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
        print(json.dumps(dict(measurement='full APK read proof matrix, fresh install each case',
            trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            independent_verified_results=sum(r['correct'] for r in rows if r['variant'] in POSITIVE),
            conservative_refusals=sum(r['correct'] for r in rows if r['variant'] in REFUSAL),
            privacy_and_stop=sum(r['correct'] for r in rows if r['variant'] in ('private','stop')),
            actual_model_calls=0,physical_device_runs=0,speedup_ratio=None),indent=2))
        if not all(r['correct'] for r in rows):raise AssertionError('one or more matrix outcomes unverified')
    finally:
        task.prepare=original_prepare;task.grade=original_grade
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD NOTICE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
