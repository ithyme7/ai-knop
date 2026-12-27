"""Analyze local, numeric 10.6 traces; optimistic phase-elimination budgets.

This is not the independent acceptance test, and trace phase time can exclude
submission-side overhead. No task text, app IDs, timestamps or raw rows are output.
"""
import argparse
import json
from pathlib import Path
import sys

# Reuse the pinned existing trace schema, not a permissive replacement.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'termux'))
import live_trace


TARGET = 20


def phase_budget(records,target=TARGET):
    if type(target) is not int or target not in (20,1000):
        raise ValueError('target must be 20 or 1000')
    if not records:
        raise ValueError('no trials')
    totals=[0]*12
    models=local=0
    for d in records:
        if (not live_trace.checked(d) or d['known']!=1 or d['gate']!=0
                or not d['status'] or d['status'] in (3,14,20)
                or len(d['phases'])!=12 or len(d['perf'])!=6
                or not d['ms'] or sum(d['phases'])!=d['ms']
                or d['perf'][0]!=d['ms'] or d['phases'][2:5]!=d['perf'][3:]):
            raise ValueError('live, paused, incomplete or inconsistent phase telemetry')
        totals=[a+b for a,b in zip(totals,d['phases'])]
        models+=d['model']
        local+=d['local']
    elapsed=sum(totals)
    remaining=elapsed-totals[4]
    budget=elapsed/target
    return dict(trials=len(records),recorded_total_ms=elapsed,
                target_speedup=target,target_total_ms=budget,phase_ms=dict(zip(live_trace.PHASE,totals)),
                model_decisions=models,local_decisions=local,
                optimistic_nondecision_ms=remaining,
                optimistic_speedup_if_decision_phase_zero=elapsed/remaining if remaining else None,
                remaining_ms_over_target=max(0,remaining-budget),
                model_phase_alone_cannot_reach_target=remaining>budget)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cold',nargs='+',type=Path,required=True)
    parser.add_argument('--warm',nargs='+',type=Path,required=True)
    parser.add_argument('--target',type=int,choices=(20,1000),default=TARGET)
    args=parser.parse_args()
    # Read only explicitly supplied local trace files using owner-only reader.
    identities=set()
    groups={}
    for name in ('cold','warm'):
        records=[]
        for path in getattr(args,name):
            # Reject reusing a file under a different name or in both arms.
            if path.is_symlink():raise ValueError('symlink trace')
            st=path.stat()
            identity=(st.st_dev,st.st_ino)
            if identity in identities:raise ValueError('duplicate trace')
            identities.add(identity)
            records.append(live_trace.read(path))
        groups[name]=phase_budget(records,target=args.target)
    print(json.dumps(groups,sort_keys=True,indent=2))


if __name__=='__main__':
    main()
