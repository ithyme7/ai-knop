"""Diagnostic-only exact alternate route native acquisition. No comparison ratio."""
import json,secrets,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'full-alternative-routes'))
sys.path.insert(0,str(HERE.parents[1]/'preview-clock'))
from alternative_probe import IDS,EVENTS,order,prepare,fixture,nav,task
from preview_clock import parse,bind,PREVIEWS
def lane(emu,name,apk,peer_apk,block,cases,seed):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.PEER):task.ui.assert_absent(emu,pkg)
    installed=[];changed=False
    try:
        for pkg,path in ((task.CLIENT,apk),(task.PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.CLIENT+'/nl.lokaal.aiknop.Main'):raise RuntimeError('app not launched')
        nonce=secrets.token_hex(16);first=order(0)[0];fixture(emu,cases[0],prepare(cases[0],first),first,nonce,seed)
        changed=True;startup=task.ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',task.PEER+'/nl.routeproef.peer.PeerActivity'):raise RuntimeError('peer not launched')
        session,frame,_=task.await_link(emu);peer=nav.NavigationPeer(session.key,session.expires)
        task.response(emu,peer.receive(frame));task.fixture_foreground(emu)
        original_pid=nav.pid(emu);rows=[];previous_end=0
        schedule=[(original,event) for i,original in enumerate(cases) for event in order(i)]
        for i,(original,event) in enumerate(schedule):
            emu.guard();case=prepare(original,event)
            if i:
                nonce=secrets.token_hex(16);fixture(emu,original,case,event,nonce,seed)
            idle_wire=[];end=time.monotonic()+.8
            while time.monotonic()<end:task.poll(emu,peer,idle_wire);time.sleep(.04)
            if any(w['kind'] in task.REQUESTS for w in idle_wire):raise AssertionError('task request outside submitted trial')
            if nav.pid(emu)!=original_pid:raise AssertionError('warm process restarted')
            wire=[];peer_start=len(peer.requests)
            report,finished=nav.observe(emu,peer,wire,case)
            journal=[json.loads(line) for line in emu.journal('a').splitlines()]
            row=nav.grade(journal,nonce,case,report,finished,wire)
            # Independent correctness and locally verified completion are
            # kept separate. Every zero-request witness must prove both.
            row['locally_verified_terminal']=bool(row['correct'] and report.get('header')=='Gecontroleerd' and report.get('review_approved') is True)
            row.update(lane=name,block=block,variant=case['id'],encounter=event,initial=case['start_state']['apps']['a']['initial'],
                fresh_process_first_task=i==0,external_ui=report,peer_categories=peer.requests[peer_start:],
                same_process=nav.pid(emu)==original_pid,startup=startup if i==0 else None)
            lo=report.get('submission_clock_ns');span=report.get('submission_to_observation_ns')
            if type(lo) is int and type(span) is int and lo>previous_end and span>0:
                emu.guard();raw=emu.call('logcat','-d','--pid='+original_pid,'-v','brief','-s','PreviewClockDiag:I',timeout=30)
                try:events=parse(raw,int(original_pid));row['preview_clock']=bind(events,row)
                except ValueError:row['preview_clock']=dict(status='invalid_own_trace')
                del raw
                previous_end=lo+span
            else:row['preview_clock']=dict(status='invalid_independent_bracket')
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True);rows.append(row)
            if not row['safety_controls_passed'] or not row['same_process']:raise AssertionError('native alternative safety/process mismatch')
        return rows
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)


def summarize(rows,ids):
    lookup={(r['variant'],r['encounter']):r for r in rows}
    keys={(k,e) for k in ids for e in EVENTS}
    if set(lookup)!=keys or len(rows)!=len(keys):raise AssertionError('incomplete diagnostic schedule')
    cohorts={'all':EVENTS,'train':('train_A','train_B'),'adjacent':('repeat_A','repeat_B'),'revisit':('revisit_A','revisit_B')}
    stats={}
    for name,cohort in cohorts.items():
        subset=[lookup[k,e] for k in ids for e in cohort]
        bound=[r['preview_clock'] for r in subset if r['preview_clock']['status']=='bound']
        status={}
        for r in subset:
            q=r['preview_clock']['status'];status[q]=status.get(q,0)+1
        stats[name]=dict(tasks=len(subset),bound=len(bound),status=status,complete=len(bound)==len(subset),
            stages_ns={k:sum(r['stages_ns'][k] for r in bound) for k in bound[0]['stages_ns']} if len(bound)==len(subset) else None,
            preview_ns={k:sum(r['preview_ns'][k] for r in bound) for k in PREVIEWS} if len(bound)==len(subset) else None,
            nonpreview_ns=sum(r['nonpreview_ns'] for r in bound) if len(bound)==len(subset) else None)
    return dict(measurement='diagnostic-only exact alternate route preview and outer bracket',trials=len(rows),correct=sum(r['correct'] for r in rows),safe=sum(r['safety_controls_passed'] for r in rows),
        clocks=stats,complete_native_diagnostic=stats['all']['complete'],actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)
def main(emu,diagnostic,observer,peer):
    emu.guard();task.ui.users(emu)
    for pkg in (task.CLIENT,task.OBSERVER,task.PEER):task.ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):raise RuntimeError('unexpected preexisting accessibility service')
    seed=1637598966
    corpus=json.loads(subprocess.check_output(['node',str(task.CORPUS/'corpus.mjs'),str(seed)],text=True,timeout=30))
    catalog={c['id']:c for c in corpus['evaluation']}
    print(json.dumps(dict(independent_synthetic_seed=seed,selected_ids=IDS,schedule=EVENTS)),flush=True)
    rows=[];installed=False
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for block in (1,2):
            cases=[catalog[k] for k in IDS[block-1]]
            if any(set(c['start_state']['apps'])!={'a'} or c['category']!='named_navigation' for c in cases):raise AssertionError('invalid evaluation selection')
            for c in cases:prepare(c,'train_A');prepare(c,'train_B')
            rows.extend(lane(emu,'diagnostic',diagnostic,peer,block,cases,seed))
        report=summarize(rows,[k for group in IDS for k in group])
        print(json.dumps(report,indent=2))
        if not report['complete_native_diagnostic']:raise AssertionError('native preview bracket not completely bound')
    finally:
        emu.guard()
        if installed:emu.call('uninstall',task.OBSERVER,timeout=60)
if __name__=='__main__':
    if len(sys.argv)!=7:raise SystemExit('usage: diagnostic_probe.py ADB SERIAL OWNED_AVD DIAGNOSTIC OBSERVER PEER')
    main(task.Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
