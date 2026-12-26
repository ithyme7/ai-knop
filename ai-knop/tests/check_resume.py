"""Test the actual interactive CLI with generated inputs and a local, fixed HTTP response."""
import json, os, pathlib, pty, re, select, shutil, signal, subprocess, tempfile, termios, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

Path = pathlib.Path
script = Path(__file__).resolve().parents[2] / "bin" / "termux-file-editor"
requests = []
class LocalFixture(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def do_GET(self):
        self.send_error(404)
    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(size)
        if not self.path.endswith("/responses"):
            self.send_error(404)
            return
        payload = json.loads(body)
        turns = [msg['content'] for msg in payload['input'] if msg.get('role')=='user']
        # Codex may independently request a title for a new conversation.
        if any(c.get('type')=='input_image' for msg in turns for c in msg):
            requests.append(turns)
            idx = len(requests)
            print("Local request",idx,"user turns",len(turns),flush=True)
        else:
            idx = 0
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Cache-Control","no-cache")
        self.end_headers()
        msg = dict(id="msg_test"+str(idx), type="message", role="assistant", status="completed",
                   content=[dict(type="output_text",text="TESTOK"+str(idx),annotations=[])])
        response = dict(id="resp_test"+str(idx),object="response",status="in_progress",output=[])
        def emit(event,**fields):
            self.wfile.write(("event: "+event+"\ndata: "+json.dumps(dict(type=event,**fields))+"\n\n").encode())
            self.wfile.flush()
        emit("response.created",response=response)
        emit("response.output_item.added",output_index=0,item=dict(msg,content=[],status="in_progress"))
        emit("response.output_text.delta",item_id=msg["id"],output_index=0,content_index=0,delta="TESTOK"+str(idx))
        emit("response.output_item.done",output_index=0,item=msg)
        emit("response.completed",response=dict(response,output=[msg],status="completed"))

def test_key(path, key, env):
    index = len(requests)+1
    master,slave=pty.openpty()
    termios.tcsetwinsize(slave,(45,110))
    child=subprocess.Popen([str(script),str(path)],stdin=slave,stdout=slave,stderr=slave,
                           env=env,cwd=env["HOME"],start_new_session=True)
    data=b""
    stage=0
    limit=time.monotonic()+12
    try:
        while time.monotonic()<limit and child.poll() is None:
            if select.select([master],[],[],0.1)[0]:
                buf=os.read(master,65536)
                data+=buf
                if b'\x1b[6n' in buf: os.write(master,b'\x1b[1;1R')
                if b'\x1b[c' in buf: os.write(master,b'\x1b[?1;2c')
                if stage==0 and b'Keuze: ' in data:
                    os.write(master,key.encode());stage=1
                visible=re.sub(rb'\x1b\[[0-9;:?<>]*[ -/]*[@-~]',b'',data)
                if stage==1 and ('TESTOK'+str(index)).encode() in visible:
                    time.sleep(.25)
                    os.write(master,b'\x04')
                    stage=2
                    limit=time.monotonic()+3
        if stage!=2:
            print("Test terminal:",visible[-1200:].decode(errors='replace'))
        assert stage==2 and len(requests)==index and child.poll()==0,(stage,len(requests),child.poll())
    finally:
        if child.poll() is None:
            os.killpg(child.pid,signal.SIGTERM)
            child.wait(timeout=4)
        os.close(master);os.close(slave)

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as h, ThreadingHTTPServer(('127.0.0.1',0),LocalFixture) as server:
        home=Path(h)
        env={k:os.environ[k] for k in ('PREFIX','TMPDIR','PATH','LD_PRELOAD','ANDROID_ROOT','ANDROID_DATA') if k in os.environ}
        (home/'.codex').mkdir()
        (home/'downloads').mkdir()
        (home/'.codex'/'config.toml').write_text(f'''
model_provider="fixture"
model="gpt-5"
sandbox_mode="read-only"
check_for_update_on_startup=false
[model_providers.fixture]
name="fixture"
base_url="http://127.0.0.1:{server.server_port}/v1"
wire_api="responses"
requires_openai_auth=false
[projects."{h}"]
trust_level="trusted"
[analytics]
enabled=false
''')
        wrapper=home/'codex'
        wrapper.write_text('#!'+shutil.which("sh")+'\nexec '+shutil.which("codex")+' --no-daemon "$@"\n')
        wrapper.chmod(0o700)
        env.update(HOME=h,CODEX_HOME=h+'/.codex',PATH=h+':'+env['PATH'],TERM="xterm-256color",
                   SHELL=shutil.which("bash"),NO_PROXY='127.0.0.1,localhost',HTTPS_PROXY='http://127.0.0.1:1')
        threading.Thread(target=server.serve_forever,daemon=True).start()
        photo=home/'downloads'/'test.png'
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=blue:s=360x780","-frames:v","1",str(photo)],check=True)
        movie=home/'downloads'/'test.mp4'
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=160x240:r=8:d=6","-c:v","libx264",str(movie)],check=True)
        test_key(photo,"3",env)
        test_key(movie,"4",env)
        for i,messages in enumerate(requests,1):
            turns=[msg for msg in messages if any(c.get('type')=='input_image' for c in msg)]
            assert len(turns)==i, len(turns)
            counts = [sum(c.get('type')=='input_image' for c in msg) for msg in turns]
            assert counts == [1,8][:i], counts
            assert 'eerstvolgende stap' in turns[-1][-1]['text']
            if i==2:
                assert 'Videobeelden' in turns[-1][-1]['text']
                assert 'Schermafbeelding' in turns[0][-1]['text']
            print("Attached images by turn",counts)
        print('New session and resume confirmed using the interactive CLI and local HTTP fixture')
