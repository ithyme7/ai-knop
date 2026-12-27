"""Reproduce the exact pinned 10.6 warm bootstrap experiment.
Measured local fake-child thread-ready time only; not first-model latency.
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
    'termux/live_brain.py':'5151184eafd323889b0749bcdfba6ef7ba2cc18fead37d7f2f52ef08e1be4cb1',
    'termux/model_link.py':'6291307a5044718f307a83d06b6c938c887bcb2e05ff6945069336fdaaab7b11',
}
LEADS=('cold','0','25','75','150','250')


def measure(roots,repeats):
    results=[]
    for repeat in range(repeats):
        # Alternate order within every lead/repeat. Reverse lead order on
        # alternate repeats to reduce fixed host startup/scheduling bias.
        for i,lead in enumerate(LEADS if repeat%2==0 else reversed(LEADS)):
            order=['baseline','candidate']
            if (i+repeat)%2:order.reverse()
            rows={}
            for arm in order:
                args=[sys.executable,str(HERE/'check_warm_preflight.py'),str(roots[arm]),'--sample',lead]
                if arm=='candidate':args.append('--preflight')
                row=json.loads(run(args,roots[arm]))
                if (row['lead_ms']!=(None if lead=='cold' else int(lead))
                    or row['measurement']!='local_fake_stdio_bootstrap'
                    or not row['correct'] or row['actual_model_calls'] or row['device_runs']):
                    raise ValueError('bad fixture provenance')
                rows[arm]=row
            results.append(dict(repeat=repeat,lead=lead,first=order[0],**rows))
    return results


def summarize(results,repeats):
    summary={}
    for lead in LEADS:
        rows=[r for r in results if r['lead']==lead]
        if len(rows)!=repeats or len({r['repeat'] for r in rows})!=repeats:
            raise ValueError('missing or duplicated pairs')
        b=[r['baseline']['thread_ready_ms'] for r in rows]
        c=[r['candidate']['thread_ready_ms'] for r in rows]
        bm,cm=statistics.median(b),statistics.median(c)
        summary[lead]=dict(n=len(rows),baseline_median_ms=round(bm,3),candidate_median_ms=round(cm,3),
                           median_paired_saved_ms=round(statistics.median(x-y for x,y in zip(b,c)),3),
                           ratio_of_medians=round(bm/cm,3),
                           candidate_slower_pairs=sum(y>x for x,y in zip(b,c)),
                           baseline_warmed=sum(r['baseline']['warmed'] for r in rows),
                           candidate_warmed=sum(r['candidate']['warmed'] for r in rows))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--repeats',type=int,default=5)
    args=parser.parse_args()
    if not 3<=args.repeats<=20:parser.error('choose 3–20 repeats')
    with tempfile.TemporaryDirectory(prefix='warm-preflight-') as tmp:
        base=Path(tmp)/'baseline';base.mkdir()
        archive=run(['git','archive',REF,'termux','ai-knop','tools'],args.checkout)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(base,filter='data')
        for path,sha in BASE_HASHES.items():
            if hashlib.sha256((base/path).read_bytes()).hexdigest()!=sha:
                raise ValueError('wrong pinned source '+path)
        if 'android:versionName="10.6"' not in (base/'ai-knop/AndroidManifest.xml').read_text():
            raise ValueError('wrong baseline version')
        candidate=Path(tmp)/'candidate';shutil.copytree(base,candidate,symlinks=True)
        for flag in (['--check'],[]):
            run(['git','apply',*flag,str(HERE/'warm-preflight.patch')],candidate)
        for root in (base,candidate):
            # Existing fixture accesses modules through its private local symlink.
            (root/'.local/share').mkdir(parents=True)
            (root/'.local/share/ai').symlink_to(root/'termux',target_is_directory=True)
            subprocess.run([sys.executable,'tests/check_preparation.py'],cwd=root/'ai-knop',
                           stdout=sys.stderr,check=True)
        subprocess.run([sys.executable,str(HERE/'check_warm_preflight.py'),str(candidate)],
                       stdout=sys.stderr,check=True)
        rows=measure(dict(baseline=base,candidate=candidate),args.repeats)
        report=dict(baseline_ref=REF,measurement='local_fake_stdio_bootstrap',
                    actual_model_calls=0,device_runs=0,fake_delays_ms=dict(initialize=40,model_list=100,thread_start=25),
                    summary=summarize(rows,args.repeats),pairs=rows)
        print(json.dumps(report,indent=2))


if __name__=='__main__':main()
