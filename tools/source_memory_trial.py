"""Measure whether a later model can still read named sources after detours.

No Android interaction, paid calls, private data, or model-scored answers.
The scores measure available evidence, not successful task completion.
The goal, source app, titles and values are generated independently. Values
never appear in the checklist. The verifier checks the original observations.
"""
import argparse
import collections
import json
from pathlib import Path
import random
import sys
import time

KINDS=('labels','inline','codes','implicit','pinned','twins')
EXTRA=('menu','related','collisions','resumed','competing','distractions')
FIRST='Wilg Zilver Rots Koren Baken Beuk Maan Vlier Oever Bron Veld Merel Dijk Meer Roos Klok'.split()
LAST='Staart Lente Winter Doorn Blad Boog Haven Dorp Duin Plek Strand Tulpen'.split()


def examples(rng,kind):
    size=rng.randint(19,52)
    names=rng.sample([a+b.lower() for a in FIRST for b in LAST],size)
    if kind=='codes':
        names=[f'{number:05}' for number in rng.sample(range(1,10000),size)]
    values=[f'{number:04}' for number in rng.sample(range(10000),size)]
    if kind=='implicit':
        targets=[1,size]
    else:
        targets=sorted(rng.sample(range(1,size-9),rng.randint(2,4)))+[size]
    apps=['Noord']*size
    if kind in ('twins','competing'):
        # The same title recurs in another app with a different value.
        # Neither the wrong app nor the wrong value counts as retention.
        for j,tick in enumerate(targets[:-1],1):
            names[-1-j]=names[tick-1]
            apps[-1-j]='Zuid'
    subjects=[names[i-1] for i in targets]
    goal='Lees in Noord de vrije plaatsen voor '+', '.join(subjects)+' in deze volgorde.'
    if kind=='implicit':goal='Vergelijk het eerste en laatste aanbod in Noord op vrije plaatsen.'
    if kind=='implicit':subjects=['eerste aanbod','laatste aanbod']
    if kind=='resumed':
        goal='Vat de gevonden aanbiedingen in Noord samen in volgorde van vinden.'
        subjects=['Vondst '+str(i+1) for i in range(len(targets))]
    if kind=='competing':
        for pos in range(size-8,size-1):
            names[pos]=subjects[pos%(len(targets)-1)]
            apps[pos]='Zuid'
    pages=[]
    for tick,(app,title,value) in enumerate(zip(apps,names,values),1):
        content=('Aanbod '+title+' in de regio' if kind=='inline' else title)
        rows=[[0,10,700,60,1,'Beschikbaarheid'],[20,170,800,230,0,content],
              [20,270,500,330,0,'Vrije plaatsen '+value],
              [20,370,700,430,0,'Gegevens van '+app]]
        if kind=='menu':
            rows[0][-1]='Bijgehouden '+' '.join(subjects)
        if kind=='related' and tick not in targets:
            rows.append([10,755,875,822,0,'Verwant '+subjects[tick%len(subjects)]])
        if kind=='collisions' and tick not in targets:
            rows[1][-1]=subjects[tick%len(subjects)]+'land'
        if kind=='distractions' and tick not in targets:
            word=rng.choice(['voor','Lees','in','deze','volgorde','in','Noord'])
            rows.append([20,480,810,530,0,word+' rubriek '+str(tick)])
        pages.append(dict(doel=goal,modus='Bedienen',actief=app,gekozen_apps=['Noord','Zuid'],
                          beurt=tick,beeld=True,vorige_stap='',zichtbaar=[],leesregels=rows,opties=[]))
    return subjects,pages,targets


def trial(tasks,seed,kinds=KINDS):
    from live_objectives import Objectives
    rng=random.Random(seed)
    scores={name:collections.Counter() for name in kinds}
    elapsed=[]
    for k in range(tasks):
        kind=kinds[k%len(kinds)]
        counter=scores[kind]
        tracker=Objectives()
        tracker.typed=True
        subjects,pages,targets=examples(rng,kind)
        tracker.items=[dict(resultaat='Vrije plaatsen '+name,app='Noord',soort='lezen')
                       for name in subjects]
        tracker.proofs=[0]*len(targets)
        for page in pages:
            t=time.perf_counter_ns()
            tracker.observe(page)
            elapsed.append(time.perf_counter_ns()-t)
            if kind in ('pinned','resumed') and page['beurt'] in targets:
                tracker.proofs[targets.index(page['beurt'])]=page['beurt']
                if kind=='resumed':tracker.forget_images()
            if len(tracker.excerpts)>8 or len(tracker.facts)>32:raise AssertionError('budget')
        tracker.forget_images()
        hit=0
        for item,tick in zip(tracker.items,targets):
            exact=tuple(tuple(row) for row in pages[tick-1]['leesregels'])
            ok=tracker.supports(item,tick) and tracker.excerpts.get(tick)==exact
            hit+=int(ok)
            if tracker.supports(dict(item,app='Zuid'),tick) or tracker.supports(dict(item,soort='openen'),tick):
                raise AssertionError('unrelated evidence')
        if any(tracker.proofs):raise AssertionError('retained visual proof')
        counter.update(tasks=1,available=int(hit==len(targets)),kept=hit,requested=len(targets),
                       observations=len(pages))
    elapsed.sort()
    return dict(seed=seed,tasks=tasks,scores=scores,
                available=sum(c['available'] for c in scores.values()),
                observations=len(elapsed),p50_us=elapsed[len(elapsed)//2]//1000,
                p95_us=elapsed[int(len(elapsed)*.95)]//1000)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=int,default=17348)
    p.add_argument('--tasks',type=int,default=600)
    p.add_argument('--stress',action='store_true',help='Repeated headers, lookalikes, partial matches and restarts')
    p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
    args=p.parse_args()
    if not 1<=args.tasks<=10000:p.error('1 to 10000 tasks')
    sys.path.insert(0,str(args.source.resolve()/'termux'))
    print(json.dumps(trial(args.tasks,args.seed,EXTRA if args.stress else KINDS),ensure_ascii=False))
