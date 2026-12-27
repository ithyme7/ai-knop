"""Build the isolated default-off literal-destination experiment.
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
    with tempfile.TemporaryDirectory(prefix='literal-destination-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patch=HERE/'literal-destination.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'literalDestination=LiteralDestination.parse(goal,apps[0].label)' in live,
            'return literalDestination!=null&&scope()' in live,
            '!run.paused()&&!run.waiting()&&!confirm' in live,
            'privacy==null' in live,
            'first.literalProof.same(second.literalProof)' in live,
            'first.key().equals(second.key())' in live,
            'LiteralDestination.same(first.literalWindowEvents,second.literalWindowEvents,literalWindowEvents' in live,
            'if(verifyLiteral(screen))return;' in live,
            'literalDestination=null;observe();' in live,
            'menus=null; // no new route witness' in live,
            'inspect(false,null,!literalAttempted,cb)' in live,
            'inspect(false,null,true,(second,unused)->{' in live,
            'literalDestination=null;literalAttempted=true;' in live,
            'if(misses>0||pinned||literal!=null)' in screen,
            'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
            'scan.verifyLiteralDestination();' in screen,
            'if(!proof.node.refresh())return;' in screen,
            '!controls.containsKey(literalDestination.title.toLowerCase(Locale.ROOT))' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'masks.isEmpty()&&!drafting' in screen,
            'if(i>=16||!own(parent)||secret(parent)||parent.isClickable()' in screen,
            'if(literalFrame!=null&&n.isVisibleToUser())literalFrame.invalidate();' in screen,
            'literalDestination.exact(proof.node.getText(),proof.node.getContentDescription())' in screen,
            'literalFrame.invalidate();return;' in screen,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'LiteralDestinationTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.LiteralDestinationTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Literal destination checks: '):raise ValueError('nonidentical proof test')
        a=int(a.rsplit(' ',1)[1])
        if a<265000:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_destination',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))
if __name__=='__main__':main()
