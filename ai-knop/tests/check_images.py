"""Small synthetic frames. A real request is made only with --live-test."""
from pathlib import Path
import tempfile,sys,os,subprocess as sp
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
def image(color):
    data=sp.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i','color='+color+':size=320x480','-frames:v','1','-c:v','mjpeg','-f','image2pipe','pipe:1'])
    assert data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9')
    return data
with tempfile.TemporaryFile() as f:
    fd=f.fileno()
    jpgs=[image(c) for c in ('blue','yellow','red')]
    packet={'images':[len(x) for x in jpgs]}
    os.pwrite(fd,b''.join(jpgs),m.MEDIA)
    assert m.media(fd,packet)==jpgs and m.media(fd,{})==[]
    assert m.media(fd,{'images':[len(jpgs[0])]})==jpgs[:1]
    for size in [[1],[0],[False],[len(jpgs[0])-5],[1,2,3,4],['1000'],[m.IMAGE_LIMIT+1],None]:
        try:m.media(fd,{'images':size})
        except m.LinkError:pass
        else:raise AssertionError(size)
    if '--live-test' in sys.argv:
        req=m.question({'question':'Welke egale kleur heeft ieder van de drie beelden? Alleen de drie Nederlandse kleurnamen in de juiste volgorde, gescheiden door spaties.'})
        result=m.ask(req,images=m.media(fd,packet))
        print('Model image test',result)
        s=result['answer'].lower()
        assert 0<=s.index('blauw')<s.index('geel')<s.index('rood') and result['action']=='none'
    print('Explicit image slot, ordered video frames, size caps and invalid inputs OK')
