"""Compile the isolated natural-language exact-read grammar and exercise proof checks.
These checks do not prove Android label relations or any speedup.
"""
import argparse
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args();sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='exact-language-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for part in ('exact-read','exact-entry','exact-retry','exact-pair','exact-language'):
            patch=HERE.parent/part/(part+'.patch')
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        proof=(src/'ExactViewportRead.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in live,
            'this(service,experimentalExactRead,false);' in live,
            'this.experimentalExactPairs=experimentalExactRead&&experimentalExactPairs;' in live,
            live.count('ExactViewportRead.parse(run.goal,experimentalExactPairs)')==2,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'static Request parse(String goal){return parse(goal,false);}' in proof,
            'cardinality=0; // the explicitly quoted label list sets the count' in proof,
            'if(!question.matches())return null;' in proof,
            'ExactSubmissionGate.fresh(command,value!=null&&value.equals(s),' in (src/'Companion.java').read_text(),
            'label.getLabelFor(),back=value.getLabeledBy()' in screen,
            'link.equals(value)||!back.equals(label)' in screen,
            'parent.getChildCount()!=2' in screen,
            'first.equals(label)||!second.equals(value)' in screen,
            'if(!own(parent)||!own(other)||!parent.equals(other)' in screen,
            'Rect.intersects(labelBox,valueBox)' in screen,
            'if(!exactRequest.nativePairs)return false;' in screen,
            'pendingPairs.add(new PendingPair(label,node,box,link));' in screen,
            'pendingPairs.remove(match);' in screen,
            '(pendingPairs==null||pendingPairs.isEmpty())?exactFrame.prove():null;' in screen,
            'if(!source.peer.refresh()||!source.parent.refresh())' in screen,
            'if(!source.equals(current)' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            'if(exactFrame!=null)exactText(n,box);' in screen,
            'before.exactVerified.same(exactVerified)' in screen,
            'exactRetryUsed=true;exactRetryPending=true;exactGeneration++;' in live,
            'proofGeneration==exactGeneration&&observed==contentEvents' in live,
            'delay(PREVIEW,calm?340:60,()->{' in live,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'ExactLanguageTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.ExactLanguageTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical proof test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_natural_exact_read',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))

if __name__=='__main__':main()
