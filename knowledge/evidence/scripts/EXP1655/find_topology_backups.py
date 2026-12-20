"""Find bounded body backups before a checked topology component."""
from base64 import b64decode
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,re,struct,sys

U=struct.Struct('<I')
H=struct.Struct('<H')
B0=bytes(5)
B1=bytes.fromhex('0000400000')
F=bytes([255])*16
Z=bytes(62)
R=re.compile(rb'([\x00-\xff][\x80-\xfe])([\x00-\xff][\x80-\xfe])\x02\x00(?:\x00\x00\x00\x00\x00|\x00\x00\x40\x00\x00)')
A=defaultdict(list)
mode=sys.argv[1]
if mode=='original':
    for r in json.loads(Path(sys.argv[2]).read_text()):
        if r['k']=='Config-N-ResolvedFeatures' and r['post']=='topologyComponent.innerTag' and r['pre'] in ('checkedCopiedName.nativeWord7','copiedNamingLink.savedSecond'):
            for h,i,c,a,z in r['rows']:
                A[h,i].append((a,z,r['pre']))
def word(b,p):
    return U.unpack_from(b,p)[0]
def short(b,p):
    return 0x8000<=H.unpack_from(b,p)[0]<0xffff
def next_edge(b,x,c):
    width=43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<17000 else 83
    p=x+width+3
    if p+38>len(b) or b[p-3]!=0 or not short(b,p-2):
        return False
    if width>=67 and b[x+43:x+59]!=F:return False
    a,z,k=struct.unpack_from('<3I',b,p)
    return (a,z) in ((1,0),(0xffffffff,0xffffffff)) and 1<=k<=38 and b[p+20:p+38]==struct.pack('<2dH',1e100,1e100,0)
def rg(b,c,a):
    if not R.match(b,a):return None
    w=112 if c in (8000,9000,10000) else 136 if c==11000 else 144 if c==12000 else 148 if 13000<=c<17000 else None
    if w is None or a+w>len(b):return None
    k=word(b,a+11)
    if not 1<=k<65536 or b[a+19:a+47]!=bytes(28) or b[a+w-62:a+w]!=Z:
        return None
    if not 1<=H.unpack_from(b,a+w-64)[0]<0x8000:return None
    if w==112:
        if b[a+47]!=0:return None
    elif b[a+47:a+63]!=F or any(b[a+63:a+w-64]):
        return None
    return w,k
out=[];counts=Counter()
for line in sys.stdin:
    h,i,c,data,_=json.loads(line)
    scope=sorted(A.pop((h,i),[]))
    if mode=='original' and not scope:continue
    b=b64decode(data);sha=sha256(b).hexdigest()
    counts['streams']+=1
    cut=[a for a,z,l in scope]
    for m in R.finditer(b):
        p=m.start()
        if scope:
            j=bisect_right(cut,p)-1
            if j<0 or scope[j][1]<=p:continue
            a,z,l=scope[j]
        candidate=rg(b,c,p)
        if candidate is None:continue
        w,k=candidate;end=p+w
        if scope and end>z-2:continue
        if scope:
            cand=[z]
        else:
            cand=[end+2,end+6,end+48]
        for z in cand:
            if z+17>len(b) or not R.match(b,z-2) or not next_edge(b,z+2,c) or word(b,z+9)!=k:continue
            if z-end==6 and (not short(b,end) or H.unpack_from(b,end+2)[0]!=3):continue
            if z-end not in (2,6,48):continue
            s8=H.unpack_from(b,p+w-64)[0]
            names=[]
            for v in range(max(0,p-195),p-15):
                t,ctx,r,doc,owner,stamp=struct.unpack_from('<4H2I',b,v)
                if 0x8000<=t<0xffff and 0x8000<=r<0xffff and 0<=ctx<=2 and 0<doc<0x7fff and 0<owner<10000 and 940000000<stamp<2200000000:
                    names.append([v,owner,stamp,ctx,list(struct.unpack_from('<3i',b,v+16))])
            out.append(dict(file=h,stream=i,code=c,sha=sha,start=p,end=end,right=z,
                            width=w,atom=k,sourceOther=word(b,p+15),handle=s8,names=names))
            counts['width:'+str(w)]+=1
assert not A
print(json.dumps(dict(counts=counts,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['start']))),
                 sort_keys=True,separators=(',',':')))
