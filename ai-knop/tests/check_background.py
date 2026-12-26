"""Detach and reconnect a sealed test session, without touching live terminals."""
import os,pty,tempfile,shutil,termios,subprocess as sp,time
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'.local'
with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    data=home/'.local'/'share'/'ai'; data.mkdir(parents=True)
    scripts=home/'.local'/'bin'; scripts.mkdir()
    shutil.copy2(src/'share/ai/tmux.conf',data/'tmux.conf')
    for s in ('ai','ai-sessie'):shutil.copy2(src/'bin'/s,scripts/s)
    child=scripts/'codex'
    child.write_text('#!'+shutil.which("bash")+'\necho "$$ $*" >>"$HOME/called"\necho READY\nwhile read -r line; do echo "$line" >>"$HOME/log"; done\n')
    child.chmod(0o700)
    env=dict(os.environ,HOME=h,PATH=str(scripts)+':'+os.environ['PATH'],TERM='xterm-256color')
    env.pop('TMUX',None)
    def mux(*args,check=True):
        return sp.run(['tmux','-S',str(data/'session.sock'),*args],cwd=h,env=env,capture_output=True,text=True,check=check)
    def start(arg):
        m,s=pty.openpty()
        termios.tcsetwinsize(s,(40,75))
        proc=sp.Popen([str(scripts/'ai'),arg],cwd=h,env=env,stdin=s,stdout=s,stderr=s,start_new_session=True)
        for i in range(40):
            time.sleep(.075)
            if proc.poll()!=None:
                os.close(s)
                raise AssertionError(os.read(m,4096))
            if (home/'called').exists() and mux('list-clients',check=False).stdout:break
        else:raise AssertionError("Session startup failed")
        return proc,m,s
    def detach(t):
        proc,m,s=t
        mux('detach-client','-s','0')
        assert proc.wait(timeout=3)==0
        os.close(m);os.close(s)
    try:
        detach(start('nieuw'))
        pid=(home/'called').read_text()
        print('Detached',mux('list-sessions','-O','activity','-r','-F','#{session_id} #{session_path}').stdout)
        mux('send-keys','-t','0','achtergrond','Enter')
        for i in range(20):
            if (home/'log').exists():break
            time.sleep(.05)
        assert (home/'log').read_text().strip()=='achtergrond'
        t=start('verder')
        assert (home/'called').read_text()==pid
        assert mux('list-sessions','-F','#{session_attached}').stdout.strip()=='1'
        detach(t)
        print('Running while detached, same process after reconnect OK')
    finally:
        mux('kill-server',check=False)
