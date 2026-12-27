"""Original immutable native lane, identical task meaning, balanced verb changes."""
import importlib.util,json,secrets,subprocess,sys
from pathlib import Path
from grade_canonical import summarize,IDS
from canonical_form import planned,rephrase
HERE=Path(__file__).resolve().parent
PREFIX=HERE.parent/'full-literal-prefix'
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_canonical_destination',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
task=prefix.task
def lane(emu,name,apk,peer,block,cases,seed,negative):
    schedule=[(c['id'],encounter) for c in cases for encounter in ('first','repeat')]
    original=prefix.observe;index=0
    def observe(emu,peer,wire,case):
        nonlocal index
        if index<len(schedule):
            k,encounter=schedule[index]
            if case['id']!=k or any(case.get(flag) for flag in ('stop_control','changed_prefix_control','ready_control','named_negative')):raise AssertionError('original lane order changed')
            form=planned(k,encounter)
            case=dict(case,goal=rephrase(case['goal'],form))
        else:
            form='original'
        index+=1
        report,finished=original(emu,peer,wire,case)
        report['wording_form']=form
        return report,finished
    prefix.observe=observe
    try:return prefix.lane(emu,name,apk,peer,block,cases,seed,negative)
    finally:prefix.observe=original
def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648)
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS)),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('baseline','candidate')),(2,('candidate','baseline'))):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):raise AssertionError('invalid evaluation selection')
            for name in order:rows.extend(lane(emu,name,apks[name],peer,block,cases,seed,catalog['case-0000']))
        report=summarize(rows)
        print(json.dumps(dict(measurement='same exact destination cross-wording transfer; paired native AVD',**report),indent=2))
        if not report['acceptance_passed']:raise AssertionError('preregistered acceptance gates not met; no promotion')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
