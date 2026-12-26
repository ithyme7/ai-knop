"""Conditional within-app navigation over real Brain and generated screen records."""
import sys,json,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import FIELD,PROOF,STALE,REJECTED,NO_EFFECT,receipt
def nav(label):return dict(type='nav',label=label)
class Lead(live.PhoneServer):
    def structured(self,req,images,cancel,schema,effort='low'):
        d=dict(action='choose',index=1,x=0,y=0,answer='Volgende pagina',bewijs=[0])
        if 'doelen' in schema['properties']:
            d['doelen']=[dict(resultaat='Controleer Reader',app='Reader',soort='lezen')]
            d['eindplek']=''
        if 'na_openen' in schema['properties']:d['na_openen']='Bibliotheek' if req['beurt']==1 else ''
        if 'value' in schema['properties']:d['value']='wind' if req['beurt']==1 else ''
        if req['beurt']>1:d.update(action='wait',index=0,answer='Even controleren')
        return json.dumps(d)
times=[]
def trial(local=True,source='nav',extra=False,image=b'2',suffix='',cancel=False,**changes):
    b=live.Brain(Lead)
    base=dict(run='6'*32,goal='Zoek wind in Reader en vergelijk de boeken uit de Bibliotheek met elkaar.'+suffix,
              mode='assist',current=0,vision=True,fastView=True,task=True,apps=['Reader'],ahead=True)
    label={'nav':'Menu','input':'Leeg zoekveld','search':'Zoeken in deze app'}[source]
    try:
        opts=[dict(type=source,label=label)]
        if extra:opts.append(nav('Library'))
        a=b.step(dict(base,tick=1,last='',options=opts),[b'1'],lambda:False)
        assert not a['local'] and a['action']=='choose' and a['index']==1,a
        last=receipt(source,label,'wind','Reader')+(' '+PROOF[0] if source!='nav' else '')
        op=dict(base,tick=2,last=last,options=[nav('Kaart'),nav('Bibliotheek')])
        before=time.monotonic_ns()
        a=b.step(dict(op,**changes),[image],lambda:cancel)
        if cancel:
            assert a is None and b.server is None
            return
        assert a['local']==local,(source,changes,a,b.progress.trail,b.progress.change)
        if local:
            times.append((time.monotonic_ns()-before)/1e6)
            assert a['action']=='choose' and a['index']==2
        assert b.server.ahead is None
    finally:b.close()
trial()
trial(options=[nav('Home'),nav('Library')])
for kind in ('input','search'):trial(source=kind)
for last in (STALE,NO_EFFECT,'',REJECTED,'Tik op ‘Help’'):trial(False,last=last)
trial(False,source='input',last=receipt('input','Leeg zoekveld','wind','Reader')+' '+FIELD)
trial(False,extra=True)
trial(False,cancel=True)
trial(False,image=b'1')
trial(False,fastView=False)
trial(False,ahead=False)
trial(False,loading=True)
trial(False,suffix=' Wacht als er een melding komt.')
for opts in ([nav('Bibliotheek'),nav('Library')],[nav('Bibliotheek'),nav('Bibliotheek')],[nav('Info')],
    [nav('Bibliotheek'),dict(type='input',label='Leeg zoekveld')],[dict(type='review',label='Bibliotheek')],
    [nav('Bibliotheek'),dict(type='review',label='Een boek')]):
    trial(False,options=opts)
for i in range(100):trial()
print('Visual forecast OK • 104 local choices, 19 invalidations including STOP, stale, translation conflict and changed scope')
print('Synthetic local Brain p50 %.3f ms, p95 %.3f ms, maximum %.3f ms'%(statistics.median(times),sorted(times)[98],max(times)))
