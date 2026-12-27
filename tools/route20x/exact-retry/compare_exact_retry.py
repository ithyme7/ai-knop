"""Compile the new exact-retry layer and run pure JVM gate checks, twice.
No production build, APK signing, device, model calls, or physical timing.
"""
import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args()
    sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='exact-retry-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for patch in (HERE.parent/'exact-read'/'exact-read.patch',HERE.parent/'exact-entry'/'exact-entry.patch',HERE/'exact-retry.patch'):
            run(['git','apply','--check',patch],root)
            run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text()
        screen=(src/'LiveScreen.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'exactSubmittedWindow>=0&&exactSubmittedWindow==exactWindow' in live,
            'ExactRetryGate.event(exactOriginal(),!exactRetryUsed,' in live,
            'e.getEventType()==AccessibilityEvent.TYPE_WINDOWS_CHANGED' in live,
            'e.getWindowId()!=exactWindow,source==null||c.getPackageName().contentEquals(source)' in live,
            '!exactAllowed()||c.window(false,apps[0].pkg,true)==null' in live,
            'exactRetryUsed=true;exactRetryPending=true;exactGeneration++;' in live,
            'exactRetryTag=run.tag();exactRetryStopEpoch=c.gate.epoch();' in live,
            'contentEvents==exactRetryEvents&&movement==exactRetryMovement' in live,
            'exactRetryBounds.equals(c.targetBounds)' in live,
            'scope&&c.window(false,apps[0].pkg,true)!=null' in live,
            'exactRead=ExactViewportRead.parse(run.goal);' in live,
            'delay(APP,35,this::observe);return true;' in live,
            'exactRead!=null&&!exactRetryPending&&active()' in live,
            'first.exactGeneration,exactGeneration,first.exactEvents,contentEvents' in live,
            'second.exactGeneration,proofGeneration,second.exactEvents,contentEvents' in live,
            'proofGeneration==exactGeneration&&observed==contentEvents' in live,
            's.exactGeneration=readGeneration' in live,
            'if(scanning!=null)return; // wait for the in-flight full scan' in live,
            'void clearWork(){\n        dropExactRead();' in live,
            'exactRetryPending=false;exactRetryBounds=null;exactGeneration++;' in live,
            'if(exact!=null)dropExactRead();' in live,
            'int exactEvents=-1,exactGeneration=-1;' in screen,
            'before.exactRequest!=exactRequest' in screen,
            'if(scan.exactFrame!=null)scan.verifyExact();' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'delay(PREVIEW,calm?340:60,()->{' in live,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'ExactRetryGateTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.ExactRetryGateTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical gate test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_exact_retry_gate',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),gate=a),indent=2))

if __name__=='__main__':main()
