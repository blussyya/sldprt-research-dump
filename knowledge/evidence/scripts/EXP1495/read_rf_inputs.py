from collections import Counter, defaultdict
from pathlib import Path
import bisect
import hashlib
import json
import lzma
import math
import struct
import sys
from xml.etree import ElementTree as X
import zlib

S,ROOT,INDEX=map(Path,sys.argv[1:4])
sys.path.insert(0,str(S/'EXP170'))
from names import candidates,features_tag

def get(raw,spans,i):
    q=[]
    for a,z,t,*r in spans:
        if r and r[0]==i and t in ('stream','miniStream','deflate'):
            q.append([0 if t=='deflate'else r[1],zlib.decompress(raw[a:z],-15)if t=='deflate'else raw[a:z]])
    return b''.join(v for _,v in sorted(q))

def inputs():
    D=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
    W=defaultdict(lambda:defaultdict(list))
    for r in json.load(INDEX.open()):
        if r['left'] in ('copiedNamingLink.savedSecond','checkedCopiedName.nativeWord7') and r['right']=='feature.name':
            for h,i,c,a,z in r['rows']:W[h][i].append((a,z,r['left']))
    for f in ROOT.rglob('*'):
        if f.suffix.lower()!='.sldprt'or 'not-a-part'in f.parts:continue
        raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
        if h not in W:continue
        c,_,_,p,ts=D[h]
        K={}
        for i,(k,_,parts)in enumerate(ts):
            if k in ('KeyWords','KeyWords__ZLB'):
                b=get(raw,p,i)
                if k.endswith('__ZLB'):
                    b=b''.join(zlib.decompress(b[a+8:z])for _,_,_,cs,*_ in parts for a,z,*_ in cs)
                if not b.startswith(b'<'):b=b[1:]
                K.update({(int(x.get('id')),x.get('Name')):x.get('Type')or x.tag for x in X.fromstring(b).iter()if x.get('id')and x.get('Name')})
        for i,rows in W.pop(h).items():
            rb=get(raw,p,i)
            try:F=[(a,z,j,K.get((j,n),'not indexed'))for a,z,j,n in candidates(rb,features_tag(rb))if (j,n)in K]
            except (AssertionError,IndexError,struct.error):continue
            u=[x[0]for x in F]
            for a,z,k in rows:
                q=bisect.bisect_left(u,z)
                if q>=len(F)or F[q][0]!=z or not q:continue
                yield h,i,c,a,z,k,rb,F[q-1],F[q]
    assert not W

