"""Compile the isolated, default-off 10.6 exact-read patch and replay synthetic fixtures."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
REF='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
BEFORE={
    'LiveAgent.java':'b51d238568faf4a34336c45495b58cc1bfa0bb426f59901ce1ef4df5879cfe3b',
    'LiveScreen.java':'4c2a9facb0d96a79f0aece701e25b495a770765a62c04ee103b996f80c8211ac',
    'Live.java':'d669f6630b157369d0b922f0fe589da6085a1ad6a17ef050aef8a3325719c9f4',
    'GoalInput.java':'d41c7d2bfb5209f5455ee6a17fc292f1f8d8f187912206ba30e04737a7145d34',
    'Assistant.java':'d14797b1d8fdd6d2d54b807f0a7fa556d5a74d202e13b2cedc021c13ecb3a226',
}
AFTER={**BEFORE,
    'LiveAgent.java':'35c873916d321037d0c32f3024239660403c7ab970113df4ac416ccd20f5a733',
    'LiveScreen.java':'5bad1b2606efc539e5419ac106d47f98778dabd86da32bb86568b464a29b732b',
    'ExactViewportRead.java':'b4f84435664e07fe79f3dcd300cabfe0185f24b415958f0ca937cdabb46dd185',
}

def run(args,cwd=None):
    return subprocess.check_output(list(map(str,args)),cwd=cwd)

def hashes(src,expected):
    for name,value in expected.items():
        if hashlib.sha256((src/name).read_bytes()).hexdigest()!=value:
            raise ValueError('wrong source '+name)

def extract(text,first,last):
    start=text.index(first)
    return text[start:text.index(last,start)]

def compile_java(files,output,classpath):
    launcher=['javac'] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
    subprocess.run(launcher+['-source','8','-target','8','-cp',str(classpath),'-d',str(output)]
                   +list(map(str,files)),check=True)

def check_wiring(src):
    live=(src/'LiveAgent.java').read_text()
    screen=(src/'LiveScreen.java').read_text()
    controls=(src/'Controls.java').read_text()
    exact=extract(live,'    private void dropExactRead(){','    private static final int[] RECHECK=')
    proof=extract(screen,'    private ExactViewportRead.Request exactRequest;','    private String scene;')
    cleanup=extract(live,'    private void clearWork(){','    private void finish(')
    tests=[
        'LiveAgent(Controls service){this(service,false);}' in live,
        sum(p.read_text().count('new LiveAgent(') for p in src.glob('*.java'))==1
            and 'new LiveAgent(this)' in controls,
        live.index('if(!c.startWindow())')<live.index('if(experimentalExactRead&&routeScope()')<live.index('ExactViewportRead.parse(run.goal)'),
        'routeScope()&&prior==null&&!spoken&&!run.reading&&run.task' in live,
        'DirectAccess.ordinary(apps[0])&&apps[0].pkg.equals(c.targetPackage)' in live,
        'exactWindow==c.targetId&&apps[0].pkg.equals(c.targetPackage)' in exact,
        'run.count()==0&&run.turns()==0&&c.mode==LIVE&&c.stopReady()&&!run.paused()' in exact,
        'if(!valid(owner,tag))return;' in exact,
        'sameWindow(second)&&valid(owner,tag)&&exactAllowed()&&observed==contentEvents' in exact,
        'first.exactUnstable||first.exactEvents!=contentEvents||!exactAllowed()||!sameWindow(first)' in exact,
        'final int readEvents=exact==null?-1:contentEvents;' in live and 's.exactEvents=readEvents;' in live,
        'kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||kind==AccessibilityEvent.TYPE_WINDOWS_CHANGED' in live
            and 'lastChange=now();contentEvents++;' in live,
        cleanup.index('dropExactRead()')<cleanup.index('removeCallbacksAndMessages'),
        'run.pause();summary=why;events(false);clearWork()' in live and 'run.stop();run=null;' in live,
        'return inspect(c,apps,index,run,demo,query,draftHere,granted,misses,pinned,null,cb);' in screen,
        screen.index('return worker.submit(()->{',screen.index('scan.exactFrame=new'))<screen.index('scan.verifyExact()'),
        screen.index('scan.collect(root);')<screen.index('scan.addGeneral(c,apps);')<screen.index('scan.verifyExact()')<screen.index('ui.post(()->cb.done(scan,null))'),
        'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
        'bounds.contains(box)&&node.isVisibleToUser()&&node.isEnabled()' in proof,
        '!secret(node)&&!node.isEditable()&&!node.isClickable()&&!node.isCheckable()&&!node.isScrollable()' in proof,
        'Live.privateText(node.getText())' in proof and 'Live.privateText(n.getText()))throw new Sensitive(TEXT);' in screen,
        'if(exactFrame!=null&&n.isVisibleToUser())exactFrame.invalidate();' in screen,
        'plainPage()&&!loadingCaption()&&!web&&!drafting&&masks.isEmpty()' in proof,
        'if(!n.refresh())' in proof and 'SystemClock.uptimeMillis()+200' in proof,
        'before.exactRequest!=exactRequest' in proof and 'before.exactVerified.same(exactVerified)' in proof,
        not any(token in exact for token in ('performAction(', 'dispatchGesture(', 'submit(', 'LiveImage.', 'ModelLink.', 'write(')),
        not any(token in screen[screen.index('    JSONObject payload('):] for token in ('exactFrame','exactVerified','exactRequest')),
        live.index('if(!sameWindow(screen))',live.index('    private void observe(boolean redrawn)'))<live.index('if(exactLocal(screen))return;'),
    ]
    if not all(tests):
        raise ValueError('source wiring assertions: '+str([i for i,x in enumerate(tests) if not x]))
    return len(tests),exact,proof

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path,help='Android API stub jar, compile only')
    args=parser.parse_args()
    sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='exact-read-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        hashes(src,BEFORE)
        assert 'android:versionName="10.6"' in (src/'AndroidManifest.xml').read_text()
        for flags in (['--check'],[]):
            run(['git','apply',*flags,HERE/'exact-read.patch'],root)
        hashes(src,AFTER)
        wiring,exact,proof=check_wiring(src)
        # Resolve baseline wildcard import collisions with some API stub
        # bundles in this disposable compilation tree only.
        for name in ('Companion.java','LivePanel.java'):
            file=src/name
            file.write_text(file.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        compiled=len(list(output.rglob('*.class')))
        test=root/'test';test.mkdir()
        generated=test/'ExactReadIntegrationTest.java'
        template=(HERE/generated.name).read_text()
        generated.write_text(template.replace('// SCREEN_METHODS',proof).replace('// AGENT_METHODS',exact))
        cp=f'{output}:{sdk}'
        compile_java([generated,HERE/'ExactViewportReadTest.java'],test,cp)
        def fixture(name):
            cmd=['java','-cp',f'{test}:{cp}','nl.lokaal.aiknop.'+name]
            a=json.loads(run(cmd));b=json.loads(run(cmd))
            if a!=b:raise ValueError('replay not deterministic')
            return a
        report=dict(baseline_ref=REF,measurement='synthetic_exact_read_boundary',actual_model_calls=0,
                    device_runs=0,repeat_identical=True,source_wiring_assertions=wiring,
                    compiled_android_source_classes=compiled,parser=fixture('ExactViewportReadTest'),
                    integration=fixture('ExactReadIntegrationTest'))
        print(json.dumps(report,indent=2))

if __name__=='__main__':main()
