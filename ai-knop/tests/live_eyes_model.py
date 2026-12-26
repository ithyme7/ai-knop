from pathlib import Path
import sys,time,secrets,subprocess as sp
sys.path.insert(0,str(Path.home()/'.local/share/ai'))
from live_brain import Brain
brain=Brain()
base=dict(run=secrets.token_hex(16),tick=1,mode='watch',vision=True,goal='Wijs het midden van het groene vierkant aan. Kijk waar het op DIT scherm staat en gebruik point.',apps=['Kleurproef'],current=0,last='',options=[])
try:
 for i,(x,y) in enumerate([(30,36),(260,410)]):
    frame=sp.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=black:size=360x540,drawbox=x=%d:y=%d:w=60:h=60:color=lime:t=fill'%(x,y),'-frames:v','1','-c:v','mjpeg','-f','image2pipe','pipe:1'])
    base['tick']=i+1
    t=time.monotonic()
    ans=brain.step(base,[frame],lambda:False)
    print(i+1,ans['action'],ans['x'],ans['y'],round(time.monotonic()-t,2),'s',flush=True)
    assert ans['action']=='point' and abs(ans['x']*.36-x-30)<=24 and abs(ans['y']*.54-y-30)<=24
finally:brain.close()
