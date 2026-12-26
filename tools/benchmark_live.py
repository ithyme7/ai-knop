#!/usr/bin/env python3
"""Opt-in real Codex model benchmark using only synthetic Android observations."""
import argparse
import json
import math
import statistics
from pathlib import Path
import secrets
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import live_brain as live
from live_progress import receipt,NO_EFFECT
from live_route import OPENED


def nav(label):
    return dict(type='nav',label=label)


def frame(current, options, previous, expected):
    return dict(current=current,options=options,last=previous),expected


def fixtures():
    return [('route','Open Atlas, kies Bibliotheek en Collecties, stop zodra je de knop Thema ziet.',
             ['Atlas'],[
        frame(0,[nav('Help'),nav('Bibliotheek')],OPENED,('choose',2)),
        frame(0,[nav('Collecties'),nav('Help')],receipt('nav','Bibliotheek','','Atlas'),('choose',1)),
        frame(0,[nav('Thema'),nav('Help')],receipt('nav','Collecties','','Atlas'),('done',0)),
    ]),('recovery','Open Atlas, zoek de instellingen voor de weergave en stop zodra je de knop Thema ziet.',
             ['Atlas'],[
        frame(0,[nav('Menu'),nav('Help')],OPENED,('choose',1)),
        frame(0,[nav('Menu'),nav('Meer opties')],NO_EFFECT,('choose',2)),
        frame(0,[nav('Thema'),nav('Help')],receipt('nav','Meer opties','','Atlas'),('done',0)),
    ]),('cross-app','Open Atlas, kies Bibliotheek. Open Podium, kies Overzicht. Stop zodra je de knop Thema ziet.',
             ['Atlas','Podium'],[
        frame(0,[nav('Bibliotheek'),dict(type='app',label='Podium')],OPENED,('choose',1)),
        frame(0,[nav('Help'),dict(type='app',label='Podium')],receipt('nav','Bibliotheek','','Atlas'),('choose',2)),
        frame(1,[nav('Overzicht'),nav('Help')],OPENED,('choose',1)),
        frame(1,[nav('Thema'),nav('Help')],receipt('nav','Overzicht','','Podium'),('done',0)),
    ])]


def measure(case, factory=live.PhoneServer, accelerate=False, ahead=False):
    name,goal,apps,rows=case
    brain=live.Brain(factory,accelerate=accelerate)
    base=dict(run=secrets.token_hex(16),goal=goal,apps=apps,mode='assist',
              vision=False,task=True,instant=accelerate,ahead=bool(accelerate and ahead))
    samples=[]
    models=set()
    class Instrumented(factory):
        attempts=0
        finished=0
        def structured(self,*args,**kwargs):
            Instrumented.attempts+=1
            result=super().structured(*args,**kwargs)
            Instrumented.finished+=1
            if getattr(self,'model',''):models.add(self.model)
            return result
    brain.factory=Instrumented
    started=time.perf_counter_ns()
    try:
        for tick,(view,expected) in enumerate(rows,1):
            start=time.perf_counter_ns()
            response=brain.step(dict(base,tick=tick,**view),[],lambda:False)
            elapsed=(time.perf_counter_ns()-start)/1e6
            good=bool(response and response['run']==base['run'] and response['tick']==tick
                      and (response['action'],response['index'])==expected)
            samples.append(dict(tick=tick,ms=elapsed,correct=good,
                                local=bool(response and response.get('local')),
                                action=response.get('action') if response else None,
                                reason=response.get('reason') if response else None))
            if not good:break
        return dict(case=name,total_ms=round((time.perf_counter_ns()-started)/1e6,2),ahead=base["ahead"],pass_=len(samples)==len(rows) and all(x['correct'] for x in samples),
                    samples=samples,attempts=Instrumented.attempts,completed=Instrumented.finished,models=sorted(models))
    except live.LiveError as exc:
        return dict(case=name,total_ms=round((time.perf_counter_ns()-started)/1e6,2),ahead=base["ahead"],pass_=False,error=type(exc).__name__,samples=samples,
                    attempts=Instrumented.attempts,completed=Instrumented.finished,models=sorted(models))
    finally:
        brain.close()


def summarize(rows):
    good=[s['ms'] for row in rows for s in row['samples'] if s['correct'] and not s['local']]
    ordered=sorted(good)
    return dict(cases=len(rows),passed=sum(r['pass_'] for r in rows),
                model_attempts=sum(r['attempts'] for r in rows),model_completed=sum(r['completed'] for r in rows),
                cold_model_ms=[round(row['samples'][0]['ms'],2) for row in rows if row['samples'] and row['samples'][0]['correct'] and not row['samples'][0]['local']],
                correct_model_steps=len(good),median_ms=round(statistics.median(good),2) if good else None,
                p95_ms=round(ordered[math.ceil(.95*len(ordered))-1],2) if good else None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Use your existing Codex login; model rounds consume allowance.')
    parser.add_argument('--runs',type=int,default=1,help='Repeats per fixture (1–20).')
    parser.add_argument('--compare',action='store_true',help='Alternate accelerated and model-only variants.')
    parser.add_argument('--ahead',action='store_true',help='Enable the phone forecast flag in the accelerated comparison arm.')
    args=parser.parse_args()
    if not args.live:parser.error('Pass --live explicitly to run paid model rounds.')
    if not 1<=args.runs<=20:parser.error('Choose 1–20 runs.')
    if args.ahead and not args.compare:parser.error('--ahead requires --compare')
    groups={'model':[]}
    if args.compare:groups['accelerated']=[]
    for i in range(args.runs):
        order=list(groups) if i%2==0 else list(reversed(groups))
        for variant in order:
            for case in fixtures():
                row=measure(case,accelerate=variant=='accelerated',ahead=args.ahead)
                groups[variant].append(row)
    summary={name:summarize(rows) for name,rows in groups.items()}
    print(json.dumps(dict(summary=summary,results=groups),sort_keys=True))
    return not all(row['pass_'] for rows in groups.values() for row in rows) or not summary['model']['model_completed']


if __name__=='__main__':
    sys.exit(main())
