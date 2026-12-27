"""Fixed local measurements for a text turn. No arbitrary paths, shell, URLs,
installed-app catalogue, account info, screen contents or task text."""
import time,os,sys,struct,hashlib,subprocess,re,io
from pathlib import Path
from live_brain import Interrupted
NAMES=('runtime','codex','android','settings','transfer','verify','recover','files')
FIELDS=NAMES+('git','machine','kernel')
CHECKS=frozenset('ai-check '+k for k in (*FIELDS,'all'))
def requested(name):
    """A closed list of probe IDs. Never parse a command or pass a field to a process."""
    if type(name) is not str or len(name)>96:return ()
    if name=='all':return NAMES
    names=tuple(name.split(' '))
    if len(names)>len(FIELDS) or len(set(names))!=len(names) or not all(k in FIELDS for k in names):return ()
    return names
def diagnostic(cmd):
    return type(cmd) is str and cmd.startswith('ai-check ') and bool(requested(cmd[9:]))
def run(name,cancel):
    selected=requested(name)
    if not selected:raise ValueError
    def check():
        if cancel():raise Interrupted()
    def probe(key,stopped=cancel):
        def check():
            if stopped():raise Interrupted()
        actions=errors=recoveries=0
        start=time.monotonic_ns()
        def step(cb,*args,**kwargs):
            nonlocal actions
            check()
            actions+=1
            return cb(*args,**kwargs)
        def local(*args):
            check()
            # exact executable and argv only. Polling keeps STOP responsive.
            child=subprocess.Popen(args,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdout=subprocess.PIPE,
                env={'HOME':str(Path.home()),'PREFIX':str(Path(sys.executable).absolute().parent.parent),
                'PATH':str(Path(sys.executable).absolute().parent)+':/system/bin','LANG':'C.UTF-8',
                'TMPDIR':str(Path(sys.executable).absolute().parent.parent/'tmp')})
            try:
                until=time.monotonic()+2
                while time.monotonic()<until:
                    check()
                    try:
                        data=child.communicate(timeout=.018)[0]
                        if child.returncode!=0 or len(data)>1024:raise ValueError
                        return data.decode().strip()
                    except subprocess.TimeoutExpired:continue
                raise TimeoutError
            finally:
                if child.poll() is None:child.kill()
                child.wait()
                child.stdout.close()
        ok=False;detail='';values={}
        try:
            if key=='runtime':
                version=step(local,sys.executable,'--version')
                ok=version=='Python '+sys.version.split()[0]
                if ok:
                    detail=version
                    values['python']=version.split()[1]
            elif key in ('kernel','machine'):
                platform=step(os.uname)
                value=platform.sysname if key=='kernel' else platform.machine
                ok=bool(re.fullmatch(r'[A-Za-z0-9._-]{1,48}',value))
                if ok:
                    detail=value
                    values[key]=value
            elif key=='git':
                version=step(local,str(Path(sys.executable).parent/'git'),'--version')
                ok=bool(re.fullmatch(r'git version [0-9][A-Za-z0-9._-]{1,60}',version))
                if ok:
                    detail=version[12:]
                    values['git']=detail
            elif key=='codex':
                version=step(local,str(Path(sys.executable).parent/'codex'),'--version')
                ok=bool(re.fullmatch(r'codex(-cli)? [0-9.]+(?:[-a-z0-9.]+)?',version))
                if ok:
                    detail=version+' CLI'
                    values['codex']=version.split()[1]
            elif key=='android':
                model=step(local,'/system/bin/getprop','ro.product.model')
                sdk=step(local,'/system/bin/getprop','ro.build.version.sdk')
                ok=bool(re.fullmatch(r'[A-Za-z0-9. _-]{2,40}',model) and sdk.isdigit())
                if ok:
                    detail=model+' API '+sdk
                    values.update(model=model,api=sdk)
            elif key=='settings':
                intent=step(local,'/system/bin/pm','resolve-activity','--brief','--user','0','-a',
                   'android.settings.APPLICATION_DETAILS_SETTINGS','-p','com.android.settings','-d','package:nl.lokaal.aiknop')
                ok='com.android.settings/' in intent
                if ok:detail='appinfo gevonden, niet geopend'
            elif key=='files':
                with step(io.BytesIO) as stream:
                    step(stream.write,b'controle')
                    step(stream.seek,0)
                    ok=step(stream.read)==b'controle';detail='RAM-stream, geen schijftest'
            elif key=='transfer':
                a,b=step(os.pipe)
                try:
                    step(os.write,b,b'proef')
                    ok=step(os.read,a,5)==b'proef';detail='lokale pipe, geen apps'
                finally:os.close(a);os.close(b)
            elif key=='verify':
                content=b'Test voor AI-knop'
                digest=step(hashlib.sha256,content).digest()
                ok=step(hashlib.sha256,content+b'.').digest()!=digest and step(hashlib.sha256,content).digest()==digest
                detail='afwijking herkend'
            elif key=='recover':
                expected=struct.pack('>I',17)
                try:step(struct.unpack,'>I',expected[:3])
                except struct.error:
                    errors=1
                    ok=step(struct.unpack,'>I',expected)==(17,)
                    if ok:recoveries=1;detail='afgebroken testframe hersteld'
        except (OSError,ValueError,AttributeError,TimeoutError):pass
        check()
        if not ok:errors+=1;detail='geen bewijs'
        ms=round((time.monotonic_ns()-start)/1000000,2)
        return f'{key} {int(ok)}/1 {ms}ms {actions} stap(pen) {errors} fout(en) {recoveries} hersteld {detail}',ok,values if ok else {}
    launches=tuple(k for k in selected if k in NAMES[:4] or k=='git')
    if len(launches)<2:
        results=[probe(k) for k in selected]
    else:
        # At most four fixed, independent, read-only process probes may run
        # concurrently. The link's cancel callback owns an event descriptor:
        # only its caller polls it. Workers observe the one-way stop signal.
        check()
        from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
        from threading import Event
        halt=Event()
        def background(key):return probe(key,halt.is_set)
        with ThreadPoolExecutor(max_workers=4,thread_name_prefix='ai-check') as pool:
            try:
                background_work={}
                for key in launches:
                    check()
                    background_work[key]=pool.submit(background,key)
                pending=set(background_work.values())
                direct={key:probe(key) for key in selected if key not in launches}
                while pending:
                    check()
                    done,pending=wait(pending,.018,return_when=FIRST_COMPLETED)
                    for job in done:job.result()
                check()
                results=[background_work[key].result() if key in background_work else direct[key] for key in selected]
            finally:
                halt.set()
    check()
    # Only independently validated scalar results. Never parse a formatted
    # shell transcript back into model data or include a failed probe's text.
    values={k:v for _,ok,part in results if ok for k,v in part.items()}
    return dict(exitcode=0 if all(ok for _,ok,_ in results) else 1,status='lokale meting',
        waarden=values,output=' | '.join(line for line,_,_ in results)+
        ' | Eén proef per onderdeel. Geen bewijs voor onbeproefde functies.')

if __name__=='__main__':
    args=sys.argv[1:]
    if args and not requested(' '.join(args)):
        sys.exit('Kies ai meting of onderdelen uit '+', '.join(FIELDS)+'.')
    try:
        measured=run(' '.join(args) if args else 'all',lambda:False)
        print(measured['output'].replace(' | ','\n'))
        sys.exit(measured['exitcode'])
    except KeyboardInterrupt:sys.exit(130)

