"""Compile bounded revalidation of the original unclaimed prefix offer.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-preflight-recheck-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated','literal-prefix-cleanup','literal-prefix-unicode','literal-prefix-reobserve','literal-prefix-preflight-recheck')]
        for patch in patches:run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        def snapshot():return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()}
        before=snapshot()
        original_agent=(src/'LiveAgent.java').read_text()
        original_memory=(src/'LiteralPrefixMemory.java').read_text()
        original_shape=(src/'LiteralPrefixShape.java').read_text()
        original_proof=(src/'LiteralProofRecovery.java').read_text()
        patch=HERE/'literal-proof-requeue.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        memory=(src/'LiteralPrefixMemory.java').read_text()
        proofsrc=(src/'LiteralProofRecovery.java').read_text()
        checks=[
            set(after)==set(before),
            {name for name in before if before[name]!=after[name]}=={'LiveAgent.java','LiteralProofRecovery.java'},
            shape==original_shape,
            memory==original_memory,
            'prefixIdentity,false);' in agent,
            agent.split('    private boolean verifyLiteral(',1)[1]==original_agent.split('    private boolean verifyLiteral(',1)[1],
            proofsrc.split('        boolean take(',1)[1]==original_proof.split('        boolean take(',1)[1],
            proofsrc.split('    static final class Ticket',1)[0]==original_proof.split('    static final class Ticket',1)[0],
            'now-queued>MAX_QUEUE_MS-DELAY_MS' in proofsrc,
            'currentWindows-windows!=1||contents<0||currentContents!=contents' in proofsrc,
            'badWindows!=unsafeWindows||unsafeContents<0||badContents!=unsafeContents' in proofsrc,
            'new Ticket(owner,request,queued,stop,tag,window,movement,actions,turns,currentWindows,contents,unsafeWindows,unsafeContents,true)' in proofsrc,
            agent.index('if(!root){c.cancel("Het oorspronkelijke scherm is veranderd. Gestopt.");return;}')<agent.index('ticket.requeue(run,literalDestination')<agent.index('if(!ticket.take(run,literalDestination'),
            'literalRecoveryTicket=replacement;' in agent,
            all(x not in agent.split('if(experimentalLiteralRecoveryRequeue){',1)[1].split('if(!ticket.take(',1)[0] for x in ('performAction(', 'run.reserve(', 'prefixMemory.claim(', 'prefixMemory.propose(', 'c.tap(', 'literalAttempted=false', 'finish(')),
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-prefix-cleanup'/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-prefix-unicode'/'LiteralPrefixUnicodeTest.java',HERE.parent/'literal-prefix-reobserve'/'LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck'/'LiteralPrefixPreflightRecheckTest.java',HERE/'LiteralProofRequeueTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralPrefixUnicodeTest','LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest','LiteralProofRecoveryTest','LiteralNamedReviewTest','LiteralProofRequeueTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            if name=='LiteralPrefixUnicodeTest':cmd.append('host')
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_proof_requeue_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
