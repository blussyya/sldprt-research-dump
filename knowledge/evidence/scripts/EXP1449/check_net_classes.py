"""Close local naming-class slots before reading the candidate suffix."""
from collections import Counter, defaultdict
import base64
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys
import zlib

S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import declaration,read
A=declaration('moEndFaceSurfIdRep_c')
B=declaration('moFromSktEntSurfIdRep_c')
FR=declaration('moFR_c')
ERR=(AssertionError,IndexError,struct.error,ValueError,UnicodeError)
W=struct.Struct('<H')
H=struct.Struct('<4H2I')

def w(b,a):return W.unpack_from(b,a)[0]
def short(n):return 0x8000<=n<65535

def frames(b,c):
    for h in re.finditer(re.escape(A),b):
        t=h.end();p=t+2+len(FR)
        if t+2>len(b)or w(b,t) or not b.startswith(FR,t+2):
            continue
        try:
            assert short(w(b,p))and 0<w(b,p+2)<0x7fff and 0<w(b,p+4)<0x7fff
            refs,bodyN,_,_,_,z,_=read(b,p+2,c)
            assert not bodyN and [v[1]-v[0]for v in refs]==[2,2]
            n=z+12
            for suffix in (16,18):
                a=n+suffix
                if (suffix==18 and w(b,a-2)!=0)or not b.startswith(B,a):
                    continue
                x=a+len(B)
                ctx,fr,doc=struct.unpack_from('<3H',b,x)
                if ctx or not short(fr)or not 0<doc<0x7fff or doc!=(fr&0x7fff)+2:
                    continue
                a0,b0=fr-2,fr+3
                if w(b,x+18)!=b0:
                    continue
                yield [h.start(),a,fr,doc,a0,b0]
        except ERR:
            continue


sys.path.insert(0,str(S/'EXP567'))
from standalone_topology_prefixes import PAIR,prefix

rows=[]
frames0=[]
counts=Counter()
ns=(4,8,10,12,14,16,18,20,22,24,26,28,30,32,34,36,38)
for line in sys.stdin:
    h,i,c,block=json.loads(line)
    b=base64.b64decode(block)
    f=list(frames(b,c))
    counts['streamsWithLiteralSpelling']+=1
    if not f:
        continue
    frames0.append([h,i,c,f])
    counts['streamsWithClassProof']+=1
    counts['frames']+=len(f)
    digest=hashlib.sha256(b).hexdigest()
    for m in PAIR.finditer(b):
        z=m.start()-22
        if not prefix(b,z+2) or z<40:
            continue
        counts['rightBoundsWithEarlierClassScope']+=any(p[1]<z for p in f)
        found={}
        for length in ns:
            a=z-length
            if a<16:
                continue
            t,ctx,fr,doc,owner,t0=H.unpack_from(b,a-16)
            if not short(t)or ctx or not short(fr)or not 0<doc<0x7fff or not owner or not 700000000<=t0<=2200000000:
                continue
            for e,g,fr0,doc0,ed,sk in f:
                if doc!=doc0 or fr!=fr0 or a-16<=g or t not in (ed,sk):
                    continue
                width=1 if t==sk else 2
                if a+4*width>z:
                    continue
                found[a,width]=(e,g)
        if len(found)!=1:
            counts['ambiguousBound']+=len(found)>1
            continue
        ((a,width),(e,g)),=found.items()
        _,_,_,_,owner,t0=H.unpack_from(b,a-16)
        shifts=[j for j in (-4,-2,0,2,4) if a+j+4*width<=z]
        vals=[struct.unpack_from('<'+'i'*width,b,a+j)for j in shifts]
        rows.append(dict(file=h,index=i,code=c,start=a,end=z,precedingClass=[e,g,width],
                    role='sketch'if width==1 else 'endFace',width=width,right='topologyReference.shortTag',
                    owner=owner,second=t0,rfSHA256=digest,shifts=shifts,words=vals))
print(json.dumps(dict(counts=counts,records=sorted(rows,key=lambda x:(x['file'],x['index'],x['start'])),frames=sorted(frames0)),
                 sort_keys=True,separators=(',',':')))
