#!/usr/bin/env python3
"""Build a full isolated read+navigation experimental APK from frozen source.
No sign, install, device/ADB, real model or network request is performed here.
"""
import argparse, importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from verify_sources import verify
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
def run(*args,**kwargs):subprocess.run([str(x) for x in args],check=True,timeout=180,**kwargs)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='combined-read-nav-') as name:
        work=Path(name);inputs=work/'inputs';audit=work/'audit'
        run(sys.executable,AUDIT/'materialize_inputs.py',a.checkout.resolve(),inputs)
        run(sys.executable,AUDIT/'audit_sources.py',inputs/'ai-knop',inputs/'inputs',audit)
        if (audit/'audit.json').read_bytes()!=(AUDIT/'audit.json').read_bytes():raise AssertionError('unexpected conflict inventory')
        spec=importlib.util.spec_from_file_location('recipe',inputs/'inputs/study-build/build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        nav=audit/'nav/ai-knop';read=audit/'read/ai-knop';candidate=work/'candidate/ai-knop'
        shutil.copytree(nav,candidate)
        patch=HERE/'combined-read-nav.patch'
        run('git','apply','--check',patch,cwd=candidate.parent)
        run('git','apply',patch,cwd=candidate.parent)
        manifest=verify(recipe,nav,read,candidate)
        classes=work/'host-test';classes.mkdir()
        run('javac','-encoding','UTF-8','--release','8','-d',classes,candidate/'CombinedLane.java',HERE/'CombinedLaneTest.java')
        run('java','-cp',classes,'nl.lokaal.aiknop.CombinedLaneTest')
        result=recipe.build_apk(candidate,work/'full-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='Full uninstrumented integrated read and navigation APK build',
            source_sha256=manifest['sha256'],apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            patch_sha256=recipe.sha(patch),reference_nav_source_sha256=recipe.source_inputs(nav)['sha256'],
            reference_read_source_sha256=recipe.source_inputs(read)['sha256'],
            actual_model_calls=0,physical_device_runs=0,owned_api35_avd_only=True)))
if __name__=='__main__':main()
