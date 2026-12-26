"""Replay identical and changed app surfaces. No real pixels or controls."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_progress import Progress,STALE
from live_brain import response_schema
def screen(label='Menu',last='',vision=True,terms=()):
    return dict(doel='Open Menu en zoek Kaart of Bibliotheek',modus='Bedienen',actief='Lezen',
        gekozen_apps=['Lezen'],beeld=vision,vorige_stap=last,zichtbaar=list(terms),
        opties=[dict(index=1,type='nav',label=label),dict(index=2,type='scroll',label='Omlaag'),
                dict(index=3,type='nav',label='Zoeken')])
def pick(s,r,i=1):
    s.remember(r,dict(action='choose',index=i,value=''))
def step(s,r,frame):
    s.observe(r,[frame] if frame else [])
    return s.describe(r)
s=Progress(screen())
first=screen();step(s,first,b'private frame a');pick(s,first,2)
same=screen(last='Scroll omlaag')
d=step(s,same,b'private frame a')
assert s.forbidden=={2} and 'bijsturen' in d
assert 2 not in response_schema(d)['properties']['index']['enum']
assert 'private frame' not in json.dumps(d)
same['opties'][0],same['opties'][1]=same['opties'][1],same['opties'][0]
for i,r in enumerate(same['opties'],1):r['index']=i
step(s,same,b'private frame a');assert s.forbidden=={1}
step(s,same,b'private frame b');assert not s.forbidden
s=Progress(screen())
r=screen();step(s,r,b'A')
for i in range(4):
    pick(s,r)
    new='Details' if i%2==0 else 'Menu'
    r=screen(new,'Tik op ‘'+r['opties'][0]['label']+'’')
    d=step(s,r,b'B' if new=='Details' else b'A')
    if i<3:assert not s.forbidden
assert s.forbidden=={1} and d['opties'][2]['type']=='nav'
s=Progress(screen())
r=screen();step(s,r,b'A');pick(s,r)
r=screen(last=STALE);d=step(s,r,b'A')
assert not s.forbidden and 'sinds_vorige_stap' not in d
s=Progress(screen())
r=screen(vision=False,terms=['Kaart']);step(s,r,None);pick(s,r,2)
r=screen(vision=False,terms=['Bibliotheek'],last='Scroll omlaag');d=step(s,r,None)
assert not s.forbidden
assert d['sinds_vorige_stap']=={'nu_zichtbaar':['Bibliotheek'],'niet_meer_zichtbaar':['Kaart']}
s=Progress(screen());r=screen();r['modus']='Meekijken'
assert step(s,r,b'A')==r and not s.last_frame
print('OK unchanged scroll, new content, shifted indices, exact screen loops, stale action, labels without images and watch isolation')
s=Progress(screen())
r=screen('Verhaal')
r['opties'][0].update(type='review',inhoud=True,rect=[31,54,500,700])
step(s,r,b'results');pick(s,r)
r['vorige_stap']='Tik op ‘Verhaal’'
data=step(s,r,b'results')
assert s.forbidden=={1} and 'Verhaal' not in json.dumps(s.trail)
assert 'browse' not in response_schema(data)['properties']['action']['enum']
assert 'tap' not in response_schema(data)['properties']['action']['enum']
step(s,r,b'other results')
assert not s.forbidden
print('OK unsuccessful list click suppressed until the page changes')

# Duplicate loop checks must use the exact same current signature, not sort
# the already validated 32 controls several times in one observation.
import live_progress as progress_module
from unittest.mock import patch
r=dict(doel='Onderzoek de opties',modus='Bedienen',gekozen_apps=['A'],actief='A',beeld=True,
       beurt=1,vorige_stap='',opties=[dict(index=i+1,type='nav',label='Kop '+str(i)) for i in range(32)])
p=progress_module.Progress(r)
key=progress_module.signature(r);p.failed[key,'nav','Kop 1']=None
with patch.object(p,'screen_signature',wraps=p.screen_signature) as calls:
    p.observe(r,[b'image'])
    assert calls.call_count==1 and p.forbidden=={2} and p.signature_value==key
    sorted_key=p.signature_value
    p.observe(r,[b'image'])
    assert calls.call_count==2 and p.signature_value is sorted_key and p.forbidden=={2}
    r['opties'][1]['label']='Nieuw'
    p.observe(r,[b'image'])
    assert p.signature_value!=sorted_key and p.signature_value==progress_module.signature(r) and not p.forbidden
print('OK | one fresh option signature for same-frame and failed-route checks')
