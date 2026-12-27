"""Actual frozen ModelLink handshake to local synthetic provider on owned CI emulator.
No task, no actual model, no Termux application, no user device, no network.
"""
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'emulator'))
from smoke import Emulator
from protocol import HandshakeOnly, OFFSET, SLOT, decode

PEER='com.termux'
CLIENT='nl.routeproef.agent'
FILE='files/route-fixture.bin'

def raw_file(emu):
    return subprocess.check_output([emu.adb,'-s',emu.serial,'exec-out','run-as',PEER,'cat',FILE],timeout=5)

def await_link(emu):
    deadline=time.monotonic()+15
    meta=None
    while time.monotonic()<deadline:
        try:
            if meta is None:meta=json.loads(emu.call('shell','run-as',PEER,'cat','files/peer.json'))
            raw=raw_file(emu)
            frame=raw[:SLOT]
            req=decode(frame)
            if req['kind']=='link':return HandshakeOnly(meta['key'],meta['expires']),frame,req
        except (RuntimeError,ValueError,KeyError,subprocess.CalledProcessError):
            pass
        time.sleep(.04)
    raise RuntimeError('actual client link envelope not observed')

def visible_link(emu):
    path='/sdcard/route20x-link-fixture.xml'
    end=time.monotonic()+12
    while time.monotonic()<end:
        emu.call('shell','rm','-f',path)
        out=emu.call('shell','uiautomator','dump',path,timeout=12)
        if 'ERROR' not in out.upper():
            tree=ET.fromstring(emu.call('shell','cat',path))
            hits=[n for n in tree.iter('node') if n.get('package')==CLIENT and
                  (n.get('text') or '').startswith('Codex verbonden')]
            if len(hits)==1:return True
        time.sleep(.2)
    return False

def main(emu,client,peer):
    emu.guard()
    for pkg in (CLIENT,PEER):
        if emu.call('shell','pm','list','packages',pkg).strip():
            raise RuntimeError('refusing to replace existing package '+pkg)
    installed=[]
    try:
        for pkg,apk in ((CLIENT,client),(PEER,peer)):
            emu.call('install','--no-incremental',str(apk),timeout=60)
            installed.append(pkg)
        emu.guard()
        start=time.monotonic_ns()
        out=emu.call('shell','am','start','-W','-n',PEER+'/nl.routeproef.peer.PeerActivity')
        if 'Status: ok' not in out:raise RuntimeError('synthetic peer failed to launch')
        session,frame,req=await_link(emu)
        if req.get('client')!=66 or req.get('controls') is not False or req.get('capture') is not False:
            raise RuntimeError('unexpected pinned/stripped handshake '+str({k:req.get(k) for k in ('client','controls','capture')}))
        observed=time.monotonic_ns()
        response=session.receive(frame)
        emu.call('shell','-T',f'run-as {PEER} dd of={FILE} bs={OFFSET} seek=1 conv=notrunc',raw=response)
        if not visible_link(emu):raise AssertionError('actual Main never displayed connected state')
        finished=time.monotonic_ns()
        # The real file carries one link request. No task is scheduled.
        final=decode(raw_file(emu)[:SLOT])
        if final.get('seq')!=1 or final.get('kind')!='link':
            raise AssertionError('unexpected extra request during handshake')
        print(json.dumps(dict(measurement='actual frozen 10.6 private-file handshake with synthetic local peer',
            native_link_envelopes=len(session.requests),visible_connected_accessibility_marker=True,
            client_version=66,controls_enabled=False,capture_enabled=False,
            host_launch_to_link_ms=(observed-start)/1e6,
            host_launch_to_observed_connected_ms=(finished-start)/1e6,
            actual_model_calls=0,jarvis_task_runs=0,physical_device_runs=0,physical_speedup_measured=False),indent=2))
    finally:
        emu.guard()
        for pkg in reversed(installed):emu.call('uninstall',pkg,timeout=30)

if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit('usage: handshake.py ADB SERIAL OWNED_AVD CLIENT_APK PEER_APK')
    main(Emulator(*sys.argv[1:4]),Path(sys.argv[4]),Path(sys.argv[5]))
