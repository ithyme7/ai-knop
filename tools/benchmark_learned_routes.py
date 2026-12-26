#!/usr/bin/env python3
"""Offline paired benchmark; no model session, Android or network required."""
import argparse
import json
from pathlib import Path
import tempfile
from learned_routes.experiment import play
from learned_routes.metrics import summarize,grouped
from learned_routes.scenarios import training,held_out,SEED
from learned_routes.scale import run_scale
from learned_routes.storage import Store


def benchmark(seed=SEED,repeats=12):
    cases=held_out(seed,repeats)
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'learned.db'
        store=Store(path)
        try:
            control=[play(case,store,enabled=False) for case in cases]
            cold=[play(case,store,enabled=True) for case in cases]
            exercises=[play(case,store,enabled=True,learn=True) for case in training()]
            trained=[play(case,store,enabled=True) for case in cases]
            stored=store.db.execute('SELECT count(*) FROM routes').fetchone()[0]
            result={'seed':seed,'held_out_tasks':len(cases),'training_tasks':len(exercises),
                    'training':summarize(exercises),'stored_routes':stored,'storage_bytes':path.stat().st_size,
                    'arms':{name:summarize(rows) for name,rows in [('control',control),('empty',cold),('trained',trained)]},
                    'by_mode':{name:grouped(rows) for name,rows in [('control',control),('empty',cold),('trained',trained)]}}
            # Same outcome per paired case. No evaluation task can write to storage.
            result['paired_outcomes_identical']=all(a.success==b.success==c.success for a,b,c in zip(control,cold,trained))
            return result
        finally:store.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=SEED)
    parser.add_argument('--repeats',type=int,default=12)
    parser.add_argument('--scale',action='store_true')
    args=parser.parse_args()
    if args.repeats<1:parser.error('repeats must be positive')
    report=benchmark(args.seed,args.repeats)
    if args.scale:report['scale']=run_scale()
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=='__main__':main()
