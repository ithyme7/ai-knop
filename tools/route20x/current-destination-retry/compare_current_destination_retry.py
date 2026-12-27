"""Build the isolated bounded destination recovery and completion verification.
No SDK stubs simulated as Android proof; JVM controls only, no timing.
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
    with tempfile.TemporaryDirectory(prefix='current-destination-retry-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for patch in (HERE.parent/'current-destination'/'current-destination.patch',HERE.parent/'current-destination-entry'/'current-destination-entry.patch',HERE/'current-destination-retry.patch'):
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        panel=(src/'LivePanel.java').read_text();companion=(src/'Companion.java').read_text()
        proof=(src/'CurrentDestination.java').read_text()
        checks=[
            'DestinationRetryGate.event(destinationOriginal(),!destinationRetryUsed&&!destinationFinishing' in live,
            'destinationRetryUsed=true;destinationRetryPending=true;destinationGeneration++;' in live,
            'contentEvents==destinationRetryEvents&&movement==destinationRetryMovement' in live,
            'c.gate.epoch()==destinationRetryStopEpoch' in live,
            'CurrentDestination.explicit(run.goal)' in live,
            'delay(APP,35,this::observe);return true;' in live,
            'destinationAllowed()&&c.gate.current(stopEpoch)&&proofGeneration==destinationGeneration' in live,
            'DestinationRetryGate.frame(second.destinationGeneration,proofGeneration,second.destinationEvents,contentEvents)' in live,
            'destinationConfirmed=true;dropCurrentDestination();' in live,
            'DestinationRetryGate.completion(destinationSubmittedWindow>=0&&CurrentDestination.explicit(run.goal)!=null' in live,
            'if(completion==DestinationRetryGate.VERIFY){verifyExplicitDestination();return;}' in live,
            'if(destinationFinishing){if(scanning==null)refuseDestination();return;}' in live,
            'int destinationEvents=-1,destinationGeneration=-1;' in screen,
            'CurrentDestination.explicit(s)!=null' in companion,
            'DestinationSubmissionGate.fresh(command,value!=null&&value.equals(s)' in companion,
            'c.live.currentDestinationEnabled()' in companion,
            companion.count('requestCurrentDestination(s)')==1,
            'DestinationSubmissionGate.same(c.stopReady(),c.direct(),destinationStartWindow,c.targetId,current.equals(c.targetPackage))' in panel,
            'String exact=destinationCurrent?null:' in panel,
            'if(destinationCurrent)return;' in panel,
            'if(destinationCurrent||planning||watch||partial' in panel,
            'if(bindDestination)c.live.bindDestinationSubmission(text,approved[0].pkg,submittedWindow)' in panel,
            'bindDestination?false:imageIfNeeded' in panel,
            'CurrentDestination.explicit(goal)==null' in live,
            'destinationSubmittedWindow!=c.targetId' in live,
            'destinationSubmittedPackage.equals(c.targetPackage)' in live,
            'return allowed(goal,90)?title(EXPLICIT.matcher(goal)):null;' in proof,
            'LiveAgent(Controls service){this(service,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'CurrentDestination.parse(run.goal)' in live,
            'CurrentDestination.sameEvents(events,contentEvents' in live,
            'first.destinationProof.same(second.destinationProof)' in live,
            'first.key().equals(second.key())' in live,
            'if(currentDestination(screen))return;' in live,
            'c.gate.current(stopEpoch)' in live,
            'dropCurrentDestination();observe();' in live,
            'delay(PREVIEW,calm?340:60,()->{' in live,
            'if(misses>0||pinned||destination!=null)' in screen,
            'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
            'scan.verifyDestination();' in screen,
            'if(!source.node.refresh())return;' in screen,
            'navigation(destination.title)==0' in screen,
            '!controls.containsKey(destination.title.toLowerCase(Locale.ROOT))' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'masks.isEmpty()&&!drafting' in screen,
            'if(i>=16||!own(parent)||secret(parent)||parent.isClickable()' in screen
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE.parent/'current-destination'/'CurrentDestinationTest.java',HERE.parent/'current-destination-entry'/'DestinationSubmissionTest.java',HERE/'DestinationRetryTest.java'],test,output)
        proof_results={}
        for name in ('CurrentDestinationTest','DestinationSubmissionTest','DestinationRetryTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('nonidentical proof test '+name)
            proof_results.update(a)
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_destination_retry_and_completion',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof_results),indent=2))
if __name__=='__main__':main()
