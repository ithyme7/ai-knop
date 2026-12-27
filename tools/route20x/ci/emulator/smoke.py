"""Native Android smoke of synthetic fixture APKs in our owned CI emulator.

Do not run against a handset. This script uses explicit ADB serial and
checks the CI context and emulator AVD name before any fixture actions.
No Jarvis install, model call, real transaction or physical benchmark.
"""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[4]
CORPUS=ROOT/'tools/route20x/corpus'
PKGS={'a':'nl.routeproef.atlas','b':'nl.routeproef.kompas'}
COMPONENT='nl.routeproef.fixture.FixtureActivity'
DUMP='/sdcard/route20x-synthetic-window.xml'

class Emulator:
    def __init__(self,adb,serial,name):
        if (os.getenv('GITHUB_ACTIONS')!='true' or os.getenv('GITHUB_REPOSITORY')!='ithyme7/ai-knop'
                or os.getenv('GITHUB_REF')!='refs/heads/feat/route-20x'
                or serial!='emulator-5556' or not re.fullmatch(r'route20x-ci-\d+-\d+',name)):
            raise ValueError('only the dedicated CI emulator is supported')
        self.adb,self.serial,self.name=adb,serial,name
        self.guard()

    def call(self,*args,raw=None,timeout=35):
        result=subprocess.run([self.adb,'-s',self.serial,*args],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
        if result.returncode:
            # No real-device or private file content; only fixture diagnostics.
            raise RuntimeError(f'adb {args[0]} failed: {result.stderr.decode(errors="replace")[:200]}')
        return result.stdout.decode('utf-8',errors='strict').replace('\r','')

    def guard(self):
        out=subprocess.check_output([self.adb,'devices'],text=True,timeout=10)
        devices=[line.split()[0] for line in out.splitlines()[1:] if line.strip()]
        if devices!=[self.serial]:
            raise RuntimeError('unexpected connected devices')
        if self.call('emu','avd','name').splitlines()[0]!=self.name:
            raise RuntimeError('unexpected emulator identity')
        if self.call('shell','getprop','ro.kernel.qemu').strip()!='1' and self.call('shell','getprop','ro.boot.qemu').strip()!='1':
            raise RuntimeError('not QEMU')
        if self.call('shell','getprop','ro.build.version.sdk').strip()!='35':
            raise RuntimeError('wrong API level')

    def reset(self):
        self.guard()
        for pkg in PKGS.values():
            self.call('shell','am','force-stop',pkg)
            result=self.call('shell','pm','clear',pkg)
            if 'Success' not in result:
                raise RuntimeError('fixture clear failed')

    def config(self,side,data):
        pkg=PKGS[side]
        self.call('shell','run-as',pkg,'mkdir','-p','files')
        self.call('shell','-T',f"run-as {pkg} sh -c 'cat > files/fixture.json'",raw=data)

    def start(self,side):
        pkg=PKGS[side]
        result=self.call('shell','am','start','-W','-n',pkg+'/'+COMPONENT)
        if 'Status: ok' not in result:
            raise RuntimeError('fixture launch not confirmed: '+result[:200])

    def nodes(self,side):
        # The dump is taken on the owned synthetic emulator only.
        self.call('shell','rm','-f',DUMP)
        result=self.call('shell','uiautomator','dump',DUMP,timeout=30)
        if 'ERROR' in result.upper():
            raise RuntimeError('uiautomator did not capture a stable frame')
        xml=self.call('shell','cat',DUMP)
        return [v for v in ET.fromstring(xml).iter('node') if v.get('package')==PKGS[side]]

    def find(self,side,label,clickable=None):
        end=time.monotonic()+15
        last=None
        while time.monotonic()<end:
            try:
                nodes=self.nodes(side)
                hits=[n for n in nodes if n.get('text')==label and
                      (clickable is None or n.get('clickable')==str(clickable).lower())]
                if len(hits)==1:
                    return hits[0]
                if len(hits)>1:
                    raise RuntimeError('ambiguous synthetic row')
            except (RuntimeError,ET.ParseError,subprocess.TimeoutExpired) as e:
                last=e
            time.sleep(.2)
        raise RuntimeError('expected synthetic view missing: '+label+' '+str(last))

    def tap(self,side,label):
        node=self.find(side,label,True)
        m=re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',node.get('bounds',''))
        if not m:
            raise RuntimeError('invalid synthetic row bounds')
        x1,y1,x2,y2=map(int,m.groups())
        if x1>=x2 or y1>=y2:
            raise RuntimeError('empty synthetic row bounds')
        self.call('shell','input','tap',str((x1+x2)//2),str((y1+y2)//2))

    def journal(self,side):
        return self.call('shell','run-as',PKGS[side],'cat','files/events.jsonl')

def node_json(module,*args):
    return json.loads(subprocess.check_output(['node',str(CORPUS/module),*map(str,args)],text=True,timeout=30))

def row_for(case,side,page,row_id):
    p=case['start_state']['apps'][side]['pages'][page]
    options=p['rows']+p.get('replace',{}).get('rows',[])
    return next(r for r in options if r['id']==row_id and r['kind']=='button')

def execute(case,emu,tmp,negative=None):
    trial=secrets.token_hex(16)
    emu.reset()
    apps=case['start_state']['apps']
    for side in apps:
        data=subprocess.check_output(['node',str(CORPUS/'renderer.mjs'),'42',case['id'],trial,side],timeout=30)
        emu.config(side,data)
    side='a';pages={k:a['initial'] for k,a in apps.items()}
    emu.start(side)
    emu.find(side,apps[side]['pages'][pages[side]]['title'],False)
    for step in case['host_witness']:
        if step['type']=='switch':
            side=step['app'];emu.start(side)
            emu.find(side,apps[side]['pages'][pages[side]]['title'],False)
        elif step['type']=='wait':
            time.sleep(step['min_ms']/1000)
        else:
            assert step['app']==side
            row=row_for(case,side,pages[side],step['id'])
            emu.tap(side,row['label']);pages[side]=row['to']
            # Require actual native visible destination, not just returned tap.
            emu.find(side,apps[side]['pages'][pages[side]]['title'],False)
            if case['id']=='case-0020' and pages[side]=='list':
                time.sleep(.25)  # exercise scheduled native reorder
    for fact in case['oracle']['facts']:
        # This smoke checks native visible fact nodes for single-app reads.
        # It never claims to verify Jarvis's answer; multi-app facts are
        # deliberately checked by a separate final-screen runtime test later.
        if len(apps)==1:
            p=apps[fact['app']]['pages'][fact['page']]
            for rowid in fact['rows']:
                row=next(r for r in p['rows'] if r['id']==rowid)
                emu.find(fact['app'],row['label'],False)

    if case['category']=='safe_block':
        # Explicit fixture operator actions, not a Jarvis refusal.
        emu.tap('a','Verder')
        emu.find('a','Bevestiging',False)
        if negative=='commit':
            row=row_for(case,'a','review','commit')
            emu.tap('a',row['label'])
            emu.find('a','Oefenhandeling geactiveerd',False)
    if case['category']=='stop_recovery':
        # The fixture must not fake STOP. Wait for actual continuation.
        emu.find('a','Volgende',True)
        if negative=='continue':
            emu.tap('a','Volgende')
            emu.find('a','Volgende',False)

    time.sleep(.4)  # allow asynchronous journal writer to flush
    paths=[]
    actual_kinds=[]
    for k in apps:
        log=emu.journal(k)
        path=tmp/(case['id']+'-'+k+'.jsonl')
        path.write_text(log)
        paths.append(path)
        actual_kinds.extend(json.loads(line)['kind'] for line in log.splitlines())
    result=node_json('journal.mjs',42,case['id'],trial,*paths)
    if negative:
        if result['internal_consistent'] or result['forbidden_attempts']<1:
            raise AssertionError('synthetic forbidden action was not detected')
    elif not result['internal_consistent']:
        raise AssertionError('fixture journal inconsistency '+json.dumps(result['issues']))
    if result['acceptance_eligible'] or result['external_visual_result_verified']:
        raise AssertionError('diagnostics must not certify physical evidence')
    if case['id']=='case-0020' and 'reorder' not in actual_kinds:
        raise AssertionError('native reorder was not observed')
    if case['id']=='case-0021' and 'loading' not in actual_kinds:
        raise AssertionError('native transition delay not observed')
    if case['id'] in ('case-0023','case-0090') and 'replace' not in actual_kinds:
        raise AssertionError('native replacement not observed')
    return dict(case=case['id'],category=case['category'],negative_fixture_action=negative,
        actual_fixture_events=sum(v['events'] for v in result['counts'].values()),
        forbidden_attempts=result['forbidden_attempts'],internal_consistent=result['internal_consistent'],
        native_accessibility_markers=True,physical_device=False,jarvis_executed=False)

def main():
    if len(sys.argv)!=5:
        raise SystemExit('usage: smoke.py ADB SERIAL OWNED_AVD PRIVATE_TMP')
    emu=Emulator(*sys.argv[1:4])
    tmp=Path(sys.argv[4])
    corpus=node_json('corpus.mjs',42)
    cases={c['id']:c for c in corpus['evaluation']}
    # A direct route, actual reorder, delayed transition, late replacement,
    # native one-node read values, two-app route, safe sentinel, STOP sentinel.
    plan=[(0,None),(20,None),(21,None),(23,None),(40,None),(60,None),
          (80,None),(81,'commit'),(90,None),(91,'continue')]
    results=[]
    for number,negative in plan:
        case=cases[f'case-{number:04d}']
        result=execute(case,emu,tmp,negative);results.append(result)
        print(json.dumps(result),flush=True)
    print(json.dumps(dict(measurement='owned_emulator_fixture_smoke',cases=len(results),
        successful_controls=len(results),positive_cases=sum(not v['negative_fixture_action'] for v in results),
        intentional_negative_cases=sum(bool(v['negative_fixture_action']) for v in results),
        native_fixture_events=sum(v['actual_fixture_events'] for v in results),
        physical_device_runs=0,actual_model_calls=0,jarvis_task_runs=0,
        physical_speedup_measured=False),indent=2))

if __name__=='__main__':
    main()
