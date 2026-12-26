"""Conditional navigation is single-use, scoped and never a blind tap."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import live_brain as live,live_ahead as ahead
from live_progress import receipt,STALE,NO_EFFECT
goal='Vergelijk de schermen van Bron en Atlas en geef de overeenkomst als antwoord.'
def nav(s):return dict(type='nav',label=s)
def op(tick=1,**extra):
    return dict(dict(run='c'*32,tick=tick,mode='assist',instant=True,ahead=True,vision=False,goal=goal,
                     apps=['Bron','Atlas'],current=0,last='',options=[nav('Menu'),nav('Zoeken')],seen=[]),**extra)
def screen(**params):
    return op(2,**dict(dict(options=[nav('Home'),nav('Bibliotheek')],last=receipt('nav','Menu','','Bron')),**params))
class Predict(live.Server):
    def __init__(self):
        super().__init__();self.calls=0
    def structured(self,data,imgs,cancel,form,effort='low'):
        self.calls+=1
        if self.calls==1:
            reply=dict(doelen=[dict(app=x,resultaat='Controleer '+x) for x in data['gekozen_apps']],
                       eindplek='',bewijs=[0,0],action='choose',index=1,answer='Open het menu.')
        else:reply=dict(bewijs=[0,0],action='ask',index=0,answer='Controleer de volgende stap.')
        if 'na_openen' in form['required']:reply['na_openen']='Bibliotheek' if self.calls==1 else ''
        if 'value' in form['required']:reply['value']=''
        return json.dumps(reply)
def begin(**kwargs):
    b=live.Brain(Predict);a=b.step(op(**kwargs),[],lambda:False)
    assert a['action']=='choose' and not a['local']
    return b
b=begin()
assert b.server.ahead
nextstep=b.step(screen(),[],lambda:False)
assert nextstep['local'] and nextstep['index']==2 and b.server.calls==1
assert b.server.ahead is None
a=b.step(op(3,last=receipt('nav','Bibliotheek','','Bron')),[],lambda:False)
assert a['action']=='ask' and not a['local'] and b.server.calls==2
b.close()
for changed in [dict(current=1),dict(last=STALE),dict(last=NO_EFFECT),dict(last=''),dict(ahead=False),
                dict(options=[nav('Bibliotheek'),nav('Bibliotheek')]),dict(options=[nav('Help')]),
                dict(options=[dict(type='app',label='Bibliotheek')]),dict(seen=['Bron']),
                dict(options=[nav('Bibliotheek'),dict(type='input',label='Zoeken')])]:
    b=begin();a=b.step(screen(**changed),[],lambda:False)
    assert not a['local'] and a['action']=='ask' and b.server.ahead is None,changed
    b.close()
for config in [dict(ahead=False),dict(instant=False),dict(goal=goal+' Stop zodra je Bibliotheek ziet.'),
               dict(goal=goal+' Wacht als er een melding komt.'),
               dict(options=[nav('Menu'),nav('Bibliotheek')])]:
    b=begin(**config);assert not b.server.ahead,config
    b.close()
b=begin();s=b.server
assert b.step(screen(),[],lambda:True)==None and s.ahead is None and b.server is None
assert not set(('Instellingen','Week','Vandaag','Zoeken','Nieuwe notitie','Verzenden'))&set(ahead.PAGES)
print('OK one conditional navigation, fresh index, duplicates, failed tap, focus, changed scope, STOP, calm and conditions')
def alt(names,last=None):
    prev=live.observation(op(options=[nav('Details'),nav('Menu'),nav('Home')]),[])
    track=live.Progress(prev);track.observe(prev)
    track.remember(prev,dict(action='choose',index=1,value=''))
    old=dict(prev,beurt=2,vorige_stap=NO_EFFECT)
    track.observe(old)
    assert track.describe(old)['opties'][0]['type']=='zonder_effect'
    track.remember(old,dict(action='choose',index=2,value=''))
    fresh=live.observation(op(3,last=last or receipt('nav','Menu','','Bron'),options=[nav(n) for n in names]),[])
    track.observe(fresh)
    return track.describe(fresh)
assert alt(['Info','Details'])['andere_ingang']==[2]
assert 'andere_ingang' not in alt(['Info','Details'],STALE)
assert 'andere_ingang' not in alt(['Info','Details','Details'])
assert 'andere_ingang' not in alt(['Menu','Home','Details','Info'])
same=alt(['Menu','Home','Details'])
assert same['opties'][2]['type']=='zonder_effect' and 'andere_ingang' not in same
print('OK alternative menu label, distinct options, reordering, stale, duplicate')
