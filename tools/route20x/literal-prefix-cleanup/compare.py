"""Compile the isolated failed-prefix scan cleanup without changing any permit.
Host proof only, no Android or speed measurements."""
import argparse,io,json,sys,tarfile,tempfile,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-cleanup-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated')]
        for patch in patches:run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        def snapshot():return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()}
        before=snapshot()
        original_agent=(src/'LiveAgent.java').read_text()
        patch=HERE/'literal-prefix-cleanup.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patch],root)
        after=snapshot()
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();shape=(src/'LiteralPrefixShape.java').read_text()
        checks=[
            set(before)==set(after),
            {name for name in before if before[name]!=after[name]}=={'LiteralPrefixShape.java','LiveScreen.java','LiveAgent.java'},
            agent==original_agent.replace('if(prefixMemory==null||prefixNamed)return;','if(prefixMemory==null||prefixNamed||prefixStarted&&prefixSession==null)return;'),
            'if(prefixFrame==null||!prefixFrame.accepting())return;' in screen,
            'if(prefixParents!=null&&!prefixFrame.accepting()){prefixParents.clear();prefixParents=null;}' in screen,
            'finally{if(scan.prefixFrame!=null||scan.prefixMemory!=null)scan.discardPrefixShape();}' in screen,
            'if(prefixFrame!=null)prefixFrame.invalidate();\n        prefixFrame=null;prefixMemory=null;' in screen,
            'nonempty(txt)&&(txt.length()>88||!Live.canShare(txt.toString()))' in screen,
            'nonempty(desc)&&(desc.length()>88||!Live.canShare(desc.toString()))' in screen,
            'for(int[] box:boxes)java.util.Arrays.fill(box,0);' in shape,
            'java.util.Arrays.fill(expectedParents,0);java.util.Arrays.fill(buttonNodes,0);' in shape,
        ]
        if not all(checks):raise AssertionError([i for i,v in enumerate(checks) if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE.parent/'literal-prefix-integrated'/'LiteralPrefixDispatchTest.java',HERE/'LiteralPrefixCleanupTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralPrefixCleanupTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_prefix_cleanup_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
