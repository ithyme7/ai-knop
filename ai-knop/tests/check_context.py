"""Spoken or typed follow-up. Previous text explains a reference, never
grants more app access or becomes a search term. --model uses synthetic UI."""
from pathlib import Path
import sys, json, secrets
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live

prior=dict(goal='Onder welk tabblad staan mijn tijdschriften?',answer='Dat is de Bibliotheek.')
base=dict(prior=prior,run=secrets.token_hex(16),tick=1,goal='Open die nu. Stop zodra je Collecties ziet.',
          vision=False,mode='assist',apps=['Leeszaal'],current=0,instant=True,
          options=[dict(label=k,type='nav') for k in ['Menu','Bibliotheek','Help']])
def deny(fn,*args):
    try:fn(*args)
    except live.LiveError:return
    raise AssertionError('unsafe previous exchange')
for wrong in ('',None,dict(prior,extras='extra'),dict(prior,answer='x'*241),
              dict(prior,goal='Oud\ndoel'),dict(goal='A'),dict(prior,goal='')):
    deny(live.observation,dict(base,prior=wrong),[])
r=live.observation(base,[])
assert r['doel']==base['goal'] and r['eerder']==dict(vraag=prior['goal'],antwoord=prior['answer'])
request=live.observation(dict(base,options=[dict(type='search',label='Zoeken in deze app')]),[])
proposal=dict(action='choose',index=1,value='tijdschriften',x=0,y=0,answer='Ik zoek.')
deny(live.decision,json.dumps(proposal),request)
del proposal['value']
class Fixture:
    def close(self):pass
    def ask(self,r,images,cancel):
        assert r['eerder']['antwoord']==prior['answer']
        return live.decision(json.dumps(dict(proposal,value='',index=2)),r)
for change in [dict(prior=dict(prior,answer='Een ander antwoord')),dict(apps=['Leeszaal','Atlas'])]:
    b=live.Brain(Fixture)
    assert b.step(base,[],lambda:False)['index']==2
    deny(b.step,dict(base,tick=2,**change),[],lambda:False)
    assert b.active is None and b.progress is None
b=live.Brain(Fixture)
assert b.step(base,[],lambda:False)['index']==2
assert b.step(dict(base,tick=2),[],lambda:True) is None
assert b.active is None and b.server is None
assert 'eerder' not in live.observation({k:v for k,v in base.items() if k!='prior'},[])
print('One reviewed exchange, immutable scope, current query only, cancellation OK')
if '--model' in sys.argv:
    brain=live.Brain()
    try:
        first=brain.step(base,[],lambda:False)
        assert first['action']=='choose' and first['index']==2 and not first['local'],first['action']
        end=brain.step(dict(base,tick=2,last='Tik op ‘Bibliotheek’',
                options=[dict(label=n,type='nav') for n in ('Home','Collecties','Help')]),[],lambda:False)
        assert end['action']=='done',end['action']
        print('Real model resolved the pronoun, selected Bibliotheek and finished on Collecties')
    finally:brain.close()
