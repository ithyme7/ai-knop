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
    with tempfile.TemporaryDirectory(prefix='literal-entry-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        parent=HERE.parent/'literal-destination'/'literal-destination.patch'
        run(['git','apply','--check',parent],root);run(['git','apply',parent],root)
        patch=HERE/'literal-entry.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        panel=(src/'LivePanel.java').read_text();companion=(src/'Companion.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'c.live.literalEnabled()&&LiteralDestination.fresh(command,value!=null&&value.equals(s)' in companion,
            'c.livePanel.requestLiteral(s);return;' in companion,
            'if(turn!=generation||!c.gate.current(epoch)||!literalEntry||c.mode!=VERIFY||!c.stopReady())return;' in panel,
            'lookup=PhoneApps.available(c,null,items->' in panel,
            'Phone.Entry app=LiteralDestination.resolve(goal,items);' in panel,
            'if(app==null){c.cancel(' in panel,
            'if(schedule(turn,false))return;' in panel,
            'if(task())consent(false);' in panel,
            'return access.allows(goal,selected,catalog,current,c.allApps(),suggested&&!vision);' in panel,
            'selected.size()==1&&!vision&&!watch&&!read&&!calm&&prior==null&&!partial' in panel,
            'LiteralDestination.resolve(goal,catalog)==selected.get(0)' in panel,
            '!literalSelection())return false;' in panel,
            'literalSelection()&&DirectAccess.task(goal,selected)' in panel,
            'if(!literalSelection()){c.cancel(' in panel,
            'if(explicitLiteral&&(local!=null||share||!whole&&!direct))' in panel,
            'else if(direct&&explicitLiteral)c.live.startLiteralApproved(text,approved,audio);' in panel,
            'if(whole)c.live.startTask(text,approved,share,audio,earlier);' in panel,
            'startApproved(goal,approved,false,false);' in live,
            'if(active()&&directNav){literalDestination=request;literalDirect=true;}' in live,
            'literalDestination!=null&&(scope()||literalDirect&&routeScope())' in live,
            'literalDestination=null;literalAttempted=true;literalDirect=false;' in live,
            'first.literalProof.same(second.literalProof)' in live,
            'if(!proof.node.refresh())return;' in screen,
            'if(literalEntry||selected.size()!=1' in panel,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'LiteralEntryTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.LiteralEntryTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Literal entry checks: '):raise ValueError('nonidentical proof test')
        a=int(a.rsplit(' ',1)[1])
        if a<2000:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_entry',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))
if __name__=='__main__':main()
