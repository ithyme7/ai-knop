"""Ephemeral model-selected structural navigation; never terminal or writing."""
from dataclasses import dataclass
import re
import live_ahead
from live_route import conditions
from live_progress import receipt, signature

FIELD = 'vooruit'
# A conservative subset of the existing navigation vocabulary. Preferences,
# result rows and filters are not speculative targets.
PAGES = tuple(x for x in live_ahead.PAGES if x not in ('Filters','Weergave','Details','Kaart','Tabbladen'))
# Map views are ordinary structural destinations in a pure menu, not controls
# for a selected search result.
PAGES = (*PAGES, 'Kaart')
CHROME = ('Home','Zoeken','Zoek','Search','Eén scherm terug')
SCHEMA = dict(type='array',items=dict(type='object',additionalProperties=False,
    properties={k:dict(type='string',enum=list(PAGES)) for k in ('label','marker')},
    required=['label','marker']))
INSTRUCTION = (
    'Bij vooruit_instructie en choose in een tussenmenu: gebruik bij voorkeur vooruit, met na_openen="". '
    'Plan maximaal twee volgende menukeuzes in volgorde, alleen binnen dezelfde app. '
    'Een label hoeft nog niet zichtbaar te zijn. Geef per stap een andere verwachte knop als marker. '
    'De telefoon vereist beide unieke knoppen en een nieuw leeg tussenmenu voor elke stap. '
    'Bij inhoud, eindresultaat, keuze, twijfel, scrollen of laden: []. Geen bewijs of eindbeslissing.'
)

def instruction(req):
    # Only public structural labels, never free text, node IDs or future pages.
    anchors=[name for name in PAGES if unique(req,name)]
    if len(anchors)<2:return INSTRUCTION
    return ('Dit is een leeg navigatiemenu. Vul vooruit in voor een herkenbaar pad: eerst de brede '
            'rubriek, daarna zo mogelijk de specifieke subrubriek. Geef alleen voorwaardelijke '
            'namen, nooit de huidige actie. Kies ook nog onzichtbare labels uit: '+', '.join(x for x in PAGES if x not in anchors)+'. '
            'Kies voor BEIDE stappen dezelfde vaste marker uit '+', '.join(anchors)+'. '
            'De knop waarop je nu tikt verdwijnt doorgaans, gebruik die dus niet als marker. '
            'Een ontbrekende knop geeft jou meteen de nieuwe waarneming. [] als er geen vervolgstap is.')

@dataclass(frozen=True)
class Step:
    label: str
    marker: str

def parse(raw):
    """Reject the entire optional proposal, including its otherwise valid prefix."""
    if not isinstance(raw,list) or not 1<=len(raw)<=2:return ()
    steps=[]
    for item in raw:
        if not isinstance(item,dict) or set(item)!={'label','marker'}:return ()
        label,marker=item['label'],item['marker']
        if label not in PAGES or marker not in PAGES or label==marker:return ()
        steps.append(Step(label,marker))
    if len({s.label for s in steps})!=len(steps):return ()
    return tuple(steps)

def window_token(op):
    # Local-only Android window identity. Never forwarded to the model.
    value=op.get('lookaheadWindow')
    return value if type(value) is int and 0<=value<=2147483647 else None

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

def relevant(req,plan):
    # A user-mentioned label or an explicitly named result can be evidence.
    # Do not hide that observation behind another locally chosen navigation.
    texts=[req['doel'],*(item['resultaat'] for item in plan.items if item['app'] in ('',req['actief']))]
    return any(re.search(r'(?<!\w)'+re.escape(label)+r'(?!\w)',text,re.I)
               for label in names(req) for text in texts)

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

    def resolve(self,req,plan,progress,window):
        """Return at most one current index and a one-use remainder."""
        if (window!=self.window or req['beurt']!=self.tick or req['actief']!=self.app
            or not eligible(req,plan,window) or not pending_read(req,plan)
            or req['vorige_stap']!=self.previous or not progress.confirmed
            or progress.change or progress.forbidden or progress.arrived or progress.end
            or progress.missing or relevant(req,plan) or progress.delta.get('zelfde_vensterbeeld') is True
            or signature(req)==self.source):return None,None
        if not progress.trail:return None,None
        last=progress.trail[-1]
        if last['app']!=self.app or last['actie']!='nav' or last['effect']!='uitgevoerd':return None,None
        step=self.steps[0]
        if step.label in self.old_names or step.label in self.visited:return None,None
        if any(row['app']==self.app and row['keuze']==step.label for row in progress.trail):return None,None
        target,marker=unique(req,step.label),unique(req,step.marker)
        if not target or not marker:return None,None
        result=dict(action='choose',index=target['index'],x=0,y=0,value='',answer='Ik open ‘'+step.label+'’.',verified=True,markerIndex=marker['index'])
        remainder=None
        if len(self.steps)==2:
            remainder=Chain(self.tick+1,self.app,self.window,receipt('nav',step.label,'',self.app),
                            signature(req),names(req),self.steps[1:],self.visited|{step.label})
        return result,remainder
