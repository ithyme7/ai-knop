"""Isolated route experiment. The live app does not open this database.

The graph receives successful synthetic navigation receipts only. Vertices are
order-independent sets of fixed structural controls. A bounded two-level view
is offered to the model, with the original verifier at every transition.
"""
from collections import defaultdict
from dataclasses import dataclass
import json

import live_verified as guard

LABELS=guard.PAGES
BITS={label:1<<i for i,label in enumerate(LABELS)}
WORDS={v:k for k,v in BITS.items()}
MAX_MASK=(1<<len(LABELS))-1
WEEK=7*86400
BUDGET=384
LIMIT=8


def state(names):
    bits=0
    for name in names:
        bit=BITS.get(name,0) if isinstance(name,str) else 0
        if not bit or bits&bit:return 0
        bits|=bit
    return bits if bits.bit_count()>=2 else 0


def current(req):
    if not guard.plain(req):return 0
    opts=req['opties']
    if any(o['type'] not in ('nav','back') for o in opts):return 0
    return state(o['label'] for o in opts if o['type']=='nav')


@dataclass(frozen=True)
class Path:
    first:str
    middle:int
    via:str
    last:int
    target:str
    marker:str


class Index:
    def __init__(self,db):
        self.db=db
        db.executescript("""
        CREATE TABLE IF NOT EXISTS edge(
          app INTEGER NOT NULL,src INTEGER NOT NULL,via INTEGER NOT NULL,
          dst INTEGER NOT NULL,confirmed INTEGER NOT NULL,
          PRIMARY KEY(app,src,via,dst)
        ) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS edge_time ON edge(confirmed);
        CREATE INDEX IF NOT EXISTS outgoing ON edge(app,src,confirmed DESC,via,dst);
        """)

    def accept(self,app,sequence,now,success):
        # The final zero indicates the edge led outside the menu vocabulary.
        # It never represents evidence, a completion rule or a clickable node.
        if (success is not True or type(app) is not int or app<=0 or type(now) is not int
            or not 1<=len(sequence)<=32):return False
        rows=[]
        for names,action in sequence:
            ident=state(names)
            via=BITS.get(action,0)
            if not ident&via:return False
            rows.append((ident,via))
        if len(set(s for s,_ in rows))!=len(rows):return False
        edges=[(app,src,via,dst,now) for (src,via),(dst,_) in zip(rows,rows[1:]+[(0,0)])]
        with self.db:
            self.db.execute('DELETE FROM edge WHERE confirmed<=?',(now-WEEK,))
            self.db.executemany('INSERT OR REPLACE INTO edge VALUES(?,?,?,?,?)',edges)
        return True

    def forget(self):
        with self.db:self.db.execute('DELETE FROM edge')

    def routes(self,app,src,now):
        if not src or type(app) is not int or app<=0:return {}
        cache={}
        def expand(node):
            if node not in cache:
                batch=self.db.execute('SELECT via,dst FROM edge WHERE app=? AND src=? AND confirmed>? AND confirmed<=? ORDER BY confirmed DESC,via,dst LIMIT ?',
                                      (app,node,now-WEEK,now,LIMIT+1)).fetchall()
                cache[node]=batch if len(batch)<=LIMIT else []
            return cache[node]
        found=defaultdict(list)
        for a,b in expand(src):
            if not (a in WORDS and a&src and 0<b<=MAX_MASK and src!=b):continue
            for v,c in expand(b):
                if not (v in WORDS and v&b and not v&src and 0<c<=MAX_MASK and c not in (b,src)):continue
                common=(src&b&c)&~a
                if not common:continue
                marker=WORDS[common&-common]
                for end,out in expand(c):
                    if out or end not in WORDS or not end&c or end&(b|src):continue
                    p=Path(WORDS[a],b,WORDS[v],c,WORDS[end],marker)
                    found[(a,c,end,marker)].append(p)
        out={}
        for paths in found.values():
            # Only distinct, convergent, previously observed alternatives.
            if len(paths)!=2 or len({p.middle for p in paths})!=2 or len({p.via for p in paths})!=2:continue
            key='pad'+str(len(out)+1)
            candidate=dict(out,**{key:tuple(paths)})
            if len(hints(candidate).encode('utf-8'))>BUDGET:continue
            out=candidate
            if len(out)==2:break
        return out


def hints(routes):
    return json.dumps({k:[p[0].first,[x.via for x in p],p[0].target] for k,p in routes.items()},
                      ensure_ascii=False,separators=(',',':'))


class Junction(guard.Chain):
    """Select exactly one authorized edge, then forget every other option."""
    def __init__(self,branches):
        # The source guard is common to both alternatives. Steps are
        # retained only inside their own fully checked Chain objects.
        source=next(iter(branches.values()))[0]
        super().__init__(source.tick,source.app,source.window,source.previous,
                         source.source,source.old_names,(),source.visited)
        self.branches=branches

    @classmethod
    def stage(cls,paths,request,plan,choice,window):
        if choice['action']!='choose':return
        selected=request['opties'][choice['index']-1]['label']
        branches={}
        for p in paths:
            if selected!=p.first or p.middle in branches:return
            pair=[{'label':label,'marker':p.marker} for label in (p.via,p.target)]
            normal=guard.Chain.stage(request,plan,choice,pair,window)
            if normal is None:return
            branches[p.middle]=(normal,p.last)
        return cls(branches) if len(branches)==2 else None

    def resolve(self,req,plan,progress,window):
        choice=self.branches.get(current(req))
        self.branches.clear()
        if not choice:return None,None
        normal,future=choice
        result,rest=normal.resolve(req,plan,progress,window)
        if rest:rest=Junction({future:(rest,None)})
        return result,rest


def indexed_server(parent,index,app,now):
    class Session(parent):
        routes=None
        selected=None
        def structured(self,req,images,cancel,schema,effort='low'):
            props=schema['properties']
            self.selected=None
            offered=guard.FIELD in props and 'na_openen' in props
            routes=(self.routes or {}) if offered else {}
            if routes:
                # The tool already has a string slot for one conditional
                # action. Reuse it for a route explicitly selected by Codex.
                props['na_openen']['enum'].extend(routes)
                req=dict(req,menupaden=hints(routes),
                    vervolgstap='Bij passend menupad: kies de eerste knop nu, zet na_openen op de padcode en vooruit op [].',
                    vooruit_instructie='Menupaden zijn eerdere routes [nu, alternatieve tussenknoppen, daarna]. '
                    'Kies de passende code als je beide alternatieven toestaat. Alleen bij een exacte match volgt een tik. '
                    'Het pad is geen resultaat. Controleer het eindscherm zelf.')
            raw=super().structured(req,images,cancel,schema,effort)
            obj=json.loads(raw)
            code=obj.get('na_openen')
            if isinstance(code,str) and code in routes and obj.get(guard.FIELD)==[]:
                self.selected=routes[code]
            return raw
        def ask(self,request,images,cancel):
            self.routes=self.selected=None
            if (self.allow_ahead and self.chain_capable and self.chain_window is not None
                and not self.chain_missed and not images and len(request['gekozen_apps'])==1):
                self.routes=index.routes(app,current(request),now)
            try:
                choice=super().ask(request,images,cancel)
                if self.selected and not cancel() and self.ahead is None:
                    self.ahead=Junction.stage(self.selected,request,self.objectives,choice,self.chain_window)
                    if self.chain_stats is not None:
                        stats=self.chain_stats
                        stats['proposed']+=1
                        stats['armed']+=int(self.ahead is not None)
                        stats['rejected']+=int(self.ahead is None)
                        stats['indexed']=stats.get('indexed',0)+int(self.ahead is not None)
                return choice
            finally:self.routes=self.selected=None
    return Session
