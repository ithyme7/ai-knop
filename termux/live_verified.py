"""Ephemeral model-selected structural navigation; never terminal or writing."""
from dataclasses import dataclass,replace
import re
import live_ahead
from live_route import conditions
from live_progress import receipt, signature

FIELD = 'vooruit'
MAX_FOLLOWUPS = 6
# A conservative subset of the existing navigation vocabulary. Preferences,
# result rows and filters are not speculative targets.
PAGES = tuple(x for x in live_ahead.PAGES if x not in ('Filters','Weergave','Details','Kaart','Tabbladen'))
# Map views are ordinary structural destinations in a pure menu, not controls
# for a selected search result.
PAGES = (*PAGES, 'Kaart')
CHROME = ('Home','Zoeken','Zoek','Search','Eén scherm terug')
SCHEMA = dict(type='array',items=dict(type='object',additionalProperties=False,
    properties={**{k:dict(type='string',enum=list(PAGES)) for k in ('label','marker')},
                'doorgang':dict(type='boolean'),'omweg':dict(type='string',enum=['',*PAGES])},
    required=['label','marker','doorgang','omweg']))
INSTRUCTION = (
    'Bij vooruit_instructie en choose in een tussenmenu: gebruik bij voorkeur vooruit, met na_openen="". '
    f'Kies zelf de volgorde van maximaal {MAX_FOLLOWUPS} volgende menukeuzes binnen dezelfde app. '
    'Een label hoeft nog niet zichtbaar te zijn. Geef per stap een andere verwachte knop als marker. '
    'Zet doorgang op true als je deze menuknop expliciet wilt openen om daarna iets te lezen, '
    'ook als je die knop in het doel noemt. Alleen voor een noodzakelijke tussenstap waarbij '
    'het zien van de knop zelf geen antwoord is. Anders false. '
    'De telefoon vereist beide unieke knoppen en een nieuw leeg tussenmenu voor elke stap. '
    'Bij inhoud, eindresultaat, keuze, twijfel, scrollen of laden: []. Geen bewijs of eindbeslissing.'
)

def instruction(req):
    # Only public structural labels, never free text, node IDs or future pages.
    anchors=[name for name in PAGES if unique(req,name)]
    if len(anchors)<2:return INSTRUCTION
    return (f'Leeg navigatiemenu. Vul vooruit in met maximaal {MAX_FOLLOWUPS} verwachte tussenstappen in volgorde. '
            'Benoem in resultaat wat je moet vaststellen, inclusief voorwaarden, zonder de route ernaartoe. '
            'Plan alleen het herkenbare deel van de route tot je iets moet lezen of beoordelen. Geef voorwaardelijke '
            'namen, nooit de huidige actie. Kies ook nog onzichtbare labels uit: '+', '.join(x for x in PAGES if x not in anchors)+'. '
            'Kies één vaste marker uit '+', '.join(anchors)+'. Gebruik diezelfde marker in elke stap. '
            'Neem een algemene hulpfunctie of ander vast onderdeel dat in elk submenu blijft staan. '
            'Sla de huidige knop en andere rubrieken van dit niveau over als marker. '
            'Plan één aaneengesloten route. Voeg geen alternatieven achteraan toe. '
            'Is er één door de gebruiker genoemde tussenknop voor het geval een doelknop ontbreekt? '
            'Zet die naam bij omweg voor elke stap waar deze ervoor kan zitten, anders "". '
            'Alleen bij doorgang=true. De omweg kan één keer en telt mee in het maximum. '
            'Bij een andere afwijking krijg je de nieuwe waarneming. [] als er geen vervolgstap is.')

@dataclass(frozen=True)
class Step:
    label: str
    marker: str
    through: bool = False
    detour: str = ''

def parse(raw):
    """Reject the entire optional proposal, including its otherwise valid prefix."""
    if not isinstance(raw,list) or not 1<=len(raw)<=MAX_FOLLOWUPS:return ()
    steps=[]
    for item in raw:
        if (not isinstance(item,dict) or set(item) not in ({'label','marker'},{'label','marker','doorgang'},
                {'label','marker','doorgang','omweg'}) or type(item.get('doorgang',False)) is not bool):return ()
        label,marker=item['label'],item['marker']
        if label not in PAGES or marker not in PAGES or label==marker:return ()
        via=item.get('omweg','')
        if type(via) is not str or via and (not item.get('doorgang') or via not in PAGES):return ()
        steps.append(Step(label,marker,item.get('doorgang',False),via))
    if len({s.label for s in steps})!=len(steps):return ()
    options={s.detour for s in steps if s.detour}
    if options and (len(options)>1 or len(steps)>=MAX_FOLLOWUPS or
                    any(s.label in options or s.marker in options for s in steps)):return ()
    return tuple(steps)

def window_token(op):
    # Local-only Android window identity. Never forwarded to the model.
    value=op.get('lookaheadWindow')
    return value if type(value) is int and 0<=value<=2147483647 else None

def menu_input(req,echo,via=None):
    """The observation and proof still retain the original visible text.
    An authenticated reader can attest one identical leaf button. Only
    the lookahead gate receives this view, never the model or the verifier.
    """
    seen=req.get('zichtbaar')
    if (not seen or len(seen)!=1 or req.get('paginakoppen') or req['beeld'] or
            len(req['gekozen_apps'])!=1 or type(echo) is not int or
            not 1<=echo<=len(req['opties'])):return req
    button=req['opties'][echo-1]
    if (button.get('index')!=echo or button.get('type')!='nav' or
            button['label'].casefold()!=seen[0].casefold() or
            via is not None and via!=button['label']):return req
    return dict(req,zichtbaar=[])

def plain(req):
    # No content row, text field, control requiring consent, arbitrary label,
    # checkable preference, or requested evidence may be skipped.
    if req.get('zichtbaar') or req.get('paginakoppen'):return False
    for option in conditions(req)['opties']:
        kind=option['type']
        if option.get('inhoud') or option.get('bevestiging') or option.get('rol') in ('inhoudsrij','rij met tekst'):return False
        if kind=='nav' and option['label'] in (*PAGES,*CHROME):continue
        if kind in ('back','app') or kind=='search' and option['label']=='Zoeken in deze app':continue
        return False
    return True

BLOCKERS=('eerder','reeks','bezig_met_laden','bijsturen','herstelroute','hercontrole',
          'andere_ingang','antwoord_op_vraag','eerdere_keuzes','nog_niet_zichtbaar','harde_eisen','nog_te_kiezen')

def eligible(req,plan,window):
    if window is None or req['modus']!='Bedienen' or not plain(req):return False
    if any(req.get(k) for k in BLOCKERS) or not live_ahead.no_navigation_limit(req,False):return False
    if plan is None or not plan.typed or plan.corrected:return False
    if plan.items and not pending_read(req,plan):return False
    return any(o['type']=='nav' and o['label'] in PAGES for o in req['opties'])

def relevant(req,plan,via=None):
    # A structural button explicitly predicted by Codex can be named
    # in the route itself. It is not a result if a distinct reading is
    # still required. Never skip a result label or any other named control.
    transit=(via and not req['beeld'] and len(req['gekozen_apps'])==1 and
             all(item.get('soort')=='lezen' for item in plan.items))
    targets=[item['resultaat'] for item in plan.items if item['app'] in ('',req['actief'])]
    for label in names(req):
        term=re.compile(r'(?<!\w)'+re.escape(label)+r'(?!\w)',re.I)
        if transit and label==via:continue
        if term.search(req['doel']) or any(term.search(target) for target in targets):return True
    return False

def pending_read(req,plan):
    # All unfinished outcomes must be reading/opening, including other apps.
    pending=[item for item,proof in zip(plan.items,plan.proofs) if not proof]
    return (len(plan.items)==len(plan.proofs) and bool(pending)
        and all(item.get('soort') in ('lezen','openen') for item in pending)
        and any(item['app'] in ('',req['actief']) for item in pending))

def unique(req,label):
    matches=[o for o in req['opties'] if o['label'].casefold()==label.casefold()]
    if len(matches)==1 and matches[0]['type']=='nav' and matches[0]['label']==label:return matches[0]

def names(req):
    return frozenset(o['label'] for o in req['opties'] if o['type']=='nav')

@dataclass(frozen=True)
class Chain:
    tick: int
    app: str
    window: int
    previous: str
    source: tuple
    old_names: frozenset
    steps: tuple
    visited: frozenset

    @classmethod
    def stage(cls,req,plan,choice,raw,window):
        steps=parse(raw)
        if not steps or not eligible(req,plan,window) or not pending_read(req,plan):return
        if choice['action']!='choose' or choice.get('value') or choice.get('browse'):return
        first=req['opties'][choice['index']-1]
        label=first['label']
        if label not in PAGES or unique(req,label)!=first:return
        if steps[0].label in names(req) or label in {s.label for s in steps}:return
        return cls(req['beurt']+1,req['actief'],window,receipt('nav',label,'',req['actief']),
                   signature(req),names(req),steps,frozenset((label,)))

    def fresh_menu(self,req,plan,progress,window,via=None):
        if (window!=self.window or req['beurt']!=self.tick or req['actief']!=self.app
            or not eligible(req,plan,window) or not pending_read(req,plan)
            or req['vorige_stap']!=self.previous or not progress.confirmed
            or progress.change or progress.forbidden or progress.arrived or progress.end
            or progress.missing or relevant(req,plan,via) or progress.delta.get('zelfde_vensterbeeld') is True
            or signature(req)==self.source or not progress.trail):return False
        last=progress.trail[-1]
        return last['app']==self.app and last['actie']=='nav' and last['effect']=='uitgevoerd'

    def can_replan(self,req,plan,progress,window):
        """One opportunity to ask for a different route, never replay a step."""
        if not self.steps or req['beeld'] or len(req['gekozen_apps'])!=1:return False
        step=self.steps[0]
        if (not step.through or step.marker not in self.old_names or step.marker in self.visited
                or any(row['type'] not in ('nav','back') for row in req['opties'])):return False
        labels=[row['label'] for row in req['opties'] if row['type']=='nav']
        # The whole plan was discarded. A later label occurring out of
        # order is a reason to consult the planner, never to skip ahead.
        # Require one surviving landmark and one new control. The original
        # predicted marker is still mandatory for local execution in resolve.
        if (len(labels)!=2 or step.label in labels or self.visited.intersection(labels)
                or not all(x in PAGES and unique(req,x) for x in labels)):return False
        new=set(labels)-self.old_names
        if len(new)!=1:return False
        return self.fresh_menu(req,plan,progress,window,next(iter(new)))

    def repair_option(self,req,plan,progress,window):
        # A miss consumes the entire chain. A new model decision may name
        # the remaining destination again if both steps shared a landmark.
        if (len(self.steps)!=2 or req['beeld'] or len(req['gekozen_apps'])!=1
            or not self.fresh_menu(req,plan,progress,window)):return
        step,other=self.steps
        if (step.marker!=other.marker or step.marker not in self.old_names
            or step.marker in self.visited or other.label in self.old_names
            or other.label in self.visited):return
        if any(o['type'] not in ('nav','back') for o in req['opties']):return
        labels=[o['label'] for o in req['opties'] if o['type']=='nav']
        if (len(labels)==2 and step.label not in labels and other.label not in labels
            and step.marker in labels
            and all(name in PAGES and unique(req,name) for name in labels)
            and len(set(labels)-self.old_names)==1):
            return dict(marker=step.marker,label=other.label)

    def menu_input(self,req,echo):
        if not self.steps:return req
        step=self.steps[0]
        if not step.through or step.marker not in self.old_names or step.marker in self.visited:return req
        return menu_input(req,echo,step.label)

    def branch(self,req,plan):
        # A single explicit contingency for a missing (never ambiguous)
        # target. It is not a fallback for a failed receipt or screen check.
        step=self.steps[0]
        via=step.detour
        if (not via or not step.through or req['beeld'] or len(req['gekozen_apps'])!=1 or
                not plan or not plan.items or any(i.get('soort')!='lezen' for i in plan.items) or
                step.marker not in self.old_names or step.marker in self.visited or
                step.label in self.old_names or step.label in self.visited or
                via in self.old_names or via in self.visited or
                not re.search(r'(?<!\w)'+re.escape(via)+r'(?!\w)',req['doel'],re.I)):return
        controls=req['opties']
        if (any(o['type'] not in ('nav','back') for o in controls) or
                sum(o['type']=='nav' for o in controls)!=2 or not unique(req,via) or
                not unique(req,step.marker) or
                any(o['label'].casefold()==step.label.casefold() for o in controls)):return
        # The original target still needs its own fresh observation on
        # the next tick. Consume all alternative edges before proceeding.
        rest=tuple(replace(s,detour='') for s in self.steps)
        return replace(self,steps=(Step(via,step.marker,True),*rest))

    def resolve(self,req,plan,progress,window):
        """Return at most one current index and a one-use remainder."""
        step=self.steps[0]
        if step.detour and not unique(req,step.label):
            alternate=self.branch(req,plan)
            if alternate:return alternate.resolve(req,plan,progress,window)
        # Only the planner can mark a necessary intermediate. Require a
        # standing landmark, revalidate both controls below, and never
        # apply this to recovery, old proposals, actual text or results.
        via=step.label if step.through and step.marker in self.old_names and step.marker not in self.visited else None
        if not self.fresh_menu(req,plan,progress,window,via):return None,None
        if step.label in self.old_names or step.label in self.visited:return None,None
        if any(row['app']==self.app and row['keuze']==step.label for row in progress.trail):return None,None
        target,marker=unique(req,step.label),unique(req,step.marker)
        if not target or not marker:return None,None
        result=dict(action='choose',index=target['index'],x=0,y=0,value='',answer='Ik open ‘'+step.label+'’.',verified=True,markerIndex=marker['index'])
        remainder=None
        if len(self.steps)>1:
            remainder=Chain(self.tick+1,self.app,self.window,receipt('nav',step.label,'',self.app),
                            signature(req),names(req),self.steps[1:],self.visited|{step.label})
        return result,remainder
