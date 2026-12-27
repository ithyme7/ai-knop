"""Pinned 10.6 foreground-arrival experiment; virtual time, compile-only device code."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
REF='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
BEFORE={
    'LiveAgent.java':'b51d238568faf4a34336c45495b58cc1bfa0bb426f59901ce1ef4df5879cfe3b',
    'Controls.java':'f598fd3e523fdc1d52133b6365dd84484f0102e5560e2a9a8819c2bd3900d808',
    'Live.java':'d669f6630b157369d0b922f0fe589da6085a1ad6a17ef050aef8a3325719c9f4',
}
AFTER={
    'LiveAgent.java':'1f9b92bdae95267bc7e26b36a929c9ccd4732fb624d12bf5816baa9502ae5a79',
    'Controls.java':'73673724b3c6ef8cbf0b0f9bb37be0e0543f688a0e3274a7e08bd410e0f94592',
    'ArrivalWake.java':'27c6f4ba113a973df9810674cb6ef149cd3954710efc89826bd9c4bfe9d5f3e6',
    'Live.java':BEFORE['Live.java'],
}


def run(args,cwd=None):
    return subprocess.check_output(list(map(str,args)),cwd=cwd)


def hashes(root,expected):
    for name,value in expected.items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=value:
            raise ValueError('wrong source '+name)


def extract(controls):
    return controls[controls.index(' AccessibilityNodeInfo window(boolean pin)'):
                    controls.index(' void open(boolean text)')]


def compile_java(files,output,classpath=None):
    launcher=['javac'] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
    cmd=launcher+['-source','8','-target','8','-d',str(output)]
    if classpath:cmd+=['-cp',str(classpath)]
    subprocess.run(cmd+list(map(str,files)),check=True)


def check_wiring(src):
    live=(src/'LiveAgent.java').read_text();controls=(src/'Controls.java').read_text()
    helper=(src/'ArrivalWake.java').read_text()
    switch=live[live.index('    private void switchApp(int next)'):live.index('    void primary()')]
    event=live[live.index('    void event(AccessibilityEvent e)'):live.index('    private void info(')]
    cleanup=live[live.index('    private void clearWork()'):live.index('    private void finish(')]
    tests=[
        'LiveAgent(Controls service){this(service,false);}' in live,
        sum(p.read_text().count('new LiveAgent(') for p in src.glob('*.java'))==1
            and 'new LiveAgent(this)' in controls,
        'routeScope()&&prior==null&&run.task&&!run.reading&&' in switch,
        switch.index('PhoneApps.start(c,apps[next])')<switch.index('arrivalWake.begin(')<switch.index('waitArrival('),
        'Live.blocked(apps[next].pkg,apps[next].label)' in switch,
        'kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED' in event,
        'kind==AccessibilityEvent.TYPE_VIEW_CLICKED' in event and 'arrivalWake.changed(' in event,
        event.index('valid(owner,tag)')<event.index('c.arrivalWindow(pkg,window,bind)'),
        'run.turns()>=run.maxTurns' in event and 'c.stopReady()' in event,
        'getText(' not in event and 'getSource(' not in event,
        'performAction(' not in event and 'dispatchGesture' not in event,
        'postAtTime(work,due)' in live and 'createAsync' not in live,
        'return calm?330:run.vision?145:80;' in live,
        'else delay(APP,arrivalSettle(),this::observe)' in live,
        'if(settled)observe();' in live and 'try{arrived(true);}' in event,
        'if(++attempt<24){waitArrival(Live.wakeDelay(attempt));return;}' in live,
        'arrivalWake.notePoll(started)' in live and 'MAX_EXTRA_READ_COST=40' in helper,
        'arrivalWake.cancel()' in cleanup and cleanup.index('arrivalWake.cancel()')<cleanup.index('removeCallbacksAndMessages'),
        'run.pause();summary=why;events(false);clearWork()' in live,
        'run.stop();run=null;' in live and 'clearWork();events(false);' in live,
    ]
    if not all(tests):raise ValueError('source wiring assertions: '+str([i for i,x in enumerate(tests) if not x]))
    return len(tests)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',type=Path,help='optional API stub jar for full source compilation, never builds/installs APK')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='arrival-wake-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        hashes(src,BEFORE)
        assert 'android:versionName="10.6"' in (src/'AndroidManifest.xml').read_text()
        frozen=extract((src/'Controls.java').read_text())
        timing=re.search(r'    static int wakeDelay\(int attempt\)\{.*?\n    \}',
                         (src/'Live.java').read_text(),flags=re.S)
        assert timing
        for flags in (['--check'],[]):
            run(['git','apply',*flags,HERE/'arrival-wake.patch'],root)
        hashes(src,AFTER)
        wiring=check_wiring(src)
        test=root/'test';test.mkdir()
        (test/'FixtureTiming.java').write_text('package nl.lokaal.aiknop;\nfinal class FixtureTiming {\n'+timing.group(0)+'\n}\n')
        template=(HERE/'WindowFixtureTest.java').read_text()
        (test/'WindowFixtureTest.java').write_text(template.replace('// FROZEN_METHODS',frozen)
            .replace('// CANDIDATE_METHODS',extract((src/'Controls.java').read_text())))
        compile_java([src/'ArrivalWake.java',test/'FixtureTiming.java',HERE/'ArrivalWakeTest.java',
                      test/'WindowFixtureTest.java'],test)
        def fixture(name):
            cmd=['java','-cp',test,'nl.lokaal.aiknop.'+name]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('virtual replay not deterministic')
            return a
        schedule=fixture('ArrivalWakeTest')
        window=fixture('WindowFixtureTest')
        compiled=None
        if args.android_jar:
            # Resolve baseline wildcard import collisions with some API stub
            # bundles, in the disposable tree only (same as check_android.sh).
            for name in ('Companion.java','LivePanel.java'):
                file=src/name
                file.write_text(file.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                    .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
            output=root/'classes';output.mkdir()
            compile_java(sorted(src.glob('*.java')),output,args.android_jar.resolve())
            compiled=len(list(output.rglob('*.class')))
        report=dict(baseline_ref=REF,measurement='virtual_arrival_scheduler',actual_model_calls=0,
                    device_runs=0,repeat_identical=True,source_wiring_assertions=wiring,
                    compiled_android_source_classes=compiled,scheduling=schedule,window_fixture=window)
        print(json.dumps(report,indent=2))


if __name__=='__main__':main()
