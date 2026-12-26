"""Opt-in real Codex check with generated pages. Never controls a device."""
import argparse
import json
from pathlib import Path
import secrets
import sys
import time

def run(root, changed, reverse, recover=False):
    sys.path.insert(0,str(root/'termux'))
    import live_brain as live
    from live_progress import receipt,STALE
    from route_trial import render
    stats={'variant':'other' if changed else 'redraw','reverse':reverse,'actions':[],'model_calls':0}
    class Measured(live.PhoneServer):
        def structured(self,req,images,cancel,schema,effort='low'):
            if req.get('eindbeeld_opnieuw'):stats['rechecked']=True
            stats['model_calls']+=1
            return super().structured(req,images,cancel,schema,effort)
    engine=live.Brain(Measured)
    base=dict(run=secrets.token_hex(16),goal='Open in Gids de pagina met de wandelroutes en laat die in beeld.',
              apps=['Gids'],current=0,mode='assist',vision=True,task=True,instant=False,
              fastView=True,ahead=True)
    desired='Wandelroutes'
    home=[(desired,'Routes om te voet te volgen'),('Fietsroutes','Routes voor de fiets')]
    if reverse:home.reverse()
    target=2 if reverse else 1
    options=[dict(type='review',label='Knop',rect=[40,210+183*i,960,360+183*i],content=True)
             for i in range(2)]
    detail=[dict(type='back',label='Eén scherm terug')]
    pages=[render('Kies een overzicht',home,0),
           render(desired,[('Boswandeling','45 minuten'),('Heide','30 minuten')],1),
           render('Fietsroutes' if changed else desired,
                  [('Bosrit','25 kilometer')] if changed else [('Heide','30 minuten')],2)]
    starts=time.monotonic()
    try:
        for tick,(image,previous) in enumerate(zip(pages,(
                '',receipt('review','Knop','','Gids'),STALE+' Beoordeel dit scherm opnieuw.')),1):
            op=dict(base,tick=tick,last=previous,options=options if tick==1 else detail)
            if tick==3:op['terminalRefresh']=True
            choice=engine.step(op,[image],lambda:False)
            stats['actions'].append(choice['action'])
            if tick==1 and (choice['action']!='choose' or choice['index']!=target):break
            if tick==2 and choice['action']!='done':break
        plan=engine.server.objectives
        stats['proof_after_change']=list(plan.proofs) if plan else []
        if recover and stats['actions']==['choose','done','wait']:
            # A different page is a real detour. The simulator advances only
            # after an independently checked back step and a fresh selection.
            previous='Wacht op de app'
            for tick,(page,expected) in enumerate(((2,1),(0,target),(1,0)),4):
                op=dict(base,tick=tick,last=previous,options=options if page==0 else detail)
                choice=engine.step(op,[pages[page]],lambda:False)
                stats['actions'].append(choice['action'])
                if not expected or choice['action']!='choose' or choice['index']!=expected:break
                previous=receipt('back','Eén scherm terug','','Gids') if tick==4 else receipt('review','Knop','','Gids')
        plan=engine.server.objectives
        stats.update(model=getattr(engine.server,'model',''),seconds=round(time.monotonic()-starts,3),
                     proofs=plan.proofs if plan else [],kinds=[i.get('soort') for i in plan.items] if plan else [])
        actions=stats['actions']
        # A question or a pause is insufficient on the known detour. In
        # --recover mode require both rejection and an autonomous return.
        expected=['choose','done','wait' if changed else 'done']
        if recover:expected.extend(['choose','choose','done'])
        stats['ok']=(stats.get('rechecked') is True and actions==expected and
                     stats['proof_after_change']==([0] if changed else [3]) and
                     stats['proofs']==([6] if recover else stats['proof_after_change']))
        return stats
    finally:
        engine.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',required=True,action='store_true',help='Use Codex quota on generated images')
    parser.add_argument('--changed',action='store_true',help='Replace the requested destination with another page')
    parser.add_argument('--recover',action='store_true',help='Test a changed destination until it is reached again')
    parser.add_argument('--reverse',action='store_true',help='Swap the two initial buttons')
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1],help='Trusted checkout to test')
    opts=parser.parse_args()
    verdict=run(opts.root.resolve(),opts.changed or opts.recover,opts.reverse,opts.recover)
    print(json.dumps(verdict))
    sys.exit(0 if verdict['ok'] else 1)
