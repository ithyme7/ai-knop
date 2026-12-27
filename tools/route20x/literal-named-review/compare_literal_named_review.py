"""Build the isolated default-off exact named-button review proposal.
JVM/source checks only; physical execution and speed require separate paired study.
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
    with tempfile.TemporaryDirectory(prefix='literal-named-review-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/'literal-destination'/'literal-destination.patch',
                 HERE.parent/'literal-entry'/'literal-entry.patch',
                 HERE/'literal-named-review.patch']
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        controls=(src/'Controls.java').read_text()
        live=(src/'Live.java').read_text()
        checks=[
            "LiveAgent(Controls service){this(service,false);}" in agent,
            "this(service,experimentalLiteralDestination,false);" in agent,
            "this.experimentalLiteralNamedReview=experimentalLiteralDestination&&experimentalLiteralNamedReview;" in agent,
            "literalNamedUsed=false;literalNamedPending=null;literalNamedTicket=null;" in agent,
            "return experimentalLiteralNamedReview&&literalEnabled()&&literalAllowed()&&ModelLink.live()&&path==null&&!pathStep&&!hintStep&&!seeking;" in agent,
            "screen.literalContent==contentEvents&&sameWindow(screen)" in agent,
            "screen.literalContent==contentEvents&&literalNamedAllowed();" in agent,
            "if(literalNamedUsed||literalNamedPending!=null||!literalNamedCurrent(screen)||screen.literalProof!=null)return false;" in agent,
            "!literalDestination.title.equals(h.option.label)||screen.duplicates(h)!=1" in agent,
            "new Live.Decision(\"choose\",choice,0,0,\"\",\"Ik heb de exact gevraagde knop gevonden.\",true,true);" in agent,
            "literalNamedUsed=true;literalNamedPending=d;literalNamedTicket=null;" in agent,
            "if(verifyLiteral(screen))return;\n            if(proposeLiteralNamed(screen))return;" in agent,
            "requested,literalNamed,(s,err)->" in agent,
            "if(decision.literalReview){\n            if(literalNamedPending!=decision" in agent,
            "boolean granted=!decision.literalReview&&selected.option.manual()&&covered(screen,selected);" in agent,
            "boolean manual=decision.literalReview||screen.duplicates(selected)>1" in agent,
            "signal(RunSignals.REVIEW);phase(RunTiming.REVIEW);c.helper.liveReview(note,reason,()->{" in agent,
            "literalNamedTicket=new LiteralNamedReview.Ticket(approval,literalDestination,decision,selected," in agent,
            "!c.gate.current(approvalEpoch)||!sameWindow(screen)" in agent,
            "inspect(true,validateAgain,d.literalReview,(after,notUsed)->" in agent,
            "!granted&&resolved==d.index&&after.literalNamedChoice==resolved&&before.key().equals(after.key())" in agent,
            "after.duplicates(h)==1&&after.fresh(h)&&literalNamedCurrent(after);" in agent,
            "literalNamedPending==d&&ticket!=null&&ticket.take(run,literalDestination,d,expected," in agent,
            "if(!authorized){retry();return;}\n            }\n            if(!run.reserve(" in agent,
            "literalNamedPending=null;literalNamedTicket=null;\n        privacy=null;" in agent,
            "literalNamedPending=null;literalNamedTicket=null;\n        dropPath();" in agent,
            "this(action,index,x,y,value,text,local,false);" in live,
            "if(literalReview&&(!local||watch||vision||verified||browse||!\"named\".equals(item.type)||" in live,
            "!LiteralNamedReview.goal(goal,item.label)" in live,
            "if(literalReview||verified||index!=0||!value.isEmpty())return false;" in live,
            "!n.isClickable()||n.isLongClickable()||n.isCheckable()||n.isEditable()||n.isScrollable()" in screen,
            "!\"android.widget.Button\".contentEquals(n.getClassName())" in screen,
            "literalDestination.exact(n.getText(),n.getContentDescription())" in screen,
            "literalNamedFrame.see(text,desc,eligible,eligible?new LiteralHeading(n,box):null);" in screen,
            "!masks.isEmpty()||surfaces!=0||horizontalSurfaces!=0||!repeatedNames.isEmpty()" in screen,
            "!proof.node.equals(h.control)||!proof.node.equals(h.origin)" in screen,
            "!proof.box.equals(h.box)||duplicates(h)!=1||!fresh(h)" in screen,
            "if(literalNamedFrame!=null&&n.isVisibleToUser())literalNamedFrame.invalidate();" in screen,
            "if(literalNamed&&literal!=null&&granted&&run.task&&!run.vision&&!run.watch&&!run.reading&&!demo&&apps.length==1)" in screen,
            "scan.verifyLiteralDestination();\n                scan.verifyLiteralNamed();" in screen,
            "new LiveAgent(this)" in controls,
            agent.count('literalNamedTicket=new LiteralNamedReview.Ticket')==1,
            agent.count('literalNamedUsed=true')==1,
            agent.count('respond(screen,d);return true;')>=1,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'LiteralNamedReviewTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.LiteralNamedReviewTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Literal named review controls: '):raise ValueError('nonidentical proof test')
        count=int(a.rsplit(' ',1)[1])
        if count!=4221:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_named_review',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=count),indent=2))
if __name__=='__main__':main()
