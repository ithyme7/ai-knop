"""Exercise the local Codex stream without starting Codex or a phone."""
from pathlib import Path
import os
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Server,LiveError

class Process:
    def __init__(self,stdout):self.stdout=stdout
    def poll(self):return None

def receive(chunks,expect_error=None):
    read_fd,write_fd=os.pipe()
    server=Server()
    server.p=Process(os.fdopen(read_fd,'rb',buffering=0))
    server.until=time.monotonic()+10
    def send():
        try:
            for chunk in chunks:
                os.write(write_fd,chunk)
        except BrokenPipeError:pass
        finally:os.close(write_fd)
    worker=threading.Thread(target=send);worker.start()
    try:
        if expect_error:
            try:server.read()
            except LiveError as error:assert expect_error in str(error),str(error)
            else:raise AssertionError('Expected invalid stream to fail')
        else:
            assert server.read()=={'x':'a'*150000}
            assert server.read()=={'next':1}
    finally:
        server.p.stdout.close()
        worker.join(timeout=3)
        assert not worker.is_alive()

receive([b'{"x":"']+[b'a'*1000]*150+[b'"}\n{"next":1}\n'])
receive([b'{invalid}\n'],'Onleesbaar')
receive([b'{"x":"\xff"}\n'],'Onleesbaar')
receive([b'a'*3000001+b'\n'],'Te groot')
print('Partial, multiple, malformed and oversized stream messages OK')
