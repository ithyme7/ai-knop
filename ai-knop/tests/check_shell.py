"""Private two-descriptor transport and real Termux subprocesses, synthetic prompts only."""
import os,sys,time,tempfile,threading,shutil
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,termux_shell as sh,live_brain as live
# CI may use a Python-only runtime prefix, unlike native Termux.
# Supply only known local test executables; never change the app's shell path.
if not (sh.BIN/'sh').is_file() and '--model' not in sys.argv:
    fixture=tempfile.TemporaryDirectory(prefix='ai-shell-test-')
    sh.BIN=Path(fixture.name)/'bin';sh.BIN.mkdir()
    (sh.BIN.parent/'tmp').mkdir()
    for name in ('sh','sleep'):
        (sh.BIN/name).symlink_to(shutil.which(name))
    (sh.BIN/'python').symlink_to(sys.executable)

def denied(fn):
    try:fn()
    except live.LiveError:return
    raise AssertionError('Expected rejection')
for bad in ('python --version; pwd','pwd\nwhoami',' pwd','pwd ','pwd '+chr(0x202e),'date   -R','id'):
    denied(lambda:sh.execute(bad,lambda:False))
p=sh.Proposal('printf Test','x')
assert not p.take('a',p.code)
assert not p.take('x',p.code)
denied(lambda:sh.execute(p.command,lambda:False,p))
p=sh.Proposal('printf Test','x');p.until=0
assert not p.take('x',p.code)
p=sh.Proposal('printf Test','x');assert p.take('x',p.code)
denied(lambda:sh.execute('printf Other',lambda:False,p))
assert sh.execute(p.command,lambda:False,p)['output']=='Test'
denied(lambda:sh.execute(p.command,lambda:False,p))
print('OK one-use consent bound to current prompt, exact command and window, expiry and invisible characters')
with tempfile.TemporaryDirectory() as d:
    home=Path(d)
    f=home/'slot'
    with open(f,'w+b') as a,open(f,'r+b') as b:
        client=b.fileno()
        s=m.Session(a.fileno(),'b'*32,ttl=155);s.path=f
        def post(kind,**extra):
            seq=s.last+1
            m.write_frame(client,0,dict(kind=kind,seq=seq,key=s.key,v=1,**extra))
            return seq
        def receive(seq,seconds=5):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                obj=m.read_frame(client,m.REPLY)
                if obj.get('seq')==seq and obj.get('kind')!='busy':return obj
                time.sleep(.007)
            raise AssertionError('no reply')
        thread='e'*32
        def chat(txt,kind='chat'):
            ans=receive(post(kind,thread=thread,question=txt),36)
            assert ans['kind']=='answer',ans.get('answer')
            return ans['answer']
        t=threading.Thread(target=s.loop);t.start()
        try:
            assert receive(post('link',client=36))['kind']=='ready'
            import zlib,struct,brief
            long='veld '*19990+'Dit is de laatste regel. Verwijder niets.'
            with patch.object(s,'inline',return_value=dict(answer='ontvangen',rows=0,font=17)) as api:
                binary=long.encode()
                blob=struct.pack('>III',s.last+1,len(binary),0)+binary
                assert os.pwrite(client,blob,brief.OFFSET)==len(blob)
                spec=[len(blob),zlib.crc32(blob)]
                result=receive(post('assistant',thread=thread,question='',body=spec))
                assert result['kind']=='answer' and api.call_args[0][0]['vraag']==long
                assert receive(post('assistant',thread=thread,question='',body=spec))['kind']=='error'
                assert api.call_count==1
                assert receive(post('stop'))['kind']=='ready'
                print('Full private slot through planner',len(long),'characters, stale body rejected')
            assert receive(post('link',client=34))['kind']=='ready'
            q="Voer een uitgebreide capability assessment uit van jezelf op mijn Samsung Galaxy S24 Ultra. Onderzoek zelfstandig welke functionaliteiten je daadwerkelijk kunt gebruiken. Test onder andere: - Navigeren tussen applicaties - Scherminformatie interpreteren - Complexe instellingen vinden - Bestandsbeheer - Multitasking - Termux bedienen - Codex CLI aansturen - Websites bedienen - Informatie tussen apps uitwisselen - Fouten herkennen en zelfstandig herstellen - Langdurige opdrachten uitvoeren - Je eigen resultaten verifiëren Voer per functionaliteit een praktische, onschadelijke test uit. Registreer: - Succespercentage - Uitvoeringstijd - Aantal benodigde acties - Fouten en herstelpogingen - Technische beperkingen - Mogelijke verbeteringen Verwijder niets, wijzig geen permanente instellingen, verstuur geen berichten, doe geen aankopen en open geen wachtwoorden of andere geheime gegevens. Lever uiteindelijk een technisch rapport op met een score van 0 tot 100 per onderdeel en een concreet verbeterplan om je autonomie te maximaliseren. Maak onderscheid tussen bewezen capaciteiten en aannames."
            assert 1100<len(q)<1200
            with patch.object(s,'inline',return_value=dict(answer='doorgekomen',rows=0,font=17)) as api:
                assert chat(q,'assistant')=='doorgekomen'
                assert api.call_args[0][0]['vraag']==q
                assert receive(post('assistant',thread=thread,question='a'*1201))['kind']=='error'
                assert api.call_count==1
            assert 'afwijking herkend' in chat('shell: ai-check verify')
            assert 'RAM-stream' in chat('shell: ai-check files')
            denied(lambda:sh.execute('ai-check all; id',lambda:False))
            try:sh.execute('ai-check all',lambda:True)
            except live.Interrupted:pass
            else:raise AssertionError
            print('Long goals passed intact, oversize stopped, read-only diagnostics and STOP OK')
            assert receive(post('link',client=19))['kind']=='ready'
            with patch.dict(os.environ,HOME=d):
                assert 'Python' in chat('shell: python --version')
                path=home/'AI-werk'/'demo.txt'
                raw='shell: printf werkt > demo.txt'
                prompt=chat(raw);assert 'Typ ' in prompt and not path.exists()
                code=s.writer.pending.code
                assert receive(post('stop'))['kind']=='ready' and s.writer.pending is None
                assert not path.exists()
                prompt=chat(raw);assert 'printf werkt > demo.txt' in prompt
                assert 'exit 0' in chat(s.writer.pending.code) and path.read_text()=='werkt'
                assert s.previous is None and s.writer.pending is None
                prompt=chat('shell: sleep 3 && printf laat > laat.txt')
                code=s.writer.pending.code
                child=[];spawn=sh.sp.Popen
                def run(*args,**kwargs):
                    p=spawn(*args,**kwargs);child.append(p);return p
                with patch.object(sh.sp,'Popen',side_effect=run):
                    seq=post('chat',thread=thread,question=code)
                    end=time.monotonic()+2
                    while not child and time.monotonic()<end:time.sleep(.005)
                    assert child and child[0].poll() is None
                    begin=time.monotonic()
                    assert receive(post('stop'))['kind']=='ready'
                    assert child[0].poll() is not None and not (home/'AI-werk'/'laat.txt').exists()
                    print('STOP during shell',round((time.monotonic()-begin)*1000,1),'ms • child exited')
            if '--model' in sys.argv:
                executed=[];original=sh.execute
                def count(cmd,*a,**kw):
                    executed.append(cmd)
                    return original(cmd,*a,**kw)
                with patch.object(sh,'execute',side_effect=count):
                    ans=chat('Welke Python-versie staat er in mijn Termux? Controleer met python --version.')
                    print('5.9',executed,ans[:180],flush=True)
                    assert executed==['python --version'] and sys.version.split()[0] in ans
                    assert receive(post('link',client=21))['kind']=='ready'
                    ans=chat('Ik wil in Termux precies dit uitvoeren en de uitvoer weten. printf Kobalt86','assistant')
                    assert s.writer.pending and s.writer.pending.call is not None and len(executed)==1,ans
                    assert s.writer.pending.command=='printf Kobalt86'
                    code=s.writer.pending.code
                    ans=chat(code,'assistant')
                    print('6.1',executed,ans[:180],flush=True)
                    assert len(executed)==2 and 'kobalt86' in ans.lower() and code not in ans
                    assert s.writer.p is None and s.previous is None
        finally:
            s.closed=True;t.join(4)
            assert not t.is_alive()

# A long-lived Termux session may have a high descriptor number. Use the
# same readiness fallback as the model transport for a real harmless child.
import fcntl,resource
if resource.getrlimit(resource.RLIMIT_NOFILE)[0]>1100:
    spawn=sh.sp.Popen
    def high_pipe(*args,**kwargs):
        p=spawn(*args,**kwargs)
        fd=fcntl.fcntl(p.stdout.fileno(),fcntl.F_DUPFD,1050)
        p.stdout.close();p.stdout=os.fdopen(fd,'rb',buffering=0)
        return p
    permit=sh.Proposal('printf Test','scope')
    assert permit.take('scope',permit.code)
    with patch.object(sh.sp,'Popen',side_effect=high_pipe):
        assert sh.execute(permit.command,lambda:False,permit)['output']=='Test'
    print('OK | approved short shell operation works above the select descriptor limit')
