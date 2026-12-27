#!/usr/bin/env python3
"""Build exact explicit-control read candidate and unmodified pinned baseline."""
import argparse,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from mutate import mutate,REFERENCE
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
COMBINED=HERE.parent/'combined-read-nav'
sys.path.insert(0,str(COMBINED))
from verify_sources import verify
BASELINE_SOURCE='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
BASELINE_APK='5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c'
CANDIDATE='f3371fbafcafb0d0f18bebd43fbcb6615738fd47003a5a734ff719bd688d1d39'
CHANGED={'Companion.java','ExactControlRead.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--baseline-output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();baseline=a.baseline_output.resolve();assert output!=baseline
    output.parent.mkdir(parents=True,exist_ok=True);baseline.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='explicit-control-read-') as name:
        work=Path(name);inputs=work/'inputs';audit=work/'audit'
        run(sys.executable,AUDIT/'materialize_inputs.py',a.checkout.resolve(),inputs)
        run(sys.executable,AUDIT/'audit_sources.py',inputs/'ai-knop',inputs/'inputs',audit)
        if (audit/'audit.json').read_bytes()!=(AUDIT/'audit.json').read_bytes():raise AssertionError('unexpected source audit')
        spec=importlib.util.spec_from_file_location('recipe',inputs/'inputs/study-build/build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        nav=audit/'nav/ai-knop';read=audit/'read/ai-knop';candidate=work/'candidate/ai-knop'
        shutil.copytree(nav,candidate)
        patch=COMBINED/'combined-read-nav.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        manifest=verify(recipe,nav,read,candidate);assert manifest['sha256']==REFERENCE
        before=manifest['paths']
        assert mutate(candidate)==CANDIDATE
        manifest=recipe.source_inputs(candidate);after=manifest['paths']
        assert not before.keys()-after.keys()
        assert {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}==CHANGED
        assert manifest['sha256']==CANDIDATE
        classes=work/'host-test';classes.mkdir()
        run('javac','-encoding','UTF-8','--release','11','-d',classes,candidate/'CombinedLane.java',COMBINED/'CombinedLaneTest.java',
            candidate/'ExactControlRead.java',candidate/'ExactSubmissionGate.java',HERE/'ExactControlReadTest.java')
        for test in ('CombinedLaneTest','ExactControlReadTest'):
            run('java','-cp',classes,'nl.lokaal.aiknop.'+test)
        source=inputs/'ai-knop';assert recipe.source_inputs(source)['sha256']==BASELINE_SOURCE
        base=recipe.build_apk(source,work/'baseline-build',a.sdk.resolve(),baseline);assert base['apk_sha256']==BASELINE_APK
        result=recipe.build_apk(candidate,work/'candidate-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='full explicit-control exact read candidate vs unmodified pinned source build; no speed claim',
            baseline_source_sha256=BASELINE_SOURCE,baseline_apk_sha256=base['apk_sha256'],
            preinstrumentation_source_sha256=REFERENCE,candidate_source_sha256=CANDIDATE,apk_sha256=result['apk_sha256'],
            compiled_class_count=result['compiled_class_count'],changed_sources=sorted(CHANGED),actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
