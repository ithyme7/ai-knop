#!/usr/bin/env python3
"""Offline paired baseline, original and adaptive comparisons, optionally learning curve and scale."""
import argparse
import json
from pathlib import Path
import tempfile
from learned_routes.storage import Store
from adaptive_routes.storage import SegmentStore
from adaptive_routes.scenarios import training,held_out,SEED
from adaptive_routes.experiment import play
from adaptive_routes.metrics import summarize,grouped
from adaptive_routes.scale import scale


def benchmark(seed=SEED,repeats=16):
    cases=held_out(seed,repeats);exercises=training()
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);original=Store(root/'original.db');adaptive=SegmentStore(root/'adaptive.db')
        try:
            rows={'disabled':[play(c) for c in cases],
                  'original_empty':[play(c,original,arm='original') for c in cases],
                  'adaptive_empty':[play(c,adaptive,arm='adaptive') for c in cases]}
            tr1=[play(c,original,arm='original',learn=True) for c in exercises]
            tr2=[play(c,adaptive,arm='adaptive',learn=True) for c in exercises]
            count1=original.db.execute('SELECT count(*) FROM routes').fetchone()[0]
            count2=adaptive.db.execute('SELECT count(*) FROM segments').fetchone()[0]
            rows['original']=[play(c,original,arm='original') for c in cases]
            rows['adaptive']=[play(c,adaptive,arm='adaptive') for c in cases]
            if count1!=original.db.execute('SELECT count(*) FROM routes').fetchone()[0] or count2!=adaptive.db.execute('SELECT count(*) FROM segments').fetchone()[0]:raise AssertionError('held-out evaluation wrote memory')
            return dict(seed=seed,held_out_tasks=len(cases),exercise_tasks=len(exercises),
                        training={'original':summarize(tr1),'adaptive':summarize(tr2)},
                        store={'original':{'rows':count1,'bytes':(root/'original.db').stat().st_size},
                               'adaptive':{'rows':count2,'bytes':(root/'adaptive.db').stat().st_size}},
                        arms={k:summarize(v) for k,v in rows.items()},by_mode={k:grouped(v) for k,v in rows.items()},
                        same_paired_outcomes=all(len({group[i].success for group in rows.values()})==1 for i in range(len(cases))))
        finally:adaptive.close();original.close()


def curve(seed=SEED,repeats=16):
    cases=held_out(seed,repeats);exercises=training();s=SegmentStore();out=[];cost=0
    try:
        for i in range(len(exercises)+1):
            if i:
                result=play(exercises[i-1],s,arm='adaptive',learn=True);cost+=result.planner_calls
            if i not in (0,3,7,len(exercises)):continue
            rows=s.db.execute('SELECT count(*) FROM segments').fetchone()[0]
            report=summarize([play(c,s,arm='adaptive') for c in cases])
            out.append(dict(exercises=i,stored_segments=rows,training_requests=cost,held_out_requests=report['planner_requests'],success=report['success']))
        return out
    finally:s.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--seed',type=int,default=SEED);parser.add_argument('--repeats',type=int,default=16);parser.add_argument('--scale',action='store_true');parser.add_argument('--curve',action='store_true');args=parser.parse_args()
    if args.repeats<1:parser.error('repeats must be positive')
    report=benchmark(args.seed,args.repeats)
    if args.scale:report['scale']=scale()
    if args.curve:report['learning_curve']=curve(args.seed,args.repeats)
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=='__main__':main()
