"""Read the length-delimited UTF-8 body of a private Android request.
No new paths or descriptor numbers are accepted from the request."""
import os,struct,zlib,unicodedata
OFFSET=1280*1024
MAX=100_000
LIMIT=12+6*MAX
def valid(s):
    if not isinstance(s,str) or len(s)>MAX or not s.strip() or (not s.isascii() and len(s.encode('utf-16-le','surrogatepass'))>2*MAX):return False
    if s.isprintable():return '\ufffd' not in s
    return all(unicodedata.category(c) not in ('Cc','Cs','Cf','Zl','Zp') and c!='\ufffd' for c in s)
def read(fd,op,client):
    if 'body' not in op:return
    pair=op.get('body')
    kind=op.get('kind')
    if (client<35 or kind not in ('step','advice','assistant','chat','note') or not isinstance(pair,list) or
        len(pair)!=2 or not all(type(v) is int for v in pair) or not 12<pair[0]<=LIMIT or not 0<=pair[1]<=0xffffffff):
        raise ValueError
    field='question' if kind in ('assistant','chat') else 'goal'
    if op.get(field)!='':raise ValueError
    raw=os.pread(fd,pair[0],OFFSET)
    if len(raw)!=pair[0] or zlib.crc32(raw)!=pair[1]:raise ValueError
    seq,n,k=struct.unpack_from('>III',raw)
    if seq!=op['seq'] or n+k+12!=len(raw) or not 0<n<=3*MAX or k>3*MAX:raise ValueError
    main=raw[12:12+n].decode('utf-8')
    prior=raw[12+n:].decode('utf-8')
    if not valid(main):raise ValueError
    if k:
        if kind!='step' or not isinstance(op.get('prior'),dict) or op['prior'].get('goal')!='' or not valid(prior):raise ValueError
    elif 'prior' in op:raise ValueError
    if k:op['prior']['goal']=prior
    op[field]=main
    del op['body']
