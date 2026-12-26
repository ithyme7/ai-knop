"""Check the home shortcut without launching Android or issuing any commands."""
import os,subprocess,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
with tempfile.TemporaryDirectory() as td:
    stub=Path(td)/'am'
    stub.write_text('#!/data/data/com.termux/files/usr/bin/bash\nprintf "%s\\n" "$@"\n')
    stub.chmod(0o700)
    env=dict(os.environ, HOME=td, PATH=td+':'+os.environ['PATH'])
    cmd=Path('../.local/bin/ai').resolve()
    for arg,data in [(['oefen'],''),([], 'T'),([], 't')]:
        p=subprocess.run([str(cmd)]+arg,env=env,input=data,capture_output=True,check=True,text=True,timeout=4)
        assert p.stdout.splitlines()[-4:]==['start','--activity-clear-top','-n','nl.lokaal.aiknop/.Main'],p.stdout
        assert 'VOORSTEL' not in p.stdout
    update=Path(td)/'.local/bin/ai-installatie'
    update.parent.mkdir(parents=True)
    update.write_text('#!/data/data/com.termux/files/usr/bin/bash\nprintf "installer=%s" "$1"\n')
    update.chmod(0o700)
    for data in ['u','U']:
        p=subprocess.run([str(cmd)],env=env,input=data,capture_output=True,check=True,text=True,timeout=4)
        assert p.stdout.endswith('installer=update'),p.stdout
ns='{http://schemas.android.com/apk/res/android}'
manifest=ET.parse('AndroidManifest.xml')
activities={a.get(ns+'name'):a for a in manifest.findall('application/activity')}
assert activities['.Practice'].get(ns+'exported')=='false'
before=ET.parse('v31-source/AndroidManifest.xml')
perms=lambda root:{p.get(ns+'name') for p in root.findall('uses-permission')}
assert perms(manifest)==perms(before)|{'android.permission.REQUEST_INSTALL_PACKAGES','android.permission.UPDATE_PACKAGES_WITHOUT_USER_ACTION'}
assert manifest.find("application/receiver[@"+ns+"name='.SelfUpdate']").get(ns+'exported')=='false'
print('Home-only shortcut, U/u, private installer and only two update permissions added OK')
