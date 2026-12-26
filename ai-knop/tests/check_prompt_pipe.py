"""Large prompt transport with a responsive STOP and bounded wait."""
from pathlib import Path
import os,subprocess,sys,threading,time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from model_link import LinkError,write_prompt,wait_reply

class Process:
    def __init__(self,stream):self.stdin=stream
    def poll(self):return None

read_fd,write_fd=os.pipe()
proc=Process(os.fdopen(write_fd,'wb',buffering=0))
received=bytearray()
def reader():
    while chunk:=os.read(read_fd,8192):received.extend(chunk)
    os.close(read_fd)
worker=threading.Thread(target=reader);worker.start()
payload=('Dit is een lange opdracht 🐦 ' * 10000).encode()
assert write_prompt(proc,payload,lambda:False,time.monotonic()+5)
worker.join(5)
assert not worker.is_alive() and received==payload

for timed in (False,True):
    read_fd,write_fd=os.pipe()
    proc=Process(os.fdopen(write_fd,'wb',buffering=0))
    start=time.monotonic()
    try:
        cancel=lambda:not timed and time.monotonic()-start>.08
        try:result=write_prompt(proc,payload,cancel,start+(.08 if timed else 5))
        except LinkError:
            assert timed
        else:assert not timed and result is False
        assert time.monotonic()-start<1
    finally:proc.stdin.close();os.close(read_fd)

read_fd,write_fd=os.pipe();os.close(read_fd)
proc=Process(os.fdopen(write_fd,'wb',buffering=0))
try:
    try:write_prompt(proc,b'test',lambda:False,time.monotonic()+1)
    except LinkError:pass
    else:raise AssertionError('closed pipe accepted')
finally:proc.stdin.close()

proc=subprocess.Popen([sys.executable,'-c','pass'])
assert wait_reply(proc,lambda:False,time.monotonic()+2)
proc=subprocess.Popen([sys.executable,'-c','import time; time.sleep(5)'])
try:
    start=time.monotonic()
    assert not wait_reply(proc,lambda:time.monotonic()-start>.08,start+2)
    assert time.monotonic()-start<1
    try:wait_reply(proc,lambda:False,time.monotonic()+.08)
    except LinkError:pass
    else:raise AssertionError('timeout ignored')
finally:proc.terminate();proc.wait()
print('Long prompt, responsive process completion, STOP, timeout and disconnection OK')

from unittest.mock import patch
import model_link
read_fd,write_fd=os.pipe()
proc=Process(os.fdopen(write_fd,'wb',buffering=0))
try:
    with patch('live_brain.pipe_ready',wraps=model_link.live_brain.pipe_ready) as ready:
        try:write_prompt(proc,payload,lambda:False,time.monotonic()+.018)
        except LinkError as e:assert 'dezelfde vraag' in str(e)
        else:raise AssertionError('Expected deadline')
        assert ready.call_count and all(0<=c.args[2]<=.018 for c in ready.call_args_list)
finally:proc.stdin.close();os.close(read_fd)
print('OK | legacy text backpressure respects remaining deadline and preserves the exact question')
