"""Three-arm replay: 10.6, six-step, adaptive six-to-two; all scripted.
Produces matched records, including failed cases. No timing claims.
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

from compare_long_chain import HERE, REF, HASHES, compare, run

LONG_HASHES={
    'termux/live_verified.py':'5addac156b8baecd0f4227bee2260ec81e50386b101dd281fa4b396f0108050b',
    'termux/live_brain.py':'2c2f255bbe6c39921fedab2bba9016a2246c530dbcfe3714f25a2a6a894c55bc',
}


def verify(root,hashes):
    for path,sha in hashes.items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest()!=sha:
            raise ValueError(f'Source provenance mismatch: {path}')


def patch(root,name):
    for flag in (['--check'],[]):
        run(['git','apply',*flag,str(HERE/name)],root)


def fixtures(roots):
    results={}
    files=sorted((roots['baseline']/'tools/verified_fixtures').glob('*.json'))
    ids=[json.loads(path.read_text())['id'] for path in files]
    if len(ids)!=10 or len(set(ids))!=10:raise ValueError('incomplete original fixtures')
    for arm,root in roots.items():
        results[arm]=[]
        for case in ids:
            row=json.loads(run([sys.executable,'tools/benchmark_verified.py','--case',case],root))
            if row['measurement']!='scripted_oracle' or row['case']!=case:
                raise ValueError('unexpected original fixture provenance')
            # Exclude wall timing: timings of scripted responses are not
            # model/device timings and not the decision count comparison.
            results[arm].append(dict(case=case,correct=row['success'],scripted_requests=row['attempts'],
                                    local_choices=row['local_actions'],control=row['control']))
    return results


def validate_pairs(data,count,keys):
    baseline=data['baseline']
    if (len(baseline)!=count or len({b['case'] for b in baseline})!=count
            or any(len(rows)!=count for rows in data.values())):
        raise ValueError('incomplete/duplicate case set')
    for arm,rows in data.items():
        if any(any(b[k]!=c[k] for k in keys) for b,c in zip(baseline,rows)):
            raise ValueError('unpaired case: '+arm)


def summary(data,count,keys):
    validate_pairs(data,count,keys)
    groups={}
    for arm,rows in data.items():
        base=data['baseline']
        b=sum(x['scripted_requests'] for x in base)
        c=sum(x['scripted_requests'] for x in rows)
        comparable=all(x['correct'] and y['correct'] for x,y in zip(base,rows))
        groups[arm]=dict(cases=count,correct=sum(x['correct'] for x in rows),
                         attempted_requests=c,
                         request_reduction_pct=round(100*(b-c)/b,2) if comparable else None,
                         paired_correct_request_regressions=sum(
                             x['correct'] and y['correct'] and y['scripted_requests']>x['scripted_requests']
                             for x,y in zip(base,rows)),
                         incomparable_failed_cases=sum(not (x['correct'] and y['correct']) for x,y in zip(base,rows)))
    return groups


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path,help='Local git repo containing pinned ref')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='route-adaptive-') as tmp:
        base=Path(tmp)/'baseline';base.mkdir()
        archive=run(['git','archive',REF,'termux','ai-knop','tools'],args.checkout)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(base,filter='data')
        verify(base,HASHES)
        if 'android:versionName="10.6"' not in (base/'ai-knop/AndroidManifest.xml').read_text():
            raise ValueError('wrong Android version')
        long=Path(tmp)/'long'
        shutil.copytree(base,long,symlinks=True)
        patch(long,'long-chain.patch')
        verify(long,LONG_HASHES)
        adaptive=Path(tmp)/'adaptive'
        shutil.copytree(long,adaptive,symlinks=True)
        patch(adaptive,'adaptive-chain.patch')
        roots=dict(baseline=base,long=long,adaptive=adaptive)
        for root in roots.values():
            subprocess.run([sys.executable,'tests/check_verified.py'],cwd=root/'ai-knop',check=True)
        subprocess.run([sys.executable,str(HERE/'check_long_chain.py'),str(long)],check=True)
        subprocess.run([sys.executable,str(HERE/'check_adaptive_chain.py'),str(adaptive)],check=True)
        previous={arm:json.loads(run([sys.executable,str(HERE/'check_long_chain.py'),str(root),'--benchmark'],root))
                  for arm,root in roots.items()}
        validate_pairs(previous,48,('case','depth','control','measurement'))
        previous_summary={arm:compare(previous['baseline'],rows)['groups'] for arm,rows in previous.items()}
        stress={arm:json.loads(run([sys.executable,str(HERE/'check_adaptive_chain.py'),str(root),'--stress'],root))
                for arm,root in roots.items()}
        stress_summary=summary(stress,434,('case','depth','fault','fault_tick','measurement'))
        original=fixtures(roots)
        original_summary=summary(original,10,('case','control'))
        data=dict(baseline_ref=REF,measurement='scripted_fixture_oracle',
                  actual_model_calls=0,device_runs=0,
                  previous_summary=previous_summary,stress_summary=stress_summary,
                  original_summary=original_summary,previous=previous,stress=stress,original=original)
        print(json.dumps(data,indent=2))
        # Deliberately retain failed long cases as a negative control. The
        # baseline and adaptive arm must complete every fixture for this
        # runner to pass; a passing process is still not an acceptance gate.
        return 0 if all(row['correct'] for d in (previous,stress,original)
                        for arm in ('baseline','adaptive') for row in d[arm]) else 1


if __name__=='__main__':sys.exit(main())
