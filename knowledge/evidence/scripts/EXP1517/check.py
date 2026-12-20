"""Match short manager records to literal external documents in the same configuration."""
import base64
from bisect import bisect_right
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
S=Path(sys.argv[1])
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import EXTERNAL,read,simple_name
sys.path.insert(0,str(S/'EXP191'))
from manager import manager,headers
BAD=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
mode=sys.argv[2]
targets={}
if mode=='original':
    for _,l,r,q in json.load(open(sys.argv[3])):
        if (l,r)==('managerObjects.configurationString','managerCreationList.creationListClass'):
            for h,i,c,a,z in q:targets.setdefault(h,[]).append((i,a,z))
C=Counter();rows=[];rj=[]
WIDE=b'\xff\xfe\xff'
def objects(b,p,c):
    try:h,v,_,_,a,z,name=read(b,p,c)
    except BAD:return None
    if len(v)!=2 or not v[0] or not v[1]:return
    if not all(len(q)==3 for q in h):return
    spans=[(h[0][1],h[0][2]),(h[1][1],h[1][2]),(a,z)]
    return tuple(b[a:z] for a,z in spans),spans
def literal(b,c):
    for m in re.finditer(re.escape(EXTERNAL),b):
        result=objects(b,m.end(),c)
        if result:yield m.start(),result[0],result[1]

for line in sys.stdin:
    f=json.loads(line);h,c=f['h'],f['c']
    b=base64.b64decode(f['CMgr'])
    rawh=base64.b64decode(f['CMgrHdr2'])
    try:
        hh={row[4]:row[6] for row in headers(rawh,c)[0]}
        index=manager(b)
    except BAD: 
        C['managerRefused']+=1
        continue
    scope={a:(i,hh.get(i)==n) for a,q,z,i,n,*_ in index}
    order=sorted(scope)
    earlier=defaultdict(list)
    for a in (m.start() for m in re.finditer(re.escape(EXTERNAL),b)):
        k=bisect_right(order,a)-1
        if k>=0:earlier[order[k]].append(a)
    source=defaultdict(list)
    for ii,cfg,data in f['ordinary']:
        for a,key,ranges in literal(base64.b64decode(data),c):
            source[key].append([ii,cfg,a])
    if not source:continue
    C['partsWithTypedExternalSource']+=1
    for i,A,Z in targets.get(h,[]) if mode=='original' else [(None,0,len(b))]:
        for a in range(A,Z-3):
            if not (0x8000<=struct.unpack_from('<H',b,a)[0]<65535):continue
            if b.find(WIDE,a+2,min(Z,a+20))<0:continue
            k=bisect_right(order,a)-1
            if k<0:continue
            left=order[k];right=order[k+1] if k+1<len(order) else len(b)
            cfg,valid=scope[left]
            if not valid or not earlier[left] or min(earlier[left])>=a:continue
            value=objects(b,a+2,c)
            if value is None:continue
            key,ranges=value
            if ranges[-1][1]>min(Z,right):continue
            options=source.get(key,[])
            own=[x for x in options if x[1]==cfg]
            if not own:
                if options:rj.append([h,i,c,a,cfg,options])
                continue
            C['accepted']+=1
            C['emptyConfiguration']+=key[2]==WIDE+bytes(1)
            C['alsoSibling']+=any(v[1]!=cfg for v in options)
            shifted=sum((trial:=objects(b,a+2+s,c)) is not None and trial[0]==key for s in (-4,-2,2,4) if a+2+s>=0)
            C['shifted']+=shifted
            rows.append([h,i,c,a,cfg,ranges,own,shifted,left,hashlib.sha256(b).hexdigest()])
C['siblingOnly']=len(rj)
print(json.dumps(dict(counts=C,rows=sorted(rows),siblingOnly=sorted(rj)),sort_keys=True,separators=(',',':')))

