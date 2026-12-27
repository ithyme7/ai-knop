#!/usr/bin/env python3
"""Build a separate unsigned fixture-only physical pilot; never install or sign."""
import argparse,importlib.util,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from mutate import mutate,config,REFERENCE,CHANGED
HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent/'combined-read-nav-audit'
COMBINED=HERE.parent/'combined-read-nav'
REQUEUE=HERE.parent/'combined-prefix-requeue'
sys.path.insert(0,str(COMBINED))
from verify_sources import verify
COMBINED_SOURCE='8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0'
PINNED_SOURCE='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
PINNED_APK='5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c'
DISABLED_SOURCE='470a256b5604e9f5227c0ebce311d03dbed939691552c7138e17a62e957c2ebb'
def run(*a,**kw):subprocess.run([str(x) for x in a],check=True,timeout=240,**kw)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path);p.add_argument('--sdk',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--baseline-output',required=True,type=Path)
    p.add_argument('--enroll-offline-pilot',action='store_true',help='Only independent maintainer with dedicated synthetic-only device; no installation')
    p.add_argument('--api',type=int,default=0);p.add_argument('--build-sha256',default='');p.add_argument('--study-cert-sha256',default='')
    a=p.parse_args()
    enrollment=(a.api,a.build_sha256,a.study_cert_sha256)
    config(*enrollment)
    if a.enroll_offline_pilot:
        if enrollment==(0,'','') or os.environ.get('GITHUB_ACTIONS','').lower()=='true':p.error('active enrollment requires external offline build and all three pins')
    elif enrollment!=(0,'',''):p.error('nonzero pins require explicit offline enrollment')
    checkout=a.checkout.resolve();output=a.output.resolve();baseline=a.baseline_output.resolve()
    for path in (output,baseline):
        if path.exists() or path.is_relative_to(checkout):p.error('output must be new and outside the checkout')
    if baseline==output:p.error('output APKs must differ')
    output.parent.mkdir(parents=True,exist_ok=True);baseline.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='physical-fixture-pilot-') as name:
        work=Path(name);inputs=work/'inputs';audit=work/'audit'
        run(sys.executable,AUDIT/'materialize_inputs.py',checkout,inputs)
        run(sys.executable,AUDIT/'audit_sources.py',inputs/'ai-knop',inputs/'inputs',audit)
        if (audit/'audit.json').read_bytes()!=(AUDIT/'audit.json').read_bytes():raise AssertionError('unexpected source audit')
        spec=importlib.util.spec_from_file_location('recipe',inputs/'inputs/study-build/build.py');recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
        nav=audit/'nav/ai-knop';read=audit/'read/ai-knop';candidate=work/'candidate/ai-knop'
        shutil.copytree(nav,candidate)
        patch=COMBINED/'combined-read-nav.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        assert verify(recipe,nav,read,candidate)['sha256']==COMBINED_SOURCE
        patch=REQUEUE/'combined-prefix-requeue.patch'
        run('git','apply','--check',patch,cwd=candidate.parent);run('git','apply',patch,cwd=candidate.parent)
        manifest=recipe.source_inputs(candidate);assert manifest['sha256']==REFERENCE
        before=manifest['paths']
        mutate(candidate,*enrollment)
        manifest=recipe.source_inputs(candidate);after=manifest['paths']
        assert not before.keys()-after.keys()
        assert {k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}==CHANGED
        if not a.enroll_offline_pilot:assert manifest['sha256']==DISABLED_SOURCE
        classes=work/'host-test';classes.mkdir()
        run('javac','-encoding','UTF-8','--release','8','-d',classes,candidate/'PhysicalFixtureAdmission.java')
        run('javac','-encoding','UTF-8','--release','11','-cp',classes,'-d',classes,HERE/'PhysicalFixtureAdmissionTest.java')
        run('java','-cp',classes,'nl.lokaal.aiknop.PhysicalFixtureAdmissionTest')
        run(sys.executable,HERE/'test_config.py')
        source=inputs/'ai-knop';assert recipe.source_inputs(source)['sha256']==PINNED_SOURCE
        base=recipe.build_apk(source,work/'baseline-build',a.sdk.resolve(),baseline);assert base['apk_sha256']==PINNED_APK
        result=recipe.build_apk(candidate,work/'candidate-build',a.sdk.resolve(),output)
        print(json.dumps(dict(measurement='unsigned isolated physical fixture pilot build only; no device or speed claim',
            baseline_source_sha256=PINNED_SOURCE,baseline_apk_sha256=base['apk_sha256'],
            preinstrumentation_source_sha256=REFERENCE,candidate_source_sha256=manifest['sha256'],
            apk_sha256=result['apk_sha256'],compiled_class_count=result['compiled_class_count'],
            changed_sources=sorted(CHANGED),enrolled_offline_pilot=a.enroll_offline_pilot,
            experimental_lanes_default_disabled=not a.enroll_offline_pilot,
            actual_model_calls=0,physical_device_runs=0,physical_speedup_ratio=None)))
if __name__=='__main__':main()
