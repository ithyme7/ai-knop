"""Build the isolated default-off terminal proof replacement experiment.
JVM/source checks only; physical execution and speed require separate paired study.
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
    with tempfile.TemporaryDirectory(prefix='literal-proof-recovery-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/'literal-destination'/'literal-destination.patch',
                 HERE.parent/'literal-entry'/'literal-entry.patch',
                 HERE/'literal-proof-recovery.patch']
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        controls=(src/'Controls.java').read_text()
        checks=[
            "LiveAgent(Controls service){this(service,false);}" in agent,
            "this(service,experimentalLiteralDestination,false);" in agent,
            "this.experimentalLiteralRecovery=experimentalLiteralDestination&&experimentalLiteralRecovery;" in agent,
            "if(!experimentalLiteralRecovery||literalRecoveryUsed||literalRecoveryTicket!=null||" in agent,
            "first.literalProof==null" in agent,
            "first.literalProof.same(second.literalProof)||!first.key().equals(second.key())" in agent,
            "first.literalUnsafeContents!=second.literalUnsafeContents" in agent,
            "first.literalStop==c.gate.epoch()" in agent,
            "last.window!=c.targetId||!last.bounds.equals(c.targetBounds)" in agent,
            "final Rect bounds=new Rect(last.bounds);" in agent,
            "literalRecoveryUsed=true;literalAttempted=true;literalRecoveryTicket=ticket;" in agent,
            "delay(APP,LiteralProofRecovery.DELAY_MS,()->resumeLiteralProof(ticket,bounds,window));" in agent,
            "if(literalRecoveryTicket!=ticket)return;" in agent,
            "bounds.equals(c.targetBounds)" in agent,
            "c.window(false,apps[0].pkg,true)!=null&&window==c.targetId" in agent,
            "literalDestination=null;observe();return;" in agent,
            "literalAttempted=false;observe();" in agent,
            "if(!literalFresh(first))return retryLiteralProof(first,null);" in agent,
            "if(literalDestination==request&&second!=null&&retryLiteralProof(first,second))return;" in agent,
            "if(!active()||literalRecoveryTicket!=null)return;" in agent,
            "if(literalRecoveryTicket!=null){literalRecoveryTicket=null;literalDestination=null;literalAttempted=true;}" in agent,
            "literalRecoveryTicket=null;\n        privacy=null;" in agent,
            "literalRecoveryTicket=null;literalRecoveryUsed=false;literalUnsafeWindows=literalUnsafeContents=0;" in agent,
            "s.literalUnsafeWindows=badWindows;s.literalUnsafeContents=badContents;s.literalScanTime=scanTime;" in agent,
            "kind!=AccessibilityEvent.TYPE_WINDOWS_CHANGED" in agent,
            "kind!=AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED" in agent,
            "e.getPackageName()==null||!apps[index].pkg.contentEquals(e.getPackageName())" in agent,
            'new LiveAgent(this)' in controls,
            'long literalUnsafeWindows=-1,literalUnsafeContents=-1,literalScanTime=-1;' in screen,
            agent.count('LiteralDestination.same(first.literalWindowEvents,second.literalWindowEvents,literalWindowEvents,')==2,
            agent.count('literalRecoveryUsed=true')==1,
            agent.count('resumeLiteralProof(ticket,bounds,window)')==1,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'LiteralProofRecoveryTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.LiteralProofRecoveryTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Literal terminal replacement controls: '):raise ValueError('nonidentical proof test')
        count=int(a.rsplit(' ',1)[1])
        if count!=74251:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_terminal_replacement',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=count),indent=2))
if __name__=='__main__':main()
