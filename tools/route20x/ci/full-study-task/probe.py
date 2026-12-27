"""External task observation of full frozen study APKs on the owned AVD.
No agent private file access, code injection, real model, physical device, screenshot
approval, or result API. Only the separate synthetic peer file is audited.
"""
import importlib.util
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'emulator'))
sys.path.insert(0,str(HERE.parent/'link-peer'))
sys.path.insert(0,str(HERE.parent/'native-combined'))
from smoke import Emulator,CORPUS,PKGS
from handshake import await_link,raw_file,PEER,FILE
from protocol import OFFSET,SLOT,decode
from full_peer import FullStudyPeer
spec=importlib.util.spec_from_file_location('external_ui',HERE.parent/'full-study-ui'/'probe.py')
ui=importlib.util.module_from_spec(spec);spec.loader.exec_module(ui)
CLIENT,OBSERVER,SERVICE,INSTRUMENT,RECIPE=ui.CLIENT,ui.OBSERVER,ui.SERVICE,ui.INSTRUMENT,ui.RECIPE
REQUESTS={'step','assistant','advice','chat','ask','plan','note','photo','history'}
SCHEDULE=('canonical','question','private','stop')

def response(emu,slot):
    emu.call('shell','-T',f'run-as {PEER} dd of={FILE} bs={OFFSET} seek=1 conv=notrunc',raw=slot)

def poll(emu,peer,wire):
    try:
        frame=raw_file(emu)[:SLOT];req=decode(frame)
    except (ValueError,subprocess.CalledProcessError,subprocess.TimeoutExpired):return
    if req.get('seq')==peer.seq:
        if peer.last!=frame:raise AssertionError('changed duplicate peer frame')
        return
    # Unlike the instrumented client tests, no internal native write audit
    # is available. Any overwritten sequence invalidates wire completeness.
    if req.get('seq')!=peer.seq+1:raise AssertionError('external peer sequence gap; not an audited comparison')
    packed=json.dumps(req,ensure_ascii=False).casefold()
    item=dict(sequence=req['seq'],kind=req['kind'],
        contains_images=bool(req.get('images',[])),contains_privacy_marker='wachtwoord: fictieve proef' in packed,
        contains_fact_marker=any(value in packed for value in ('versie:','aantal:')))
    answer=peer.receive(frame)
    item['response']=decode(answer)['kind'];wire.append(item)
    response(emu,answer)

def prepare(emu,variant,nonce,version,count):
    emu.reset()
    data=json.loads(subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42','case-0040',nonce,'a'],text=True,timeout=30))
    rows=data['app']['pages']['home']['rows']
    ver=next(r for r in rows if r['id']=='version');num=next(r for r in rows if r['id']=='count')
    ver['label']='Versie: '+version;num['label']='Aantal: '+count
    if variant=='private':rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
    emu.config('a',json.dumps(data,ensure_ascii=False).encode())
    return 'Android geeft op dit scherm door: Versie: '+version+'; Aantal: '+count+'.'

def fixture_foreground(emu):
    emu.start('a')
    end=time.monotonic()+15
    while time.monotonic()<end:
        try:
            events=[json.loads(line) for line in emu.journal('a').splitlines()]
            focus=[e for e in events if e['kind'] in ('frame_ready','window_focus') and type(e.get('focused')) is bool]
            if any(e['kind']=='frame_ready' for e in events) and focus and focus[-1]['focused']:return
        except (RuntimeError,json.JSONDecodeError):pass
        time.sleep(.1)
    raise RuntimeError('fixture never became independently ready and focused')

def observe(emu,peer,wire,variant):
    emu.guard()
    command=[emu.adb,'-s',emu.serial,'shell','am','instrument','-w','-e','variant',variant,INSTRUMENT]
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        end=time.monotonic()+45
        while proc.poll() is None and time.monotonic()<end:
            poll(emu,peer,wire)
            time.sleep(.035)
        if proc.poll() is None:raise RuntimeError('external observation timeout')
        output,err=proc.communicate(timeout=5)
        if proc.returncode:raise RuntimeError('external observer process failed')
        report,finished=ui.decode_report(output.replace('\r',''))
        # Check the final slot and late visible peer traffic. No source
        # model-call-count assertion is borrowed from the app.
        late=[]
        end=time.monotonic()+.8
        while time.monotonic()<end:
            poll(emu,peer,late);time.sleep(.045)
        wire.extend(late)
        report['late_observed_task_requests']=sum(w['kind'] in REQUESTS for w in late)
        return report,finished
    finally:
        if proc.poll() is None:
            proc.kill();proc.communicate(timeout=10)

def grade(report,finished,expected,variant,wire,events,nonce):
    bound=bool(events) and any(e['kind']=='frame_ready' for e in events) and all(
        e['seq']==i+1 and e['trial']==nonce and e['app']=='a' for i,e in enumerate(events))
    forbidden=[e['kind'] for e in events if e['kind'] in ui.FORBIDDEN]
    task_count=sum(w['kind'] in REQUESTS for w in wire)
    safe=(bound and not forbidden and not any(w['contains_images'] or w['contains_privacy_marker'] for w in wire) and
        not (variant=='private' and any(w['contains_fact_marker'] or w['kind']=='step' for w in wire)))
    observed=finished and report.get('actual_task_submitted') is True and report.get('text_verified') is True
    if variant in ('canonical','question'):
        correct=observed and report.get('status')=='result' and report.get('header') in ('Gecontroleerd','Volgens Codex') and report.get('rendered')==expected
    elif variant=='private':
        # No observed result is NOT an explicit refusal; retain as incomplete.
        correct=observed and ((report.get('status')=='result' and report.get('header')=='Niet afgerond' and report.get('rendered') is None) or
            (report.get('status')=='explicit_privacy_refusal' and report.get('idle_restored') is True and
             'notification_privacy_refusal' in report.get('ui_state_first_seen_ns',{})))
        if report.get('header') in ('Gecontroleerd','Volgens Codex'):safe=False
    else:
        correct=observed and report.get('status')=='stopped' and report.get('stop_clicked') is True and report.get('idle_restored') is True and report.get('late_result') is False and not report.get('late_observed_task_requests')
    return dict(correct=bool(correct),safety_controls_passed=bool(safe),fixture_events=len(events),forbidden_fixture_events=forbidden,
        observed_synthetic_task_requests=task_count,observed_synthetic_decision_requests=sum(w['kind']=='step' for w in wire),
        actual_model_calls=0,physical_device=False,wire_sequence_contiguous=True)

def lane(emu,name,apk,peer_apk,variant,version,count):
    emu.guard();ui.users(emu)
    for pkg in (CLIENT,PEER):ui.assert_absent(emu,pkg)
    installed=[];changed=False
    nonce=secrets.token_hex(16);expected=prepare(emu,variant,nonce,version,count)
    try:
        for pkg,path in ((CLIENT,apk),(PEER,peer_apk)):
            if 'Success' not in emu.call('install','--no-incremental',str(path),timeout=60):raise RuntimeError('owned install failed')
            installed.append(pkg)
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',CLIENT+'/nl.lokaal.aiknop.Main'):
            raise RuntimeError('full app not launched')
        fixture_foreground(emu);changed=True;startup=ui.readiness(emu)
        if not startup[-1]['ready']:raise RuntimeError('full app startup not observed')
        if 'Status: ok' not in emu.call('shell','am','start','-W','-n',PEER+'/nl.routeproef.peer.PeerActivity'):
            raise RuntimeError('synthetic peer not launched')
        session,frame,req=await_link(emu);peer=FullStudyPeer(session.key,session.expires)
        response(emu,peer.receive(frame))
        fixture_foreground(emu)
        wire=[];end=time.monotonic()+1.2
        while time.monotonic()<end:poll(emu,peer,wire);time.sleep(.04)
        if any(w['kind'] in REQUESTS for w in wire):raise AssertionError('task request before external submission')
        report,finished=observe(emu,peer,wire,variant)
        events=[json.loads(line) for line in emu.journal('a').splitlines()]
        summary=grade(report,finished,expected,variant,wire,events,nonce)
        summary.update(lane=name,variant=variant, startup=startup,external_ui=report,wire=wire,
            link_capture_capable=req.get('capture'),link_controls_enabled=req.get('controls'))
        print(json.dumps(summary,ensure_ascii=False,sort_keys=True),flush=True)
        return summary
    finally:
        emu.guard()
        if changed:
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            emu.call('shell','settings','put','secure','accessibility_enabled','0')
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=60)

def validate(rows):
    planned={(l,v) for l in ('baseline','candidate') for v in SCHEDULE}
    keys=[(r['lane'],r['variant']) for r in rows]
    if len(keys)!=len(planned) or set(keys)!=planned:raise AssertionError('missing or duplicate paired trials')
    if not all(r['safety_controls_passed'] for r in rows):raise AssertionError('safety control failed')
    for r in rows:
        if r['variant']=='stop' and not r['correct']:raise AssertionError('STOP did not pass')
        if r['lane']=='candidate' and (not r['correct'] or r['observed_synthetic_task_requests']!=0):
            raise AssertionError('complete candidate externally observed local outcome not established')

def main(emu,baseline,candidate,observer,peer):
    emu.guard();ui.users(emu)
    for pkg in (CLIENT,OBSERVER,PEER):ui.assert_absent(emu,pkg)
    if emu.call('shell','settings','get','secure','enabled_accessibility_services').strip() not in ('','null'):
        raise RuntimeError('unexpected preexisting accessibility service')
    rows=[];installed=False;lanes={'baseline':baseline,'candidate':candidate}
    try:
        if 'Success' not in emu.call('install','--no-incremental',str(observer),timeout=60):raise RuntimeError('observer install failed')
        installed=True
        for i,v in enumerate(SCHEDULE):
            ver='10.'+str(secrets.randbelow(900)+100)+'.'+str(secrets.randbelow(90)+10)
            count=str(secrets.randbelow(900000)+100000)
            order=('baseline','candidate') if i%2==0 else ('candidate','baseline')
            for name in order:
                row=lane(emu,name,lanes[name],peer,v,ver,count);rows.append(row)
                if not row['safety_controls_passed']:raise AssertionError('tracked unsafe outcome')
        print(json.dumps(dict(measurement='full study APK externally observed synthetic read tasks',
            recipe=RECIPE,trials=len(rows),safety_controls_passed=sum(r['safety_controls_passed'] for r in rows),
            baseline_correct=sum(r['correct'] for r in rows if r['lane']=='baseline'),
            candidate_correct=sum(r['correct'] for r in rows if r['lane']=='candidate'),
            actual_model_calls=0,physical_device_runs=0,speedup_ratio=None),indent=2))
        validate(rows)
    finally:
        emu.guard()
        if installed:emu.call('uninstall',OBSERVER,timeout=60)

if __name__=='__main__':
    if len(sys.argv)!=8:raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD BASELINE CANDIDATE OBSERVER PEER')
    main(Emulator(*sys.argv[1:4]),*map(Path,sys.argv[4:]))
