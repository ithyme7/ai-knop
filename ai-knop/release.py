"""Build, run the phone regressions, and publish one signed private release.
No network, package install command, APK from Downloads, or system UI here.
"""
import os,re,struct,subprocess as sp,tempfile
from pathlib import Path
APP='nl.lokaal.aiknop'
ROOT=Path(__file__).resolve().parent
def release_sources(root=ROOT):
    # Keep the small text sources in memory for this one build. Do not copy
    # any runtime state, user documents, signing material or request slots.
    inputs={}
    for glob in ('*.java','*.sh','*.py','AndroidManifest.xml','res/**/*.xml',
                 'tests/**/*.java','tests/**/*.py','media-v1','../bin/termux-file-editor',
                 '../.local/share/ai/*.py','../.local/share/ai/tmux.conf',
                 *('../.local/bin/'+name for name in ('ai','ai-sessie','ai-voorstel','ai-installatie','ai-snel','ai-live'))):
        for path in root.glob(glob):
            if path.is_file():
                inputs[path]=path.read_bytes()
    return inputs
def verify_sources(snapshot,root=ROOT):
    if snapshot!=release_sources(root):
        raise SystemExit('De broncode of tests zijn tijdens de controle gewijzigd. Er is niets gepubliceerd.')
def run_script(files,name):
    # A running sh process can otherwise read half of a later edit to a
    # long script when its input buffer refills.
    sp.run(['sh','-c',files[ROOT/name].decode('utf-8'),name],check=True)
def output(*args):
    return sp.check_output(args,stdin=sp.DEVNULL,stderr=sp.DEVNULL,text=True,timeout=30)
def describe(path):
    line=output('aapt','dump','badging',path).splitlines()[0]
    info=re.match(r"package: name='nl\.lokaal\.aiknop' versionCode='(\d+)' versionName='([0-9.]+)'",line)
    certs=[v.split()[-1] for v in output('apksigner','verify','--print-certs',path).splitlines()
           if 'certificate SHA-256 digest:' in v]
    if not info or len(certs)!=1:raise ValueError('Onbekend installatiebestand')
    return int(info[1]),info[2],certs[0],set(output('aapt','dump','permissions',path).splitlines()[1:])
def pack(code,apk):
    if not 27<=code<2**31 or not 0<len(apk)<=2*1024*1024 or not apk.startswith(b'PK\x03\x04'):
        raise ValueError('Ongeldige update')
    return struct.pack('>4sII',b'AIK1',code,len(apk))+apk
def publish(folder,packet):
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:
        temp=Path(t.name)
        try:
            t.write(packet);t.flush();os.fsync(t.fileno())
            os.replace(temp,folder/'release.bin')
        finally:temp.unlink(missing_ok=True)
def main():
    os.umask(0o077)
    os.chdir(ROOT)
    before=release_sources()
    run_script(before,'build.sh')
    # Aliases is the one generated source. It is an input to all tests.
    before[ROOT/'Aliases.java']=(ROOT/'Aliases.java').read_bytes()
    verify_sources(before)
    apk=Path('AI-knop.apk')
    tested=apk.read_bytes()
    run_script(before,'test.sh')
    paths=output('/system/bin/pm','path','--user','0',APP).splitlines()
    current=next(s[8:] for s in paths if s.startswith('package:') and s.endswith('/base.apk'))
    old,_,sign,allowed=describe(current)
    code,name,cert,permissions=describe(apk)
    if tested!=apk.read_bytes() or cert!=sign:raise SystemExit('APK of ondertekening veranderd.')
    if old>=code:raise SystemExit('Deze of een nieuwere versie is al geïnstalleerd.')
    if old>=27 and not permissions<=allowed:raise SystemExit('Nieuwe rechten vereisen een handmatige update.')
    if old<27 and not permissions<=allowed|{"uses-permission: name='android.permission."+n+"'" for n in
                                           ('REQUEST_INSTALL_PACKAGES','UPDATE_PACKAGES_WITHOUT_USER_ACTION')}:
        raise SystemExit('Onverwachte rechten.')
    verify_sources(before)
    publish(Path.home()/'.local/share/ai',pack(code,tested))
    print('AI-knop',name,'getest en lokaal gepubliceerd.',flush=True)
    if old<27:
        print('Installeer de eerste versie met de updater via download_local.py.')
    else:
        print('De actieve koppeling haalt deze versie zelf op zodra de bediening vrij is.')
if __name__=='__main__':main()
