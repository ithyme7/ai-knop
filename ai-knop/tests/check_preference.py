"""Scope and IPC invariants across optional, conditional app transitions."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_supervisor import status
from live_route import OPENED
from live_progress import NO_EFFECT,STALE
import live_ahead as ahead, live_brain as live
checked=0
def check(ok):
    global checked
    assert ok,checked
    checked+=1
effect='Wijzig geen instellingen, verstuur geen berichten en koop niets.'
base='Vraag mij of ik vijf of veertien minuten speling wil. Vergelijk West en Oost. Gebruik minstens de gekozen speling. Lees eerst de tabellen en tot slot de kaart.'
goal=base+' '+effect
answer='14 minuten graag'
question='Wil je vijf of veertien minuten speling?'
apps=['West','Oost']
req=dict(doel=goal,gekozen_apps=apps,harde_eisen=['speling >= 14 minuten'],
         antwoord_op_vraag={'vraag':question,'antwoord':answer})
def same(q,a,**kw):
    return ahead.same_preference(dict(req,antwoord_op_vraag={'vraag':q,'antwoord':a},**kw))
check(ahead.no_navigation_limit(req,False))
check(same(question,answer))
for a in ('14 min','14 minuten, graag','14 min aub','14 minuten graag!','14 minuten alsjeblieft'):
    check(same(question,a))
for a in ('5 minuten graag','14 uur','14 km','14 of 5 minuten','12 minuten graag',
          '14 minuten wijzigen','ja 14 minuten','14 minuten wacht','uit','Oost','West','later',
          'niet 14 minuten','14 min geen beelden','14 minuten + tik','14 minuten en'):
    check(not same(question,a))
for q in ('Wil je veertien of vijf minuten speling?', 'Hoeveel speling?', 'Kies vijf of twaalf minuten.','Veertien minuten?',
          'Kies vijf of veertien uur speling.', 'Wil je vijf of veertien minuten?', '5 of 14 minuten speling en 2 of 6 uur?'):
    check(not same(q,answer))
for data in [dict(harde_eisen=[]),dict(harde_eisen=['speling <= 14 minuten']),dict(eerdere_keuzes=[{}]),
             dict(doel=goal.replace('veertien','vijftien')),dict(doel=goal.replace('minuten','gram')),
             dict(doel=goal.replace('de gekozen speling','dertien minuten speling'))]:
    check(not same(question,answer,**data))
for constraint in ('Wacht met de kaart.','Open geen menu.','Navigeer niet.','Klik nergens op en wijzig geen instellingen.',
        'Open alleen West.', 'Verwijder niets voor je West controleert.', 'Als het kan lees Oost.',
        'Wijzig geen instellingen voordat je tot de kaart komt.', 'Stop bij de kaart.',
        'Lees niet verder.', 'Vermijd het menu.', 'Zonder te tikken.', 'Open geen andere app.',
        'Verstuur geen bericht tot de kaart verschijnt.', 'Controleer het startscherm.',
        'Sluit niets.', 'Verwijder niets als je de kaart ziet.', 'Tik niet op een kaart.',
        'Schrijf in Notities een nieuwe notitie.', 'Blijf wachten tot de app reageert.'):
    check(not ahead.no_navigation_limit(dict(doel=goal+' '+constraint),False))
for part in (effect,'Verwijder niets.','Deel niets.','Doe geen aankopen.','Stuur geen berichten.',
             'Wijzig geen permanente instellingen.','Koop niets en betaal niets.'):
    check(ahead.no_navigation_limit(dict(doel=base+' '+part),False))

class Script(live.PhoneServer):
    def ask(self,r,images,cancel):
        if r['beurt']==1:return status('ask',question,'keuze')
        return super().ask(r,images,cancel)
    def structured(self,r,images,cancel,schema,effort='low'):
        check(r['doel']==self.goal)
        check('speling >= 14 minuten' in r['harde_eisen'])
        output=dict(action='choose',index=2,x=0,y=0,answer='Volgende bron',bewijs=[2,0])
        if 'doelen' in schema['properties']:
            output['doelen']=[dict(resultaat='Lees '+a,app=a,soort='lezen') for a in apps]
            output['eindplek']=''
        if 'na_openen' in schema['properties']:output['na_openen']='enige ingang' if r['beurt']==2 else ''
        if r['beurt']>2:output.update(action='wait',index=0,answer='Controleren')
        return json.dumps(output)
def nav(title):return dict(type='nav',label=title)
def app(name):return dict(type='app',label=name)
def trial(ok,suffix='',changed=False,stop=False,**kw):
    b=live.Brain(Script)
    g=goal+suffix
    Script.goal=g
    active=dict(run='6'*32,goal=g,mode='assist',vision=True,fastView=True,task=True,apps=apps,ahead=True)
    first=dict(active,current=0,options=[nav('Menu'),app('Oost')])
    try:
        check(b.step(dict(first,tick=1,last=''),[b'1'],lambda:False)['action']=='ask')
        r=b.step(dict(first,tick=2,last='Antwoord gegeven.',clarify=answer),[b'1'],lambda:False)
        check(r['action']=='choose' and r['index']==2)
        if changed:b.task.answer='5 minuten'
        after=dict(active,tick=3,last=OPENED,current=1,options=[nav('Kaart'),app('West')])
        after.update(kw)
        result=b.step(after,[b'2'],lambda:stop)
        if stop:
            check(result is None and b.server is None)
        else:
            check(result['local']==ok)
            check(result['action']==('choose' if ok else 'wait'))
            if ok:check(result['index']==1)
    finally:b.close()
trial(True);trial(False,' Open geen kaart.');trial(False,changed=True);trial(False,stop=True)
for change in [dict(last=STALE),dict(last=NO_EFFECT),dict(last=''),dict(current=0),dict(fastView=False),
               dict(loading=True),dict(options=[nav('Kaart')]*2+[app('West')]),
               dict(options=[nav('Instellingen'),app('West')]),dict(options=[nav('Home'),nav('Kaart'),app('West')])]:
    trial(False,**change)
print('Question and prediction •',checked,'checks, normalized units and choices, goal kept verbatim, conditional scope and STOP')


# No app or model can supply the question. It is an optional shortcut
# for a leading user-authored question whose one unresolved bound is used.
from live_supervisor import Task
goal=goal.replace('Vraag mij of','Vraag mij eerst of')
def initial(g,**changes):
    req=dict(doel=g,gekozen_apps=apps,beurt=1,actief='West',modus='Bedienen',vorige_stap='')
    req.update(changes)
    return ahead.first_choice(req,Task(req))
check(initial(goal)==question)
for noun,unit,a,b in [('wachttijd','minuten','drie','twaalf'),('massa','gram','34','85'),
                     ('afstand','km','vier','zes'),('hoogte','cm','152','173')]:
    g=goal.replace('speling',noun).replace('minuten',unit).replace('vijf',a).replace('veertien',b)
    check(initial(g)=='Wil je '+a+' of '+b+' '+unit+' '+noun+'?')
for changed in [goal.replace('eerst','later'),goal.replace('veertien','vijf'),goal.replace('vijf','nee'),
                goal.replace('vijf','5 km'),goal.replace('vijf','10000'),goal.replace('speling wil','tijd wil'),
                goal.replace('gekozen speling','opgegeven hoogte'),goal.replace('minstens','ongeveer'),
                goal.replace('vijf','tijd of vijf'),goal.replace(' of ',' en '),goal.replace('wil','wil bij die rit'),
                goal+' Nog eens vijf of zes minuten.', 'In een voorbeeld. '+goal]:
    check(initial(changed) is None)
for flag in (dict(beurt=2),dict(modus='Meekijken'),dict(eerder={'tekst':'nee'}),dict(vorige_stap='Klaar')):
    check(initial(goal,**flag) is None)
# A genuine timeout before the first model response should not swallow
# the user's choice. A replacement model must see the exact clarification.
class Timeout(live.PhoneServer):
    calls=0
    def ask(self,r,images,cancel):
        type(self).calls+=1
        check(r['doel']==goal and r['antwoord_op_vraag']['antwoord']==answer)
        check('speling >= 14 minuten' in r['harde_eisen'])
        if type(self).calls==1:raise live.TemporaryFailure()
        return dict(action='choose',index=1,answer='Verder',x=0,y=0,value='')
def awake():
    b=live.Brain(Timeout)
    p=dict(run='4'*32,goal=goal,mode='assist',vision=True,fastView=True,task=True,
           apps=apps,ahead=True,current=0,options=[nav('Menu'),app('Oost')])
    try:
        x=b.step(dict(p,tick=1,last=''),[b'1'],lambda:False)
        check(x['local'] and x['action']=='ask' and x['reason']=='keuze' and x['answer']==question)
        check('vensterbeeld' not in b.server.observed.facts[1] and not Timeout.calls)
        x=b.step(dict(p,tick=2,last='Antwoord gegeven.',clarify=answer),[b'2'],lambda:False)
        check(x['action']=='wait' and x['reason']=='verbinding')
        x=b.step(dict(p,tick=3,last='Wacht op de app'),[b'3'],lambda:False)
        check(not x['local'] and x['action']=='choose' and x['index']==1)
    finally:b.close()
awake()
print('First question •',checked,'checks including an outage before first inference, typed answer kept')

