import os,subprocess as sp, tempfile, pathlib, shutil
with tempfile.TemporaryDirectory() as h:
    d=pathlib.Path(h); (d/'downloads').mkdir()
    f=d/'downloads'/'test.mp4'
    sp.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=black:s=128x128:r=10:d=10','-vf',"drawbox=color=white:t=fill:enable='gte(t,9.5)'",'-c:v','libx264',str(f)],check=True)
    fake=d/'codex'
    fake.write_text('#!'+shutil.which('python')+'''
import sys,subprocess as sp
args=sys.argv
images=[args[i+1] for i,v in enumerate(args) if v=='-i']
assert len(images)==8
def gray(f):
 return sp.check_output(['ffmpeg','-loglevel','error','-i',f,'-vf','scale=1:1','-pix_fmt','gray','-f','rawvideo','-'])[0]
print(args[-1])
assert gray(images[0])<20 and gray(images[-1])>230
print('END_OK')
''')
    fake.chmod(0o700)
    result=sp.run(['python',str(pathlib.Path('../bin/termux-file-editor').resolve()),str(f)],env=dict(os.environ,HOME=h,PATH=h+':'+os.environ['PATH']),input='1\n\n',text=True,capture_output=True)
    print(result.stdout.split('Je vraag')[-1])
    assert 'END_OK' in result.stdout
