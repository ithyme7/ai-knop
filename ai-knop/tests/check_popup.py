"""Use the real popup launcher in an already attached private client."""
import os,pty,tempfile,shutil,termios,subprocess as sp,time,sys
import select
download="--download" in sys.argv
upgrade=download or "--upgrade" in sys.argv
keyboard="--keyboard" in sys.argv
local="--local" in sys.argv
warm="--warm" in sys.argv
live=local or warm or "--live" in sys.argv
status="--status" in sys.argv
existing="--existing" in sys.argv
import xml.etree.ElementTree as ET
version=ET.parse('AndroidManifest.xml').getroot().get('{http://schemas.android.com/apk/res/android}versionCode')
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'.local'
with tempfile.TemporaryDirectory() as h:
    home=Path(h);data=home/'.local'/'share'/'ai'; data.mkdir(parents=True)
    scripts=home/'.local'/'bin'; scripts.mkdir()
    client=(scripts/'ai')
    client.write_text((src/'bin/ai').read_text().replace('/system/bin/pm list packages','pm list packages'));client.chmod(0o700)
    shutil.copy2(src/'bin/ai-snel',scripts/'ai-snel')
    if keyboard:
        f=scripts/'ai-snel';f.write_text(f.read_text().replace('/system/bin/cmd package list packages','pm list packages'))
    if live or status:
        script=scripts/'ai-live'
        script.write_text((src/'bin/ai-live').read_text().replace('/system/bin/pm','pm'))
        script.chmod(0o700)
        (scripts/'ai-voorstel').write_text('def send(home,s,installed=None):\n (home/"draft").write_text(s)\n')
    if local:shutil.copy2(src/'share/ai/phone.py',data/'phone.py')
    if download:
        (home/'ai-knop').mkdir()
        (home/'ai-knop/AI-knop.apk').symlink_to(src.parent/'ai-knop/AI-knop.apk')
        (home/'ai-knop/download_local.py').write_text('from pathlib import Path\n(Path.home()/"download").write_text("ok")\n')
    else:
        (home/'ai-knop').symlink_to(src.parent/'ai-knop')
    updater=scripts/'ai-installatie'
    updater.write_text((src/'bin/ai-installatie').read_text().replace('/system/bin/pm list packages','pm list packages'))
    updater.chmod(0o700)
    (home/'code').write_text('19' if download else '7' if upgrade else version)
    am=scripts/'am'
    am.write_text('#!'+shutil.which("bash")+'\necho "$*" > "$HOME/requested"\n')
    am.chmod(0o700)
    stub=scripts/'pm' 
    stub.write_text('#!'+shutil.which("bash")+'\necho "package:nl.lokaal.aiknop versionCode:$(cat "$HOME/code")"\n');stub.chmod(0o700)
    (data/'model_link.py').write_text('from pathlib import Path\nimport time\n(Path.home()/"asked").write_text("active")\nprint("Live • Bediening aan • vensterbeeld beschikbaar",flush=True)\ntime.sleep(15)\n')
    env=dict(os.environ,HOME=h,PATH=str(scripts)+':'+os.environ['PATH'],TERM='xterm-256color')
    env.pop('TMUX',None)
    def mux(*args,check=True):
        return sp.run(['tmux','-S',str(data/'session.sock'),*args],cwd=h,env=env,capture_output=True,text=True,check=check)
    def waitfile(path):
        for i in range(130):
            if (home/path).exists():return (home/path).read_text().strip()
            time.sleep(.04)
        return ''
    m,s=pty.openpty();termios.tcsetwinsize(s,(50,54))
    proc=sp.Popen(['tmux','-S',str(data/'session.sock'),'-f','/dev/null','new-session','--','bash','-c','echo ready >"$HOME/r"; cat >"$HOME/chat"'],cwd=h,env=env,stdin=s,stdout=s,stderr=s,start_new_session=True)
    try:
        assert waitfile('r')
        mux('source-file',str(src/'share/ai/tmux.conf'))
        time.sleep(.17)
        if status or existing or warm:
            mux('new-session','-d','-s','aiknop-live','--','bash','-c',
                'echo "Live • Bediening aan • vensterbeeld beschikbaar"; echo "Live • 774 ms • model 0× • scans 8× 92 ms • beeld 0 ms • antwoorden 60 ms"; echo "Live • proef-gelukt • stappen 2"; sleep 12')
            pid=mux('display-message','-t','aiknop-live:','-p','#{pane_pid}').stdout
        os.write(m,b'\x18\x07');time.sleep(.35);os.write(m,b'u' if download else b's' if status else b'v' if live else b'k' if keyboard else b'l')
        if live:
            time.sleep(.28)
            goal='open rekenmachine' if local else 'zoek naar Home met spaties en $tekst'
            os.write(m,(goal+'\n').encode())
            assert waitfile('draft')=="taak live "+goal
            if not local:assert 'zoek naar' not in mux('list-panes','-t','aiknop-live:', '-F','#{pane_start_command}').stdout
            time.sleep(.24)
        if upgrade:
            start=time.monotonic()
            while not (home/'requested').exists() and time.monotonic()-start<10:time.sleep(.07)
            req=(home/'requested').read_text()
            assert 'android.intent.action.VIEW' in req and 'application/vnd.android.package-archive' in req and 'content://com.termux.files' in req,req
            assert not (home/'asked').exists()
            if download:
                output=b''
                end=time.monotonic()+2
                while time.monotonic()<end and b'Downloads' not in output:
                    if select.select([m],[],[],.1)[0]:output+=os.read(m,8192)
                assert b'Downloads' in output, output[-500:]
                os.write(m,b'd')
                assert waitfile('download')=='ok'
                assert not (home/'asked').exists()
            (home/'code').write_text(version)
            assert waitfile('asked')=='active', 'no automatic link after update'
        if existing:
            assert 'nl.lokaal.aiknop/.Main' in waitfile('requested')
            assert not (home/'asked').exists()
            assert mux('display-message','-t','aiknop-live:','-p','#{pane_pid}').stdout==pid
            time.sleep(.15)
        elif status:
            output=b''
            end=time.monotonic()+3
            while time.monotonic()<end and b'774' not in output:
                if select.select([m],[],[],.1)[0]:output+=os.read(m,8192)
            assert b'774' in output and b'Proef' in output,output[-500:]
            assert not (home/'asked').exists()
            os.write(m,b'\n');time.sleep(.22)
        elif warm:
            assert not (home/'asked').exists() and not (home/'requested').exists()
            assert mux('display-message','-t','aiknop-live:','-p','#{pane_pid}').stdout==pid
        elif local:
            assert not (home/'asked').exists() and 'aiknop-live' not in mux('list-sessions').stdout
            print('AI → v → exact direct app needs no model session')
        else:
            assert waitfile('asked')=='active',mux('list-sessions').stdout
            assert 'aiknop-live' in mux('list-sessions').stdout
        os.write(m,b'terug\n');time.sleep(.2)
        assert (home/'chat').read_text()=='terug\n',(home/'chat').read_bytes()
        if download:print('AI → U → D visible, download, simulated installation, automatic link OK')
        elif upgrade:print('Version 3.3 → L → Android update prompt → simulated installation → automatic link OK')
        if warm:print('AI → v hands a new goal to an existing link without a second pairing, chat intact OK')
        elif existing:print('AI → l reuses a live session and returns to the chat OK')
        elif keyboard:print('AI → k starts a private link when disconnected OK')
        elif status:print('AI → s → duration and result → Enter returns to original chat OK')
        else:print('AI → v → Live → approved draft path, chat unchanged' if live else 'Live tmux reload → real popup → L starts detached link, leaves the current chat in front')
    finally:
        mux('kill-server',check=False)
        if proc.poll()==None:proc.terminate()
        proc.wait(timeout=3);os.close(m);os.close(s)
