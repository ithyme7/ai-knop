import os,subprocess as sp,statistics,time,tempfile,pathlib,shutil
with tempfile.TemporaryDirectory() as h:
 d=pathlib.Path(h); (d/'downloads').mkdir()
 f=d/'downloads'/'test.mp4'
 sp.run(['ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i','testsrc2=s=540x960:r=24',
         '-t','10','-c:v','libx264','-preset','ultrafast','-g','48',str(f)],check=True,timeout=60)
 fake=d/'codex'
 fake.write_text('#!'+shutil.which('python')+'\nimport sys,os\na=sys.argv; assert a.count("-i")==8 and all(os.path.getsize(a[i+1])>0 for i,v in enumerate(a) if v=="-i")\nprint("OK")')
 fake.chmod(0o700)
 for script in ('media-v1','../bin/termux-file-editor'):
  samples=[]
  for i in range(6):
   t=time.monotonic()
   r=sp.run(['python',str(pathlib.Path(script).resolve()),str(f)],env=dict(os.environ,HOME=h,PATH=h+':'+os.environ['PATH']),input='1\n\n',text=True,capture_output=True)
   assert 'OK' in r.stdout,(r.stdout,r.stderr)
   samples.append(round(1000*(time.monotonic()-t)))
  print(script,samples,statistics.median(samples),flush=True)
