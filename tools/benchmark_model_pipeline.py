#!/usr/bin/env python3
"""Repeatable local model-pipeline CPU/transport benchmark. No model or phone."""
from pathlib import Path
import argparse
import copy
import json
import os
import statistics
import struct
import sys
import tempfile
import time
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import android_runtime as runtime
import brief
import live_brain as live
import live_route

GOAL='012345678901234567890123456789 '*3100+' Schrijf in Noord exact 000000000000000000001.'
OP=dict(run='c'*32,tick=1,task=True,fullBrief=True,goal=GOAL,apps=['Notities'],current=0,
        mode='assist',vision=False,options=[dict(type='named',label='Noord'),
        dict(type='write',label='Leeg tekstveld'),dict(type='compose',label='Concept')],seen=['Noord'])
FACTS={str(i):dict(app='Noord',zichtbaar=[str(i),'Week','Maand']) for i in range(1,33)}
DATA=dict(beurt=32,resultaatcontrole=dict(bewijs=[1,32],waarnemingen=FACTS),
          uitgevoerd=[dict(app='Noord',actie='nav',keuze=str(i)) for i in range(12)])

def benchmark(label,baseline,optimized,repeats):
    baseline();optimized()  # equal warmup; no timing threshold in correctness tests
    samples=[[],[]]
    for i in range(repeats):
        # Alternate order to reduce drift from system load and CPU frequency.
        for j in (i%2,1-i%2):
            start=time.perf_counter_ns()
            (baseline,optimized)[j]()
            samples[j].append((time.perf_counter_ns()-start)/1e6)
    old,new=map(statistics.median,samples)
    return dict(operation=label,full_ms=old,reuse_ms=new,ratio=old/max(new,.000001))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iterations',type=int,default=80)
    parser.add_argument('--repeats',type=int,default=5)
    parser.add_argument('--format',choices=('text','json'),default='text')
    args=parser.parse_args()
    if not 2<=args.iterations<=1000 or not 1<=args.repeats<=20:parser.error('Use 2–1000 iterations and 1–20 repeats.')
    n=args.iterations
    results=[]
    def measure(label,baseline,optimized):results.append(benchmark(label,baseline,optimized,args.repeats))
    def goals(reuse):
        memo=live.GoalChecks() if reuse else None
        for i in range(n):
            req=live.observation(dict(OP,tick=i+1),[],memo)
            assert req['doel']==GOAL and req['beurt']==i+1
    measure('Exact long-goal predicates',lambda:goals(False),lambda:goals(True))

    conditional=dict(live.observation(OP,[]),doel=GOAL+' Stop zodra Noord zichtbaar is.')
    def conditions(reuse):
        memo=live_route.ConditionMemo() if reuse else None
        expected=live_route.conditions(conditional)
        for _ in range(n):assert live_route.conditions(conditional,memo)==expected
    measure('Exact conditional labels',lambda:conditions(False),lambda:conditions(True))

    with tempfile.TemporaryFile() as f:
        payload=GOAL.encode('utf-8')
        frames=[struct.pack('>III',i+1,len(payload),0)+payload for i in range(n)]
        def body(reuse):
            cache=brief.BodyCache() if reuse else None
            for i,raw in enumerate(frames):
                os.pwrite(f.fileno(),raw,brief.OFFSET)
                op=dict(kind='step',run=OP['run'],tick=i+1,seq=i+1,goal='',
                        body=[len(raw),zlib.crc32(raw)])
                brief.read(f.fileno(),op,35,cache)
                assert op['goal']==GOAL
        measure('Long body (read + CRC + decode)',lambda:body(False),lambda:body(True))

    def ledger(reuse):
        state=runtime.EvidenceLedger()
        for i in range(n):
            if reuse:state.record(DATA,DATA)
            else:
                state.rows=copy.deepcopy(FACTS)
                state.steps=copy.deepcopy(DATA['uitgevoerd'])
        assert state.rows==FACTS and state.steps==DATA['uitgevoerd']
    measure('Exact evidence snapshots',lambda:ledger(False),lambda:ledger(True))

    req=live.observation(OP,[])
    decision=dict(action='choose',index=1,answer='Ik open Noord.',x=0,y=0,value='')
    assert live.decision(json.dumps(decision),req)==live.decision_object(decision,req)
    def validate(reuse):
        for i in range(n*10):
            result=(live.decision_object(decision,req) if reuse else live.decision(json.dumps(decision),req))
            assert result['index']==1
    measure('Decoded decision validation',lambda:validate(False),lambda:validate(True))
    # The first full request and any required full refresh are unchanged.
    prior={'vraag':GOAL,'antwoord':'Exact eerder antwoord.'}
    original=dict(DATA,doel=GOAL,eerder=prior)
    compact=runtime.same_turn_prior(runtime.same_turn_brief(original,GOAL),prior)
    assert original['doel']==GOAL and original['eerder']==prior
    assert compact['eerder']['antwoord']==prior['antwoord']
    def receipt(data):
        for _ in range(n):runtime.parts(data,[],True)
    measure('Stable long-goal/history receipt',lambda:receipt(original),lambda:receipt(compact))
    size=lambda data:len(runtime.parts(data,[],True)[0]['text'].encode('utf-8'))
    results[-1].update(full_bytes=size(original),reuse_bytes=size(compact))

    if args.format=='json':
        print(json.dumps(dict(kind='synthetic local CPU/transport',iterations=n,repeats=args.repeats,results=results),indent=2))
    else:
        print(f'Synthetic local benchmark: {n} iterations, median of {args.repeats} samples; no network, inference or device.')
        print(f'{"Operation":<35} {"Full (ms)":>10} {"Reuse (ms)":>10} {"Ratio":>9}')
        for row in results:
            print(f"{row['operation']:<35} {row['full_ms']:10.2f} {row['reuse_ms']:10.2f} {row['ratio']:8.2f}x")
        print(f"Stable text receipt (one message): {results[-1]['full_bytes']:,} → {results[-1]['reuse_bytes']:,} UTF-8 bytes.")
        print('Ratios measure only these isolated local operations; they are not end-to-end speedups.')

if __name__=='__main__':main()
