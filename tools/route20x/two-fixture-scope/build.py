#!/usr/bin/env python3
"""Build an isolated exact two-signed-fixture admission variant."""
import argparse,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from mutate import mutate,REFERENCE
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
ALT=HERE.parent/'alternative-routes'
NAV='c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d2fc9b1a6189a1a38e'
CANDIDATE='df9153a32cdf80617c1554b2b11978f75b18a8aabd6dd46f5287f8c6511f35b5'
CHANGED={'Companion.java','LivePanel.java','LiveAgent.java','LiteralStudyScope.java','LiteralPrefixStudyScope.java','LiteralFixtureNames.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='two-fixture-scope-') as name:
        work=Path(name);inputs=work/'inputs';audit=work/'audit'
        run(sys.executable,AUDIT/'materialize_inputs.py',a.checkout.resolve(),inputs)
        run(sys.executable,AUDIT/'audit_sources.py',inputs/'ai-knop',inputs/'inputs',audit)
        if (audit/'audit.json').read_bytes()!=(AUDIT/'audit.json').read_bytes():raise AssertionError('unexpected source audit')
        spec=importlib.util.spec_from_file_location('recipe',inputs/'inputs/study-build/build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        nav=audit/'nav/ai-knop';candidate=work/'candidate/ai-knop'
        assert recipe.source_inputs(nav)['sha256']==NAV
        shutil.copytree(nav,candidate)
        patch=ALT/'alternative-routes.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        assert recipe.source_inputs(candidate)['sha256']==REFERENCE
        before=recipe.source_inputs(candidate)['paths']
        assert mutate(candidate)==CANDIDATE
        manifest=recipe.source_inputs(candidate);after=manifest['paths']
        assert not before.keys()-after.keys()
        assert {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}==CHANGED
        assert manifest['sha256']==CANDIDATE
        classes=work/'host-test';classes.mkdir()
        original=HERE.parent/'literal-prefix-memory/LiteralPrefixMemoryTest.java'
        run('javac','-encoding','UTF-8','--release','11','-d',classes,candidate/'LiteralFixtureNames.java',
            candidate/'StudyInstallIdentity.java',candidate/'LiteralPrefixMemory.java',original,
            ALT/'LiteralAlternativeStartsTest.java',HERE/'LiteralTwoFixtureTest.java')
        for test in ('LiteralPrefixMemoryTest','LiteralAlternativeStartsTest','LiteralTwoFixtureTest'):
            run('java','-cp',classes,'nl.lokaal.aiknop.'+test)
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='full compile exact two-fixture scope candidate; no speed claim',preinstrumentation_source_sha256=REFERENCE,
            candidate_source_sha256=CANDIDATE,apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(CHANGED),actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
