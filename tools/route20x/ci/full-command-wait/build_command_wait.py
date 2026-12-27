#!/usr/bin/env python3
"""Materialize exact immutable command plus independently tested witnessed WAIT budget.
Never install or sign here; same frozen fixture-only scope and model transport.
"""
import argparse,importlib.util,json,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'
FROZEN_SOURCE='ea2c09addc86ad651a38b64e892b49777d243b27a1884d2a48612f7d6b198458'
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)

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
        result=recipe.build_apk(candidate,temp/'handoff-build',args.sdk.resolve(),args.output.resolve())
        print(json.dumps(dict(measurement='full uninstrumented immutable command with witnessed WAIT budget APK build',
            frozen_recipe=RECIPE,frozen_source_manifest_sha256=FROZEN_SOURCE,
            handoff_patch_sha256=recipe.sha(patch),notice_patch_sha256=recipe.sha(notice),reference_source_manifest_sha256=command['sha256'],wait_budget_patch_sha256=recipe.sha(wait_patch),candidate_source_manifest_sha256=updated['sha256'],exact_command_patch_sha256=recipe.sha(budget),
            candidate_apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(different),physical_device_runs=0,actual_model_calls=0)))
if __name__=='__main__':main()
