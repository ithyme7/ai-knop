#!/usr/bin/env python3
"""Compare verified lookahead to accelerated 10.3, using synthetic observations."""
import argparse
import json
import math
from pathlib import Path
import secrets
import statistics
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=ROOT/'tools/verified_fixtures'

def cases():
    return [json.loads(p.read_text()) for p in sorted(FIXTURES.glob('*.json'))]

def fixture_reply(req,schema,case):
    """Deterministic oracle for offline testing, not a model measurement."""
    row=case['rows'][req['beurt']-1]
    action,index,*answer=row['expected']
    fields=schema['properties']
    reply=dict(action=action,index=index,answer=answer[0] if answer else 'Ik controleer de volgende pagina.')
    for key in ('x','y'):
        if key in fields:reply[key]=0
    if 'value' in fields:reply['value']=row.get('value','')
    if 'doelen' in fields:
        reply['doelen']=[dict(app=app,soort='lezen',resultaat='Lees categorie') for app in case['apps']]
        reply['eindplek']=''
    if 'bewijs' in fields:
        # Only the last synthetic observation supplies the corresponding read.
        reply['bewijs']=[0]*len(case['apps'])
        if action=='done':
            for i,app in enumerate(case['apps']):
                reply['bewijs'][i]=max(j+1 for j,r in enumerate(case['rows'][:req['beurt']])
                    if case['apps'][r.get('current',0)]==app and r['options'])
    if 'na_openen' in fields:
        target=(row.get('offer') or [{}])[0].get('label','')
        reply['na_openen']=target if target in fields['na_openen']['enum'] else ''
    if 'vooruit' in fields:
        reply['vooruit']=row.get('offer',[])
        if reply['vooruit']:reply['na_openen']=''
    return json.dumps(reply,ensure_ascii=False)

def measure(root,case,live_mode=False):
    sys.path.insert(0,str(root/'termux'))
    import live_brain as live
    attempts=completed=0
    models=set()
    samples=[]
    class Recorded(live.PhoneServer):
        def structured(self,req,images,cancel,schema,effort='low'):
            nonlocal attempts,completed
            attempts+=1
            reply=(super().structured(req,images,cancel,schema,effort) if live_mode
                   else fixture_reply(req,schema,case))
            completed+=1
            if getattr(self,'model',''):models.add(self.model)
            return reply
    brain=live.Brain(Recorded,accelerate=True)
    base=dict(run=secrets.token_hex(16),goal=case['goal'],apps=case['apps'],mode='assist',
              vision=False,task=True,instant=True,ahead=True,lookaheadWindow=17)
    started=time.perf_counter_ns()
    error=None
    try:
        for tick,row in enumerate(case['rows'],1):
            view={k:v for k,v in row.items() if k not in ('expected','offer','value')}
            start=time.perf_counter_ns()
            response=brain.step(dict(base,current=0,tick=tick,**{})|view,[],lambda:False)
            elapsed=(time.perf_counter_ns()-start)/1e6
            action,index,*answer=row['expected']
            correct=bool(response and response['run']==base['run'] and response['tick']==tick
                         and (response['action'],response['index'])==(action,index)
                         and (not answer or response['answer'].strip().rstrip('.')==answer[0]))
            samples.append(dict(tick=tick,ms=elapsed,correct=correct,
                                local=bool(response and response.get('local')),
                                action=response.get('action') if response else None))
            if not correct:
                error='wrong_action_or_answer';break
    except Exception as exc:
        # No model text, prompt, screenshot or exception arguments in reports.
        error=type(exc).__name__
    finally:
        brain.close()
    return dict(case=case['id'],control=case['control'],success=error is None and len(samples)==len(case['rows']),
                error=error,samples=samples,attempts=attempts,completed=completed,models=sorted(models),
                local_actions=sum(s['local'] and s['action']=='choose' for s in samples),
                duration_ms=(time.perf_counter_ns()-started)/1e6)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--case',choices=[c['id'] for c in cases()],required=True)
    parser.add_argument('--live',action='store_true',help='Opt in to actual Codex calls, consuming allowance.')
    args=parser.parse_args()
    print(json.dumps(measure(args.root,next(c for c in cases() if c['id']==args.case),args.live)))
if __name__=='__main__':main()
