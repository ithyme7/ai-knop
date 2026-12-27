"""Android diagnostics must remain cancellable on their owning thread."""
import io,statistics,subprocess,sys,threading,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import device_tools as d
def interrupted(poll):
    try:d.run('all',poll)
    except d.Interrupted:pass
    else:raise AssertionError('STOP did not abort')
    assert all(not t.name.startswith('ai-check') for t in threading.enumerate())
owner=threading.current_thread()
def current():
    assert threading.current_thread() is owner
    return False
real=subprocess.Popen
with patch.object(d.subprocess,'Popen',side_effect=AssertionError('unexpected command')):
    interrupted(lambda:True)
    for name in ('', 'ALL','detect','all --version','android\nall','git git','android all',
                 'machine;pwd','runtime $(date)','git  files','kernel\tgit','git ',' runtime','git\0'):
        assert not d.diagnostic('ai-check '+name)
        try:d.run(name,current)
        except ValueError:pass
        else:raise AssertionError('unknown probe accepted')
    assert d.diagnostic('ai-check kernel verify machine')
    brief=d.run('kernel verify machine',current)
    assert brief['exitcode']==0 and 'API' not in brief['output']
    assert brief['waarden']=={'kernel':d.os.uname().sysname,'machine':d.os.uname().machine}
    assert [s.split()[0] for s in brief['output'].split(' | ')[:-1]]==['kernel','verify','machine']
    for key in ('files','recover','verify','transfer'):
        assert d.run(key,current)['exitcode']==0
# Real processes contain no commands or paths from the host or model. They
# simply block until the production cancellation path reaps them.
durations=[]
for stop_after in (1,2,3,4,4,4,4,4):
    children=[]
    times=[]
    def sleeper(cmd,**options):
        assert threading.current_thread() is not owner
        p=real([sys.executable,'-I','-S','-c','import time; time.sleep(4)'],**options)
        children.append(p)
        return p
    def halt():
        current()
        if len(children)<stop_after:return False
        times.append(time.monotonic_ns())
        return True
    with patch.object(d.subprocess,'Popen',side_effect=sleeper):
        interrupted(halt)
    assert len(times)==1 and stop_after<=len(children)<=4
    assert all(p.returncode is not None and p.stdout.closed for p in children)
    durations.append((time.monotonic_ns()-times[0])/1e6)
# Failure in one diagnostic does not hide a successful result from another.
class Fake:
    def __init__(self,cmd,**options):
        self.stdout=io.BytesIO()
        self.returncode=0
        self.cmd=cmd
    def communicate(self,timeout):
        if self.cmd[-1]=='ro.product.model':return b'SM-TEST',None
        if self.cmd[-1]=='ro.build.version.sdk':return b'36',None
        if self.cmd[-1]=='package:nl.lokaal.aiknop':return b'com.android.settings/Fake',None
        if self.cmd[0].endswith('/git'):return b'git version 2.98.0',None
        if self.cmd[0].endswith('/codex'):
            self.returncode=1
            return b'PRIVATE_NOT_IN_RESULT',None
        return ('Python '+sys.version.split()[0]).encode(),None
    def poll(self):return self.returncode
    def wait(self):return self.returncode
with patch.object(d.subprocess,'Popen',Fake):
    selection=d.run('git kernel runtime codex',current)
    assert selection['exitcode']==1 and '2.98.0' in selection['output']
    assert 'PRIVATE' not in str(selection) and 'android' not in selection['output']
    assert list(selection['waarden'])==['git','kernel','python']
    assert selection['waarden']['python']==sys.version.split()[0] and selection['waarden']['git']=='2.98.0'
    assert 'codex' not in selection['waarden']
    assert [s.split()[0] for s in selection['output'].split(' | ')[:-1]]==['git','kernel','runtime','codex']
    answer=d.run('all',current)
    assert answer['exitcode']==1 and 'PRIVATE' not in str(answer)
    assert answer['waarden']=={'python':sys.version.split()[0],'model':'SM-TEST','api':'36'}
    for i,k in enumerate(d.NAMES):
        assert answer['output'].split(' | ')[i].startswith(k+(' 0/1 ' if k=='codex' else ' 1/1 ')),answer
class Mixed(Fake):
    def communicate(self,timeout):
        if self.cmd[-1]=='ro.build.version.sdk':return b'PRIVATE_NOT_IN_RESULT',None
        if self.cmd[0].endswith('/codex'):return b'codex-cli 0.180.0-rc.2',None
        return super().communicate(timeout)
with patch.object(d.subprocess,'Popen',Mixed):
    mixed=d.run('codex android',current)
    assert mixed['waarden']=={'codex':'0.180.0-rc.2'} and 'SM-TEST' not in str(mixed)
    assert 'PRIVATE' not in str(mixed) and mixed['exitcode']==1
print('OK • 8 STOP points with 1–4 real sleeping processes, owner-only cancel, ordered results and isolated failure')
print('Time from STOP observation to all workers gone, median %.2f ms, max %.2f ms'%(statistics.median(durations),max(durations)))
