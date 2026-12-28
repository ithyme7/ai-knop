from pathlib import Path
import tempfile, subprocess, shutil, os, pty, termios, select, sys
script=Path('../bin/termux-file-editor').resolve()
with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    (home/'downloads').mkdir()
    file=home/'downloads'/'test.png'
    subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=blue:s=360x780','-frames:v','1',str(file)],check=True)
    fake=home/'codex'
    fake.write_text('#!'+(shutil.which('python') or shutil.which('python3'))+'\nimport sys,pathlib\nassert pathlib.Path(sys.argv[sys.argv.index("-i")+1]).is_file()\npathlib.Path("result").write_text(repr(sys.argv))')
    fake.chmod(0o700)
    for key in [b'0',b'\n',b'3',b'4',b'1',b'2']:
        m,s=pty.openpty()
        old=termios.tcgetattr(s)
        log=home/'result'
        log.unlink(missing_ok=True)
        proc=subprocess.Popen([sys.executable,str(script),str(file)],stdin=s,stdout=s,stderr=s,env=dict(os.environ,HOME=h,PATH=h+':'+os.environ['PATH']))
        def wait_for(prompt):
            buf=b''
            while prompt not in buf:
                assert select.select([m],[],[],4)[0],buf
                buf+=os.read(m,4096)
        try:
            wait_for(b'Keuze: ')
            os.write(m,key)
            if key in (b'1',b'2'):
                wait_for(b'Je vraag')
                os.write(m,b'mijn vraagje\n')
            assert proc.wait(timeout=5)==0
            assert termios.tcgetattr(s)==old
            if key in (b'0',b'\n'):
                assert not log.exists()
            else:
                result=log.read_text()
                assert ('--last' in result)==(key in (b'2',b'4'))
                assert ('eerstvolgende stap' if key in (b'3',b'4') else 'mijn vraagje') in result
        finally:
            if proc.poll() is None: proc.terminate()
            os.close(m);os.close(s)
print('6 terminal choices and terminal restoration OK')
