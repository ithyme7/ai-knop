#!/usr/bin/env python3
"""Instrument the exact full composer/notice study variant with closed log categories only.
Never install or sign here; same frozen fixture-only scope and model transport.
"""
import argparse,importlib.util,json,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'
FROZEN_SOURCE='ea2c09addc86ad651a38b64e892b49777d243b27a1884d2a48612f7d6b198458'
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)

old_spec=importlib.util.spec_from_file_location('original_diagnostics',HERE.parent/'full-study-diagnostic'/'diagnostic_build.py')
old_diag=importlib.util.module_from_spec(old_spec);old_spec.loader.exec_module(old_diag)

def additional_markers(src):
    marks=0
    for name,pairs in [["LivePanel.java",[["        if(!composerPending||composerExpected!=expected||ticket!=generation||!c.gate.current(epoch)||c.mode!=VERIFY)return;","        if(!composerPending||composerExpected!=expected||ticket!=generation||!c.gate.current(epoch)||c.mode!=VERIFY){StudyDiagnostic.mark(\"handoff_stale\");return;}"],["        int state=c.exactComposerWindow(expected,pkg);","        int state=c.exactComposerWindow(expected,pkg);\n        StudyDiagnostic.mark(state==ExactComposerHandoff.READY?\"handoff_ready\":state==ExactComposerHandoff.WAIT?\"handoff_wait\":\"handoff_refused\");"],["        if(wait>0){\n            c.actions.postDelayed(()->completeComposerHandoff","        if(wait>0){\n            StudyDiagnostic.mark(\"handoff_wait_scheduled\");c.actions.postDelayed(()->completeComposerHandoff"],["        if(type==android.view.accessibility.AccessibilityEvent.TYPE_WINDOWS_CHANGED&&e.getWindowId()==composerExpected&&\n           (e.getWindowChanges()&android.view.accessibility.AccessibilityEvent.WINDOWS_CHANGE_REMOVED)!=0){","        if(type==android.view.accessibility.AccessibilityEvent.TYPE_WINDOWS_CHANGED&&e.getWindowId()==composerExpected&&\n           (e.getWindowChanges()&android.view.accessibility.AccessibilityEvent.WINDOWS_CHANGE_REMOVED)!=0){\n            StudyDiagnostic.mark(\"handoff_window_removed\");"],["           e.getWindowId()!=composerExpected&&c.exactComposerForeignEvent(e.getWindowId())){","           e.getWindowId()!=composerExpected&&c.exactComposerForeignEvent(e.getWindowId())){\n            StudyDiagnostic.mark(\"handoff_foreign_window\");"],["    private void completeComposerHandoff(String text,int expected,String pkg,int ticket,long epoch,long started,int retries){","    private void completeComposerHandoff(String text,int expected,String pkg,int ticket,long epoch,long started,int retries){\n        StudyDiagnostic.mark(\"handoff_callback\");"]]],["LiveAgent.java",[["    private void dropExactRead(){","    private void dropExactRead(){\n        if(exactRead!=null)StudyDiagnostic.mark(\"exact_dropped\");"],["    private void refuseExactQuestion(){","    private void refuseExactQuestion(){\n        StudyDiagnostic.mark(\"exact_question_refused\");"],["            !exactAllowed()||c.window(false,apps[0].pkg,true)==null){\n            dropExactRead();return;","            !exactAllowed()||c.window(false,apps[0].pkg,true)==null){\n            StudyDiagnostic.mark(\"exact_event_refused\");dropExactRead();return;"],["            first.exactUnstable||!exactAllowed()||!sameWindow(first))){\n            dropExactRead();observe();return true;","            first.exactUnstable||!exactAllowed()||!sameWindow(first))){\n            StudyDiagnostic.mark(\"exact_first_frame_invalid\");dropExactRead();observe();return true;"],["           !first.exactAvailable()){dropExactRead();return false;}","           !first.exactAvailable()){StudyDiagnostic.mark(\"exact_first_unavailable\");dropExactRead();return false;}"],["            if(retryExact())return;\n            dropExactRead();observe();","            if(retryExact())return;\n            StudyDiagnostic.mark(\"exact_second_unconfirmed\");dropExactRead();observe();"]]]]:
        path=src/name;text=path.read_text()
        for before,after in pairs:
            text=recipe.replace_one(text,before,after);marks+=1
        path.write_text(text)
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
        original=changed['sha256']
        marks=old_diag.instrument(candidate)+additional_markers(candidate)
        result=recipe.build_apk(candidate,temp/'handoff-build',args.sdk.resolve(),args.output.resolve())
        print(json.dumps(dict(measurement='full handoff/notice categorical diagnostic only',log_only_anchors=marks,original_experiment_source_sha256=original,
            frozen_recipe=RECIPE,frozen_source_manifest_sha256=FROZEN_SOURCE,
            handoff_patch_sha256=recipe.sha(patch),notice_patch_sha256=recipe.sha(notice),diagnostic_source_manifest_sha256=recipe.source_inputs(candidate)['sha256'],
            candidate_apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(different),physical_device_runs=0,actual_model_calls=0)))
if __name__=='__main__':main()
