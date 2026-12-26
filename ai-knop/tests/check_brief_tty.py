"""Termux composer in real PTYs. No app, file or pre-existing session is used."""
import os,subprocess as sp,sys,pty,select,hashlib,time,threading,shutil
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'.local/bin/ai-live'
snippet="""import runpy,sys,hashlib
go=runpy.run_path(sys.argv[1])['read_goal']
try:text=go()
except ValueError:print('OVERFLOW');sys.exit(1)
print('\\nRECEIPT'+hashlib.sha256(text.encode()).hexdigest())
"""
args=[sys.executable,'-c',snippet,str(src)]
for full in ['zoek in de bibliotheek. '+'x'*17500+' EINDE','森'*99995+' SLOT','🌿'*49997+' EINDE']:
    # Piping full Unicode avoids the separate OS limit on argv size.
    expected=('RECEIPT'+hashlib.sha256(full.encode()).hexdigest()).encode()
    got=sp.check_output(args,input=(full+'\n').encode(),timeout=8)
    assert expected in got
    if len(full)>90000:continue
    a,b=pty.openpty()
    env=dict(os.environ,TERM='xterm-256color',INPUTRC='/dev/null')
    p=sp.Popen(args,stdin=b,stdout=b,stderr=b,start_new_session=True,env=env)
    try:
        until=time.monotonic()+15
        buf=b'';sent=False
        def paste():
            data=memoryview((full+'\n').encode())
            while data:data=data[os.write(a,data[:2048]):]
        while time.monotonic()<until:
            if select.select([a],[],[],.08)[0]:
                buf=(buf+os.read(a,32768))[-16384:]
                if not sent and b'Doel  ' in buf:
                    threading.Thread(target=paste,daemon=True).start();sent=True
                if expected in buf:break
            elif p.poll() is not None:break
        assert sent and expected in buf,('incomplete paste',len(full))
        assert p.wait(2)==0
    finally:
        if p.poll() is None:p.terminate();p.wait(3)
        os.close(a);os.close(b)
over=sp.run(args,input=b'x'*100002,stdout=sp.PIPE,timeout=4)
assert over.returncode==1 and b'OVERFLOW' in over.stdout
print('Long PTY paste, piped 100000 characters, Unicode and overflow OK')

