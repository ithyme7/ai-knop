"""Accelerate explicit navigation. A model can anchor the first decision.
Reconfirm the previous action and resolve the next label from *this* frame.
The cache lives for one run only and contains no images or Android handles."""
from __future__ import annotations
import re
CANON = """Zoeken|Zoek|Menu|Meer opties|Startpagina|Home|Overzicht|Bibliotheek|Collecties|Ontdekken|Verkennen|Help|Informatie|Info|Details|Filters|Weergave|Tabbladen|Vandaag|Week|Maand|Kaart|Search|Overview|Explore|Library|Taal|Instellingen|Thema|Settings|Bekijk alles|Alles|Alle|Meer|Geschiedenis|Proefknop|Afspelen|Pauzeren|Pauze|Hervatten|Volledig scherm|Play|Pause|Vooruit|Terugspoelen|Lijst|Raster|Zoekopdracht|Zoekbalk|Sorteren|Filteren|Zoekresultaten|More options|Afbeeldingen|Video's|Video's bekijken|Meer tonen|Volgende video|Vorige video|Volgende pagina|Vorige pagina|Volledig scherm afsluiten|Fullscreen|Exit fullscreen|Images|Videos|Next video|Previous video|Search results""".split('|')
LABELS={x.casefold():x for x in CANON}
SPLIT=re.compile(r'(?:[.,]\s*|\s+)(?:en\s+)?(?:dan |daarna |vervolgens )?(?=(?:open|ga|tik|klik|druk|kies|navigeer|stop)\b)')
STEP=re.compile(r'(?:(?:open|kies) (?:daarna |vervolgens )?|(?:tik|klik|druk) (?:daarna )?op |(?:ga|navigeer) (?:daar |dan |daarna )?naar )(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?(.+)')
END=re.compile(r'stop (?:zodra|als|wanneer) (?:je (?:(?:de|het) )?(?:(?:knop|tabblad) )?(.+) ziet|(?:(?:de|het) )?(?:knop )?(.+) (?:zichtbaar|in beeld) is)')
def norm(text):
    text=re.sub(r"(?<=\w)’(?=\w)",chr(39),text)
    return ' '.join(text.replace('‘','').replace('’','').replace('"','').casefold().split())
class Route:
    def __init__(self,steps,tap=False):
        self.steps=steps;self.at=0;self.receipt='';self.diverted=False
        self.tap=tap
        self.marker=steps[-1][1] if steps[-1][0]=='visible' else ''
    def reached(self,req):
        # A visible stop condition outranks the remaining menu path.
        if self.marker and len(self.matches(req,self.marker))==1:
            self.receipt=None
            return dict(action='done',index=0,x=0,y=0,value='',answer='Ik zie de knop ‘'+self.marker+'’.')
    @staticmethod
    def parse(req,immediate=False,visual=False):
        if (req['beeld'] and not visual) or req['modus']!='Bedienen' or len(req['gekozen_apps'])!=1:return None
        if req.get('eerder') or len(req['doel'])>12000 or AMBIGUOUS.search(req['doel']):return None
        text=norm(req['doel']).rstrip('.! ')
        text=re.sub(r'^(open|kies|ga|navigeer|tik|klik|druk) eerst ',r'\1 ',text)
        parts=SPLIT.split(text)
        if not 1<=len(parts)<=7 or any(not p for p in parts):return None
        steps=[]
        for i,s in enumerate(parts):
            end=END.fullmatch(s) if i==len(parts)-1 else None
            if end:
                name=LABELS.get(end[1] or end[2])
                if not name:return None
                steps.append(('visible',name));break
            op=STEP.fullmatch(s)
            if not op:return None
            if i==0 and op[1]==norm(req['actief']) and op[1] not in LABELS:
                if not s.startswith('open '):return None
                continue
            name=LABELS.get(op[1])
            if not name or ('nav',name) in steps:return None
            steps.append(('nav',name))
        if not steps or steps[0][0]!='nav' or len(steps)<2 and not immediate:return None
        if steps[-1][0]=='visible' and ('nav',steps[-1][1]) in steps:return None
        return Route(steps,parts[-1].startswith(('tik ','klik ','druk ')))
    def first(self,req):
        if self.at or req.get('bezig_met_laden') or req['vorige_stap'] not in ('',OPENED):return None
        if self.marker and self.matches(req,self.marker):return self.reached(req)
        name=self.steps[0][1]
        opts=self.matches(req,name)
        if len(opts)!=1:return None
        self.advance(name)
        return dict(action='choose',index=opts[0]['index'],x=0,y=0,value='',answer='Ik open ‘'+name+'’.')
    def accept(self,req,first):
        if self.marker and self.matches(req,self.marker):return False
        expected=self.steps[0][1]
        opts=self.matches(req,expected)
        if len(opts)!=1 or first['action']!='choose' or first['index']!=opts[0]['index']:return False
        self.advance(expected)
        return True
    @staticmethod
    def matches(req,expected):
        return [v for v in req['opties'] if v['type']=='nav' and v['label']==expected]
    def advance(self,label):
        self.diverted=False
        self.receipt='Tik op ‘'+label+'’'
        self.at+=1
    def detour(self,req,reply,replacing=False):
        """A missing explicit target can require a model-guided detour.
        No automatic retry of a failed tap. Keep only the unvisited suffix,
        and only if the expected receipt and a unique detour are available."""
        if not self.at or self.at>=len(self.steps):return False
        if replacing:
            if not self.diverted:return False
        elif req['vorige_stap']!=self.receipt:return False
        if reply['action']!='choose' or self.matches(req,self.steps[self.at][1]):return False
        chosen=req['opties'][reply['index']-1]
        kind,name=chosen['type'],chosen['label']
        if sum(o['type']==kind and o['label']==name for o in req['opties'])!=1:return False
        if kind=='scroll' and name in ('Omlaag','Omhoog'):
            self.receipt='Scroll '+name.lower()
        elif kind=='nav' and name in CANON and name not in {label for _,label in self.steps}:
            self.receipt='Tik op ‘'+name+'’'
        else:return False
        self.diverted=True
        return True
    def next(self,req):
        if not self.at or req['vorige_stap']!=self.receipt or req.get('bezig_met_laden'):return None
        if self.marker and self.matches(req,self.marker):return self.reached(req)
        if self.at>=len(self.steps):
            if self.steps[-1][0]!='nav':return None
            label=self.steps[-1][1]
            # A click receipt alone proves a literal tap, never a destination.
            if not self.tap and label not in req.get('paginakoppen',()):return None
            self.receipt=None
            message='Ik heb op ‘'+label+'’ getikt.' if self.tap else 'Ik zie de paginatitel ‘'+label+'’.'
            return dict(action='done',index=0,x=0,y=0,value='',answer=message)
        kind,label=self.steps[self.at]
        choices=self.matches(req,label)
        if len(choices)!=1:return None
        if kind=='visible':return None
        self.advance(label)
        return dict(action='choose',index=choices[0]['index'],x=0,y=0,value='',answer='Ik open ‘'+label+'’.')

def explicit_tap(goal,clause,label):
    """A condition sometimes really is the requested target. Do not turn
    'zodra Menu zichtbaar is, tik erop' into a non-interactive marker."""
    left=goal[:clause.start()].rstrip()
    right=goal[clause.end():].lstrip(' ,')
    if re.search(r'\bstop$',left) or AMBIGUOUS.search(goal):return False
    obj=r'(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?'+re.escape(label)
    action=r'(?:(?:(?:tik|klik|druk) (?:dan )?op |(?:open|kies) (?:dan )?)'+obj+r')'
    if re.search(r'(?:^|[.,] )'+action+r'$',left):return True
    direct=r'(?:(?:tik|klik|druk) (?:dan )?(?:erop|daarop|op die knop)|(?:open|kies) (?:dan )?(?:die|deze|dat tabblad|die knop))'
    return bool(re.match(r'(?:dan )?(?:'+action+'|'+direct+r')(?=[.,!]| en |$)',right))

class ConditionMemo:
    """Only exact goal/label predicates, never option indices or actions."""
    LIMIT=128
    def __init__(self):self.clear()
    def clear(self):
        self.raw=None;self.goal='';self.enabled=False;self.final=set();self.labels={}
    def begin(self,goal):
        if self.raw==goal:return
        self.clear();self.raw=goal;self.goal=norm(goal)
        self.enabled=bool(re.search(r'\b(?:zodra|als|wanneer|totdat|tot)\b',self.goal))
        if self.enabled:self.final=set(terminal(self.goal))
    def protects(self,label):
        label=norm(label)
        if label not in self.labels:
            if len(self.labels)>=self.LIMIT:self.labels.clear()
            goal=self.goal
            if not label or label not in goal:self.labels[label]=False
            elif LABELS.get(label) in self.final:self.labels[label]=True
            else:
                pat=(r'\b(?:zodra|als|wanneer|totdat|tot) (?:je )?(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?'
                     +re.escape(label)+r' (?:zichtbaar (?:is|wordt)|in beeld (?:is|komt)|ziet)\b')
                self.labels[label]=any(not explicit_tap(goal,m,label) for m in re.finditer(pat,goal))
        return self.labels[label]

def conditions(request,memo=None):
    """Turn a visible navigation label used as a condition into evidence.
    An index stays stable and the model cannot click that label by mistake."""
    if request['modus']!='Bedienen':return request
    memo=ConditionMemo() if memo is None else memo
    memo.begin(request['doel'])
    if not memo.enabled:return request
    protected={option['index'] for option in request['opties']
               if option['type'] in ('nav','review','named') and memo.protects(option['label'])}
    if not protected:return request
    choices=[dict(o,type='indicator') if o['index'] in protected else o for o in request['opties']]
    return dict(request,opties=choices)

# These are receipts from LiveAgent, never directions read from an image.
OPENED='App geopend via het gekozen starticoon.'
SAFE_TERM=re.compile(r'[\w][\w -]{0,59}',re.UNICODE)
AMBIGUOUS=re.compile(r'(?iu)\b(?:geen|niet|nooit|zonder|behalve|misschien|tenzij|eventueel|anders|alleen als|in plaats van|ofwel|negeer|ten eerste)\b|[;:@\n]')
EXTRA=re.compile(r'(?iu)\b(?:en|of|dan|daarna|als|na|daar|open|vervolgens|zodra|tik|kies|ga|zoek|vertel|vergelijk|voer|verzend|wis|stuur|klik|veeg|scroll|wachtwoord|pincode|stop|controleer|geef|help|installeer)\b|\d{7,}')
WHEN=re.compile(r'(?iu)(?:^|[.,]\s*)(?:zodra|als|wanneer) (?:je )?(?:(?:de|het) )?(?:(?:knop|tabblad) )?([^.,]{1,48}?) (?:zichtbaar (?:is|wordt)|in beeld (?:is|komt)|ziet)\s*,? (?:dan )?')
UNTIL=re.compile(r'(?iu)(?:[.,]\s*| en )stop (?:zodra|als|wanneer) (?:je )?(?:de knop |het tabblad )?([^.,]{1,60}?) (?:ziet|in beeld (?:is|zijn)|zichtbaar (?:is|zijn))$')
def terminal(goal):
    """Only explicit positive, unambiguous end markers known to the app."""
    text=norm(goal).rstrip('.! ')
    if AMBIGUOUS.search(text):return ()
    end=UNTIL.search('. '+text)
    if not end:return ()
    labels=tuple(LABELS.get(x) for x in re.split(r' en (?:de knop )?',end[1]))
    return labels if all(labels) and 1<=len(labels)<=2 and len(set(labels))==len(labels) else ()

class Opening:
    """An explicit menu path before an independent reading task.

    Unlike a standalone route this never emits a result. The model still gets
    the complete goal, the action trail and the first screen it must interpret.
    Stop on any uncertainty rather than guessing an implicit intermediate tap.
    """
    PAGES=frozenset(('Menu','Meer opties','Overzicht','Bibliotheek','Collecties','Home','Verkennen',
        'Ontdekken','Help','Informatie','Details','Info','Kaart','Library','Explore','Overview',
        'Afbeeldingen','Images','Zoekresultaten','Search results','Startpagina','More options'))
    BOUNDARY=re.compile(r'(?:[.,] *| +en +)(?:en +)?(?:(?:daarna|vervolgens|dan) +)?(?=(?:bekijk|lees|beschrijf|vergelijk|onderzoek|controleer|geef|vertel|vat|bepaal|toon|laat zien|wat|welk|welke|hoeveel|wie|waar|hoe|zoek uit|zoek naar)\b)')
    BLOCK=re.compile(r'\b(?:stop|wacht|mits|voordat|eerder|pas|alleen|of|tot|totdat|indien|zodra|als|wanneer|eerst|na goedkeuring|wellicht|tenzij|toch|bewaar|wijzig|verstuur|stuur|deel|typ|schrijf|bevestig|verwijder|installeer|verzend|bestel|betaal|verander)\b')
    def __init__(self,steps):
        self.steps=steps;self.at=0
    @classmethod
    def parse(cls,r):
        if (r['modus']!='Bedienen' or len(r['gekozen_apps'])!=1 or r.get('eerder') or
            r.get('bezig_met_laden') or r['vorige_stap'] not in ('',OPENED) or
            len(r['doel'])>4096 or AMBIGUOUS.search(r['doel'])):return
        goal=norm(r['doel'])
        # A leading "eerst" states the order of this explicit route. Keep
        # every other occurrence blocked, including conditions in the tail.
        goal=re.sub(r'^(open|kies|ga|navigeer|tik|klik|druk) eerst ',r'\1 ',goal)
        if cls.BLOCK.search(goal):return
        m=cls.BOUNDARY.search(goal)
        if not m:return
        head,tail=goal[:m.start()],goal[m.end():]
        if len(tail.split())<3 or any(x in head for x in ('?',':','!')):return
        app=norm(r['actief'])
        if not app or app in LABELS:return
        parts=SPLIT.split(head)
        if len(parts)>9:return
        steps=[]
        for i,s in enumerate(parts):
            move=STEP.fullmatch(s)
            if not move:return
            page=move[1]
            if i==0 and page==app and s.startswith('open '):continue
            if i==0 and page.endswith(' van '+app):page=page[:-len(app)-5]
            label=LABELS.get(page)
            if label not in cls.PAGES or label in steps:return
            steps.append(label)
        if steps:return cls(steps)
    def advance(self,r,progress):
        if (self.at>=len(self.steps) or r['beurt']!=self.at+1 or progress.change or progress.forbidden or
            progress.end or r.get('bezig_met_laden') or r.get('eerder') or
            self.at and (not progress.confirmed or r['vorige_stap']!='Tik op ‘'+self.steps[self.at-1]+'’'
                or progress.delta.get('zelfde_vensterbeeld') is True)):return
        label=self.steps[self.at]
        options=conditions(r)['opties']
        if any(o['type'] not in ('nav','back','scroll','search') for o in options):return
        hits=[o for o in options if o['label']==label]
        if len(hits)!=1 or hits[0]['type']!='nav':return
        self.at+=1
        return dict(action='choose',index=hits[0]['index'],x=0,y=0,value='',answer='Ik open ‘'+label+'’.')

class SearchOpening:
    """Perform a literal search before a separate read-only question.

    The native launcher may already have searched before the first frame.
    Never submit again after any receipt. Only a verified search result
    may resolve an optional exact content title on the current screen.
    """
    BLOCK=re.compile(r'\b(?:vraag|zolang|mocht|maar|vermijd|niets|annuleer|koop|wis|stort|download|'
        r'log in|druk|tik|klik|voer in|kopieer|plak|vul in|noteer|pincode|wachtwoord|sleutel|code|pin|'
        r'token|geheim|pauzeer|verboden)\b|\d{7,}',re.I)
    def __init__(self,term,title,app,previous):
        self.term,self.title,self.app=term,title,app
        self.previous=previous
        self.tick=1
    @classmethod
    def parse(cls,r):
        goal=r['doel']
        if (not r['beeld'] or r['modus']!='Bedienen' or len(r['gekozen_apps'])!=1
                or r['actief']!=r['gekozen_apps'][0] or r.get('eerder') or r['beurt']!=1
                or len(goal)>1200 or not re.match(r'^(?:zoek|vind) ',goal,re.I)
                or AMBIGUOUS.search(goal) or Opening.BLOCK.search(goal.casefold())
                or cls.BLOCK.search(goal)):return
        # Keep offsets and spelling in the user's original string.
        boundary=re.search(Opening.BOUNDARY.pattern,goal,re.I)
        if not boundary:return
        tail=goal[boundary.end():]
        if len(tail.split())<3 or re.search(r'\b(?:open|kies|zoek|vind|ga naar|navigeer|typ|maak)\b',tail,re.I):return
        parts=re.split(SPLIT.pattern,goal[:boundary.start()],flags=re.I)
        if len(parts)>2:return
        app=r['actief']
        name=re.escape(app)
        first=re.fullmatch(r'(?:zoek|vind) (?:in '+name+r' naar (.+)|naar (.+) in '+name+r')',parts[0],re.I)
        if not first:return
        term=first[1] or first[2]
        title=''
        if len(parts)==2:
            match=re.fullmatch(r'open (.+)',parts[1],re.I)
            if not match:return
            title=match[1]
        for text in filter(None,(term,title)):
            if (not re.fullmatch(r'[^\W\d_][\w-]*(?: [\w-]+){0,7}',text) or
                    not 2<=len(text)<=56 or EXTRA.search(text) or norm(text)==norm(app)):return
        if title and (norm(title) in LABELS or norm(title)==norm(term)):return
        return cls(term,title,app,r['vorige_stap'] not in ('',OPENED))
    def advance(self,r,progress):
        from live_progress import PROOF,receipt
        if (r['actief']!=self.app or r['beurt']!=self.tick or not r['beeld'] or
                r.get('bezig_met_laden') or r.get('eerder') or progress.change or progress.forbidden
                or progress.end or progress.missing or any(o['type'] in ('app','compose','write')
                for o in r['opties'])):return
        if self.tick==1 and not self.previous:
            candidates=[o for o in r['opties'] if o['type'] in ('input','search')]
            if len(candidates)!=1 or progress.trail:return
            o=candidates[0]
            if (o['type'],o['label']) not in (('input','Leeg zoekveld'),('search','Zoeken in deze app')):return
            self.tick=2
            return dict(action='choose',index=o['index'],x=0,y=0,value=self.term,answer='Ik zoek in '+self.app+'.')
        if not self.title or not progress.trail or self.tick==2 and (
                not progress.confirmed or progress.delta.get('zelfde_vensterbeeld') is not False):return
        if not any(r['vorige_stap']==receipt(kind,'',self.term,self.app)+' '+proof
                   for kind in ('input','search') for proof in PROOF):return
        hits=[o for o in r['opties'] if o['label'].casefold()==self.title.casefold()]
        if len(hits)!=1:return
        item=hits[0]
        if (item['type'] not in ('named','review') or not item.get('inhoud')
                or item.get('bevestiging') or 'rect' not in item):return
        self.tick=0
        return dict(action='choose',index=item['index'],x=0,y=0,value='',answer='Ik open ‘'+self.title+'’.')

class Followup:
    """A positive, explicit Dutch condition followed by one scoped action.
    The rest of the goal is left to the model. Fail closed on changes,
    ambiguous names, unmatched receipts, missing proof, or a switch of app."""
    def __init__(self,source,trigger,target,action,term,end,prefix,required=''):
        self.source=source;self.trigger=trigger;self.target=target;self.prefix=prefix
        self.required=required
        self.action=action;self.term=term;self.end=end;self.phase='waiting'
    @staticmethod
    def parse(req):
        if req['beeld'] or req['modus']!='Bedienen':return None
        if len(set(map(norm,req['gekozen_apps'])))!=len(req['gekozen_apps']):return None
        text=req['doel'].strip().rstrip('.')
        if AMBIGUOUS.search(text):return None
        end=UNTIL.search(text);labels=[]
        if end:
            labels=[LABELS.get(norm(x)) for x in re.split(r'(?iu) en (?:de knop )?',end[1])]
            if not all(labels) or len(labels)>2:return None
            text=text[:end.start()]
        when=WHEN.search(text);trigger='';prefix='';required=''
        if when:
            prefix=norm(text[:when.start()])
            trigger=LABELS.get(norm(when[1]))
            if not trigger:return None
            if prefix:
                # Only a named navigation receipt or finding this very same
                # label can establish a prior subgoal without a model.
                step=STEP.fullmatch(prefix)
                find=re.fullmatch(r'(?:vind|zoek|toon) (?:eerst )?(?:de knop |het tabblad )?'+
                    re.escape(norm(trigger))+r'(?: in (?:de |het )?(.+))?',prefix)
                if step:
                    required=LABELS.get(step[1])
                    if not required:return None
                elif find:
                    where=find[1]
                    source=norm(req['actief'])
                    if where and where!=source:
                        section=where.removesuffix(' van '+source)
                        required=LABELS.get(section)
                        if not required:return None
                else:return None
            text=text[when.end():].strip()
        elif not end:return None
        if not when and len(req['gekozen_apps'])!=1:return None
        selected=[]
        for app in req['gekozen_apps']:
            if not re.fullmatch(r'[\w][\w -]{0,50}',app):continue
            appname=re.escape(app)
            search=re.fullmatch(r'(?iu)zoek (?:je )?(?:in|op) '+appname+r' naar (.+)',text)
            nav=re.fullmatch(r'(?iu)ga (?:je )?(?:in|op) '+appname+r' naar (?:de knop )?(.+)',text)
            if search and SAFE_TERM.fullmatch(search[1]) and not EXTRA.search(search[1]):
                selected.append((app,'search',search[1]))
            if nav and norm(nav[1]) in LABELS:selected.append((app,'nav',LABELS[norm(nav[1])]))
        if len(selected)!=1:return None
        return Followup(req['actief'],trigger,*selected[0],labels,bool(prefix),required)
    def next(self,req,trail=()):
        if self.phase=='off':return None
        phase=self.phase;self.phase='off'
        here=req['actief'];last=req['vorige_stap']
        def unique(kind,name=''):
            a=[v for v in req['opties'] if v['type']==kind and (not name or name==v['label'])]
            return a[0]['index'] if len(a)==1 else 0
        def choice(index,answer,value=''):
            return dict(action='choose',index=index,x=0,y=0,value=value,answer=answer)
        if phase=='waiting':
            if here!=self.source:return None
            if self.trigger:
                if not unique('nav',self.trigger):
                    self.phase='waiting';return None
                if self.prefix and last in ('',OPENED):return None
                if last not in ('',OPENED,'Scroll omlaag','Scroll omhoog') and not re.fullmatch('Tik op ‘[^’]+’',last):return None
                if self.required:
                    recent=next((event for event in reversed(trail) if event['actie']!='scroll'),None)
                    if not (recent and recent['app']==here and recent['actie']=='nav' and
                            recent['keuze']==self.required and recent['effect']=='uitgevoerd'):return None
            elif last not in ('',OPENED):return None
            if here!=self.target:
                idx=unique('app',self.target)
                if not idx:return None
                self.phase='switch'
                return choice(idx,'Ik open '+self.target+'.')
        elif phase=='switch':
            if last!=OPENED:return None
        if here!=self.target:return None
        if phase=='verify':
            if self.action=='search':
                expected='Zoek ‘'+self.term+'’ in '+self.target
                if last not in (expected+' De zoekterm staat op de pagina.',expected+' De zoekterm komt voor in de tekst op de pagina.'):return None
            elif last!='Tik op ‘'+self.term+'’':return None
            if self.end:
                if not all(unique('nav',name) for name in self.end):return None
                answer='Ik zie '+' en '.join(self.end)+'.'
            elif self.action=='search':answer='Ik zie de zoekterm ‘'+self.term+'’ in '+self.target+'.'
            else:answer='Ik heb op ‘'+self.term+'’ getikt in '+self.target+'.'
            return dict(action='done',index=0,x=0,y=0,value='',answer=answer)
        idx=unique(self.action,self.term if self.action=='nav' else '')
        if not idx:return None
        self.phase='verify'
        if self.action=='search':return choice(idx,'Ik zoek in '+here+'.',self.term)
        return choice(idx,'Ik open ‘'+self.term+'’.')

class Itinerary:
    """A complete literal itinerary across approved apps, with an explicit
    visible end marker. Cache labels only. Resolve the current index each time."""
    def __init__(self,steps):
        self.steps=steps
        self.at=0
        self.expected=None
    @classmethod
    def parse(cls,r,visual=False):
        if (r['modus']!='Bedienen' or r['beeld'] and not visual or r.get('eerder') or r.get('bezig_met_laden') or
            r['vorige_stap'] not in ('',OPENED)):return
        apps={norm(a):a for a in r['gekozen_apps']}
        if len(apps)!=len(r['gekozen_apps']) or set(apps).intersection(LABELS):return
        text=norm(r['doel']).rstrip('.! ')
        if AMBIGUOUS.search(text):return
        text=re.sub(r'^(open|kies|ga|navigeer|tik|klik|druk) eerst ',r'\1 ',text)
        chunks=SPLIT.split(text)
        if not 3<=len(chunks)<=96 or len(apps)==1 and len(chunks)<=7:return
        end=END.fullmatch(chunks[-1])
        if not end:return
        target=LABELS.get(end[1] or end[2])
        if not target:return
        here=r['actief'];steps=[];used={here};visited=set()
        for i,chunk in enumerate(chunks[:-1]):
            match=STEP.fullmatch(chunk)
            if not match:return
            key=match[1]
            if key in apps:
                if not chunk.startswith(('open ','ga naar ','navigeer naar ')):return
                app=apps[key]
                if not i and here==app:continue
                if here==app:return
                steps.append((here,'app',app));here=app;used.add(app)
            else:
                label=LABELS.get(key)
                if not label or label==target or (here,label) in visited:return
                visited.add((here,label))
                steps.append((here,'nav',label))
        if not steps or used!=set(apps.values()):return
        return cls(steps+[(here,'visible',target)])
    def observe(self,r,progress):
        pending,self.expected=self.expected,None
        # A confirmed transition counts once even while its data is loading.
        # The next decision still requires a fully loaded observation.
        if (pending and progress.confirmed and not progress.change and
                progress.delta.get('zelfde_vensterbeeld') is not True and pending==r['actief']):
            self.at+=1
    def note(self):
        app,kind,label=self.steps[self.at]
        return dict(app=app,volgende=label,soort=kind,afgerond=self.at,aantal=len(self.steps))
    def choice(self,r,progress):
        app,kind,label=self.steps[self.at]
        if (r['actief']!=app or progress.change or r.get('bezig_met_laden') or
                progress.delta.get('zelfde_vensterbeeld') is True):return
        destination,_,marker=self.steps[-1]
        hits=[o for o in r['opties'] if o['type']=='nav' and o['label']==marker]
        if hits:
            if len(hits)!=1 or destination!=app:return
            return dict(action='done',index=0,x=0,y=0,value='',answer='Ik zie ‘'+marker+'’ in '+app+'.')
        if kind=='visible':return
        options=[o for o in conditions(r)['opties'] if o['label']==label]
        if len(options)!=1 or options[0]['type']!=kind or options[0]['index'] in progress.forbidden:return
        return dict(action='choose',index=options[0]['index'],x=0,y=0,value='',answer='Ik open ‘'+label+'’.')
    def remember(self,r,choice):
        if choice['action']!='choose':return
        app,kind,label=self.steps[self.at]
        option=r['opties'][choice['index']-1]
        if r['actief']==app and option['label']==label and option['type']==kind:
            self.expected=label if kind=='app' else app
