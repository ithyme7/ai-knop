"""Exercise the existing AI keyboard macro against a private test tmux."""
import os,pty,tempfile,shutil,termios,subprocess as sp,time,select
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'.local'
with tempfile.TemporaryDirectory() as h:
    home=Path(h);data=home/'.local'/'share'/'ai'; data.mkdir(parents=True)
    scripts=home/'.local'/'bin'; scripts.mkdir()
    shutil.copy2(src/'share/ai/tmux.conf',data/'tmux.conf')
    child=scripts/'ai-snel'
    child.write_text('#!'+shutil.which("bash")+'\necho "OPEN" >"$HOME/menu"\nread -rsn1 key; echo "$key" >"$HOME/result"\n')
    child.chmod(0o700)
    env=dict(os.environ,HOME=h,PATH=str(scripts)+':'+os.environ['PATH'],TERM='xterm-256color')
    env.pop('TMUX',None)
    def mux(*args,check=True):
        return sp.run(['tmux','-S',str(data/'session.sock'),*args],cwd=h,env=env,capture_output=True,text=True,check=check)
    def until(path):
        for i in range(50):
            if (home/path).exists():return (home/path).read_text().strip()
            time.sleep(.04)
        return ''
    m,s=pty.openpty()
    termios.tcsetwinsize(s,(50,54))
    proc=sp.Popen(['tmux','-S',str(data/'session.sock'),'-f',str(data/'tmux.conf'),'new-session','--','bash','-c','echo ready >"$HOME/r"; cat >"$HOME/chat"'],cwd=h,env=env,stdin=s,stdout=s,stderr=s,start_new_session=True)
    try:
        assert until('r')
        time.sleep(.18)
        os.write(m,b'\x18\x07')
        assert until('menu')=='OPEN',(mux('show-options','-s','user-keys',check=False).stdout,mux('list-keys','-T','root','User0',check=False).stdout)
        os.write(m,b'l')
        assert until('result')=='l'
        time.sleep(.15)
        os.write(m,b'na menu\n');time.sleep(.12)
        assert (home/'chat').read_text()=='na menu\n',(home/'chat').read_bytes()
        print('Termux AI key → L inside test tmux returns to same chat, no keystrokes leak')
    finally:
        mux('kill-server',check=False)
        if proc.poll()==None:proc.terminate()
        proc.wait(timeout=3);os.close(m);os.close(s)
