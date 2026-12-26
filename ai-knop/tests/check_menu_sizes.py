"""Use the phone menu in a temporary PTY at several usable popup sizes.
Only the key for returning to chat is pressed. Android activities stay closed."""
from pathlib import Path
import os,pty,re,select,subprocess as sp,tempfile,termios,time
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as h:
    for height,width in [(13,48),(11,29),(10,40),(7,32),(6,27),(5,26),(4,18)]:
        m,s=pty.openpty()
        termios.tcsetwinsize(s,(height,width))
        p=sp.Popen([str(root/'.local/bin/ai-snel')],env=dict(os.environ,HOME=h,TERM='xterm-256color'),
                   cwd=h,stdin=s,stdout=s,stderr=s,start_new_session=True)
        try:
            data=b''
            limit=time.monotonic()+3
            while time.monotonic()<limit:
                if select.select([m],[],[],.06)[0]:data+=os.read(m,4096)
                elif b'Terug' in data:break
            output=re.sub(r'\x1b\[[\d;]*m','',data.decode()).replace('\r','')
            lines=output.splitlines()
            assert len(lines)<=height and max(map(len,lines))<=width,(height,width,lines)
            for key in 'voalkbsu0':
                assert re.search(r'(?<!\S)'+key+r' ',output),(key,lines)
            os.write(m,b'0')
            assert p.wait(timeout=2)==0
            print(width,height,len(lines),max(map(len,lines)),'OK')
        finally:
            if p.poll() is None:p.terminate();p.wait(timeout=2)
            os.close(m);os.close(s)
