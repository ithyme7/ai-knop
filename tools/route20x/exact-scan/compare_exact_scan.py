#!/usr/bin/env python3
"""Compile the isolated native exact-only component; no device/model work."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
BASE='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
def run(*args,cwd=None):
    return subprocess.check_output(list(map(str,args)),cwd=cwd)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='exact-scan-') as name:
        root=Path(name)
        archive=run('git','archive',BASE,'ai-knop',cwd=args.checkout)
        import tarfile,io
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for patch in (HERE.parent/'exact-read/exact-read.patch',HERE.parent/'exact-entry/exact-entry.patch',HERE/'exact-scan.patch'):
            run('git','apply','--check',patch,cwd=root)
            run('git','apply',patch,cwd=root)
        screen=(src/'LiveScreen.java').read_text()
        # Verify the original full privacy traversal precedes the early
        # exact-only continuation; no new caller in the shipped app.
        collect=screen[screen.index('    private void collect('):screen.index('    static Intent searchIntent')]
        boundary=collect.index('exactVisible(n,box);continue;')
        checks=[
          all(0<=collect.index(k)<boundary for k in ('throw new Incomplete(LIMIT)','throw new Incomplete(TIMEOUT)',
            'n.getChild(i)','throw new Incomplete(MISSING)','secret(n)','Live.privateText(n.getContentDescription())',
            'n.isEditable()','Live.privateText(n.getText())','exactText(n,box)')),
          collect.index('getParent()')>boundary,
          'if(scan.exactOnly)scan.exactScene();else scan.addGeneral(c,apps);' in screen,
          'if(!root.refresh())throw new Incomplete(MISSING);' in screen,
          'if(!n.refresh())' in screen,
          'before.exactOnly!=exactOnly' in screen,
          'before.exactVerified.same(exactVerified)' in screen,
          'if(exactOnly)throw new IllegalStateException("Exact-only proof is not a model observation");' in screen,
          sum(p.read_text().count('inspectExactOnly(') for p in src.glob('*.java'))==1,
          'LiveAgent(Controls service){this(service,false);}' in (src/'LiveAgent.java').read_text(),
          'if(!granted||read==null' in screen,
          'if(fingerprint==null)exactFrame.invalidate();' in screen,
          'if(exactStamp!=null)exactStamp.invalidate();' in screen
        ]
        if not all(checks):raise AssertionError('wiring assertions failed '+str([i for i,c in enumerate(checks) if not c]))
        for file in ('Companion.java','LivePanel.java'):
            p=src/file;p.write_text(p.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        out=root/'classes';out.mkdir()
        run('javac','-encoding','UTF-8','-source','8','-target','8','-cp',args.android_jar.resolve(),
            '-d',out,*sorted(src.glob('*.java')))
        compiled=len(list(out.rglob('*.class')))
        pure=root/'pure';pure.mkdir()
        run('javac','-encoding','UTF-8','-source','8','-target','8','-d',pure,src/'ExactTreeStamp.java',HERE/'ExactTreeStampTest.java')
        a=json.loads(run('java','-cp',pure,'nl.lokaal.aiknop.ExactTreeStampTest'))
        b=json.loads(run('java','-cp',pure,'nl.lokaal.aiknop.ExactTreeStampTest'))
        if a!=b:raise AssertionError('nondeterministic stamp test')
        peer=HERE.parent/'ci/link-peer'
        run('javac','-encoding','UTF-8','-cp',out,'-d',out,peer/'LinkPeerInterop.java')
        import sys
        peer_report=json.loads(run(sys.executable,'-B',peer/'check_codec.py',out))
        print(json.dumps(dict(measurement='compile and JVM controls, no native component performance',
            pinned_baseline=BASE,source_wiring_assertions=len(checks),compiled_classes=compiled,
            source_sha256=hashlib.sha256((src/'LiveScreen.java').read_bytes()).hexdigest(),stamp=a,wire_fixture=peer_report,
            actual_model_calls=0,physical_runs=0),indent=2))
if __name__=='__main__':main()
