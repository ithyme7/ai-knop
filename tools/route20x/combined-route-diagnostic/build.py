#!/usr/bin/env python3
"""Build a diagnostic-only instrumented copy of the exact full combined APK."""
import argparse,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from instrument import instrument
HERE=Path(__file__).resolve().parent
COMBINED=HERE.parent/'combined-read-nav'
AUDIT=HERE.parent/'combined-read-nav-audit'
sys.path.insert(0,str(COMBINED))
from verify_sources import verify
REFERENCE='8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0'
DIAGNOSTIC='41b3c4fe1134d8a97fb6d07a0dcbaa87a333eec9cf2c257d13fbcce2d5465bd4'
CHANGED={'LiveAgent.java','LiteralProofRecovery.java','LiteralPrefixMemory.java','RouteStateDiag.java'}
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='combined-route-diag-') as name:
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
        anchors=instrument(candidate)
        after={p.relative_to(candidate):p.read_bytes() for p in candidate.rglob('*') if p.is_file()}
        assert not before.keys()-after.keys()
        assert {str(p) for p in before.keys()|after.keys() if before.get(p)!=after.get(p)}==CHANGED
        manifest=recipe.source_inputs(candidate);assert manifest['sha256']==DIAGNOSTIC
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='full instrumented combined route-state categorical diagnostic; no timing claim',
            preinstrumentation_source_sha256=REFERENCE,diagnostic_source_sha256=manifest['sha256'],apk_sha256=result['apk_sha256'],
            compiled_class_count=result['compiled_class_count'],diagnostic_changed_sources=sorted(CHANGED),diagnostic_anchors=anchors,
            actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
