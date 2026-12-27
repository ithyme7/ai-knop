"""Compile-only exact submission extension; pinned 10.6, prior exact-read patch.

Never builds, signs, installs or runs an APK, and never starts a model.
"""
import argparse
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
REF='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'

def run(args,cwd=None):
    return subprocess.check_output(list(map(str,args)),cwd=cwd)

def compile_java(files,output,classpath=None):
    launcher=['javac'] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
    cmd=launcher+['-source','8','-target','8','-d',str(output)]
    if classpath:
        cmd+=['-cp',str(classpath)]
    subprocess.run(cmd+list(map(str,files)),check=True)

def check_wiring(src):
    live=(src/'LiveAgent.java').read_text()
    panel=(src/'LivePanel.java').read_text()
    comp=(src/'Companion.java').read_text()
    controls=(src/'Controls.java').read_text()
    tests=[
        'LiveAgent(Controls service){this(service,false);}' in live,
        'new LiveAgent(this)' in controls,
        comp.index('c.live.exactReadsEnabled()&&ExactSubmissionGate.fresh')<comp.index('// Give open-ended work'),
        'value!=null&&value.equals(s)' in comp,
        'ExactViewportRead.parse(s)!=null' in comp,
        'c.live.active()||ExactViewportRead.parse(text)==null' in panel,
        'preview(text,false,null,false,true,true)' in panel,
        'String exact=exactCurrent?null:' in panel,
        'if(!exactCurrent&&prior==null&&selected.isEmpty()&&!partial' in panel,
        'if(exactCurrent||planning||watch' in panel,
        'boolean suggest=!exactCurrent' in panel,
        'if(!watch&&!exactCurrent&&start)' in panel,
        'if(exactCurrent)return null;' in panel,
        'if(exactCurrent&&(selected.size()!=1||!current.equals(selected.get(0).pkg)||!exactStart()))' in panel,
        'return access.allows(goal,selected,catalog,current,c.allApps(),suggested&&!vision);' in panel,
        'c.armDirect(label,()->{' in panel,
        'if(whole)c.live.startTask(text,approved,share,audio,earlier);' in panel,
        'else if(direct)c.live.startApproved(text,approved,audio,bindExact?false:imageIfNeeded);' in panel,
        'if(bindExact)c.live.bindExactSubmission(text,approved[0].pkg,submittedWindow);' in panel,
        live.index('if(exactSubmittedWindow>=0')<live.index('if(experimentalExactRead&&routeScope()'),
        'exactSubmittedWindow=-1;exactSubmittedPackage="";' in live,
        'delay(PREVIEW,calm?340:60,()->{' in live,
        '},allApps()&&!label.startsWith("Beeld · ")?160:320);' in controls,
        sum(p.read_text().count('requestExact(') for p in src.glob('*.java'))==2,
    ]
    if not all(tests):
        raise ValueError('wiring checks: '+str([i for i,v in enumerate(tests) if not v]))
    return len(tests)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args()
    sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='exact-entry-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        assert 'android:versionName="10.6"' in (src/'AndroidManifest.xml').read_text()
        for patch in (HERE.parent/'exact-read'/'exact-read.patch',HERE/'exact-entry.patch'):
            run(['git','apply','--check',patch],root)
            run(['git','apply',patch],root)
        wiring=check_wiring(src)
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        compiled=len(list(output.rglob('*.class')))
        test=root/'test';test.mkdir()
        compile_java([HERE/'ExactSubmissionGateTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.ExactSubmissionGateTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical gate test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_gate_test',
                              actual_model_calls=0,device_runs=0,source_wiring_assertions=wiring,
                              compiled_android_source_classes=compiled,gate=a),indent=2))

if __name__=='__main__':main()
