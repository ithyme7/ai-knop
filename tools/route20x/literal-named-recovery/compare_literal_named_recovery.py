"""Build the isolated default-off exact named proposal + terminal replacement composition.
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
    with tempfile.TemporaryDirectory(prefix='literal-named-recovery-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/'literal-destination'/'literal-destination.patch',
                 HERE.parent/'literal-entry'/'literal-entry.patch',
                 HERE.parent/'literal-named-review'/'literal-named-review.patch',
                 HERE/'literal-named-recovery.patch']
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        controls=(src/'Controls.java').read_text()
        checks=[
            "LiveAgent(Controls service){this(service,false);}" in agent,
            "this(service,experimentalLiteralDestination,false);" in agent,
            "this(service,experimentalLiteralDestination,experimentalLiteralNamedReview,false);" in agent,
            "this.experimentalLiteralRecovery=experimentalLiteralDestination&&experimentalLiteralRecovery;" in agent,
            "this.experimentalLiteralNamedReview=experimentalLiteralDestination&&experimentalLiteralNamedReview;" in agent,
            "if(!experimentalLiteralRecovery||literalRecoveryUsed||literalRecoveryTicket!=null||literalNamedPending!=null||literalNamedTicket!=null||" in agent,
            "boolean root=literalNamedPending==null&&literalNamedTicket==null&&literalEnabled()&&literalAllowed()" in agent,
            "return experimentalLiteralNamedReview&&literalRecoveryTicket==null&&literalEnabled()&&literalAllowed()" in agent,
            "if(literalNamedUsed||literalNamedPending!=null||literalNamedTicket!=null||literalRecoveryTicket!=null||" in agent,
            "if(literalAttempted||literalNamedPending!=null||literalNamedTicket!=null||!literalAllowed()||first.literalProof==null)return false;" in agent,
            "if(verifyLiteral(screen))return;\n            if(proposeLiteralNamed(screen))return;" in agent,
            "if(!active()||literalRecoveryTicket!=null||literalNamedPending!=null||literalNamedTicket!=null)return;" in agent,
            "if(pendingDecision&&literalNamedPending!=null){literalNamedPending=null;literalNamedTicket=null;}" in agent,
            "if(literalRecoveryTicket!=ticket)return;" in agent,
            "literalRecoveryUsed=true;literalAttempted=true;literalRecoveryTicket=ticket;" in agent,
            "literalAttempted=false;observe();" in agent,
            "if(literalDestination==request&&second!=null&&retryLiteralProof(first,second))return;" in agent,
            "literalRecoveryTicket=null;\n        literalNamedPending=null;literalNamedTicket=null;" in agent,
            "literalNamedPending=null;literalNamedTicket=null;\n        if(literalRecoveryTicket!=null){literalRecoveryTicket=null;literalDestination=null;literalAttempted=true;}" in agent,
            "s.literalUnsafeWindows=badWindows;s.literalUnsafeContents=badContents;s.literalScanTime=scanTime;" in agent,
            "literalNamedTicket=new LiteralNamedReview.Ticket(approval,literalDestination,decision,selected," in agent,
            "literalNamedPending==d&&ticket!=null&&ticket.take(run,literalDestination,d,expected," in agent,
            "if(!authorized){retry();return;}\n            }\n            if(!run.reserve(" in agent,
            "boolean manual=decision.literalReview||screen.duplicates(selected)>1" in agent,
            "long literalUnsafeWindows=-1,literalUnsafeContents=-1,literalScanTime=-1;" in screen,
            "scan.verifyLiteralDestination();\n                scan.verifyLiteralNamed();" in screen,
            "new LiveAgent(this)" in controls,
            agent.count('LiteralDestination.same(first.literalWindowEvents,second.literalWindowEvents,literalWindowEvents,')==2,
            agent.count('literalRecoveryUsed=true')==1,
            agent.count('literalNamedTicket=new LiteralNamedReview.Ticket')==1,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        # Reuse the two independently accepted immutable pure helpers.
        original=(HERE.parent/'literal-proof-recovery'/'literal-proof-recovery.patch').read_text()
        marker='+++ b/ai-knop/LiteralProofRecovery.java\n'
        part=original.split(marker)[1].splitlines()[1:]
        if not part or any(not line.startswith('+') for line in part):raise ValueError('unexpected helper patch')
        if (src/'LiteralProofRecovery.java').read_text()!='\n'.join(line[1:] for line in part)+'\n':
            raise ValueError('replacement helper differs from standalone accepted helper')
        named=(HERE.parent/'literal-named-review'/'literal-named-review.patch').read_text()
        named_part=named.split('+++ b/ai-knop/LiteralNamedReview.java\n')[1].splitlines()[1:]
        if not named_part or any(not line.startswith('+') for line in named_part):raise ValueError('unexpected named helper patch')
        if (src/'LiteralNamedReview.java').read_text()!='\n'.join(line[1:] for line in named_part)+'\n':
            raise ValueError('named helper differs from standalone accepted helper')
        test=root/'test';test.mkdir()
        sources=[HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(sources,test,output)
        proof={}
        for name,prefix,expected in (('LiteralProofRecoveryTest','Literal terminal replacement controls: ',74251),
            ('LiteralNamedReviewTest','Literal named review controls: ',4221)):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            a=run(cmd).decode().strip();b=run(cmd).decode().strip()
            if a!=b or not a.startswith(prefix) or int(a.rsplit(' ',1)[1])!=expected:raise ValueError('missing or nonidentical controls '+name)
            proof[name]=expected
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_named_recovery_composition',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof),indent=2))
if __name__=='__main__':main()
