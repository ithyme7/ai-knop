#!/usr/bin/env python3
"""Build a CATEGORICAL DIAGNOSTIC variant, not the frozen comparison APK.
Uses the actual frozen source and permissions, adding log-only observations.
No private text, task content, keys, screenshots, fake outcomes or changed guards.
"""
import argparse,importlib.util,json,shutil,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'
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
        ('        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null,localExactOnly);',
         '        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null,localExactOnly);\n        StudyDiagnostic.mark("run_created");'),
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

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='study-categorical-diagnostic-') as name:
        temp=Path(name)
        baseline,candidate,_=recipe.prepare(args.checkout.resolve(),RECIPE,temp)
        frozen=recipe.source_inputs(candidate)
        marks=instrument(candidate)
        result=recipe.build_apk(candidate,temp/'diagnostic-build',args.sdk.resolve(),args.output.resolve())
        print(json.dumps(dict(measurement='instrumented diagnostic only; not frozen candidate',frozen_recipe=RECIPE,
            log_only_source_anchors=marks,original_source_manifest_sha256=frozen['sha256'],
            diagnostic_apk_sha256=result['apk_sha256'],physical_device_runs=0,actual_model_calls=0)))
if __name__=='__main__':main()
