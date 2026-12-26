"""Task-scoped progress and recovery. No Android execution or storage.

An Android receipt or observation can establish a fact. Model messages alone
cannot advance the run, expand access or turn a failed attempt into a result.
"""
import re
from live_progress import FIELD,UNKNOWN,PROOF,REJECTED,STALE,NO_EFFECT
from live_route import norm
from live_limits import Limits
from live_evidence import search_apps,search_terms

LOOK=re.compile(r"\b(?:wijs|aanwijzen|waar zit|waar kan ik|markeer|laat zien waar)\b")
COMPARE=re.compile(r"\b(?:vergelijk|overeenkomst(?:en)?|verschil(?:len)?|in (?:alle|beide)|per app|elk van)\b")
WRITE=re.compile(r"(?:^|(?:en|daarna|vervolgens|dan|[.,!?]) )(?:schrijf|typ|type|vul in|noteer|maak (?:in (?:de app )?(?:samsung )?(?:notes|notities) )?(?:een )?(?:nieuwe )?notitie|zet\b.{0,110}?\bin (?:de app )?(?:samsung )?(?:notes|notities))\b")
READ_FIRST=re.compile(r"^(?:(?:kun|kan|wil) je (?:eerst )?|eerst )?(?:lees|zoek|vind|bekijk|vergelijk|controleer|raadpleeg|open|ga naar|kijk in|haal|pak|vat)\b|\b(?:dit scherm|deze (?:pagina|app|lijst)|het huidige scherm|op (?:mijn|m[’']?n) scherm)\b")
CLICK_EN=re.compile(r'^(?:please )?(?:click|tap|press) (?:on )?(?:the )?(?:button |tab )?([^.,?!]{1,56})[.! ]*$')
CLICK=re.compile(r'^(?:(?:kun|kan|wil) je )?(?:klik|druk|tik) op (?:de |het )?(?:knop |tabblad )?([^.,?!]{1,56})[.! ]*$')
DETAIL=re.compile(r'\b(?:open|bekijk|toon)\b[^.,!?]{0,88}\b(?:detail(?:pagina|scherm|weergave)|(?:eerste|tweede|derde|laatste|beste|juiste|bovenste|passende) (?:zoek)?(?:resultaat|artikel|item|video|foto|afbeelding))\b')
FIRST=re.compile(r"^(?:(?:kun je|kan je|wil je) )?(?:tik|druk|klik|veeg|swipe|scroll|blader|ga naar|navigeer naar|kies|zoek in|zoek naar)\b")
END=re.compile(r"\b(?:eindig(?: daarna)? in|laat (?:ten slotte )?|keer (?:daarna )?terug naar|ga (?:daarna )?terug naar)\s*(.+?)(?: open)?[.! ]*$")
BLOCKERS=('veiligheid','toegang','keuze')
SEARCH_EN=re.compile(r'^(?:please |could you |can you )?(?:search(?: in| for)?|find|look up)\s+(?!(?:the )?(?:button|search field|search bar)\b)')
SEARCH=re.compile(r"(?:^|(?:en|dan|daarna|vervolgens|je|jij|[.,!?])\s+)(?:zoek|vind)\s+(?!(?:de |het )?(?:knop|zoekbalk|zoekveld|zoekfunctie)\b)")
INF_LINK=re.compile(r"\b(?:opzoeken|terugvinden)\b|\b(?:wil|kan|kun|zou) (?:je|jij)\b.*\b(?:zoeken|vinden)\b")
ENTRY={'zoek','zoeken','search','zoekopdracht','zoekbalk','zoekveld','startpagina','home'}
HANDOFF=re.compile(r"(?:\bnu ben jij aan zet\b|\b(?:jij|je) (?:moet|kunt|kan) (?:nu )?zelf (?:tikken|klikken|typen|scrollen|zoeken|navigeren)\b|^(?:tik|klik|veeg|scroll|typ) (?:zelf |nu )?(?:op |omhoog|omlaag|de zoekterm))")
# Identify required *evidence* only. Never feed this reduced text to the
# planner, execution layer, app policy, argument validators or a model. A
# restriction on a separate action must not exempt the requested outcome.
NEGATION=re.compile(r'\b(?:niet|geen|nooit|niets|niks|zonder|vermijd)\b')
CONDITION=re.compile(r'\b(?:als(?! (?:antwoord|resultaat)\b)|tenzij|indien|mits|zolang)\b')
SENTENCE=re.compile(r'[.!?;](?: +|$)')
CLAUSE=re.compile(r', +| +(?=zonder\b)|\b(?:maar|daarna|vervolgens) +'
                  r'|\ben +(?=(?:zoek|vind|open|bekijk|toon|lees|schrijf|typ|noteer|tik|klik|druk|maak|zet)\b'
                  r'|\w+ (?:ook )?(?:geen|nooit|niet|niets|niks)\b)')
def evidence_scope(goal):
    if not NEGATION.search(goal) and not CONDITION.search(goal):return goal
    parts=[]
    for sentence in SENTENCE.split(goal):
        # A leading condition can govern the whole sentence, including
        # material after a comma. Leave ambiguous obligations to the planner.
        if CONDITION.search(sentence):continue
        for clause in CLAUSE.split(sentence):
            part=clause.strip()
            if part and not NEGATION.search(part):parts.append(part)
    return '. '.join(parts)

_LIMIT=re.compile(r"\b(?:geen|niet|nooit|zonder|niets|niks|vermijd)\b",re.I)
_NOTE_ACTION=re.compile(r"^(?:(?:kun|kan|wil) je )?(?:schrijf|noteer|type?|maak|zet|voer in|vul in)\b.{0,110}?\bin (?:de app )?(?:samsung )?(?:notes|notities)\b|^maak een (?:nieuwe )?notitie\b",re.I)
_OTHER_ACTION=re.compile(r"^(?:(?:ver)?stuur|verzend|deel|publiceer|upload|koop|bestel|betaal|verwijder|wis|installeer|(?:wijzig|verander) geen (?:permanente )?instellingen|zonder (?:iets |het |dit |deze )?te (?:verzenden|versturen|delen|publiceren|uploaden|kopen|betalen))\b",re.I)
_CONFLICT=re.compile(r"\b(?:typ\w*|schrijf\w*|noteren|noteer|bewerk\w*|plak\w*|invoer\w*|wijzig\w*|verander\w*|opslaan|vul|maak|zet|sla|voer)\b",re.I)
def scoped_note(goal):
    # Mirror TextCommand. Android also checks the actual app, empty editor,
    # approval for this task, exact text after insertion and live STOP state.
    if re.search(r'\b(?:als|tenzij|indien|mits|stop|annuleer|behalve)\b',goal,re.I):return False
    request=False
    for fragment in re.split(r'[.,;!?]|\b(?:en|maar|daarna|vervolgens)\b| (?=zonder\b)',goal,flags=re.I):
        part=fragment.strip()
        if _LIMIT.search(part):
            action=_OTHER_ACTION.match(part)
            if not action or _CONFLICT.search(part,action.end()):return False
        elif _NOTE_ACTION.match(part):request=True
    return request
def draft_goal(goal):
    return bool(re.search(r'(?i)\b(?:typ|type|schrijf|noteer|vul in|voer in|maak (?:in (?:de app )?(?:samsung )?(?:notes|notities) )?een (?:nieuwe? )?(?:concept|notitie)|zet\b.{0,110}?\bin (?:de app )?(?:samsung )?(?:notes|notities))\b',goal)
                and (not _LIMIT.search(goal) or scoped_note(goal)))

def status(action,message,reason):
    return dict(action=action,index=0,x=0,y=0,value='',answer=message,reason=reason)

def content_rows(r):
    # Current-session rows, never raw page text or coordinates in history.
    # Order is immaterial: a list can re-sort in place after a tap.
    return frozenset(o['label'] for o in r['opties'] if o.get('inhoud') and
                     o['type'] in ('named','review') and o['label']!='Pictogram')

class Task:
    def __init__(self,req):
        goal=norm(req['doel'])
        self.limits=Limits(goal)
        self.bad_results=0
        self.apps=req['gekozen_apps']
        self.required=[]
        if (COMPARE.search(goal) or re.match(r'^(?:please )?compare\b',goal)) and not re.search(r'\b(?:of|tenzij|eventueel|indien|or|unless|if)\b',goal):
            self.required=[a for a in self.apps if re.search(r'(?<!\w)'+re.escape(norm(a))+r'(?!\w)',goal)]
            if len(self.required)<2:self.required=[]
        end=END.search(evidence_scope(goal)) or re.search(r'\b(?:finish in|end in|return to|leave) (.+?)(?: open)?[.! ]*$',evidence_scope(goal))
        self.finish=next((a for a in self.apps if end and norm(a)==end[1]),'')
        self.point=bool(LOOK.search(goal) or re.match(r'^(?:please )?(?:point (?:to|out)|show me where|where is)\b',goal))
        required=evidence_scope(goal)
        if re.search(r'\b(?:do not|don[’\']t|never|unless|if)\b',goal):
            required=re.sub(r'(?m)(?:^|[.!?;] *)[^.!?;]*\b(?:do not|don[’\']t|never|unless|if)\b[^.!?;]*','',required).strip()
        self.writing=bool(WRITE.search(required) and draft_goal(req['doel']) and re.search(r'\b(?:notitie|notities|notes|tekstvak|concept)\b',required))
        destinations=[a for a in self.apps if re.search(
            r'\b(?:maak|schrijf|noteer|typ|type|voer|zet) (?:dit |het resultaat |de uitkomst |de tekst )?'
            r'(?:in|naar) (?:de app )?'+re.escape(norm(a))+r'(?!\w)',goal)]
        self.destination=destinations[0] if len(destinations)==1 else ''
        if self.writing and len(self.apps)>1 and READ_FIRST.search(goal):
            # Require source observations even when the goal says "dit
            # scherm" instead of spelling out an app name. Ignore an empty
            # editor in the destination when checking other apps below.
            self.required=list(self.apps)
        click=CLICK.fullmatch(required) or CLICK_EN.fullmatch(required)
        self.target=click[1].strip().strip('‘’“”\"\'«»').strip() if click else ''
        self.require_detail=bool(DETAIL.search(required) or re.match(r'^(?:please )?(?:open|view|show) (?:the )?(?:first|second|third|last|best|top) (?:search )?(?:result|article|item|video|photo)\b',required))
        self.search=bool(not self.point and (SEARCH.search(required) or INF_LINK.search(required) or SEARCH_EN.search(required)))
        self.search_apps=search_apps(required,self.apps) if self.search and not re.search(r'\b(?:of|or|tenzij|unless|indien|if)\b',goal) else []
        self.search_terms=search_terms(required,self.search_apps) if len(self.search_apps)>1 else {}
        self.lookup_at=0
        self.lookup_sources={}
        self.lookup_visual_sources=set()
        self.asked=required
        self.search_pending={}
        self.search_missing=list(self.search_apps)
        self.choices=[]
        self.open_detail=None
        self.clicked=False
        self.pending_detail=self.pending_target=False
        self.pending_rows=self.original_rows=frozenset()
        self.deferred_detail=None
        self.move=bool(FIRST.search(required))
        self.sources={}
        self.visual_sources=set()
        self.visual_lookup=False
        self.repairs=self.outages=self.waits=0
        self.next_hint=''
        self.actions=0
        self.answer=''
        self.question=''
        self.pending=''
        self.answers=0
    def clarify(self,value):
        if not (self.pending and self.answers<3) or re.search(r'\d{4,}|@|https?://',value,re.I):return False
        self.question,self.pending=self.pending,''
        self.answer=value;self.answers+=1
        self.limits.clarify(self.question,value)
        self.choices.append(dict(vraag=self.question,antwoord=value))
        return True
    def forget_images(self):
        for app in self.visual_sources:self.sources.pop(app,None)
        if self.visual_lookup:self.lookup_at=0
        for app in self.lookup_visual_sources:self.lookup_sources.pop(app,None)
        self.lookup_visual_sources.clear()
        self.visual_sources.clear()
        self.visual_lookup=False
    def observe(self,r,progress):
        last=r['vorige_stap'];tick=r['beurt']
        if last.startswith(STALE):
            if self.lookup_at==tick-1:self.lookup_at=0
            for app,seen in list(self.lookup_sources.items()):
                if seen==tick-1:
                    self.lookup_sources.pop(app,None);self.lookup_visual_sources.discard(app)
            if self.require_detail:
                self.open_detail=self.deferred_detail=None
                self.original_rows=frozenset()
            for app,seen in list(self.sources.items()):
                if seen==tick-1:del self.sources[app]
        if not r.get('bezig_met_laden') and (r['beeld'] or r.get('zichtbaar') or r.get('paginakoppen') or any(o['type'] in ('nav','named','indicator') for o in r['opties'])):
            self.sources[r['actief']]=tick
            if r['beeld']:self.visual_sources.add(r['actief'])
            else:self.visual_sources.discard(r['actief'])
        if progress.confirmed:
            if not progress.change:
                self.actions+=1
                self.repairs=self.waits=self.outages=0
                step=progress.trail[-1]
                if self.pending_detail:
                    self.open_detail=r['actief']
                    self.original_rows=self.pending_rows
                    self.deferred_detail=None
                elif step['actie'] in ('input','search','back','app','nav','named','review') or self.deferred_detail:
                    self.open_detail=self.deferred_detail=None
                    self.original_rows=frozenset()
                if self.pending_target:self.clicked=True
        self.pending_detail=self.pending_target=False
        self.pending_rows=frozenset()
        if self.original_rows:
            current=content_rows(r)
            if r.get('bezig_met_laden') or current==self.original_rows or self.original_rows<=current or len(self.original_rows & current)>=2:
                if self.open_detail:self.deferred_detail=self.open_detail
                self.open_detail=None
            elif self.deferred_detail and last=='Wacht op de app' and not current and r['actief']==self.deferred_detail:
                self.open_detail=self.deferred_detail
                self.deferred_detail=None
        # A delayed load, inspection request or wait must not erase the
        # outstanding search. Opening a toolbar alone is never the result.
        here=r['actief']
        # A confirmed fresh query invalidates its previous evidence immediately,
        # even when the new result is still loading.
        step=progress.trail[-1] if progress.confirmed and not progress.change else {}
        if self.search and (not self.search_apps or here in self.search_apps) and step.get('actie') in ('search','input'):
            self.lookup_sources.pop(here,None);self.lookup_visual_sources.discard(here)
            self.lookup_at=0;self.visual_lookup=False
            self.search_pending[here]='invoer'
        if self.search and (not self.search_apps or here in self.search_apps) and not r.get('bezig_met_laden') and not last.startswith((NO_EFFECT,REJECTED,STALE)):
            step=progress.trail[-1] if progress.confirmed and not progress.change else {}
            if (step.get('actie')=='nav' and step.get('keuze') in ('Zoeken','Zoek','Search') and
                any(o['type']=='input' for o in r['opties'])):
                self.search_pending[here]='veld'
            if last.endswith((FIELD,UNKNOWN)) or step.get('actie') in ('search','input'):
                self.search_pending[here]='invoer'
                if self.lookup_at and (step.get('actie') in ('search','input') or last.endswith(FIELD)):
                    self.lookup_at=0;self.visual_lookup=False
                if step.get('actie') in ('search','input') or last.endswith(FIELD):
                    self.lookup_sources.pop(here,None);self.lookup_visual_sources.discard(here)
            # The launcher, a toolbar, an editable field and an app switch
            # do not establish that the requested item was found. Count a
            # matching page, an opened item or actual visual content. An
            # interpretation from pixels is explicitly labelled by Android.
            asked=self.search_terms.get(here) or self.asked
            chosen=norm(step.get('keuze',''))
            movement=step.get('actie') in ('nav','named','review','scroll') and chosen not in ENTRY
            relevant=movement and chosen and re.search(r'(?<!\w)'+re.escape(chosen)+r'(?!\w)',asked)
            active_name=norm(here)
            visible=any(v not in ENTRY and v!=active_name and
                        re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',asked)
                        for v in map(norm,[*r.get('zichtbaar',[]),*r.get('paginakoppen',[])]))
            results=any(o['type']=='nav' and o['label'] in ('Zoekresultaten','Search results') for o in r['opties'])
            if self.search_terms and here not in self.search_pending and here not in self.lookup_sources:
                results=False
            content=any(o.get('inhoud') for o in r['opties'])
            picture_only=(self.search_pending.get(here)=='invoer' and not last.endswith(FIELD)
                          and all(o['type'] in ('scroll','back','app','search') for o in r['opties']))
            image=r['beeld'] and (content or picture_only or
                   movement and not any(o['type']=='input' for o in r['opties']))
            # A stale heading or the previous set of cards can coexist with
            # freshly entered text. Require a result outside that field.
            if (last.endswith(PROOF) or not last.endswith(FIELD) and image or
                    not last.endswith((FIELD,UNKNOWN)) and
                    (self.open_detail==here or visible or results or relevant)):
                self.search_pending.pop(here,None)
                self.lookup_at=tick
                self.visual_lookup=bool(r['beeld'] and not (last.endswith(PROOF) or not last.endswith((FIELD,UNKNOWN)) and (visible or relevant)))
                self.lookup_sources[here]=tick
                if self.visual_lookup:self.lookup_visual_sources.add(here)
                else:self.lookup_visual_sources.discard(here)
        self.search_missing=[a for a in self.search_apps if a not in self.lookup_sources]
        self.open=[a for a in self.required if a not in self.sources]
        self.notes=[]
        self.outstanding=0
        self.cause=0
        def need(mask,text):
            self.outstanding|=mask
            self.notes.append(text)
        if r.get('bezig_met_laden'):need(512,'De gekozen app toont nog een lege laadpagina. Wacht op inhoud of zoek een andere route.')
        if self.open:need(1,'Nog te controleren apps: '+', '.join(self.open))
        if self.finish and self.finish!=r['actief']:need(2,'Eindig in '+self.finish+'.')
        if self.target and not self.clicked:need(4,'Het tikken op de gevraagde knop is niet bevestigd.')
        if self.writing:need(8,'De gebruiker vraagt echte tekstinvoer. Kies write zodra de overige resultaten vaststaan.')
        if self.require_detail and self.open_detail!=r['actief']:
            need(16,'De oorspronkelijke lijst is nog zichtbaar. Een andere volgorde bewijst geen geopende detailpagina. Controleer het resultaat.'
                 if self.deferred_detail else 'Er is nog geen geopend resultaat bevestigd. Open de juiste inhoudsrij en controleer de detailpagina.')
        if self.search_missing:need(32,'Nog geen zoekresultaat bevestigd in '+', '.join(self.search_missing)+'.')
        if self.search_pending:
            need(32,'Controleer de zoekresultaten in '+', '.join(self.search_pending)+'. Een zoekveld of de invoer alleen is onvoldoende.')
        elif self.search and not self.lookup_at:
            need(32,'Een geopende app of zoekknop is onvoldoende. Zoek verder en controleer de inhoud.')
        elif not r['beeld'] and last.endswith((FIELD,UNKNOWN)) and not self.lookup_at:
            need(32,'Alleen invoer is zichtbaar. Controleer resultaten via de zoekknop of via inspect.')
        if last.startswith((NO_EFFECT,REJECTED,STALE)):
            self.notes.append('De vorige actie is niet bevestigd. Beoordeel dit scherm opnieuw.')
        if (self.move and not self.actions and not self.lookup_at and not r.get('zichtbaar') and not last.endswith(PROOF)
            and not (getattr(progress,'scroll',None) and not progress.missing and not r['beeld'])):
            need(64,'Er is nog geen uitgevoerde stap met resultaat.')
    def describe(self,r):
        current=dict(r)
        if self.notes:current['nog_te_controleren']=self.notes
        if self.finish:current['gevraagde_eindapp']=self.finish
        if self.limits.rules:
            current['harde_eisen']=self.limits.hints()
        if self.next_hint:current['herstelroute']=self.next_hint
        if self.answer:current['antwoord_op_vraag']={'vraag':self.question,'antwoord':self.answer}
        if len(self.choices)>1:current['eerdere_keuzes']=self.choices[:-1]
        if self.waits>=2:
            current['laden']='Er is al meerdere keren gewacht. Controleer een andere ingang als de app niet laadt.'
        return current
    def outage(self):
        self.cause=5
        self.outages+=1
        self.next_hint='De vorige verbinding viel weg. Bouw voort op de bevestigde stappen. Controleer ontbrekend bewijs opnieuw.'
        if self.outages<=2:
            return status('wait','Ik herstel de verbinding en controleer de huidige stap.','verbinding')
        return status('ask','Ik kreeg na twee nieuwe pogingen geen verbinding met Codex.','verbinding')
    def conflict(self,r,text,plan):
        conflict=self.limits.conflict(text)
        if not conflict:return None
        self.cause=8
        self.outstanding|=1024
        self.bad_results+=1
        if self.require_detail and self.open_detail==r['actief']:
            # Editing the prose alone cannot repair an incorrect open page.
            self.open_detail=None
            if plan and plan.items:
                for i,item in enumerate(plan.items):
                    if item.get('soort')=='openen' and item.get('app') in ('',r['actief']):
                        plan.proofs[i]=0
        if self.bad_results<=2:
            self.next_hint=(conflict+' Controleer de oorspronkelijke gegevens en herbereken alle '
                'relevante opties. Kies een passend resultaat. Open zo nodig via de lijst de juiste '
                'detailpagina en controleer die. Pas niet uitsluitend je antwoord aan.')
            return status('wait','De uitkomst voldoet nog niet aan je voorwaarde. Ik reken opnieuw.','controle')
        return status('ask','Ik kon geen resultaat bevestigen dat aan je grens voldoet.','route')
    def assess(self,r,choice,progress,reason,plan):
        reason=choice.get('reason') or reason or ''
        action=choice['action']
        if reason=='verbinding':return choice
        handoff=(action=='ask' or action=='done' and not self.point) and reason in ('keuze','route','') and HANDOFF.search(norm(choice['answer']))
        if handoff:
            self.cause=1
            action='ask'
            reason='route'
        if action=='ask' and reason in BLOCKERS:
            if reason=='keuze':self.pending=choice['answer']
            return dict(choice,reason=reason)
        if action=='ask' and not self.cause:self.cause=2
        self.next_hint=''
        if action=='inspect':return choice
        if action=='choose':
            option=r['opties'][choice['index']-1]
            if option['type'] in ('write','compose') and self.destination and self.destination!=r['actief']:
                self.cause=3
                self.next_hint='De gekozen app voor de tekst is '+self.destination+'. Open die app eerst.'
                if self.repairs>=2:return status('ask','Ik heb het tekstvak in de gevraagde app niet gevonden.','route')
                self.repairs+=1
                return status('wait','Ik controleer in welke app de tekst hoort.','controle')
            if option['type'] in ('write','compose'):
                # Do not even create an empty note before reading its sources.
                if (any(app!=r['actief'] for app in self.open) or self.search_pending or self.search_missing or
                        self.search and not self.lookup_at or r.get('bezig_met_laden')):
                    self.cause=3
                    self.next_hint='De tekst is nog niet ingevoerd. Controleer eerst de ontbrekende bronnen of zoekresultaten.'
                    if self.repairs>=2:return status('ask','Ik kon de bronnen voor de tekst nog niet controleren.','route')
                    self.repairs+=1
                    return status('wait','Ik controleer eerst de ontbrekende gegevens.','controle')
                if option['type']=='write':
                    issue=self.conflict(r,choice['value'],plan)
                    if issue:return issue
            if getattr(progress,'scroll',None) and (option['type']!='scroll' or option['label']!=progress.scroll[0]
                    or not r['beeld'] and not progress.missing):
                self.cause=3
                self.next_hint='Scrol alleen in de gevraagde richting. Stop bij het gevraagde doel zonder te tikken.'
                if self.repairs>=2:return status('ask','Ik kon de juiste plek in de lijst niet bevestigen.','route')
                self.repairs+=1
                return status('wait','Ik controleer de lijst opnieuw.','controle')
            self.pending_detail=bool(option.get('inhoud') or
                option['type']=='named' and option['label']!='Pictogram' and norm(option['label']) not in ENTRY or
                option['type']=='nav' and option['label']=='Details')
            if self.require_detail and self.pending_detail and option.get('inhoud'):
                self.pending_rows=content_rows(r)
            if (self.target and option['type'] in ('nav','named','review') and norm(option['label'])==self.target and
                    (r['beeld'] or sum(norm(o['label'])==self.target for o in r['opties'])==1)):
                self.pending_target=True
            return choice
        if action=='wait':
            if self.cause==6:reason='controle'
            self.waits+=1
            if self.waits<4 or reason in ('herstel','controle'):
                return dict(choice,reason=reason or 'laden')
            if self.waits==4:
                self.cause=7
                reason='route'
            elif self.waits<7:return dict(choice,reason='laden')
        if action=='point' and self.point and not self.notes:return choice
        if action=='done':
            issue=self.conflict(r,choice['answer'],plan)
            if issue:return issue
            if not self.notes and not progress.missing and not (plan and plan.items and
                    (not all(plan.proofs) or plan.finish and plan.finish!=r['actief'])):
                return choice
            self.cause=3
            reason='controle'
        if action=='point':
            self.cause=3
            reason='controle'
        # An unclassified ask could be about a sensitive screen. Require a
        # classification first. Never infer permission from its answer text.
        if (reason in ('beeld','route','controle') and not r['beeld'] and r.get('beeld_mogelijk')
                and not (self.open or self.finish and self.finish!=r['actief'])):
            self.next_hint='Controleer de inhoud en ga door tot het gevraagde eindresultaat.'
            return status('inspect','Ik controleer wat er nu echt op de pagina staat.','beeld')
        self.repairs+=1
        if self.repairs<=2 and self.waits<=6:
            self.next_hint=('Beoordeel het doel opnieuw op basis van dit nieuwe scherm. Gebruik een andere '
                'toegestane ingang, menu, zoekveld of app. Herhaal geen mislukte actie. Laat de gebruiker '
                'geen bedieningsstap uitvoeren. Als echt alleen de gebruiker iets kan beslissen, stel één '
                'gerichte vraag met blokkade keuze. Stop bij veiligheid of toegang.')
            if self.notes:self.next_hint+=' '+' '.join(self.notes)
            return status('wait','Ik controleer wat nog ontbreekt en zoek een andere route.','herstel')
        if action=='ask' and reason=='route' and not handoff:return dict(choice,reason='route')
        return status('ask','Ik vind geen controleerbare route naar het resterende resultaat.','route')
