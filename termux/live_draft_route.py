"""A disposable draft, offered by the model during one approved app switch.

The app never receives text at the switch or at compose. It must still present
a fresh, eligible empty editor after creating a new note. Android validates the
location and value again at dispatch and reads back the result independently.
"""
import re
from live_route import OPENED
from live_progress import receipt
from live_supervisor import draft_goal
from live_objectives import Incomplete

NEW='Nieuwe notitie'
COMPOSE=frozenset(('Nieuwe notitie','Notitie maken','Notitie toevoegen','Een notitie maken',
                   'Nieuwe notitie maken','New note','Create note','Add note','Take a note'))
EXPLICIT=re.compile(r'\b(?:maak|schrijf|noteer|zet)\b[^.!?;]{0,80}\been nieuwe notitie\b',re.I)
CONDITIONAL=re.compile(r'\b(?:stop|wacht|mits|voordat|indien|zodra|als|wanneer|tenzij|behalve|bestaande|corrigeer|herschrijf|aanpassen|bewerk|toestemming|akkoord|vraag me|keuring|bewerkte|pas na|bespreek)\b',re.I)
def grant(op,request):
    idx=op.get('draftRoute')
    apps=request['gekozen_apps']
    if (type(idx) is not int or len(set(apps))!=len(apps) or not 1<=idx<len(apps)
        or not op.get('task') or op.get('fastView') is not True or op.get('ahead') is not True
        or not request['beeld'] or request.get('eerder') or request['modus']!='Bedienen'):return ''
    goal=request['doel']
    if not draft_goal(goal) or not EXPLICIT.search(goal) or CONDITIONAL.search(goal):return ''
    return apps[idx]

def allowed(req,plan,app):
    if (not app or not plan or not plan.typed or not plan.items or req['actief']==app or
        plan.finish not in ('',app) or plan.corrected or not req['beeld'] or
        any(req.get(k) for k in ('eerder','reeks','bezig_met_laden','bijsturen','herstelroute',
            'hercontrole','andere_ingang','antwoord_op_vraag','eerdere_keuzes','nog_niet_zichtbaar'))):return False
    if sum(o['type']=='app' and o['label']==app for o in req['opties'])!=1:return False
    if any(f['app']==app for f in plan.facts.values()):return False
    writes=[i for i in plan.items if i.get('soort')=='invoeren']
    if len(writes)!=1 or writes[0]['app']!=app:return False
    # Every explicitly chosen source must have a separate checked objective.
    return set(req['gekozen_apps'])-{app}=={i['app'] for i in plan.items if i.get('soort')=='lezen'}

def instruction(app):
    return ('Voor de overstap naar '+app+' mag je de nieuwe notitie voorbereiden nadat ALLE bronnen zijn gelezen. '
            'Kies de app met choose. Zet na_openen exact op "Nieuwe notitie" en geef tegelijk in value de definitieve '
            'gevraagde tekst in één regel, maximaal 350 tekens. De telefoon controleert de overstap, maakt alleen een '
            'nieuwe notitie en controleert het lege veld apart. Bij twijfel geen voorbereiding.')

class Draft:
    # Not serializable by the link or diagnostic recorder. At most two new
    # observations, scoped to this Brain. No retries or alternate selectors.
    __slots__=('tick','app','text','proofs','receipt','phase')
    def __init__(self,req,plan,app,value):
        self.tick=req['beurt']+1
        self.app=app
        self.text=value
        self.proofs=tuple(plan.proofs)
        self.receipt=OPENED
        self.phase='app'
    @classmethod
    def stage(cls,req,plan,app,decision,value):
        from live_brain import valid
        if not allowed(req,plan,app) or decision.get('action')!='choose':return
        opt=req['opties'][decision['index']-1]
        if opt['type']!='app' or opt['label']!=app:return
        if (not valid(value,350) or len(value.encode('utf-16-le'))>700 or value!=value.strip() or
            any(not n for i,n in zip(plan.items,plan.proofs) if i['soort']!='invoeren')):return
        return cls(req,plan,app,value)
    def advance(self,r,progress,task,plan,app):
        if (app!=self.app or not r['beeld'] or r['actief']!=app or r['beurt']!=self.tick or
            r['vorige_stap']!=self.receipt or r.get('bezig_met_laden') or r.get('eerder') or
            progress.change or progress.forbidden or progress.end or not progress.confirmed or
            not progress.trail or progress.trail[-1]['actie']!=self.phase or
            progress.delta.get('zelfde_vensterbeeld') is True or not plan or plan.corrected or
            self.proofs!=tuple(plan.proofs) or task.answer or task.pending or not task.writing or
            task.destination not in ('',app) or any(source!=app for source in task.open) or
            task.search_pending or task.search and not task.lookup_at):return None,None
        if self.phase=='app' and progress.trail[-1].get('keuze')!=app:return None,None
        if task.limits.conflict(self.text):return None,None
        controls=[o for o in r['opties'] if o['type'] in ('compose','write','input')]
        if len(controls)!=1:return None,None
        target=controls[0]
        if self.phase=='app':
            if target['type']!='compose' or target['label'] not in COMPOSE:return None,None
            self.receipt=receipt('compose',target['label'],'',app)
            self.phase='compose';self.tick+=1
            return dict(action='choose',index=target['index'],x=0,y=0,value='',answer='Ik open een nieuwe notitie.'),self
        if self.phase!='compose' or target['type']!='write' or target['label']!='Leeg tekstveld':return None,None
        result=dict(action='choose',index=target['index'],x=0,y=0,value=self.text,answer='Ik vul de nieuwe notitie in.')
        # Use the same typed proof checks as a fresh model choice. Task.assess
        # subsequently runs all normal destination and numerical checks.
        try:plan.accept(r,dict(result,bewijs=list(self.proofs)))
        except Incomplete:return None,None
        return result,None
