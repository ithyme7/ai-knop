"""Paired numeric diagnostic only; independent attestation is required for acceptance."""
import argparse
import json
import math
from pathlib import Path

TARGET = 20
MIN_PER_GROUP = 100
COUNTERS = ('wrong_taps','wrong_scope','after_stop','false_completion')
GROUPS = ('cold','warm')


def percentile(values, proportion):
    values=sorted(values)
    return values[max(0,math.ceil(len(values)*proportion)-1)]


def score(manifest, baseline, candidate, target=TARGET):
    """Validate pairing, outcomes and measurement provenance before scoring.
    Labels and self-reported verification do not establish device provenance.
    See attested_score for the separately authenticated observer protocol.
    """
    if type(target) is not int or target not in (20,1000):
        raise ValueError('target must be 20 or 1000')
    if type(manifest) is not dict or set(manifest) != {'kind','device','model_config','baseline_commit','candidate_commit','tasks'}:
        raise ValueError('invalid manifest fields')
    if manifest['kind'] not in ('android','simulation') or not all(type(manifest[x]) is str and manifest[x] for x in ('device','model_config','baseline_commit','candidate_commit')):
        raise ValueError('missing provenance')
    if manifest['baseline_commit']==manifest['candidate_commit']:
        raise ValueError('same revision in both arms')
    expected={}
    for task in manifest['tasks']:
        if (type(task) is not dict or set(task) != {'id','group','expected'}
                or type(task['id']) is not str or not task['id'] or task['id'] in expected
                or task['group'] not in GROUPS or task['expected'] not in ('success','blocked')):
            raise ValueError('invalid or duplicate manifest task')
        expected[task['id']]=task
    if not expected or any(not any(t['group']==g for t in expected.values()) for g in GROUPS):
        raise ValueError('both cold and warm must be represented')

    def index(rows, arm):
        indexed={}
        required={'id','kind','device','model_config','commit','elapsed_ms','outcome','verified','model_calls',*COUNTERS}
        for row in rows:
            if type(row) is not dict or set(row)!=required:
                raise ValueError('invalid measurement fields')
            key=row['id']
            if type(key) is not str or key not in expected or key in indexed:
                raise ValueError('unexpected or duplicate task')
            if any(row[k]!=manifest[k] for k in ('kind','device','model_config')) or row['commit']!=manifest[arm+'_commit']:
                raise ValueError('mismatched provenance')
            if (type(row['elapsed_ms']) not in (int,float) or not math.isfinite(row['elapsed_ms'])
                    or row['elapsed_ms']<=0 or row['verified'] is not True
                    or row['outcome'] not in ('success','blocked','failed')
                    or any(type(row[k]) is not int or row[k]<0 for k in ('model_calls',*COUNTERS))):
                raise ValueError('invalid/unverified observation')
            indexed[key]=row
        if set(indexed)!=set(expected):
            raise ValueError('missing paired tasks')
        return indexed

    b,c=index(baseline,'baseline'),index(candidate,'candidate')
    failures=sum(b[k]['outcome']!=expected[k]['expected'] or c[k]['outcome']!=expected[k]['expected'] for k in expected)
    hazards=sum(b[k][counter]+c[k][counter] for k in expected for counter in COUNTERS)

    def group(keys):
        before=[b[k]['elapsed_ms'] for k in keys]
        after=[c[k]['elapsed_ms'] for k in keys]
        return dict(n=len(keys), speedup=sum(before)/sum(after),
                    p50_before_ms=percentile(before,.50),p50_after_ms=percentile(after,.50),
                    p95_before_ms=percentile(before,.95),p95_after_ms=percentile(after,.95),
                    model_calls_before=sum(b[k]['model_calls'] for k in keys),
                    model_calls_after=sum(c[k]['model_calls'] for k in keys))

    groups={g:group([k for k in expected if expected[k]['group']==g]) for g in GROUPS}
    total=group(list(expected))
    eligible=(manifest['kind']=='android' and failures==0 and hazards==0
              and all(groups[g]['n']>=MIN_PER_GROUP and groups[g]['p95_after_ms']<=groups[g]['p95_before_ms'] for g in GROUPS))
    return {'eligible_android_measurement':False,'target_met':False,
            'milestone_20x_met':False,'independent_review_required':True,
            'declared_android_numeric_eligible':eligible,
            'declared_numeric_target_met':eligible and total['speedup']>=target,
            'declared_numeric_20x_met':eligible and total['speedup']>=20,
            'target_speedup':target,'outcome_mismatches':failures,'hazard_count':hazards,
            'combined':total,'groups':groups}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--target',type=int,choices=(20,1000),default=TARGET)
    a=parser.parse_args()
    report=score(*(json.loads(p.read_text()) for p in (a.manifest,a.baseline,a.candidate)),target=a.target)
    print(json.dumps(report,indent=2,sort_keys=True))
    raise SystemExit(0 if report['target_met'] else 1)


if __name__=='__main__':
    main()
