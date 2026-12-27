"""Compile isolated heading recovery and actual runner wiring.
Never install or run against a physical device; pure source/identity tests.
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
    args=parser.parse_args();sdk=args.android_jar.resolve();root=args.checkout.resolve()
    with tempfile.TemporaryDirectory(prefix='android-heading-retry-') as name:
        work=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],root)),mode='r:') as tar:
            tar.extractall(work,filter='data')
        src=work/'ai-knop'
        kernel=work/'tools/route20x/java';kernel.mkdir(parents=True)
        shutil.copyfile(root/'tools/route20x/java/RouteKernel.java',kernel/'RouteKernel.java')
        for patch in (HERE.parent/'heading-routes'/'heading-routes.patch',HERE.parent/'android'/'runner-hooks.patch'):
            run(['git','apply','--check',patch],work);run(['git','apply',patch],work)
        (src/'RouteKernel.java').write_text((kernel/'RouteKernel.java').read_text().replace('package route20x;','package nl.lokaal.aiknop;',1))
        for file in ('RouteKernelBridge.java','StructuralRows.java'):
            shutil.copyfile(HERE.parent/'android'/file,src/file)
        patch=HERE.parent/'heading-routes'/'android-heading.patch'
        run(['git','apply','--check',patch],work);run(['git','apply',patch],work)
        run(['git','apply','--check',HERE/'heading-retry.patch'],work)
        run(['git','apply',HERE/'heading-retry.patch'],work)
        run(['git','apply','--check',HERE.parent/'heading-preflight'/'heading-preflight.patch'],work)
        run(['git','apply',HERE.parent/'heading-preflight'/'heading-preflight.patch'],work)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text();bridge=(src/'RouteKernelBridge.java').read_text()
        checks=[
            'RouteHeadingRecovery.preflight(experimentHeading,d.routeCandidate,' in live,
            'before.structuralHeading(),after.structuralHeading())){retry();return;}' in live,
            live.index('RouteHeadingRecovery.preflight(experimentHeading,d.routeCandidate,')<live.index('if(!run.reserve(run.tag(),now(),after.visualKey(pixels)'),

            'LiveAgent(Controls service){this(service,null);}' in live,
            'LiveAgent(Controls service,RouteKernelBridge.ScopeProof verifiedScope){this(service,verifiedScope,false);}' in live,
            'experimentHeading=verifiedScope!=null&&verifiedHeading;' in live,
            'RouteHeadingIdentity.captureAllowed(experimentHeadingGoal,experimentTried,' in live,
            'experimentLease!=null,experimentHeadingGoal&&experimentPermitted(),r.vision,hasShared,' in live,
            'experimentLease!=null&&experiment.mode()==RouteKernelBridge.TRAIN' in live,
            'if(hasShared||experimentProposal!=null){abandonExperiment();return false;}' in live,
            'headingEvents!=contentEvents||headingWindows!=experimentWindowEpoch' in live,
            's.invalidateRouteHeading();' in live,
            'if(recoverHeading(r,tag,s,pendingDecision,invalidHeading,headingEvents,headingWindows,position))return;' in live,
            'pendingDecision||oldHeading==0||!valid(owner,tag)||!experimentPermitted()' in live,
            'experimentTerminal.at==1&&experimentTerminal.steps.size()==1' in live,
            'if(!valid(owner,tag)||!c.gate.current(stopEpoch)||!c.stopReady())return;' in live,
            'count==owner.count()&&turns==owner.turns()&&events==contentEvents&&windows==experimentWindowEpoch' in live,
            'revision==MenuStore.experimentalRevision()' in live,
            'abandonExperiment();experimentTried=true;reread();return;' in live,
            'kind==AccessibilityEvent.TYPE_WINDOWS_CHANGED&&e.getWindowId()!=c.targetId' in live,
            'kind==AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED&&' in live,
            'observe(); // independently refresh and traverse the entire current native tree' in live,
            'if(!run.reading&&!experimentHeadingGoal&&routeScope()&&prior==null&&!lab&&apps.length==1&&c.allApps())' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'if(captureHeading)scan.routeHeadingFrame=new RouteHeadingIdentity.Frame<>();' in screen,
            'if(misses>0||pinned||captureHeading)' in screen,
            'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
            'scan.verifyRouteHeading();' in screen,
            'routeHeadingFrame.reject();' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'if(!source.node.refresh())return;' in screen,
            'masks.isEmpty()?routeHeadingFrame.prove():null;' in screen,
            'controls.containsKey(title.toLowerCase(Locale.ROOT))' in screen,
            'source.box.equals(box)' in screen,
            'if(headingBound&&heading==0)return null;' in bridge,
            'mapping.codes(),true,false,true,true,heading,headingBound' in bridge,
            '(!headingBound||screen.structuralHeading()==intent.target)' in bridge,
            '(!headingBound||observedEvidence.structuralHeading()==intent.target)' in bridge,
            'if (!access.allowed() || action!=proposal.decision.index || marker!=proposal.decision.markerIndex)' in bridge
        ]
        if not all(checks):raise ValueError('incomplete heading wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=work/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=work/'test';test.mkdir()
        compile_java([HERE/'HeadingRecoveryTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.HeadingRecoveryTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical identity test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_heading_recovery',
            actual_model_calls=0,native_task_runs=0,physical_device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))
if __name__=='__main__':main()
