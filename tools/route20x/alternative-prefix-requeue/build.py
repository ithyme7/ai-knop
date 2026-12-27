#!/usr/bin/env python3
"""Build a fixture-only combination of accepted alternate routes and bounded prefix scene requeue."""
import argparse, importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
REFERENCE='c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d2fc9b1a6189a1a38e'
ALTERNATIVE='5d110daf63b486a7081fcc2c2342e64e7b7d25afa6b0ccd6d944df0a23bd2091'
CANDIDATE='1926f11a79fa69a5728594c88c5c15f3e217cf5fbd0dcafaf8f9c3342c9ebaa5'
CHANGED={'LiveAgent.java','LiteralPrefixReobserve.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='alternative-prefix-requeue-') as name:
        work=Path(name);inputs=work/'inputs';audit=work/'audit'
        run(sys.executable,AUDIT/'materialize_inputs.py',a.checkout.resolve(),inputs)
        run(sys.executable,AUDIT/'audit_sources.py',inputs/'ai-knop',inputs/'inputs',audit)
        if (audit/'audit.json').read_bytes()!=(AUDIT/'audit.json').read_bytes():raise AssertionError('unexpected source audit')
        spec=importlib.util.spec_from_file_location('recipe',inputs/'inputs/study-build/build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        nav=audit/'nav/ai-knop';candidate=work/'candidate/ai-knop'
        assert recipe.source_inputs(nav)['sha256']==REFERENCE
        shutil.copytree(nav,candidate)
        patch=HERE.parent/'alternative-routes/alternative-routes.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        assert recipe.source_inputs(candidate)['sha256']==ALTERNATIVE
        before={p.relative_to(candidate):p.read_bytes() for p in candidate.rglob('*') if p.is_file()}
        patch=HERE.parent/'combined-prefix-requeue/combined-prefix-requeue.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        after={p.relative_to(candidate):p.read_bytes() for p in candidate.rglob('*') if p.is_file()}
        assert not before.keys()-after.keys()
        assert {str(p) for p in before.keys()|after.keys() if before.get(p)!=after.get(p)}==CHANGED
        manifest=recipe.source_inputs(candidate);assert manifest['sha256']==CANDIDATE
        classes=work/'host-test';classes.mkdir()
        original=HERE.parent/'literal-prefix-memory/LiteralPrefixMemoryTest.java'
        run('javac','-encoding','UTF-8','--release','11','-d',classes,candidate/'LiteralPrefixMemory.java',original,HERE.parent/'alternative-routes/LiteralAlternativeStartsTest.java')
        for test in ('LiteralPrefixMemoryTest','LiteralAlternativeStartsTest'):run('java','-cp',classes,'nl.lokaal.aiknop.'+test)
        run('javac','-encoding','UTF-8','--release','8','-cp',classes,'-d',classes,candidate/'LiteralProofRecovery.java',candidate/'LiteralPrefixReobserve.java',HERE.parent/'combined-prefix-requeue/PrefixSceneRequeueTest.java',HERE.parent/'literal-prefix-reobserve/LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck/LiteralPrefixPreflightRecheckTest.java')
        for test in ('PrefixSceneRequeueTest','LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest'):run('java','-cp',classes,'nl.lokaal.aiknop.'+test)
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='Full uninstrumented alternative routes plus prefix scene requeue APK build',source_sha256=manifest['sha256'],
            apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],patch_sha256=recipe.sha(patch),reference_source_sha256=ALTERNATIVE,base_navigation_source_sha256=REFERENCE,
            actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
