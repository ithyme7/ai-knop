#!/usr/bin/env python3
"""Build an isolated exact-scene bounded requeue variant of the full combined APK."""
import argparse,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
COMBINED=HERE.parent/'combined-read-nav'
AUDIT=HERE.parent/'combined-read-nav-audit'
sys.path.insert(0,str(COMBINED))
from verify_sources import verify
REFERENCE='8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0'
CANDIDATE='e64c85de74b03f57284126638e5974db5a8bb986981ed52638b108ff5a7823ab'
CHANGED={'LiveAgent.java','LiteralPrefixReobserve.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='combined-prefix-requeue-') as name:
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
        before={p.relative_to(candidate):p.read_bytes() for p in candidate.rglob('*') if p.is_file()}
        patch=HERE/'combined-prefix-requeue.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        after={p.relative_to(candidate):p.read_bytes() for p in candidate.rglob('*') if p.is_file()}
        assert not before.keys()-after.keys()
        assert {str(p) for p in before.keys()|after.keys() if before.get(p)!=after.get(p)}==CHANGED
        manifest=recipe.source_inputs(candidate);assert manifest['sha256']==CANDIDATE
        classes=work/'host-test';classes.mkdir()
        run('javac','-encoding','UTF-8','--release','8','-d',classes,*[candidate/n for n in ('LiteralPrefixMemory.java','LiteralProofRecovery.java','LiteralPrefixReobserve.java')],HERE/'PrefixSceneRequeueTest.java',HERE.parent/'literal-prefix-reobserve/LiteralPrefixReobserveTest.java',HERE.parent/'literal-prefix-preflight-recheck/LiteralPrefixPreflightRecheckTest.java')
        # The unchanged historic memory test uses Java 11 String.repeat.
        # Candidate and new controls still compile with the Android Java 8 API.
        run('javac','-encoding','UTF-8','--release','11','-cp',classes,'-d',classes,HERE.parent/'literal-prefix-memory/LiteralPrefixMemoryTest.java')
        run('java','-cp',classes,'nl.lokaal.aiknop.PrefixSceneRequeueTest')
        for test in ('LiteralPrefixReobserveTest','LiteralPrefixPreflightRecheckTest','LiteralPrefixMemoryTest'):run('java','-cp',classes,'nl.lokaal.aiknop.'+test)
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='full uninstrumented combined prefix scene requeue candidate',
            reference_source_sha256=REFERENCE,candidate_source_sha256=manifest['sha256'],apk_sha256=result['apk_sha256'],
            compiled_class_count=result['compiled_class_count'],changed_sources=sorted(CHANGED),patch_sha256=recipe.sha(patch),
            actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
