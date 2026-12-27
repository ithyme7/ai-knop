#!/usr/bin/env python3
"""Diagnostic-only immutable command+WAIT build; no task text or private values logged.
Never install or sign here; same frozen fixture-only scope and model transport.
"""
import argparse,importlib.util,json,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'
FROZEN_SOURCE='ea2c09addc86ad651a38b64e892b49777d243b27a1884d2a48612f7d6b198458'
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)

def instrument(src):
    marks=0
    def modify(name,changes):
        nonlocal marks
        path=src/name
        text=path.read_text()
        for old,new in changes:
            text=recipe.replace_one(text,old,new)
            marks+=1
        path.write_text(text)
    modify('Controls.java',[
        (' private void cancel(String reason,boolean done){',' private void cancel(String reason,boolean done){\n  StudyDiagnostic.cancel(reason);'),
        ('  return id>=0&&window(true,null,true)!=null&&targetId==id&&pkg.equals(targetPackage);',
         '  boolean valid=id>=0&&window(true,null,true)!=null&&targetId==id&&pkg.equals(targetPackage);\n  StudyDiagnostic.mark(valid?"start_window_ok":"start_window_refused");return valid;'),
        (' void armDirect(String label,Runnable execute){',' void armDirect(String label,Runnable execute){\n  StudyDiagnostic.mark("arm_direct");'),
        ('   execute.run();','   StudyDiagnostic.mark("arm_direct_callback");execute.run();'),
    ])
    modify('Companion.java',[
        ('    void submit(String value){','    void submit(String value){\n        StudyDiagnostic.mark("submit");'),
        ('            c.livePanel.requestExact(s);return;','            StudyDiagnostic.mark("exact_submission_admitted");c.livePanel.requestExact(s);return;'),
    ])
    modify('StudyScope.java',[
        ('        if(code==0||!owner()||!pkg.equals(c.targetPackage))return null;',
         '        if(code==0||!owner()||!pkg.equals(c.targetPackage)){StudyDiagnostic.mark("scope_owner_refused");return null;}'),
        ('        return identities.accept(code,stamp)?stamp:null;',
         '        boolean ok=identities.accept(code,stamp);StudyDiagnostic.mark(ok?"scope_stamp_ok":"scope_stamp_refused");return ok?stamp:null;'),
    ])
    modify('LivePanel.java',[
        ('    void requestExact(String text){','    void requestExact(String text){\n        StudyDiagnostic.mark("panel_request_exact");'),
        ('        lookup=PhoneApps.available(c,exact,items->{','        lookup=PhoneApps.available(c,exact,items->{\n            StudyDiagnostic.mark("catalog_callback");'),
        ('            if(exactCurrent){\n                if(!exactStart())','            if(exactCurrent){\n                StudyDiagnostic.mark("catalog_exact_current");\n                if(!exactStart())'),
        ('    private boolean schedule(int turn,boolean suggested){','    private boolean schedule(int turn,boolean suggested){\n        StudyDiagnostic.mark("panel_schedule");'),
        ('        if(!allowedNow(access,suggested))return false;',
         '        if(!allowedNow(access,suggested)){StudyDiagnostic.mark("schedule_permission_refused");return false;}'),
        ('    private void begin(LiveFast local,boolean imageIfNeeded,boolean whole){',
         '    private void begin(LiveFast local,boolean imageIfNeeded,boolean whole){\n        StudyDiagnostic.mark("panel_begin");'),
        ('    private void consent(boolean images){','    private void consent(boolean images){\n        StudyDiagnostic.mark(images?"consent_image":"consent_text");'),
    ])
    modify('LiveAgent.java',[
        ('    void startExactQuestion(String goal,Phone.Entry[] approved,int expectedWindow){',
         '    void startExactQuestion(String goal,Phone.Entry[] approved,int expectedWindow){\n        StudyDiagnostic.mark("agent_question_entry");'),
        ('    void bindExactSubmission(String goal,String pkg,int window){',
         '    void bindExactSubmission(String goal,String pkg,int window){\n        StudyDiagnostic.mark("agent_bind_submission");'),
        ('        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null,localExactOnly,\n            localExactOnly&&!Live.readHere(goal)&&experimentalExactCommands);',
         '        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null,localExactOnly,\n            localExactOnly&&!Live.readHere(goal)&&experimentalExactCommands);\n        StudyDiagnostic.mark("run_created");'),
        ('                exactRead=ExactViewportRead.parse(run.goal,experimentalExactPairs);\n                if(exactRead!=null)exactWindow=c.targetId;',
         '                exactRead=ExactViewportRead.parse(run.goal,experimentalExactPairs);\n                StudyDiagnostic.mark(exactRead!=null?"exact_parsed":"exact_parse_refused");\n                if(exactRead!=null)exactWindow=c.targetId;'),
        ('    private boolean exactLocal(LiveScreen first){','    private boolean exactLocal(LiveScreen first){\n        StudyDiagnostic.mark("exact_local_observation");'),
        ('        exactRetryUsed=true;exactRetryPending=true;exactGeneration++;','        StudyDiagnostic.mark("exact_retry_armed");exactRetryUsed=true;exactRetryPending=true;exactGeneration++;'),
        ('        delay(APP,35,this::observe);return true;','        StudyDiagnostic.mark("exact_retry_resumed");delay(APP,35,this::observe);return true;'),
        ('                checkedFact="Exacte zichtbare waarde tweemaal gecontroleerd";',
         '                StudyDiagnostic.mark("exact_confirmed");checkedFact="Exacte zichtbare waarde tweemaal gecontroleerd";'),
        ('    private void finish(String message,boolean ok){','    private void finish(String message,boolean ok){\n        StudyDiagnostic.mark(ok?"finish_requested_ok":"finish_requested_refused");'),
    ])
    shutil.copyfile(HERE/'StudyDiagnostic.java',src/'StudyDiagnostic.java')
    return marks

def additional_markers(src):
    marks=0
    for name,pairs in [["LivePanel.java",[["        if(!composerPending||composerExpected!=expected||ticket!=generation||!c.gate.current(epoch)||c.mode!=VERIFY)return;","        if(!composerPending||composerExpected!=expected||ticket!=generation||!c.gate.current(epoch)||c.mode!=VERIFY){StudyDiagnostic.mark(\"handoff_stale\");return;}"],["        int state=c.exactComposerWindow(expected,pkg);","        int state=c.exactComposerWindow(expected,pkg);\n        StudyDiagnostic.mark(state==ExactComposerHandoff.READY?\"handoff_ready\":state==ExactComposerHandoff.WAIT?\"handoff_wait\":\"handoff_refused\");"],["        if(wait>0){\n            c.actions.postDelayed(()->completeComposerHandoff","        if(wait>0){\n            StudyDiagnostic.mark(\"handoff_wait_scheduled\");c.actions.postDelayed(()->completeComposerHandoff"],["        if(type==android.view.accessibility.AccessibilityEvent.TYPE_WINDOWS_CHANGED&&e.getWindowId()==composerExpected&&\n           (e.getWindowChanges()&android.view.accessibility.AccessibilityEvent.WINDOWS_CHANGE_REMOVED)!=0){","        if(type==android.view.accessibility.AccessibilityEvent.TYPE_WINDOWS_CHANGED&&e.getWindowId()==composerExpected&&\n           (e.getWindowChanges()&android.view.accessibility.AccessibilityEvent.WINDOWS_CHANGE_REMOVED)!=0){\n            StudyDiagnostic.mark(\"handoff_window_removed\");"],["           e.getWindowId()!=composerExpected&&c.exactComposerForeignEvent(e.getWindowId())){","           e.getWindowId()!=composerExpected&&c.exactComposerForeignEvent(e.getWindowId())){\n            StudyDiagnostic.mark(\"handoff_foreign_window\");"],["    private void completeComposerHandoff(String text,int expected,String pkg,int ticket,long epoch,long started,long firstWait,int retries){","    private void completeComposerHandoff(String text,int expected,String pkg,int ticket,long epoch,long started,long firstWait,int retries){\n        StudyDiagnostic.mark(\"handoff_callback\");"]]],["LiveAgent.java",[["    private void dropExactRead(){","    private void dropExactRead(){\n        if(exactRead!=null)StudyDiagnostic.mark(\"exact_dropped\");"],["    private void refuseExactQuestion(){","    private void refuseExactQuestion(){\n        StudyDiagnostic.mark(\"exact_question_refused\");"],["            !exactAllowed()||c.window(false,apps[0].pkg,true)==null){\n            dropExactRead();return;","            !exactAllowed()||c.window(false,apps[0].pkg,true)==null){\n            StudyDiagnostic.mark(\"exact_event_refused\");dropExactRead();return;"],["            first.exactUnstable||!exactAllowed()||!sameWindow(first))){\n            dropExactRead();observe();return true;","            first.exactUnstable||!exactAllowed()||!sameWindow(first))){\n            StudyDiagnostic.mark(\"exact_first_frame_invalid\");dropExactRead();observe();return true;"],["           !first.exactAvailable()){dropExactRead();return false;}","           !first.exactAvailable()){StudyDiagnostic.mark(\"exact_first_unavailable\");dropExactRead();return false;}"],["            if(retryExact())return;\n            dropExactRead();observe();","            if(retryExact())return;\n            StudyDiagnostic.mark(\"exact_second_unconfirmed\");dropExactRead();observe();"]]]]:
        path=src/name;text=path.read_text()
        for before,after in pairs:
            text=recipe.replace_one(text,before,after);marks+=1
        path.write_text(text)
    return marks

def reason_markers(src):
    marks=0
    def modify(name,changes):
        nonlocal marks
        path=src/name;text=path.read_text()
        for before,after in changes:
            text=recipe.replace_one(text,before,after);marks+=1
        path.write_text(text)
    # Return the exact evaluated boolean from a single evaluation. Preserve
    # order and short-circuit semantics; never requery Android for logging.
    modify('LivePanel.java',[
        ('if(!ownsComposerHandoff(ticket,epoch,expected,pkg)||!ComposerWaitBudget.within(experimentalComposerWaitBudget,started,firstWait,now)||\n           !c.live.exactReadsEnabled()){',
         'if(!StudyDiagnostic.guard(ownsComposerHandoff(ticket,epoch,expected,pkg),"handoff_pre_owner")||!StudyDiagnostic.guard(ComposerWaitBudget.within(experimentalComposerWaitBudget,started,firstWait,now),"handoff_pre_deadline")||\n           !StudyDiagnostic.guard(c.live.exactReadsEnabled(),"handoff_pre_scope")){'),
        ('if(!ownsComposerHandoff(ticket,epoch,expected,pkg)||!ComposerWaitBudget.within(experimentalComposerWaitBudget,started,firstWait,now)){',
         'if(!StudyDiagnostic.guard(ownsComposerHandoff(ticket,epoch,expected,pkg),"handoff_post_owner")||!StudyDiagnostic.guard(ComposerWaitBudget.within(experimentalComposerWaitBudget,started,firstWait,now),"handoff_post_deadline")){'),
        ('        final long witnessedWait=ComposerWaitBudget.first(experimentalComposerWaitBudget,started,firstWait,now,\n            state==ExactComposerHandoff.WAIT);',
         '        final long witnessedWait=ComposerWaitBudget.first(experimentalComposerWaitBudget,started,firstWait,now,\n            state==ExactComposerHandoff.WAIT);\n        if(witnessedWait>=0&&firstWait<0)StudyDiagnostic.mark("handoff_wait_witnessed");'),
        ('long wait=state==ExactComposerHandoff.WAIT?ComposerWaitBudget.delay(experimentalComposerWaitBudget,retries,started,witnessedWait,now):0;',
         'long wait=state==ExactComposerHandoff.WAIT?ComposerWaitBudget.delay(experimentalComposerWaitBudget,retries,started,witnessedWait,now):0;\n        if(state==ExactComposerHandoff.WAIT&&wait==0)StudyDiagnostic.mark("handoff_wait_exhausted");')
    ])
    modify('Controls.java',[
        ('pkg==null||pkg.isEmpty()||!pkg.equals(targetPackage))return ExactComposerHandoff.REFUSE;',
         'pkg==null||pkg.isEmpty()||!pkg.equals(targetPackage)){StudyDiagnostic.mark("handoff_metadata_entry_refused");return ExactComposerHandoff.REFUSE;}'),
        ('if(windows==null||windows.size()>64)return ExactComposerHandoff.REFUSE;',
         'if(windows==null||windows.size()>64){StudyDiagnostic.mark("handoff_metadata_unavailable");return ExactComposerHandoff.REFUSE;}'),
        ('int state=ExactComposerHandoff.foreground(true,present,foreground,foreign);',
         'int state=ExactComposerHandoff.foreground(true,present,foreground,foreign);\n   StudyDiagnostic.mark(foreign?"handoff_metadata_foreign":!present?"handoff_metadata_missing":!foreground?"handoff_metadata_unfocused":"handoff_metadata_focused");'),
        ('return window(true,pkg,true)!=null&&targetId==expected&&pkg.equals(targetPackage)?\n       ExactComposerHandoff.READY:ExactComposerHandoff.REFUSE;',
         'return StudyDiagnostic.guard(window(true,pkg,true)!=null&&targetId==expected&&pkg.equals(targetPackage),"handoff_metadata_root_refused")?\n       ExactComposerHandoff.READY:ExactComposerHandoff.REFUSE;'),
        ('}catch(RuntimeException refused){return ExactComposerHandoff.REFUSE;}',
         '}catch(RuntimeException refused){StudyDiagnostic.mark("handoff_metadata_exception");return ExactComposerHandoff.REFUSE;}')
    ])
    return marks

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='full-private-notice-') as name:
        temp=Path(name)
        baseline,candidate,_=recipe.prepare(args.checkout.resolve(),RECIPE,temp)
        frozen=recipe.source_inputs(candidate)
        recipe.require(frozen['sha256']==FROZEN_SOURCE,'unexpected frozen source')
        patch=HERE.parent.parent/'composer-handoff'/'composer-handoff.patch'
        recipe.run(('git','apply','--check',patch),candidate.parent)
        recipe.run(('git','apply',patch),candidate.parent)
        notice=HERE.parent.parent/'exact-private-notice'/'exact-private-notice.patch'
        recipe.run(('git','apply','--check',notice),candidate.parent)
        recipe.run(('git','apply',notice),candidate.parent)
        controls=candidate/'Controls.java'
        controls.write_text(recipe.replace_one(controls.read_text(),
            'final LivePanel livePanel=new LivePanel(this);','final LivePanel livePanel=new LivePanel(this,true);'))
        controls.write_text(recipe.replace_one(controls.read_text(),
            'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true);',
            'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true);'))
        changed=recipe.source_inputs(candidate)
        different={p for p,d in changed['paths'].items() if frozen['paths'].get(p)!=d}
        recipe.require(different=={'Controls.java','LivePanel.java','ExactComposerHandoff.java','LiveAgent.java','Companion.java','ExactPrivateNotice.java'} and
            set(frozen['paths']).issubset(changed['paths']),'unexpected source changes')
        recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(candidate/'AndroidManifest.xml').read_bytes() and
            (baseline/'ModelLink.java').read_bytes()==(candidate/'ModelLink.java').read_bytes(),'manifest or transport changed')
        reference=changed
        recipe.require(reference['sha256']=='fd31f298e1781ff2aaf772a8d734a31fd1585546a3855f929f88819b7b3f2498','unexpected full notice reference source')
        budget=HERE.parent.parent/'exact-command-only'/'exact-command-only.patch'
        # The frozen full study has stronger fixture-scope entry checks
        # than the generic host-only overlay. Adapt ONLY context lines in
        # this temporary patch; never replace the actual stronger guard.
        scoped=budget.read_text()
        contexts=(
            ('     boolean exactReadsEnabled(){return experimentalExactRead;}',
             '     boolean exactReadsEnabled(){return experimentalExactRead&&experimentScope instanceof StudyScope&&((StudyScope)experimentScope).exactTarget();}'),
            ('         if(!experimentalExactRead||active()||calm||!c.direct()||!c.stopReady()||',
             '         if(!exactReadsEnabled()||active()||calm||!c.direct()||!c.stopReady()||'),
            ('         if(localExactOnly&&(!experimentalExactRead||watch||vision||read||demo||local!=null||context!=null||',
             '         if(localExactOnly&&(!exactReadsEnabled()||watch||vision||read||demo||local!=null||context!=null||'),
        )
        for before,after in contexts:scoped=recipe.replace_one(scoped,before,after)
        adapted=temp/'scoped-exact-command.patch';adapted.write_text(scoped)
        recipe.run(('git','apply','--check',adapted),candidate.parent)
        recipe.run(('git','apply',adapted),candidate.parent)
        live=(candidate/'LiveAgent.java').read_text()
        recipe.require(all(after[1:] in live for _,after in contexts) and
            'return exactReadsEnabled()&&ExactViewportRead.parse(goal)!=null&&' in live and
            'if(!exactReadsEnabled()||!c.stopReady()||!c.direct()||!run.goal.equals(goal)||' in live and
            'active()&&exactReadsEnabled()&&routeScope()' in live,'full StudyScope check no longer intact')
        controls.write_text(recipe.replace_one(controls.read_text(),
            'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true);','final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true,true);'))
        updated=recipe.source_inputs(candidate)
        different={p for p,d in updated['paths'].items() if reference['paths'].get(p)!=d}
        recipe.require(different=={'Controls.java','LivePanel.java','LiveAgent.java','Live.java','ExactViewportRead.java'} and set(reference['paths']).issubset(updated['paths']),'unexpected exact command source changes')
        command=updated
        recipe.require(command['sha256']=='a49078edceb8146455ec032f931e1c55d729f44a5a013d5a02e2af66f87369a8','unexpected immutable-command comparator')
        wait_patch=HERE.parent.parent/'composer-wait-budget'/'composer-wait-budget.patch'
        recipe.run(('git','apply','--check',wait_patch),candidate.parent)
        recipe.run(('git','apply',wait_patch),candidate.parent)
        controls.write_text(recipe.replace_one(controls.read_text(),
            'final LivePanel livePanel=new LivePanel(this,true);','final LivePanel livePanel=new LivePanel(this,true,true);'))
        updated=recipe.source_inputs(candidate)
        different={p for p,d in updated['paths'].items() if command['paths'].get(p)!=d}
        recipe.require(different=={'Controls.java','LivePanel.java','ComposerWaitBudget.java'} and set(command['paths']).issubset(updated['paths']),'unexpected command+WAIT source changes')
        recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(candidate/'AndroidManifest.xml').read_bytes() and
            (baseline/'ModelLink.java').read_bytes()==(candidate/'ModelLink.java').read_bytes(),'manifest or transport changed')
        original=updated['sha256']
        anchor_count=instrument(candidate)+additional_markers(candidate)+reason_markers(candidate)
        result=recipe.build_apk(candidate,temp/'handoff-build',args.sdk.resolve(),args.output.resolve())
        print(json.dumps(dict(measurement='instrumented immutable command+WAIT diagnostic only',
            frozen_recipe=RECIPE,frozen_source_manifest_sha256=FROZEN_SOURCE,
            handoff_patch_sha256=recipe.sha(patch),notice_patch_sha256=recipe.sha(notice),reference_source_manifest_sha256=command['sha256'],wait_budget_patch_sha256=recipe.sha(wait_patch),original_combined_source_manifest_sha256=original,diagnostic_source_manifest_sha256=recipe.source_inputs(candidate)['sha256'],log_only_anchors=anchor_count,exact_command_patch_sha256=recipe.sha(budget),
            candidate_apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(different),physical_device_runs=0,actual_model_calls=0)))
if __name__=='__main__':main()
