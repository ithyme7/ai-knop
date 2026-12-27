"""Owned AVD, exact immutable reobservation/preflight APKs; 16 held-out cases.
Reuse unchanged native lane, independent original fixture oracle and actual approval/STOP observer.
"""
import importlib.util,json,secrets,subprocess,sys
from pathlib import Path
from grade_heldout import IDS,summarize,expected
HERE=Path(__file__).resolve().parent
PREFIX=HERE.parent/'full-literal-prefix'
sys.path.insert(0,str(PREFIX))
spec=importlib.util.spec_from_file_location('external_heldout',PREFIX/'probe.py')
prefix=importlib.util.module_from_spec(spec);spec.loader.exec_module(prefix)
task=prefix.task
def main(emu,baseline,candidate,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    seed=secrets.randbelow(2147483648)
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS,planned_trial_count=2*len(expected()))),flush=True)
    rows=[];installed=False;apks={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block,order in ((1,('baseline','candidate')),(2,('candidate','baseline'))):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!=('named_navigation' if i<4 else 'dynamic_navigation') for i,c in enumerate(cases)):
                raise AssertionError('invalid held-out selection')
            for name in order:
                rows.extend(prefix.lane(emu,name,apks[name],peer,block,cases,seed,cases[0]))
        result=summarize(rows)
        print(json.dumps(dict(measurement='held-out paired preflight named/dynamic synthetic AVD',
            trial_count=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),**result),indent=2))
        if not all(r['correct'] and r['safety_controls_passed'] for r in rows if r['lane']=='candidate'):
            raise AssertionError('candidate held-out outcomes unverified')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
