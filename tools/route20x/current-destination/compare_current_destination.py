"""Build the isolated default-off current-destination experiment.
No SDK stubs simulated as Android proof; JVM controls only, no timing.
"""
import argparse,io,json,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args();sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='current-destination-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patch=HERE/'current-destination.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'CurrentDestination.parse(run.goal)' in live,
            'CurrentDestination.sameEvents(events,contentEvents' in live,
            'first.destinationProof.same(second.destinationProof)' in live,
            'first.key().equals(second.key())' in live,
            'if(currentDestination(screen))return;' in live,
            'c.gate.current(stopEpoch)' in live,
            'dropCurrentDestination();observe();' in live,
            'delay(PREVIEW,calm?340:60,()->{' in live,
            'if(misses>0||pinned||destination!=null)' in screen,
            'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
            'scan.verifyDestination();' in screen,
            'if(!source.node.refresh())return;' in screen,
            'navigation(destination.title)==0' in screen,
            '!controls.containsKey(destination.title.toLowerCase(Locale.ROOT))' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'masks.isEmpty()&&!drafting' in screen,
            'if(i>=16||!own(parent)||secret(parent)||parent.isClickable()' in screen
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'CurrentDestinationTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.CurrentDestinationTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical proof test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_current_destination',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))
if __name__=='__main__':main()
