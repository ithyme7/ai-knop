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

def measure(root,case,live_mode=False,requested_model=None):
    sys.path.insert(0,str(root/'termux'))
    import live_brain as live
    attempts=completed=0
    round_ms=[]
    models=set()
    samples=[]
    class Recorded(live.PhoneServer):
        preferred=requested_model or live.PhoneServer.preferred
        def structured(self,req,images,cancel,schema,effort='low'):
            nonlocal attempts,completed
            attempts+=1
            t=time.perf_counter_ns()
            try:
                reply=(super().structured(req,images,cancel,schema,effort) if live_mode
                       else fixture_reply(req,schema,case))
            finally:round_ms.append((time.perf_counter_ns()-t)/1e6)
            completed+=1
            if getattr(self,'model',''):models.add(self.model)
            return reply
    brain=live.Brain(Recorded,accelerate=True)
    base=dict(run=secrets.token_hex(16),goal=case['goal'],apps=case['apps'],mode='assist',
              vision=False,task=True,instant=True,ahead=True,lookaheadWindow=17)
    started=time.perf_counter_ns()
    error=None
    final_answer=None
    counters={}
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
            if action=='done' and correct:final_answer=answer[0]
            if not correct:
                error='wrong_action_or_answer';break
    except Exception as exc:
        # No model text, prompt, screenshot or exception arguments in reports.
        error=type(exc).__name__
    finally:
        counters=dict(getattr(brain,'verified_counts',{}))
        brain.close()
    return dict(case=case['id'],control=case['control'],success=error is None and len(samples)==len(case['rows']),
                error=error,samples=samples,attempts=attempts,completed=completed,models=sorted(models),
                measurement='actual_codex' if live_mode else 'scripted_oracle',
                final_answer=final_answer,forecast=counters,model_wait_ms=sum(round_ms),
                local_actions=sum(s['local'] and s['action']=='choose' for s in samples),
                duration_ms=(time.perf_counter_ns()-started)/1e6)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--case',choices=[c['id'] for c in cases()])
    parser.add_argument('--compare',type=Path,metavar='BASELINE',help='Path to clean accelerated 10.3 worktree.')
    parser.add_argument('--runs',type=int,default=1)
    parser.add_argument('--model',help='Same preferred model ID in both arms (fallback reported).')
    parser.add_argument('--live',action='store_true',help='Opt in to actual Codex calls, consuming allowance.')
    args=parser.parse_args()
    if not 1<=args.runs<=20:parser.error('Runs must be 1–20.')
    if args.compare:
        report=compare(args.compare,args.root,args.runs,args.live,args.model,args.case)
        print(json.dumps(report,indent=2))
        return 0 if report['comparable'] else 1
    if not args.case:parser.error('Choose --case or --compare.')
    print(json.dumps(measure(args.root,next(c for c in cases() if c['id']==args.case),args.live,args.model)))
    return 0


BASE_TREE='c7b3a3d67c759522d967821e163ce495dae96e67'
# 84458ea is the 10.3 code commit; the branch tip adds only the assignment doc.

def baseline_check(path):
    head=subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
    tree=subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD^{tree}'],text=True).strip()
    if head!='84458ea32ab02ff9e259ef45bdc811668fc7408e' and tree!=BASE_TREE:
        raise ValueError('Baseline is not the frozen 10.3 code.')
    if subprocess.check_output(['git','-C',str(path),'status','--porcelain','--untracked-files=no'],text=True).strip():
        raise ValueError('Baseline has local modifications.')
    return tree

def summarize(rows):
    elapsed=sorted(r['duration_ms'] for r in rows)
    return dict(n=len(rows),passed=sum(r['success'] for r in rows),
                errors=sum(not r['success'] for r in rows),
                attempts=sum(r['attempts'] for r in rows),completed=sum(r['completed'] for r in rows),
                local_actions=sum(r['local_actions'] for r in rows),model_wait_ms=sum(r['model_wait_ms'] for r in rows),
                median_ms=statistics.median(elapsed) if elapsed else None,
                p95_ms=elapsed[math.ceil(.95*len(elapsed))-1] if elapsed else None)

def valid_comparison(rows,live_mode,model=None):
    if not rows or not all(r['success'] and r['completed']>0 for r in rows):return False
    if not live_mode:return True
    models={tuple(r['models']) for r in rows}
    return len(models)==1 and len(next(iter(models)))==1 and (not model or models=={(model,)})

def compare(baseline,variant,runs,live_mode,model,only=None):
    tree=baseline_check(baseline)
    groups={'baseline':[],'verified':[]}
    roots={'baseline':baseline,'verified':variant}
    for repeat in range(runs):
        for i,case in enumerate(cases()):
            if only and only!=case['id']:continue
            order=list(groups) if (repeat+i)%2==0 else list(reversed(groups))
            for arm in order:
                cmd=[sys.executable,str(Path(__file__).resolve()),'--root',str(roots[arm].resolve()),'--case',case['id']]
                if live_mode:cmd.append('--live')
                if model:cmd.extend(('--model',model))
                started=time.perf_counter_ns()
                try:
                    row=json.loads(subprocess.check_output(cmd,text=True,timeout=600))
                except (subprocess.SubprocessError,ValueError):
                    row=dict(case=case['id'],control=case['control'],success=False,error='worker_failed',
                             attempts=0,completed=0,models=[],local_actions=0,
                             duration_ms=(time.perf_counter_ns()-started)/1e6,model_wait_ms=0)
                groups[arm].append(dict(row,repeat=repeat))
    summary={arm:summarize([r for r in rows if not r['control']]) for arm,rows in groups.items()}
    controls={arm:summarize([r for r in rows if r['control']]) for arm,rows in groups.items()}
    all_rows=[r for rows in groups.values() for r in rows]
    comparable=valid_comparison(all_rows,live_mode,model)
    b,v=summary['baseline']['completed'],summary['verified']['completed']
    reduction=100*(b-v)/b if comparable and b else None
    return dict(measurement='actual_codex' if live_mode else 'scripted_oracle',baseline_tree=tree,
                comparable=comparable,reduction_percent=reduction,summary=summary,controls=controls,results=groups)

if __name__=='__main__':sys.exit(main())
