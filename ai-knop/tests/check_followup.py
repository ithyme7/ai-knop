"""Synthetic local transition tests. No Android app, model or private content."""
import sys,time,statistics
from pathlib import Path
src=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(src/'.local/share/ai'))
from live_route import Followup,OPENED,CANON
import live_brain as live
def req(goal,apps=('Aster','Studio'),index=0,last='',nav=(),opts=(),**extra):
    options=[dict(type=t,label=s,index=i+1) for i,(t,s) in enumerate(
        [('nav',name) for name in nav]+list(opts))]
    result=dict(doel=goal,beeld=False,modus='Bedienen',gekozen_apps=list(apps),actief=apps[index],
        vorige_stap=last,opties=options)
    return dict(result,**extra)
total=0
def check(flag):
    global total
    total+=1
    assert flag,total
def start(goal,apps=('Aster','Studio')):
    return Followup.parse(req(goal,apps))
def via(goal,**extra):
    plan=start(goal)
    assert plan
    return plan.next(req(goal,**extra))
goal='Zodra je de knop Menu ziet, zoek in Studio naar muziek. Stop zodra je Info ziet.'
app=[('app','Studio')]
search=[('search','Zoeken in deze app')]
for bad in ['Zodra je de knop Menu ziet, zoek in Studio naar muziek en klik op een link.',
    'Zodra je de knop Menu ziet, zoek in Studio naar muziek en open Help.',
    'Zodra je de knop Menu ziet, zoek in Studio naar muziek; open belastingdienst.',
    'Zodra je de knop Menu ziet, zoek in Studio naar https://example.com.',
    'Als je Menu ziet, zoek in Studio naar 1234567890.',
    'Als Menu zichtbaar is, zoek in Studio naar pincode.',
    'Als Menu zichtbaar is, zoek in Studio naar muziek en daarna naar video.',
    'Wanneer je Menu ziet, zoek in EenAndereApp naar muziek.',
    'Wanneer je Menu ziet, zoek in Studio naar muziek, stuur daarna iets.',
    'Open Menu niet. Zodra je Menu ziet, zoek in Studio naar muziek.',
    'Zodra ik het zeg, zoek in Studio naar muziek.',
    'Zodra je Menu ziet, verzend een foto in Studio.',
    'Zodra Help zichtbaar is, ga in Studio naar Bevestigen.',
    'Zoek in Studio naar muziek. Stop zodra je Info ziet.']:
    check(start(bad) is None)
for extra in [dict(beeld=True),dict(modus='Meekijken'),dict(apps=['Aster','Studio','Studio']),dict(apps=['Aster'])]:
    check(Followup.parse(req(goal,**extra)) is None)
for extra in [dict(nav=[]),dict(nav=['Menu','Menu']),dict(nav=['Menu'],last='Geen zichtbare verandering'),dict(nav=['Menu'],index=1)]:
    check(via(goal,opts=app,**extra) is None)
check(via(goal,nav=['Menu'],opts=app+app) is None)
check(via('Open Bibliotheek. '+goal,nav=['Menu'],opts=app) is None)
heading='Vind eerst Menu in de Bibliotheek van Aster. '+goal
seen=dict(app='Aster',actie='nav',keuze='Bibliotheek',effect='uitgevoerd')
for trail,ok in [([],False),([seen],True),([dict(seen,app='Studio')],False),
    ([dict(seen,effect='geen verandering')],False),([dict(seen,keuze='Help')],False),
    ([seen,dict(seen,keuze='Meer opties')],False),([seen,dict(seen,actie='scroll')],True)]:
    p=start(heading)
    check(p is not None)
    value=p.next(req(heading,nav=['Menu'],last='Scroll omlaag',opts=app),trail)
    check((value is not None)==ok)
for bad in ['Vind eerst Help. '+goal,'Zoek eerst Menu in een andere app. '+goal,
            'Vind eerst Menu in de Bibliotheek van Studio. '+goal,'Open Help en kies Meer opties. '+goal]:
    check(start(bad) is None)
for here,last in [(1,''),(0,OPENED),(1,'Wacht op de app')]:
    p=start(goal)
    check(p.next(req(goal,nav=['Menu'],opts=app))['index']==2)
    check(p.next(req(goal,index=here,last=last,opts=search)) is None)
    check(p.next(req(goal,index=1,last=OPENED,opts=search)) is None)
for outcome in ['Ik zie de zoekterm alleen in een invoerveld.','Ik kan de zoekterm op dit scherm niet bevestigen.','']:
    p=start(goal)
    p.next(req(goal,nav=['Menu'],opts=app))
    p.next(req(goal,index=1,last=OPENED,opts=search))
    check(p.next(req(goal,index=1,last='Zoek ‘muziek’ in Studio '+outcome,nav=['Info'])) is None)
for i,button in enumerate(CANON):
    next_one=CANON[(i+7)%len(CANON)]
    end=CANON[(i+12)%len(CANON)]
    g=f'Wanneer {button} zichtbaar is, ga in Studio naar {next_one}. Stop als je {end} ziet.'
    p=start(g)
    check(p is not None)
    check(p.next(req(g,nav=[],opts=app)) is None)
    check(p.next(req(g,nav=[button],opts=app,last='Scroll omlaag'))['index']==2)
    check(p.next(req(g,index=1,nav=[next_one,button],last=OPENED))['index']==1)
    check(p.next(req(g,index=1,nav=[end],last=f'Tik op ‘{next_one}’'))['action']=='done')
g='Zoek op Aster naar de zon en stop zodra je Kaart en Details ziet.'
p=start(g,['Aster']);check(p is not None)
check(p.next(req(g,apps=['Aster'],opts=search))['value']=='de zon')
check(p.next(req(g,apps=['Aster'],last='Zoek ‘de zon’ in Aster De zoekterm staat op de pagina.',nav=['Kaart','Details']))['action']=='done')
class NoServer:
    def close(self):pass
    def ask(self,*args):raise AssertionError('unexpected model call')
def step(tick,opts,previous,index):
    return dict(run='8'*32,goal=goal,vision=False,mode='assist',apps=['Aster','Studio'],current=index,tick=tick,
        instant=True,last=previous,options=[dict(type=t,label=l) for t,l in opts])
def test():
    brain=live.Brain(NoServer)
    result=[]
    for n,(opts,last,index) in enumerate([([('nav','Menu')]+app,'',0),(search,OPENED,1),
        ([('nav','Info')],'Zoek ‘muziek’ in Studio De zoekterm staat op de pagina.',1)],1):
        output=brain.step(step(n,opts,last,index),[],lambda:False)
        check(output['local'])
        result.append((output['action'],output['index'],output['value']))
    check(result==[('choose',2,''),('choose',1,'muziek'),('done',0,'')])
    brain.close()
times=[]
for i in range(150):
    start_time=time.monotonic();test();times.append((time.monotonic()-start_time)*1000)
print('App transitions + literal terms + negative conditions OK',total,'checks. Local Python only, 3 decisions median %.3f ms, p95 %.3f ms'%(statistics.median(times),sorted(times)[142]))
