#!/usr/bin/env python3
"""Build full unsigned 10.6 and fixture-only experimental APKs from frozen Git objects.
No signing, installation, device/ADB, real model, network request, or attestation.
Python 3.12+, JDK, and already-installed Android API 35/build-tools 35.0.0.
"""
import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

BASELINE = 'd1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
PREFIX = 'tools/route20x/'
PARTS = ('exact-read','exact-entry','exact-retry','exact-pair','combined',
         'route-commit','exact-language','exact-question','combined-language')
FULL_SHA = re.compile(r'[a-f0-9]{40}')
ACTIVATION = 'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true);'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def run(args, cwd=None, *, capture=False):
    return subprocess.run([str(x) for x in args], cwd=cwd, check=True,
                          stdout=subprocess.PIPE if capture else None,
                          timeout=180).stdout

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':')).encode('ascii')

def blob(repo, commit, path):
    return run(('git','show',commit+':'+path), repo, capture=True)

def archive(repo, commit, path, destination):
    destination.mkdir(parents=True)
    data = run(('git','archive','--format=tar',commit,path),repo,capture=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tar:
        tar.extractall(destination,filter='data')

def replace_one(src, old, new):
    require(src.count(old)==1, 'unexpected source anchor: '+old)
    return src.replace(old,new,1)

def activate(src):
    # The entire recipe is isolated. The original constructor remains
    # disabled; only this unsigned study artifact explicitly supplies proof.
    controls=src/'Controls.java'
    controls.write_text(replace_one(controls.read_text(),
        'final LiveAgent live=new LiveAgent(this);', ACTIVATION),encoding='utf-8')
    path=src/'LiveAgent.java'
    text=path.read_text()
    pairs=(
        ('boolean exactReadsEnabled(){return experimentalExactRead;}',
         'boolean exactReadsEnabled(){return experimentalExactRead&&experimentScope instanceof StudyScope&&((StudyScope)experimentScope).exactTarget();}'),
        ('if(!experimentalExactRead||active()||calm||!c.direct()||!c.stopReady()||',
         'if(!exactReadsEnabled()||active()||calm||!c.direct()||!c.stopReady()||'),
        ('if(!experimentalExactRead||!c.stopReady()||!c.direct()||!run.goal.equals(goal)||',
         'if(!exactReadsEnabled()||!c.stopReady()||!c.direct()||!run.goal.equals(goal)||'),
        ('if(localExactOnly&&(!experimentalExactRead||watch||vision||read||demo||local!=null||context!=null||',
         'if(localExactOnly&&(!exactReadsEnabled()||watch||vision||read||demo||local!=null||context!=null||'),
        ('if(experimentalExactRead&&routeScope()&&prior==null&&!spoken&&!run.reading&&run.task&&',
         'if(exactReadsEnabled()&&routeScope()&&prior==null&&!spoken&&!run.reading&&run.task&&'),
        ('return exactRead!=null&&!exactRetryPending&&active()&&routeScope()&&prior==null&&!spoken&&!hasShared&&!run.reading&&',
         'return exactRead!=null&&!exactRetryPending&&active()&&exactReadsEnabled()&&routeScope()&&prior==null&&!spoken&&!hasShared&&!run.reading&&'),
    )
    for before,after in pairs:
        text=replace_one(text,before,after)
    require('LiveAgent(Controls service){this(service,false,false,null,false);}' in text,
            'default constructor unexpectedly enabled')
    require('!run.localExactOnly&&experimentEnabled()' in text and
            'proofGeneration==exactGeneration&&observed==contentEvents' in text,
            'missing combined local-only guard')
    path.write_text(text,encoding='utf-8')

def source_inputs(src):
    paths=sorted(list(src.glob('*.java'))+[src/'AndroidManifest.xml']+
                 [p for p in (src/'res').rglob('*') if p.is_file()])
    require(paths and all(p.is_file() and not p.is_symlink() for p in paths),
            'missing or nonregular compilation input')
    manifest={str(p.relative_to(src)):sha(p) for p in paths}
    return {'sha256':hashlib.sha256(canonical(manifest)).hexdigest(),
            'file_count':len(manifest),'paths':manifest}

def prepare(repo,commit,temp):
    roots={arm:temp/arm for arm in ('baseline','candidate')}
    for root in roots.values():
        archive(repo,BASELINE,'ai-knop',root)
    baseline=roots['baseline']/'ai-knop'
    candidate=roots['candidate']/'ai-knop'
    patch_dir=temp/'patches';patch_dir.mkdir()
    recipe={}
    for part in PARTS:
        path=PREFIX+part+'/'+part+'.patch'
        local=patch_dir/(part+'.patch')
        local.write_bytes(blob(repo,commit,path))
        recipe[path]=sha(local)
        run(('git','apply','--check',local),roots['candidate'])
        run(('git','apply',local),roots['candidate'])
    mapping={
        'java/RouteKernel.java':'RouteKernel.java',
        'android/RouteKernelBridge.java':'RouteKernelBridge.java',
        'android/StructuralRows.java':'StructuralRows.java',
        'study-build/StudyScope.java':'StudyScope.java',
        'study-build/StudyInstallIdentity.java':'StudyInstallIdentity.java',
    }
    for origin,target in mapping.items():
        path=PREFIX+origin
        raw=blob(repo,commit,path)
        recipe[path]=hashlib.sha256(raw).hexdigest()
        if target=='RouteKernel.java':
            raw=raw.replace(b'package route20x;',b'package nl.lokaal.aiknop;',1)
        (candidate/target).write_bytes(raw)
    activate(candidate)
    # No stripped service, probe, fake peer, test-only package or altered
    # Android permissions are allowed in either full APK recipe.
    require((baseline/'AndroidManifest.xml').read_bytes()==(candidate/'AndroidManifest.xml').read_bytes(),
            'Android manifest differs')
    require((baseline/'ModelLink.java').read_bytes()==(candidate/'ModelLink.java').read_bytes(),
            'model transport changed')
    require((candidate/'Controls.java').read_text()==
            replace_one((baseline/'Controls.java').read_text(),'final LiveAgent live=new LiveAgent(this);',ACTIVATION),
            'unexpected Controls modification')
    for src in (baseline,candidate):
        require(not any((src/x).exists() for x in ('TaskWireAudit.java','RouteTaskProbe.java','RouteNavProbe.java',
                         'FixtureScope.java','HandshakeOnly.java','PeerActivity.java')), 'test probe in full app')
        require('android:versionName="10.6"' in (src/'AndroidManifest.xml').read_text(),
                'wrong pinned Android version')
    return baseline,candidate,recipe

def build_apk(src, work, sdk, out):
    bt=sdk/'build-tools'/'35.0.0'
    jar=sdk/'platforms'/'android-35'/'android.jar'
    classes=work/'classes';dex=work/'dex';classes.mkdir(parents=True);dex.mkdir()
    run(('javac','-encoding','UTF-8','--release','8','-cp',jar,'-d',classes,*sorted(src.glob('*.java'))))
    java_classes=sorted(classes.rglob('*.class'))
    require(java_classes,'no Java classes')
    run((bt/'d8','--min-api','31','--lib',jar,'--output',dex,*java_classes))
    require((dex/'classes.dex').is_file() and not (dex/'classes2.dex').exists(),'unexpected DEX shape')
    temp=work/'temp.apk'
    run((bt/'aapt','package','-f','-M',src/'AndroidManifest.xml','-S',src/'res','-I',jar,'-F',temp))
    run((bt/'aapt','add',temp,'classes.dex'),dex)
    run((bt/'zipalign','-f','4',temp,out))
    run((bt/'zipalign','-c','4',out))
    with zipfile.ZipFile(out) as z:
        names=z.namelist()
        require('classes.dex' in names and 'AndroidManifest.xml' in names and len(names)==len(set(names)),
                'wrong APK members')
        require(not any(n.upper().startswith('META-INF/') and n.upper().endswith(('.RSA','.DSA','.SF','.EC'))
                        for n in names),'unexpected signed archive')
    badging=run((bt/'aapt','dump','badging',out),capture=True).decode('utf-8')
    require("package: name='nl.lokaal.aiknop' versionCode='66' versionName='10.6'" in badging,
            'packaged app ID/version changed')
    permissions=run((bt/'aapt','dump','permissions',out),capture=True).decode('utf-8').splitlines()
    return {'apk_sha256':sha(out),'apk_bytes':out.stat().st_size,
            'compiled_class_count':len(java_classes),'source_inputs':source_inputs(src),
            'permissions':sorted(permissions)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--candidate-commit',required=True)
    parser.add_argument('--sdk',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    repo=args.checkout.resolve();sdk=args.sdk.resolve();out=args.output.absolute()
    commit=args.candidate_commit
    require(FULL_SHA.fullmatch(commit) and commit!=BASELINE,'require frozen candidate recipe SHA')
    for ref in (BASELINE,commit):
        require(run(('git','rev-parse','--verify',ref+'^{commit}'),repo,capture=True).decode().strip()==ref,
                'missing exact Git commit')
    require(Path(__file__).read_bytes()==blob(repo,commit,PREFIX+'study-build/build.py'),
            'running recipe differs from the frozen candidate commit')
    require(not out.exists() and not out.is_symlink() and out.parent.is_dir(),'output must be a new directory')
    bt=sdk/'build-tools'/'35.0.0';jar=sdk/'platforms'/'android-35'/'android.jar'
    require(jar.is_file() and all((bt/p).is_file() for p in ('aapt','aapt2','d8','zipalign')),
            'missing fixed Android SDK/build tools')
    with tempfile.TemporaryDirectory(prefix='route20x-unsigned-study-') as name:
        temp=Path(name)
        stage=temp/'output';stage.mkdir(mode=0o700)
        baseline,candidate,recipe=prepare(repo,commit,temp)
        recipe[PREFIX+'study-build/build.py']=sha(Path(__file__))
        test=temp/'StudyIdentityTest.java'
        test.write_bytes(blob(repo,commit,PREFIX+'study-build/StudyIdentityTest.java'))
        pure=temp/'pure';pure.mkdir()
        run(('javac','--release','8','-encoding','UTF-8','-d',pure,
             candidate/'StudyInstallIdentity.java',test))
        pure_report=json.loads(run(('java','-cp',pure,'nl.lokaal.aiknop.StudyIdentityTest'),capture=True))
        arms={}
        for arm,src in (('baseline',baseline),('candidate',candidate)):
            arms[arm]=build_apk(src,temp/('build-'+arm),sdk,stage/(arm+'-unsigned.apk'))
        require(arms['baseline']['permissions']==arms['candidate']['permissions'],'permissions differ')
        require(arms['baseline']['apk_sha256']!=arms['candidate']['apk_sha256'],'same APK in both arms')
        # Same frozen, unmodified Termux source for both arms. This is not
        # evidence of the actually installed code/config on a real device.
        termux=stage/'termux-10.6-source.tar'
        termux.write_bytes(run(('git','archive','--format=tar',BASELINE,'termux'),repo,capture=True))
        fixture_root=temp/'fixture'
        archive(repo,commit,PREFIX+'corpus/android',fixture_root)
        fixture_src=fixture_root/PREFIX/'corpus'/'android'
        fixture_out=temp/'fixtures-out'
        run(('sh',fixture_src/'build-fixtures.sh',sdk,'35.0.0',fixture_out))
        fixtures={}
        for side in ('a','b'):
            filename='routeproef-'+side+'-unsigned.apk'
            shutil.copyfile(fixture_out/filename,stage/filename)
            # The runtime scope requires a positive immutable install version.
            # Reject an invalid fixture here, before any study deployment.
            pkg={'a':'nl.routeproef.atlas','b':'nl.routeproef.kompas'}[side]
            fixture_badging=run((bt/'aapt','dump','badging',stage/filename),capture=True).decode('utf-8')
            require(f"package: name='{pkg}' versionCode='1' versionName='1.0'" in fixture_badging,
                    'synthetic fixture ID or positive install version differs')
            fixture_permissions=run((bt/'aapt','dump','permissions',stage/filename),capture=True).decode('utf-8').splitlines()
            require(not any(line.strip().startswith('uses-permission:') for line in fixture_permissions),
                    'synthetic fixture requests unexpected permissions')
            fixtures[side]={'file':filename,'sha256':sha(stage/filename),
                            'package':pkg,'version_code':1,'version_name':'1.0'}
        manifest=dict(schema=1,measurement='full unsigned paired study build only',
            pinned_baseline=BASELINE,candidate_recipe_commit=commit,active_candidate_scope='two same-signed synthetic fixtures only',
            sdk_api=35,build_tools='35.0.0',sdk_jar_sha256=sha(jar),
            tool_digests={n:sha(bt/n) for n in ('aapt','aapt2','d8','zipalign')},
            java_version=subprocess.check_output(['javac','-version'],stderr=subprocess.STDOUT,text=True,timeout=10).strip(),
            recipe_inputs=recipe,arms=arms,termux_source_sha256=sha(termux),fixtures=fixtures,
            host_identity_controls=pure_report,actual_model_calls=0,physical_device_runs=0,signed=False,
            eligibility='NOT an attested plan, signed artifact, independent runtime observation or speed measurement')
        (stage/'unsigned-build-provenance.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        # Copy into a freshly created directory only after all checks pass.
        out.mkdir(mode=0o700)
        for obj in stage.iterdir():
            shutil.copyfile(obj,out/obj.name)
        print(json.dumps({k:v for k,v in manifest.items() if k!='arms'}|{
            'arms':{a:{k:v for k,v in d.items() if k!='source_inputs'}|{
                'source_tree_sha256':d['source_inputs']['sha256'],
                'source_file_count':d['source_inputs']['file_count']} for a,d in arms.items()}},
            indent=2,sort_keys=True))
if __name__=='__main__':main()
