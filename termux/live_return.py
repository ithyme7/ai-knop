"""One conditional alternative per verified return from a detail page.

The model can name an alternative it has already seen in the same list. Only
the next fresh receipt can match that request. No open command, coordinate,
external label or prior index is executable. Cleared on STOP or replacement.
"""
import re
from live_ahead import no_navigation_limit, same_preference
from live_progress import receipt
from live_route import conditions
from live_supervisor import DETAIL,draft_goal

INSTRUCTION=('Kom je na een detailcontrole terug op de lijst en moet je daarna een ander resultaat '
    'controleren? Kies dan back en zet na_openen op de code van dat andere resultaat uit teruglijst. '
    'Alleen bij dezelfde resultaten zoekt de telefoon de titel opnieuw op. Kies leeg als je de lijst '
    'opnieuw moet vergelijken of je nog twijfelt. Beoordeel altijd de volgende detailpagina.')
BLOCKS=('eerder','reeks','bezig_met_laden','bijsturen','herstelroute','hercontrole',
        'andere_ingang','eerdere_keuzes','nog_niet_zichtbaar')
POSITION=re.compile(r"\b(?:eerste|laatste|tweede|derde|vierde|volgende|bovenste|onderste|positie|nummer|volgorde)\s+(?:van\s+de\s+)?(?:rij|plek|kaart|item|resultaat|optie|foto|afbeelding|video|link|in de lijst)\b",re.I)
def suitable(r):
    return (r['modus']=='Bedienen' and r['beeld'] and not any(r.get(k) for k in BLOCKS) and
        r['actief'] in r['gekozen_apps'] and len(r['doel'])<=4000 and
        DETAIL.search(r['doel'].casefold()) and not POSITION.search(r['doel']) and
        not draft_goal(r['doel']) and same_preference(r) and no_navigation_limit(r,False))

def search_intent(o):
    # LiveScreen.addGeneral adds an app search action even on a detail
    # page. It is not a row, cannot be a shortcut and is not an edit box.
    return o['type']=='search' and o['label']=='Zoeken in deze app'

def members(r):
    items=[]
    all_labels=set()
    for o in r['opties']:
        name=o['label']
        # A duplicate in the fresh window is never disambiguated by its
        # position. Android also checks beyond the model's option limit.
        key=name.casefold()
        if key in all_labels:return
        all_labels.add(key)
        if o['type'] in ('app','back','nav','scroll') or search_intent(o):continue
        if (o['type'] not in ('review','named') or o.get('inhoud') is not True or
            not o.get('rect') or not 3<=len(name)<=56 or name=='Pictogram'):return
        items.append((o['type'],name))
    if 2<=len(items)<=12:return tuple(items)

def preference(r):return r.get('antwoord_op_vraag',{}).get('antwoord','')

class Listing:
    __slots__=('tick','app','names','seen','options','answer','visited')
    def __init__(self,r,names,seen,visited=frozenset()):
        self.tick=r['beurt']+1
        self.app=r['actief']
        self.names=frozenset(names)
        self.seen=seen
        self.visited=visited | {seen}
        self.options={'R'+str(i+1):item for i,item in enumerate(names) if item not in self.visited}
        self.answer=preference(r)
    @classmethod
    def capture(cls,r,choice,plan,visited=frozenset()):
        if (choice['action']!='choose' or choice['value'] or not plan or not plan.typed or
            not plan.items or plan.corrected or not suitable(r) or
            any(i.get('soort')=='invoeren' for i in plan.items) or
            not any(i.get('soort') in ('lezen','openen') and i['app'] in ('',r['actief'])
                    for i in plan.items)):return
        picked=r['opties'][choice['index']-1]
        if picked.get('inhoud') is not True:return
        names=members(r)
        item=(picked['type'],picked['label'])
        if names and item in names and item not in visited:
            current=cls(r,names,item,visited)
            if current.options:return current
    def offers(self,r):
        if (self.tick!=r['beurt'] or self.app!=r['actief'] or self.answer!=preference(r)
            or not suitable(r) or r['vorige_stap']!=receipt(*self.seen,'',self.app)):return False
        # A persisting list or a screen with a second unreviewed content
        # control, editor or dialog still needs a fresh model decision.
        if sum(map(search_intent,r['opties']))>1:return False
        kinds=[o['type'] for o in r['opties'] if not search_intent(o)]
        return kinds.count('back')==1 and all(k in ('back','app','nav','scroll') for k in kinds)
    def labels(self):
        return {code:label for code,(_,label) in self.options.items()}
    def stage(self,r,choice,target):
        if (target not in self.options or not self.offers(r) or choice['action']!='choose' or
                choice['value'] or r['opties'][choice['index']-1]['type']!='back'):return
        return AfterBack(self,self.options[target])

class AfterBack:
    __slots__=('tick','app','names','target','answer','visited')
    def __init__(self,source,target):
        self.tick=source.tick+1
        self.app=source.app
        self.names=source.names
        self.visited=source.visited
        self.target=target
        self.answer=source.answer
    def next_list(self,r,choice,plan):
        # Only a single selected app. This retains labels, never an action.
        # The next model call must read the new detail and choose explicitly
        # whether to go back and which unseen entry to inspect next.
        if (len(r['gekozen_apps'])!=1 or self.answer or
                len(self.visited)+1>=len(self.names) or not plan or all(plan.proofs)):return
        return Listing.capture(r,choice,plan,self.visited)
    def resolve(self,r,progress,task):
        if (not task or task.answers>1 or task.answer!=self.answer or task.pending or
            self.tick!=r['beurt'] or self.app!=r['actief'] or not suitable(r) or
            r['vorige_stap']!=receipt('back','','',self.app) or not progress.confirmed or
            progress.change or progress.forbidden or progress.end or not progress.trail or
            progress.trail[-1].get('actie')!='back' or progress.trail[-1].get('app')!=self.app or
            progress.delta.get('zelfde_vensterbeeld') is True):return
        items=members(r)
        if not items or self.names!=frozenset(items) or self.target in self.visited:return
        options=[o for o in conditions(r)['opties'] if (o['type'],o['label'])==self.target]
        if len(options)!=1 or options[0].get('inhoud') is not True:return
        return dict(action='choose',index=options[0]['index'],x=0,y=0,value='',browse=True,
                    answer='Ik controleer de andere detailpagina.')

# Only an explicitly counted request over a complete, unambiguous initial
# list. This evidence can veto a premature finish, never authorize a tap.
EACH=re.compile(r'^(?:open|bekijk|toon) (?:de )?detailpagina(?:[’\x27]s)? van '
                r'(?:elk(?:e)? van (?:de |deze )?|ieder(?:e)? van (?:de |deze )?|alle )'
                r'([a-zë]{3,8}|[0-9]{1,2})\b',re.I)

class DetailCoverage:
    @classmethod
    def begin(cls,r):
        if len(r['gekozen_apps'])!=1 or not suitable(r):return
        count=EACH.match(r['doel'])
        if not count:return
        from live_limits import number
        titles=members(r)
        if not titles or len(titles)!=number(count[1].casefold()):return
        return cls(r['actief'],titles)
    def __init__(self,app,titles):
        self.app=app
        self.titles=frozenset(titles)
        self.reset()
    def reset(self):
        self.pending=self.loading=None
        self.read={}
    def remember(self,r,choice):
        self.pending=None
        if choice['action']!='wait':self.loading=None
        if choice['action']!='choose' or r['actief']!=self.app or r.get('bezig_met_laden'):return
        item=r['opties'][choice['index']-1]
        key=(item['type'],item['label'])
        if key in self.titles and self.titles==frozenset(members(r) or ()):
            self.pending=key
    def observe(self,r,progress,task):
        from live_progress import STALE
        if r['vorige_stap'].startswith(STALE):
            self.read={k:v for k,v in self.read.items() if v!=r['beurt']-1}
        pending,self.pending=self.pending,None
        if not r['beeld'] or r['actief']!=self.app or progress.change:
            self.loading=None
            return
        if pending and progress.confirmed and r['vorige_stap']==receipt(*pending,'',self.app):
            self.loading=pending
        elif r['vorige_stap']!='Wacht op de app':
            self.loading=None
        if (self.loading and task.open_detail==self.app and not r.get('bezig_met_laden')
                and progress.delta.get('zelfde_vensterbeeld') is False):
            self.pending,self.loading=self.loading,None
    def shown(self,r):
        # Called only after a successful model round on the detail itself.
        if self.pending is not None:self.read.setdefault(self.pending,r['beurt'])
    def remaining(self):
        return len(self.titles)-len(self.read)

