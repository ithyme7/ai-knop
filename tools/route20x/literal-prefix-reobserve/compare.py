"""Compile one bounded fresh prefix proof replacement.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-reobserve-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated','literal-prefix-cleanup','literal-prefix-unicode')]
        for patch in patches:run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        def snapshot():return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()}
        before=snapshot()
        original_agent=(src/'LiveAgent.java').read_text()
        original_shape=(src/'LiteralPrefixShape.java').read_text()
        patch=HERE/'literal-prefix-reobserve.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        old_body=original_agent.split('        inspectLiteral((screen,unused)->{\n            if(screen==null){',1)[1].split('\n        });\n    }\n    // Both halves',1)[0]
        old_body='            if(screen==null){'+old_body
        old_body='\n'.join(x[4:] if x.startswith('    ') else x for x in old_body.split('\n'))
        new_body=agent.split('    private void observed(LiveScreen screen){\n        if(!active()||run.paused())return;\n',1)[1].split('\n    }\n    // Both halves',1)[0]
        checks=[
            set(after)-set(before)=={'LiteralPrefixReobserve.java'},set(before).issubset(after),
            {name for name in before if before[name]!=after[name]}=={'LiveAgent.java'},
            shape==original_shape,
            new_body==old_body.replace('        if(verifyLiteral(screen))return;\n        observePrefix(screen);',
                '        if(verifyLiteral(screen))return;\n        if(retryPrefixScene(screen))return;\n        observePrefix(screen);'),
            agent.split('    private boolean prefixSceneCurrent',1)[1].split('    private boolean prefixSame',1)[0]==original_agent.split('    private boolean prefixSceneCurrent',1)[1].split('    private boolean prefixSame',1)[0],
            agent.split('    private PrefixReceipt prefixPreflight',1)[1].split('    private boolean prefixReceiptCurrent',1)[0]==original_agent.split('    private PrefixReceipt prefixPreflight',1)[1].split('    private boolean prefixReceiptCurrent',1)[0],
            agent.split('    private void publishPrefix',1)[1].split('    private boolean literalNamedAllowed',1)[0]==original_agent.split('    private void publishPrefix',1)[1].split('    private boolean literalNamedAllowed',1)[0],
            'prefixReobserveUsed=true;prefixReobserve=ticket;' in agent,
            'prefixReobserveUsed=false;' in agent,
            'prefixSceneCurrent(fresh)&&' in agent,
            'if(pending&&active())c.cancel("Routegeheugen gewijzigd. Gestopt.");' in agent,
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-prefix-cleanup'/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-prefix-unicode'/'LiteralPrefixUnicodeTest.java',HERE/'LiteralPrefixReobserveTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralPrefixUnicodeTest','LiteralPrefixReobserveTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            if name=='LiteralPrefixUnicodeTest':cmd.append('host')
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_prefix_reobserve_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
