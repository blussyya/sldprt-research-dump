"""Extract candidate complete name tails before independently counted property rows."""
import base64
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP301'))
from component_property_rows import COMPONENT, CURVATURE, ROW, prefix
W=defaultdict(list)
mode=sys.argv[2]
if mode!='net':
    for h,c,i,a,z in json.load(open(mode))['rows']:W[h,i].append((c,a,z))
prev={(h,i):{r[0]for r in rows}for h,i,c,tag,a,end,n,rows in json.load(gzip.open(S/'EXP301/ranges.json.gz'))if n}
C=Counter()
out=[]
shifts=(-4,-2,0,2,4)
for line in sys.stdin:
    h,c,rr=json.loads(line)
    for i,name,data in rr:
        if mode!='net' and (h,i)not in W:continue
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',name,re.I)
        if not m:continue
        cfg=int(m[1]);b=base64.b64decode(data)
        at=b.find(COMPONENT)
        if at<0:continue
        p=at+len(COMPONENT)
        e=b.find(CURVATURE,p)
        if e<0:continue
        C['streams']+=1
        if mode=='net':
            count=struct.unpack_from('<I',b,p+3)[0]
            if not 2<=count<1024:continue
            keep={p+7+j.start()for j in re.finditer(ROW,b[p+7:e]) if prefix(b,p+7+j.start(),e)}
            if len(keep)!=count or min(keep)!=p+7:continue
            scope=[(c,a,z)for z in sorted(keep)for w in (32,36,40,44,48,60) for a in (z-w,)if a-16>=p]
        else:
            scope=W.pop((h,i));keep=prev[h,i]
        dig=hashlib.sha256(b).hexdigest()
        for cc,a,z in scope:
            assert cc==c and z in keep and prefix(b,z,e)
            C['candidates']+=1
            fid,stamp=struct.unpack_from('<II',b,a-8)
            if not (0<fid<65536 and 700000000<=stamp<=2200000000):
                C['unreadOwner']+=1;continue
            if mode=='net':
                x,k,y,n=struct.unpack_from('<4H',b,a-16)
                if not (0x8000<x<65535 and k==0 and 0x8000<y<65535 and 0<n<32768):continue
            if z-a<24 or struct.unpack_from('<I',b,z-12)[0]!=1:
                continue
            words=[list(struct.unpack_from('<2I',b,z-8+d)) for d in shifts]
            width=z-a
            if not (0<words[2][0]<65536 and 0<words[2][1]<1000000):
                continue
            assert a+16<=z
            out.append(dict(h=h,c=c,i=i,cfg=cfg,a=a,z=z,fid=fid,stamp=stamp,words=words,width=width,digest=dig))
assert not W
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
