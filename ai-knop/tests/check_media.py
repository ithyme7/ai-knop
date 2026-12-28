import os,subprocess as sp,tempfile,pathlib,shutil,sys
script=pathlib.Path('../bin/termux-file-editor').resolve()
with tempfile.TemporaryDirectory() as h:
 d=pathlib.Path(h); (d/'downloads').mkdir()
 f=d/'downloads'/'test.png'
 sp.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=blue:s=360x780','-frames:v','1',str(f)],check=True)
 fake=d/'codex'
 fake.write_text('#!'+(shutil.which('python') or shutil.which('python3'))+'\nimport sys,os\na=sys.argv; assert a.count("-i")==1 and os.path.getsize(a[a.index("-i")+1])>0 and a[1:3]==["resume","--last"]\nprint("OK")')
 fake.chmod(0o700)
 def check(data):
  return sp.run([sys.executable,str(script),str(f)],env=dict(os.environ,HOME=h,PATH=h+':'+os.environ['PATH']),input=data,text=True,capture_output=True,check=True).stdout
 assert 'OK' in check('2\n\n')
 assert 'OK' not in check('\n')
 f.write_bytes(b'bad')
 assert 'mislukt' in check('2\n\n')
 print('PNG, resume, cancel, invalid file OK')
