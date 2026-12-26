"""Opt-in real Codex visual test. No Android app or external image is read.
Button colours, labels and positions generated from scratch by the test."""
from pathlib import Path
import sys,time,secrets,subprocess as sp,re
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Brain,Server
goal=re.search('COLOR_GOAL="([^"]+)"',(Path(__file__).resolve().parents[1]/'Live.java').read_text())[1]
base=dict(run=secrets.token_hex(16),tick=1,mode='assist',vision=True,goal=goal,apps=['Oefenscherm'],current=0,last='',options=[])
def frame(rows,hot):
    font='/system/fonts/Roboto-Regular.ttf'
    f=['color=0x0a1c29:size=468x980',f'drawtext=fontfile={font}:text=Kleurproef:fontcolor=white:fontsize=31:x=28:y=180']
    for i,name in enumerate(rows):
        color='36f54e' if i==hot else '19394b';fg='102737' if i==hot else 'ffffff'
        y=310+i*96
        f.extend([f'drawbox=x=29:y={y}:w=410:h=76:color=0x{color}:t=fill',
                f'drawtext=fontfile={font}:text={name}:fontcolor=0x{fg}:fontsize=23:x=(w-text_w)/2:y={y+23}'])
    return sp.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i',','.join(f),'-frames:v','1','-c:v','mjpeg','-f','image2pipe','pipe:1'])
class Client(Server):
    def rpc(self,method,params):
        if method=='thread/start' and len(sys.argv)==2:params=dict(params,model=sys.argv[1])
        result=super().rpc(method,params)
        if method=='thread/start':print(result.get('model'),flush=True)
        return result
brain=Brain(Client)
try:
    for n,(rows,hot) in enumerate([(['Zoeken','Bibliotheek','Help'],2),(['Help','Collecties','Startpagina'],1),(['Meer opties','Zoeken','Startpagina'],-1)],1):
        # Deliberately reorder the accessibility options relative to the pixels.
        base['tick']=n
        base['options']=[dict(type='nav',label=x) for x in rows[1:]+rows[:1]]
        jpg=frame(rows,hot)
        t=time.monotonic();ans=brain.step(base,[jpg],lambda:False)
        print('Kleur',n,ans['action'],ans['index'],round(time.monotonic()-t,2),'s',flush=True)
        if hot<0:assert ans['action']=='done'
        else:
            assert ans['action']=='choose' and base['options'][ans['index']-1]['label']==rows[hot]
            base['last']='Tik op ‘'+rows[hot]+'’'
finally:brain.close()
