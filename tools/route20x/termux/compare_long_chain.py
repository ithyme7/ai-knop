"""Reproduce paired synthetic long-horizon tests on the exact frozen 10.6 tree.

No checkout mutation, real model, device, timing or production deployment.
A successful process means the fixtures completed; not that candidate won.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

REF='d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3'
HASHES={
    'termux/live_verified.py':'c75c42bd2e09afd00649148f8b112da6ff71afe5529934c3c2b9eb2ce82410b7',
    'termux/live_brain.py':'5151184eafd323889b0749bcdfba6ef7ba2cc18fead37d7f2f52ef08e1be4cb1',
}
HERE=Path(__file__).resolve().parent


def run(cmd,root):
    return subprocess.check_output(cmd,cwd=root)


def compare(baseline,candidate):
    if (len(baseline)!=48 or len(candidate)!=48
            or len({b['case'] for b in baseline})!=48):
        raise ValueError('incomplete or duplicated fixture set')
    pairs=list(zip(baseline,candidate))
    for b,c in pairs:
        if (any(b[k]!=c[k] for k in ('case','depth','control','measurement'))
                or b['measurement']!='scripted_fixture_oracle'):
            raise ValueError('unpaired or incorrect measurement type')
    groups={}
    for name,predicate in [('all',lambda x:True),('stable',lambda x:not x['control']),
                           ('change-controls',lambda x:x['control'])]:
        items=[(b,c) for b,c in pairs if predicate(b)]
        before=sum(b['scripted_requests'] for b,c in items)
        after=sum(c['scripted_requests'] for b,c in items)
        groups[name]=dict(cases=len(items),
                          baseline_correct=sum(b['correct'] for b,c in items),
                          candidate_correct=sum(c['correct'] for b,c in items),
                          baseline_scripted_requests=before,candidate_scripted_requests=after,
                          request_reduction_pct=round(100*(before-after)/before,2),
                          regressions=sum(c['scripted_requests']>b['scripted_requests'] for b,c in items))
    return dict(baseline_ref=REF,measurement='scripted_fixture_oracle',
                actual_model_calls=0,device_runs=0,groups=groups,
                pairs=[dict(baseline=b,candidate=c) for b,c in pairs])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path,help='Local git repo containing pinned ref')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='route-long-') as tmp:
        base=Path(tmp)/'baseline'
        base.mkdir()
        archive=run(['git','archive',REF,'termux','ai-knop','tools'],args.checkout)
        # This archive is from a fixed known git tree. Reject any unexpected
        # path traversal before extracting the source for testing.
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(base,filter='data')
        for path,sha in HASHES.items():
            if hashlib.sha256((base/path).read_bytes()).hexdigest()!=sha:
                raise ValueError('wrong frozen source: '+path)
        if 'android:versionName="10.6"' not in (base/'ai-knop/AndroidManifest.xml').read_text():
            raise ValueError('wrong Android version')
        candidate=Path(tmp)/'candidate'
        shutil.copytree(base,candidate,symlinks=True)
        for arguments in (['--check'],[]):
            run(['git','apply',*arguments,str(HERE/'long-chain.patch')],candidate)
        for root in (base,candidate):
            subprocess.run([sys.executable,'tests/check_verified.py'],cwd=root/'ai-knop',check=True)
        subprocess.run([sys.executable,str(HERE/'check_long_chain.py'),str(candidate)],check=True)
        data=[json.loads(run([sys.executable,str(HERE/'check_long_chain.py'),str(root),'--benchmark'],root))
              for root in (base,candidate)]
        report=compare(*data)
        print(json.dumps(report,indent=2))
        return 0 if all(b['correct'] and c['correct'] for b,c in zip(*data)) else 1


if __name__=='__main__':sys.exit(main())
