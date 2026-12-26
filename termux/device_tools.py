"""Fixed local measurements for a text turn. No arbitrary paths, shell, URLs,
installed-app catalogue, account info, screen contents or task text."""
import time,os,sys,struct,hashlib,subprocess,re,io
from pathlib import Path
from live_brain import Interrupted
NAMES=('runtime','codex','android','settings','transfer','verify','recover','files')
CHECKS=frozenset('ai-check '+k for k in (*NAMES,'all'))
def run(name,cancel):
    if 'ai-check '+name not in CHECKS:raise ValueError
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
        ok=False;detail=''
        try:
            if key=='runtime':
                version=step(local,sys.executable,'--version')
                ok=version=='Python '+sys.version.split()[0]
                if ok:detail=version
            elif key=='codex':
                version=step(local,str(Path(sys.executable).parent/'codex'),'--version')
                ok=bool(re.fullmatch(r'codex(-cli)? [0-9.]+(?:[-a-z0-9.]+)?',version))
                if ok:detail=version+' CLI'
            elif key=='android':
                model=step(local,'/system/bin/getprop','ro.product.model')
                sdk=step(local,'/system/bin/getprop','ro.build.version.sdk')
                ok=bool(re.fullmatch(r'[A-Za-z0-9. _-]{2,40}',model) and sdk.isdigit())
                if ok:detail=model+' API '+sdk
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
        return f'{key} {int(ok)}/1 {ms}ms {actions} stap(pen) {errors} fout(en) {recoveries} hersteld {detail}',ok
    if name!='all':
        results=[probe(name)]
    else:
        # Only the four fixed, independent, read-only process probes may run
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
                for key in NAMES[:4]:
                    check()
                    background_work[key]=pool.submit(background,key)
                pending=set(background_work.values())
                direct={key:probe(key) for key in NAMES[4:]}
                while pending:
                    check()
                    done,pending=wait(pending,.018,return_when=FIRST_COMPLETED)
                    for job in done:job.result()
                check()
                results=[background_work[key].result() if key in background_work else direct[key] for key in NAMES]
            finally:
                halt.set()
    check()
    return dict(exitcode=0 if all(b for a,b in results) else 1,status='lokale meting',
        output=' | '.join(a for a,b in results)+' | Eén proef per onderdeel. Geen bewijs voor onbeproefde functies.')

if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)>1 or (args and args[0] not in (*NAMES,'all')):
        sys.exit('Kies ai meting of één onderdeel uit '+', '.join(NAMES)+'.')
    try:
        measured=run(args[0] if args else 'all',lambda:False)
        print(measured['output'].replace(' | ','\n'))
        sys.exit(measured['exitcode'])
    except KeyboardInterrupt:sys.exit(130)

