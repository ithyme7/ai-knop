"""The tmux pane can outlive a link across multiple self-updates.
Use an isolated tmux server, no Android process or real pane access."""
import os,runpy,subprocess as sp,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.local/share/ai'))
import model_link as m
report=runpy.run_path(str(ROOT/'.local/bin/ai-live'))['status_report']
env=report.__globals__
now=int(time.time())
def frozen_header(created,deadline,events='Live • Bediening aan • vensterbeeld beschikbaar'):
    return lambda *a:sp.CompletedProcess(a,0,stdout='aiknop-live %d %s\n%s\n'%(created,deadline,events))
real=env['mux']
try:
    age=now-11*3600
    for extra in (1,30,3600,19663,28800):
        expiry=now+extra
        expected=time.strftime('%H.%M',time.localtime(expiry))
        with patch.object(time,'time',return_value=now):
            env['mux']=frozen_header(age,expiry)
            assert report()[0].endswith('tot '+expected+' uur')
            assert len(report((18,4))[0])<=18 and expected in report((18,4))[0]
            # Keep the header useful even when hours of progress have
            # already evicted the initial handshake from the scrollback.
            env['mux']=frozen_header(age,expiry,'Live • koppeling 8 uur\nAI-knop gekoppeld.')
            assert expected in report()[0]
            env['mux']=frozen_header(age,expiry,'Koppeling gesloten.')
            assert report()==['Opnieuw koppelen…']
    env['mux']=frozen_header(age,now-30)
    assert 'alleen de lopende taak' in report()[0]
    for bad in ('-1','abc','9'*8000,'',age-1,now+40000):
        env['mux']=frozen_header(age,bad)
        assert 'alleen de lopende taak' in report()[0]
    print('OK after upgrade, old pane, expired lease, truncated scrollback, malformed option, 18-column status')
finally:env['mux']=real
with tempfile.TemporaryDirectory() as h:
    base=Path(h)
    env['folder']=base
    socket=str(base/'session.sock')
    def mux(*args,check=True):
        return sp.run(['tmux','-S',socket,'-f','/dev/null',*args],check=check,
                      stdin=sp.DEVNULL,stderr=sp.PIPE,stdout=sp.PIPE,text=True,timeout=5).stdout.strip()
    def pane(name):
        return mux('display-message','-p','-t','='+name+':','#{pane_id}')
    def deadline(name):
        return mux('display-message','-p','-t','='+name+':','#{@aiknop_until}')
    try:
        for name in ('aiknop-live','separate-test'):
            mux('new-session','-d','-s',name,'--','cat')
        future=now+19222
        for name in ('separate-test','aiknop-live'):
            with patch.dict(os.environ,TMUX=socket+',123,0',TMUX_PANE=pane(name)):
                m.publish_expiry(base,future*1000)
            assert deadline(name)==(str(future) if name=='aiknop-live' else '')
        live=pane('aiknop-live')
        for bad,server in ((live+' a',socket),(live,socket+'-wrong'),('x',socket)):
            with patch.dict(os.environ,TMUX=server+',123,0',TMUX_PANE=bad):
                m.publish_expiry(base,(future+1)*1000)
            assert deadline('aiknop-live')==str(future)
        with patch.dict(os.environ,TMUX=socket+',123,0',TMUX_PANE=live):
            with patch.object(m.sp,'run',side_effect=sp.TimeoutExpired('tmux',.45)):
                m.publish_expiry(base,(future+1)*1000)
            assert deadline('aiknop-live')==str(future)
            m.publish_expiry(base,(future+1200)*1000)
        mux('send-keys','-t',live,'-l','Live • Bediening aan • vensterbeeld beschikbaar')
        mux('send-keys','-t',live,'Enter')
        for _ in range(25):
            if env['link_info']()[1]:break
            time.sleep(.025)
        assert time.strftime('%H.%M',time.localtime(future+1200)) in report()[0],report()
        assert deadline('separate-test')==''
        print('OK isolated tmux server, two lease values, wrong pane rejected, metadata only, no Android queries')
    finally:mux('kill-server',check=False)
