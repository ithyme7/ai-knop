"""Compare the active 10.7 menu planner and a bounded PR 10 offer on fictional labels.

No phone, active link, real app state, user text, gestures or persistent memory.
Use only a trusted PR checkout. SQLite and the entire world are in memory.
"""
import argparse
import json
from pathlib import Path
import sys

import benchmark_menus as bench
sys.path.insert(0,str(bench.ROOT/'termux'))
import live_verified as guard


def adapter(source):
    sys.path.append(str(source.resolve()/'tools'))
    from adaptive_routes.experiment import play, NOW
    from adaptive_routes.offer import Offer
    from adaptive_routes.scenarios import training
    from adaptive_routes.storage import SegmentStore
    from learned_routes.scope import Scope
    from learned_routes.vocabulary import BY_LABEL, LABELS, mask

    # Same training, same scope, even for an unrelated goal. The adapter
    # never receives the test name, target, future menu or expected answer.
    db=SegmentStore()
    for case in training():
        if not play(case,db,arm='adaptive',learn=True).success:
            db.close()
            raise RuntimeError('Incomplete training')
    epoch=db.lease()
    scope=Scope(1,1,1)
    now=NOW+1
    db.db.execute('PRAGMA query_only=ON')

    def shape(req):
        if req.get('beeld') or req['gekozen_apps']!=['Atlas'] or req['actief']!='Atlas':return 0
        if not guard.plain(req) or any(x['type'] not in ('nav','back') for x in req['opties']):return 0
        return mask(tuple(BY_LABEL.get(x['label']) for x in req['opties'] if x['type']=='nav'))

    class Branch(guard.Chain):
        # Keep production dispatch checks on every real observation. The
        # branch adds exact full-menu matching and durable membership.
        def __init__(self,options,stage):
            source=options[0][1]
            super().__init__(source.tick,source.app,source.window,source.previous,
                             source.source,source.old_names,(),source.visited)
            self.options=options
            self.stage_index=stage

        def resolve(self,req,plan,progress,window):
            options,self.options=self.options,()
            current=shape(req)
            if current.bit_count()!=2:return None,None
            matches=[(path,normal) for path,normal in options if path.shapes[self.stage_index]==current]
            if len(matches)!=1:return None,None
            path,normal=matches[0]
            if not db.contains(scope,path,now,epoch):return None,None
            hit,tail=normal.resolve(req,plan,progress,window)
            return hit,Branch(((path,tail),),self.stage_index+1) if tail else None

    def wrap(parent):
        class Measured(parent):
            def structured(self,req,images,cancel,schema,effort='low'):
                self.selected=None
                offer=None
                props=schema['properties']
                if guard.FIELD in props and 'na_openen' in props and not images and not cancel():
                    key=shape(req)
                    if key:
                        offer=Offer.build(db.lookup(scope,key,now,epoch))
                if offer and offer.entries:
                    self.count('segment_offered')
                    props['na_openen']['enum'].extend(c for c in offer.choices() if c)
                    req=dict(req,menusegmenten=offer.mapping(),
                             vervolgstap='Bij een passend eerder pad kies de eerste knop nu, '
                                'zet na_openen op de code en vooruit op []. Anders kies zelf een stap.',
                             vooruit_instructie='Paden zijn voorwaardelijk, nooit bewijs. '
                                'Code + kort betekent alleen de eerste twee knoppen. '
                                'Kies de combinatie als beide alternatieven passen. '
                                'Controleer het eindscherm altijd zelf.')
                    if offer.combination():req['combinatie']=offer.combination()
                raw=super().structured(req,images,cancel,schema,effort)
                if offer and offer.entries:
                    obj=json.loads(raw)
                    code=obj.get('na_openen')
                    if (obj.get('action')=='choose' and obj.get(guard.FIELD)==[]
                            and isinstance(code,str) and code in offer.choices() and code):
                        self.selected=(offer,code)
                return raw

            def count(self,key):
                if self.chain_stats is not None:self.chain_stats[key]=self.chain_stats.get(key,0)+1

            def ask(self,request,images,cancel):
                self.selected=None
                try:
                    choice=super().ask(request,images,cancel)
                    if (not self.selected or self.ahead is not None or cancel() or images
                            or choice['action']!='choose' or self.chain_missed):return choice
                    offer,code=self.selected
                    current=request['opties'][choice['index']-1]
                    picked=offer.select(code,BY_LABEL.get(current['label']))
                    if not picked or current['type']!='nav':return choice
                    options=[]
                    for path in picked.paths:
                        if path.source!=shape(request) or not db.contains(scope,path,now,epoch):return choice
                        pairs=[dict(label=LABELS[path.actions[i]],marker=LABELS[path.markers[i-1]])
                               for i in range(1,picked.steps)]
                        chain=guard.Chain.stage(request,self.objectives,choice,pairs,self.chain_window)
                        if chain is None:return choice
                        options.append((path,chain))
                    self.ahead=Branch(tuple(options),1)
                    self.count('segment_chosen')
                    if len(options)>1:self.count('combined')
                    return choice
                finally:self.selected=None
        return Measured
    return db,wrap


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',required=True,action='store_true',help='Use real Codex quota for fictional observations')
    parser.add_argument('--source',required=True,type=Path,help='Trusted checkout of PR 10 (1e09387)')
    parser.add_argument('--repeats',type=int,choices=(1,2,3),default=2)
    parser.add_argument('--cases',nargs='+',choices=bench.CASES,default=['changed-target','books','travel','early'])
    args=parser.parse_args()
    db,wrap=adapter(args.source)
    rows=[]
    try:
        for i in range(args.repeats):
            for j,name in enumerate(args.cases):
                arms=[('control',None),('candidate',wrap)]
                if (i+j)%2:arms.reverse()
                for arm,factory in arms:
                    row=bench.one(bench.ROOT,name,i,wrap=factory)
                    row['arm']=arm
                    print(json.dumps(row),flush=True)
                    rows.append(row)
    finally:db.close()
    report=bench.summary(rows)
    print(json.dumps(report),flush=True)
    return int(not report['comparable'])


if __name__=='__main__':sys.exit(main())
