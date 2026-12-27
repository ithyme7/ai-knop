#!/usr/bin/env python3
"""Build late exact named re-observation categorical diagnostic APK.
No install/signing; the temporary opt-in is scoped to the signed Atlas fixture.
"""
import argparse,importlib.util,json,tempfile,shutil,sys
from pathlib import Path
from instrument import instrument
HERE=Path(__file__).resolve().parent
RECIPE='e5a468f42417fe57c8a0094a47a43920ec05a06b'
spec=importlib.util.spec_from_file_location('study_recipe',HERE.parent.parent/'study-build'/'build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
BASE_SOURCE='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();repo=a.checkout.resolve();a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='full-literal-entry-') as name:
        temp=Path(name)
        reference=temp/'verified-reference';reference.mkdir()
        recipe.run((sys.executable,HERE.parent/'full-literal-prefix-preflight-recheck'/'build_literal.py',repo,'--sdk',a.sdk.resolve(),'--output',reference))
        previous=reference/'candidate-unsigned.apk'
        recipe.require(recipe.sha(previous)=='3d41a6a2720fc7273d19bb4f9fbde6c6a6533003614d6cea75c26d74855b32e1','reference APK changed')
        shutil.copyfile(previous,a.output.resolve()/'baseline-unsigned.apk')
        for arm in ('baseline','candidate'):recipe.archive(repo,recipe.BASELINE,'ai-knop',temp/arm)
        baseline=temp/'baseline'/'ai-knop';src=temp/'candidate'/'ai-knop'
        original=recipe.source_inputs(baseline)
        recipe.require(original['sha256']==BASE_SOURCE and recipe.source_inputs(src)['sha256']==BASE_SOURCE,'unexpected pinned source')
        patches=[HERE.parent.parent/'literal-destination'/'literal-destination.patch',HERE.parent.parent/'literal-entry'/'literal-entry.patch',HERE.parent.parent/'literal-named-review'/'literal-named-review.patch',HERE.parent.parent/'literal-named-recovery'/'literal-named-recovery.patch',HERE.parent.parent/'literal-prefix-integrated'/'literal-prefix-integrated.patch',HERE.parent.parent/'literal-prefix-cleanup'/'literal-prefix-cleanup.patch',HERE.parent.parent/'literal-prefix-unicode'/'literal-prefix-unicode.patch',HERE.parent.parent/'literal-prefix-reobserve'/'literal-prefix-reobserve.patch',HERE.parent.parent/'literal-prefix-preflight-recheck'/'literal-prefix-preflight-recheck.patch',HERE.parent.parent/'literal-prefix-late-named-reobserve'/'literal-prefix-late-named-reobserve.patch']
        for patch in patches:
            recipe.run(('git','apply','--check',patch),src.parent);recipe.run(('git','apply',patch),src.parent)
        (src/'LiteralPrefixStudyScope.java').write_bytes((HERE.parent/'full-literal-prefix'/'LiteralPrefixStudyScope.java').read_bytes())
        (src/'LiteralStudyScope.java').write_bytes((HERE.parent/'full-literal-entry'/'LiteralStudyScope.java').read_bytes())
        (src/'StudyInstallIdentity.java').write_bytes(recipe.blob(repo,RECIPE,'tools/route20x/study-build/StudyInstallIdentity.java'))
        def edit(name,changes):
            f=src/name;s=f.read_text()
            for before,after in changes:s=recipe.replace_one(s,before,after)
            f.write_text(s)
        edit('Controls.java',[('final LiveAgent live=new LiveAgent(this);','final LiveAgent live=new LiveAgent(this,true,true,true,new LiteralPrefixStudyScope(this));')])
        edit('LiveAgent.java',[
            ('private final boolean experimentalLiteralDestination,experimentalLiteralNamedReview,experimentalLiteralRecovery;','private final boolean experimentalLiteralDestination,experimentalLiteralNamedReview,experimentalLiteralRecovery;\n    private final LiteralStudyScope literalStudyScope;'),
            ('this.experimentalLiteralDestination=experimentalLiteralDestination;','this.experimentalLiteralDestination=experimentalLiteralDestination;literalStudyScope=prefixIdentity instanceof LiteralPrefixStudyScope?((LiteralPrefixStudyScope)prefixIdentity).scope:new LiteralStudyScope(service);'),
            ('boolean literalEnabled(){return experimentalLiteralDestination;}','boolean literalEnabled(){return experimentalLiteralDestination&&literalStudyScope.exactTarget();}'),
            ('if(experimentalLiteralDestination&&context==null&&apps.length==1&&!vision&&!read&&DirectAccess.ordinary(apps[0]))',
             'if(literalEnabled()&&context==null&&apps.length==1&&!vision&&!read&&DirectAccess.ordinary(apps[0])&&"nl.routeproef.atlas".equals(apps[0].pkg))'),
            ('if(!experimentalLiteralDestination||active()||read||!c.direct()||!c.stopReady()||c.mode!=VERIFY||approved.length!=1||',
             'if(!literalEnabled()||active()||read||!c.direct()||!c.stopReady()||c.mode!=VERIFY||approved.length!=1||!"nl.routeproef.atlas".equals(approved[0].pkg)||'),
            ('return literalDestination!=null&&(scope()||literalDirect&&routeScope())',
             'return literalDestination!=null&&literalEnabled()&&(scope()||literalDirect&&routeScope())'),
        ])
        edit('Companion.java',[('LiteralDestination.namedApp(s)!=null){','"Routeproef Atlas".equals(LiteralDestination.namedApp(s))){')])
        edit('LivePanel.java',[
            ('LiteralDestination.namedApp(text)==null){c.cancel','!"Routeproef Atlas".equals(LiteralDestination.namedApp(text))){c.cancel'),
            ('if(app==null){c.cancel("De expliciet genoemde app is niet uniek beschikbaar. Gestopt.");return;}',
             'if(app==null||!"nl.routeproef.atlas".equals(app.pkg)||!c.live.literalEnabled()){c.cancel("De expliciet genoemde app is niet uniek beschikbaar. Gestopt.");return;}'),
            ('return !literalEntry||selected.size()==1&&!vision','return !literalEntry||c.live.literalEnabled()&&selected.size()==1&&"nl.routeproef.atlas".equals(selected.get(0).pkg)&&!vision'),
        ])
        manifest=recipe.source_inputs(src)
        different={p for p,d in manifest['paths'].items() if original['paths'].get(p)!=d}
        recipe.require(different=={'Controls.java','Live.java','LiveAgent.java','LivePanel.java','Companion.java','LiveScreen.java','LiteralDestination.java','LiteralStudyScope.java','StudyInstallIdentity.java','LiteralNamedReview.java','LiteralProofRecovery.java','LiteralPrefixMemory.java','LiteralPrefixShape.java','LiteralPrefixReobserve.java','LiteralPrefixStudyScope.java','Main.java','MenuStore.java'} and set(original['paths']).issubset(manifest['paths']),'unexpected source changes')
        recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(src/'AndroidManifest.xml').read_bytes() and
            (baseline/'ModelLink.java').read_bytes()==(src/'ModelLink.java').read_bytes(),'manifest or transport changed')
        results={'baseline':dict(apk_sha256=recipe.sha(previous),compiled_class_count=184,source_sha256='bbc93cc18bd72b6edcb3b8be02587d54cbd65dbf5daaa806ce7b20fea8466743')}
        recipe.require(manifest['sha256']=='a1b1abf510e16b50ea4147606b7422ec4182d54928db78e6990f4faf5fbf3889','validated pre-instrumentation source changed')
        anchors=instrument(src)
        diagnostic=recipe.source_inputs(src)
        log_changed={p for p,d in diagnostic['paths'].items() if manifest['paths'].get(p)!=d}
        recipe.require(log_changed=={'LiveAgent.java','LiveScreen.java','LiteralPrefixShape.java','LiteralPrefixDiag.java'},'unexpected diagnostic source changes')
        result=recipe.build_apk(src,temp/'prefix-build',a.sdk.resolve(),a.output.resolve()/'candidate-unsigned.apk')
        results['candidate']=dict(apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],source_sha256=recipe.source_inputs(src)['sha256'])
        print(json.dumps(dict(measurement='late exact named re-observation categorical diagnostic',preinstrumentation_source_sha256=manifest['sha256'],diagnostic_changed_sources=sorted(log_changed),diagnostic_anchors=anchors,pinned_source=recipe.BASELINE,arms=results,
            changed_sources=sorted(different),patch_sha256={p.name:recipe.sha(p) for p in patches},
            active_candidate_scope='owned API35 AVD, exact signed Atlas fixture, bound install identity',
            actual_model_calls=0,physical_device_runs=0)))
if __name__=='__main__':main()
