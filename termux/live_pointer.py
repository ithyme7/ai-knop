"""Optional on-device refinement for a non-clicking, user-named colour.
Decode the already shared frame in memory. An inconclusive match leaves the
model's point alone. No device controls, output files, or model calls."""
import re

def decode(data,*,gray=False):
    import ctypes as c
    if not 64<len(data)<=1_200_000 or data[:2]!=b'\xff\xd8':return None
    if isinstance(data,bytearray):data=bytes(data)
    jpeg=c.CDLL('libturbojpeg.so')
    job=c.c_void_p
    integer=c.c_int
    ip=c.POINTER(integer)
    init=jpeg.tjInitDecompress;init.restype=job;init.argtypes=[]
    close=jpeg.tjDestroy;close.argtypes=[job]
    header=jpeg.tjDecompressHeader3
    header.argtypes=[job,c.c_char_p,c.c_ulong,ip,ip,ip,ip]
    read=jpeg.tjDecompress2
    read.argtypes=[job,c.c_char_p,c.c_ulong,job,integer,integer,integer,integer,integer]
    handle=init()
    if not handle:return None
    try:
        w,h,sub,space=[integer() for _ in range(4)]
        if header(handle,data,len(data),c.byref(w),c.byref(h),c.byref(sub),c.byref(space)):return None
        if not (32<=w.value<=1280 and 32<=h.value<=1280):return None
        # Preserve small gaps on smaller frames. Reject decoder warnings.
        scale=1 if gray else 2 if max(w.value,h.value)<=768 else 4
        width,height=(w.value+scale-1)//scale,(h.value+scale-1)//scale
        pitch=width if gray else width*3
        out=bytearray(pitch*height)
        buf=(c.c_ubyte*len(out)).from_buffer(out)
        if read(handle,data,len(data),buf,width,pitch,height,6 if gray else 0,8192):return None
        return width,height,out
    finally:close(handle)

HUES={r'groen(?:e)?|green':(80,158),r'rood|rode|red':(-16,14),
      r'blauw(?:e)?|blue':(197,251),r'geel|gele|yellow':(44,68),
      r'oranje|orange':(15,43),r'paars|paarse|purple':(257,310)}

def refine(reply,goal,data):
    if reply['action']!='point':return reply
    goal=goal.casefold()
    if not re.search(r'\b(?:midden|centrum|center|centre)\b',goal):return reply
    if re.search(r'\b(?:niet|geen|behalve|zonder|not|except)\b',goal):return reply
    colors=[v for p,v in HUES.items() if re.search(r'\b(?:'+p+r')\b',goal)]
    if len(colors)!=1:return reply
    try:frame=decode(data)
    except (OSError,ValueError,AttributeError,ImportError):return reply
    if not frame:return reply
    w,h,buf=frame
    lo,hi=colors[0]
    count=0;x1=w;y1=h;x2=y2=0
    stride=w+2
    mask=bytearray(stride*(h+2))
    for k in range(0,len(buf),3):
        r,g,b=buf[k],buf[k+1],buf[k+2]
        top=max(r,g,b)
        if top<85:continue
        delta=top-min(r,g,b)
        if delta<max(52,top*.38):continue
        hue=(g-b)*60/delta if top==r else 120+(b-r)*60/delta if top==g else 240+(r-g)*60/delta
        if hue < -16:hue+=360
        if not lo<=hue<=hi:continue
        count+=1
        y,x=divmod(k//3,w)
        mask[(y+1)*stride+x+1]=1
        x1=min(x,x1);x2=max(x,x2);y1=min(y,y1);y2=max(y,y2)
    a,b=x2+1-x1,y2+1-y1
    if min(a,b)<4 or count<.72*a*b or count<12 or a*b>.32*w*h:return reply
    # Require a filled, contiguous shape. Reject separate islands, including
    # two similarly coloured controls side by side, and large corrections.
    stack=[mask.index(1)]
    mask[stack[0]]=0
    size=0
    while stack:
        i=stack.pop()
        size+=1
        for neighbor in (i-stride,i+stride,i+1,i-1):
            if mask[neighbor]:
                mask[neighbor]=0
                stack.append(neighbor)
    if size!=count:return reply
    x=round((x1+x2+1)*500/w);y=round((y1+y2+1)*500/h)
    if (reply['x']-x)**2+(reply['y']-y)**2>125**2:return reply
    return dict(reply,x=x,y=y)
