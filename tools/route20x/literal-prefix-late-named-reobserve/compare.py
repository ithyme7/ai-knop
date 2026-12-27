"""Compile one extra bounded exact-named re-observation after structural navigation.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-late-named-reobserve-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated','literal-prefix-cleanup','literal-prefix-unicode','literal-prefix-reobserve','literal-prefix-preflight-recheck')]
        for patch in patches:run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        def snapshot():return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()}
        before=snapshot()
        original_agent=(src/'LiveAgent.java').read_text()
        original_reobserve=(src/'LiteralPrefixReobserve.java').read_text()
        original_shape=(src/'LiteralPrefixShape.java').read_text()
        patch=HERE/'literal-prefix-late-named-reobserve.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        reobserve=(src/'LiteralPrefixReobserve.java').read_text()
        # Outside the scoped re-observation block (and its run-local reset),
        # exact unchanged source includes all scanner, named approval,
        # offer claim, dispatch, terminal verification and STOP logic.
        prefix=agent.split('    // A second observation',1)[0].replace(',prefixNamedReobserveUsed;',';').replace('prefixReobserveUsed=false;prefixNamedReobserveUsed=false;','prefixReobserveUsed=false;')
        old_prefix=original_agent.split('    private boolean retryPrefixScene',1)[0]
        block=agent.split('    // A second observation',1)[1].split('    private void observePrefix',1)[0]
        testsuffix=agent.split('    private void observePrefix',1)[1]
        checks=[
            set(after)==set(before),
            {name for name in before if before[name]!=after[name]}=={'LiveAgent.java','LiteralPrefixReobserve.java'},
            shape==original_shape,
            prefix==old_prefix,
            testsuffix==original_agent.split('    private void observePrefix',1)[1],
            reobserve.split('    static final class Stamp',1)[1]==original_reobserve.split('    static final class Stamp',1)[1],
            'prefixSession!=null,run.count(),exactLateNamedButton(screen)' in block,
            'if(lateNamed)prefixNamedReobserveUsed=true;else prefixReobserveUsed=true;' in block,
            block.index('if(ticket==null)return false;')<block.index('prefixNamedReobserveUsed=true;')<block.index('resumePrefixScene(ticket,lateNamed)'),
            '(!lateNamed||exactLateNamedButton(fresh))&&' in block,
            'screen.literalProof!=null||screen.literalNamedChoice<1' in block,
            'literalDestination.title.equals(h.option.label)&&screen.duplicates(h)==1' in block,
            'ticket.complete(prefixStamp(current),fresh==null?null:fresh.literalPrefixShape,eligible)' in block,
            'if(!accepted){abortPrefix(true);prefixStarted=true;}' in block,
            block.index('prefixReobserve=null;')<block.index('if(active())observed(fresh);'),
            all(x not in block for x in ('performAction(', 'run.reserve(', 'prefixMemory.claim(', 'prefixMemory.propose(', 'c.tap(', 'respond(', 'execute(')),
            'prefixNamedReobserveUsed=false;' in agent,
            agent.count('prefixNamedReobserveUsed=false;')==1,
            agent.count('prefixNamedReobserveUsed=true;')==1,
            'if(pending&&active())c.cancel("Routegeheugen gewijzigd. Gestopt.");' in agent,
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-prefix-cleanup'/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-prefix-unicode'/'LiteralPrefixUnicodeTest.java',HERE.parent/'literal-prefix-reobserve'/'LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck'/'LiteralPrefixPreflightRecheckTest.java',HERE/'LiteralLateNamedReobserveTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralPrefixUnicodeTest','LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest','LiteralLateNamedReobserveTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            if name=='LiteralPrefixUnicodeTest':cmd.append('host')
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_prefix_late_named_reobserve_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
