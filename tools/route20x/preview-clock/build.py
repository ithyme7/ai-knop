#!/usr/bin/env python3
"""Build a diagnostic-only copy of the exact accepted alternative memory APK."""
import argparse,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from instrument import instrument,REFERENCE
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
ALT=HERE.parent/'alternative-routes'
NAV='c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d1fc9b1a6189a1a38e'
DIAGNOSTIC='c44aa6ba99877260101a28f13a97ba63f65d505a549f3e7c9c80a9e3809df7d4'
CHANGED={'Companion.java','Controls.java','LivePanel.java','LiveAgent.java','PreviewClockDiag.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='preview-clock-') as name:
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
        assert instrument(candidate)==DIAGNOSTIC
        manifest=recipe.source_inputs(candidate);after=manifest['paths']
        assert not before.keys()-after.keys()
        assert {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}==CHANGED
        assert manifest['sha256']==DIAGNOSTIC
        run(sys.executable,HERE/'test_preview_clock.py')
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='diagnostic-only exact alternate preview clock; no speed claim',preinstrumentation_source_sha256=REFERENCE,
            diagnostic_source_sha256=DIAGNOSTIC,apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(CHANGED),actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
