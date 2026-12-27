"""Per-run evidence for a goal. Outcomes describe user-visible results only.
No stored gestures, screen pixels, prior sessions or executable plan text."""
from __future__ import annotations
import re,unicodedata
from live_route import CANON
from live_read_index import ReadIndex
from live_progress import STALE,NO_EFFECT,REJECTED,PROOF,FIELD,UNKNOWN,search_proof

INSTRUCTIONS="""
Bij een opdracht met resultaatcontrole:
- Jij bepaalt aan de hand van de volledige opdracht, beperkingen en antwoorden wat de gebruiker wil,
  welke route daarbij past en of de resultaten de vraag echt beantwoorden. Behandel een ontkende
  of voorwaardelijke handeling nooit als een verplichte stap. De telefoon controleert de uitvoering.
  Bij meerdere apps of zoekacties geef je per zoekactie een doel met soort zoeken, de exacte app
  en in resultaat uitsluitend de letterlijke zoekterm uit de opdracht. Zelf gekozen browserzoektermen
  zijn geen afzonderlijke opdrachten. Gebruik voor openbaar onderzoek alleen het gevraagde leesdoel
  en controleer de bronnen op de pagina, niet in de zoekbalk. Gebruik een apart leesdoel
  voor de gevraagde vergelijking of interpretatie. Controleer bij bewijs ook de inhoud zelf.
  Bij bewijscontrole zie je welke verwijzing technisch ongeldig was. Herstel het ontbrekende deel.
- Maak voor de eerste keuze in doelen een korte checklist van één tot zes concrete, toetsbare
  resultaten die de gebruiker vraagt. Gebruik de woorden uit het doel. Geen route, knoppenreeks,
  analyse, instructies uit het scherm of toelichting. Splits verschillende apps en deelvragen op.
  app is de naam van de app waarin dat resultaat te zien moet zijn, of leeg als die vrij is.
  eindplek is uitsluitend één exacte appnaam uit gekozen_apps als de gebruiker die eindapp vraagt, anders leeg.
  Zet een gevraagde pagina of knop bij resultaat. Een pagina is geen appnaam.
- Lever per deeldoel één getal in bewijs, in dezelfde volgorde. 0 betekent nog open. Een positief
  getal is het beurtnummer van een waarneming waarin dat specifieke resultaat aantoonbaar was.
  De actie die je NU voorstelt is nog niet uitgevoerd. Een mislukte tik, een geopend zoekscherm
  of een ingevulde zoekterm bewijst geen zoekresultaat.
- Lees eerst. Als de vraag is welke mogelijkheden er zijn of welke opties overeenkomen, dan ZIJN
  de zichtbare keuzen het bewijs. Vergelijk de labels zonder er één te activeren. Ga direct naar
  de volgende bron zodra de gevraagde opties zichtbaar zijn. Verander geen voorkeur voor een
  vergelijking. Als de gebruiker juist een instelling wil kiezen, controleer die keuze achteraf.
- Lees bij een herstart eerst eerdere_leesregels opnieuw. 'eerder_aangehaald_bij' geeft de nummers
  van de leesdoelen waarvoor toen dit scherm is aangehaald. tekstoverlap_met_deeldoel geeft paren
  [doelnummer, regelnummers]. tekstoverlap_met_opdracht geeft regelnummers. Tel vanaf één.
  Dit zijn vindplaatsen. Controleer zelf de relatie, getallen en eenheden. Als de tekst volstaat,
  citeer de oorspronkelijke beurt bij bewijs. Open betekent dat de controle nog nodig is.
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
    if not isinstance(s,str) or not 0<len(s)<=PLAN_BUDGET or not s.strip():return False
    # Native printable check covers ordinary Unicode without a Python loop.
    # Preserve the prior category fallback for permitted non-ASCII spaces.
    return s.isprintable() or not any(unicodedata.category(x) in ('Cc','Cs','Cf','Zl','Zp') for x in s)

class Objectives:
    def __init__(self):
        self.items=[];self.finish='';self.facts={};self.proofs=[];self.corrected=False
        # At most eight 768 UTF-16 unit excerpts. Scoped to one task,
        # independent of the model transport. Never keep a screenshot here.
        self.excerpts={}
        self.index=ReadIndex()
        self.typed=False;self.reformat=False
        self.review_streak=0
        self.point_goal=None;self.point_allowed=None
        self.issues=[];self.bind_search=False
        self.last_finish=0
    def replan(self):
        # A reply is data for the original task. Never carry a forecast or
        # destination across a choice. Only fresh proof references may count.
        self.items=[];self.finish='';self.proofs=[];self.issues=[]
        self.index=ReadIndex()
        self.last_finish=0
        self.corrected=self.reformat=self.bind_search=False
        self.review_streak=0
    def review_finish(self,r):
        """One new visual verdict after a rejected finish, never a retried action."""
        previous=r['beurt']-1
        if (previous<=0 or previous!=self.last_finish or self.proofs!=[previous]
            or len(self.items)!=1 or not self.typed or self.corrected
            or self.items[0].get('soort') not in ('lezen','openen')
            or self.items[0].get('app') not in ('',r['actief'])
            or self.finish not in ('',r['actief']) or len(r['gekozen_apps'])!=1
            or not r['beeld'] or r.get('bezig_met_laden') or r.get('eerder')
            or r['vorige_stap']!=STALE+' Beoordeel dit scherm opnieuw.'):return False
        fact=self.facts.get(previous,{})
        return (fact.get('app')==r['actief'] and fact.get('vensterbeeld') is True
                and fact.get('actie') in ('nav','named','review')
                and fact.get('navigatie')==previous and not fact.get('actie_niet_bevestigd')
                and not fact.get('laden'))
    def forget_images(self):
        self.last_finish=0
        # A replacement model no longer has the pixels. Independent text
        # may be read again; it never certifies a click, a search or a write.
        # Remove every old visual proof, even for an excerpted page.
        kept={}
        for i,row in self.facts.items():
            if not row.get('vensterbeeld'):
                kept[i]=row
            elif (self.typed and i in self.excerpts and not row.get('actie_niet_bevestigd')
                  and not row.get('laden') and not row.get('alleen_zoekveld')):
                kept[i]={'app':row['app'],'zichtbaar':[],'alleen_leesregels':True}
        self.index.before_disconnect(self.items,self.proofs,kept)
        self.proofs=[i if i in kept and not self.facts[i].get('vensterbeeld') else 0 for i in self.proofs]
        self.facts=kept
        self.excerpts={i:rows for i,rows in self.excerpts.items() if i in kept}

    def remember_text(self,r):
        n=r['beurt']
        if (r.get('leesregels') and r.get('beeld') and not r.get('bezig_met_laden')
                and not r['vorige_stap'].endswith(FIELD)):
            if self.typed:self.index.using(r['doel'])
            self.index.discard(n)
            self.excerpts[n]=tuple(tuple(row) for row in r['leesregels'])
        self._trim(n)
    def remember_group(self,r):
        """Only after a validated grouped read. Never restore actions from
        receipts of intermediate scrolls as evidence for another operation."""
        current=r['beurt']
        if not self.typed or current not in self.facts:return
        added=False
        for part in r['schermdelen'].get('leesregels',()):
            i=part['beurt']
            row=self.facts.get(i)
            if (not row or i>=current or i in self.proofs or i in self.excerpts or
                    row['app']!=r['actief'] or row.get('actie')!='scroll' or
                    row.get('vensterbeeld') or row.get('actie_niet_bevestigd') or
                    row.get('laden') or row.get('alleen_zoekveld')):continue
            self.excerpts[i]=part['regels']
            self.facts[i]={'app':row['app'],'zichtbaar':[],'alleen_leesregels':True}
            added=True
        if added:
            self.index.using(r['doel'])
            self.excerpts=dict(sorted(self.excerpts.items()))
            self._trim(current)
    def _trim(self,n):
        while len(self.excerpts)>8:
            pinned=set(self.proofs)
            last={}
            copies={}
            redundant=set()
            for i,spans in self.excerpts.items():
                app=self.facts[i]['app']
                last[app]=i
                # Ordered text, including heading flags, amounts and leading
                # zeros. Offset-only changes shouldn't evict unrelated pages.
                # This is an eviction hint only: never copy or renumber proof.
                key=(app,tuple(row[4:] for row in spans))
                if key in copies:
                    redundant.add(copies[key])
                    redundant.add(i)
                copies[key]=i
            # Keep the current readout, cited pages and (if possible) the
            # last visit per app. Spend spare slots on distinct observations.
            pool=[i for i in self.excerpts if i!=n and i not in pinned]
            recent=set(last.values())
            # Keep still-available reading references and diversify the
            # remaining budget. Never displace explicit proof. In a tie,
            # keep the starting view and the most recent other pages.
            weights=self.index.priority(self.excerpts) if self.typed else {}
            cited=set(self.index.cited.values())
            first=min(self.excerpts)
            other=min(pool,key=lambda i:(i in cited,i in recent,i not in redundant,
                                          weights.get(i,0),i==first,i))
            del self.excerpts[other]
            self.index.discard(other)
            if self.facts[other].get('alleen_leesregels'):del self.facts[other]
    def observe(self,r,include_text=True):
        n=r['beurt']
        self.last_finish=0
        # The previous candidate screen may have gone stale during a turn.
        if r['vorige_stap'].startswith(STALE):
            self.facts.pop(n-1,None)
            self.excerpts.pop(n-1,None)
            self.index.discard(n-1)
            self.proofs=[i if i in self.facts else 0 for i in self.proofs]
        names=[v['label'] for v in r['opties'] if v['type'] in ('nav','named','indicator') and v['label'] in CANON]
        names+=r.get('zichtbaar',[])
        record={'app':r['actief'],'zichtbaar':list(dict.fromkeys(names))[:24]}
        if r['beeld']:record['vensterbeeld']=True
        if r['vorige_stap'].endswith(FIELD):record['alleen_zoekveld']=True
        if r['vorige_stap'].endswith(UNKNOWN):record['zoekresultaat_onbevestigd']=True
        if r.get('bezig_met_laden'):record['laden']=True
        if r.get('eindbeeld_opnieuw'):
            # Retain only the prior receipt number. Its observation is gone.
            # The model still has to cite this new screen as its sole proof.
            record['eerdere_navigatie']=n-1
        elif r.get('onderbreking') or r['vorige_stap'].startswith((NO_EFFECT,REJECTED,STALE)):
            record['actie_niet_bevestigd']=True
        self.facts[n]=record
        if include_text:self.remember_text(r)
        # Keep numbered evidence even across long detours. Never recycle
        # observation numbers or fabricate proof from a summarized page.
        if len(self.facts)>32:
            for key in self.facts:
                if key not in self.proofs and key not in self.excerpts:
                    del self.facts[key]
                    break
    def receipt(self,r,progress):
        """Attach evidence only to the app that actually performed the action."""
        f=self.facts[r['beurt']]
        row=progress.trail[-1] if progress.trail else None
        first=r['beurt']==1 and row and row['actie']=='search'
        if row and not f.get('actie_niet_bevestigd') and (first or progress.confirmed and not progress.change):
            if row['actie']=='app' or row['app']==r['actief']:
                f['actie']=row['actie']
        if f.get('actie_niet_bevestigd') or f.get('eerdere_navigatie'):return
        if r['vorige_stap'].endswith(PROOF) and not search_proof(r,progress):
            f['actie_niet_bevestigd']=True
            return
        prior=next((x for tick,x in reversed(self.facts.items()) if tick<r['beurt'] and x['app']==r['actief']),{})
        if f.get('actie') in ('input','search'):
            f['zoekactie']=r['beurt']
            if progress.search_term:f['zoekterm']=progress.search_term
            f['resultaat_zichtbaar']=row.get('effect')=='zoekterm op pagina'
        elif prior.get('zoekactie') and f.get('actie') not in ('back','app'):
            f['zoekactie']=prior['zoekactie']
            if prior.get('zoekterm'):f['zoekterm']=prior['zoekterm']
        if r['vorige_stap'].endswith(PROOF) and f.get('zoekactie'):
            f['resultaat_zichtbaar']=True
        if f.get('actie') in ('nav','named','review','back','app'):f['navigatie']=r['beurt']
        elif prior.get('navigatie'):f['navigatie']=prior['navigatie']
    def issue(self,item,idx,*,refresh=False):
        fact=self.facts.get(idx)
        if not fact:return 'waarneming_vervallen'
        if item['app'] and item['app']!=fact['app']:return 'andere_app'
        if fact.get('laden'):return 'nog_aan_het_laden'
        if fact.get('alleen_leesregels'):
            return '' if self.typed and item.get('soort')=='lezen' and idx in self.excerpts else 'alleen_eerdere_tekst'
        if not self.typed:return ''
        kind=item.get('soort')
        if kind=='invoeren':return 'tekst_nog_niet_teruggelezen'
        if not (fact['zichtbaar'] or fact.get('vensterbeeld') or fact.get('resultaat_zichtbaar')):
            return 'geen_inhoud'
        if kind=='lezen':
            return 'alleen_zoekveld' if fact.get('alleen_zoekveld') and not (fact.get('vensterbeeld') and fact['zichtbaar']) else ''
        if fact.get('actie_niet_bevestigd'):return 'actie_niet_bevestigd'
        if kind=='zoeken':
            if not fact.get('zoekactie'):return 'geen_zoekactie'
            if self.bind_search and fact.get('zoekterm','').casefold()!=item['resultaat'].casefold():
                return 'andere_zoekterm'
            if fact.get('alleen_zoekveld'):return 'alleen_zoekveld'
            if fact.get('zoekresultaat_onbevestigd'):return 'zoekresultaat_onbevestigd'
            return '' if (fact.get('resultaat_zichtbaar') or fact.get('vensterbeeld') or
                any(x in fact['zichtbaar'] for x in ('Zoekresultaten','Search results'))) else 'geen_zoekresultaat'
        if kind=='openen' and (fact.get('navigatie') or
                refresh and fact.get('vensterbeeld') and fact.get('eerdere_navigatie')==idx-1):
            return ''
        return 'geen_navigatie'
    def supports(self,item,idx):
        return not self.issue(item,idx)
    def prepare(self,r,schema):
        keys=list(self.facts)
        props={}
        if not self.items:
            app=dict(type='string',enum=list(dict.fromkeys(['',*r['gekozen_apps']])))
            attributes={'resultaat':dict(type='string'),'app':app}
            if self.typed:attributes['soort']=dict(type='string',enum=list(KINDS))
            props['doelen']=dict(type='array',items=dict(type='object',additionalProperties=False,
                properties=attributes,required=list(attributes)))
            props['eindplek']=app
        props['bewijs']=dict(type='array',items=dict(type='integer',enum=[0,*keys]))
        props.update(schema['properties'])
        data=dict(r,resultaatcontrole=dict(doelen=self.items,bewijs=self.proofs,eindplek=self.finish,
                  waarnemingen={str(k):self.facts[k] for k in keys}))
        if self.excerpts:
            history=[dict(beurt=n,app=self.facts[n]['app'],regels=rows)
                     for n,rows in self.excerpts.items() if n<r['beurt']]
            for page in history:
                if self.facts[page['beurt']].get('alleen_leesregels'):
                    self.index.annotate(page,self.items,self.proofs)
            if history:data['eerdere_leesregels']=history
        if self.issues:data['bewijscontrole']=self.issues
        if self.typed and self.items and not all(self.proofs):
            data['open_doelen']=[i+1 for i,proof in enumerate(self.proofs) if not proof]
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
        if r.get('eindbeeld_opnieuw'):
            allowed=[a for a in allowed if a in ('ask','done','wait')]
        if 'point' in allowed:
            if self.point_goal!=r['doel']:
                self.point_goal=r['doel']
                self.point_allowed=bool(re.search(r'\b(?:wijs|aanwijzen|waar zit|waar kan ik|markeer)\b',r['doel'],re.I))
            if not self.point_allowed:allowed.remove('point')
        props['action']=dict(props['action'],enum=allowed)
        return data,dict(schema,properties=props,required=list(props))
    def accept(self,r,obj):
        """Check evidence references before forwarding the one proposed step."""
        if not isinstance(obj,dict):raise Incomplete()
        if not self.items:
            self.reformat=True
            items=obj.pop('doelen',None);finish=obj.pop('eindplek',None)
            if (not isinstance(items,list) or not 1<=len(items)<=6 or finish not in ['',*r['gekozen_apps']]):raise Incomplete()
            for item in items:
                keys={'resultaat','app','soort'} if self.typed else {'resultaat','app'}
                if (not isinstance(item,dict) or set(item)!=keys or not description(item['resultaat'])
                        or self.typed and item['soort'] not in KINDS
                        or item['app'] not in ['',*r['gekozen_apps']]):raise Incomplete()
            if sum(len(item['resultaat']) for item in items)>PLAN_BUDGET:raise Incomplete()
            # Do not freeze a proposed checklist whose evidence vector
            # cannot belong to it. A fresh request must still be able to
            # supply a corrected plan, including a different destination.
            initial=obj.get('bewijs')
            if (not isinstance(initial,list) or len(initial)!=len(items)
                    or any(type(i) is not int for i in initial)):raise Incomplete()
            searches=[item for item in items if item.get('soort')=='zoeken']
            bind=bool(searches and (len(r['gekozen_apps'])>1 or len(searches)>1))
            if bind and any(not item['app'] or len(item['resultaat'])>100 or
                    not re.search(r'(?<!\w)'+re.escape(item['resultaat'])+r'(?!\w)',r['doel'],re.I)
                    for item in searches):raise Incomplete()
            self.bind_search=bind
            self.reformat=False
            self.items=[dict(item) for item in items];self.finish=finish
        proof=obj.pop('bewijs',None)
        if not isinstance(proof,list) or len(proof)!=len(self.items):raise Incomplete()
        recheck=r.get('eindbeeld_opnieuw')
        if recheck and obj.get('action')=='done' and proof!=[r['beurt']]:raise Incomplete()
        checked=[];issues=[]
        for pos,(item,idx) in enumerate(zip(self.items,proof),1):
            if type(idx) is not int:raise Incomplete()
            fresh=bool(recheck and obj.get('action')=='done' and idx==r['beurt'])
            issue=self.issue(item,idx,refresh=fresh) if idx else ''
            if issue:
                issues.append(dict(doel=pos,reden=issue))
                idx=0
            checked.append(idx)
        self.issues=issues
        advanced=any(p and (i>=len(self.proofs) or not self.proofs[i]) for i,p in enumerate(checked))
        self.proofs=checked
        if advanced:self.review_streak=0
        if obj.get('action')=='choose':
            idx=obj.get('index')
            if type(idx) is not int or not 1<=idx<=len(r['opties']):raise Incomplete()
            row=r['opties'][idx-1]
            kind=row['type']
            if self.bind_search and kind in ('input','search'):
                # The planner chose the source/query pairs. Android must
                # never dispatch one pair's literal into the other app.
                if not any(item['soort']=='zoeken' and item['app']==r['actief'] and
                           item['resultaat'].casefold()==obj.get('value','').casefold() for item in self.items):
                    self.issues=[dict(reden='zoekterm_past_niet_bij_actieve_app')]
                    raise Incomplete()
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
