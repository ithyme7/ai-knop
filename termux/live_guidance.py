"""Task-local, advisory navigation memory. No device action, persistence or
new permission. Only compare already validated observations within one run.
Never expose historical indexes, raw image bytes, coordinates or arbitrary
screen text from another page. The current model must choose a current index.
"""
from collections import OrderedDict, Counter
from live_route import CANON_SET, norm
from live_progress import STALE,REJECTED,NO_EFFECT

MAX_SCREENS=48
MAX_EDGES=64
STRUCTURAL=frozenset(('nav','app','back','scroll','search','input'))

def signature(r):
    # Distinguish screens by app, available structural controls and explicit
    # user-mentioned headings. Ignore order and indices. Visual frames are
    # not interchangeable: the current pixel fingerprint is separate.
    items=tuple(sorted((o['type'],o['label']) for o in r['opties'] if o['type'] in STRUCTURAL))
    return (r['actief'],items,tuple(sorted(r.get('paginakoppen',()))),tuple(sorted(r.get('zichtbaar',()))))

def action_key(o):
    return (o['type'],o['label']) if o['type'] in STRUCTURAL else None

class Guide:
    def __init__(self):
        self.screens=OrderedDict()
        self.edges=OrderedDict()
        self.failed=OrderedDict()
        self.current=None
        self.pending=None
    def observe(self,r,progress):
        self.current=signature(r)
        if r['beeld']:
            frame=getattr(progress,'last_frame',None)
            self.current+=(frame[-1] if frame and isinstance(frame[-1],bytes) and len(frame[-1])==32 else None,)
        previous,self.pending=self.pending,None
        if (previous is not None and progress.confirmed and not progress.change and
                not r.get('bezig_met_laden') and not r['vorige_stap'].startswith(STALE) and self.current!=previous[0] and
                (not r['beeld'] or self.current[-1] is not None)):
            self.failed.pop(previous,None)
            self.edges[previous]=self.current
            self.edges.move_to_end(previous)
            while len(self.edges)>MAX_EDGES:self.edges.popitem(last=False)
        if previous is not None and r['vorige_stap'].startswith(STALE):
            self.edges.pop(previous,None)
        if previous is not None and r['vorige_stap'].startswith((NO_EFFECT,REJECTED)) and r['actief']==previous[0][0]:
            self.edges.pop(previous,None)
            self.failed[previous]=self.failed.get(previous,0)+1
            self.failed.move_to_end(previous)
            while len(self.failed)>MAX_EDGES:self.failed.popitem(last=False)
        self.screens[self.current]=self.screens.get(self.current,0)+1
        self.screens.move_to_end(self.current)
        while len(self.screens)>MAX_SCREENS:
            expired,_=self.screens.popitem(last=False)
            for k,v in list(self.edges.items()):
                if k[0]==expired or v==expired:self.edges.pop(k,None)
            for k in list(self.failed):
                if k[0]==expired:self.failed.pop(k,None)
    def remember(self,r,result):
        self.pending=None
        if (self.current is None or r.get('bezig_met_laden') or r['modus']!='Bedienen' or
                result['action']!='choose' or type(result['index']) is not int or
                not 1<=result['index']<=len(r['opties'])):return
        key=action_key(r['opties'][result['index']-1])
        if (key is not None and key[0] not in ('input','search') and
                sum(norm(o['label'])==norm(key[1]) for o in r['opties'])==1 and
                not r['opties'][result['index']-1].get('bevestiging')):
            self.pending=(self.current,key)

    def alternatives(self,r,progress):
        if (r.get('bezig_met_laden') or self.current is None or r['modus']!='Bedienen' or
                not self.current[1] or r.get('eerder')):return []
        counts=Counter(norm(o['label']) for o in r['opties'])
        rows=[]
        for o in r['opties']:
            key=action_key(o)
            if key is None or counts[norm(o['label'])]!=1 or o['index'] in progress.forbidden:continue
            if o.get('bevestiging') or key[0]=='app' and key[1] not in r['gekozen_apps']:continue
            edge=(self.current,key)
            if edge in self.failed:state='mislukt'
            elif edge in self.edges:state='bezocht'
            else:state='onbekend'
            rows.append(dict(index=o['index'],route=state))
        return rows

    def path(self,r,progress,target):
        if not target or r.get('bezig_met_laden') or not self.current:return None
        allowed={o['index'] for o in self.alternatives(r,progress) if o['route']=='bezocht'}
        frontier=[];seen={self.current}
        for option in r['opties']:
            if option['index'] not in allowed:continue
            dest=self.edges.get((self.current,action_key(option)))
            if dest is not None and dest[0]==self.current[0]:frontier.append((dest,option['index'],1))
        for page,index,length in frontier:
            if page in seen:continue
            seen.add(page)
            if target(page):return dict(index=index,stappen=length)
            if length>=5:continue
            for (source,key),dest in self.edges.items():
                if page==source and dest[0]==self.current[0] and dest not in seen and (source,key) not in self.failed:
                    frontier.append((dest,index,length+1))
        return None

    def describe(self,r,progress,task):
        if not task or not self.current or r.get('bezig_met_laden') or r['modus']!='Bedienen':return {}
        rows=self.alternatives(r,progress)
        out={}
        ambiguous=self.duplicates(r)
        if ambiguous:out['gelijke_labels']=ambiguous
        icons=self.icons(r)
        if icons:out['naamloze_pictogrammen']=icons
        content=self.content(r,progress)
        if content and (task.require_detail or task.search):out['inhoudsrijen']=content
        search=self.search_options(r,progress) if task.search else []
        if search:out['zoekmogelijkheden']=search
        if rows and (progress.change or self.screens.get(self.current,0)>1):
            out['routegeheugen']=rows
            unexplored=[o['index'] for o in rows if o['route']=='onbekend']
            if progress.change and unexplored:out['onbekende_ingangen']=unexplored
        needed=[o['index'] for o in r['opties'] if o['type']=='app' and o['label'] in [*getattr(task,'open',[]),*getattr(task,'search_missing',[])] and o['label']!=r['actief'] and o['index'] not in progress.forbidden]
        if needed:out['open_bronapps']=needed
        if r.get('paginakoppen'):out['bevestigde_paginatitels']=list(r['paginakoppen'])
        if (task.finish and task.finish!=r['actief'] and task.finish in r['gekozen_apps'] and
                not getattr(task,'open',[]) and not getattr(task,'search_missing',[]) and not task.search_pending and not task.writing):
            matches=[o['index'] for o in r['opties'] if o['type']=='app' and o['label']==task.finish and o['index'] not in progress.forbidden]
            if len(matches)==1:out['eindapp_index']=matches[0]
        exact=self.exact(r,progress,task)
        if exact:out['letterlijke_doelknop']=exact[0]
        if not exact and (progress.missing if hasattr(progress,'missing') else False):
            directions=[o['index'] for o in r['opties'] if o['type']=='scroll' and o['index'] not in progress.forbidden]
            if directions:out['scrollmogelijkheden']=directions
        target=task.target
        if target and not task.clicked and not exact and not r.get('eerder') and not task.search and not task.limits.rules:
            path=self.path(r,progress,lambda page:page[0]==r['actief'] and any(norm(label)==target for kind,label in page[1]))
            if path:out['bekende_route']=path
        return out

    def forget_images(self):
        self.pending=None;self.current=None
        self.screens=OrderedDict((k,v) for k,v in self.screens.items() if len(k)==4)
        self.edges=OrderedDict((k,v) for k,v in self.edges.items() if len(k[0])==len(v)==4)
        self.failed=OrderedDict((k,v) for k,v in self.failed.items() if len(k[0])==4)

    def exact(self,r,progress,task):
        target=task.target
        if not target or task.clicked:return []
        matches=[o for o in r['opties'] if norm(o['label'])==target]
        if len(matches)!=1:return []
        o=matches[0]
        if o['type'] not in ('nav','named','review') or o['index'] in progress.forbidden:return []
        return [o['index']]

    def duplicates(self,r):
        groups={}
        for o in r['opties']:
            if o['type'] in ('nav','named','review','indicator','mark'):
                groups.setdefault(norm(o['label']),[]).append(o['index'])
        return [v for k,v in groups.items() if k and len(v)>1][:8]

    def icons(self,r):
        return [o['index'] for o in r['opties'] if o['type']=='review' and norm(o['label'])=='pictogram'][:12]

    def content(self,r,progress):
        return [o['index'] for o in r['opties'] if o.get('inhoud') is True and
                o['type'] in ('named','review') and not o.get('bevestiging') and o['index'] not in progress.forbidden]

    def search_options(self,r,progress):
        out=[]
        for o in r['opties']:
            if o['index'] in progress.forbidden or o.get('bevestiging'):continue
            if o['type']=='input':out.append(dict(index=o['index'],soort='veld',focus=o.get('rol')=='leeg veld met focus'))
            elif o['type']=='search':out.append(dict(index=o['index'],soort='appzoeken'))
            elif o['type']=='nav' and norm(o['label']) in ('zoeken','zoek','search'):
                out.append(dict(index=o['index'],soort='zoekpagina'))
        return out
