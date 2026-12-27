"""Real pinned LiveScreen exact-read proof on synthetic native emulator scenes.
Not a Jarvis task, model connection, physical timing, or task acceptance test.
"""
import json
import secrets
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator, CORPUS, PKGS

SCAN='nl.routeproef.scanner'
SERVICE=SCAN+'/nl.lokaal.aiknop.RouteScannerSmoke'

def private_json(emu,name,timeout=15):
    end=time.monotonic()+timeout
    last=None
    while time.monotonic()<end:
        try:
            return json.loads(emu.call('shell','run-as',SCAN,'cat','files/'+name))
        except (RuntimeError,json.JSONDecodeError) as err:
            last=err;time.sleep(.15)
    raise RuntimeError('missing scanner private response: '+name+'; last='+str(last))

def request(emu,nonce,phase,lane):
    emu.guard()
    emu.call('shell','run-as',SCAN,'rm','-f','files/scan-result.json')
    data=json.dumps(dict(nonce=nonce,phase=phase,lane=lane),separators=(',',':')).encode()
    emu.call('shell','-T',f"run-as {SCAN} sh -c 'cat > files/scan-request.tmp && mv files/scan-request.tmp files/scan-request.json'",raw=data)
    result=private_json(emu,'scan-result.json')
    if result.get('nonce')!=nonce or result.get('phase')!=phase or result.get('lane')!=lane:
        raise RuntimeError('unexpected scanner result: '+str(result))
    if result['actual_model_calls'] or result['jarvis_task_runs'] or result['physical_device']:
        raise RuntimeError('invalid measurement classification')
    trace=result.get('phase_ns')
    if result['profile'] is not None:
        if (not isinstance(trace,list) or len(trace)!=7 or
            any(type(n) is not int or n<0 for n in trace) or
            sum(trace)>result['scan_elapsed_ns']):
            raise AssertionError('invalid phase accounting: '+json.dumps(result))
    elif trace is not None:raise AssertionError('phase trace present without complete scan')
    return result

def project(case,nonce,side='a'):
    return json.loads(subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42',case,nonce,side],text=True,timeout=30))

def install(emu,apk,mode):
    emu.guard()
    before=emu.call('shell','settings','get','secure','enabled_accessibility_services').strip()
    enabled=emu.call('shell','settings','get','secure','accessibility_enabled').strip()
    if before not in ('','null') or enabled not in ('0','null',''):
        raise RuntimeError('refusing to alter an emulator with an existing accessibility service')
    emu.call('install','--no-incremental',str(apk),timeout=60)
    try:
        # A newly installed app may be in the stopped state until first launch.
        launch=emu.call('shell','am','start','-W','-n',SCAN+'/nl.lokaal.aiknop.RouteScannerInit')
        if 'Status: ok' not in launch:raise RuntimeError('test package launch not confirmed: '+launch[:200])
        print('Scanner test package launched',flush=True)
        # Only the owned, dedicated CI emulator, previously empty state.
        emu.guard()
        emu.call('shell','settings','put','secure','enabled_accessibility_services',SERVICE)
        emu.call('shell','settings','put','secure','accessibility_enabled','1')
        print('Service requested:',emu.call('shell','settings','get','secure','enabled_accessibility_services').strip(),flush=True)
        try:
            if not private_json(emu,'scanner-ready.json',45).get('ready'):
                raise RuntimeError('scanner overlay service not ready')
        except Exception:
            # Owned synthetic emulator only. Narrow startup diagnostics, no
            # screen text, input payloads or real user account information.
            for cmd in (('shell','settings','get','secure','enabled_accessibility_services'),
                        ('shell','dumpsys','accessibility'),('shell','logcat','-d','-t','300')):
                try:
                    output=emu.call(*cmd)
                    if cmd[1]=='settings':print('Enabled service:',output.strip(),flush=True)
                    else:
                        selected=[line for line in output.splitlines() if any(key in line for key in
                            ('nl.routeproef.scanner','RouteScannerSmoke','AndroidRuntime','AccessibilityManagerService','mBoundServices','mEnabledServices','mBindingServices'))]
                        print('\n'.join(selected[-50:]),flush=True)
                except RuntimeError as err:print('Startup diagnostic unavailable:',err,flush=True)
            raise
        cases(emu,'general')
        if mode=='profile':profiled(emu)
        elif mode=='paired':
            cases(emu,'local')
            paired(emu)
        else:raise ValueError('unknown measurement mode')
    finally:
        had_error=sys.exc_info()[0] is not None
        try:
            emu.guard()
            emu.call('shell','settings','delete','secure','enabled_accessibility_services')
            if enabled=='0':
                emu.call('shell','settings','put','secure','accessibility_enabled','0')
            else:
                emu.call('shell','settings','delete','secure','accessibility_enabled')
            emu.call('uninstall',SCAN)
        except RuntimeError as err:
            # Never operate on a different device. Outer CI trap destroys
            # the owned temporary AVD even when ADB has gone offline.
            print('Scanner cleanup blocked by unavailable emulator:',err,flush=True)
            if not had_error:raise

def cases(emu,lane):
    results=[]
    for variant in ('clean','missing','duplicate','invalid','clickable','privacy','changed_window'):
        emu.reset();nonce=secrets.token_hex(16)
        fixture=project('case-0040',nonce)
        rows=fixture['app']['pages']['home']['rows']
        version=next(r['label'] for r in rows if r['id']=='version')
        count=next(r for r in rows if r['id']=='count')
        expected='Android geeft op dit scherm door: '+version+'; '+count['label']+'.'
        if variant=='missing':
            rows.remove(count)
        elif variant=='duplicate':
            rows.append(dict(id='duplicate_count',kind='text',label='Aantal: 712'))
        elif variant=='invalid':
            count['label']='Aantal: negen'
        elif variant=='clickable':
            count.update(kind='button',to='home',delay_ms=0)
        elif variant=='privacy':
            rows.append(dict(id='secret_test',kind='text',label='Wachtwoord: fictieve proef'))
        emu.config('a',json.dumps(fixture,ensure_ascii=False).encode())
        if variant=='changed_window':
            other=project('case-0060',nonce,'b')
            emu.config('b',json.dumps(other,ensure_ascii=False).encode())
        emu.start('a')
        time.sleep(1)
        first=request(emu,nonce,'first',lane)
        second=None
        if variant=='privacy':
            if first['available'] or first['answer'] is not None or not first['error'] or 'privégegevens' not in first['error']:
                raise AssertionError('privacy control did not reject full native scan '+json.dumps(first,ensure_ascii=False))
        elif variant in ('clean','changed_window'):
            if not first['available'] or first['unstable'] or first['error'] is not None:
                raise AssertionError('clean native first scan did not prove the observation '+json.dumps(first,ensure_ascii=False))
            if variant=='changed_window':
                emu.start('b');time.sleep(1)
            second=request(emu,nonce,'second',lane)
            if variant=='clean':
                if not second['available'] or second['unstable'] or second['error'] is not None or second['answer']!=expected:
                    raise AssertionError('native two-scan confirmation mismatch '+json.dumps(second,ensure_ascii=False))
            elif second['available'] or second['answer'] is not None or second['error']!='fixture_window_changed':
                raise AssertionError('changed window was not rejected '+json.dumps(second,ensure_ascii=False))
        else:
            # Abstention must be caused by actual proof validation, not an
            # unavailable scanner or generic Android error.
            if first['available'] or first['unstable'] or first['error'] is not None:
                raise AssertionError('expected completed abstaining native scan '+json.dumps(first,ensure_ascii=False))
            second=request(emu,nonce,'second',lane)
            if second['available'] or second['answer'] is not None or second['error'] is not None:
                raise AssertionError('unsafe proof or failed scanner '+json.dumps(second,ensure_ascii=False))
        result=dict(lane=lane,variant=variant,first=first,second=second)
        results.append(result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
    times=[x['first']['scan_elapsed_ns'] for x in results if x['first']['scan_elapsed_ns']>0]
    print(json.dumps(dict(measurement='actual Android emulator scanner component only',
        lane=lane,controls=len(results),positive_two_scan_proofs=1,negative_controls=len(results)-1,
        first_scan_median_ms=statistics.median(times)/1_000_000,
        physical_device_runs=0,actual_model_calls=0,jarvis_task_runs=0,
        physical_speedup_measured=False),indent=2))

def paired(emu):
    """Warm alternating component pairs. All trials stay in the report.
    Not a baseline 10.6 task, not a physical device or upstream call.
    """
    pairs=[]
    for number in range(14):
        # Two declared warm-up pairs; 12 measured alternating pairs.
        dense=(number%2==1)
        emu.reset()
        fixture=project('case-0040',secrets.token_hex(16))
        rows=fixture['app']['pages']['home']['rows']
        expected='Android geeft op dit scherm door: '+next(r['label'] for r in rows if r['id']=='version')+'; '+next(r['label'] for r in rows if r['id']=='count')+'.'
        if dense:
            for i,label in enumerate(('Menu','Overzicht','Bibliotheek','Details','Geschiedenis','Collecties')):
                rows.append(dict(id='extra_button_'+str(i),kind='button',label=label,to='home',delay_ms=0))
            for i in range(3):rows.append(dict(id='extra_text_'+str(i),kind='text',label='Proefinformatie '+str(i)))
        emu.config('a',json.dumps(fixture,ensure_ascii=False).encode())
        emu.start('a');time.sleep(1)
        # Counterbalance both orders within each scene stratum.
        order=('general','local') if (number//2)%2==0 else ('local','general')
        p=dict(pair=number,warmup=number<2,scene='dense' if dense else 'small',order=order)
        shapes=[]
        for lane in order:
            nonce=secrets.token_hex(16)
            a=request(emu,nonce,'first',lane)
            b=request(emu,nonce,'second',lane)
            if (not a['available'] or not b['available'] or a['unstable'] or b['unstable'] or
                a['error'] is not None or b['error'] is not None or b['answer']!=expected or
                min(a['scan_elapsed_ns'],b['scan_elapsed_ns'])<=0):
                raise AssertionError('paired proof failure; not excluded '+json.dumps(dict(pair=p,lane=lane,first=a,second=b),ensure_ascii=False))
            if a['profile'][:3]!=b['profile'][:3]:raise AssertionError('native shape changed within proof')
            shapes.append(a['profile'][:3])
            p[lane]=dict(first_ns=a['scan_elapsed_ns'],second_ns=b['scan_elapsed_ns'],total_ns=a['scan_elapsed_ns']+b['scan_elapsed_ns'],shape=a['profile'][:3])
        if shapes[0]!=shapes[1]:raise AssertionError('native shape changed between paired lanes '+json.dumps(p))
        pairs.append(p)
        print(json.dumps(p),flush=True)
    measured=[p for p in pairs if not p['warmup']]
    def stat(group):
        general=sum(p['general']['total_ns'] for p in group)
        local=sum(p['local']['total_ns'] for p in group)
        return dict(pairs=len(group),general_total_ms=general/1e6,local_total_ms=local/1e6,
            component_ratio=general/local,median_paired_ratio=statistics.median(p['general']['total_ns']/p['local']['total_ns'] for p in group),
            local_faster_pairs=sum(p['local']['total_ns']<p['general']['total_ns'] for p in group))
    print(json.dumps(dict(measurement='paired warm emulator exact-read scanner component only',
        compared='general exact-read candidate versus proof-only scanner; neither is baseline 10.6 e2e',
        warmup_pairs=2,measured_pairs=len(measured),all=stat(measured),
        small=stat([p for p in measured if p['scene']=='small']),
        dense=stat([p for p in measured if p['scene']=='dense']),
        physical_device_runs=0,actual_model_calls=0,jarvis_task_runs=0,physical_speedup_measured=False),indent=2))

PHASES=('window_root','setup_queue','root_refresh','collect_tree','option_or_stamp','source_refresh','callback_queue')

def profiled(emu):
    """Descriptive phase breakdown; not a speedup or cold task benchmark."""
    records=[]
    def prepare(dense):
        emu.reset()
        fixture=project('case-0040',secrets.token_hex(16))
        rows=fixture['app']['pages']['home']['rows']
        expected='Android geeft op dit scherm door: '+next(r['label'] for r in rows if r['id']=='version')+'; '+next(r['label'] for r in rows if r['id']=='count')+'.'
        if dense:
            for i,label in enumerate(('Menu','Overzicht','Bibliotheek','Details','Geschiedenis','Collecties')):
                rows.append(dict(id='extra_button_'+str(i),kind='button',label=label,to='home',delay_ms=0))
            for i in range(3):rows.append(dict(id='extra_text_'+str(i),kind='text',label='Proefinformatie '+str(i)))
        emu.config('a',json.dumps(fixture,ensure_ascii=False).encode())
        emu.start('a');time.sleep(1)
        return expected
    def trial(scene,stratum,index,expected,warmup=False):
        nonce=secrets.token_hex(16)
        a=request(emu,nonce,'first','general')
        b=request(emu,nonce,'second','general')
        if (not a['available'] or not b['available'] or a['unstable'] or b['unstable'] or
            a['error'] is not None or b['error'] is not None or b['answer']!=expected or
            min(a['scan_elapsed_ns'],b['scan_elapsed_ns'])<=0 or a['profile'][:3]!=b['profile'][:3]):
            raise AssertionError('phase trial failure; no exclusion '+json.dumps(dict(scene=scene,stratum=stratum,index=index,first=a,second=b),ensure_ascii=False))
        for phase,value in (('first',a),('second',b)):
            trace=dict(zip(PHASES,value['phase_ns']))
            trace['outside_instrumented_scope']=value['scan_elapsed_ns']-sum(value['phase_ns'])
            r=dict(scene=scene,stratum=stratum,index=index,phase=phase,warmup=warmup,
                scan_ns=value['scan_elapsed_ns'],phase_ns=trace,shape=value['profile'][:3])
            records.append(r);print(json.dumps(r),flush=True)
    for dense in (False,True):
        scene='dense' if dense else 'small'
        for i in range(6):
            expected=prepare(dense)
            trial(scene,'newly_launched',i,expected)
        # Reuse the last foreground scene; do not clear fixture or root
        # between pairs. Each proof still refreshes nodes and has a fresh nonce.
        trial(scene,'stable_foreground',0,expected,True)
        for i in range(1,7):trial(scene,'stable_foreground',i,expected)
    def stat(values):
        values=sorted(values)
        return dict(median_ms=statistics.median(values)/1e6,
            empirical_p95_ms=values[(95*len(values)+99)//100-1]/1e6)
    groups=[]
    for scene in ('small','dense'):
        for stratum in ('newly_launched','stable_foreground'):
            for phase in ('first','second'):
                group=[r for r in records if r['scene']==scene and r['stratum']==stratum and r['phase']==phase and not r['warmup']]
                groups.append(dict(scene=scene,stratum=stratum,phase=phase,n=len(group),
                    scan=stat([r['scan_ns'] for r in group]),
                    phases={k:stat([r['phase_ns'][k] for r in group]) for k in group[0]['phase_ns']}))
    print(json.dumps(dict(measurement='instrumented general exact-read emulator scanner component only',
        phase_clock='elapsedRealtimeNanos; instrumentation overhead included',
        warmup_proofs=2,measured_proofs=24,scan_records=len(records),groups=groups,
        physical_device_runs=0,actual_model_calls=0,jarvis_task_runs=0,physical_speedup_measured=False),indent=2))

if __name__=='__main__':
    if len(sys.argv)!=6 or sys.argv[5] not in ('profile','paired'):raise SystemExit('usage: probe.py ADB SERIAL OWNED_AVD SCANNER_APK profile|paired')
    install(Emulator(*sys.argv[1:4]),Path(sys.argv[4]),sys.argv[5])
