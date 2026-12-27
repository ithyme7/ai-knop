"""Reproduce the isolated default-off feature matrix on frozen 10.6.

No real model, device, timing, user data or production deployment.
"""
import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

from compare_long_chain import HERE, REF, run
from check_stack import CASES

BASE_HASHES={
    'live_brain.py':'5151184eafd323889b0749bcdfba6ef7ba2cc18fead37d7f2f52ef08e1be4cb1',
    'live_verified.py':'c75c42bd2e09afd00649148f8b112da6ff71afe5529934c3c2b9eb2ce82410b7',
    'android_runtime.py':'c6d0add96206ff1321033558c3472b079f7f16abb69bb770f05ff6b675839326',
    'model_link.py':'6291307a5044718f307a83d06b6c938c887bcb2e05ff6945069336fdaaab7b11',
}
LAYERED={
    'live_brain.py':'76eee3b10033ef993104c2a05e7b24777654f4b6fa4b3578d089154c9e12a7a9',
    'live_verified.py':'9c55c3eba355afbe3a6032e8a4378aaf7ea54556c501fce70721aa9d6c2a11e0',
    'android_runtime.py':'ba67ca9c56febb1167b7b2d5adfe9355e5470020d10f1443ef150a2bea62230a',
    'model_link.py':'6b5a596b881fe4f3d1004d287a7203c0bc2c2a5b6b93d4c0d2c7732a868216e3',
    'wire_evidence.py':'d2bc7376a86ef6474aec0e193d62dfdafcb543ac7f3e13ae88676e9273b7dd86',
}
FINAL={
    'live_brain.py':'4ce9c52c0087043413d1132b86f5702e08ff3440929e84cd6e2c7af4b5edaffc',
    'live_verified.py':'1f3ab423badf30cfbb8d2ab07422529e39bf2f93430deb6809a765b0d2281b82',
    'android_runtime.py':'325e6c9a056ad7fd39f8f204850450a5f80128b71abf4ac563a427efd4120315',
    'model_link.py':'ffcdef8d3103325dd6fac51d20b9421b3c405e5691d93452a70460b8915fa961',
    'route_experiment.py':'5d0b588eb23fcf7652ef56ee77dd22a47c5932c79da1d69284539d75096accc5',
    'wire_evidence.py':LAYERED['wire_evidence.py'],
}
PATCHES=('long-chain.patch','adaptive-chain.patch','warm-preflight.patch',
         'evidence-wire.patch','integration-policy.patch')
COMBOS=list(itertools.product((False,True),repeat=3))


def hashes(root,expected):
    for name,digest in expected.items():
        if hashlib.sha256((root/'termux'/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('wrong source: '+name)


def apply(root,name):
    for flags in (['--check'],[]):
        run(['git','apply',*flags,str(HERE/name)],root)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
                                  separators=(',',':')).encode()).hexdigest()


def summarize(base,candidate):
    if (len(base)!=len(CASES) or [a['case'] for a in base]!=list(CASES)
        or len(candidate)!=len(CASES)*len(COMBOS)):
        raise ValueError('missing or duplicate fixture')
    by_case={x['case']:x for x in base}
    groups={}
    for flags in COMBOS:
        key=''.join('1' if x else '0' for x in flags)
        group=[x for x in candidate if tuple(x['flags'])==flags]
        if [x['case'] for x in group]!=list(CASES):raise ValueError('wrong cases')
        cases=[]
        for row in group:
            baseline=by_case[row['case']]
            if not any(flags):
                for field in ('events','messages','pre_task_methods','wire_issues'):
                    if baseline[field]!=row[field]:raise ValueError('default changed '+field+' '+row['case'])
            if flags[1] and row['exact_wire']!=row['scripted_requests']:
                raise ValueError('evidence loss')
            expected=['initialize','initialized','model/list'] if flags[2] else ['initialize']
            if row['pre_task_methods']!=expected:raise ValueError('unexpected pretask metadata')
            # Warm-only changes wall-clock scheduling; not commands, prompts,
            # outcomes or decision count in this deterministic subprocess.
            if flags[2]:
                cold=next(x for x in candidate if x['case']==row['case'] and tuple(x['flags'])==(*flags[:2],False))
                if any(cold[k]!=row[k] for k in ('events','messages','wire_issues')):
                    raise ValueError('preflight altered task protocol')
            if flags[1]:
                full=next(x for x in candidate if x['case']==row['case'] and tuple(x['flags'])==(flags[0],False,flags[2]))
                if full['events']!=row['events']:raise ValueError('wire altered scripted decisions')
            cases.append(dict(case=row['case'],scripted_requests=row['scripted_requests'],
                baseline_requests=baseline['scripted_requests'],text_bytes=row['text_bytes'],
                baseline_text_bytes=baseline['text_bytes'],exact_wire=row['exact_wire'],
                baseline_exact_wire=baseline['exact_wire'],wire_issues=row['wire_issues'],
                pre_task_methods=row['pre_task_methods'],action_digest=digest(row['events']),
                wire_digest=digest(row['messages'])))
        groups[key]=dict(cases=cases,passed_cases=len(cases),scripted_requests=sum(x['scripted_requests'] for x in cases),
            text_bytes=sum(x['text_bytes'] for x in cases),exact_wire=sum(x['exact_wire'] for x in cases))
    return dict(baseline_ref=REF,measurement='scripted_fixture_jsonrpc',
        actual_model_calls=0,device_runs=0,baseline_cases=len(base),candidate_cases=len(candidate),
        baseline_requests=sum(x['scripted_requests'] for x in base),
        baseline_text_bytes=sum(x['text_bytes'] for x in base),
        baseline_exact_wire=sum(x['exact_wire'] for x in base),
        baseline_equivalent_cases=len(base),flag_order=['long_forecast','evidence_delta','warm_preflight'],
        groups=groups)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--repeats',type=int,default=2)
    args=parser.parse_args()
    if not 1<=args.repeats<=5:parser.error('choose 1–5 repeats')
    with tempfile.TemporaryDirectory(prefix='route-stack-') as tmp:
        base=Path(tmp)/'baseline';base.mkdir()
        archive=run(['git','archive',REF,'termux','ai-knop','tools'],args.checkout)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(base,filter='data')
        hashes(base,BASE_HASHES)
        assert 'android:versionName="10.6"' in (base/'ai-knop/AndroidManifest.xml').read_text()
        candidate=Path(tmp)/'candidate';shutil.copytree(base,candidate,symlinks=True)
        for name in PATCHES[:-1]:apply(candidate,name)
        hashes(candidate,LAYERED)
        apply(candidate,PATCHES[-1]);hashes(candidate,FINAL)
        first=None
        for i in range(args.repeats):
            results={}
            order=['baseline','candidate'] if i%2==0 else ['candidate','baseline']
            for arm in order:
                root=base if arm=='baseline' else candidate
                outfile=Path(tmp)/(arm+'.json')
                cmd=[sys.executable,str(HERE/'check_stack.py'),str(root),'--output',str(outfile)]
                if arm=='candidate':cmd.append('--stack')
                subprocess.run(cmd,check=True,stdout=sys.stderr)
                results[arm]=json.loads(outfile.read_text())
            report=summarize(results['baseline'],results['candidate'])
            if first is None:first=report
            elif first!=report:raise ValueError('nondeterministic fixture results')
        first['repeats']=args.repeats
        print(json.dumps(first,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
