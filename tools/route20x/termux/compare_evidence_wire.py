"""Pinned comparison of text evidence serialization, with a scripted host.
Bytes and local adapter timings are distinct from tokens and actual latency.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile

from compare_long_chain import HERE, REF, run

BASE_HASHES={
    'termux/android_runtime.py':'c6d0add96206ff1321033558c3472b079f7f16abb69bb770f05ff6b675839326',
    'termux/live_brain.py':'5151184eafd323889b0749bcdfba6ef7ba2cc18fead37d7f2f52ef08e1be4cb1',
}


def measure(roots,repeats):
    results=[]
    for repeat in range(repeats):
        order=['baseline','candidate']
        if repeat%2:order.reverse()
        pair={}
        for arm in order:
            cmd=[sys.executable,str(HERE/'check_evidence_wire.py'),str(roots[arm]),'--benchmark']
            if arm=='candidate':cmd.append('--delta')
            pair[arm]=json.loads(run(cmd,roots[arm]))
        validate(pair)
        results.append(dict(repeat=repeat,first=order[0],**pair))
    return results


def validate(pair):
    b=pair['baseline'];c=pair['candidate']
    if (len(b)!=7 or len(c)!=7 or len({x['case'] for x in b})!=7
            or sum(r['calls'] for r in b)!=354):
        raise ValueError('incomplete fixture set')
    for x,y in zip(b,c):
        if (x['case']!=y['case'] or x['calls']!=y['calls'] or x['calls']!=len(x['rows'])
                or y['calls']!=len(y['rows']) or x['measurement']!='scripted_android_wire'
                or y['measurement']!=x['measurement']
                or any(z['actual_model_calls'] or z['device_runs'] for z in (x,y))):
            raise ValueError('unpaired/wrong measurement')
        if any((u['tick'],u['invalid_expected'],u['compaction_after'])!=
               (v['tick'],v['invalid_expected'],v['compaction_after']) for u,v in zip(x['rows'],y['rows'])):
            raise ValueError('different observations')
        if any(z['wire_bytes']!=sum(r['bytes'] for r in z['rows']) or
               z['exact']!=sum(not r['issues'] for r in z['rows']) for z in (x,y)):
            raise ValueError('inconsistent result')
        if y['exact']!=y['calls']:raise ValueError('candidate lost data: '+y['case'])


def summarize(pairs):
    group={}
    for i,base in enumerate(pairs[0]['baseline']):
        before=base['wire_bytes'];after=pairs[0]['candidate'][i]['wire_bytes']
        b=[r['baseline'][i]['adapter_ns']/base['calls']/1000 for r in pairs]
        c=[r['candidate'][i]['adapter_ns']/base['calls']/1000 for r in pairs]
        # The exact byte counts and issue counts should be deterministic.
        for pair in pairs:
            for arm,first in (('baseline',base),('candidate',pairs[0]['candidate'][i])):
                if any(pair[arm][i][k]!=first[k] for k in ('wire_bytes','exact','issue_counts')):
                    raise ValueError('nondeterministic wire content')
        group[base['case']]=dict(calls=base['calls'],baseline_wire_bytes=before,candidate_wire_bytes=after,
            reduction_pct=round(100*(before-after)/before,2),
            baseline_exact=base['exact'],candidate_exact=pairs[0]['candidate'][i]['exact'],
            baseline_issues=base['issue_counts'],
            baseline_median_adapter_us_per_packet=round(statistics.median(b),2),
            candidate_median_adapter_us_per_packet=round(statistics.median(c),2),
            paired_added_us_per_packet=round(statistics.median(y-x for x,y in zip(b,c)),2))
    before=sum(x['baseline_wire_bytes'] for x in group.values())
    after=sum(x['candidate_wire_bytes'] for x in group.values())
    b=[sum(x['adapter_ns'] for x in r['baseline'])/354/1000 for r in pairs]
    c=[sum(x['adapter_ns'] for x in r['candidate'])/354/1000 for r in pairs]
    group['all']=dict(calls=354,baseline_wire_bytes=before,candidate_wire_bytes=after,
                     reduction_pct=round(100*(before-after)/before,2),
                     baseline_exact=sum(x['baseline_exact'] for x in group.values()),
                     candidate_exact=sum(x['candidate_exact'] for x in group.values()),
                     baseline_median_adapter_us_per_packet=round(statistics.median(b),2),
                     candidate_median_adapter_us_per_packet=round(statistics.median(c),2),
                     paired_added_us_per_packet=round(statistics.median(y-x for x,y in zip(b,c)),2))
    return group


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--repeats',type=int,default=5)
    args=parser.parse_args()
    if not 3<=args.repeats<=20:parser.error('choose 3–20 repeats')
    with tempfile.TemporaryDirectory(prefix='wire-evidence-') as tmp:
        base=Path(tmp)/'baseline';base.mkdir()
        archive=run(['git','archive',REF,'termux','ai-knop','tools'],args.checkout)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(base,filter='data')
        for path,sha in BASE_HASHES.items():
            if hashlib.sha256((base/path).read_bytes()).hexdigest()!=sha:
                raise ValueError('wrong source '+path)
        if 'android:versionName="10.6"' not in (base/'ai-knop/AndroidManifest.xml').read_text():
            raise ValueError('wrong version')
        candidate=Path(tmp)/'candidate';shutil.copytree(base,candidate,symlinks=True)
        for flag in (['--check'],[]):
            run(['git','apply',*flag,str(HERE/'evidence-wire.patch')],candidate)
        for root in (base,candidate):
            (root/'.local/share').mkdir(parents=True)
            (root/'.local/share/ai').symlink_to(root/'termux',target_is_directory=True)
            for test in ('traffic','runtime'):
                subprocess.run([sys.executable,f'tests/check_{test}.py'],cwd=root/'ai-knop',
                               stdout=sys.stderr,check=True)
        subprocess.run([sys.executable,str(HERE/'check_evidence_wire.py'),str(candidate)],
                       stdout=sys.stderr,check=True)
        pairs=measure(dict(baseline=base,candidate=candidate),args.repeats)
        report=dict(baseline_ref=REF,measurement='scripted_android_wire',
                    actual_model_calls=0,device_runs=0,summary=summarize(pairs),pairs=pairs)
        print(json.dumps(report,indent=2))


if __name__=='__main__':main()
