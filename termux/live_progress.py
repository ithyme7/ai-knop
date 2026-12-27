"""Short-lived evidence for one Live task. No model prose, pixels, raw page
text, Android handles or results from other tasks in the action trail."""
import re,hashlib
from collections import OrderedDict, Counter
from live_route import CANON,OPENED,terminal,AMBIGUOUS

NO_EFFECT='Geen zichtbare verandering.'
STALE='Het scherm veranderde voordat ik de stap kon uitvoeren.'
REJECTED='De navigatiestap lukte niet.'
PROOF=('De zoekterm staat op de pagina.','De zoekterm komt voor in de tekst op de pagina.')
FIELD='Ik zie de zoekterm alleen in een invoerveld.'
UNKNOWN='Ik kan de zoekterm op dit scherm niet bevestigen.'
EXACT_END=re.compile(r'''(?iu)(?:^|[.,]\s*| en )stop (?:zodra|als|wanneer) (?:je )?(?:(?:de|het) )?(?:(knop|tabblad|menuoptie|kop|titel) )?([‘"“'«]?)([\w][\w -]{1,54}[\w])([’"”'»]?) (?:ziet|in beeld is|zichtbaar is)[.! ]*$''')
QUESTION=re.compile(r'(?iu)[?;:]|\b(?:antwoord|vertel|hoe|wie|wat|vergelijk|lees|leg uit|beschrijf|noteer|onthoud|geef|help me|help mij|zoek naar|laat me weten|controleer|verklaar|welke|samenvatting|rapporteer|maar|of|en daarna|vervolgens)\b')

def receipt(kind,label,value,app):
    if kind=='app':return OPENED
    if kind=='scroll':return 'Scroll '+label.lower()
    if kind=='search':return 'Zoek ‘'+value+'’ in '+app
    if kind=='input':return 'Vul ‘'+value+'’ in het lege zoekveld in'
    if kind=='back':return 'Eén scherm terug'
    return 'Tik op ‘'+label+'’'

def search_proof(req,progress=None):
    """Check an Android result receipt and reject explicit cross-app reuse."""
    last=req['vorige_stap']
    if last.startswith((NO_EFFECT,REJECTED,STALE)) or not last.endswith(PROOF):return False
    if last.startswith('Zoek ‘'):
        # Long receipts can be truncated by Android. Only accept that short
        # form when it exactly matches the pending request for this app.
        term=getattr(progress,'search_term','')
        if term and progress.confirmed and not progress.change:
            return confirmed(last,receipt('search','',term,req['actief']))
        match=re.fullmatch(r'Zoek ‘([^‘’]{1,72})’ in (.+) ('+'|'.join(map(re.escape,PROOF))+r')',last)
        return bool(match and match[2]==req['actief'] and
                    re.search(r'(?iu)(?<!\w)'+re.escape(match[1])+r'(?!\w)',req['doel']))
    return True

def nav(req):
    return [o['label'] for o in req['opties'] if o['type']=='nav' and o['label'] in CANON]

# "Omhoog" is the direction on the page, not the physical finger gesture.
# No compound requests, free-form visual targets, previous chat or app switch.
SCROLL_TO=re.compile(r'''(?iu)(?:scrol{1,2}|blader) (omlaag|omhoog)(?: tot(?:dat)?|(?: en|,)? stop (?:als|zodra|wanneer)) (?:je )?(?:de |het )?(knop|menuoptie|tabblad|kop|titel) (?:[‘"'“«]?)([\w][\w -]{1,54}[\w])(?:[’"'”»]?) (?:ziet|zichtbaar is|in beeld is)[.! ]*''')
def scroll_target(req):
    if (req['modus']!='Bedienen' or req['beeld'] or len(req['gekozen_apps'])!=1 or
        req.get('eerder') or AMBIGUOUS.search(req['doel']) or QUESTION.search(req['doel'])):return None
    match=SCROLL_TO.fullmatch(req['doel'])
    if (not match or re.search(r'(?iu)\b(?:en|of|dan|na|daarna|als|zodra|tot|behalve|tik|open|kies|scroll|druk|stop|maar)\b|_|\d{7,}',match[3])
        or match[3][0].isdigit()):return None
    return match[1].capitalize(),match[3],match[2].casefold() in ('knop','menuoptie','tabblad')

def signature(req):
    # Ignore ordering. A button can move without becoming a new way forward.
    return (req['actief'],tuple(sorted((o['type'],o['label']) for o in req['opties'])))

def confirmed(last,expected):
    if last==expected:return True
    # LiveScreen bounds the receipt before it appends local search evidence.
    prefix=expected if len(expected)<=80 else expected[:79]+'…'
    return any(last==prefix+' '+s for s in (*PROOF,FIELD,UNKNOWN))

class Visits:
    """Describe confirmed past attempts when the same choices reappear.

    Exact multisets, not order or coordinates. Never transfer an index,
    action, proof, prohibition or permission from an earlier observation.
    """
    def __init__(self):
        self.past=OrderedDict()
        self.current={}
        self.tick=0

    def depart(self,tick,index):
        return self.current.get(index) if tick==self.tick else None

    def observe(self,r,readout,origin):
        self.current={}
        self.tick=n=r.get('beurt',0)
        if r['vorige_stap'].startswith(STALE) or r.get('onderbreking'):
            self.past.clear()
            return
        if not readout or not n or r['gekozen_apps'].count(r['actief'])!=1:return
        # Called with an origin only after matching the Android receipt,
        # without an intervening stale view, retry or change of app.
        if origin:
            panel,key,zone,at=origin
            if at+1==n and panel[0]==r['actief']:
                pair=panel,key
                self.past[pair]=(at,n)
                self.past.move_to_end(pair)
                if len(self.past)>24:self.past.popitem(last=False)
        if not r.get('gebieden') or len(set(readout))<2:return
        zones={i:area for area,ids in r['gebieden'].items() for i in ids}
        bag=[]
        eligible={}
        for option in r['opties']:
            if option['type'] in ('write','compose','input'):return
            pos=option['index']
            zone=zones.get(pos,'')
            # Include scope and role, without storing an old label, raw
            # screen text, coordinates or executable selector.
            hint=(zone,option['type'],option.get('rol',''),option['label'],
                  str(bool(option.get('inhoud'))),str(bool(option.get('bevestiging'))))
            key=hashlib.blake2s('\0'.join(hint).encode(),digest_size=16).digest()
            bag.append(key)
            if (zone and option['type'] in ('review','nav','named','scroll') and
                option['label']!='Pictogram'):
                eligible[pos]=(key,zone)
        if len(eligible)<2:return
        panel=(r['actief'],tuple(sorted(readout)),tuple(sorted(bag)))
        counts=Counter(bag)
        old=[]
        for pos,(key,zone) in eligible.items():
            if counts[key]!=1:continue
            self.current[pos]=(panel,key,zone,n)
            tried=self.past.get((panel,key))
            if tried and tried[1]<n:
                old.append(dict(index_nu=pos,gekozen_in=tried[0],daarna_gezien_in=tried[1]))
        if old:return old


class Progress:
    def __init__(self,req):
        self.trail=[]
        self.last_frame=None
        self.last_terms=None
        self.same_frame_failures=OrderedDict()
        self.browser_frames=OrderedDict()
        self.readout_visits=OrderedDict()
        self.entrances=Visits()
        self.last_readout=None
        self.visual_hops=[]
        self.delta={}
        self.pending=None
        self.search_term=self.pending_term=""
        self.confirmed=False
        self.failed=OrderedDict()
        self.visits=[]
        self.end=terminal(req['doel']) if req['modus']=='Bedienen' else ()
        self.scroll=scroll_target(req)
        final=EXACT_END.search(req['doel'])
        self.needs_button=bool(final and (final[1] or '').casefold() in ('knop','menuoptie','tabblad'))
        if (not self.end and final and 'zichtbaar' in req and req['modus']=='Bedienen' and
             not AMBIGUOUS.search(req['doel']) and (final[1] or (final[2] and final[4])) and
             not re.search(r'(?iu)\b(?:en|of)\b',final[3])):
            self.end=(final[3],)
        if self.scroll:
            direction,name,self.needs_button=self.scroll
            self.end=(name,)
        self.simple_end=bool(self.end and not req['beeld'] and len(req['gekozen_apps'])==1 and
            not QUESTION.search(req['doel']) and not AMBIGUOUS.search(req['doel']) and
            re.match(r'(?iu)^(?:open|ga|ik wil|breng|navigeer|vind|toon|kies|tik|blader|scroll|veeg)\b',req['doel']))
        self.arrived=False
        self.change=''
        self.missing=[]
        self.forbidden=set()
        self.alternatives=[]
        # Android can dispatch a literal search before the first observation.
        # Only accept a matching app, original query and local evidence.
        first=re.fullmatch(r'Zoek ‘([^‘’]{1,72})’ in '+re.escape(req['actief'])+r' (.+)',req.get('vorige_stap',''))
        if first is None:
            first=re.fullmatch(r'Vul ‘([^‘’]{1,50})’ in het lege zoekveld in (.+)',req.get('vorige_stap',''))
        if (req.get('beurt')==1 and req['modus']=='Bedienen' and first and
            first[2] in (*PROOF,FIELD,UNKNOWN) and
            re.search(r'(?iu)(?<!\w)'+re.escape(first[1])+r'(?!\w)',req['doel'])):
            self.search_term=first[1]
            self.trail.append({'app':req['actief'],'actie':'search','keuze':'Zoeken in deze app',
                'effect':'zoekterm op pagina' if first[2] in PROOF else
                         'alleen ingevuld' if first[2]==FIELD else 'zoekresultaat onbevestigd'})

    def after_search(self,req):
        if req.get('beurt')!=1 or not self.trail or self.trail[0]['actie']!='search':return None
        if req.get('beeld_mogelijk') and not req['beeld'] and not req.get('zichtbaar') and not any(
                item['type']=='named' for item in req['opties']):
            return dict(action='inspect',index=0,x=0,y=0,value='',
                        answer='Ik wil de zoekresultaten bekijken om verder te gaan met je opdracht.')
        return None

    def compare_readout(self,req):
        # Only pass observations (indices/counts) back to the planner. A
        # shared text sequence is neither page identity nor action evidence.
        previous,self.last_readout=self.last_readout,None
        if req['vorige_stap'].startswith(STALE) or req.get('onderbreking'):
            self.readout_visits.clear()
            return ()
        if (not req.get('leesregels') or not req.get('beeld') or not req.get('beurt')
                or req.get('bezig_met_laden') or req['vorige_stap'].endswith(FIELD)):
            return ()
        app=req['actief']
        rows=tuple((span[4],hashlib.blake2s(span[5].encode(),digest_size=16).digest())
                   for span in req['leesregels'])
        tick=req['beurt']
        if previous and previous[0]==app and previous[1]+1==tick:
            available=Counter(previous[2])
            added=[]
            for pos,row in enumerate(rows,1):
                if available[row]:available[row]-=1
                else:added.append(pos)
            removed=sum(available.values())
            if added:self.delta['nieuwe_leesregels']=added
            if removed:self.delta['verdwenen_regels']=removed
        self.last_readout=(app,tick,rows)
        if len(set(rows))>=2:
            key=app,rows
            prior=self.readout_visits.get(key)
            if prior is not None and prior<tick:
                self.delta['zelfde_leesregels_als_beurt']=prior
            self.readout_visits[key]=tick
            self.readout_visits.move_to_end(key)
            if len(self.readout_visits)>24:self.readout_visits.popitem(last=False)
        return rows

    def observe(self,req,images=()):
        """Only Android can acknowledge execution. A prediction or an answer
        that went stale never counts as an executed step."""
        self.change=''
        self.forbidden=set()
        self.alternatives=[]
        self.delta={}
        self.confirmed=False
        if req['modus']!='Bedienen':return
        before,self.pending=self.pending,None
        term,self.pending_term=self.pending_term,""
        if req.get("beurt",0)>1:self.search_term=""
        last=req['vorige_stap']
        here=req['actief']
        # Compare only already shared windows within this one task. Neither
        # the image bytes nor the comparison key go into the action log.
        terms=tuple(sorted(req.get('zichtbaar',[])))
        old_frame=self.last_frame
        readout=self.compare_readout(req)
        frame=(here,signature(req),terms,readout,hashlib.sha256(images[0]).digest()) if req['beeld'] and images else None
        self.last_frame=frame
        # Observations only. A matching browser frame is neither an outcome
        # nor permission to choose, block or repeat an action.
        if frame and 'browser' in req and not last.startswith(STALE):
            prev,count=self.browser_frames.get(frame,(0,0))
            if prev:
                self.delta['zelfde_browserbeeld_als_beurt']=prev
                self.delta['eerder_gezien']=count
            self.browser_frames[frame]=(req['beurt'],count+1)
            self.browser_frames.move_to_end(frame)
            if len(self.browser_frames)>24:self.browser_frames.popitem(last=False)
        if last.startswith(STALE):
            self.visual_hops.clear()
            self.visits.clear()
            self.last_frame=None
            self.last_terms=None
        elif self.last_terms is not None and self.last_terms[0]==here:
            previous_terms=self.last_terms[1]
            added=[v for v in terms if v not in previous_terms]
            lost=[v for v in previous_terms if v not in terms]
            if added:self.delta['nu_zichtbaar']=added
            if lost:self.delta['niet_meer_zichtbaar']=lost
            if frame and old_frame:
                self.delta['zelfde_vensterbeeld']=frame[-1]==old_frame[-1]
        self.last_terms=(here,terms)
        names=nav(req)
        moved=False
        if before:
            old,kind,label,expected,known,origin=before
            short=label if kind!='review' else 'knop in het venster'
            row={'app':old[0],'actie':kind,'keuze':short}
            target=label if kind=='app' else old[0]
            if last.startswith(STALE):
                self.change='De vorige keuze is niet uitgevoerd. Kies op het huidige scherm opnieuw.'
            elif last.startswith((NO_EFFECT,REJECTED)):
                self.failed[old,kind,label]=None
                if len(self.failed)>48:self.failed.popitem(last=False)
                if last.startswith(NO_EFFECT):
                    row['effect']='geen verandering'
                    self.trail.append(row)
                    self.change='Geen effect. Gebruik een andere ingang. Herhaal deze keuze niet.'
                else:self.change='Niet uitgevoerd. Kies een andere ingang of vraag hulp.'
            elif here==target and confirmed(last,expected):
                self.confirmed=True
                moved=kind in ('nav','named','review','scroll','back')
                if not req['beeld'] and kind in ('nav','app','back'):
                    self.visits.append((old,kind,label))
                else:
                    self.visits.clear()
                new=[name for name in names if name not in known]
                if new:row['nieuw']=new[:4]
                if kind in ('input','search'):
                    self.search_term=term
                    row['effect']=('zoekterm op pagina' if last.endswith(PROOF) else
                        'alleen ingevuld' if last.endswith(FIELD) else 'zoekresultaat onbevestigd')
                elif kind=='app':row['effect']='app nu actief'
                else:row['effect']='uitgevoerd'
                self.trail.append(row)
                if frame and old_frame and moved and old_frame[0]==old[0]:
                    if frame==old_frame:
                        self.same_frame_failures[frame,kind,label]=None
                        if len(self.same_frame_failures)>48:self.same_frame_failures.popitem(last=False)
                        row['effect']='uitgevoerd, beeld en opties onveranderd'
                        self.change='De actie is uitgevoerd maar het venster is identiek. Wacht bij laden of kies een andere ingang. Controleer het doel opnieuw.'
                    elif not last.startswith(STALE):
                        self.visual_hops.append((old_frame,kind,label,frame))
                else:self.visual_hops.clear()
            else:
                self.visits.clear()
                self.visual_hops.clear()
                self.change='De vorige keuze is niet bevestigd. Controleer het huidige scherm.'
        actual=origin if before and self.confirmed and not self.change else None
        if actual:
            row['van_beurt']=actual[3]
            row['schermdeel']=actual[2]
        tried=self.entrances.observe(req,readout,actual)
        if tried:self.delta['eerder_bij_gelijke_keuzes']=tried
        # Cycle detection compares the two most recent paths. Bound both
        # allocation and comparison cost independently of total task length.
        for history in (self.trail,self.visual_hops,self.visits):
            if len(history)>32:del history[:-32]
        if last.startswith(STALE) and not self.change:
            self.change='De vorige reactie is vervallen. Beoordeel dit scherm opnieuw.'
        if self.failed:
            screen=signature(req)
            self.forbidden={o['index'] for o in req['opties']
                            if (screen,o['type'],o['label']) in self.failed}
        if frame:
            for o in req['opties']:
                if (frame,o['type'],o['label']) in self.same_frame_failures:
                    self.forbidden.add(o['index'])
            # A visual loop requires the same transitions twice, including
            # source, action and destination. Changed content breaks it.
            hops=self.visual_hops
            for n in range(2,len(hops)//2+1):
                if (hops[-n:]!=hops[-2*n:-n] or hops[-1][3]!=frame or hops[-n][0]!=frame
                    or any(a[3]!=b[0] for a,b in zip(hops[-n:],hops[-n+1:]))):continue
                _,op,name,_=hops[-n]
                self.forbidden.update(o['index'] for o in req['opties'] if (o['type'],o['label'])==(op,name))
                self.change='Je ziet opnieuw exact dezelfde reeks schermen. Kies een andere route of vraag gericht om hulp.'
                break
        # A→B→A→B→A or a longer cycle, seen twice with the same controls.
        # Scrolling, searching and visual tasks can legitimately show the
        # same controls over new content. Never infer a loop from those.
        visits=self.visits
        for n in range(2,len(visits)//2+1):
            if visits[-n:]!=visits[-2*n:-n]:continue
            start,kind,label=visits[-n]
            if signature(req)!=start or len({o[0] for o in visits[-n:]})<2:continue
            self.forbidden.update(o['index'] for o in req['opties']
                                  if (o['type'],o['label'])==(kind,label))
            self.change='Dezelfde route kwam twee keer hier terug. Zoek een andere weg of vraag hulp.'
            break
        if self.forbidden and not self.change:
            self.change='Je bent terug bij een eerder mislukte stap. Kies een andere ingang.'
        # A failed label belongs to its original menu. After a confirmed
        # navigation, a different menu can have a distinct, same-name entry.
        # Require a change of actual navigation controls, not just order.
        if self.failed and moved and kind=='nav' and not self.change and not req['beeld']:
            for o in req['opties']:
                if o['type']!='nav' or o['label'] not in CANON or names.count(o['label'])!=1:continue
                for (pkg,items),previous,failed in self.failed:
                    if pkg!=here or previous!='nav' or failed!=o['label']:continue
                    prior={name for typ,name in items if typ=='nav' and name in CANON}
                    new=set(names)
                    if prior-new and new-prior:
                        self.alternatives.append(o['index']);break
        visible={o['label'].casefold() for o in req['opties'] if o['type'] in ('named','nav')}
        if not self.needs_button:visible.update(x.casefold() for x in req.get('zichtbaar',[]))
        previous=self.missing
        self.missing=[] if req['beeld'] else [item for item in self.end if item.casefold() not in visible]
        self.arrived=bool(moved and previous and not self.missing and not self.change and
                          not self.forbidden and self.simple_end and not req.get('bezig_met_laden'))

    def finish(self):
        if not self.arrived or self.change or self.forbidden:return None
        names=' en '.join('‘'+s+'’' for s in self.end)
        return dict(action='done',index=0,x=0,y=0,value='',answer='Ik zie '+names+'.')

    def scroll_step(self,req,advanced):
        if not self.scroll or req['beeld'] or self.change or self.forbidden or req.get('bezig_met_laden'):return None
        direction,name,_=self.scroll
        if not self.missing:
            return dict(action='done',index=0,x=0,y=0,value='',answer='Ik zie ‘'+name+'’.')
        if req['beurt']==1:
            if req['vorige_stap'] not in ('',OPENED):return None
        elif not (advanced and self.confirmed and self.trail and self.trail[-1]['actie']=='scroll'
                  and self.trail[-1]['keuze']==direction and req['beurt']<=24):return None
        options=[o for o in req['opties'] if o['type']=='scroll' and o['label']==direction]
        if len(options)!=1:return None
        return dict(action='choose',index=options[0]['index'],x=0,y=0,value='',answer='Ik kijk verder in de lijst.')

    def describe(self,req):
        if req['modus']!='Bedienen':return req
        out=dict(req)
        if self.delta:out['sinds_vorige_stap']=dict(self.delta)
        if self.trail:out['uitgevoerd']=self.trail[-12:]
        if self.change:out['bijsturen']=self.change
        if self.alternatives:
            ids={o['index'] for o in req['opties'] if o['type']=='nav'}
            fresh=[i for i in self.alternatives if i in ids and i not in self.forbidden]
            if fresh:out['andere_ingang']=fresh
        if self.missing:out['nog_niet_zichtbaar']=self.missing
        if self.forbidden:
            out['opties']=[dict(o,type='zonder_effect') if o['index'] in self.forbidden else o
                           for o in req['opties']]
        return out

    def remember(self,req,result):
        if result['action']!='choose' or req['modus']!='Bedienen':return
        choice=req['opties'][result['index']-1]
        kind,label=choice['type'],choice['label']
        if kind=='mark':return
        line=receipt(kind,label,result['value'],req['actief'])
        self.pending_term=result['value'] if kind in ('search','input') else ''
        origin=self.entrances.depart(req.get('beurt',0),result['index'])
        self.pending=(signature(req),kind,label,line,frozenset(nav(req)),origin)
