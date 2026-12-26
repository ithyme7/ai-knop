"""Generated phone windows, no device data."""
import subprocess as sp
def screen(title,items,app='PODIUMGIDS'):
    filters=["color=c=0x101627:s=500x850:d=0.1"]
    def text(value,x,y,sz,color='white'):
        filters.append("drawtext=fontfile=/system/fonts/Roboto-Regular.ttf:fontsize="+str(sz)+
            ":fontcolor="+color+":x="+str(x)+":y="+str(y)+":text='"+value+"'")
    text(app,30,55,20,'0x6DFADA');text(title,30,110,28)
    for i,(name,subtitle) in enumerate(items):
        y=200+i*150
        filters.append('drawbox=x=20:y='+str(y)+':w=460:h=123:color=0x233450:t=fill')
        text(name,38,y+23,26);text(subtitle,38,y+70,23,'0x93d4ff')
    return sp.check_output(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i',','.join(filters),
        '-frames:v','1','-threads','1','-q:v','3','-f','mjpeg','pipe:1'])
