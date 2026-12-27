"""Cross-check Node corpus digests and projection against the Python gate.

Synthetic draft data only. No signing, evidence fabrication or device access.
"""
import json
from pathlib import Path
import sys
from route20x.attested_score import canonical, sha256, order_for, validate_plan, BASELINE

def read(path):
    return json.loads(Path(path).read_text())

def strip(c):
    return {k:c[k] for k in ('id','group','category','goal','start_state','oracle')}

def main(args):
    corpus,binding,atlas,floor=map(read,args[1:])
    assert corpus['kind']=='synthetic_fixture_corpus_draft'
    assert len(corpus['evaluation'])==200 and len(corpus['training'])==24
    expected={
        'fixture_corpus':sha256(canonical(dict(schema=corpus['schema'],seed=corpus['seed'],cases=list(map(strip,corpus['evaluation']))))),
        'warm_training':sha256(canonical(dict(schema=corpus['schema'],seed=corpus['seed'],cases=list(map(strip,corpus['training']))))),
        'tasks':[dict(id=c['id'],group=c['group'],category=c['category'],expected=c['oracle']['expected'],
            start_state=sha256(canonical(dict(goal=c['goal'],state=c['start_state']))),
            oracle=sha256(canonical(c['oracle']))) for c in corpus['evaluation']],
    }
    assert binding==expected, 'Node/Python canonical digest discrepancy'
    # In-memory FIXTURE-kind schema trial only. Deliberately dummy artifact
    # identities are never dumped, signed, or used as an Android study.
    plan=dict(schema=1,kind='fixture',registered_ms=1,device='1'*64,android_build='2'*64,
        model_config='3'*64,order_seed=42,baseline_commit=BASELINE,candidate_commit='f'*40,
        baseline_apk='4'*64,candidate_apk='5'*64,baseline_termux='6'*64,candidate_termux='7'*64,**binding)
    plan['order']=order_for(plan['tasks'],plan['order_seed'])
    assert len(validate_plan(plan))==200
    assert len(plan['order'])==400
    assert set(atlas)=={'schema','trial','case_id','app'}
    case=next(c for c in corpus['evaluation'] if c['id']==atlas['case_id'])
    assert atlas['app']==case['start_state']['apps']['a']
    assert floor['minimum_declared_wait_ms']==13300 and floor['actual_device_runs']==0
    assert floor['actual_model_calls']==0
    print('Node/Python digest agreement (402 digests), fixture-kind schema/order and isolated projection checked; no physical evidence.')

if __name__=='__main__':
    main(sys.argv)
