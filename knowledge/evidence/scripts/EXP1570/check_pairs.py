"""Read two packed topology lists between identical fixed-width numeric blocks."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import math
import re
import struct
import sys

A=struct.Struct('<H')
U=struct.Struct('<I')
B=struct.Struct('<4d')
F=bytes.fromhex('7dc39425ad49b254')*2
H=lambda b,p:A.unpack_from(b,p)[0]
u=lambda b,p:U.unpack_from(b,p)[0]
short=lambda v:0x8000<=v<65535
LIT=b'\xff\xff\x01\x00\x11\x00moSingleFaceRef_w'
wanted=defaultdict(list)
mode=sys.argv[1]
if mode!='net':
    for h,c,i,a,z in json.load(open(mode))['rows']:wanted[h].append((c,i,a,z))
C=Counter()
out=[]

def packed(b,p,z):
    if p<0 or p+50>z or not short(H(b,p)) or (u(b,p+2),u(b,p+6),u(b,p+15))!=(1,0,3):return
    n=u(b,p+10)
    e=p+38+2*n
    if not 2<=n<=40 or e+10>z or b[p+22:p+38]!=F or any(b[e:e+10]):return
    values=struct.unpack_from('<'+'H'*n,b,p+38)
    nonzero=[k for k in values if k]
    if values[0] or len(nonzero)<2 or nonzero!=sorted(set(nonzero)) or any(k>=32768 for k in nonzero):return
    return e+10,values

def core(b,x,y):
    if min(x,y)<8:return False
    if not (H(b,x-8)==1 and short(H(b,x-6)) and u(b,x-4)==1):return False
    if b[x-8:x+32]!=b[y-8:y+32]:return False
    v=B.unpack_from(b,x)
    return all(math.isfinite(k) and abs(k)<10 for k in v) and 1e-8<v[-1]<10

for line in sys.stdin:
    h,c,rr=json.loads(line)
    if mode!='net' and h not in wanted:continue
    d={i:(n,base64.b64decode(v))for i,n,v in rr if n.endswith('-ResolvedFeatures')}
    scope_rows=([(c,i,0,len(b))for i,(n,b) in d.items()] if mode=='net' else wanted.pop(h))
    for cc,i,a,z in scope_rows:
        assert cc==c
        assert i in d
        scope,b=d[i]
        C['gaps']+=1
        C['bytes']+=z-a
        wins=[]
        for m in re.finditer(re.escape(F),b[a:z]):
            p=a+m.start()-22
            v0=packed(b,p,z)
            x=p-68
            if v0 is None or x-8<a:continue
            e0,v=v0
            for bridge0 in (0,2,4):
                q=e0+bridge0
                if any(b[e0:q]) or (q+2>z or H(b,q)!=H(b,p)):continue
                v1=packed(b,q,z)
                if v1 is None:continue
                e1,w=v1
                for bridge1 in (0,2,4):
                    y=e1+10+bridge1
                    if y+32>z or not core(b,x,y):continue
                    if any(b[e1:y-8]):continue
                    if [k for k in w if k][0]<=[k for k in v if k][-1]:continue
                    shift=sum(core(b,x+d,y) for d in (-4,-2,2,4))
                    hits=[m.start() for m in re.finditer(re.escape(LIT),b[y+32:z])]
                    wins.append([x,y,p,q,e0,e1,len(v),len(w),shift,[y+32+t for t in hits]])
        if mode=='net':
            for win in wins:
                out.append(dict(h=h,c=c,i=i,a=win[0]-24,z=win[1]+32,scope=int(re.search(r'Config-(\d+)',scope)[1]),candidates=[win],rfSHA256=hashlib.sha256(b).hexdigest()))
            C['matched']+=len(wins)
            continue
        if wins:
            C['matched']+=1
            C['variants']+=len(wins)
            C['neverShift']+=not any(x[8]for x in wins)
            out.append(dict(h=h,c=c,i=i,a=a,z=z,scope=int(re.search(r'Config-(\d+)',scope)[1]),
                            candidates=wins,rfSHA256=hashlib.sha256(b).hexdigest()))
assert not wanted
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
