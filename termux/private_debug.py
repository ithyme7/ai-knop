"""Short, explicitly enabled local replays of already shared task observations.

No capture API, link key, raw protocol frame, arbitrary path or upload. These
files are never read by ordinary history or by the Android history endpoint.
All access and revocation are serialized by Store.lock. If the link is killed,
the next access or link startup also removes expired data.
"""
import json
import os
import re
import tempfile
import threading
import time

WINDOW=3600_000
KEEP=32
CAP=256*1024
FLAG='replay-on'
PART=re.compile(r'replay-[0-9]{13,16}-[0-9]{1,6}-[0-9]{1,7}\.(?:json|jpg)')
SENSITIVE=re.compile(r'(?i)\b(?:pin(?:code)?|password|wachtwoord|passcode|otp|herstelcode|recovery phrase|private key|api[_ -]?key|verificatiecode|beveiligingscode|bearer)\b|(?:\d[ -]?){12,19}\b')
def clock():
    return time.time_ns()//1000000
def purge(store):
    for p in store.base.iterdir():
        if PART.fullmatch(p.name) and not p.is_dir():p.unlink(missing_ok=True)
    (store.base/FLAG).unlink(missing_ok=True)
def active(store):
    from live_trace import read
    try:
        g=read(store.base/FLAG)
        now=clock()
        on,gen=store.state()
        if (type(g) is list and len(g)==3 and all(type(n) is int for n in g)
                and on and g[0]==gen and store.testing(gen)
                and g[1]<=now<g[2] and g[2]-g[1]==WINDOW):
            return tuple(g)
    except (OSError,ValueError,RecursionError):pass
    purge(store)
def ordered(store):
    def key(p):return tuple(int(x) for x in p.stem.split('-')[1:])
    return sorted((p for p in store.base.glob('replay-*.json')
                   if PART.fullmatch(p.name) and not p.is_symlink()),key=key,reverse=True)
def expiry(store,ticket):
    with store.lock():
        if active(store)==ticket:purge(store)
def session(store):
    if not (store.base/FLAG).exists():return None
    with store.lock(False):
        ticket=active(store)
    if ticket:
        wait=max(.01,(ticket[2]-clock())/1000)
        timer=threading.Timer(wait,expiry,(store,ticket))
        timer.daemon=True
        timer.start()
    return ticket
def snapshot(trace,ticket,op,images,choice):
    """Only invoked after a validated decision, and only on a profiled task."""
    from live_trace import save
    d=trace.d
    if (not ticket or not d or not trace.path or not trace.testing or d['kind']!=1
            or not d['tick'] or trace.generation!=ticket[0] or d['start']<ticket[1]
            or op.get('task') is not True or op.get('vision') is not True or op.get('mode')!='assist'
            or op.get('tick')!=d['tick'] or op.get('current')!=trace.slot or len(images)!=1
            or choice.get('tick')!=d['tick'] or choice.get('action') in ('watch','inspect')
            or choice.get('reason') in ('veiligheid','toegang')):return
    frame=images[0]
    if not (isinstance(frame,bytes) and 4<=len(frame)<=CAP and frame[:2]==b'\xff\xd8' and frame[-2:]==b'\xff\xd9'):return
    # Deliberately project individual fields, never serialize a transport
    # message. Text being entered and earlier conversations stay out.
    opts=[{k:v[k] for k in ('label','type','role','rect','content','confirm') if k in v}
          for v in op['options']]
    record=dict(taak=d['start'],stap=d['tick'],app=op['apps'][trace.slot],opdracht=op['goal'],
                vorige=op.get('last',''),zichtbaar=op.get('seen',[]),opties=opts,
                voorstel={k:choice[k] for k in ('action','index','reason','local','answer') if k in choice})
    ix=choice.get('index')
    if type(ix) is int and 0<ix<=len(opts) and opts[ix-1]['type']=='search':
        record['zoekterm']=choice.get('value','')
    if SENSITIVE.search(json.dumps({k:v for k,v in record.items() if k!='taak'},ensure_ascii=False)):return
    store=trace.store
    prefix='replay-'+trace.path.stem+'-'+str(d['tick'])
    meta=store.base/(prefix+'.json')
    if not PART.fullmatch(meta.name):return
    photo=meta.with_suffix('.jpg')
    with store.lock(False):
        if active(store)!=ticket or not trace.path.is_file():return
        for p in ordered(store)[KEEP-1:]:
            p.with_suffix('.jpg').unlink(missing_ok=True)
            p.unlink(missing_ok=True)
        if meta.exists() or photo.exists():return
        with tempfile.NamedTemporaryFile(dir=store.base,prefix='.tmp-',delete=False) as t:
            try:
                t.write(frame);t.close()
                save(meta,record)
                os.replace(t.name,photo)
            except Exception:
                meta.unlink(missing_ok=True)
                raise
            finally:
                try:os.unlink(t.name)
                except FileNotFoundError:pass
def status(ticket,n):
    if not ticket:return ['Privélog uit. Met ai logs prive aan bewaar je gedeelde taakbeelden en tekst maximaal één uur lokaal.']
    until=time.strftime('%H.%M',time.localtime(ticket[2]/1000))
    return [f'Privélog tot {until} uur · {n} stappen lokaal. Stoppen en wissen met ai logs prive uit.']
def command(store,args):
    from live_trace import save,read
    with store.lock():
        ticket=active(store)
        if args in (['uit'],['wis']):
            purge(store)
            return ['Privélog uit en gewist.']
        if args==['aan'] and not ticket:
            on,gen=store.state()
            if not on or not store.testing(gen):return ['Zet eerst in de app het testlog aan.']
            now=clock()
            ticket=(gen,now,now+WINDOW)
            save(store.base/FLAG,list(ticket))
        items=ordered(store)
        out=status(ticket,len(items))
        if not ticket:return out
        if args==['lijst']:
            for i,p in enumerate(items,1):
                _,start,_,tick=p.stem.split('-')
                out.append(f"{i:2}  {time.strftime('%H.%M.%S',time.localtime(int(start)/1000))}  stap {tick}")
        elif len(args)==2 and args[0]=='toon' and re.fullmatch('[1-9][0-9]?',args[1]):
            n=int(args[1])
            if n>len(items):return out+['Stap niet beschikbaar.']
            p=items[n-1]
            # Escape control characters, terminal sequences and bidi overrides.
            out+=[json.dumps(read(p),ensure_ascii=True,indent=2),str(p.with_suffix('.jpg'))]
        else:out.append('ai logs prive lijst · ai logs prive toon 1')
        return out
