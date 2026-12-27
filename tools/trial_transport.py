"""Independent, temporary Termux packet session for fictional tests only."""
import contextlib
import io
import os
from pathlib import Path
import secrets
import tempfile


class InstalledSession:
    def __init__(self, client):
        import model_link as link
        import live_trace
        repo = Path(__file__).resolve().parents[1]
        installed = Path.home()/'.local/share/ai'
        # Require the checked-out model/transport code to match this install.
        for src in (repo/'termux').glob('*.py'):
            if src.read_bytes() != (installed/src.name).read_bytes():
                raise RuntimeError('Model source mismatch: '+src.name)
        if link.installed() != client:
            raise RuntimeError('APK changed during the fixture')
        self.link = link
        self.work = contextlib.ExitStack()
        self.count = 0
        self.tick = 0
        try:
            private = self.work.enter_context(tempfile.TemporaryDirectory())
            self.file = self.work.enter_context(tempfile.TemporaryFile())
            self.fd = self.file.fileno()
            self.session = link.Session(self.fd, secrets.token_hex(16), ttl=180)
            self.work.callback(self.session.brain.close)
            self.session.trace = live_trace.Trace(Path(private))
            if self.send('link', client=client, controls=True, capture=True).get('kind') != 'ready':
                raise RuntimeError('Loopback session failed')
        except BaseException:
            self.work.close()
            raise

    def send(self, kind, **op):
        s, link = self.session, self.link
        with contextlib.redirect_stdout(io.StringIO()):
            link.write_frame(self.fd, 0, dict(v=1, key=s.key, seq=s.last+1, kind=kind, **op))
            s.process(link.read_frame(self.fd, 0, True))
            return link.read_frame(self.fd, link.REPLY, True)

    def step(self, op, images, cancel):
        if cancel() or len(images) != 1 or self.tick+1 != op['tick']:
            raise RuntimeError('Fixture interrupted or out of sequence')
        self.tick += 1
        data = images[0]
        if os.pwrite(self.fd, data, self.link.MEDIA) != len(data):
            raise OSError('Incomplete test frame')
        reply = self.send('step', images=[len(data)], **op)
        if reply.get('kind') != 'decision' or reply.get('tick') != self.tick or reply.get('run') != op['run']:
            raise RuntimeError('No matching decision for the generated view')
        if reply.get('action') == 'choose':
            self.count += 1
        return reply

    def reconnect(self):
        self.session.brain.reconnect()

    def close(self):
        try:
            self.send('stop', report='proef-gestopt', count=self.count)
            if self.session.brain.server is not None:
                raise RuntimeError('Model state left after STOP')
        finally:
            self.work.close()
