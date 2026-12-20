"""Read counted parameter tolerance records without assigning the unknown body."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import struct
import sys
import zlib

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import string

CL=b'moParameterToleranceData_c'
TAG=struct.pack('<3H',65535,1,len(CL))+CL
U=struct.Struct('<H')
W=b'\xff\xfe\xff'


def rows(b,a,z,tag=None):
    if z-a<78 or b[a:a+28]!=bytes(28):return None
    n=U.unpack_from(b,a+28)[0]
    if not 0<n<=256:return None
    p=a+30
    r=[]
    for j in range(n):
        t=p
        if p+2>z:return None
        literal=b.startswith(TAG,p)
        if literal:
            if j:return None
            p+=len(TAG)
        else:
            found=U.unpack_from(b,p)[0]
            if tag is None and j and r[0][3] and 0x8000<=found<0xffff:tag=found
            if tag!=found:return None
            p+=2
        if not b.startswith(W,p):return None
        try:q,name=string(b,p)
        except (AssertionError,UnicodeError,struct.error):return None
        if not name or q+30>z:return None
        r.append((t,p,q,literal,name,sha256(b[q:q+30]).hexdigest()))
        p=q+30
    if z-p not in (12,14):return None
    return r,p,tag


def stream(raw,pieces,i):
    q=[]
    for a,z,t,*r in pieces:
        if r and r[0]==i and t in ('stream','miniStream','deflate'):
            q.append([0 if t=='deflate'else r[1],zlib.decompress(raw[a:z],-15)if t=='deflate'else raw[a:z]])
    return b''.join(v for _,v in sorted(q))


def owners():
    v=defaultdict(list)
    for x in json.load(lzma.open(S/'EXP1020/checked-own.json.xz'))['rows']:
        v[x['file'],x['stream']]=x['owners']
    return v


def main():
    root,index=map(Path,sys.argv[2:4])
    A=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
    org=defaultdict(lambda:defaultdict(list))
    prev=owners()
    for _,l,r,q in json.load(index.open()):
        if l=='cnfgObjs.keywordFeatureId'and r=='cnfgObjs.partObjectClass':
            for h,i,c,a,z in q:org[h][i].append((a,z))
    report=[];counter=Counter()
    for f in root.rglob('*'):
        if f.suffix.lower()!='.sldprt'or 'not-a-part'in f.parts:continue
        raw=f.read_bytes();h=sha256(raw).hexdigest()
        if h not in org:continue
        c,_,_,p,ss=A[h]
        for i,wanted in org.pop(h).items():
            assert ss[i][0]=='CnfgObjs'
            b=stream(raw,p,i)
            o={x['at']:x['feature']for x in prev[h,i]}
            ts=set()
            for a,z in sorted(wanted):
                if not b.startswith(TAG,a+30):continue
                v=rows(b,a,z)
                if v and v[2]is not None:ts.add(v[2])
            t=next(iter(ts))if len(ts)==1 else None
            for a,z in sorted(wanted):
                g=rows(b,a,z,t)
                if not g:continue
                R,stop,enc=g
                assert stop<z and z in o
                countShift=0
                for sh in (-4,-2,2,4):
                    q=a+sh
                    if q>=0 and rows(b,q,z,t):countShift+=1
                owner=max(k for k in o if k<a)
                assert len(R)==U.unpack_from(b,a+28)[0]
                names=[(p,q)for _,p,q,_,_,_ in R]
                nonzeroBodies=sum(any(b[q:q+30])for _,_,q,_,_,_ in R)
                report.append(dict(h=h,code=c,stream=i,start=a,end=z,ownerAt=owner,feature=o[owner],
                    nextFeature=o[z],endOfList=stop,shortTag=enc,shiftControl=countShift,nonzeroBodies=nonzeroBodies,
                    uniqueNames=len({x[4]for x in R}),rows=[[v,p,q,l,d]for v,p,q,l,_,d in R]))
                counter['groups']+=1;counter['rows']+=len(R);counter['literal']+=int(R[0][3])
                counter['shiftControl']+=countShift;counter['nonzeroBodies']+=nonzeroBodies
    assert not org
    print(json.dumps(dict(counts=counter,items=sorted(report,key=lambda x:(x['h'],x['stream'],x['start']))),separators=(',',':')))


if __name__=='__main__':
    main()
