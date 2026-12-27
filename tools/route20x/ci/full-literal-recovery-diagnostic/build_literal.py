#!/usr/bin/env python3
"""Build full standalone bounded replacement diagnostic APK; no speed comparison.
No install/signing; the temporary opt-in is scoped to the signed Atlas fixture.
"""
import argparse,importlib.util,json,tempfile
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
        for arm in ('baseline','candidate'):recipe.archive(repo,recipe.BASELINE,'ai-knop',temp/arm)
        baseline=temp/'baseline'/'ai-knop';src=temp/'candidate'/'ai-knop'
        original=recipe.source_inputs(baseline)
        recipe.require(original['sha256']==BASE_SOURCE and recipe.source_inputs(src)['sha256']==BASE_SOURCE,'unexpected pinned source')
        patches=[HERE.parent.parent/'literal-destination'/'literal-destination.patch',HERE.parent.parent/'literal-entry'/'literal-entry.patch',HERE.parent.parent/'literal-proof-recovery'/'literal-proof-recovery.patch']
        for patch in patches:
            recipe.run(('git','apply','--check',patch),src.parent);recipe.run(('git','apply',patch),src.parent)
        (src/'LiteralStudyScope.java').write_bytes((HERE.parent/'full-literal-entry'/'LiteralStudyScope.java').read_bytes())
        (src/'StudyInstallIdentity.java').write_bytes(recipe.blob(repo,RECIPE,'tools/route20x/study-build/StudyInstallIdentity.java'))
        def edit(name,changes):
            f=src/name;s=f.read_text()
            for before,after in changes:s=recipe.replace_one(s,before,after)
            f.write_text(s)
        edit('Controls.java',[('final LiveAgent live=new LiveAgent(this);','final LiveAgent live=new LiveAgent(this,true,true);')])
        edit('LiveAgent.java',[
            ('private final boolean experimentalLiteralDestination,experimentalLiteralRecovery;','private final boolean experimentalLiteralDestination,experimentalLiteralRecovery;\n    private final LiteralStudyScope literalStudyScope;'),
            ('c=service;this.experimentalLiteralDestination=experimentalLiteralDestination;','c=service;this.experimentalLiteralDestination=experimentalLiteralDestination;literalStudyScope=new LiteralStudyScope(service);'),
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
        recipe.require(manifest['sha256']=='59c183295b951c17807414877b9cd6cc1084a1abec8348695a0a045a23cc8d66','noninstrumented standalone source differs')
        different={p for p,d in manifest['paths'].items() if original['paths'].get(p)!=d}
        recipe.require(different=={'Controls.java','LiveAgent.java','LivePanel.java','Companion.java','LiveScreen.java','LiteralDestination.java','LiteralStudyScope.java','StudyInstallIdentity.java','LiteralProofRecovery.java'} and set(original['paths']).issubset(manifest['paths']),'unexpected source changes')
        recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(src/'AndroidManifest.xml').read_bytes() and
            (baseline/'ModelLink.java').read_bytes()==(src/'ModelLink.java').read_bytes(),'manifest or transport changed')
        anchors=instrument(src)
        diagnostic=recipe.source_inputs(src)
        log_changed={p for p,d in diagnostic['paths'].items() if manifest['paths'].get(p)!=d}
        recipe.require(log_changed=={'LiveAgent.java','LiteralReplacementDiag.java'} and set(manifest['paths']).issubset(diagnostic['paths']),'unexpected diagnostic source changes')
        results={}
        for arm,source in (('baseline',baseline),('candidate',src)):
            result=recipe.build_apk(source,temp/(arm+'-build'),a.sdk.resolve(),a.output.resolve()/(arm+'-unsigned.apk'))
            results[arm]=dict(apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],source_sha256=recipe.source_inputs(source)['sha256'])
        recipe.require(results['baseline']['apk_sha256']=='5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c','pinned baseline APK differs')
        print(json.dumps(dict(measurement='full standalone terminal replacement categorical diagnostic',pinned_baseline=recipe.BASELINE,arms=results,
            preinstrumentation_source_sha256=manifest['sha256'],diagnostic_changed_sources=sorted(log_changed),diagnostic_anchors=anchors,
            changed_sources=sorted(different),patch_sha256={p.name:recipe.sha(p) for p in patches},
            active_candidate_scope='owned API35 AVD, exact signed Atlas fixture, bound install identity',
            actual_model_calls=0,physical_device_runs=0)))
if __name__=='__main__':main()
