"""Compile terminal proof quiet recovery: one redundant status update removed.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-terminal-quiet-recovery-') as name:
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
        patch=HERE/'literal-terminal-quiet-recovery.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        memory=(src/'LiteralPrefixMemory.java').read_text()
        old='        info("Controle","Ik controleer de titel opnieuw.");\n        delay(APP,LiteralProofRecovery.DELAY_MS,()->resumeLiteralProof(ticket,bounds,window));'
        new='        // Keep the existing visible live status/STOP while the discarded proof is\n        // replaced. Do not trigger an overlay animation between the ticket stamp\n        // and the independent full scans; the original window checks stay strict.\n        delay(APP,LiteralProofRecovery.DELAY_MS,()->resumeLiteralProof(ticket,bounds,window));'
        checks=[
            set(after)==set(before),
            {name for name in before if before[name]!=after[name]}=={'LiveAgent.java'},
            agent.count(new)==1,
            agent.replace(new,old,1)==original_agent,
            memory==original_memory,
            shape==original_shape,
            'literalRecoveryUsed=true;literalAttempted=true;literalRecoveryTicket=ticket;' in agent,
            'if(!ticket.take(run,literalDestination,now(),c.gate.epoch()' in agent,
            'if(!root){c.cancel("Het oorspronkelijke scherm is veranderd. Gestopt.");return;}' in agent,
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-prefix-cleanup'/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-prefix-unicode'/'LiteralPrefixUnicodeTest.java',HERE.parent/'literal-prefix-reobserve'/'LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck'/'LiteralPrefixPreflightRecheckTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralPrefixUnicodeTest','LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            if name=='LiteralPrefixUnicodeTest':cmd.append('host')
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_terminal_quiet_recovery_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
