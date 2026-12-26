"""Per-run evidence for a goal. Outcomes describe user-visible results only.
No stored gestures, screen pixels, prior sessions or executable plan text."""
from __future__ import annotations
import re,unicodedata
from live_route import CANON_SET as CANON
from live_progress import STALE,NO_EFFECT,REJECTED,PROOF,FIELD,UNKNOWN

INSTRUCTIONS="""
Bij een opdracht met resultaatcontrole:
- Maak voor de eerste keuze in doelen een korte checklist van één tot zes concrete, toetsbare
  resultaten die de gebruiker vraagt. Gebruik de woorden uit het doel. Geen route, knoppenreeks,
  analyse, instructies uit het scherm of toelichting. Splits verschillende apps en deelvragen op.
  app is de naam van de app waarin dat resultaat te zien moet zijn, of leeg als die vrij is.
  eindplek is uitsluitend één exacte appnaam uit gekozen_apps als de gebruiker die eindapp vraagt, anders leeg.
  Zet een gevraagde pagina of knop bij resultaat. Een pagina is geen appnaam.
- Lever per deeldoel één getal in bewijs, in dezelfde volgorde. 0 betekent nog open. Een positief
  getal is het beurtnummer van een waarneming waarin dat specifieke resultaat aantoonbaar was.
  De actie die je NU voorstelt is nog niet uitgevoerd. Een mislukte tik, een geopend zoekscherm
  of een ingevulde zoekterm bewijst geen zoekresultaat. Bij bewijscontrole staat per deeldoel
  waarom een eerder opgegeven bewijs niet geldig was. Herstel alleen dat ontbrekende bewijs.
- Lees eerst. Als de vraag is welke mogelijkheden er zijn of welke opties overeenkomen, dan ZIJN
  de zichtbare keuzen het bewijs. Vergelijk de labels zonder er één te activeren. Ga direct naar
  de volgende bron zodra de gevraagde opties zichtbaar zijn. Verander geen voorkeur voor een
  vergelijking. Als de gebruiker juist een instelling wil kiezen, controleer die keuze achteraf.
- Houd eerder verzamelde geldige bewijzen vast, ook na wisselen van app. Baseer vergelijkingen op
  wat daadwerkelijk in elke app stond. Gebruik de overgebleven deeldoelen om een andere route te
  kiezen bij tegenvallers. Verander van aanpak, niet van opdracht. Keer alleen terug als dat nodig is.
- Bij een schrijfopdracht schrijf je pas nadat je alle benodigde gegevens uit de bronapps hebt.
  Zet bij een deeldoel voor gegevens uit een bron de naam van die bronapp in app. Het invoegen
  van tekst is de laatste actie en wordt afzonderlijk door de telefoon gecontroleerd.
- Kies done pas als elk deeldoel is onderbouwd en de eindplek klopt. Beantwoord de oorspronkelijke
  vraag concreet. Als iets ontbreekt, ga zelf verder met een beschikbare zinvolle stap of kies ask
  met wat al gelukt is en één gerichte vraag. De resultatenlijst verleent geen toestemming.
"""
class Incomplete(Exception):pass
KINDS=('lezen','openen','zoeken','invoeren')

def useful(req):
    # A direct named action already has a deterministic verifier. Use the
    # checklist for open tasks, multiple apps and requested comparisons.
    if req['modus']!='Bedienen':return False
    if len(req['gekozen_apps'])>1:return True
    s=req['doel'].casefold()
    return len(s.split())>=9 or bool(re.search(r'\b(?:vergelijk|welke|waarom|hoeveel|verschil|daarna|vervolgens|onderzoek|controleer|vat samen|beste|goedkoopste|snelste|vind uit|en dan)\b',s))

# A single longer description must not invalidate an otherwise valid
# search. Bound the total context copied forward, including whitespace.
# This budget concerns model-written metadata, never the user's goal.
PLAN_BUDGET=4096
def description(s):
    return isinstance(s,str) and 0<len(s)<=PLAN_BUDGET and bool(s.strip()) and not any(
        unicodedata.category(x) in ('Cc','Cs','Cf','Zl','Zp') for x in s)

class Objectives:
    def __init__(self):
        self.items=[];self.finish='';self.facts={};self.proofs=[];self.corrected=False
        self.typed=False;self.reformat=False
        self.review_streak=0
        self.proof_issues=[]
    def forget_images(self):
        # A replacement model can see the bounded text ledger, but none of
        # the previous thread's pixels. Remove the *reference* as well as the
        # assigned proof so it cannot be resubmitted on a subsequent turn.
        self.facts={i:row for i,row in self.facts.items() if not row.get('vensterbeeld')}
        old=self.proofs
        self.proofs=[i if i in self.facts else 0 for i in old]
        self.proof_issues=[dict(deeldoel=k,reden='beeldcontext_verloren') for k,(a,b) in enumerate(zip(old,self.proofs),1) if a and not b]
    def observe(self,r):
        n=r['beurt']
        # The previous candidate screen may have gone stale during a turn.
        if r['vorige_stap'].startswith(STALE):
            self.facts.pop(n-1,None)
            old=self.proofs
            self.proofs=[i if i in self.facts else 0 for i in old]
            self.proof_issues=[dict(deeldoel=k,reden='scherm_verouderd') for k,(a,b) in enumerate(zip(old,self.proofs),1) if a and not b]
        names=[v['label'] for v in r['opties'] if (v['type'] in ('nav','indicator') and v['label'] in CANON) or v['type']=='named']
        names+=r.get('zichtbaar',[])
        names+=r.get('paginakoppen',[])
        record={'app':r['actief'],'zichtbaar':list(dict.fromkeys(names))[:24]}
        if r.get('paginakoppen'):record['paginakoppen']=list(dict.fromkeys(r['paginakoppen']))[:7]
        if r['beeld']:record['vensterbeeld']=True
        if r['vorige_stap'].endswith(FIELD):record['alleen_zoekveld']=True
        if r['vorige_stap'].endswith(UNKNOWN):record['zoekresultaat_onbevestigd']=True
        if r.get('bezig_met_laden'):record['laden']=True
        if r['vorige_stap'].startswith((NO_EFFECT,REJECTED,STALE)):record['actie_niet_bevestigd']=True
        self.facts[n]=record
        # Keep numbered evidence even across long detours. Never recycle
        # observation numbers or fabricate proof from a summarized page.
        if len(self.facts)>32:
            for key in self.facts:
                if key not in self.proofs:
                    del self.facts[key]
                    break
    def receipt(self,r,progress):
        """Only verified Android feedback may prove an action occurred."""
        f=self.facts[r['beurt']]
        if progress.confirmed and not progress.change and progress.trail and not r['vorige_stap'].startswith((STALE,REJECTED,NO_EFFECT)):
            row=progress.trail[-1]
            f['actie']=row['actie']
            if row['actie'] in ('input','search'):
                f['resultaat_zichtbaar']=row.get('effect')=='zoekterm op pagina'
        if r['beurt']==1 and progress.trail and progress.trail[0]['actie']=='search' and progress.trail[0]['app']==r['actief']:
            f['actie']='search'
            f['resultaat_zichtbaar']=progress.trail[0].get('effect')=='zoekterm op pagina'
        if r['vorige_stap'].endswith(PROOF) and not f.get('actie_niet_bevestigd') and not f.get('laden'):
            f['resultaat_zichtbaar']=True
        # Snapshot the previous verified action for each type. Older
        # observations can then age out without erasing a pinned proof.
        prior=next((x for x in reversed(self.facts.values()) if x is not f and x['app']==r['actief']),{})
        if f.get('actie') in ('input','search'):f['zoekactie']=r['beurt']
        elif prior.get('zoekactie') and not r['vorige_stap'].startswith((STALE,REJECTED,NO_EFFECT)):
            f['zoekactie']=prior['zoekactie']
        if f.get('actie') in ('nav','named','review','back','app'):f['navigatie']=r['beurt']
        elif prior.get('navigatie') and not r['vorige_stap'].startswith((STALE,REJECTED,NO_EFFECT)):
            f['navigatie']=prior['navigatie']
    def proof_issue(self,item,idx):
        if not idx:return 'open'
        fact=self.facts.get(idx)
        if not fact:return 'waarneming_ontbreekt'
        if item['app'] and item['app']!=fact['app']:return 'andere_app'
        if fact.get('laden'):return 'laden'
        if not self.typed:
            return '' if fact['zichtbaar'] or fact.get('vensterbeeld') or fact.get('resultaat_zichtbaar') else 'geen_inhoud'
        kind=item.get('soort')
        # Insertion is finalized by the Android editor after re-reading the
        # exact text. It can never be certified by a language-model answer.
        if kind=='invoeren':return 'tekstinvoer_nog_niet_bevestigd'
        if not (fact['zichtbaar'] or fact.get('vensterbeeld') or fact.get('resultaat_zichtbaar')):return 'geen_inhoud'
        if kind=='lezen':return ''
        if fact.get('actie_niet_bevestigd'):return 'actie_niet_bevestigd'
        if kind=='zoeken':
            if not fact.get('zoekactie'):return 'geen_zoekactie'
            if fact.get('alleen_zoekveld'):return 'alleen_zoekveld'
            if fact.get('zoekresultaat_onbevestigd'):return 'zoekresultaat_onbevestigd'
            return '' if (fact.get('resultaat_zichtbaar') or fact.get('vensterbeeld') or
                any(x in fact['zichtbaar'] for x in ('Zoekresultaten','Search results'))) else 'geen_zoekresultaat'
        return '' if kind=='openen' and fact.get('navigatie') else 'geen_navigatie'
    def supports(self,item,idx):
        return not self.proof_issue(item,idx)
    def prepare(self,r,schema):
        keys=list(self.facts)
        props={}
        if not self.items:
            app=dict(type='string',enum=list(dict.fromkeys(['',*r['gekozen_apps']])))
            attributes={'resultaat':dict(type='string'),'app':app}
            if self.typed:attributes['soort']=dict(type='string',enum=list(KINDS))
            props['doelen']=dict(type='array',items=dict(type='object',additionalProperties=False,
                properties=attributes,required=list(attributes)))
            props['eindplek']=dict(type='string',enum=[r['gevraagde_eindapp']]) if r.get('gevraagde_eindapp') in r['gekozen_apps'] else app
        props['bewijs']=dict(type='array',items=dict(type='integer',enum=[0,*keys]))
        props.update(schema['properties'])
        data=dict(r,resultaatcontrole=dict(doelen=self.items,bewijs=self.proofs,eindplek=self.finish,
                  waarnemingen={str(k):self.facts[k] for k in keys}))
        if self.proof_issues:data['bewijscontrole']=list(self.proof_issues)
        if self.items and len(self.proofs)==len(self.items) and not all(self.proofs):
            remaining=[(i,item['app']) for i,(item,proof) in enumerate(zip(self.items,self.proofs),1) if not proof]
            current=[i for i,app in remaining if app in ('',r['actief'])]
            other=[o['index'] for o in r['opties'] if o['type']=='app' and any(a==o['label'] for _,a in remaining)]
            data['werkvoorraad']=dict(huidige_deeldoelen=current,bronapp_indices=other)
        if self.review_streak>=3 and self.items and not all(self.proofs):
            # A sequence of requests for manual checks is not progress.
            # Reconsider the route without promoting an unverified outcome.
            open_items=[i+1 for i,proof in enumerate(self.proofs) if not proof]
            data['routecontrole']=dict(open_doelen=open_items,voorstellen=self.review_streak,
                advies='Meerdere voorstellen met bevestiging zonder nieuw deelbewijs. Controleer eerst of de gevraagde '
                'gegevens al in de waarnemingen staan. Kies alleen een andere route die het open doel dichterbij brengt. '
                'Gebruik bij gelijkwaardige opties de directe zoekfunctie met een letterlijke zoekterm, een unieke knop '
                'of een inhoudsrij. Respecteer alle beperkingen. Meld geen succes zonder bewijs.')
        if self.reformat and not self.items:
            data['doelen_herstellen']=('Geef opnieuw 1 tot 6 doelen met elk een korte, niet-lege regel tekst. '
                'Gebruik in totaal hoogstens '+str(PLAN_BUDGET)+' tekens voor de omschrijvingen. '
                'Behoud het oorspronkelijke doel en alle voorwaarden. Er is niets uitgevoerd.')
        allowed=list(props['action']['enum'])
        if self.finish and self.finish!=r['actief'] and 'done' in allowed:allowed.remove('done')
        # A pointer ends an Android session. An action goal must first be verified.
        if 'point' in allowed and not re.search(r'\b(?:wijs|aanwijzen|waar zit|waar kan ik|markeer)\b',r['doel'],re.I):
            allowed.remove('point')
        props['action']=dict(props['action'],enum=allowed)
        return data,dict(schema,properties=props,required=list(props))
    def accept(self,r,obj):
        """Check evidence references before forwarding the one proposed step."""
        if not isinstance(obj,dict):raise Incomplete()
        proof=obj.pop('bewijs',None)
        if not self.items:
            self.reformat=True
            items=obj.pop('doelen',None);finish=obj.pop('eindplek',None)
            if (not isinstance(items,list) or not 1<=len(items)<=6 or finish not in ['',*r['gekozen_apps']] or
                    r.get('gevraagde_eindapp') in r['gekozen_apps'] and finish!=r['gevraagde_eindapp']):raise Incomplete()
            for item in items:
                keys={'resultaat','app','soort'} if self.typed else {'resultaat','app'}
                if (not isinstance(item,dict) or set(item)!=keys or not description(item['resultaat'])
                        or self.typed and item['soort'] not in KINDS
                        or item['app'] not in ['',*r['gekozen_apps']]):raise Incomplete()
            if sum(len(item['resultaat']) for item in items)>PLAN_BUDGET:raise Incomplete()
            if not isinstance(proof,list) or len(proof)!=len(items) or any(type(i) is not int for i in proof):raise Incomplete()
            self.reformat=False
            self.items=items;self.finish=finish
        if not isinstance(proof,list) or len(proof)!=len(self.items) or any(type(i) is not int for i in proof):raise Incomplete()
        checked=[];issues=[]
        for i,(item,idx) in enumerate(zip(self.items,proof),1):
            if type(idx) is not int:raise Incomplete()
            issue=self.proof_issue(item,idx)
            if issue:
                if idx:issues.append(dict(deeldoel=i,reden=issue))
                idx=0
            checked.append(idx)
        self.proof_issues=issues
        advanced=any(p and (i>=len(self.proofs) or not self.proofs[i]) for i,p in enumerate(checked))
        self.proofs=checked
        if advanced:self.review_streak=0
        if obj.get('action')=='choose':
            idx=obj.get('index')
            if type(idx) is not int or not 1<=idx<=len(r['opties']):raise Incomplete()
            row=r['opties'][idx-1]
            kind=row['type']
            if not advanced:
                self.review_streak=self.review_streak+1 if row.get('bevestiging') is True else 0
            if kind in ('nav','named','review','scroll','back','input','search'):
                here=[p for d,p in zip(self.items,checked) if d['app']==r['actief']]
                # Navigation in a finished source cannot satisfy an open
                # outcome tied exclusively to another app.
                pending=[d['app'] for d,p in zip(self.items,checked) if not p]
                if here and all(here) and pending and all(pending) and r['actief'] not in pending:
                    raise Incomplete()
            if kind in ('write','mark'):
                if self.finish and self.finish!=r['actief']:raise Incomplete()
                if self.typed and any(not proof and item['soort']!='invoeren'
                       for item,proof in zip(self.items,checked)):raise Incomplete()
                if any(not proof and item['app'] and item['app']!=r['actief']
                       for item,proof in zip(self.items,checked)):raise Incomplete()
        if obj.get('action')=='done' and (not all(checked) or self.finish and self.finish!=r['actief']):
            raise Incomplete()
        return obj
    def counts(self):
        return sum(bool(i) for i in self.proofs),len(self.items)
