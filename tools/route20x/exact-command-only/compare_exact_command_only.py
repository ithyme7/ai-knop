"""Build the combined default-off immutable exact current-viewport command capability from exact pinned source.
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
    with tempfile.TemporaryDirectory(prefix='exact-command-only-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for part in ('exact-read','exact-entry','exact-retry','exact-pair','combined','route-commit','exact-language','exact-question','combined-language','composer-handoff','exact-private-notice','exact-command-only'):
            patch=HERE.parent/part/(part+'.patch')
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        (src/'RouteKernel.java').write_text((HERE.parent/'java'/'RouteKernel.java').read_text().replace('package route20x;','package nl.lokaal.aiknop;',1))
        for name in ('RouteKernelBridge.java','StructuralRows.java'):
            shutil.copyfile(HERE.parent/'android'/name,src/name)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        panel=(src/'LivePanel.java').read_text();run_src=(src/'Live.java').read_text()
        controls=(src/'Controls.java').read_text()
        companion=(src/'Companion.java').read_text()
        checks=[
            'this(service,experimentalExactRead,experimentalExactPairs,verifiedScope,allowTransfer,false);' in live,
            'experimentalPrivateNotice=experimentalExactRead&&privateNotice;' in live,
            'this(service,experimentalExactRead,experimentalExactPairs,verifiedScope,allowTransfer,privateNotice,false);' in live,
            'experimentalExactCommands=experimentalExactRead&&exactCommands;' in live,
            'c.live.localExactGoal(goal);' in panel,
            'localExactOnly&&!Live.readHere(goal)&&experimentalExactCommands' in live,
            'if(localCommand&&(!localExactOnly||!ExactViewportRead.explicitCommand(goal)))' in run_src,
            'this(goal,watch,vision,now,assisted,localExactOnly,false);' in run_src,
            '(!readHere(goal)&&!localCommand)' in run_src,
            'experimentalExactCommands&&ExactViewportRead.explicitCommand(goal)' in live,
            'return exactReadsEnabled()&&ExactViewportRead.parse(goal)!=null&&' in live,
            'reason==RunSignals.VIEW_TEXT,hasShared,r.vision,r.count(),r.turns()' in live,
            'c.cancel(err);\n                if(privateNotice)c.helper.localPrivateNotice();' in live,
            'c.targetId<0&&c.targetPackage.isEmpty()' in companion,
            'c.gate.ready(SystemClock.uptimeMillis()),c.live.active(),c.task.active()' in companion,
            'card("Niet afgerond","Sluit",()->c.cancel(null),"",null)' in companion,
            'text(a,ExactPrivateNotice.TEXT,16,LIGHT)' in companion,
            'LivePanel(Controls service){this(service,false);}' in panel,
            'final LivePanel livePanel=new LivePanel(this);' in controls,
            'if(c.mode!=WRITE)' in panel,
            'composerPending=true;composerExpected=expected;' in panel,
            'if(!composerPending||composerExpected!=expected||ticket!=generation||!c.gate.current(epoch)||c.mode!=VERIFY)return;' in panel,
            'c.actions.post(()->completeComposerHandoff(text,expected,pkg,ticket,epoch,started,0));' in panel,
            'c.actions.postDelayed(()->completeComposerHandoff(text,expected,pkg,ticket,epoch,started,retries+1),wait);' in panel,
            'if(state==ExactComposerHandoff.READY)' in panel,
            'preview(text,false,null,false,true,true,true);return;' in panel,
            'if(quick){if(!prepared)c.preparing("Even kijken…");}' in panel,
            'composerPending=false;composerExpected=-1;' in panel,
            'if(livePanel.composerEvent(e))return;' in controls,
            'return window(true,pkg,true)!=null&&targetId==expected&&pkg.equals(targetPackage)?' in controls,
            'if(state!=ExactComposerHandoff.READY)return state;' in controls,
            'if(!c.startWindow()){c.cancel("Oorspronkelijk scherm gewijzigd. Gestopt.");return;}' in panel,
            'access!=ModelLink.approvals()||!allowedNow(access,suggested)' in panel,
            'actions.removeCallbacksAndMessages(null)' in controls,
            'final boolean reading,localExactOnly;' in run_src,
            'localExactOnly||!valid(tag,now)||pending||turns>=maxTurns' in run_src,
            'localExactOnly||!valid(tag,now)||pending||watch||count()>=maxActions' in run_src,
            'c.live.startExactQuestion(text,approved,submittedWindow);return;' in panel,
            'Live.readHere(goal)&&!vision&&!localQuestion' in panel,
            'if(exactSubmittedWindow<0||!exactAllowed()){refuseExactQuestion();return;}' in live,
            live.index('if(run.localExactOnly){refuseExactQuestion();return;}')<live.index('if(!run.reading&&observeExperiment(screen))return;'),

            'if(!d.routeCandidate&&!run.reserve(run.tag(),now(),dispatchScene,h.option,advanced))' in live,
            'long dispatched=d.routeCandidate?0:checkedDispatchStart(h,d);' in live,
            'return reservation.commit(' in live,
            '()->run.reserve(run.tag(),now(),dispatchScene,h.option,advanced)' in live,
            'if(reservation.refused()){repeatedCheckedAction();return;}' in live,
            'if(reservation.uncertain())' in live,
            'retry();return; // true no-attempt: history and clock untouched' in live,
            live.index('if(d.routeCandidate&&(experimentProposal==null||experimentProposal.decision!=d||!"nav".equals(h.option.type)))')<live.index('final String dispatchScene='),
            live.index('return reservation.commit(')<live.index('actionAt[0]=checkedDispatchStart(h,d);'),

            'LiveAgent(Controls service){this(service,false,false,null,false);}' in live,
            'new LiveAgent(this)' in (src/'Controls.java').read_text(),
            'this.experimentalExactPairs=experimentalExactRead&&experimentalExactPairs;' in live,
            'experiment=verifiedScope==null?null:new RouteKernelBridge(allowTransfer);' in live,
            'experiment!=null&&exactRead==null&&!exactRetryPending&&routeScope()' in live,
            '!run.localExactOnly&&experimentEnabled()&&index==0&&apps.length==1' in live,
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
        compile_java([HERE.parent/'combined'/'CombinedLaneTest.java',HERE.parent/'exact-pair'/'ExactNativePairTest.java',transfer,HERE.parent/'route-commit'/'RouteCommitTest.java',HERE.parent/'exact-question'/'ExactQuestionRunTest.java',HERE.parent/'exact-language'/'ExactLanguageTest.java',HERE.parent/'composer-handoff'/'ExactComposerHandoffTest.java',HERE.parent/'exact-private-notice'/'ExactPrivateNoticeTest.java',HERE/'ExactCommandRunTest.java'],test,output)
        proof={}
        for name in ('CombinedLaneTest','ExactNativePairTest','RouteTransferTest','RouteCommitTest','ExactQuestionRunTest','ExactLanguageTest','ExactComposerHandoffTest','ExactPrivateNoticeTest','ExactCommandRunTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('nonidentical proof test '+name)
            proof[name]=a
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_exact_command_only',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof),indent=2))
if __name__=='__main__':main()
