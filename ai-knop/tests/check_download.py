"""Fetch the update with a local client in place of Chrome. No Android intents."""
from pathlib import Path
import tempfile,subprocess,sys,os
base=Path(__file__).resolve().parents[1]
import xml.etree.ElementTree as ET
version=ET.parse(base/'AndroidManifest.xml').getroot().get('{http://schemas.android.com/apk/res/android}versionName')
expected='AI-knop-'+version+'.apk'
with tempfile.TemporaryDirectory() as h:
    home=Path(h)
    (home/'AI-knop.apk').symlink_to(base/'AI-knop.apk')
    (home/'Download').mkdir()
    script=home/'download.py'
    script.write_text((base/'download_local.py').read_text().replace('/storage/emulated/0/Download',h+'/Download'))
    stub=home/'am'
    stub.write_text('#!'+sys.executable+'\n'+'''import sys,subprocess
from urllib.parse import urlparse
u=sys.argv[-1]
assert urlparse(u).hostname=='127.0.0.1'
subprocess.Popen([sys.executable,'client.py',u,sys.argv[-1].split('/')[-1]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
''')
    stub.chmod(0o700)
    (home/'client.py').write_text('''from urllib.request import urlopen,Request
from urllib.error import HTTPError
import sys,pathlib
url=sys.argv[1]
try: urlopen(url+'/extra',timeout=2)
except HTTPError as e: assert e.code==404
else: raise AssertionError('request not rejected')
head=urlopen(Request(url,method='HEAD'),timeout=2)
assert head.status==200 and head.read()==b''
data=urlopen(url,timeout=2)
assert data.headers.get_content_type()=='application/vnd.android.package-archive'
assert data.headers.get_filename()==sys.argv[2]
assert data.headers['Cache-Control']=='no-store'
pathlib.Path('Download',data.headers.get_filename()).write_bytes(data.read())
''')
    env=dict(os.environ,PATH=h+':'+os.environ['PATH'])
    p=subprocess.run([sys.executable,str(script)],env=env,cwd=h,capture_output=True,timeout=14,text=True,check=True)
    assert 'Klaar.' in p.stdout,p.stdout
    assert (home/'Download'/expected).read_bytes()==(base/'AI-knop.apk').read_bytes()
    print('Local APK download fixture OK (loopback only, token, filename and byte equality)')
