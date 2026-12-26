"""Re-check exact user-provided phrases. The model never learns page copy
outside the approved user goal through an accessibility label match."""
import json,secrets,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live
from live_progress import REJECTED
from live_route import conditions

def frame(label='Favorieten',goal='Open de knop Favorieten. Stop zodra je ‘Mijn lijst’ ziet.',**options):
    base=dict(tick=1,run=secrets.token_hex(16),goal=goal,mode='assist',vision=False,apps=['Reader'],
              current=0,instant=True,options=[dict(type='named',label=label)],seen=[label])
    return dict(base,**options)
def invalid(op):
    try:live.observation(op,[])
    except live.LiveError:return
    raise AssertionError('unsafe label accepted')
def result(name='choose',i=1):
    return dict(action=name,index=i,value='',x=0,y=0,answer='Ik kijk verder.')
class Server:
    def __init__(self):self.sent=[]
    def close(self):pass
    def ask(self,r,images,cancel):
        self.sent.append(r)
        if len(self.sent)==1:return live.decision(json.dumps(result()),r)
        return live.decision(json.dumps(result('ask',0)),r)
for bad in ['Niet genoemd','Favoriet','FAVORIETEN en meer']:
    invalid(frame(bad))
    invalid(frame(seen=[bad]))
for bad in [None,'Favorieten',{},[True],['Favorieten','FAVORIETEN'],['Favorieten']*7,['Mijn lijst\n']]:
    invalid(frame(seen=bad))
op=frame();b=live.Brain(Server)
assert b.step(op,[],lambda:False)['index']==1
assert b.server.sent[0]['nog_niet_zichtbaar']==['Mijn lijst']
nxt=dict(op,tick=2,options=[],last='Tik op ‘Favorieten’',seen=['Mijn lijst'])
a=b.step(nxt,[],lambda:False)
assert a['local'] and a['action']=='done' and len(b.server.sent)==1
b.close()
assert conditions(live.observation(frame('Mijn lijst'),[]))['opties'][0]['type']=='indicator'
for test in [dict(seen=[]),dict(seen=['Mijn']),dict(last=REJECTED),dict(last='Het scherm veranderde voordat ik de stap kon uitvoeren.')]:
    b.step(op,[],lambda:False)
    a=b.step(dict(nxt,**test),[],lambda:False)
    assert not a['local'] and a['action']=='ask'
    b.close()
for goal in ['Open Favorieten. Stop zodra je de knop Thema ziet.',
             'Open Favorieten en vertel wat je ziet. Stop zodra je Thema ziet.',
             'Open Favorieten en vergelijk de opties. Stop zodra je Thema ziet.']:
    op=frame(goal=goal)
    b.step(op,[],lambda:False)
    a=b.step(dict(op,tick=2,last='Tik op ‘Favorieten’',options=[],seen=['Thema']),[],lambda:False)
    assert not a['local']
    if 'knop' in goal:assert b.server.sent[-1]['nog_niet_zichtbaar']==['Thema']
    b.close()
op=frame()
b.step(op,[],lambda:False)
a=b.step(dict(op,tick=2,last=REJECTED),[],lambda:False)
r=b.server.sent[-1]
assert 'uitgevoerd' not in r and r['opties'][0]['type']=='zonder_effect' and r['bijsturen']
b.close()
print('User-named controls, headings, missing proof, rejected action and non-navigation questions OK')
