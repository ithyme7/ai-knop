"""Completion checks with limits in the brief, stale rows and misleading evidence.

The decision source is deliberately overconfident. These are local fixtures,
not measurements of a model or a pass rate on third-party websites.
"""
import itertools,sys,time
from check_completion import Trial,move,done,ask,home,empty,content,nav,goals,terms
from check_details import rows,back,wait
from live_route import OPENED
from live_progress import FIELD,PROOF,receipt
from live_supervisor import Task
from live_objectives import Objectives

limits=('. Wijzig geen instellingen.', ' zonder iets te veranderen.', ' en stuur geen bericht.',
        '. Doe geen aankopen.', ', maar log niet in.')
def matrix():
    count=premature=other=0
    start=time.monotonic()
    for (goal,term),limit,reverse in itertools.product(zip(goals,terms),limits,(False,True)):
        count+=1
        seq=[done(),move(2 if reverse else 1),done(),move(1,term),done(),done()]
        j=Trial(goal.rstrip('.?!')+limit,seq)
        try:
            j.step('wait',home[::-1] if reverse else home,OPENED)
            j.step('choose',home[::-1] if reverse else home,wait)
            j.step('wait',empty,receipt('nav','Zoeken','','Atlas'))
            j.step('choose',empty,wait)
            j.step('wait',[nav('Menu')],receipt('input','Leeg zoekveld',term,'Atlas')+' '+FIELD)
            j.step('done',[nav('Zoekresultaten')],wait+' '+PROOF[1])
            assert j.terminal and j.b.task.lookup_at==6
        except AssertionError as err:
            row=err.args[0] if err.args else None
            if isinstance(row,tuple) and row[0]=='wait' and row[1]['action']=='done':
                premature+=1
            else:
                other+=1
                if other==1:print('Unexpected',str(err)[:160])
        finally:j.b.close()
    print('Synthetic constrained journeys',count,'verified',count-premature-other,'premature',premature,
          'other',other,'ms',round((time.monotonic()-start)*1000,1),flush=True)
    return count,premature,other

def scopes():
    def task(goal):
        return Task(dict(doel=goal,gekozen_apps=['Atlas','Notities']))
    assert task('Zoek in Atlas naar water. Verwijder niets, wijzig geen instellingen.').search
    assert task('Verander geen voorkeur. Zoek in Atlas naar water.').search
    assert task('Verander niets en zoek in Atlas naar water.').search
    assert task('Zonder iets te kopen, zoek naar water.').search
    assert task('Zoek naar een meer en open het eerste resultaat. Sla niets op.').require_detail
    assert task('Open de detailpagina van het eerste artikel zonder het te delen.').require_detail
    assert task('Lees Atlas en noteer in Notities de namen. Stuur geen bericht.').writing
    assert task('Lees de titel en noteer in Notities de uitkomst zonder deze te verzenden.').writing
    assert task('Tik op Menu. Wijzig geen instellingen.').target=='menu'
    for goal in ['Zoek niet naar water.', 'Zoek geen berg op.', 'Zoek de foto niet op.',
                 'Zoek nooit naar water.', 'Als de lijst leeg is, zoek naar thee.',
                 'Zoek naar water als dat nodig is.', 'Als er niets staat, zoek in Atlas naar water. Stuur geen bericht.',
                 'Zoek de foto en het artikel niet op.', 'Zonder te zoeken zeg je wat je ziet.',
                 'Ik wil geen boeken opzoeken.', 'Ik wil niet dat je naar boeken gaat zoeken.',
                 'Zoek alleen naar thee indien nodig.', 'Lees dit. Zoek niets op.',
                 'Lees deze pagina, maar zoek niet verder.', 'Open Atlas zonder te zoeken.']:
        assert not task(goal).search,goal
    for goal in ['Open geen detailpagina.', 'Open het eerste resultaat niet.', 'Open alleen de detailpagina als die zichtbaar is.',
                 'Open het artikel en de detailpagina niet.', 'Zoek naar een meer en open geen detailpagina.',
                 'Zoek naar water. Open het eerste resultaat nooit.']:
        assert not task(goal).require_detail,goal
    for goal in ['Typ niets in Notities.', 'Lees de notitie zonder te schrijven.',
                 'Lees de bron en noteer niets in Notities.', 'Als het kan, typ in Notities de titel.',
                 'Noteer in Notities de datum niet.', 'Schrijf nooit een notitie.']:
        assert not task(goal).writing,goal
    assert not task('Schrijf in Notities een zin. Doe dat niet.').writing
    for reason in ('veiligheid','toegang','keuze'):
        question=ask(reason)
        if reason=='keuze':question['answer']='Welke kleur wil je gebruiken?'
        j=Trial('Zoek in Atlas naar regen. Verstuur geen bericht.',[question])
        assert j.step('ask',home,OPENED,canInspect=True)['reason']==reason
        j.b.close()
    print('OK • independently scoped restrictions, conditional and negative requests, human decisions')
def draft_scope():
    from live_brain import draft_goal
    for goal in ["Lees de tekst en noteer in Notities het resultaat. Verstuur geen bericht.",
                 "Schrijf in Notities een kort concept zonder het te verzenden.",
                 "Stuur niets. Maak een nieuwe notitie.",
                 "Vergelijk de prijzen en schrijf in Notities de laagste. Koop niets.",
                 "Lees de gegevens in Atlas en zet de uitkomst in Notities. Wijzig geen instellingen."]:
        assert draft_goal(goal),goal
    for goal in ["Noteer niets in Notities.",
                 "Schrijf geen notitie.",
                 "Schrijf in Notities de titel niet.",
                 "Maak geen notitie en stuur geen bericht.",
                 "Noteer de namen niet in Notities.",
                 "Lees de tekst en noteer niks in Notities.",
                 "Maak een nieuwe notitie. Typ niets.",
                 "Maak een nieuwe notitie en schrijf er niet in.",
                 "Maak een nieuwe notitie. Doe dat niet.",
                 "Open de app zonder iets te typen.",
                 "Lees de tekst en schrijf in Notities als het mag. Deel niets.",
                 "Stuur geen bericht en typ in Chat de tekst.",
                 "Verstuur geen bericht. Schrijf niet in Notities.",
                 "Wijzig geen instellingen en noteer geen tekst in Notities."]:
        assert not draft_goal(goal),goal
    print('OK • positive note requests and editing restrictions match Android vectors')
def traps():
    for vision in (False,True):
        for old in ([nav('Zoekresultaten')],content if vision else [nav('Menu')]):
            j=Trial('Zoek in Atlas naar wolken. Wijzig geen voorkeur.',[move(1,'wolken'),done(),done()],vision=vision)
            j.step('choose',empty)
            j.step('wait',old,receipt('input','Leeg zoekveld','wolken','Atlas')+' '+FIELD)
            assert not j.b.task.lookup_at and j.b.task.search_pending
            j.step('done',[nav('Zoekresultaten')],wait+' '+PROOF[1])
            j.b.close()
    j=Trial('Open de detailpagina van het eerste artikel. Stuur geen bericht.',[move(1),done(),done()],vision=True)
    j.step('choose',rows(['Maan']))
    j.step('wait',rows(['Maan']),receipt('review','Maan','','Atlas'))
    j.step('done',back,wait)
    j.b.close()
    j=Trial('Zoek naar golven. Open geen “Archief”.',[done(),done()])
    j.step('wait',home,OPENED,seen=['Archief'])
    j.step('done',[nav('Zoekresultaten')],wait+' '+PROOF[0])
    j.b.close()
    facts=Objectives();facts.typed=True
    facts.observe(dict(actief='Atlas',vorige_stap='Wacht op de app '+FIELD,beurt=1,
                       opties=[nav('Zoekresultaten')],beeld=True))
    facts.facts[1]['zoekactie']=1
    assert not facts.supports(dict(app='Atlas',soort='zoeken'),1)
    print('OK • old result list, query in field, excluded label, unchanged singleton and independent evidence checks')
if __name__=='__main__':
    outcome=matrix()
    if sys.argv[1:]==['--measure']:sys.exit(0)
    assert outcome==(120,0,0)
    scopes()
    draft_scope()
    traps()
