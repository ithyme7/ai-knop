"""Compile direct-target-only early review with original-deadline fallback.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-direct-review-reveal-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated','literal-prefix-cleanup','literal-prefix-unicode','literal-prefix-reobserve','literal-prefix-preflight-recheck')]
        for patch in patches:run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        def snapshot():return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()}
        before=snapshot()
        original_agent=(src/'LiveAgent.java').read_text()
        original_named=(src/'LiteralNamedReview.java').read_text()
        original_shape=(src/'LiteralPrefixShape.java').read_text()
        patch=HERE/'literal-prefix-direct-review-reveal.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        new_named=(src/'LiteralNamedReview.java').read_text()
        start=agent.index('            Runnable showReview=()->{')
        end=agent.index('        }else {\n            boolean fastNav',start)
        replacement=agent[start:end]
        card,only_schedule=replacement.split('            // No earlier structural action',1)
        old_reveal=card.replace('            Runnable showReview=()->{','            delay(PREVIEW,calm?720:350,()->{',1)
        if not old_reveal.endswith('            };\n'):raise AssertionError('original review body mismatch')
        old_reveal=old_reveal[:-len('            };\n')]+'            });\n'
        helper_start=new_named.index('    // Presentation only. No ticket')
        helper_end=new_named.index('    static final class Ticket',helper_start)
        checks=[
            set(after)==set(before),
            {name for name in before if before[name]!=after[name]}=={'LiveAgent.java','LiteralNamedReview.java'},
            agent[:start]+old_reveal+agent[end:]==original_agent,
            new_named[:helper_start]+new_named[helper_end:]==original_named,
            'decision.literalReview&&literalNamedPending==decision&&!lab&&!run.watch&&!granted&&!browse' in only_schedule,
            'if(calm||run.count()!=0||!exactLocal){' in only_schedule,
            'delay(PREVIEW,calm?720:LiteralNamedReview.NORMAL_REVEAL_MS,showReview);' in only_schedule,
            'LiteralNamedReview.earlyPresentation(false,run.count(),exactLocal,literalNamedCurrent(screen))' in only_schedule,
            'if(run.count()==0&&literalNamedPending==decision&&literalNamedCurrent(screen))' in only_schedule,
            'long normalDue=now()+LiteralNamedReview.NORMAL_REVEAL_MS;' in only_schedule,
            'long remaining=Math.max(0,normalDue-now());' in only_schedule,
            'if(remaining>0)delay(PREVIEW,remaining,showReview);else showReview.run();' in only_schedule,
            '}else delay(PREVIEW,Math.max(0,normalDue-now()),showReview);' in only_schedule,
            all(term not in only_schedule for term in ('execute(', 'run.reserve(', 'performAction(', 'c.tap(', 'new LiteralNamedReview.Ticket', 'c.helper.liveReview', 'retry()', 'abortPrefix(')),
            'delay(PREVIEW,calm?470:135,()->execute(screen,selected,decision));' in card,
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-prefix-cleanup'/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-prefix-unicode'/'LiteralPrefixUnicodeTest.java',HERE.parent/'literal-prefix-reobserve'/'LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck'/'LiteralPrefixPreflightRecheckTest.java',HERE/'LiteralDirectReviewRevealTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralPrefixUnicodeTest','LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest','LiteralDirectReviewRevealTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            if name=='LiteralPrefixUnicodeTest':cmd.append('host')
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_prefix_direct_review_reveal_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
