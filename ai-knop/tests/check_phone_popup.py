"""Reproduce the Samsung terminal problem with a real tty and package lookup.
Only the launch is stubbed. No activity can open during this test."""
from pathlib import Path
import tempfile,sys,os,pty,subprocess as sp,termios,shutil,time,select
root=Path(__file__).resolve().parents[2]/'.local'
with tempfile.TemporaryDirectory() as h:
    home=Path(h);data=home/'.local/share/ai';data.mkdir(parents=True)
    scripts=home/'.local/bin';scripts.mkdir()
    for name in ('ai','ai-snel'):shutil.copy2(root/'bin'/name,scripts/name)
    shutil.copy2(root/'share/ai/phone.py',data/'phone.py')
    am=scripts/'am'
    am.write_text('#!'+shutil.which("bash")+'\n[ ! -t 0 ] || exit 7\nprintf "%s\\n" "$@" > "$HOME/requested"\n');am.chmod(0o700)
    proposal=scripts/'ai-voorstel'
    proposal.write_text('#!'+shutil.which("bash")+'\nprintf "%s" "$1" > "$HOME/goal"\n')
    proposal.chmod(0o700)
    env=dict(os.environ,HOME=h,PATH=str(scripts)+':'+os.environ['PATH'],TERM='xterm-256color')
    env.pop('TMUX',None)
    def mux(*args,check=True):
        return sp.run(['tmux','-S',str(data/'test.sock'),*args],cwd=h,env=env,capture_output=True,text=True,check=check)
    def waitfile(path):
        start=time.monotonic()
        while time.monotonic()-start<5:
            while select.select([m],[],[],0)[0]:os.read(m,8192)
            if (home/path).exists() and (home/path).stat().st_size>0:return (home/path).read_text().strip()
            time.sleep(.03)
        raise AssertionError('Ontbreekt '+path)
    m,s=pty.openpty();termios.tcsetwinsize(s,(50,54))
    proc=sp.Popen(['tmux','-S',str(data/'test.sock'),'-f',str(root/'share/ai/tmux.conf'),'new-session','--','bash','-c','echo ready >"$HOME/r"; cat >"$HOME/chat"'],cwd=h,env=env,stdin=s,stdout=s,stderr=s,start_new_session=True)
    try:
        assert waitfile('r')
        time.sleep(.2)
        os.write(m,b'\x18\x07');time.sleep(.32);os.write(m,b'o');time.sleep(.18)
        os.write(m,b'open instagram\n')
        args=waitfile('requested').splitlines()
        assert args[:9]==['start','-f','0x10200000','--activity-no-animation','-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER','-n']
        assert len(args)==10 and args[9].startswith('com.instagram.android/')
        time.sleep(.25);os.write(m,b'\x18\x07');time.sleep(.35);os.write(m,b'a')
        time.sleep(.28);os.write(m,b'zoek op YouTube naar origami\n')
        assert waitfile('goal')=='taak zoek op YouTube naar origami'
        time.sleep(.15);os.write(m,b'verder\n')
        assert waitfile('chat')=='verder'
        print('Samsung • echt toetsenbord in tmux → o → open instagram → echte Android-zoekopdracht → teststarter → a → taak → chat OK')
    finally:
        mux('kill-server',check=False)
        if proc.poll()==None:proc.terminate()
        try:proc.wait(timeout=3)
        except sp.TimeoutExpired:proc.kill();proc.wait(timeout=3)
        os.close(m);os.close(s)
