"""Build the combined default-off read + route experiment from exact pinned source.
No real model, device, timing or production scope resolver.
"""
import argparse,io,json,shutil,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args();sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='combined-route-read-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for part in ('exact-read','exact-entry','exact-retry','exact-pair','combined'):
            patch=HERE.parent/part/(part+'.patch')
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        (src/'RouteKernel.java').write_text((HERE.parent/'java'/'RouteKernel.java').read_text().replace('package route20x;','package nl.lokaal.aiknop;',1))
        for name in ('RouteKernelBridge.java','StructuralRows.java'):
            shutil.copyfile(HERE.parent/'android'/name,src/name)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false,false,null,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'this.experimentalExactPairs=experimentalExactRead&&experimentalExactPairs;' in live,
            'experiment=verifiedScope==null?null:new RouteKernelBridge(allowTransfer);' in live,
            'experiment!=null&&exactRead==null&&!exactRetryPending&&routeScope()' in live,
            'if(hasShared||ExactViewportRead.parse(run.goal,experimentalExactPairs)!=null)return false;' in live,
            live.index('if(exactLocal(screen))return;')<live.index('if(!run.reading&&observeExperiment(screen))return;'),
            'abandonExperiment();dropExactRead();' in live,
            'abandonExperiment();experimentTried=false;' in live,
            'proofGeneration==exactGeneration&&observed==contentEvents' in live,
            'if(d.routeCandidate)' in live,
            'experiment.dispatch(proposal,after,actual->' in live,
            'experimentRevision==MenuStore.experimentalRevision()' in live,
            'if(!source.peer.refresh()||!source.parent.refresh())' in screen,
            'MenuStore.invalidateExperimental();' in (src/'Main.java').read_text()
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        transfer=root/'RouteTransferTest.java'
        transfer.write_text((HERE.parent/'java'/'RouteTransferTest.java').read_text().replace('package route20x;','package nl.lokaal.aiknop;',1))
        compile_java([HERE/'CombinedLaneTest.java',HERE.parent/'exact-pair'/'ExactNativePairTest.java',transfer],test,output)
        proof={}
        for name in ('CombinedLaneTest','ExactNativePairTest','RouteTransferTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('nonidentical proof test '+name)
            proof[name]=a
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_combined_exact_read_and_route',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof),indent=2))
if __name__=='__main__':main()
