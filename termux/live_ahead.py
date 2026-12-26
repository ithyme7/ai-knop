"""One conditional navigation label, scoped to the next observation of this run."""
import re
from live_route import conditions
from live_progress import receipt

# Only structural navigation. Never a coordinate, typed string, account, app,
# arbitrary name, selected option, confirmation, write or terminal result.
PAGES=('Menu','Meer opties','Overzicht','Bibliotheek','Collecties','Ontdekken','Verkennen',
       'Help','Informatie','Info','Details','Filters','Weergave','Tabbladen','Kaart','Overview',
       'Explore','Library','Bekijk alles','Meer')
INSTRUCTION=(
    'na_openen is een VOORWAARDE voor een eventuele tweede navigatiestap. Alleen als je nu een '
    'menu of pagina opent: welke ene onderliggende navigatieknop wil je direct daarna openen ALS '
    'die nieuw en uniek verschijnt? De knop hoeft nu nog niet zichtbaar te zijn. Geef de naam '
    'uit de keuzelijst bij een duidelijk benodigde tussenstap. Kies leeg als je eerst moet lezen, '
    'iets moet vergelijken of het doel al bereikt kan zijn. Activeer nooit het resultaat zelf. '
    'De telefoon verwerpt de vervolgstap automatisch bij een afwijking. Keuzelijst: '+', '.join(PAGES))
def eligible(req):
    return (req['modus']=='Bedienen' and not req['beeld'] and not req.get('bijsturen')
        and not req.get('hercontrole') and not req.get('eerder') and not req.get('andere_ingang')
        and not any(req.get(k) for k in ('antwoord_op_vraag','eerdere_keuzes','nog_te_kiezen'))
        and any(o['type']=='nav' and o['label'] in PAGES for o in req['opties'])
        and not re.search(r'\b(?:nooit|niet|geen|zonder|stop|totdat|zodra|als(?! (?:antwoord|resultaat)\b)|wanneer|wacht|tot|tenzij)\b',req['doel'],re.I))
def stage(req,decision,target,plan):
    if target not in PAGES or decision['action']!='choose' or not eligible(req):return
    first=req['opties'][decision['index']-1]
    if first['type']!='nav' or first['label'] not in PAGES:return
    if any(o['label']==target for o in req['opties']):return
    if any(o['type'] in ('write','compose','named','input','indicator','review') for o in req['opties']):return
    if not any(not i and goal['app'] in ('',req['actief']) for i,goal in zip(plan.proofs,plan.items)):return
    return (req['beurt']+1,req['actief'],receipt('nav',first['label'],'',req['actief']),target)
def resolve(pin,req,progress):
    if not pin or req['beeld'] or req['modus']!='Bedienen':return
    tick,app,previous,label=pin
    if (tick!=req['beurt'] or app!=req['actief'] or previous!=req['vorige_stap']
        or progress.forbidden or progress.change or progress.arrived or progress.end
        or req.get('zichtbaar') or req.get('eerder')):return
    if any(r['app']==app and r['keuze']==label for r in progress.trail):return
    opts=conditions(req)['opties']
    if any(o['type'] not in ('nav','scroll','back','app','search') for o in opts):return
    hits=[o for o in opts if o['label']==label]
    if len(hits)!=1 or hits[0]['type']!='nav':return
    return dict(action='choose',index=hits[0]['index'],x=0,y=0,value='',answer='Ik open ‘'+label+'’.')

# A one-use conditional navigation request following a verified switch to
# another app. Only the model can request it. Content, controls that might
# alter a preference, ambiguous pages and returning to a source do not qualify.
ENTRY=('Overzicht','Bibliotheek','Kaart','Overview','Library','Menu','Collecties','Informatie')
UNIQUE='enige ingang'
JUMP=('Bij een wissel naar een nog niet bekeken app met een open leesdoel kun je in na_openen '
      'één voorwaardelijke ingang geven. Met "enige ingang" mag de telefoon na de wissel alleen '
      'de enige navigatieknop openen als dat een ingang tot de gevraagde informatie is. Gebruik '
      'dit voor een tussenpagina die een gegevensoverzicht moet openen. Als eerst het startscherm '
      'zelf moet worden gelezen, bij een terugkeer of bij twijfel, laat leeg. Toegestane ingangen: '+', '.join(ENTRY))
def first_choice(req,task):
    """Ask an explicit leading quantity question without waiting for a model.
    There must be a single unresolved bound on that same metric. No screen,
    inferred defaults, suggested choices or model text supply the question.
    """
    if (not task or req['beurt']!=1 or req['modus']!='Bedienen' or req.get('eerder') or
        req['vorige_stap'] or len(task.limits.unresolved)!=1 or task.answers or task.pending):return
    goal=req['doel']
    if not isinstance(goal,str) or len(goal)>4000:return
    m=re.match(r"(?iu)^\s*vraag (?:me |mij )?eerst of ik ([^.;?!\n]{3,110}) (?:wil|wens|kies)[.?!](?:\s|$)",goal)
    if not m:return
    from live_limits import PAIR,number,norm,UNITS,matches
    key=next(iter(task.limits.unresolved))
    text=norm(m[1])
    if not text.endswith(' '+key):return
    pair=PAIR.fullmatch(text[:-(len(key)+1)])
    if not pair or len(PAIR.findall(norm(goal)))!=1:return
    a,u,b,v=pair.groups()
    if u and UNITS[u]!=UNITS[v] or not matches(key,UNITS[v][0]):return
    x,y=number(a),number(b)
    if x is None or y is None or x==y or len(str(int(max(x,y))))>3:return
    return 'Wil je '+text+'?'

def same_amount(r,answer):
    # A number typed as digits can be the exact same literal choice as a
    # number written in Dutch. Require the complete pair in BOTH the user's
    # goal and the actual question, plus a unique resolved user constraint.
    from live_limits import Limits,PAIR,MEASURE,quantity,norm,UNITS,number
    value=norm(answer.get('antwoord',''))
    value=re.sub(r',? (?:graag|aub|alsjeblieft)$','',value.strip(' .!'))
    chosen=quantity(MEASURE.fullmatch(value))
    if not chosen:return False
    def pair(text):
        m=list(PAIR.finditer(norm(text)))
        if len(m)!=1:return None
        a,ua,b,ub=m[0].groups()
        if ua and UNITS[ua]!=UNITS[ub]:return None
        x,y=number(a),number(b)
        if x is None or y is None or x==y:return None
        dim,scale,_=UNITS[ub]
        return ((dim,x*scale),(dim,y*scale))
    question=answer.get('vraag','')
    requested=pair(r['doel'])
    if requested is None or requested!=pair(question) or chosen[:2] not in requested:return False
    limits=Limits(r['doel'])
    if len(limits.unresolved)!=1:return False
    n=len(limits.rules)
    limits.clarify(question,answer['antwoord'])
    return (not limits.unresolved and len(limits.rules)==n+1 and
            limits.rules[-1].hint() in r.get('harde_eisen',[]) and
            (limits.rules[-1].dimension,limits.rules[-1].threshold)==chosen[:2])

# Independent, fully negated side effects cannot themselves prevent reading
# the requested source. Any ambiguous or conditional clause still goes to
# the model. This predicate can never initiate a switch or authorize a write.
NO_EFFECT_CLAUSE=re.compile(
    r'(?:(?:wis|verwijder|verander|wijzig|verzend|verstuur|stuur|deel|publiceer|upload|koop|bestel|betaal|installeer) '
    r'(?:niets|niks|geen (?:permanente )?(?:bericht(?:en)?|berichtjes?|e-mails?|bestanden|bestand|gegevens|instellingen|aankopen|geld|apps?|documenten))'
    r'|doe geen (?:aankopen|betalingen)|zonder (?:iets )?te (?:kopen|betalen|bestellen|verwijderen|wijzigen|delen|verzenden|versturen))')
def read_only_limits(goal):
    from live_supervisor import _LIMIT,WRITE,COMPARE,CLAUSE,SENTENCE
    from live_limits import norm
    goal=norm(goal)
    if WRITE.search(goal) or not COMPARE.search(goal):return False
    parts=[s.strip() for sentence in SENTENCE.split(goal) for part in CLAUSE.split(sentence)
           for s in re.split(r'\ben (?=(?:verzend|verstuur|stuur|deel|wis|verwijder|verander|wijzig|publiceer|upload|koop|bestel|betaal|installeer|doe)\b)',part)]
    negative=[s for s in parts if _LIMIT.search(s)]
    return bool(negative) and all(NO_EFFECT_CLAUSE.fullmatch(s) for s in negative)

def same_preference(r):
    # A model may prepare one *structural* entry after resolving a literal
    # choice the user already put in the goal. Free-form follow-ups, mixed
    # answers, instructions or a different answer require a new model step.
    answer=r.get('antwoord_op_vraag')
    if not answer:return True
    if r.get('eerdere_keuzes') or not isinstance(answer,dict):return False
    value=answer.get('antwoord','').strip().casefold().rstrip('.')
    if value not in (x.casefold() for x in r['gekozen_apps']) and same_amount(r,answer):return True
    if not re.fullmatch(r'[\w-]{1,20}(?: [\w-]{1,20}){0,2}',value):return False
    if re.search(r'\b(?:ja|nee|stop|wacht|niet|nooit|zonder|geen|annuleer|behalve|later|pauze|terug|pas|alleen|open|ga|tik|kies|doe|start|zet|uit|sluit|stuur|deel|typ|gebruik|voor|na|en|of)\b',value):
        return False
    if value in (x.casefold() for x in r['gekozen_apps']):return False
    pattern=r'(?<!\w)'+re.escape(value)+r'(?!\w)'
    return bool(re.search(pattern,r['doel'].casefold()) and re.search(pattern,answer.get('vraag','').casefold()))
def no_navigation_limit(req,draft):
    goal=req['doel']
    if len(goal)>4000:return False
    if re.search(r'\b(?:stop|totdat|zodra|als|wanneer|wacht|tot(?! slot\b)|tenzij|alleen|startscherm|knoppen|menuopties|voordat|mits|indien|annuleer|behalve|pauzeer|zolang|nergens|nergens op|niemand|onder geen beding|geen enkele|don.t|never|avoid|except)\b',goal,re.I):return False
    if not re.search(r'\b(?:nooit|niet|geen|zonder|niets|niks|vermijd)\b',goal,re.I):return True
    # A separately scoped ban on sending or deleting must remain in force,
    # including for the model. It cannot grant an app, a write or an action.
    # This permits only the existing single structural entry into a source.
    if not draft:return read_only_limits(goal)
    from live_supervisor import scoped_note
    if not scoped_note(goal):return False
    for clause in re.split(r'[.!?;]',goal):
        if re.search(r'\b(?:niet|geen|zonder|nooit|niets|niks|vermijd)\b',clause,re.I) and re.search(
            r'\b(?:open\w*|druk\w*|navigeer\w*|kies\w*|klik\w*|ga|tik\w*|menu\w*|knop\w*|tabblad|wissel\w*|bekijk\w*|lees\w*|voor|eerst|blijf|start\w*)\b',clause,re.I):return False
    return True
def crossing(req,draft=False):
    return (req['modus']=='Bedienen' and req['beeld'] and not req.get('bijsturen')
        and not req.get('hercontrole') and not req.get('herstelroute') and not req.get('eerder')
        and same_preference(req) and not req.get('reeks') and not req.get('bezig_met_laden')
        and any(o['type']=='app' for o in req['opties'])
        and no_navigation_limit(req,draft))
def stage_entry(req,choice,target,plan,draft=False):
    if target not in (*ENTRY,UNIQUE) or choice['action']!='choose' or not crossing(req,draft):return
    first=req['opties'][choice['index']-1];app=first['label']
    if (first['type']!='app' or app==req['actief'] or app not in req['gekozen_apps'] or
        not re.search(r'(?<!\w)'+re.escape(app)+r'(?!\w)',req['doel'],re.I) or
        any(x['app']==app for x in plan.facts.values())):return
    if not any(not i and goal['app']==app and goal.get('soort')=='lezen' for i,goal in zip(plan.proofs,plan.items)):return
    preference=req.get('antwoord_op_vraag',{}).get('antwoord','')
    return (req['beurt']+1,app,receipt('app',app,'',req['actief']),target,preference)

# First-party navigation on one approved picture-enabled app. Alternatives
# are translations of one structural destination. The next observation,
# not a probability or a coordinate, decides whether any is applicable.
TWINS={'Afbeeldingen':('Afbeeldingen','Images'),'Video’s':("Video's",'Videos'),
       'Bibliotheek':('Bibliotheek','Library'),'Overzicht':('Overzicht','Overview'),
       'Verkennen':('Verkennen','Explore'),'Zoekresultaten':('Zoekresultaten','Search results')}
VISUAL=tuple(dict.fromkeys((*PAGES,*TWINS)))
VIEW_RULE=('Optioneel na_openen: voorspel één noodzakelijke tussenpagina na je stap. '
           'De telefoon opent die alleen als de overeenkomstige navigatieknop nieuw en uniek '
           'verschijnt. Ook de vertaling telt. Laat leeg bij twijfel, als je het volgende '
           'scherm eerst moet beoordelen, of als het doel al bereikt kan zijn. Opties: '+', '.join(VISUAL))
UNCERTAIN=re.compile(r"\b(?:nooit|niet|geen|zonder|stop|totdat|zodra|als|wanneer|wacht|tot|tenzij|alleen|indien|of|behalve|voordat|eerst|voorkeur|anders|mogelijk|knoppen|menuopties|startscherm)\b",re.I)
def visual(req):
    return (req['modus']=='Bedienen' and req['beeld'] and len(req['gekozen_apps'])==1 and
        req['actief']==req['gekozen_apps'][0] and not any(req.get(k) for k in (
            'eerder','reeks','bezig_met_laden','bijsturen','herstelroute','hercontrole','andere_ingang',
            'antwoord_op_vraag','eerdere_keuzes','nog_niet_zichtbaar')) and not UNCERTAIN.search(req['doel']))
def predict(req):
    return visual(req) and any(o['type'] in ('input','search') or o['type']=='nav' and o['label'] in PAGES
                               for o in req['opties'])
def stage_view(req,choice,target,plan):
    if target not in VISUAL or choice['action']!='choose' or not predict(req):return
    first=req['opties'][choice['index']-1]
    kind,name=first['type'],first['label']
    if kind=='nav':
        if name not in PAGES or any(o['type'] not in ('nav','scroll','back','search') for o in req['opties']):return
    elif kind not in ('input','search') or not choice.get('value'):return
    if sum(o['type']==kind and o['label']==name for o in req['opties'])!=1:return
    labels=TWINS.get(target,(target,))
    if any(o['label'] in labels for o in req['opties']):return
    if not any(not i and goal['app'] in ('',req['actief']) and goal.get('soort') in ('lezen','openen')
               for i,goal in zip(plan.proofs,plan.items)):return
    # A query need not be copied into memory or a file. Progress already
    # binds the exact receipt, text and destination to this pending action.
    return ('view',req['beurt']+1,req['actief'],kind,name,labels)
def resolve_view(pin,r,progress):
    if not pin or len(pin)!=6 or pin[0]!='view' or not visual(r) or not progress.confirmed:return
    _,tick,app,kind,name,labels=pin
    if (tick!=r['beurt'] or app!=r['actief'] or progress.forbidden or progress.change or progress.arrived or
        progress.end or not progress.trail or r.get('zichtbaar') or
        progress.delta.get('zelfde_vensterbeeld') is True):return
    row=progress.trail[-1]
    if row['actie']!=kind or row['app']!=app or row['keuze']!=name:return
    if kind in ('input','search') and row.get('effect')!='zoekterm op pagina':return
    if any(t['app']==app and t['keuze'] in labels for t in progress.trail):return
    opts=conditions(r)['opties']
    if any(o['type'] not in ('nav','back','search','scroll') for o in opts):return
    matches=[o for o in opts if o['label'] in labels]
    if len(matches)!=1 or matches[0]['type']!='nav':return
    hit=matches[0]
    return dict(action='choose',index=hit['index'],x=0,y=0,value='',answer='Ik open ‘'+hit['label']+'’.')

def resolve_entry(pin,r,progress,preference='',draft=False):
    if not pin or not crossing(r,draft) or not progress.confirmed:return
    if len(pin)!=5 or pin[-1]!=preference:return
    tick,app,previous,label,_=pin
    if (tick!=r['beurt'] or app!=r['actief'] or previous!=r['vorige_stap']
        or progress.forbidden or progress.change or progress.end or r.get('zichtbaar')
        or not progress.trail or progress.trail[-1].get('actie')!='app'
        or any(t['app']==app for t in progress.trail)):return
    opts=[o for o in conditions(r)['opties'] if o['type'] not in ('app','back')]
    if len(opts)!=1 or opts[0]['type']!='nav' or opts[0]['label'] not in ENTRY:return
    hit=opts[0]
    if label!=UNIQUE and hit['label']!=label:return
    return dict(action='choose',index=hit['index'],x=0,y=0,value='',answer='Ik open ‘'+hit['label']+'’.')
