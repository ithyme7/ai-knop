"""Build the isolated default-off closed navigation review experiment.
Physical execution, approval UX and speed are not established by this host suite.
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
    with tempfile.TemporaryDirectory(prefix='closed-nav-review-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/'literal-destination'/'literal-destination.patch',
                 HERE.parent/'literal-entry'/'literal-entry.patch',HERE/'closed-nav-review.patch']
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        live=(src/'Live.java').read_text();controls=(src/'Controls.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in agent,
            'this(service,experimentalLiteralDestination,false);' in agent,
            'new LiveAgent(this)' in controls,
            'experimentalLiteralDestination&&experimentalClosedNav' in agent,
            'return experimentalClosedNav&&literalEnabled()&&literalAllowed();' in agent,
            'checking,requested,closedNav,(s,err)->' in agent,
            'if(closedNav&&!closedNavAllowed()){retry();return;}' in agent,
            'scan.closedNav=closedNav&&granted&&!run.vision&&!run.watch&&!demo&&run.task&&!run.reading&&apps.length==1;' in screen,
            'if(scan.closedNav){scan.closedCounts=new HashMap<>();' in screen,
            'if(misses>0||pinned||literal!=null||scan.closedNav)' in screen,
            'if(closedNav&&n.isVisibleToUser())closedForeign=true;' in screen,
            'closedSeen(n);' in screen,
            'if(secret(n))throw new Sensitive(PROTECTED_VIEW);' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
            '"android.widget.Button".contentEquals(n.getClassName())' in screen,
            'n.getActionList().contains(AccessibilityAction.ACTION_CLICK)' in screen,
            'ClosedNavReview.exact(n.getText(),n.getContentDescription())' in screen,
            '!box.equals(original)' in screen,
            'i>=16||!own(parent)||secret(parent)||parent.isClickable()' in screen,
            'closedCounts.getOrDefault(h.option.label,0)!=1' in screen,
            'closedEligibility(h,duplicates(h)==1)' in screen,
            'if(review||choice.closedReview)item.put("confirm",true);' in screen,
            'if(h.option.closedReview)return true;' in agent,
            'if(h.option.closedReview)return false;' in agent,
            'boolean manual=selected.option.closedReview||' in agent,
            'if(selected.option.closedReview&&(!closedNavAllowed()||decision.local||decision.verified||decision.browse' in agent,
            'c.helper.liveReview(note,reason,()->{' in agent,
            'if(!closedNavAllowed()||!valid(approval,tag)||!c.gate.current(approvalEpoch))' in agent,
            agent.count('new ClosedNavReview.Ticket(')==1,
            'closedPermit=ticket!=null&&ticket.take(run,expected,d,c.gate.epoch(),run.tag(),' in agent,
            'closedNavAllowed()&&!granted&&!d.local&&!d.browse&&!d.verified&&after.duplicates(h)==1&&after.fresh(h)' in agent,
            'if(!closedPermit){retry();return;}' in agent,
            'h.option,advanced,closedPermit)' in agent,
            'private void retry(){closedReviewTicket=null;refresh(true);}' in agent,
            'private void clearWork(){\n        closedReviewTicket=null;' in agent,
            'return reserve(tag,now,scene,choice,advanced,false);' in live,
            'if(choice.closedReview!=closedPermit||closedPermit&&(!task||reading||LiteralDestination.namedApp(goal)==null))return false;' in live,
            'item.closedReview&&(local||verified||browse||LiteralDestination.namedApp(goal)==null)' in live,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'ClosedNavReviewTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.ClosedNavReviewTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Closed navigation review checks: '):raise ValueError('nonidentical proof test')
        count=int(a.rsplit(' ',1)[1])
        if count<1100:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_closed_navigation_review',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=count),indent=2))
if __name__=='__main__':main()
