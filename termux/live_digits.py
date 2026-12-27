"""An optional second reading of aligned, unsigned integers in shared images.

No image cache, files, extra captures, actions or proof. Only the ten drawn
digit templates survive a call. A mismatch anywhere discards the entire list.
"""
import functools,re
from live_pointer import decode

# Strokes on a normalized 10x16 grid.
O=[(5,1),(3,1),(1,3.8),(1,12),(3,15),(7,15),(9,12),(9,4),(7,1),(5,1)]
U=[(5,8),(2,7),(1,5),(1,3),(3,1),(7,1),(9,3),(9,5),(8,7),(5,8)]
D=[(x,16-y) for x,y in U]
STROKES=[[O],[[(0,3.5),(8.5,1),(8.5,16)]],
 [[(1,4.5),(1,3),(3,1),(6.5,1),(8,2.5),(8.5,4),(8,6),(1,14.7),(1,15),(10,15)]],
 [[(1,4),(1,3),(3,1),(7,1),(9,3),(9,5.5),(7,7.5),(4,7.5),(7,7.5),(9,9.5),(9,13),(7,15),(3,15),(1,13),(1,12)]],
 [[(7,16),(7,1),(1,10.5),(1,11),(10,11)]],
 [[(10,1),(2,1),(1,7),(4,6),(7,6.5),(9,8.5),(9,13),(7,15),(3,15),(1,13),(1,12)]],
 [[(8,1),(5,1.5),(2,4),(1,7),(1,12.5),(3,15),(7,15),(9,13),(9,9),(7,7),(4,6.5),(1,8.5)]],
 [[(0,1),(9,1),(3,16)]],[U,D],
 [[(10-x,16-y) for x,y in [(8,1),(5,1.5),(2,4),(1,7),(1,12.5),(3,15),(7,15),(9,13),(9,9),(7,7),(4,6.5),(1,8.5)]]]]
def distance(x,y,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1]
    u=min(1.,max(0.,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return (x-a[0]-u*dx)**2+(y-a[1]-u*dy)**2
@functools.lru_cache(maxsize=1)
def masks():
    out=[]
    for paths in STROKES:
        ref=[min(distance(x+.5,y+.5,a,b) for p in paths for a,b in zip(p,p[1:]))
             for y in range(16) for x in range(10)]
        out.append(tuple(int.from_bytes(bytes(d<=r*r for d in ref),"big") for r in (.64,1.06,1.52)))
    return out
def glyph(rows,a,b):
    # A numeral spans the baseline continuously. Normalizing a detached
    # dot together with the rest of a symbol can make it look like a digit.
    if any(1 not in row[a:b] for row in rows[2:-2]):return
    xx=[int(a+(b-a)*(2*i+1)/20) for i in range(10)]
    p=int.from_bytes(bytes(rows[y][x] for y in [(2*j+1)*len(rows)//32 for j in range(16)] for x in xx),"big")
    scores=sorted(((must&~p).bit_count()*2+(p&~may).bit_count()*2+(should^p).bit_count(),i)
                  for i,(must,should,may) in enumerate(masks()))
    (cost,digit),(second,_)=scores[:2]
    # Retain aspect information lost in the 10x16 normalization. Wide
    # circular glyphs cannot reliably be distinguished from letters.
    if digit==0 and (b-a)*4>len(rows)*3:return
    if cost<=72 and second-cost>=12:return str(digit)

INK=bytes([1]*128+[0]*128)
RUN=re.compile(b'\x01+')

def columns(rows,w):
    # Horizontal projection. Every component must look like an upright
    # digit, including the first and last. Do not ignore a minus or dot.
    spans=0
    for r in rows:spans |= int.from_bytes(r,'big')
    cells=[]
    height=len(rows)
    for m in RUN.finditer(spans.to_bytes(w,'big')):
        x,end=m.span()
        if x==0 or end==w or not .16<=(end-x)/height<=.93:return
        if not cells or x-prev>=height*.68:cells.append([])
        if len(cells)>6 or len(cells[-1])>=9:return
        cells[-1].append((x,end))
        prev=end
    if len(cells)<2:return
    result=[]
    for group in cells:
        digits=[glyph(rows,*box) for box in group]
        if None in digits or len(digits)>1 and digits[0]=='0':return
        result.append((''.join(digits),group[0][0],group[-1][1]))
    return result

def layout(w,h,buf):
    mask=buf.translate(INK)
    if mask.count(1)>len(buf)//2:mask=buf.translate(INK[::-1])
    if mask.count(1)>len(buf)//5:return
    bands=[];top=None
    for y in range(h+1):
        if 1 in mask[y*w:y*w+w]:
            if top is None:top=y
        elif top is not None:
            if y-top>=9:
                if not top or y==h or len(bands)>=24:return
                bands.append((top,y))
            elif y-top>=3 and not any(b'\x01'*(w//4) in mask[k*w:k*w+w] for k in range(top,y)):
                # A tiny clipped row above or below the complete ones is
                # not a horizontal rule. Decline the entire suggestion.
                return
            top=None
    if len(bands)<3:return
    # A uniform run of complete rows must reach the bottom. Only skip
    # distinct headers. A broken or ragged row must not become a header.
    height=bands[-1][1]-bands[-1][0]
    pitch=bands[-1][0]-bands[-2][0]
    if not 14<=height<=76 or pitch<height+3:return
    i=len(bands)-1
    while i and abs(bands[i][0]-bands[i-1][0]-pitch)<=2:i-=1
    if i>3 or len(bands)-i<3:return
    if i and abs(bands[i-1][1]-bands[i-1][0]-height)<=1:return
    result=[]
    for start,end in bands[i:]:
        if abs(end-start-height)>1:return
        values=columns([mask[k*w:k*w+w] for k in range(start,end)],w)
        if not values or result and len(result[0])!=len(values):return
        result.append(values)
    return (w,h,height,pitch,len(result[0]),len(result)),result

def read(frame):
    try:
        box=decode(frame,gray=True)
        if box:return layout(*box)
    except (OSError,ValueError,TypeError,AttributeError,ImportError):
        return

def combine(pages):
    # No partial grids. At least one edge per column stays aligned across
    # the complete group. The answer verifier handles overlap by a key.
    if not 3<=len(pages)<=9 or not all(pages):return
    shape=pages[0][0]
    if any(p[0]!=shape for p in pages):return
    rows=[row for _,page in pages for row in page]
    if len(rows)>96:return
    for col in zip(*rows):
        if not any(max(x)-min(x)<=shape[2]*.32 for x in list(zip(*col))[1:]):return
    return [' '.join(item[0] for item in row) for row in rows]
