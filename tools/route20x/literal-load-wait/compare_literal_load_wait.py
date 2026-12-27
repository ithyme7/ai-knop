"""Build the isolated default-off accepted-action bare-loading wait experiment.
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
    with tempfile.TemporaryDirectory(prefix='literal-load-wait-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        patches=[HERE.parent/'literal-destination'/'literal-destination.patch',
                 HERE.parent/'literal-entry'/'literal-entry.patch',
                 HERE.parent/'closed-nav-review'/'closed-nav-review.patch',HERE/'literal-load-wait.patch']
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        controls=(src/'Controls.java').read_text()
        checks=[
            'LiveAgent(Controls service){this(service,false);}' in agent,
            'this(service,experimentalLiteralDestination,false);' in agent,
            'this(service,experimentalLiteralDestination,experimentalClosedNav,false);' in agent,
            'new LiveAgent(this)' in controls,
            'experimentalLiteralDestination&&experimentalLiteralLoading' in agent,
            'if(!experimentalLiteralLoading)return;' in agent,
            'if(!literalEnabled()||!literalAllowed()||' in agent,
            '"nav".equals(hit.option.type)&&!Live.player(hit.option.label)||hit.option.closedReview' in agent,
            '"named".equals(hit.option.type)&&literalDestination.title.equals(hit.option.label)' in agent,
            'screen.window!=c.targetId||!screen.bounds.equals(c.targetBounds)' in agent,
            'new LiteralLoadWait.Receipt(run,literalDestination,now(),c.gate.epoch(),run.tag(),' in agent,
            'literalLoadingBounds=new Rect(screen.bounds);' in agent,
            'literalEnabled()&&literalAllowed()&&literalLoadingBounds.equals(c.targetBounds)' in agent,
            'literalLoadingReceipt.current(run,literalDestination,now(),c.gate.epoch(),run.tag(),c.targetId,movement,' in agent,
            'if(!literalLoadingActive()||!screen.literalBareLoading){clearLiteralLoading();return false;}' in agent,
            'boolean fresh=literalFresh(screen);' in agent,
            'screen.literalStop==c.gate.epoch()&&screen.literalWindowEvents>=0&&screen.literalContent>=0' in agent,
            '(screen.literalWindowEvents!=literalWindowEvents||screen.literalContent!=contentEvents)&&sameWindow(screen)&&literalLoadingActive()' in agent,
            'run.count(),run.turns(),literalLoadingActive(),true,fresh,dirty)' in agent,
            'info("Laden","Ik wacht op het nieuwe scherm.");waitPage(ms);return true;' in agent,
            'if(waitLiteralLoading(screen))return;\n            if(verifyLiteral(screen))return;' in agent,
            'final boolean bareLoading=requested!=null&&literalLoadingActive();' in agent,
            'checking,requested,closedNav,bareLoading,(s,err)->' in agent,
            'run.progressed(now());blockedMoves=recoveries=0;\n            armLiteralLoading(after,h);' in agent,
            agent.count('armLiteralLoading(after,h)')==1,
            'if(!success){\n                dropPath();' in agent,
            'closedReviewTicket=null;clearLiteralLoading();' in agent,
            'if(bareLoading&&literal!=null&&granted&&run.task&&!run.vision&&!run.watch&&!run.reading&&!demo&&apps.length==1)' in screen,
            'bareLoadingFrame=new LiteralLoadWait.Frame<>();' in screen,
            'scan.verifyLiteralDestination();\n                scan.verifyBareLoading();' in screen,
            'if(bareLoadingFrame!=null&&n.isVisibleToUser())bareLoadingForeign=true;' in screen,
            'if(Live.privateText(n.getText()))throw new Sensitive(TEXT);\n            bareLoadingNode(n,box);' in screen,
            '"android.widget.TextView".contentEquals(n.getClassName())' in screen,
            'plainPage()&&!web&&!loadingCaption()&&surfaces==0&&horizontalSurfaces==0' in screen,
            'bareLoadingForeign,!masks.isEmpty(),clickable!=0,!seenTargets.isEmpty()||literalProof!=null' in screen,
            'LiteralLoadWait.exact(proof.node.getText(),proof.node.getContentDescription())' in screen,
            'if(!proof.node.refresh())return;' in screen,
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'LiteralLoadWaitTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.LiteralLoadWaitTest']
        a=run(cmd).decode().strip();b=run(cmd).decode().strip()
        if a!=b or not a.startswith('Literal accepted-action loading controls: '):raise ValueError('nonidentical proof test')
        count=int(a.rsplit(' ',1)[1])
        if count<5500:raise ValueError('missing deterministic controls')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_literal_loading_receipt',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=count),indent=2))
if __name__=='__main__':main()
