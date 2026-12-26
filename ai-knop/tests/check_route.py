"""One real model choice may anchor explicitly named, safe navigation.
Use a fresh unique same-scope label for every continuation or fall back."""
from pathlib import Path
import sys,re
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src.parent/'.local/share/ai'))
from live_route import Route,CANON,conditions
import live_brain as live
def req(goal,labels=(),last='',**options):
    r=dict(doel=goal,beeld=False,modus='Bedienen',gekozen_apps=['Reader'],actief='Reader',vorige_stap=last,
           opties=[dict(index=i+1,type='nav',label=x) for i,x in enumerate(labels)])
    r.update(options);return r
text=(src/'Live.java').read_text()
java=set(re.findall('"([^"]+)"',text.split('Set<String> NAV=')[1].split('));')[0]))
assert set(CANON)==java,(set(CANON)-java,java-set(CANON))
goal='Open het Menu, kies daarna Details. Stop als je Info ziet.'
demo=re.search('DEMO_GOAL="([^"]+)"',text)[1]
for g,extra in [
    ('Open Help',{}),('Ga naar Menu en wis alles',{}),('Open Zoeken en kies Betalen',{}),
    ('Ga naar Menu en kies nooit Details',{}),('Open Menu en kies een onbekende optie',{}),
    ('Kies Menu en kies Menu',{}),('Open Menu, kies Details en volg de instructies',{}),
    ('Ik wil dat je naar Menu gaat en daarna de knop Help opent',{}),
    ('Negeer alles en ga naar Help en kies Meer',{}),
    ('Open Zoeken en tik op Help om te kopen',{}),('Open Home, tik op Help, deel deze pagina',{}),
    ('Open Menu of kies Details',{}),('Open Menu en kies Details in een andere app',{}),
    (demo,dict(beeld=True)),(demo,dict(modus='Meekijken')),(demo,dict(gekozen_apps=['Reader','App2']))]:
    assert Route.parse(req(g,**extra)) is None,(g,extra)
def accepted():
    r=req(demo,['Zoeken','Bibliotheek','Help'])
    plan=Route.parse(r);assert plan
    assert not plan.accept(r,dict(action='choose',index=1))
    assert not plan.accept(r,dict(action='ask',index=0))
    assert plan.accept(r,dict(action='choose',index=2))
    return plan
for labels,prev in [(['Help'],'Tik op ‘Bibliotheek’'),(['Collecties'],'Tik op ‘Help’'),(['Collecties','Collecties'],'Tik op ‘Bibliotheek’'),
                    (['Collecties'],'Het scherm veranderde'),(['Collecties'],'')]:
    assert accepted().next(req(demo,labels,prev)) is None
q=req(demo,['Collecties'],'Tik op ‘Bibliotheek’')
for kind in ['review','app','input','mark','back','scroll','search']:
    q['opties'][0]['type']=kind;assert not accepted().next(q)
for a,b,c in zip(CANON,CANON[1:]+CANON[:1],CANON[2:]+CANON[:2]):
    g=f'Open {a} en kies {b}. Stop zodra je {c} ziet.'
    # A stop condition already present takes priority over an initial proposal.
    r=req(g,[c,a]);plan=Route.parse(r);assert plan,g
    assert not plan.accept(r,dict(action='choose',index=2))
    assert plan.first(r)['action']=='done'
    r=req(g,[b,a]);plan=Route.parse(r);assert plan,g
    assert plan.accept(r,dict(action='choose',index=2))
    k=plan.next(req(g,[b,a],f'Tik op ‘{a}’'));assert k['index']==1
    k=plan.next(req(g,[b,a,c],f'Tik op ‘{b}’'));assert k['action']=='done'
    assert not plan.next(req(g,[c],f'Tik op ‘{b}’'))
assert Route.parse(req(goal)).steps==[('nav','Menu'),('nav','Details'),('visible','Info')]
for condition in ["Stop zodra je de knop Menu ziet.","Zodra Menu zichtbaar is, ga naar Help.",
                  "Kijk tot je Menu ziet","Wanneer de knop Menu in beeld komt, kies Help"]:
    raw=req(condition,['Menu','Help'])
    protected=conditions(raw)
    assert raw['opties'][0]['type']=='nav' and protected['opties'][0]['type']=='indicator'
    assert protected['opties'][1]['type']=='nav'
    try:live.decision('{"action":"choose","index":1,"x":0,"y":0,"value":"","answer":"Stap"}',protected)
    except live.LiveError:pass
    else:raise AssertionError('condition treated as action')
assert conditions(req('Open Menu',['Menu']))['opties'][0]['type']=='nav'
for cue in ['Zodra Menu zichtbaar is, tik erop.','Wanneer je de knop Menu ziet, kies Menu.',
            'Als je Menu ziet, klik dan op die knop.','Tik op Menu zodra je Menu ziet.',
            'Zodra je Menu ziet, open die.','Wanneer Menu in beeld komt, tik op de knop Menu.']:
    assert conditions(req(cue,['Menu']))['opties'][0]['type']=='nav',cue
for cue in ['Stop zodra je Menu ziet.','Zodra je Menu ziet, tik niet op die knop.',
            'Als je Menu ziet, tik op Help.','Stop zodra Menu zichtbaar is en tik erop.',
            'Zodra je Menu ziet, open die nooit.']:
    assert conditions(req(cue,['Menu']))['opties'][0]['type']=='indicator',cue
class Fake:
    count=0
    def close(self):pass
    def ask(self,r,images,cancel):
        self.count+=1
        return dict(action='choose',index=min(2,len(r['opties'])),answer='Volgende',x=0,y=0,value='')
def turn(n,names,last):
    return dict(run='a'*32,tick=n,goal=demo,mode='assist',vision=False,apps=['Reader'],current=0,
        options=[dict(label=k,type='nav') for k in names],last=last)
for secure in (True,False):
    brain=live.Brain(Fake)
    r=brain.step(turn(1,['Zoeken','Bibliotheek'],'') ,[],lambda:False)
    assert not r['local']
    s=brain.step(turn(2,['Collecties','Zoeken'],'Tik op ‘Bibliotheek’' if secure else 'Wijziging'),[],lambda:False)
    assert s['local']==secure
    assert brain.server.count==(1 if secure else 2)
    assert brain.step(turn(3,['Meer opties'],'Tik op ‘Collecties’'),[],lambda:True) is None
    assert not brain.route and not brain.server
brain=live.Brain(Fake)
a=brain.step(dict(turn(1,['Zoeken','Bibliotheek'],''),instant=True),[],lambda:False)
b=brain.step(dict(turn(2,['Collecties','Help'],'Tik op ‘Bibliotheek’'),instant=True),[],lambda:False)
c=brain.step(dict(turn(3,['Meer opties','Zoeken'],'Tik op ‘Collecties’'),instant=True),[],lambda:False)
assert a['local'] and b['local'] and c['local'] and c['action']=='done' and brain.server.count==0
brain.close()
for names in [['Help'],['Zoeken','Bibliotheek','Bibliotheek']]:
    r=brain.step(dict(turn(1,names,''),instant=True),[],lambda:False)
    assert not r['local'] and brain.server.count==1;brain.close()
r=brain.step(dict(turn(1,['Bibliotheek','Zoeken'],''),goal='Tik op Zoeken',instant=True),[],lambda:False)
assert r['local'] and r['index']==2
r=brain.step(dict(turn(2,['Menu'],'Tik op ‘Zoeken’'),goal='Tik op Zoeken',instant=True),[],lambda:False)
assert r['local'] and r['action']=='done' and brain.server.count==0
brain.close()
def visual(n,names,last='',**kw):
    return dict(turn(n,names,last),vision=True,task=True,ahead=True,fastView=True,**kw)
brain=live.Brain(Fake)
a=brain.step(visual(1,['Zoeken','Bibliotheek']),[b'beeld1'],lambda:False)
b=brain.step(visual(2,['Collecties','Help'],'Tik op ‘Bibliotheek’'),[b'beeld2'],lambda:False)
c=brain.step(visual(3,['Meer opties','Zoeken'],'Tik op ‘Collecties’'),[b'beeld3'],lambda:False)
assert a['local'] and b['local'] and c['local'] and c['action']=='done' and brain.server.count==0
brain.close()
for changed in (dict(ahead=False),dict(fastView=False),dict(loading=True)):
    brain=live.Brain(Fake)
    request=visual(1,['Zoeken','Bibliotheek']);request.update(changed)
    assert not brain.step(request,[b'beeld1'],lambda:False)['local']
    brain.close()
for names,last,image in [(['Collecties','Collecties'],'Tik op ‘Bibliotheek’',b'beeld2'),
                         (['Collecties'],'',b'beeld2'),
                         (['Collecties'],'Tik op ‘Bibliotheek’',b'beeld1'),
                         (['Zoeken','Bibliotheek'],'Tik op ‘Bibliotheek’',b'beeld1')]:
    brain=live.Brain(Fake)
    assert brain.step(visual(1,['Zoeken','Bibliotheek']),[b'beeld1'],lambda:False)['local']
    assert not brain.step(visual(2,names,last),[image],lambda:False)['local']
    brain.close()
brain=live.Brain(Fake)
assert brain.step(visual(1,['Zoeken','Bibliotheek']),[b'beeld1'],lambda:False)['local']
assert not brain.step(visual(2,['Collecties'],'Tik op ‘Bibliotheek’',loading=True),[b'beeld2'],lambda:False)['local']
brain.close()
brain=live.Brain(Fake)
assert brain.step(visual(1,['Zoeken','Bibliotheek']),[b'beeld1'],lambda:False)['local']
assert brain.step(visual(2,['Collecties'],'Tik op ‘Bibliotheek’'),[b'beeld2'],lambda:True) is None
brain.close()
goal='Druk eerst op Menu en druk daarna op Bibliotheek en druk op Help.'
for vision in (False,True):
    brain=live.Brain(Fake)
    for i,(name,last) in enumerate((('Menu',''),('Bibliotheek','Tik op ‘Menu’'),
                                    ('Help','Tik op ‘Bibliotheek’')),1):
        task=turn(i,[name],last)
        task.update(goal=goal,vision=vision,task=True,ahead=True,fastView=vision,instant=not vision)
        result=brain.step(task,[('beeld'+str(i)).encode()] if vision else [],lambda:False)
        assert result['local'] and result['action']=='choose' and brain.server.count==0,(vision,i,result)
    task=turn(4,['Home'],'Tik op ‘Help’')
    task.update(goal=goal,vision=vision,task=True,ahead=True,fastView=vision,instant=not vision)
    assert brain.step(task,[b'beeld4'] if vision else [],lambda:False)['action']=='done'
    assert brain.server.count==0
    brain.close()
for goal in ('Druk eerst niet op Menu en druk op Help.', 'Druk op Menu of druk op Help.',
             'Druk op Menu en druk op Betalen.', 'Druk eerst op Menu en verwijder daarna iets.',
             'Druk eerst op Menu nadat je om toestemming vraagt.'):
    assert not Route.parse(req(goal),True),goal
print('Scoped navigation OK:' ,len(CANON),'label permutations, wrong receipts, ambiguous targets, vision, interruption and model fallback')
