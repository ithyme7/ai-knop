"""Synthetic JPEG fixtures only. The optional helper never emits a tap."""
import subprocess as sp,sys,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_pointer import refine
def box(name,extra=''):
    src='color=black:size=360x540,drawbox=x=260:y=410:w=60:h=60:color='+name+':t=fill'+extra
    return sp.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i',src,'-frames:v','1','-c:v','mjpeg','-f','image2pipe','pipe:1'])
base=dict(action='point',x=906,y=860,answer='Hier',value='',index=0)
goal='Wijs het midden van het groene vlak aan.'
durations=[]
for color,word in [('lime','groene'),('red','rode'),('blue','blauwe'),('yellow','gele'),('orange','oranje'),('purple','paarse')]:
    data=box(color)
    for _ in range(3):
        begin=time.monotonic()
        r=refine(base,goal.replace('groene',word),data)
        durations.append(1000*(time.monotonic()-begin))
        assert r['action']=='point' and abs(r['x']-806)<8 and abs(r['y']-815)<8,(color,r)
data=box('lime')
for other in ['Wijs het groene vlak aan.',goal.replace('groene','rode en groene'),
          goal.replace('groene','blauwe'),'Wijs het midden niet aan.']:
    assert refine(base,other,data) is base
for reply in [dict(base,x=10),dict(base,action='choose',index=1),dict(base,action='done')]:
    assert refine(reply,goal,data) is reply
for image in [b'',b'123'*100,b'\xff\xd8'+bytes(120),
      box('lime',',drawbox=x=260:y=474:w=60:h=44:color=lime:t=fill')]:
    assert refine(base,goal,image) is base
print('Pointer refinement and ambiguous/no match cases OK. Median %.2f ms'%statistics.median(durations))
