"""Simulate the Android package manager. Nothing is installed or opened."""
import os,subprocess,tempfile
from pathlib import Path
base=Path(__file__).resolve().parents[1]
import xml.etree.ElementTree as ET
code=int(ET.parse(base/'AndroidManifest.xml').getroot().get('{http://schemas.android.com/apk/res/android}versionCode'))
with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    (home/'ai-knop').symlink_to(base)
    installer=home/'ai-installatie'
    source=(base.parent/'.local/bin/ai-installatie').read_text()
    installer.write_text(source.replace('/system/bin/pm list packages','pm list packages'))
    installer.chmod(0o700)
    for name,cmd in {'am':'echo "$*" > "$HOME/log";echo "AM $*"','pm':'if [ "$SIM" != missing ]; then echo "package:nl.lokaal.aiknop versionCode:$SIM"; fi'}.items():
        exe=home/name
        exe.write_text('#!/data/data/com.termux/files/usr/bin/bash\n'+cmd+'\n')
        exe.chmod(0o700)
    for version,action,should_open in [(str(code-1),'knop',True),(str(code),'update',True),(str(code+1),'update',True),(str(code-1),'update',False),('missing','update',False)]:
        env=dict(os.environ,PATH=h+':'+os.environ['PATH'],HOME=h,SIM=version)
        out=subprocess.run([str(installer),action],env=env,capture_output=True,stdin=subprocess.DEVNULL,text=True,timeout=10)
        assert out.returncode==0,(out.stdout,out.stderr)
        intent=(home/'log').read_text().strip()
        (home/'log').unlink()
        if should_open:
            assert out.stdout.strip()=='AM start --activity-clear-top -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n nl.lokaal.aiknop/.Main',out.stdout
        else:
            assert intent=='start -a android.intent.action.VIEW -p com.google.android.packageinstaller --grant-read-uri-permission -t application/vnd.android.package-archive -d content://com.termux.files'+h+'/ai-knop/AI-knop.apk',intent
            assert 'Tik in Android op Bijwerken' in out.stdout and 'AM start' not in out.stdout,out.stdout
    print('Updater checks OK (existing, current, newer, missing, update with user confirmation)')
